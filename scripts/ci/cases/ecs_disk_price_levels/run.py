#!/usr/bin/env python3
"""Check ESSD pricing against actual Step1 calls and displayed candidate costs."""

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
CASE_NAME = "ssf-step1-ecs-disk-price-levels"
STEP = "solution_planning_and_selection"
sys.path[:0] = [str(REPO), str(REPO / "src")]

from scripts.ci.cases.ecs_disk_price_levels.checks import check_cards  # noqa: E402
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_step_followup_a2a import results  # noqa: E402


async def execute(args: argparse.Namespace) -> dict:
    from scripts.ci import run_pipeline_step

    step = argparse.Namespace(
        pipeline="selling_solution_first",
        step=STEP,
        context_file=CASE_DIR / "fixture.json",
        run_dir=args.run_dir,
        provider=args.provider,
        model=args.model,
        surface="a2a",
        prompt=None,
        expect_outcome="waiting_input",
        ros_endpoint=None,
    )
    execution = await run_pipeline_step.run(step)
    result = json.loads((args.run_dir / "step-result.json").read_text(encoding="utf-8"))
    selection = result["context"].get("solution_selection") or {}
    checks = {
        "Auto Wiki enabled": os.environ.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true",
        "stopped at planning": execution["status"] == "passed"
        and (result["pending"] or {}).get("kind") == "candidate_selection"
        and selection.get("selected_candidate") is None,
    }
    checks.update(check_cards(tool_inputs(args.run_dir), results(args.run_dir), selection.get("candidates") or []))
    return {
        "scenario": CASE_NAME,
        "status": "passed" if all(checks.values()) else "failed",
        "cleanup_status": "not-needed",
        "checks": checks,
        "outcome": result["outcome"],
        "input_tokens": result["input_tokens"],
        "output_tokens": result["output_tokens"],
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
        summary = asyncio.run(asyncio.wait_for(execute(args), timeout=1200))
    except Exception as exc:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        summary = {
            "scenario": CASE_NAME,
            "status": "failed",
            "cleanup_status": "not-needed",
            "checks": {"real planning execution completed": False},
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

    # Register only this case in this process. Shared runner and acceptance policy
    # remain untouched; its isolation, model settings and raw reports are reused.
    run_e2e.CASES += (
        run_e2e.Case(
            CASE_NAME,
            str(Path(__file__).resolve().relative_to(REPO)),
            ("--execute",),
            1230,
            "live",
            live_runner="pipeline_step",
            group="readonly",
        ),
    )
    return run_e2e.main(["--case", CASE_NAME, *argv])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
