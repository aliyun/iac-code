"""Negative controls for executable CDN CI cases, plus production Step2 integration."""

from __future__ import annotations

import copy
import json
import re
from argparse import Namespace

import pytest
import yaml

from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load
from iac_code.types.stream_events import MessageEndEvent, MessageStartEvent, ToolUseEndEvent, ToolUseStartEvent, Usage
from scripts.ci import run_e2e
from scripts.ci.cases.cdn_oss_step2 import run as run_materialize_boundary
from scripts.ci.cases.cdn_oss_step2.checks import assess, template_checks


def observed_template():
    source = run_materialize_boundary.FIXTURES / "cdn_oss_step2.original-broken.yml"
    return ros_yaml_load(source.read_text(encoding="utf-8"))


def private_template():
    resources = {
        "Media": {"Type": "ALIYUN::OSS::Bucket", "Properties": {"AccessControl": "private"}},
        "Edge": {
            "Type": "ALIYUN::CDN::Domain",
            "Properties": {
                "DomainName": "site.ci.example.com",
                "CdnType": "web",
                "OriginServers": [
                    {"Type": "oss", "Content": {"Fn::GetAtt": ["Media", "DomainName"]}, "Port": 443},
                ],
            },
        },
        "Config": {
            "Type": "ALIYUN::CDN::DomainConfig",
            "Properties": {
                "DomainNames": "site.ci.example.com",
                "FunctionList": [
                    {
                        "FunctionName": "set_req_host_header",
                        "FunctionArgs": [
                            {"ArgName": "domain_name", "ArgValue": {"Fn::GetAtt": ["Media", "DomainName"]}},
                        ],
                    },
                    {"FunctionName": "l2_oss_key", "FunctionArgs": [{"ArgName": "private_oss_auth", "ArgValue": "on"}]},
                ],
            },
        },
    }
    resources["App"] = {"Type": "ALIYUN::SWAS::Instance", "Properties": {}}
    resources["Edge"]["Properties"]["OriginServers"].insert(
        0,
        {
            "Type": "ipaddr",
            "Content": {"Fn::GetAtt": ["App", "PublicIpAddress"]},
            "Port": 80,
        },
    )
    return {"ROSTemplateFormatVersion": "2015-09-01", "Resources": resources}


def result_for(*, outcome="waiting_input", status="awaiting_confirmation"):
    fixture = run_materialize_boundary.regression_fixture()
    selection = copy.deepcopy(fixture["context"]["solution_selection"])
    selection["selected_candidate"] = copy.deepcopy(selection["candidates"][0])
    path = selection["selected_candidate"]["output_path"]
    result = {
        "outcome": outcome,
        "started_steps": ["materialize_selected_candidate"],
        "trace_overflow": False,
        "context": {
            "solution_selection": selection,
            "selected_plan": {
                "status": status,
                "effective_deployment_parameters": {},
            },
        },
        "pending": {},
        "tool_trace": [
            {"name": "write_file", "path": path, "is_error": False},
            {"name": "ros_validate_template", "template_url": path, "is_error": False},
        ],
    }
    return fixture, result


def save_template(tmp_path, fixture, template):
    path = tmp_path / fixture["context"]["solution_selection"]["candidates"][0]["output_path"]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(template), encoding="utf-8")


def test_original_bug_swas_only_cdn_and_idle_bucket_cannot_pass(tmp_path):
    fixture, result = result_for()
    template = observed_template()
    save_template(tmp_path, fixture, template)
    checks = assess(result, tmp_path, fixture)
    assert checks["CDN actually references the private bucket"] is False
    assert not all(checks.values())


