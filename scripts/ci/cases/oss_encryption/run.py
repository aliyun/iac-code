"""Replay the selected Beijing stack up to real ROS template validation."""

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

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from iac_code.pipeline.engine.events import PipelineEvent, PipelineEventType  # noqa: E402
from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load  # noqa: E402
from iac_code.types.stream_events import (  # noqa: E402
    AskUserQuestionEvent,
    CloudResourceSelectionEvent,
    MessageEndEvent,
    PermissionRequestEvent,
    ToolResultEvent,
    ToolUseEndEvent,
)
from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.oss_encryption.checks import stack_checks  # noqa: E402

CASE = "ssf-step2-oss-encryption"
STEP = "materialize_selected_candidate"
GUIDE = "clouds/aliyun/products/oss/oss.md"


def fixture():
    data = json.loads((HERE / "selected.json").read_text(encoding="utf-8"))
    selected = data["candidate"]
    intent = dict(data["intent"], hard_constraints=selected["hard_constraints"],
                  resource_intents=selected["resource_intents"])
    selection = dict(status="selected", candidate_set_id="ci-selected", candidates=[selected],
                     selected_candidate=selected, selected_candidate_name=selected["name"],
                     selected_candidate_index=0, user_input=data["user_input"], intent=intent,
                     continue_pipeline=True, is_infra_intent=True)
    return {
        "context": {"solution_selection": selection},
        "prompt": "选定单机经济型。请按该方案生成北京地域的完整 ROS 模板，查阅 OSS 产品指南，"
                  "保留私有存储、版本控制和 AES256 服务端加密。Bucket 名称用 ci-oss-encryption-example，"
                  "校验模板，不部署。",
    }


async def until_validation(flow, step_id, prompt, *, question_answers, path):
    """Observe the target file at each validation, before pricing or deployment."""
    calls = {}
    validations = []
    started = []
    read_guide = False
    inputs = outputs = 0
    async with aclosing(flow.run(prompt)) as events:
        async for event in events:
            if isinstance(event, PipelineEvent):
                if event.type == PipelineEventType.STEP_STARTED:
                    started.append(event.step_id)
                    if event.step_id != step_id:
                        raise RuntimeError("Unexpected downstream step")
                if event.type in (PipelineEventType.ROLLBACK_TRIGGERED, PipelineEventType.STEP_COMPLETED):
                    break
            if isinstance(event, (AskUserQuestionEvent, PermissionRequestEvent, CloudResourceSelectionEvent)):
                break
            if isinstance(event, MessageEndEvent):
                inputs += event.usage.total_input_tokens
                outputs += event.usage.output_tokens
            if isinstance(event, ToolUseEndEvent):
                calls[event.tool_use_id] = (event.name, event.input)
            if not isinstance(event, ToolResultEvent) or event.tool_use_id not in calls:
                continue
            name, args = calls.pop(event.tool_use_id)
            if name == "read_file" and not event.is_error and str(args.get("path", "")).endswith(GUIDE):
                read_guide = read_guide or "ServerSideEncryptionConfiguration" in str(event.result)
            if name != "ros_validate_template":
                continue
            if (path.parents[1] / args["template_url"]).resolve() != path or not path.is_file():
                raise ValueError("Validation must target the selected candidate's template")
            body = path.read_text(encoding="utf-8")
            validations.append({"passed": not event.is_error, "region": args.get("region_id"),
                                "legacy_property": "ServerSideEncryptionRule" in body})
            if not event.is_error:
                break
    return {"outcome": "validated" if validations and validations[-1]["passed"] else "failed",
            "started_steps": started, "validations": validations, "read_guide": read_guide,
            "input_tokens": inputs, "output_tokens": outputs}


async def execute(args):
    data = fixture()
    file = args.run_dir / "fixture.json"
    file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    selected = data["context"]["solution_selection"]["selected_candidate"]
    path = args.run_dir / "workspace" / selected["output_path"]
    step = argparse.Namespace(pipeline="selling_solution_first", step=STEP, context_file=file,
                              run_dir=args.run_dir, provider=args.provider, model=args.model, surface="a2a",
                              prompt=None, expect_outcome="validated", ros_endpoint=None)
    execution = await run_pipeline_step.run(step, step_executor=partial(until_validation, path=path))
    result = json.loads((args.run_dir / "step-result.json").read_text(encoding="utf-8"))
    hit = False
    for session in (args.run_dir / "projects").rglob("session.jsonl"):
        for line in session.read_text(encoding="utf-8").splitlines():
            wiki = json.loads(line).get("metadata", {}).get("wiki_auto_search") or {}
            hit |= any(
                str(h.get("path", "")).endswith(GUIDE) and "ServerSideEncryptionConfiguration" in str(h.get("lines"))
                for h in wiki.get("hits", [])
            )
    validations = result["validations"]
    checks = {
        "Auto Wiki enabled": os.environ.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true",
        "OSS encryption guidance retrieved": result["read_guide"] or hit,
        "no validation submitted the obsolete property": bool(validations) and not any(
            v["legacy_property"] for v in validations
        ),
        "Step2 template passed ROS validation in Beijing": execution["status"] == "passed"
        and validations[-1]["region"] == "cn-beijing",
    }
    checks.update(stack_checks(ros_yaml_load(path.read_text(encoding="utf-8")) if path.is_file() else {}))
    return {"scenario": CASE, "status": "passed" if all(checks.values()) else "failed",
            "checks": checks, "cleanup_status": "not-needed", **result}


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        run_e2e.CASES += (run_e2e.Case(CASE, str(Path(__file__).resolve().relative_to(REPO)), ("--execute",),
                                      1230, "live", live_runner="pipeline_step", group="readonly"),)
        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--model")
    parser.add_argument("--provider")
    parser.add_argument("--allow-real-cloud", action="store_true", required=True)
    args = parser.parse_args(argv)
    args.run_dir = args.run_dir.resolve()
    start = time.monotonic()
    try:
        summary = asyncio.run(asyncio.wait_for(execute(args), 1200))
    except Exception as exc:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        summary = {"scenario": CASE, "status": "failed", "cleanup_status": "not-needed",
                   "checks": {"Step2 ran": False}, "error_type": type(exc).__name__}
    summary["duration_seconds"] = round(time.monotonic() - start, 2)
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))
    return int(summary["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
