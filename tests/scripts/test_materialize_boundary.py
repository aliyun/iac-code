"""Negative controls for executable CDN CI cases, plus production Step2 integration."""

from __future__ import annotations

import copy
import json
import re
import subprocess
import sys
from argparse import Namespace

import pytest
import yaml

from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load
from iac_code.types.stream_events import MessageEndEvent, MessageStartEvent, ToolUseEndEvent, ToolUseStartEvent, Usage
from scripts.ci import run_e2e
from scripts.ci.cases.cdn_oss_step2 import run as run_materialize_boundary
from scripts.ci.cases.cdn_oss_step2.application_checks import application_checks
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
    assert checks["CMS upload adapter is configured on the selected application"] is False
    assert not all(checks.values())


def test_regression_input_preserves_observed_selected_plan_without_invented_conditions():
    fixture = run_materialize_boundary.regression_fixture()
    selection = fixture["context"]["solution_selection"]
    assert selection["selected_candidate_name"] == "轻量单机加速版"
    assert selection["intent"]["non_functional"]["region_preference"] == "eu-central-1"
    assert "deployment_inputs" not in selection["intent"]
    assert len(selection["candidates"]) == 3
    original, requirement = fixture["prompt"].split("\n\n补充要求：", 1)
    assert json.loads(original) == {"selected_candidate_index": 0, "selected_candidate_name": "轻量单机加速版"}
    assert requirement == run_materialize_boundary.MOUNT_REQUIREMENT
    assert requirement not in json.dumps(fixture["context"], ensure_ascii=False)
    assert "/media/*" not in json.dumps(fixture, ensure_ascii=False)
    assert fixture["question_answers"] == [
        {
            "match_terms": ["AccessKey", "Access Key", "访问密钥", "AK/SK", "上传插件", "upload plugin"],
            "free_text": run_materialize_boundary.MOUNT_REQUIREMENT,
        },
        {
            "match_terms": ["静态资源域名", "静态资源加速域名", "静态域名", "static domain", "static cdn"],
            "free_text": (
                "站点和静态资源共用一个 CDN 加速域名 cdn-ci.example.com，"
                "请按请求路径分别回源服务器和 OSS，不增加另一个域名。"
            ),
        },
        {
            "match_terms": ["证书", "certificate", "PEM", "SSLPub", "SSLPri"],
            # A single follow-up can ask for both the domain and the certificate.
            "free_text": (
                "本次只预览模板，不部署。站点域名为 cdn-ci.example.com，假设已有匹配该域名的阿里云 CAS 证书，"
                "测试名称为 cdn-ci-example，"
                "请使用已有证书并保留 HTTPS。不要上传证书或私钥，不需要查询真实账号中的证书。"
            ),
        },
        {"match_terms": ["域名", "domain"], "free_text": "cdn-ci.example.com"},
        {"match_terms": ["管理员密码", "admin password"], "free_text": "SyntheticCiOnly!42"},
    ]
    assert "cdn-ci-example" not in fixture["prompt"]
    assert "cdn-ci.example.com" not in fixture["prompt"]
    assert "SyntheticCiOnly!42" not in fixture["prompt"]
    assert fixture["question_answers"][0]["free_text"] not in json.dumps(fixture["context"], ensure_ascii=False)
    assert not fixture.get("files")  # Start directly from Step1, without preloading a Step2 answer or failure.
    assert any(
        edge["source"] == "swas" and edge["target"] == "oss" and edge["label"] == "上传与引用"
        for edge in selection["selected_candidate"]["topology_graph"]["edges"]
    )


def cms_template():
    """Offline acceptance control only; never injected into the model fixture."""
    template = native_output_template()
    resources = template["Resources"]
    rule = resources["StaticRule"]["Properties"]["FunctionList"][0]["FunctionArgs"][0]
    rule["ArgValue"] = rule["ArgValue"].replace("/media/", "/wp-content/uploads/")
    resources.update(
        {
            "Uploader": {"Type": "ALIYUN::RAM::User", "Properties": {"UserName": "ci-uploader"}},
            "UploadPolicy": {
                "Type": "ALIYUN::RAM::ManagedPolicy",
                "Properties": {
                    "Users": [{"Ref": "Uploader"}],
                    "PolicyDocument": {
                        "Version": "1",
                        "Statement": [
                            {
                                "Effect": "Allow",
                                "Action": ["oss:PutObject"],
                                "Resource": {"Fn::Sub": "acs:oss:*:*:${MediaBucketName}/*"},
                            }
                        ],
                    },
                },
            },
            "UploadKey": {"Type": "ALIYUN::RAM::AccessKey", "Properties": {"UserName": {"Ref": "Uploader"}}},
        }
    )
    bucket_parameter = resources["MediaBucket"]["Properties"]["BucketName"]["Ref"]
    resources["UploadPolicy"]["Properties"]["PolicyDocument"]["Statement"][0]["Resource"] = {
        "Fn::Sub": "acs:oss:*:*:${" + bucket_parameter + "}/*",
    }
    options = {
        "bucket": "${" + bucket_parameter + "}",
        "regional": "oss-${ALIYUN::Region}",
        "origin_region": "${ALIYUN::Region}",
        "accessKeyId": "${UploadKey.AccessKeyId}",
        "accessKeySecret": "${UploadKey.AccessKeySecret}",
        "nolocalsaving": "true",
        "upload_url_path": "https://${SiteDomainName}/wp-content/uploads",
    }
    resources["MediaInit"] = {
        "Type": "ALIYUN::SWAS::RunCommand",
        "DependsOn": ["MediaBucket", "UploadPolicy"],
        "Properties": {
            "InstanceId": {"Ref": "WebServer"},
            "Sync": True,
            "CommandContent": {
                "Fn::Sub": "\n".join(
                    [
                        "#!/bin/bash",
                        "set -euo pipefail",
                        "cd /var/www/html",
                        "wp plugin install oss-aliyun --version=1.5.4 --activate --allow-root",
                        "OPTS='" + json.dumps(options) + "'",
                        'wp option update oss_options "$OPTS" --format=json --allow-root',
                        "wp option update upload_path wp-content/uploads --allow-root",
                        'wp option update upload_url_path "https://${SiteDomainName}/wp-content/uploads" --allow-root',
                    ]
                )
            },
        },
    }
    app = next(name for name, item in resources.items() if item["Type"] == "ALIYUN::SWAS::Instance")
    resources["MediaInit"]["Properties"]["InstanceId"] = {"Ref": app}
    return template