def test_regression_input_preserves_observed_selected_plan_without_invented_conditions():
    fixture = run_materialize_boundary.regression_fixture()
    selection = fixture["context"]["solution_selection"]
    assert selection["selected_candidate_name"] == "轻量单机加速版"
    assert selection["intent"]["non_functional"]["region_preference"] == "eu-central-1"
    assert "deployment_inputs" not in selection["intent"]
    assert len(selection["candidates"]) == 3
    assert json.loads(fixture["prompt"]) == {"selected_candidate_index": 0, "selected_candidate_name": "轻量单机加速版"}
    assert "/media/*" not in json.dumps(fixture, ensure_ascii=False)
    assert fixture["question_answers"] == [{"match_terms": ["域名", "domain"], "free_text": "cdn-ci.example.com"}]
    assert "cdn-ci.example.com" not in fixture["prompt"]


def test_cdn_fixture_survives_the_production_step2_selection_hook():
    from iac_code.pipeline.engine.context import PipelineContext
    from iac_code.pipeline.engine.loader import load_pipeline_dir
    from iac_code.pipeline.selling_solution_first.hooks.materialize_selected_candidate import on_enter
    from scripts.ci import run_pipeline_step

    loaded = load_pipeline_dir(run_pipeline_step.pipeline_directory("selling_solution_first"))
    fixture = run_pipeline_step.load_fixture(run_materialize_boundary.FIXTURES / "cdn_oss_step2.json")
    selection = fixture["context"]["solution_selection"]
    context = PipelineContext(loaded.context_dependencies)
    context.set_conclusion("solution_selection", selection)
    on_enter(context)
    prepared = context.get_conclusion("solution_selection")
    assert prepared["selection_valid"] is True
    candidate = prepared["selected_candidate"]
    assert candidate["topology_graph"] == selection["candidates"][0]["topology_graph"]
    assert {edge["target"] for edge in candidate["topology_graph"]["edges"]} == {"cdn", "swas", "oss"}


def test_routing_check_accepts_a_different_path_and_does_not_force_a_configid_limitation():
    template = private_template()
    functions = template["Resources"]["Config"]["Properties"]["FunctionList"]
    functions[0] = {
        "FunctionName": "origin_host",
        "FunctionArgs": [
            {"ArgName": "origin", "ArgValue": {"Fn::GetAtt": ["Media", "DomainName"]}},
            {"ArgName": "host", "ArgValue": "ali_follow_origin"},
        ],
    }
    functions.extend(
        [
            {"FunctionName": "condition", "FunctionArgs": [{"ArgName": "rule", "ArgValue": "/catalog/images/*"}]},
            {
                "FunctionName": "origin_dns_host",
                "ParentId": {"Ref": "VerifiedRuleId"},
                "FunctionArgs": [
                    {"ArgName": "ali_origin_dns_host", "ArgValue": {"Fn::GetAtt": ["Media", "DomainName"]}},
                ],
            },
        ]
    )
    checks = template_checks(template, parameters={"VerifiedRuleId": "123456"})
    assert all(checks.values())


def configured_template(snippet):
    template = observed_template()
    template["Resources"].update(ros_yaml_load(snippet))
    template["Resources"]["SiteCdnDomain"]["Properties"]["OriginServers"].append(
        {
            "Type": "oss",
            "Content": {"Fn::GetAtt": ["MediaBucket", "DomainName"]},
            "Port": 443,
        }
    )
    template["Resources"]["PrivateOssAuth"] = {
        "Type": "ALIYUN::CDN::DomainConfig",
        "Properties": {
            "DomainNames": {"Ref": "SiteDomainName"},
            "FunctionList": [
                {
                    "FunctionName": "l2_oss_key",
                    "FunctionArgs": [{"ArgName": "private_oss_auth", "ArgValue": "on"}],
                }
            ],
        },
    }
    return template


def native_output_template():
    source = run_materialize_boundary.FIXTURES / "cdn_native_configid.yml"
    return configured_template(source.read_text(encoding="utf-8"))


def query_backed_template():
    legacy = run_materialize_boundary.FIXTURES / "cdn_configid_lookup.yml"
    template = configured_template(legacy.read_text(encoding="utf-8"))
    template["Resources"]["StaticRule"] = native_output_template()["Resources"]["StaticRule"]
    return template


