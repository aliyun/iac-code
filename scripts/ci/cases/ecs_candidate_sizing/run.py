#!/usr/bin/env python3
"""Replay a minimum-size ECS request through planning and confirmation, without deploying."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
CASE_DIR = Path(__file__).resolve().parent
CASE_NAME = "ssf-ecs-candidate-sizing"
STEP = "solution_planning_and_selection"
CONFIRM = "materialize_selected_candidate"
sys.path[:0] = [str(REPO), str(REPO / "src")]

from iac_code.pipeline.engine.ui_contract import encode_selected_candidate  # noqa: E402
from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load  # noqa: E402
from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.ecs_candidate_sizing.checks import (  # noqa: E402
    TARGET,
    card_matches,
    lookup_evidence,
    sizing_matches,
    template_type,
)
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_step_followup_a2a import results  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402


async def execute(args: argparse.Namespace, capture: ObserveCapture) -> dict:
    root = args.run_dir
    checks = {"Auto Wiki enabled": os.environ.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true"}

    async def through_confirmation(flow, step_id, prompt, *, question_answers):
        first = await run_pipeline_step.execute_one_step(flow, step_id, prompt, question_answers=question_answers)
        calls, outcomes = tool_inputs(root), results(root)
        from iac_code.services.telemetry import flush_telemetry

        await asyncio.to_thread(flush_telemetry)
        checks.update(lookup_evidence(calls, outcomes, capture.store.records()))
        details = [
            c["input"]
            for c in calls
            if c["name"] == "show_candidate_detail" and outcomes.get(c["id"], {}).get("is_error") is False
        ]
        candidates = (first["context"].get("solution_selection") or {}).get("candidates") or []
        checks["displayed details agree with the target"] = bool(details) and all(map(card_matches, details))
        checks["single candidate matches inventory"] = len(candidates) == 1 and card_matches(candidates[0])
        if first["outcome"] != "waiting_input" or len(candidates) != 1:
            return first

        choice = encode_selected_candidate(candidates[0]["name"], 0)
        final = await run_pipeline_step.execute_one_step(
            flow,
            CONFIRM,
            choice,
            resume=True,
            question_answers=question_answers,
        )
        (root / "confirmation.json").write_text(json.dumps(final, ensure_ascii=False), encoding="utf-8")
        return first

    step = argparse.Namespace(
        pipeline="selling_solution_first",
        step=STEP,
        context_file=CASE_DIR / "fixture.json",
        run_dir=root,
        provider=args.provider,
        model=args.model,
        surface="a2a",
        prompt=None,
        expect_outcome="waiting_input",
        ros_endpoint=None,
    )
    execution = await run_pipeline_step.run(step, step_executor=through_confirmation)
    checks["planning reached selection"] = execution["status"] == "passed"
    confirmation_file = root / "confirmation.json"
    if not confirmation_file.is_file():
        return {
            "scenario": CASE_NAME,
            "status": "failed",
            "checks": {**checks, "reached confirmation": False},
            "cleanup_status": "not-needed",
        }
    final = json.loads(confirmation_file.read_text(encoding="utf-8"))
    pending = final["pending"] or {}
    plan = final["context"].get("selected_plan") or {}
    choice = (final["context"].get("solution_selection") or {}).get("selected_candidate") or {}
    checks["selection retained"] = card_matches(choice)
    checks["stopped before deployment"] = (
        final["started_steps"] == [CONFIRM]
        and final["outcome"] == "waiting_input"
        and pending.get("kind") == "deployment_confirmation"
        and plan.get("status") == "awaiting_confirmation"
    )
    checks["confirmation has no conflicting size"] = sizing_matches(pending.get("solution_summary", ""), required=False)
    path = (root / "workspace" / choice.get("output_path", "")).resolve()
    template = {}
    if path.is_relative_to((root / "workspace").resolve()) and path.is_file():
        template = ros_yaml_load(path.read_text(encoding="utf-8"))
    checks["final ECS type with confirmation parameters"] = template_type(
        template, pending.get("effective_deployment_parameters") or {}
    ) == [TARGET]
    return {
        "scenario": CASE_NAME,
        "status": "passed" if all(checks.values()) else "failed",
        "cleanup_status": "not-needed",
        "checks": checks,
        "outcome": final["outcome"],
        "input_tokens": final["input_tokens"] + execution["input_tokens"],
        "output_tokens": final["output_tokens"] + execution["output_tokens"],
    }


def child_main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider")
    parser.add_argument("--model")
    parser.add_argument("--allow-real-cloud", action="store_true")
    args = parser.parse_args(argv)
    if not args.allow_real_cloud:
        parser.error("Run through this case's CI entry point with isolated test credentials")
    args.run_dir = args.run_dir.resolve()
    started = time.monotonic()
    summary: dict
    try:
        with ObserveCapture(args.run_dir / "telemetry") as capture:
            os.environ.update(capture.env)
            os.environ["OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT"] = "SPAN_ONLY"
            summary = asyncio.run(asyncio.wait_for(execute(args, capture), timeout=1200))
    except Exception as exc:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        summary = {
            "scenario": CASE_NAME,
            "status": "failed",
            "cleanup_status": "not-needed",
            "checks": {"planning and confirmation completed": False},
            "error_type": type(exc).__name__,
        }
    summary["duration_seconds"] = round(time.monotonic() - started, 2)
    (args.run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if summary["status"] == "passed" else 1


def main(argv: list[str]) -> int:
    if "--execute" in argv:
        return child_main([arg for arg in argv if arg != "--execute"])
    from scripts.ci import run_e2e

    return run_e2e.main(["--case", CASE_NAME, *argv])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