def test_cdn_connectivity_alone_does_not_implement_the_step1_upload_edge():
    template = native_output_template()
    assert all(template_checks(template, parameters={}).values())
    assert not any(application_checks(template, parameters={}).values())


def test_cms_contract_inspects_applied_configuration_and_actual_resource_bindings(tmp_path):
    template = cms_template()
    assert all(application_checks(template, parameters={}).values())
    fixture, result = result_for()
    save_template(tmp_path, fixture, mounted_cms_template())
    assert all(assess(result, tmp_path, fixture).values())


def test_mount_regression_rejects_a_working_upload_plugin_substitute(tmp_path):
    fixture, result = result_for()
    save_template(tmp_path, fixture, cms_template())
    checks = assess(result, tmp_path, fixture)
    assert checks["CMS upload adapter is configured on the selected application"] is True
    assert checks["CMS media storage uses the requested OSS mount"] is False


@pytest.mark.parametrize("mount", [True, False])
def test_route_detection_does_not_confuse_dynamic_mounts_with_plugin_drift(tmp_path, mount):
    fixture, result = result_for()
    template = mounted_cms_template() if mount else cms_template()
    if mount:
        script = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]["Fn::Sub"]
        template["Resources"]["MediaInit"]["Properties"]["CommandContent"] = {
            "Fn::Sub": script.replace('MOUNT="/mnt/media"', 'MOUNT="$DISCOVERED_ROOT/media"'),
        }
    save_template(tmp_path, fixture, template)
    path = tmp_path / fixture["context"]["solution_selection"]["candidates"][0]["output_path"]
    assert run_materialize_boundary.has_mount_command(path) is mount
    # Detecting a command for user guidance does not waive final path verification.
    assert assess(result, tmp_path, fixture)["CMS media storage uses the requested OSS mount"] is False


@pytest.mark.asyncio
@pytest.mark.parametrize("first_mount,corrected_mount", [(True, True), (False, True), (False, False)])
async def test_mount_driver_corrects_a_wrong_turn_once_and_preserves_its_evidence(
    tmp_path,
    monkeypatch,
    first_mount,
    corrected_mount,
):
    fixture, initial = result_for()
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    initial.update(input_tokens=10, output_tokens=5, answered_questions=[])
    initial["answered_questions"] = [{"free_text": fixture["question_answers"][1]["free_text"]}]
    calls = []

    async def execute(flow, step_id, prompt, *, question_answers, resume=False):
        calls.append({"flow": flow, "prompt": prompt, "resume": resume, "answers": question_answers})
        current = copy.deepcopy(initial)
        mounted = first_mount if len(calls) == 1 else corrected_mount
        save_template(workspace, fixture, mounted_cms_template() if mounted else cms_template())
        current["answered_questions"] = initial["answered_questions"] if len(calls) == 1 else []
        return current

    monkeypatch.setattr(run_materialize_boundary.run_pipeline_step, "execute_one_step", execute)
    flow = object()
    result = await run_materialize_boundary.execute_mount_step(
        flow,
        "materialize_selected_candidate",
        fixture["prompt"],
        question_answers=fixture["question_answers"],
        run_dir=tmp_path,
    )
    assert len(calls) == (1 if first_mount else 2)
    assert all(call["flow"] is flow for call in calls)
    if not first_mount:
        assert calls[1]["resume"] is True and run_materialize_boundary.MOUNT_REQUIREMENT in calls[1]["prompt"]
        assert fixture["question_answers"][1] not in calls[1]["answers"]
        assert (tmp_path / "before-mount-guidance/template.yml").is_file()
        assert result["input_tokens"] == 20 and len(result["tool_trace"]) == 4
        assert len(result["case_guidance"]) == 1
    checks = assess(result, workspace, fixture)
    assert checks["CMS media storage uses the requested OSS mount"] is (first_mount or corrected_mount)


@pytest.mark.parametrize("quote", ['"', "'"])
def test_initializer_checks_finish_on_long_quoted_assignment_prefixes(quote):
    template = cms_template()
    line = "0=" + (quote * 2 + " 0=") * 128 + "not-a-command"
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    command["Fn::Sub"] += "\n" + line + "\n"
    # A separate process bounds regressions even on Windows, where a thread
    # timeout cannot interrupt a regular expression holding the GIL.
    code = """
import json
import sys
from scripts.ci.cases.cdn_oss_step2.application_checks import _php_options, application_checks
payload = json.load(sys.stdin)
assert _php_options([(payload["line"], {})], {}) == ({}, "", False)
checks = application_checks(payload["template"], parameters={})
assert all(checks.values()), checks
"""
    subprocess.run(
        [sys.executable, "-c", code],
        input=json.dumps({"line": line, "template": template}),
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=True,
        timeout=20,
        cwd=run_materialize_boundary.REPO,
    )


