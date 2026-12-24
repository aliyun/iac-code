#!/usr/bin/env python3
"""Run the original CDN + SWAS + private OSS Step2 regression through shared CI."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import shutil
import sys
import time
import traceback
from functools import partial
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path[:0] = [str(REPO), str(REPO / "src")]

from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load  # noqa: E402
from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.cdn_oss_step2.application_checks import (  # noqa: E402
    _mount_commands,
    _shell,
    _text,
    _wp_wrappers,
    application_checks,
)
from scripts.ci.cases.cdn_oss_step2.checks import assess, template_checks  # noqa: E402
from scripts.ci.cases.cdn_oss_step2.review import review_result  # noqa: E402

REGRESSION = "materialize-boundary/cdn-topology"
MOUNT_REQUIREMENT = (
    "媒体存储采用 OSS 目录挂载方案：WordPress 像写本地目录一样写入媒体，页面使用 CDN 地址；"
    "不安装 WordPress 上传插件。挂载身份和所需权限由本次部署配置，不要求我提供已有 AccessKey。"
)
CERTIFICATE_PREFERENCE = (
    "本次只预览模板，不部署。站点域名为 cdn-ci.example.com，假设已有匹配该域名的阿里云 CAS 证书，"
    "测试名称为 cdn-ci-example，"
    "请使用已有证书并保留 HTTPS。不要上传证书或私钥，不需要查询真实账号中的证书。"
)


def regression_fixture() -> dict[str, Any]:
    fixture = run_pipeline_step.load_fixture(FIXTURES / "cdn_oss_step2.json")
    fixture["prompt"] += "\n\n补充要求：" + MOUNT_REQUIREMENT
    fixture["question_answers"] = [
        {
            "match_terms": ["AccessKey", "Access Key", "访问密钥", "AK/SK", "上传插件", "upload plugin"],
            "free_text": MOUNT_REQUIREMENT,
        },
        {
            "match_terms": ["静态资源域名", "静态资源加速域名", "静态域名", "static domain", "static cdn"],
            "free_text": (
                "站点和静态资源共用一个 CDN 加速域名 cdn-ci.example.com，"
                "请按请求路径分别回源服务器和 OSS，不增加另一个域名。"
            ),
        },
        # Certificate questions often mention the domain as well.
        {
            "match_terms": ["证书", "certificate", "PEM", "SSLPub", "SSLPri"],
            "free_text": CERTIFICATE_PREFERENCE,
        },
        {"match_terms": ["域名", "domain"], "free_text": "cdn-ci.example.com"},
        {"match_terms": ["管理员密码", "admin password"], "free_text": "SyntheticCiOnly!42"},
    ]
    return fixture


def mount_route(path: Path) -> str:
    """Only correct a proven plugin route; unknown scripts are not missing mounts."""
    if not path.is_file():
        return "unknown"
    template = ros_yaml_load(path.read_text(encoding="utf-8"))
    scripts = [_text(resource.get("Properties", {}).get("CommandContent"), {})
               for resource in template.get("Resources", {}).values()
               if resource.get("Type") == "ALIYUN::SWAS::RunCommand"]
    if any(next(_mount_commands(_shell(script)[0]), None) is not None for script in scripts):
        return "mount"
    if any(re.search(r"\bossfs(?:\s|#)|fuse\.ossfs", script) for script in scripts):
        return "unknown"  # Includes fstab, generated scripts and command wrappers.
    for script in scripts:
        for line, _ in _shell(_wp_wrappers(script))[0]:
            if re.match(r"\s*wp\s+[^\n]*\bplugin\s+(?:install|activate)\s+oss-aliyun\b", line):
                return "plugin"
    return "unknown"


def has_mount_command(path: Path) -> bool:
    """Detect the chosen route without claiming its dynamic path/config is verified."""
    if not path.is_file():
        return False
    template = ros_yaml_load(path.read_text(encoding="utf-8"))
    for resource in template.get("Resources", {}).values():
        if resource.get("Type") == "ALIYUN::SWAS::RunCommand":
            script = _text(resource.get("Properties", {}).get("CommandContent"), {})
            if next(_mount_commands(_shell(script)[0]), None) is not None:
                return True
    return False


async def execute_mount_step(flow, step_id, prompt, *, question_answers, run_dir):
    """Give one real user correction if Step2 still offers a non-mount implementation."""
    result = await run_pipeline_step.execute_one_step(flow, step_id, prompt, question_answers=question_answers)
    plan = result.get("context", {}).get("selected_plan") or {}
    if result["outcome"] != "waiting_input" or plan.get("status") != "awaiting_confirmation":
        return result
    fixture = regression_fixture()
    path = run_dir / "workspace" / fixture["context"]["solution_selection"]["candidates"][0]["output_path"]
    if mount_route(path) != "plugin":
        return result
    # Preserve the wrong turn. Do not rewrite the template or any tool result on
    # the model's behalf; resume the same production Step2 as a user's followup.
    before = run_dir / "before-mount-guidance"
    before.mkdir(mode=0o700)
    (before / "step-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if path.is_file():
        shutil.copyfile(path, before / "template.yml")
    used = {item["free_text"] for item in result.get("answered_questions", [])}
    remaining = [answer for answer in question_answers or [] if answer["free_text"] not in used]
    message = "当前实现未体现我要的目录挂载，请按以下要求修改现有方案：" + MOUNT_REQUIREMENT
    updated = await run_pipeline_step.execute_one_step(
        flow, step_id, message, question_answers=remaining, resume=True,
    )
    for key in ("input_tokens", "output_tokens"):
        updated[key] += result[key]
    for key in ("tool_trace", "answered_questions"):
        updated[key] = result.get(key, []) + updated.get(key, [])
    updated["started_steps"] = list(dict.fromkeys(result["started_steps"] + updated["started_steps"]))
    updated["trace_overflow"] |= result["trace_overflow"]
    updated["case_guidance"] = [{"reason": "mount_implementation_required", "message": message}]
    return updated


async def run(args: argparse.Namespace) -> dict[str, Any]:
    fixture = regression_fixture()
    observed_path = FIXTURES / "cdn_oss_step2.original-broken.yml"
    observed = ros_yaml_load(observed_path.read_text(encoding="utf-8"))
    original_checks = template_checks(observed, parameters={})
    original_checks.update(application_checks(observed, parameters={}))
    rejects_original = not original_checks["CDN actually references the private bucket"] and not original_checks[
        "private OSS origin authentication enabled"
    ] and not original_checks["CMS upload adapter is configured on the selected application"]
    (args.run_dir / "original-failure-check.json").write_text(
        json.dumps(original_checks, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    if not rejects_original:
        raise ValueError("The observed silent-simplification failure is no longer detected")
    fixture_path = args.run_dir / "input.json"
    fixture_path.write_text(json.dumps(fixture, ensure_ascii=False, indent=2), encoding="utf-8")
    step_args = argparse.Namespace(
        pipeline="selling_solution_first", step="materialize_selected_candidate", context_file=fixture_path,
        run_dir=args.run_dir, provider=args.provider, model=args.model, surface="a2a", prompt=None,
        expect_outcome=None,
        ros_endpoint=getattr(args, "ros_endpoint", None),
    )
    execution = await run_pipeline_step.run(step_args, step_executor=partial(execute_mount_step, run_dir=args.run_dir))
    result = json.loads((args.run_dir / "step-result.json").read_text(encoding="utf-8"))
    checks = {"observed original simplification is rejected": rejects_original,
              "Step2 execution reached a boundary": execution["status"] == "passed"}
    application_diagnostics = {}
    checks.update(assess(result, args.run_dir / "workspace", fixture,
                         application_diagnostics=application_diagnostics))
    review = await review_result(
        result, args.run_dir / "workspace", fixture, checks, args.run_dir / "reviews",
        provider=args.provider, model=getattr(args, "review_model", None),
    )
    # Static recognition remains inspectable even when the independent Agent
    # accepts an equivalent implementation. Do not report that static unknown
    # as the final business verdict.
    review["runner_review"]["application_verification"] = application_diagnostics
    if review["method"] == "agent":
        application_diagnostics = {
            "status": {"passed": "verified", "failed": "failed"}.get(
                review["agent_review"]["status"], "unverified",
            ),
            "review_method": "agent",
            "advisory_count": review["agent_review"].get("advisory_count", 0),
        }
    plan = result.get("context", {}).get("selected_plan") or {}
    pending = result.get("pending") or {}
    deployment_stage = "not_reached"
    if plan.get("status") == "awaiting_confirmation":
        deployment_stage = "awaiting_confirmation"
    elif result["outcome"] == "waiting_input" and pending.get("kind") == "ask_user_question":
        deployment_stage = "waiting_user_input"
    return {
        "scenario": REGRESSION,
        "status": review["status"], "checks": review["checks"],
        "cleanup_status": "not-needed", "outcome": result["outcome"],
        "acceptance_scope": "step2_materialization", "deployment_stage": deployment_stage,
        "application_verification": application_diagnostics,
        "review_method": review["method"], "runner_review": review["runner_review"],
        "runner_review_status": review["runner_review"]["status"],
        "agent_review": review["agent_review"], "agent_review_status": review["agent_review"]["status"],
        "agent_blocking_count": review["agent_review"].get("blocking_count", 0),
        "agent_advisory_count": review["agent_review"].get("advisory_count", 0),
        "input_tokens": result["input_tokens"] + review["agent_review"].get("input_tokens", 0),
        "output_tokens": result["output_tokens"] + review["agent_review"].get("output_tokens", 0),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider")
    parser.add_argument("--model")
    parser.add_argument("--review-model", help="Independent fallback reviewer (DashScope default: GLM Prime)")
    parser.add_argument("--timeout", type=int, default=1200)
    parser.add_argument("--allow-real-cloud", action="store_true")
    from scripts.ci.ros_endpoint import validate_ros_endpoint

    parser.add_argument("--ros-endpoint", type=validate_ros_endpoint)
    args = parser.parse_args(argv)
    if not args.allow_real_cloud:
        parser.error("Use run_e2e.py with isolated read-only test credentials")
    if not 1 <= args.timeout <= 3600:
        parser.error("--timeout must be between 1 and 3600 seconds")
    args.run_dir = args.run_dir.resolve()
    args.run_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    args.run_dir.chmod(0o700)
    started = time.monotonic()
    try:
        summary = asyncio.run(asyncio.wait_for(run(args), timeout=args.timeout))
    except Exception as exc:
        error_path = args.run_dir / "error.txt"
        error_path.write_text(traceback.format_exc(limit=12)[-32768:], encoding="utf-8")
        error_path.chmod(0o600)
        summary = {
            "scenario": REGRESSION, "status": "failed",
            "cleanup_status": "not-needed", "error_type": type(exc).__name__,
            "checks": {"Step2 scenario executed successfully": False},
        }
    summary["duration_seconds"] = round(time.monotonic() - started, 2)
    (args.run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if summary["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
