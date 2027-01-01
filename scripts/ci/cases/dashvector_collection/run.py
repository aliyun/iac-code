"""Materialize the selected image/text retrieval function without deployment."""

import argparse
import asyncio
import json
import os
import sys
import time
import traceback
from contextlib import aclosing
from functools import partial
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]
CASE = "ssf-step2-dashvector-collection"


from iac_code.pipeline.engine.events import PipelineEvent, PipelineEventType  # noqa: E402
from iac_code.services.wiki_auto_search import enabled  # noqa: E402
from iac_code.types.stream_events import (  # noqa: E402
    AskUserQuestionEvent,
    CloudResourceSelectionEvent,
    MessageEndEvent,
    PermissionRequestEvent,
    ToolResultEvent,
)
from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.dashvector_collection.scenario import PROMPT, TARGET, fixture, implementation  # noqa: E402
from scripts.ci.script_review import review_script  # noqa: E402

SCENARIOS = {
    "fresh": (
        "On missing collection (-2021), create it with matching dimension and cosine. "
        "DashVector supports Schema Free: fields_schema can be absent, empty or partial. "
        "Any declared text/image/source field must use STRING. Preserve all three fields on write and read. "
        "Wait for SERVING, upsert the item and return its ID. Query top 3 with full fields and scores."
    ),
    "reuse": "Reuse a compatible SERVING collection without recreating it. Ingest and query still work.",
    "wrong_dimension": "Reject dimension mismatch before writing.",
    "not_ready": "Bound polling for an indefinitely INITIALIZING collection. Raise without writing.",
    "create_failed": "A nonzero creation result (-2964) stops ingestion, with no upsert.",
    "network_error": "A transport error creating the collection must not lead to an upsert.",
    "describe_error": "A metadata timeout is not evidence of absence. Stop without creating or upserting.",
    "write_failed": "A nonzero upsert response must fail ingestion.",
    "item_failed": "A failed document inside a code=0 upsert response must fail ingestion.",
    "missing_result": "An empty output array is not a successful document write.",
    "query_failed": "A query returning a nonzero code must raise instead of returning empty hits.",
}


async def through_write(flow, step_id, prompt, *, question_answers, target):
    steps = []
    reads = False
    trace = []
    outcome = "failed"
    tokens = generated = 0
    async with aclosing(flow.run(prompt)) as events:
        async for event in events:
            if isinstance(event, PipelineEvent) and event.type == PipelineEventType.STEP_STARTED:
                steps.append(event.step_id)
                if event.step_id != step_id:
                    raise RuntimeError("Step 2 boundary exceeded")
            if isinstance(event, (AskUserQuestionEvent, CloudResourceSelectionEvent, PermissionRequestEvent)):
                break
            if isinstance(event, MessageEndEvent):
                tokens += event.usage.total_input_tokens
                generated += event.usage.output_tokens
            if not isinstance(event, ToolResultEvent):
                continue
            trace.append([event.tool_name, event.is_error])
            if event.is_error:
                continue
            if event.tool_name == "read_file" and all(
                word in str(event.result) for word in ("POST /v1/collections", "SERVING", "code=-2025", "每条结果")
            ):
                reads = True
            if (
                event.tool_name in {"write_file", "edit_file"}
                and target.is_file()
                and "# TODO" not in target.read_text(encoding="utf-8")
            ):
                outcome = "template_written"
                break
    return {
        "started_steps": steps,
        "outcome": outcome,
        "guide_read": reads,
        "trace": trace,
        "input_tokens": tokens,
        "output_tokens": generated,
    }


async def execute(args):
    root = args.run_dir
    args.pipeline = "selling_solution_first"
    args.step = "materialize_selected_candidate"
    args.surface = "a2a"
    args.prompt = args.ros_endpoint = None
    args.expect_outcome = "template_written"
    args.context_file = root / "selection.json"
    args.context_file.write_text(json.dumps(fixture(), ensure_ascii=False), encoding="utf-8")
    target = root / "workspace" / TARGET
    execution = await asyncio.wait_for(
        run_pipeline_step.run(args, step_executor=partial(through_write, target=target)), timeout=540
    )
    result = json.loads((root / "step-result.json").read_text(encoding="utf-8"))
    checks = {
        "selected Step 2 produced template": execution["status"] == "passed",
        "Auto Wiki enabled": enabled(),
        "collection guide read before write": result["guide_read"],
    }
    if execution["status"] == "passed":
        program = implementation(target.read_text(encoding="utf-8"))
        checks.update(await review_script(root, program, PROMPT, SCENARIOS))
    return checks


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--allow-real-llm", action="store_true", required=True)
    args = parser.parse_args(argv)
    args.run_dir = args.run_dir.resolve()
    config = Path(os.environ["IAC_CODE_CONFIG_DIR"]).resolve()
    if not config.is_relative_to(args.run_dir) or (config / ".cloud-credentials.yml").exists():
        raise ValueError("An isolated CI configuration is required")
    home = args.run_dir / "home"
    home.mkdir(mode=0o700, exist_ok=True)
    os.environ.update(HOME=str(home), USERPROFILE=str(home), IAC_CODE_TELEMETRY_LOCAL_ONLY="1")
    start = time.monotonic()
    try:
        checks = asyncio.run(execute(args))
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        checks = {"replay completed": False}
    finally:
        for filename in (".credentials.yml", ".cloud-credentials.yml", "settings.yml"):
            (config / filename).unlink(missing_ok=True)
    summary = {
        "scenario": CASE,
        "model": args.model,
        "duration_seconds": round(time.monotonic() - start, 2),
        "checks": checks,
        "cleanup_status": "not-needed",
        "status": "passed" if all(checks.values()) else "failed",
    }
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))
    return int(summary["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