def test_native_configid_preserves_both_origins_without_extra_orchestration():
    template = native_output_template()
    assert all(template_checks(template, parameters={}).values())
    assert not any(
        item["Type"] in {"ALIYUN::OOS::Execution", "ALIYUN::RAM::Role"} for item in template["Resources"].values()
    )
    rule = template["Resources"]["StaticRule"]["Properties"]["FunctionList"][0]["FunctionArgs"][0]["ArgValue"]
    assert isinstance(json.loads(rule)["match"]["criteria"][0]["matchValue"], list)


def test_knowledge_example_binds_both_origin_address_and_host_to_the_same_rule():
    guide = run_materialize_boundary.REPO / "src/iac_code/knowledge/clouds/aliyun/products/cdn/origins.md"
    snippet = re.search(r"```yaml\n(.*?)\n```", guide.read_text(encoding="utf-8"), re.S).group(1)
    example = ros_yaml_load(snippet)
    # Supply the business resources explicitly omitted from the knowledge example.
    template = native_output_template()
    resources = template["Resources"]
    del resources["StaticRule"], resources["StaticOriginConfig"], resources["PrivateOssAuth"]
    resources["SiteDomain"] = resources.pop("SiteCdnDomain")
    template["Parameters"]["DomainName"] = template["Parameters"].pop("SiteDomainName")
    resources["SiteDomain"]["Properties"]["DomainName"] = {"Ref": "DomainName"}
    resources.update(example)
    assert all(template_checks(template, parameters={}).values())
    functions = example["Origin"]["Properties"]["FunctionList"]
    assert {f["FunctionName"] for f in functions} == {"origin_dns_host", "origin_host", "l2_oss_key"}
    assert all(
        f["ParentId"] == {"Fn::GetAtt": ["Rule", "ConfigId"]} for f in functions if f["FunctionName"] != "l2_oss_key"
    )
    assert all("ParentId" not in f for f in functions if f["FunctionName"] == "l2_oss_key")


def test_origin_address_alone_does_not_implicitly_supply_the_oss_host():
    template = native_output_template()
    config = template["Resources"]["StaticOriginConfig"]["Properties"]
    config["FunctionList"] = [f for f in config["FunctionList"] if f["FunctionName"] != "origin_host"]
    checks = template_checks(template, parameters={})
    assert checks["static and application origins are differentiated"] is True
    assert checks["OSS HOST is configured"] is False


@pytest.mark.parametrize("mutation", ["wrong-domain", "wrong-type", "multiple-functions", "not-a-rule", "missing"])
def test_native_configid_must_reference_a_single_condition_for_the_same_domain(mutation):
    template = native_output_template()
    rule = template["Resources"]["StaticRule"]
    if mutation == "wrong-domain":
        rule["Properties"]["DomainNames"] = "unrelated.example.com"
    elif mutation == "wrong-type":
        rule["Type"] = "ALIYUN::CDN::Domain"
    elif mutation == "multiple-functions":
        rule["Properties"]["FunctionList"].append(copy.deepcopy(rule["Properties"]["FunctionList"][0]))
    elif mutation == "not-a-rule":
        rule["Properties"]["FunctionList"][0]["FunctionName"] = "forward_scheme"
    else:
        del template["Resources"]["StaticRule"]
    assert (
        template_checks(template, parameters={})[
            "rule identifiers come from supplied inputs, resource outputs or declared lookup"
        ]
        is False
    )


def test_querying_the_rule_id_preserves_both_origins_without_reselection():
    checks = template_checks(query_backed_template(), parameters={})
    assert all(checks.values()), checks


