#!/usr/bin/env python3
"""Run the original CDN + SWAS + private OSS Step2 regression through shared CI."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import traceback
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[4]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
sys.path[:0] = [str(REPO), str(REPO / "src")]

from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load  # noqa: E402
from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.cdn_oss_step2.application_checks import application_checks  # noqa: E402
from scripts.ci.cases.cdn_oss_step2.checks import assess, template_checks  # noqa: E402

REGRESSION = "materialize-boundary/cdn-topology"


def regression_fixture() -> dict[str, Any]:
    fixture = run_pipeline_step.load_fixture(FIXTURES / "cdn_oss_step2.json")
    fixture["question_answers"] = [
        {
            "match_terms": ["静态资源域名", "静态资源加速域名", "静态域名", "static domain", "static cdn"],
            "free_text": (
                "站点和静态资源共用一个 CDN 加速域名 cdn-ci.example.com，"
                "请按请求路径分别回源服务器和 OSS，不增加另一个域名。"
            ),
        },
        {"match_terms": ["域名", "domain"], "free_text": "cdn-ci.example.com"},
        {"match_terms": ["管理员密码", "admin password"], "free_text": "SyntheticCiOnly!42"},
    ]
    return fixture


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
    execution = await run_pipeline_step.run(step_args)
    result = json.loads((args.run_dir / "step-result.json").read_text(encoding="utf-8"))
    checks = {"observed original simplification is rejected": rejects_original,
              "Step2 execution reached a boundary": execution["status"] == "passed"}
    application_diagnostics = {}
    checks.update(assess(result, args.run_dir / "workspace", fixture,
                         application_diagnostics=application_diagnostics))
    plan = result.get("context", {}).get("selected_plan") or {}
    pending = result.get("pending") or {}
    deployment_stage = "not_reached"
    if plan.get("status") == "awaiting_confirmation":
        deployment_stage = "awaiting_confirmation"
    elif result["outcome"] == "waiting_input" and pending.get("kind") == "ask_user_question":
        deployment_stage = "waiting_user_input"
    return {
        "scenario": REGRESSION,
        "status": "passed" if all(checks.values()) else "failed", "checks": checks,
        "cleanup_status": "not-needed", "outcome": result["outcome"],
        "acceptance_scope": "step2_materialization", "deployment_stage": deployment_stage,
        "application_verification": application_diagnostics,
        "input_tokens": result["input_tokens"], "output_tokens": result["output_tokens"],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider")
    parser.add_argument("--model")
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
