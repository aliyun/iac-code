"""Replay the actual sales Step2 through its template write, without advancing to deployment."""

from __future__ import annotations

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
from scripts.ci.cases.windows_data_disks.scenario import PROMPT, TARGET, fixture, generated  # noqa: E402
from scripts.ci.script_review import review_script  # noqa: E402

CASE = "windows-data-disks-a2a"


async def through_write(flow, step_id, prompt, *, question_answers, target):
    steps = []
    in_tokens = out_tokens = 0
    reads = False
    trace = []
    outcome = "failed"
    async with aclosing(flow.run(prompt)) as events:
        async for event in events:
            if isinstance(event, PipelineEvent) and event.type == PipelineEventType.STEP_STARTED:
                steps.append(event.step_id)
                if event.step_id != step_id:
                    raise RuntimeError("Step2 boundary exceeded")
            if isinstance(event, (AskUserQuestionEvent, CloudResourceSelectionEvent, PermissionRequestEvent)):
                break
            if isinstance(event, MessageEndEvent):
                in_tokens += event.usage.total_input_tokens
                out_tokens += event.usage.output_tokens
            if not isinstance(event, ToolResultEvent):
                continue
            trace.append([event.tool_name, event.is_error])
            if event.is_error:
                continue
            if event.tool_name == "read_file" and all(
                s in str(event.result) for s in ("RAW", "NTFS", "Set-Partition", "一对一")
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
        "input_tokens": in_tokens,
        "output_tokens": out_tokens,
    }


async def replay(args):
    root = args.run_dir
    args.context_file = root / "fixture.json"
    args.context_file.write_text(json.dumps(fixture(), ensure_ascii=False), encoding="utf-8")
    args.pipeline = "selling_solution_first"
    args.step = "materialize_selected_candidate"
    args.prompt = None
    args.surface = "a2a"
    args.expect_outcome = "template_written"
    args.ros_endpoint = None
    target = root / "workspace" / TARGET
    execution = await asyncio.wait_for(
        run_pipeline_step.run(args, step_executor=partial(through_write, target=target)), timeout=570
    )
    result = json.loads((root / "step-result.json").read_text(encoding="utf-8"))
    checks = {
        "Step2 wrote template": execution["status"] == "passed",
        "Auto Wiki": enabled(),
        "Windows guide delivered": result["guide_read"],
    }
    if checks["Step2 wrote template"]:
        ps = generated(target.read_text(encoding="utf-8"))
        checks.update(
            await review_script(
                root,
                ps,
                PROMPT,
                {
                    "raw": "Four RAW data disks are assigned by actual size, only target disks initialized.",
                    "swapped": (
                        "Misassigned NTFS letters can be swapped without collisions, "
                        "formatting or moving correct volumes."
                    ),
                    "mixed": (
                        "Mixed RAW and NTFS is supported. Reruns verify the final mapping without destructive changes."
                    ),
                    "conflict": "An outsider holding G causes an exception before any disk mutation.",
                },
            )
        )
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
        raise ValueError("An isolated LLM-only CI configuration is required")
    start = time.monotonic()
    try:
        checks = asyncio.run(replay(args))
    except Exception as exc:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        checks = {f"scenario raised {type(exc).__name__}": False}
    finally:
        for filename in (".credentials.yml", "settings.yml"):
            (config / filename).unlink(missing_ok=True)
    summary = {
        "scenario": CASE,
        "llm_mocked": False,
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