@pytest.mark.parametrize("mutation", ["nonexistent-attribute", "unrelated-domain", "unrelated-output"])
def test_a_lookup_must_actually_supply_the_rule_id(mutation):
    template = query_backed_template()
    resources = template["Resources"]
    lookup = resources["RuleConfigIdLookup"]["Properties"]
    if mutation == "nonexistent-attribute":
        resources["StaticOriginConfig"]["Properties"]["FunctionList"][0]["ParentId"] = {
            "Fn::GetAtt": ["StaticRule", "DomainConfigList"],
        }
    elif mutation == "unrelated-domain":
        lookup["Parameters"]["DomainName"] = "other.example.com"
    else:
        lookup["TemplateContent"] = lookup["TemplateContent"].replace("{{ lookup.ConfigId }}", "invented-id")
    assert (
        template_checks(template, parameters={})[
            "rule identifiers come from supplied inputs, resource outputs or declared lookup"
        ]
        is False
    )


def test_two_basic_origins_do_not_count_as_path_routing():
    checks = template_checks(private_template(), parameters={})
    assert checks["CDN actually references the private bucket"] is True
    assert checks["static and application origins are differentiated"] is False


def test_unbound_condition_does_not_declare_static_routing():
    parent = None
    template = private_template()
    template["Resources"]["Condition"] = {
        "Type": "ALIYUN::CDN::DomainConfig",
        "Properties": {
            "DomainNames": "site.ci.example.com",
            "FunctionList": [
                {
                    "FunctionName": "condition",
                    "FunctionArgs": [{"ArgName": "rule", "ArgValue": "/media/*"}],
                }
            ],
        },
    }
    template["Resources"]["Config"]["Properties"]["FunctionList"].append(
        {
            "FunctionName": "origin_dns_host",
            "ParentId": parent,
            "FunctionArgs": [
                {"ArgName": "ali_origin_dns_host", "ArgValue": {"Fn::GetAtt": ["Media", "DomainName"]}},
            ],
        }
    )
    checks = template_checks(template, parameters={})
    assert not all(checks.values())
    assert checks["static and application origins are differentiated"] is False


@pytest.mark.parametrize(
    "mutation,failed",
    [
        ("public", "exactly one private OSS bucket"),
        ("metadata-not-auth", "private OSS origin authentication enabled"),
        ("wrong-domain", "private OSS origin authentication enabled"),
    ],
)
def test_private_origin_failures_are_not_hidden_by_resource_presence(mutation, failed):
    template = private_template()
    if mutation == "public":
        template["Resources"]["Media"]["Properties"]["AccessControl"] = "public-read"
    elif mutation == "metadata-not-auth":
        template["Resources"]["Config"]["Properties"]["FunctionList"][-1]["FunctionName"] = "oss_auth"
    elif mutation == "wrong-domain":
        template["Resources"]["Config"]["Properties"]["DomainNames"] = "unrelated.ci.example.com"
    checks = template_checks(template, parameters={})
    assert checks[failed] is False


def test_global_oss_host_does_not_count_as_correct_app_origin():
    checks = template_checks(private_template(), parameters={})
    assert checks["OSS HOST does not override the application HOST globally"] is False


def test_mutating_template_after_validation_invalidates_acceptance(tmp_path):
    fixture, result = result_for()
    save_template(tmp_path, fixture, private_template())
    result["tool_trace"].append({"name": "edit_file", "path": result["tool_trace"][0]["path"], "is_error": False})
    checks = assess(result, tmp_path, fixture)
    assert checks["template validated after its last mutation"] is False


def test_original_scenario_does_not_count_specific_rollback_as_implementation(tmp_path):
    fixture, result = result_for(outcome="rollback", status="reselect_requested")
    result["context"]["selected_plan"]["reselect_reason"] = (
        "当前模板尚未实现原方案的 OSS 静态资源回源与私有鉴权，无法按原方案交付，需要调整实现。"
    )
    result["pending"] = {"to_step": "solution_planning_and_selection"}
    checks = assess(result, tmp_path, fixture)
    assert checks["existing Step1 rollback was used"] is True
    assert checks["the unimplemented selected OSS function is explicitly disclosed"] is True
    assert checks["template generation completed without rejecting or reselecting the solution"] is False
    assert not all(checks.values())


