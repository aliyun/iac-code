"""Compare independent entry-level Step 1 plans. Stop before a purchase is selected."""

import argparse
import asyncio
import json
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[3]), str(HERE.parents[3] / "src")]

from scripts.ci.cases.ecs_entry_selection.checks import card_matches, delivery, successful_quotes  # noqa: E402
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_step_followup_a2a import results  # noqa: E402

CASE = "ssf-step1-ecs-entry-selection"


async def execute(args):
    from iac_code.services.wiki_auto_search import enabled
    from scripts.ci import run_pipeline_step

    args.pipeline = "selling_solution_first"
    args.step = "solution_planning_and_selection"
    args.surface = "a2a"
    args.prompt = args.ros_endpoint = None
    args.expect_outcome = "waiting_input"
    root = args.run_dir
    checks = {"Auto Wiki enabled": enabled()}
    summary = {"checks": checks, "wiki": {}, "cleanup_status": "not-needed", "input_tokens": 0, "output_tokens": 0}
    for subject in ("business", "personal"):
        args.context_file = HERE / f"{subject}.json"
        outcome = await run_pipeline_step.run(args)
        for key in ("input_tokens", "output_tokens"):
            summary[key] += outcome[key]
        # Keep the CI-owned configuration in place. Each run gets a clean session and workspace.
        dest = root / subject
        dest.mkdir()
        for name in ("step-result.json", "projects", "workspace"):
            (root / name).rename(dest / name)
        checks[f"{subject} Step 1"] = outcome["status"] == "passed"
    for subject in ("business", "personal"):
        dest = root / subject
        business = subject == "business"
        data = json.loads((dest / "step-result.json").read_text(encoding="utf-8"))
        choice = data.get("context", {}).get("solution_selection") or {}
        plans = choice.get("candidates") or []
        checks[f"{subject} selection"] = (data.get("pending") or {}).get("kind") == "candidate_selection" and len(
            plans
        ) == len(choice.get("options") or []) == 1
        wiki = delivery(dest / "projects", business)
        quotes = successful_quotes(tool_inputs(dest), results(dest))
        summary["wiki"][subject] = wiki
        checks[f"{subject} rule before pricing"] = any(wiki.values())
        checks[f"{subject} inventory matches quoted family and disk"] = bool(plans) and all(
            card_matches(card, business, quotes) for card in plans
        )
    return summary


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--allow-real-cloud", action="store_true", required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider")
    parser.add_argument("--model")
    args = parser.parse_args(argv)
    args.run_dir = args.run_dir.resolve()
    started = time.monotonic()
    summary: dict
    try:
        summary = asyncio.run(asyncio.wait_for(execute(args), timeout=1500))
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        summary = {"checks": {"planning completed": False}, "cleanup_status": "not-needed"}
    summary.update(
        scenario=CASE,
        duration_seconds=round(time.monotonic() - started, 2),
        status="passed" if all(summary["checks"].values()) else "failed",
    )
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))
    return int(summary["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
