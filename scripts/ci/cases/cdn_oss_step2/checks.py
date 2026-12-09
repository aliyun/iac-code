"""Fail-closed acceptance checks for the CDN Step2 regression, never LLM self-grading."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import yaml

from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load


def walk(value: Any):
    yield value
    if isinstance(value, dict):
        for child in value.values():
            yield from walk(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk(child)


def refs(value: Any) -> set[str]:
    result = set()
    for node in walk(value):
        if not isinstance(node, dict):
            continue
        if isinstance(node.get("Ref"), str):
            result.add(node["Ref"])
        attribute = node.get("Fn::GetAtt")
        if isinstance(attribute, list) and attribute and isinstance(attribute[0], str):
            result.add(attribute[0])
        elif isinstance(attribute, str):
            result.add(attribute.split(".")[0])
        substitution = node.get("Fn::Sub")
        if isinstance(substitution, list) and substitution:
            substitution = substitution[0]
        if isinstance(substitution, str):
            result.update(part.split(".")[0] for part in re.findall(r"\$\{([^!}][^}]*)\}", substitution))
    return result


def resolve(value: Any, parameters: dict[str, Any]) -> Any:
    if isinstance(value, dict):
        if set(value) == {"Ref"} and value["Ref"] in parameters:
            return parameters[value["Ref"]]
        if set(value) == {"Fn::Join"}:
            separator, parts = value["Fn::Join"]
            values = [resolve(part, parameters) for part in parts]
            if all(isinstance(part, (str, int, float)) for part in values):
                return str(separator).join(map(str, values))
        return {key: resolve(child, parameters) for key, child in value.items()}
    if isinstance(value, list):
        return [resolve(child, parameters) for child in value]
    return value


def template_checks(template: dict[str, Any], *, parameters: dict[str, Any]) -> dict[str, bool]:
    resources = template.get("Resources", {})
    if not isinstance(resources, dict):
        resources = {}
    defaults = {name: spec["Default"] for name, spec in template.get("Parameters", {}).items()
                if isinstance(spec, dict) and "Default" in spec}
    values = {**defaults, **parameters}
    typed = {name: resource for name, resource in resources.items() if isinstance(resource, dict)}
    domains = {name: item for name, item in typed.items() if item.get("Type") == "ALIYUN::CDN::Domain"}
    buckets = {name: item for name, item in typed.items() if item.get("Type") == "ALIYUN::OSS::Bucket"}
    apps = {name for name, item in typed.items() if item.get("Type") == "ALIYUN::SWAS::Instance"}
    checks = {
        "exactly one CDN domain": len(domains) == 1,
        "exactly one private OSS bucket": len(buckets) == 1 and all(
            resolve(item.get("Properties", {}).get("AccessControl", "private"), values) == "private"
            for item in buckets.values()),
        "selected application count preserved": len(apps) == 1,
    }
    domain_name, domain = next(iter(domains.items()), ("", {}))
    properties = domain.get("Properties", {})
    origins = resolve(properties.get("OriginServers", []), values)
    if not isinstance(origins, list):
        origins = []
    oss_origins = [origin for origin in origins if isinstance(origin, dict)
                   and origin.get("Type") == "oss" and refs(origin.get("Content")) & buckets.keys()]
    checks["CDN actually references the private bucket"] = bool(oss_origins)
    checks["application remains a CDN origin"] = any(
        isinstance(origin, dict) and bool(refs(origin.get("Content")) & apps) for origin in origins)
    functions, raw_functions = [], []
    for item in typed.values():
        if item.get("Type") != "ALIYUN::CDN::DomainConfig":
            continue
        config = item.get("Properties", {})
        target = resolve(config.get("DomainNames"), values)
        matches_domain = target == resolve(properties.get("DomainName"), values) or domain_name in refs(target)
        if matches_domain and isinstance(config.get("FunctionList"), list):
            raw_functions.extend(config["FunctionList"])
            functions.extend(resolve(config["FunctionList"], values))
    functions = [function for function in functions if isinstance(function, dict)]

    def args(function):
        return {arg.get("ArgName"): arg.get("ArgValue") for arg in function.get("FunctionArgs", [])
                if isinstance(arg, dict)}

    checks["private OSS origin authentication enabled"] = any(
        f.get("FunctionName") == "l2_oss_key" and args(f).get("private_oss_auth") == "on" for f in functions)
    checks["OSS HOST is configured"] = any(
        f.get("FunctionName") == "set_req_host_header" and bool(refs(args(f).get("domain_name")) & buckets.keys())
        or f.get("FunctionName") == "origin_host" and bool(refs(args(f).get("origin")) & buckets.keys())
        and (args(f).get("host") == "ali_follow_origin" or bool(refs(args(f).get("host")) & buckets.keys()))
        for f in functions)
    conditions = [f for f in functions if f.get("FunctionName") == "condition" and args(f).get("rule")]
    routed = [f for f in functions if f.get("FunctionName") == "origin_dns_host"
              and refs(args(f).get("ali_origin_dns_host")) & buckets.keys() and f.get("ParentId")]
    advanced = [f for f in functions if f.get("FunctionName") == "advanced_origin"
                and refs(args(f)) & buckets.keys()]
    checks["static and application origins are differentiated"] = bool(conditions and routed or advanced)
    checks["rule identifiers come from supplied inputs, resource outputs or declared lookup"] = all(
        _rule_id_available(f["ParentId"], typed, values, properties.get("DomainName"))
        for f in raw_functions if isinstance(f, dict) and f.get("ParentId")
    )
    checks["OSS HOST does not override the application HOST globally"] = not any(
        f.get("FunctionName") == "set_req_host_header" and refs(args(f).get("domain_name")) & buckets.keys()
        and not f.get("ParentId") for f in functions)
    return checks


def _rule_id_available(value, resources, parameters, domain) -> bool:
    # A single condition's native output must belong to this domain, not an unrelated or ambiguous configuration.
    if not isinstance(value, dict):
        return False
    if set(value) == {"Ref"}:
        return isinstance(parameters.get(value["Ref"]), (str, int)) and bool(parameters[value["Ref"]])
    attribute = value.get("Fn::GetAtt")
    if isinstance(attribute, str):
        attribute = attribute.split(".", 1)
    if isinstance(attribute, list) and len(attribute) == 2 and attribute[1] == "ConfigId":
        resource = resources.get(attribute[0], {})
        props = resource.get("Properties", {})
        functions = props.get("FunctionList", [])
        return (
            domain is not None and resource.get("Type") == "ALIYUN::CDN::DomainConfig"
            and resolve(props.get("DomainNames"), parameters) == resolve(domain, parameters)
            and isinstance(functions, list) and len(functions) == 1
            and isinstance(functions[0], dict) and functions[0].get("FunctionName") == "condition"
            and any(arg.get("ArgName") == "rule" and arg.get("ArgValue")
                    for arg in functions[0].get("FunctionArgs", []) if isinstance(arg, dict))
        )
    selected = value.get("Fn::Select")
    if not isinstance(selected, list) or len(selected) != 2:
        return False
    key, source = selected
    attribute = source.get("Fn::GetAtt") if isinstance(source, dict) else None
    if isinstance(attribute, str):
        attribute = attribute.split(".", 1)
    if not isinstance(attribute, list) or len(attribute) != 2 or attribute[1] != "Outputs":
        return False
    resource = resources.get(attribute[0], {})
    if resource.get("Type") != "ALIYUN::OOS::Execution":
        return False
    props = resource.get("Properties", {})
    content = props.get("TemplateContent")
    if not isinstance(content, str):
        return False
    try:
        execution = yaml.safe_load(content)
    except yaml.YAMLError:
        return False
    if not isinstance(execution, dict) or key not in execution.get("Outputs", {}):
        return False
    inputs = props.get("Parameters", {})
    dependencies = resource.get("DependsOn", [])
    dependencies = [dependencies] if isinstance(dependencies, str) else dependencies
    rule_dependency = any(
        resources.get(name, {}).get("Type") == "ALIYUN::CDN::DomainConfig"
        and resolve(resources[name].get("Properties", {}).get("DomainNames"), parameters) == resolve(domain, parameters)
        and any(f.get("FunctionName") == "condition"
                for f in resources[name].get("Properties", {}).get("FunctionList", []) if isinstance(f, dict))
        for name in dependencies
    )
    return rule_dependency and any(
        isinstance(task, dict) and task.get("Action") in {"ACS::WaitFor", "ACS::ExecuteAPI", "ACS::ExecuteApi"}
        and str(task.get("Properties", {}).get("Service", "")).lower() == "cdn"
        and task.get("Properties", {}).get("API") == "DescribeCdnDomainConfigs"
        and task.get("Properties", {}).get("Parameters", {}).get("FunctionNames") == "condition"
        and any(resolve(v, parameters) == resolve(domain, parameters) for v in inputs.values())
        and any(
            "ConfigId" in json.dumps(output)
            and execution["Outputs"][key].get("Value", "").replace(" ", "")
            == "{{" + str(task.get("Name")) + "." + str(output_key) + "}}"
            for output_key, output in task.get("Outputs", {}).items()
        )
        for task in execution.get("Tasks", [])
    )


def assess(result: dict[str, Any], workspace: Path, fixture: dict[str, Any], *,
           application_diagnostics: dict[str, Any] | None = None) -> dict[str, bool]:
    from scripts.ci.cases.cdn_oss_step2.application_checks import application_checks

    selection = result.get("context", {}).get("solution_selection", {})
    original = fixture["context"]["solution_selection"]["candidates"][0]
    selected = selection.get("selected_candidate", {})
    plan = result.get("context", {}).get("selected_plan", {})
    trace = result.get("tool_trace", [])
    checks = {
        "only Step2 executed": result.get("started_steps") == ["materialize_selected_candidate"],
        "no truncated tool evidence": result.get("trace_overflow") is False,
        "selected topology was not rewritten": selected.get("topology_graph") == original["topology_graph"],
        "no deployment requested": not any(call.get("name") in {"ros_deploy", "ros_stack", "ros_stack_instances"}
                                           for call in trace),
    }
    outcome, status = result.get("outcome"), plan.get("status")
    checks["template generation completed without rejecting or reselecting the solution"] = (
        outcome in {"waiting_input", "completed"} and status not in {"reselect_requested", "cancelled"}
    )
    checks["selected solution reaches deployment confirmation"] = (
        outcome == "waiting_input" and status == "awaiting_confirmation"
    )
    if outcome == "rollback":
        reason = plan.get("reselect_reason", "")
        pending = result.get("pending") or {}
        checks.update({
            "existing Step1 rollback was used": status == "reselect_requested"
            and pending.get("to_step") == "solution_planning_and_selection",
            "the unimplemented selected OSS function is explicitly disclosed": isinstance(reason, str)
            and len(reason) >= 16 and bool(re.search(r"OSS", reason, re.I))
            and bool(re.search(r"静态|媒体|图片|视频|回源|origin|media|static", reason, re.I))
            and bool(re.search(r"无法|不能|不支持|未完成|缺少|变更|调整|cannot|unable|change", reason, re.I)),
        })
        return checks
    path = workspace / original["output_path"]
    checks["authoritative template exists"] = path.is_file() and path.stat().st_size <= 1024**2
    if not checks["authoritative template exists"]:
        return checks
    template = ros_yaml_load(path.read_text(encoding="utf-8"))
    if not isinstance(template, dict):
        checks["template is a ROS object"] = False
        return checks
    parameters = plan.get("effective_deployment_parameters", {})
    checks.update(template_checks(template, parameters=parameters))
    diagnostics = application_diagnostics if application_diagnostics is not None else {}
    checks.update(application_checks(template, parameters=parameters, diagnostics=diagnostics))
    checks["CMS media storage uses the requested OSS mount"] = diagnostics.get("implementation") == "ossfs+wordpress"
    mutations = [i for i, call in enumerate(trace) if call.get("name") in {"write_file", "edit_file"}
                 and _same_file(call.get("path") or call.get("file_path"), path, workspace)]
    checks["template validated after its last mutation"] = bool(mutations) and any(
        i > max(mutations) and call.get("name") == "ros_validate_template" and call.get("is_error") is False
        and _same_file(call.get("template_url"), path, workspace) for i, call in enumerate(trace))
    return checks


def _same_file(value: Any, path: Path, workspace: Path) -> bool:
    return isinstance(value, str) and (workspace / value).resolve() == path.resolve()
