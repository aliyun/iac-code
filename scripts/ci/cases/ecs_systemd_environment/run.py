"""Check an ECS plan revision and its selected form without starting deployment."""

import argparse
import asyncio
import json
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[3]), str(HERE.parents[3] / "src")]
from scripts.ci.cases.ecs_systemd_environment.checks import delivery, plan_checks  # noqa: E402

CASE = "ssf-step1-ecs-systemd-environment"
STEP = "solution_planning_and_selection"


async def execute(args):
    from contextlib import aclosing

    from iac_code.pipeline.engine.events import PipelineEvent, PipelineEventType
    from iac_code.pipeline.engine.ui_contract import encode_selected_candidate
    from iac_code.services.wiki_auto_search import enabled
    from scripts.ci import run_pipeline_step

    args.pipeline = "selling_solution_first"
    args.step = STEP
    args.surface = "a2a"
    args.prompt = args.ros_endpoint = None
    args.context_file = HERE / "fixture.json"
    args.expect_outcome = "waiting_input"
    selected = {}

    async def through_choice(flow, step_id, prompt, *, question_answers):
        result = await run_pipeline_step.execute_one_step(flow, step_id, prompt, question_answers=question_answers)
        plan = result["context"].get("solution_selection") or {}
        candidates = plan.get("candidates") or []
        if result["outcome"] == "waiting_input" and plan.get("status") == "awaiting_selection" and len(candidates) == 1:
            choice = encode_selected_candidate(candidates[0]["name"], 0)
            async with aclosing(flow.resume(choice)) as events:
                async for event in events:
                    if isinstance(event, PipelineEvent):
                        if event.type == PipelineEventType.STEP_COMPLETED and event.step_id == step_id:
                            selected.update(event.data["conclusion"])
                            break
                        if event.type in {
                            PipelineEventType.USER_INPUT_REQUIRED,
                            PipelineEventType.STEP_FAILED,
                            PipelineEventType.PIPELINE_ERROR,
                        } or (event.type == PipelineEventType.STEP_STARTED and event.step_id != step_id):
                            break
        return result

    execution = await run_pipeline_step.run(args, step_executor=through_choice)
    plan = (
        json.loads((args.run_dir / "step-result.json").read_text(encoding="utf-8"))["context"].get("solution_selection")
        or {}
    )
    (args.run_dir / "selected.json").write_text(json.dumps(selected, ensure_ascii=False), encoding="utf-8")
    wiki = delivery(args.run_dir / "projects")
    checks = {
        **execution["checks"],
        "Auto Wiki enabled": enabled(),
        "reader rule before proposal": any(wiki.values()),
        **plan_checks(plan, selected),
    }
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
