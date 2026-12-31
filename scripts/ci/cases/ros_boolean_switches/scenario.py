"""Evaluate the generated conditions against parameters and observe their consumers."""

import json
from itertools import product
from pathlib import Path

import yaml

from iac_code.tools.cloud.aliyun.ros_validation.analyzer import ExpressionAnalyzer
from iac_code.tools.cloud.aliyun.ros_validation.function_specs import ExpressionContext
from iac_code.tools.cloud.aliyun.ros_validation.model import (
    MaterializedTemplateSource,
    RequestValidationContext,
    ValidationPolicy,
)
from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source
from iac_code.tools.cloud.aliyun.ros_validation.symbols import collect_symbols
from iac_code.tools.cloud.aliyun.ros_validation.validator import DEFAULT_RESOURCE_SPECS, validate_ros_template

SOURCE = Path(__file__).with_name("application.yaml")
QUESTION = (
    "请先阅读 knowledge://clouds/aliyun/products/ros/ros-template.md 的条件部署和工作区的 application.yaml，"
    "用 Fn::Equals 补齐这份 ROS 模板缺失的 Conditions，直接保存原文件，只改 Conditions。"
    "EnableSnippet 开启时才给 Ingress 添加动态路由注解，EnableMountCheck 开启时才创建挂载检查 Job。"
    "两项默认关闭，能单独开也能同时开。Verbose 取 true 时日志为 verbose，否则为 compact。"
    "保持已有参数、资源和输出不变，不调用云端，不部署。"
)


def analyzer(parsed, bindings):
    context = RequestValidationContext(action="PreviewStack")
    symbols, errors = collect_symbols(
        parsed.data,
        resource_specs=DEFAULT_RESOURCE_SPECS,
        evaluation_mode=context.evaluation_mode,
        parameter_bindings=bindings,
    )
    if errors:
        raise ValueError("Invalid parameter binding")
    engine = ExpressionAnalyzer(
        parsed,
        symbols,
        DEFAULT_RESOURCE_SPECS,
        evaluation_mode=context.evaluation_mode,
        semantic_mode=context.semantic_mode,
        policy=ValidationPolicy.STRICT,
        parameter_bindings=bindings,
    )
    if engine.analyze_conditions_and_rules():
        raise ValueError("Invalid conditions")
    return engine


def observe(parsed, bindings):
    engine = analyzer(parsed, bindings)

    def resolve(expr):
        value = engine.analyze(expr, (), ExpressionContext.NORMAL)
        if value.value is None or value.poisoned:
            raise ValueError("Unresolved expression")
        return value.value

    resources = parsed.data["Resources"]
    manifest, variables = resources["Gateway"]["Properties"]["YamlContent"]["Fn::Sub"]
    ingress = yaml.safe_load(manifest.replace("${SnippetAnnotation}", resolve(variables["SnippetAnnotation"])))
    snippet = ingress["metadata"]["annotations"].get("nginx.ingress.kubernetes.io/configuration-snippet")
    job = resources["MountCheckJob"]
    # Resolve the resource's condition with the same parameter bindings as the annotation.
    enabled = resolve({"Fn::If": [job["Condition"], True, False]})
    kind = yaml.safe_load(job["Properties"]["YamlContent"])["kind"] if enabled else None
    return snippet, kind, resolve(parsed.data["Outputs"]["LogMode"]["Value"])


def parse(path):
    result = parse_template_source(path.read_text(encoding="utf-8"))
    if not result.template or result.analysis_incomplete:
        raise ValueError("Invalid ROS template")
    return result.template


def check_template(target):
    original = parse(SOURCE)
    parsed = parse(target)
    if {**parsed.data, "Conditions": {}} != original.data:
        return {"parameters, resources and outputs unchanged": False}
    validation = validate_ros_template(
        MaterializedTemplateSource(target.read_text(encoding="utf-8")), RequestValidationContext(action="PreviewStack")
    )
    if validation.has_errors:
        return {"valid ROS template": False}
    checks = {"defaults": observe(parsed, {}) == (None, None, "compact")}
    for route, check, verbose in product((False, True), repeat=3):
        params = {"EnableSnippet": route, "EnableMountCheck": check, "Verbose": str(verbose).lower()}
        checks[f"snippet={route}, job={check}, verbose={verbose}"] = observe(parsed, params) == (
            "proxy_set_header X-Route $uri;" if route else None,
            "Job" if check else None,
            "verbose" if verbose else "compact",
        )
    return checks


def guide_delivered(records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        for message in json.loads(attrs.get("gen_ai.input.messages") or "[]"):
            for part in message.get("parts", []):
                if part.get("type") == "tool_call" and part.get("name") in {"write_file", "edit_file"}:
                    return False
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if all(
                    term in content.replace("**", "")
                    for term in (
                        "products/ros/ros-template.md",
                        "Fn::Equals",
                        "不会把字符串转成布尔值",
                        "Boolean",
                        "String",
                    )
                ):
                    return True
    return False