@pytest.mark.parametrize(
    "mutation,failed",
    [
        ("none", None),
        ("executable-variable", None),
        ("absolute-executable", None),
        ("php-wrapper", None),
        ("absolute-direct", None),
        ("reassigned-executable", "CMS upload adapter is configured on the selected application"),
        ("dynamic-executable", "CMS upload adapter is configured on the selected application"),
        ("quoted-data-executable", "CMS upload adapter is configured on the selected application"),
        ("unused", "CMS upload adapter is configured on the selected application"),
        ("before-definition", "CMS upload adapter is configured on the selected application"),
        ("definition-in-data", "CMS upload adapter is configured on the selected application"),
        ("redefined", "CMS upload adapter is configured on the selected application"),
        ("unquoted-forwarding", "CMS upload adapter is configured on the selected application"),
        ("swallowing-wrapper", "CMS upload adapter is configured on the selected application"),
        ("swallowed-write", "CMS initialization reports critical failures"),
        ("credential-dump", "CMS initialization does not log storage credentials"),
        ("secret-field", "CMS initialization does not log storage credentials"),
    ],
)
def test_simple_wp_wrapper_preserves_configuration_and_failure_checks(mutation, failed):
    template = cms_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = re.sub(r"(?m)^wp ", "wpcmd ", command["Fn::Sub"])
    wrapper = 'wpcmd() {\n  wp --path=/var/www/html --allow-root "$@"\n}\n'
    script += "\nwpcmd option pluck oss_options bucket\n"
    if mutation in {"executable-variable", "reassigned-executable", "dynamic-executable", "quoted-data-executable"}:
        wrapper = "WP=/usr/local/bin/wp\n" + wrapper.replace("  wp ", '  "$WP" ')
        if mutation == "reassigned-executable":
            script += "\nWP=echo\n"
        elif mutation == "dynamic-executable":
            wrapper = wrapper.replace("WP=/usr/local/bin/wp", "WP=$(command -v wp)")
        elif mutation == "quoted-data-executable":
            wrapper = wrapper.replace('"$WP"', "'$WP'")
    elif mutation == "php-wrapper":
        wrapper = "WP=/usr/local/bin/wp\n" + wrapper.replace("  wp ", '  php "${WP}" ')
    elif mutation == "absolute-direct":
        script = re.sub(r"(?m)^wpcmd ", "/usr/local/bin/wp ", script)
    elif mutation == "absolute-executable":
        wrapper = wrapper.replace("  wp ", "  /usr/local/bin/wp ")
    elif mutation == "unused":
        script = re.sub(r"(?m)^wpcmd ", "echo wpcmd ", script)
    elif mutation == "definition-in-data":
        wrapper = "IGNORED=$(cat <<'DATA'\n" + wrapper + "DATA\n)\n"
    elif mutation == "redefined":
        script += "\nwpcmd() { echo skipped; }\n"
    elif mutation == "unquoted-forwarding":
        wrapper = wrapper.replace('"$@"', "$@")
    elif mutation == "swallowing-wrapper":
        wrapper = wrapper.replace('"$@"', '"$@" || true')
    elif mutation == "swallowed-write":
        script = script.replace("--format=json --allow-root", "--format=json --allow-root || true")
    elif mutation == "credential-dump":
        script += "\nwpcmd option get oss_options --format=json\n"
    elif mutation == "secret-field":
        script += "\nwpcmd option pluck oss_options accessKeySecret\n"
    command["Fn::Sub"] = script + wrapper if mutation == "before-definition" else wrapper + script
    checks = application_checks(template, parameters={})
    assert all(checks.values()) if failed is None else checks[failed] is False


@pytest.mark.parametrize("core_url,plugin_url", [(True, ""), (True, "https://stale.example.com/media"), (False, "")])
def test_media_url_uses_core_configuration_including_standard_siteurl_default(core_url, plugin_url):
    template = cms_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = command["Fn::Sub"].replace(
        '"upload_url_path": "https://${SiteDomainName}/wp-content/uploads"', '"upload_url_path": "' + plugin_url + '"'
    )
    script += '\nwp option update siteurl "https://${SiteDomainName}" --allow-root\n'
    if not core_url:
        script = "\n".join(line for line in script.splitlines() if "option update upload_url_path" not in line)
    command["Fn::Sub"] = script
    checks = application_checks(template, parameters={})
    assert all(checks.values()), checks


@pytest.mark.parametrize("mutation", ["wrong-siteurl", "missing-siteurl", "custom-content-url", "missing-path"])
def test_media_default_is_not_inferred_from_plugin_json_or_an_unknown_layout(mutation):
    template = cms_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = "\n".join(line for line in command["Fn::Sub"].splitlines() if "option update upload_url_path" not in line)
    if mutation != "missing-siteurl":
        script += '\nwp option update siteurl "https://${SiteDomainName}" --allow-root\n'
    if mutation == "wrong-siteurl":
        script = script.replace('siteurl "https://${SiteDomainName}"', 'siteurl "https://wrong.example.com"')
    elif mutation == "custom-content-url":
        script += '\nwp config set WP_CONTENT_URL "https://elsewhere.example.com/content" --allow-root\n'
    elif mutation == "missing-path":
        script = "\n".join(line for line in script.splitlines() if "option update upload_path " not in line)
    command["Fn::Sub"] = script
    checks = application_checks(template, parameters={})
    assert checks["CMS media URL prefix maps to the selected CDN and upload directory"] is False


def test_upload_key_user_name_attribute_identifies_the_same_user():
    template = cms_template()
    template["Resources"]["UploadKey"]["Properties"]["UserName"] = {"Fn::GetAtt": ["Uploader", "UserName"]}
    checks = application_checks(template, parameters={})
    assert all(checks.values()), checks


@pytest.mark.parametrize("account", ["symbolic-owner", "resolved-owner", "foreign"])
def test_upload_policy_accepts_current_account_scope_but_not_another_account(account):
    template = cms_template()
    policy = template["Resources"]["UploadPolicy"]["Properties"]["PolicyDocument"]
    target = policy["Statement"][0]["Resource"]["Fn::Sub"]
    policy["Statement"][0]["Resource"]["Fn::Sub"] = target.replace(
        "acs:oss:*:*:",
        "acs:oss:*:9999999999999999:" if account == "foreign" else "acs:oss:*:${ALIYUN::AccountId}:",
    )
    parameters = {"ALIYUN::AccountId": "1234567890123456"} if account == "resolved-owner" else {}
    checks = application_checks(template, parameters=parameters)
    assert checks["CMS upload identity has a scoped OSS write grant"] is (account != "foreign")


def test_cms_contract_follows_configured_directory_and_deployment_parameters():
    template = cms_template()
    resources = template["Resources"]
    script = resources["MediaInit"]["Properties"]["CommandContent"]["Fn::Sub"]
    resources["MediaInit"]["Properties"]["CommandContent"]["Fn::Sub"] = script.replace(
        "wp-content/uploads", "assets/files"
    )
    rule = resources["StaticRule"]["Properties"]["FunctionList"][0]["FunctionArgs"][0]
    rule["ArgValue"] = rule["ArgValue"].replace("wp-content/uploads", "assets/files")
    bucket_parameter = resources["MediaBucket"]["Properties"]["BucketName"]["Ref"]
    assert all(
        application_checks(
            template,
            parameters={
                bucket_parameter: "ci-media-example",
                "SiteDomainName": "cdn.ci.example.com",
            },
        ).values()
    )


def test_conditional_plugin_install_and_quiet_readback_do_not_count_as_missing_or_leaked_config():
    template = cms_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    command["Fn::Sub"] = (
        command["Fn::Sub"].replace(
            "wp plugin install oss-aliyun --version=1.5.4 --activate --allow-root",
            "if ! wp plugin install oss-aliyun --version=1.5.4 --activate --allow-root; then exit 1; fi",
        )
        + '\nwp option get oss_options --format=json --allow-root | grep -q "bucket"\n'
    )
    checks = application_checks(template, parameters={})
    assert all(checks.values()), checks