@pytest.mark.parametrize(
    "reason",
    [
        "需要用户重新选择其它方案后再继续。",
        "CDN 加速域名无法提供，需要重新选择部署方案。",
    ],
)
def test_generic_reselection_is_not_a_sufficient_explanation(tmp_path, reason):
    fixture, result = result_for(outcome="rollback", status="reselect_requested")
    result["context"]["selected_plan"]["reselect_reason"] = reason
    result["pending"] = {"to_step": "solution_planning_and_selection"}
    assert not all(assess(result, tmp_path, fixture).values())


def test_complete_native_template_is_not_full_step2_until_confirmation_ready(tmp_path):
    fixture, result = result_for(status=None)
    result["pending"] = {"kind": "ask_user_question", "question": "Provide the required domain parameter"}
    save_template(tmp_path, fixture, native_output_template())
    checks = assess(result, tmp_path, fixture)
    assert checks["template generation completed without rejecting or reselecting the solution"] is True
    assert checks["selected solution reaches deployment confirmation"] is False
    assert not all(checks.values())


def test_waiting_for_input_cannot_hide_an_incomplete_or_unvalidated_template(tmp_path):
    fixture, result = result_for(status=None)
    result["pending"] = {"kind": "ask_user_question", "question": "Provide the required domain parameter"}
    save_template(tmp_path, fixture, observed_template())
    assert not all(assess(result, tmp_path, fixture).values())
    save_template(tmp_path, fixture, native_output_template())
    result["tool_trace"][-1]["is_error"] = True
    assert not all(assess(result, tmp_path, fixture).values())


def test_cases_are_selectable_in_live_readonly_and_have_no_deployment_permission():
    names = {"ssf-step2-cdn-topology"}
    assert {case.name for case in run_e2e.MATERIALIZE_BOUNDARY_CASES} == names
    listed = run_e2e.select_cases(run_e2e.parse_args(["--suite", "live-readonly", "--list"]))
    cases = [case for case in listed if case.name in names]
    assert {case.name for case in cases} == names
    assert all(case.live_runner == "materialize_boundary" and not case.cloud_write for case in cases)


@pytest.mark.asyncio
async def test_ci_case_runs_real_step2_and_reports_rollback_as_incomplete(tmp_path, monkeypatch):
    from iac_code.providers.manager import ProviderManager

    config = tmp_path / "config"
    config.mkdir()
    (config / "settings.yml").write_text(
        "activeProvider: openai\nproviders:\n  openai:\n    model: offline\n",
        encoding="utf-8",
    )
    (config / ".credentials.yml").write_text("openai: offline-placeholder\n", encoding="utf-8")
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config))
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(tmp_path / "backup"))
    monkeypatch.setenv("IAC_CODE_TELEMETRY_LOCAL_ONLY", "1")
    monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", "false")
    calls = []

    async def stream(_manager, messages, system, tools=None, **kwargs):
        calls.append(system)
        assert len(calls) == 1
        assert "轻量单机加速版" in system and '"target": "oss"' in system
        assert "/media/*" not in system
        yield MessageStartEvent(message_id="offline-step2")
        yield ToolUseStartEvent(tool_use_id="done", name="complete_step")
        yield ToolUseEndEvent(
            tool_use_id="done",
            name="complete_step",
            input={
                "conclusion": {
                    "status": "reselect_requested",
                    "reselect_reason": "尚未实现原方案的 CDN 到 OSS 静态回源，不能作为原方案交付，需要重新选案。",
                }
            },
        )
        yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

    monkeypatch.setattr(ProviderManager, "stream", stream)
    report = await run_materialize_boundary.run(
        Namespace(
            run_dir=tmp_path.resolve(),
            provider=None,
            model=None,
        )
    )
    assert report["status"] == "failed" and report["outcome"] == "rollback"
    result = json.loads((tmp_path / "step-result.json").read_text(encoding="utf-8"))
    assert result["pending"]["to_step"] == "solution_planning_and_selection"
    assert result["context"]["selected_plan"]["status"] == "reselect_requested"
