"""Plan a low-cost overseas Wuying desktop for web browsing. Stop at selection."""

import argparse
import asyncio
import json
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[3]), str(HERE.parents[3] / "src")]

from scripts.ci.cases.ecd_internet.checks import candidate_checks, delivery  # noqa: E402

CASE = "ssf-step1-ecd-internet"
STEP = "solution_planning_and_selection"


async def execute(args):
    from iac_code.pipeline.selling_solution_first.tools.show_architecture_plan_tool import render_architecture_graph
    from iac_code.services.wiki_auto_search import enabled
    from scripts.ci import run_pipeline_step

    args.pipeline = "selling_solution_first"
    args.step = STEP
    args.surface = "a2a"
    args.prompt = args.ros_endpoint = None
    args.context_file = HERE / "fixture.json"
    args.expect_outcome = "waiting_input"
    execution = await run_pipeline_step.run(args)
    data = json.loads((args.run_dir / "step-result.json").read_text(encoding="utf-8"))
    selection = data.get("context", {}).get("solution_selection") or {}
    choices = selection.get("candidates") or []
    options = selection.get("options") or []
    wiki = delivery(args.run_dir / "projects")
    checks = {
        "Step 1 reached selection": execution["status"] == "passed" and selection.get("status") == "awaiting_selection",
        "one selectable plan": len(choices) == len(options) == 1,
        "Auto Wiki enabled": enabled(),
        "regional restriction delivered before proposal": any(wiki.values()),
    }
    if checks["one selectable plan"]:
        # The renderer can fold a group and suppress its internal edge labels.
        diagram = render_architecture_graph(choices[0]["topology_graph"])[0]
        checks.update(candidate_checks(choices[0], options[0], diagram))
    return {**execution, "checks": checks, "wiki": wiki}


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
        summary = asyncio.run(asyncio.wait_for(execute(args), timeout=900))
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