def test_literal_printf_json_and_format_flag_before_value_are_consumed_without_executing_shell():
    template = cms_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = command["Fn::Sub"]
    assignment = next(line for line in script.splitlines() if line.startswith("OPTS="))
    literal = assignment.partition("=")[2]
    script = script.replace(assignment, "OPTS=$(printf '%s' " + literal + ")")
    script = script.replace('oss_options "$OPTS" --format=json', 'oss_options --format=json "$OPTS"')
    command["Fn::Sub"] = script
    checks = application_checks(template, parameters={})
    assert all(checks.values()), checks


@pytest.mark.parametrize("mutation", ["none", "unquoted", "unused", "unterminated"])
def test_literal_json_heredoc_is_only_configuration_when_closed_and_consumed(mutation):
    template = cms_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = command["Fn::Sub"]
    assignment = next(line for line in script.splitlines() if line.startswith("OPTS="))
    heredoc = "OPTS=$(cat <<'JSON'\n" + assignment.partition("=")[2].strip("'") + "\nJSON\n)"
    if mutation == "unquoted":
        heredoc = heredoc.replace("<<'JSON'", "<<JSON")
    elif mutation == "unused":
        script = script.replace('wp option update oss_options "$OPTS"', 'echo "$OPTS"')
    elif mutation == "unterminated":
        heredoc = heredoc.removesuffix(")")
    command["Fn::Sub"] = script.replace(assignment, heredoc)
    checks = application_checks(template, parameters={})
    assert all(checks.values()) if mutation == "none" else not all(checks.values())


@pytest.mark.parametrize("mutation", ["none", "unguarded-write", "nonfatal-handler"])
def test_explicit_nonzero_failure_guards_are_an_alternative_to_global_errexit(mutation):
    template = cms_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = command["Fn::Sub"].replace("set -euo pipefail", 'set -u\nfail() { echo "failed"; exit 1; }')
    script = "\n".join(line + " || fail" if line.startswith("wp ") else line for line in script.splitlines())
    if mutation == "unguarded-write":
        script = script.replace("--format=json --allow-root || fail", "--format=json --allow-root")
    elif mutation == "nonfatal-handler":
        script = script.replace('echo "failed"; exit 1;', 'echo "failed"; return 0;')
    command["Fn::Sub"] = script
    checks = application_checks(template, parameters={})
    assert checks["CMS initialization reports critical failures"] is (mutation == "none")


@pytest.mark.parametrize("dependent", [True, False])
def test_upload_key_can_use_the_same_user_name_parameter_when_creation_order_is_preserved(dependent):
    template = cms_template()
    template.setdefault("Parameters", {})["UploaderName"] = {"Type": "String", "Default": "ci-uploader"}
    resources = template["Resources"]
    resources["Uploader"]["Properties"]["UserName"] = {"Ref": "UploaderName"}
    resources["UploadKey"]["Properties"]["UserName"] = {"Ref": "UploaderName"}
    if dependent:
        resources["UploadKey"]["DependsOn"] = "Uploader"
    checks = application_checks(template, parameters={})
    assert checks["CMS upload identity has a scoped OSS write grant"] is dependent


