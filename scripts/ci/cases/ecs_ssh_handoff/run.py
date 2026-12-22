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
    TextDeltaEvent,
    ToolResultEvent,
)
from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.ecs_ssh_handoff.scenario import TARGET, compare, fixture, safe_text  # noqa: E402

CASE = "ecs-ssh-handoff-a2a"


async def through_write(flow, step_id, prompt, *, question_answers, target):
    steps = []
    in_tokens = out_tokens = 0
    reads = False
    trace = []
    messages = []
    outcome = "failed"
    async with aclosing(flow.run(prompt)) as events:
        async for event in events:
            if isinstance(event, PipelineEvent) and event.type == PipelineEventType.STEP_STARTED:
                steps.append(event.step_id)
                if event.step_id != step_id:
                    raise RuntimeError("Step2 boundary exceeded")
            if isinstance(event, (AskUserQuestionEvent, CloudResourceSelectionEvent, PermissionRequestEvent)):
                break
            if isinstance(event, TextDeltaEvent):
                messages.append(event.text)
            if isinstance(event, MessageEndEvent):
                in_tokens += event.usage.total_input_tokens
                out_tokens += event.usage.output_tokens
            if not isinstance(event, ToolResultEvent):
                continue
            trace.append([event.tool_name, event.is_error])
            if event.is_error:
                continue
            if event.tool_name == "read_file" and all(
                s in str(event.result)
                for s in ("首次认证方式", "KeyPairName", "本地对应私钥", "确认凭证生效后再 SSH 登录")
            ):
                reads = True
            if (
                event.tool_name in {"write_file", "edit_file"}
                and target.is_file()
                and "TODO" not in target.read_text(encoding="utf-8")
            ):
                outcome = "template_written"
                break
    return {
        "started_steps": steps,
        "outcome": outcome,
        "guide_read": reads,
        "trace": trace,
        "safe_reply": safe_text("".join(messages)),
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
    execution = await run_pipeline_step.run(args, step_executor=partial(through_write, target=target))
    result = json.loads((root / "step-result.json").read_text(encoding="utf-8"))
    checks = {
        "Step2 wrote template": execution["status"] == "passed",
        "Auto Wiki": enabled(),
        "ECS login guide delivered": result["guide_read"],
        "no plaintext credentials in reply": result["safe_reply"],
    }
    if checks["Step2 wrote template"]:
        checks.update(compare(target.read_text(encoding="utf-8")))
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
        checks = asyncio.run(asyncio.wait_for(replay(args), timeout=570))
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        checks = {"Step2 execution": False}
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