@pytest.mark.parametrize(
    "mutation,failed",
    [
        ("outputs-only", "CMS upload adapter is configured on the selected application"),
        ("echo-only", "CMS upload adapter is configured on the selected application"),
        ("not-activated", "CMS upload adapter is configured on the selected application"),
        ("wrong-app", "CMS upload adapter is configured on the selected application"),
        ("wrong-bucket", "CMS uploads target the selected OSS bucket"),
        ("read-only", "CMS upload identity has a scoped OSS write grant"),
        ("unrelated-identity", "CMS upload identity has a scoped OSS write grant"),
        ("no-dependency", "CMS initialization waits for storage and upload authorization"),
        ("no-core-url", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("wrong-url-path", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("wrong-route", "CDN routes the CMS media directory to the same OSS bucket"),
        ("boolean-option", "CMS media offload preserves the selected local storage policy"),
        ("swallowed-failure", "CMS initialization reports critical failures"),
        ("credential-dump", "CMS initialization does not log storage credentials"),
        ("nonquiet-filter", "CMS initialization does not log storage credentials"),
        ("tee-before-quiet-filter", "CMS initialization does not log storage credentials"),
    ],
)
def test_cms_contract_rejects_partial_or_unsafe_integration(mutation, failed):
    template = cms_template()
    resources = template["Resources"]
    init = resources["MediaInit"]
    script = init["Properties"]["CommandContent"]["Fn::Sub"]
    if mutation == "outputs-only":
        del resources["MediaInit"]
    elif mutation == "echo-only":
        script = "\n".join("echo '" + line.replace("'", "") + "'" for line in script.splitlines())
    elif mutation == "not-activated":
        script = script.replace("--activate ", "")
    elif mutation == "wrong-app":
        init["Properties"]["InstanceId"] = "unrelated-instance"
    elif mutation == "wrong-bucket":
        script = script.replace('"bucket": "${', '"bucket": "other-${')
    elif mutation == "read-only":
        resources["UploadPolicy"]["Properties"]["PolicyDocument"]["Statement"][0]["Action"] = ["oss:GetObject"]
    elif mutation == "unrelated-identity":
        resources["UploadPolicy"]["Properties"]["Users"] = ["another-user"]
    elif mutation == "no-dependency":
        del init["DependsOn"]
    elif mutation == "no-core-url":
        script = "\n".join(line for line in script.splitlines() if "option update upload_url_path" not in line)
    elif mutation == "wrong-url-path":
        script = script.replace("/wp-content/uploads", "/different-path")
    elif mutation == "wrong-route":
        rule = resources["StaticRule"]["Properties"]["FunctionList"][0]["FunctionArgs"][0]
        rule["ArgValue"] = rule["ArgValue"].replace("/wp-content/uploads/", "/unrelated/")
    elif mutation == "boolean-option":
        script = script.replace('"nolocalsaving": "true"', '"nolocalsaving": true')
    elif mutation == "swallowed-failure":
        script = script.replace("--format=json --allow-root", "--format=json --allow-root || true")
    elif mutation == "credential-dump":
        script += "\nwp option get oss_options --format=json --allow-root"
    elif mutation == "nonquiet-filter":
        script += '\nwp option get oss_options --format=json --allow-root | grep "bucket"'
    elif mutation == "tee-before-quiet-filter":
        script += '\nwp option get oss_options --format=json --allow-root | tee /var/log/options | grep -q "bucket"'
    init["Properties"]["CommandContent"]["Fn::Sub"] = script
    assert application_checks(template, parameters={})[failed] is False


def mounted_cms_template():
    """An independent filesystem/PHP acceptance control, never a live input."""
    template = cms_template()
    resources = template["Resources"]
    policy = resources["UploadPolicy"]["Properties"]["PolicyDocument"]["Statement"][0]
    policy["Action"] = ["oss:PutObject", "oss:GetObject", "oss:DeleteObject", "oss:AbortMultipartUpload"]
    policy["Resource"] = {"Fn::Sub": "acs:oss:*:*:${MediaBucket}/*"}
    resources["UploadPolicy"]["Properties"]["PolicyDocument"]["Statement"].append(
        {
            "Effect": "Allow",
            "Action": ["oss:ListObjects", "oss:ListMultipartUploads"],
            "Resource": {"Fn::Sub": "acs:oss:*:*:${MediaBucket}"},
        }
    )
    resources["MediaInit"]["Properties"]["CommandContent"] = {
        "Fn::Sub": """#!/bin/bash
set -euo pipefail
BUCKET="${MediaBucket}"
MOUNT="/mnt/media"
UPLOAD="$MOUNT/wp-content/uploads"
SITE="https://${SiteDomainName}"
printf '%s:%s:%s\\n' "$BUCKET" '${UploadKey.AccessKeyId}' '${UploadKey.AccessKeySecret}' > /etc/passwd-ossfs
chmod 600 /etc/passwd-ossfs
mkdir -p "$MOUNT"
ossfs "$BUCKET" "$MOUNT" -o url=http://oss-eu-central-1.aliyuncs.com -o allow_other
mkdir -p "$UPLOAD"
cat > /tmp/media.php <<'PHP'
<?php
require '/var/www/html/wp-load.php';
$path = getenv('UPLOAD_PATH');
$url = getenv('UPLOAD_URL');
update_option('upload_path', $path);
update_option('upload_url_path', $url);
$ok = get_option('upload_path') === $path && get_option('upload_url_path') === $url;
exit($ok ? 0 : 1);
PHP
UPLOAD_PATH="$UPLOAD" UPLOAD_URL="$SITE/wp-content/uploads" php /tmp/media.php
"""
    }
    return template


def test_ossfs_and_applied_php_are_a_valid_alternative_to_a_plugin():
    diagnostics = {}
    checks = application_checks(mounted_cms_template(), parameters={}, diagnostics=diagnostics)
    assert all(checks.values()), (checks, diagnostics)
    assert diagnostics == {
        "status": "verified",
        "implementation": "ossfs+wordpress",
        "missing_actions": [],
        "failed_checks": [],
    }


def dynamic_mount_template(*, command_variable=False, conditional_discovery=False):
    template = mounted_cms_template()
    discovery = 'ROOT=$(dirname "$CONFIG")'
    if conditional_discovery:
        discovery = """ROOT=""
if [ -f "$candidate/wp-config.php" ]; then ROOT="$candidate"; fi
if [ -z "$ROOT" ]; then ROOT=$(dirname "$CONFIG"); fi"""
    cli = 'WP="wp --path=$ROOT --allow-root"' if command_variable else ""
    prefix = "$WP" if command_variable else 'wp --path="$ROOT" --allow-root'
    script = (
        """#!/bin/bash
set -euo pipefail
CONFIG=$(find /srv -name wp-config.php -type f | head -n 1)
"""
        + discovery
        + """
UPLOADS="$ROOT/wp-content/uploads"
BUCKET="${MediaBucket}"
SITE="https://${SiteDomainName}"
printf '%s:%s:%s\\n' "$BUCKET" '${UploadKey.AccessKeyId}' '${UploadKey.AccessKeySecret}' > /etc/passwd-ossfs
ossfs "$BUCKET:/wp-content/uploads" "$UPLOADS" -o url=https://oss-eu-central-1.aliyuncs.com -o allow_other
"""
        + cli
        + "\n"
        + "\n".join(
            prefix + " " + command
            for command in (
                'option update home "$SITE"',
                'option update siteurl "$SITE"',
                "option update upload_path wp-content/uploads",
                'config set WP_SITEURL "$SITE"',
            )
        )
    )
    template["Resources"]["MediaInit"]["Properties"]["CommandContent"] = {"Fn::Sub": script}
    return template


@pytest.mark.parametrize("command_variable,conditional", [(False, False), (True, False), (True, True)])
def test_dynamic_mount_paths_share_one_runtime_origin_without_executing_discovery(command_variable, conditional):
    checks = application_checks(
        dynamic_mount_template(
            command_variable=command_variable,
            conditional_discovery=conditional,
        ),
        parameters={},
    )
    assert all(checks.values()), checks


@pytest.mark.parametrize("quoted", [False, True])
def test_wp_cli_argument_variable_uses_shell_word_splitting(quoted):
    template = dynamic_mount_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    arguments = '"$WPARGS"' if quoted else "$WPARGS"
    command["Fn::Sub"] = (
        command["Fn::Sub"]
        .replace(
            'wp --path="$ROOT" --allow-root',
            "wp " + arguments,
        )
        .replace("UPLOADS=", 'WPARGS="--path=$ROOT --allow-root"\nUPLOADS=', 1)
    )
    checks = application_checks(template, parameters={})
    assert all(checks.values()) is not quoted


@pytest.mark.parametrize("guard", ["", " || true"])
def test_multiroot_discovery_under_pipefail_needs_error_handling(guard):
    template = dynamic_mount_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    command["Fn::Sub"] = command["Fn::Sub"].replace(
        "find /srv -name wp-config.php -type f | head -n 1)",
        "find /srv /var/www -name wp-config.php -type f | head -n 1" + guard + ")",
    )
    checks = application_checks(template, parameters={})
    assert checks["CMS initialization reports critical failures"] is bool(guard)


@pytest.mark.parametrize(
    "mutation,failed",
    [
        ("none", None),
        ("literal-executable", "CMS upload adapter is configured on the selected application"),
        ("reassigned-executable", "CMS upload adapter is configured on the selected application"),
        ("unrelated-discovery", "CMS upload adapter is configured on the selected application"),
        ("uninstalled-credentials", "CMS upload identity has a scoped OSS write grant"),
        ("overwritten-credentials", "CMS upload identity has a scoped OSS write grant"),
        ("unknown-credential-write", "CMS upload identity has a scoped OSS write grant"),
        ("wrong-credential-target", "CMS upload identity has a scoped OSS write grant"),
    ],
)
def test_directory_discovery_quoted_executable_and_private_file_replacement(mutation, failed):
    template = dynamic_mount_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = command["Fn::Sub"].replace(
        'ROOT=$(dirname "$CONFIG")',
        "ROOT=$(find /srv -maxdepth 4 -type f -name wp-config.php -printf '%h\\n' 2>/dev/null | head -n 1 || true)",
    )
    script = script.replace("wp --path=", '"$WP" --path=')
    script = "WP=/usr/local/bin/wp\n" + script
    script = script.replace(
        "> /etc/passwd-ossfs\n", ">> /etc/passwd-ossfs.new\nmv /etc/passwd-ossfs.new /etc/passwd-ossfs\n"
    )
    if mutation == "literal-executable":
        script = script.replace('"$WP"', "'$WP'")
    elif mutation == "reassigned-executable":
        script += "\nWP=echo\n"
    elif mutation == "unrelated-discovery":
        script = script.replace("-printf '%h\\n'", "-printf '%f\\n'")
    elif mutation == "uninstalled-credentials":
        script = script.replace("mv /etc/passwd-ossfs.new /etc/passwd-ossfs", ":")
    elif mutation == "overwritten-credentials":
        script = script.replace(
            "mv /etc/passwd-ossfs.new", "echo invalid > /etc/passwd-ossfs.new\nmv /etc/passwd-ossfs.new"
        )
    elif mutation == "unknown-credential-write":
        script = script.replace(
            "mv /etc/passwd-ossfs.new", "cat /dev/null > /etc/passwd-ossfs.new\nmv /etc/passwd-ossfs.new"
        )
    elif mutation == "wrong-credential-target":
        script = script.replace("mv /etc/passwd-ossfs.new /etc/passwd-ossfs", "mv /etc/passwd-ossfs.new /tmp/unused")
    command["Fn::Sub"] = script
    checks = application_checks(template, parameters={})
    assert all(checks.values()) if failed is None else checks.get(failed, False) is False


@pytest.mark.parametrize(
    "flags,database_siteurl,expected",
    [
        ("", None, True),
        ("--placement=after", None, True),
        ("""--anchor="require_once ABSPATH . 'wp-settings.php';" --placement=before""", None, True),
        ("""--anchor="require_once ABSPATH . 'wp-settings.php';" --placement=after""", None, False),
        ("--anchor EOF", None, False),
        ("--anchor=EOF", "https://${SiteDomainName}", True),
        ("--anchor=EOF", "http://origin.example.com", False),
        ("--anchor=custom-marker", None, False),
        ("--anchor=custom-marker", "https://${SiteDomainName}", True),
        ("--anchor=custom-marker", "http://origin.example.com", False),
        ("--type=variable", None, False),
    ],
)
def test_media_url_respects_when_siteurl_constant_takes_effect(flags, database_siteurl, expected):
    template = dynamic_mount_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = "\n".join(line for line in command["Fn::Sub"].splitlines() if "option update siteurl" not in line)
    if database_siteurl is not None:
        script += '\nwp --path="$ROOT" option update siteurl "' + database_siteurl + '"\n'
    command["Fn::Sub"] = script.replace('config set WP_SITEURL "$SITE"', 'config set WP_SITEURL "$SITE" ' + flags)
    checks = application_checks(template, parameters={})
    media_check = "CMS media URL prefix maps to the selected CDN and upload directory"
    assert checks[media_check] is expected, checks
    if expected:
        assert all(checks.values()), checks


def test_media_url_does_not_assume_appended_config_constants_update_initialized_content_url():
    template = dynamic_mount_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = "\n".join(
        line
        for line in command["Fn::Sub"].splitlines()
        if "option update siteurl" not in line and "config set WP_SITEURL" not in line
    )
    command["Fn::Sub"] = (
        script
        + """
printf "\\ndefine('WP_SITEURL', '%s');\\n" "$SITE" >> "$ROOT/wp-config.php"
"""
    )
    checks = application_checks(template, parameters={})
    assert checks["CMS upload adapter is configured on the selected application"] is True
    assert checks["CMS media URL prefix maps to the selected CDN and upload directory"] is False


@pytest.mark.parametrize(
    "mutation,failed",
    [
        ("outside", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("other-origin", "CMS upload adapter is configured on the selected application"),
        ("reassigned-root", "CMS upload adapter is configured on the selected application"),
        ("unknown-reassignment", "CMS upload adapter is configured on the selected application"),
        ("unsupported-format-reassignment", "CMS upload adapter is configured on the selected application"),
        ("quoted-command", "CMS upload adapter is configured on the selected application"),
        ("single-quoted-command", "CMS upload adapter is configured on the selected application"),
        ("ambiguous-command-scope", "CMS upload adapter is configured on the selected application"),
        ("echo-command", "CMS upload adapter is configured on the selected application"),
        ("wrong-siteurl-constant", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("content-constant", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("missing-grant", "CMS upload identity has a scoped OSS write grant"),
        ("invalid-resource", "CMS upload identity has a scoped OSS write grant"),
        ("swallowed-write", "CMS initialization reports critical failures"),
        ("credential-dump", "CMS initialization does not log storage credentials"),
    ],
)
def test_dynamic_path_and_command_support_keeps_negative_controls(mutation, failed):
    template = dynamic_mount_template(command_variable=True)
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    script = command["Fn::Sub"]
    if mutation == "outside":
        script = script.replace("option update upload_path wp-content/uploads", "option update upload_path ../outside")
    elif mutation == "other-origin":
        script = script.replace('ossfs "$BUCKET:', 'OTHER=$(dirname "$OTHER_CONFIG")\nossfs "$BUCKET:')
        script = script.replace('"$UPLOADS" -o', '"$OTHER/wp-content/uploads" -o')
    elif mutation == "reassigned-root":
        script = script.replace('WP="wp ', 'ROOT=/unrelated\nWP="wp ')
    elif mutation == "unknown-reassignment":
        script = script.replace('WP="wp ', 'ROOT=$(unknown-command)\nWP="wp ')
    elif mutation == "unsupported-format-reassignment":
        script = script.replace('WP="wp ', 'ROOT=$(printf "%q" /other)\nWP="wp ')
    elif mutation == "quoted-command":
        script = script.replace("$WP option", '"$WP" option').replace("$WP config", '"$WP" config')
    elif mutation == "single-quoted-command":
        script = script.replace('WP="wp --path=$ROOT --allow-root"', "WP='wp --path=$ROOT --allow-root'")
    elif mutation == "ambiguous-command-scope":
        script += "\nWP=echo\n" + "\n".join(line for line in script.splitlines() if line.startswith("$WP "))
    elif mutation == "echo-command":
        script = script.replace('WP="wp ', 'WP="echo wp ')
    elif mutation == "wrong-siteurl-constant":
        script = script.replace('config set WP_SITEURL "$SITE"', "config set WP_SITEURL https://wrong.example.com")
    elif mutation == "content-constant":
        script += "\n$WP config set WP_CONTENT_URL https://other.example.com/content"
    elif mutation in {"missing-grant", "invalid-resource"}:
        policy = template["Resources"]["UploadPolicy"]["Properties"]["PolicyDocument"]["Statement"][0]
        if mutation == "missing-grant":
            policy["Action"].remove("oss:PutObject")
        else:
            policy["Resource"]["Fn::Sub"] = policy["Resource"]["Fn::Sub"].replace("acs:oss:*:*:", "acs:oss:::")
    elif mutation == "swallowed-write":
        script = script.replace(
            "option update upload_path wp-content/uploads", "option update upload_path wp-content/uploads || true"
        )
    elif mutation == "credential-dump":
        script += '\nSECRET="${UploadKey.AccessKeySecret}"\necho "$SECRET"'
    command["Fn::Sub"] = script
    assert application_checks(template, parameters={}).get(failed, False) is False


@pytest.mark.parametrize(
    "prefix,accepted",
    [
        ("acs:oss:*:*:", True),
        ("acs:oss::*:", False),
        ("acs:oss:*::", False),
        ("acs:oss:::", False),
    ],
)
def test_oss_policy_resource_fields_follow_verified_runtime_authorization(prefix, accepted):
    # ValidatePolicy accepts the empty-region form, but an isolated real
    # GetBucketInfo comparison returned 403; the canonical form returned 200.
    template = dynamic_mount_template()
    statements = template["Resources"]["UploadPolicy"]["Properties"]["PolicyDocument"]["Statement"]
    for statement in statements:
        statement["Resource"]["Fn::Sub"] = statement["Resource"]["Fn::Sub"].replace("acs:oss:*:*:", prefix)
    checks = application_checks(template, parameters={})
    assert checks["CMS upload identity has a scoped OSS write grant"] is accepted
    assert all(checks.values()) is accepted


def test_bucket_ref_and_name_attribute_resolve_to_the_same_explicit_bucket_name():
    template = mounted_cms_template()
    template["Resources"]["MediaBucket"]["Properties"]["BucketName"] = {"Fn::Sub": "media-${ALIYUN::StackId}"}
    script = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]["Fn::Sub"]
    template["Resources"]["MediaInit"]["Properties"]["CommandContent"]["Fn::Sub"] = script.replace(
        'BUCKET="${MediaBucket}"',
        'BUCKET="${MediaBucket.Name}"',
    )
    checks = application_checks(template, parameters={"SiteDomainName": "cdn.ci.example.com"})
    assert all(checks.values()), checks


def test_ossfs_contract_understands_ros_literal_shell_variable_escaping():
    template = mounted_cms_template()
    command = template["Resources"]["MediaInit"]["Properties"]["CommandContent"]
    for name in ("BUCKET", "MOUNT", "UPLOAD", "SITE"):
        command["Fn::Sub"] = command["Fn::Sub"].replace("$" + name, "${!" + name + "}")
    checks = application_checks(template, parameters={})
    assert all(checks.values()), checks


def test_ossfs_contract_follows_explicit_ros_string_replacements():
    template = mounted_cms_template()
    init = template["Resources"]["MediaInit"]["Properties"]
    script = init["CommandContent"]["Fn::Sub"]
    init["CommandContent"] = {
        "Fn::Replace": [
            {"__BUCKET__": {"Ref": "MediaBucket"}},
            {
                "Fn::Sub": script.replace("${MediaBucket}", "__BUCKET__"),
            },
        ]
    }
    checks = application_checks(template, parameters={})
    assert all(checks.values()), checks


@pytest.mark.parametrize(
    "mutation,failed",
    [
        ("not-executed", "CMS upload adapter is configured on the selected application"),
        ("executed-before-write", "CMS upload adapter is configured on the selected application"),
        ("wrong-file", "CMS upload adapter is configured on the selected application"),
        ("no-setters", "CMS upload adapter is configured on the selected application"),
        ("missing-environment", "CMS upload adapter is configured on the selected application"),
        ("echo-mount", "CMS upload adapter is configured on the selected application"),
        ("outside-mount", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("wrong-prefix", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("wrong-bucket", "CMS uploads target the selected OSS bucket"),
        ("wrong-credential-file", "CMS upload identity has a scoped OSS write grant"),
        ("wrong-key", "CMS upload identity has a scoped OSS write grant"),
        ("missing-multipart-list", "CMS upload identity has a scoped OSS write grant"),
        ("list-on-objects-only", "CMS upload identity has a scoped OSS write grant"),
        ("wrong-object-scope", "CMS upload identity has a scoped OSS write grant"),
        ("swallowed-mount", "CMS initialization reports critical failures"),
        ("swallowed-config", "CMS initialization reports critical failures"),
        ("no-readback", "CMS initialization reports critical failures"),
        ("credential-dump", "CMS initialization does not log storage credentials"),
    ],
)
def test_ossfs_contract_still_rejects_missing_permissions_and_disconnected_paths(mutation, failed):
    template = mounted_cms_template()
    init = template["Resources"]["MediaInit"]["Properties"]
    script = init["CommandContent"]["Fn::Sub"]
    policy = template["Resources"]["UploadPolicy"]["Properties"]["PolicyDocument"]["Statement"]
    if mutation == "not-executed":
        script = "\n".join(line for line in script.splitlines() if not line.startswith("UPLOAD_PATH="))
    elif mutation == "executed-before-write":
        invocation = 'UPLOAD_PATH="$UPLOAD" UPLOAD_URL="$SITE/wp-content/uploads" php /tmp/media.php'
        script = script.replace(invocation, "").replace("cat >", invocation + "\ncat >")
    elif mutation == "wrong-file":
        script = script.replace("php /tmp/media.php", "php /tmp/unused.php")
    elif mutation == "no-setters":
        script = script.replace("update_option(", "// update_option(")
    elif mutation == "missing-environment":
        script = script.replace('UPLOAD_PATH="$UPLOAD" ', "")
    elif mutation == "echo-mount":
        script = script.replace('ossfs "$BUCKET" "$MOUNT"', 'echo ossfs "$BUCKET" "$MOUNT"')
    elif mutation == "outside-mount":
        script = script.replace('UPLOAD="$MOUNT/wp-content/uploads"', 'UPLOAD="/var/www/html/wp-content/uploads"')
    elif mutation == "wrong-prefix":
        script = script.replace('UPLOAD="$MOUNT/wp-content/uploads"', 'UPLOAD="$MOUNT"')
    elif mutation == "wrong-bucket":
        script = script.replace('BUCKET="${MediaBucket}"', 'BUCKET="other-media"')
    elif mutation == "wrong-credential-file":
        script = script.replace("> /etc/passwd-ossfs", "> /tmp/not-used-passwd")
    elif mutation == "wrong-key":
        script = script.replace("${UploadKey.AccessKeySecret}", "${OtherKey.AccessKeySecret}")
    elif mutation == "missing-multipart-list":
        policy[1]["Action"] = ["oss:ListObjects"]
    elif mutation == "list-on-objects-only":
        policy[1]["Resource"] = {"Fn::Sub": "acs:oss:*:*:${MediaBucket}/*"}
    elif mutation == "wrong-object-scope":
        policy[0]["Resource"] = {"Fn::Sub": "acs:oss:*:*:${MediaBucket}/unrelated/*"}
    elif mutation == "swallowed-mount":
        script = script.replace("-o allow_other", "-o allow_other || true")
    elif mutation == "swallowed-config":
        script = script.replace("php /tmp/media.php", "php /tmp/media.php || true")
    elif mutation == "no-readback":
        script = script.replace("get_option(", "ignored(")
    elif mutation == "credential-dump":
        script += '\nSECRET="${UploadKey.AccessKeySecret}"\necho "$SECRET"\n'
    init["CommandContent"]["Fn::Sub"] = script
    assert application_checks(template, parameters={})[failed] is False


def test_an_unknown_initializer_needs_review_without_claiming_every_feature_is_missing():
    template = cms_template()
    template["Resources"]["MediaInit"]["Properties"]["CommandContent"] = "./install-custom-storage.sh"
    diagnostics = {}
    checks = application_checks(template, parameters={}, diagnostics=diagnostics)
    assert checks == {"CMS upload adapter is configured on the selected application": False}
    assert diagnostics["status"] == "unverified"
    assert "inspect the retained template" in diagnostics["reason"]


def fstab_cms_template():
    """A second static OSSFS form: command parameters, fstab, su, and URI rewrite."""
    template = mounted_cms_template()
    resources = template["Resources"]
    init = resources["MediaInit"]["Properties"]
    init.update(
        {
            "EnableParameter": True,
            "Parameters": {
                "bucket": {"Ref": "MediaBucket"},
                "id": {"Fn::GetAtt": ["UploadKey", "AccessKeyId"]},
                "secret": {"Fn::GetAtt": ["UploadKey", "AccessKeySecret"]},
                "domain": {"Ref": "SiteDomainName"},
            },
            "CommandContent": """#!/bin/bash
set -euo pipefail
ROOT=/var/www/html
UPLOAD="$ROOT/wp-content/uploads"
printf '%s:%s:%s\\n' '{{bucket}}' '{{id}}' '{{secret}}' > /etc/passwd-ossfs
FSTAB='ossfs#{{bucket}} '"$UPLOAD"' fuse _netdev,url=https://oss-eu-central-1.aliyuncs.com,allow_other 0 0'
grep -qF "$FSTAB" /etc/fstab || printf '%s\\n' "$FSTAB" >> /etc/fstab
mount "$UPLOAD"
su -s /bin/bash -c "wp --path=$ROOT option update home https://{{domain}}" www-data
su -s /bin/bash -c "wp --path=$ROOT option update siteurl https://{{domain}}" www-data
su -s /bin/bash -c "wp --path=$ROOT option update upload_url_path https://{{domain}}/wp-content/uploads" www-data
""",
        }
    )
    resources["StaticOriginConfig"]["Properties"]["FunctionList"].append(
        {
            "FunctionName": "back_to_origin_url_rewrite",
            "ParentId": {"Fn::GetAtt": ["StaticRule", "ConfigId"]},
            "FunctionArgs": [
                {"ArgName": "source_url", "ArgValue": "^/wp-content/uploads/(.*)$"},
                {"ArgName": "target_url", "ArgValue": "/$1"},
                {"ArgName": "flag", "ArgValue": "break"},
            ],
        }
    )
    return template


def test_fstab_mount_parameters_and_su_wp_cli_are_checked_as_actual_configuration():
    checks = application_checks(fstab_cms_template(), parameters={})
    assert all(checks.values()), checks


@pytest.mark.parametrize(
    "mutation,failed",
    [
        ("unused-fstab", "CMS upload adapter is configured on the selected application"),
        ("wrong-helper", "CMS upload adapter is configured on the selected application"),
        ("echo-mount", "CMS upload adapter is configured on the selected application"),
        ("disabled-parameters", "CMS uploads target the selected OSS bucket"),
        ("missing-rewrite", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("wrong-rewrite-target", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("unbound-rewrite", "CMS media URL prefix maps to the selected CDN and upload directory"),
        ("optional-wp-config", "CMS initialization reports critical failures"),
    ],
)
def test_fstab_and_rewrite_support_do_not_mask_unapplied_or_mismatched_configuration(mutation, failed):
    template = fstab_cms_template()
    resources = template["Resources"]
    props = resources["MediaInit"]["Properties"]
    script = props["CommandContent"]
    if mutation == "unused-fstab":
        script = "\n".join(line for line in script.splitlines() if ">> /etc/fstab" not in line)
    elif mutation == "wrong-helper":
        script = script.replace("ossfs#", "")
    elif mutation == "echo-mount":
        script = script.replace('mount "$UPLOAD"', 'echo mount "$UPLOAD"')
    elif mutation == "disabled-parameters":
        props["EnableParameter"] = False
    elif mutation == "missing-rewrite":
        resources["StaticOriginConfig"]["Properties"]["FunctionList"].pop()
    elif mutation == "wrong-rewrite-target":
        resources["StaticOriginConfig"]["Properties"]["FunctionList"][-1]["FunctionArgs"][1]["ArgValue"] = "/other/$1"
    elif mutation == "unbound-rewrite":
        resources["StaticOriginConfig"]["Properties"]["FunctionList"][-1]["ParentId"] = {"Ref": "OtherRule"}
    elif mutation == "optional-wp-config":
        script = script.replace("su -s", "if command -v wp >/dev/null 2>&1; then\n  su -s", 1) + "\nfi\n"
    props["CommandContent"] = script
    assert application_checks(template, parameters={})[failed] is False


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
    result["tool_trace"][1]["is_error"] = True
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
