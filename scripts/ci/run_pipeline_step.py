#!/usr/bin/env python3
"""Run one production pipeline step with explicit, isolated upstream conclusions."""

from __future__ import annotations

import argparse
import asyncio
import copy
import json
import os
import re
import sys
import time
import traceback
import uuid
from contextlib import aclosing
from pathlib import Path, PurePosixPath
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / "src")]
PIPELINES = REPO / "src/iac_code/pipeline"
OUTCOMES = ("completed", "waiting_input", "rollback", "permission_required", "failed")
LOCAL_TOOLS = ("read_file", "glob", "grep", "web_fetch", "web_search", "write_file", "edit_file")
DENIED_TOOLS = ("bash", "ros_deploy", "ros_stack", "ros_stack_instances")


def pipeline_directory(name: str) -> Path:
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError("Use a bundled pipeline name")
    directory = PIPELINES / name
    if not (directory / "pipeline.yaml").is_file():
        raise ValueError("Unknown bundled pipeline")
    return directory


def load_fixture(path: Path | None) -> dict[str, Any]:
    if path and path.stat().st_size > 1024**2:
        raise ValueError("Step fixture exceeds 1 MiB")
    value = json.loads(path.read_text(encoding="utf-8")) if path else {}
    if not isinstance(value, dict) or set(value) - {"context", "prompt", "files", "question_answers"}:
        raise ValueError("Step fixture accepts context, prompt, files and question_answers only")
    context, files = value.get("context", {}), value.get("files", {})
    if not isinstance(context, dict) or not isinstance(files, dict):
        raise ValueError("Fixture context and files must be objects")
    if "prompt" in value and not isinstance(value["prompt"], str):
        raise ValueError("Fixture prompt must be text")
    answers = value.get("question_answers", [])
    if not isinstance(answers, list) or len(answers) > 10:
        raise ValueError("Fixture question_answers must be a list of at most ten replies")
    for answer in answers:
        if (not isinstance(answer, dict) or set(answer) != {"match_terms", "free_text"}
                or not isinstance(answer["match_terms"], list) or not 1 <= len(answer["match_terms"]) <= 10
                or not all(isinstance(term, str) and 1 <= len(term.strip()) <= 100 for term in answer["match_terms"])
                or not isinstance(answer["free_text"], str) or not 1 <= len(answer["free_text"]) <= 2000):
            raise ValueError("Fixture replies require bounded match_terms and free_text")
    for name, content in files.items():
        parts = PurePosixPath(name)
        if (not parts.parts or parts.is_absolute() or ".." in parts.parts or "\\" in name or ":" in name
                or not isinstance(content, str)):
            raise ValueError("Fixture files must be relative workspace text files")
    return value


def seed_step(flow: Any, step_id: str, conclusions: dict[str, Any]) -> None:
    """Use the real context/state machine; never execute or fabricate prior steps."""
    steps = flow._loaded.steps
    step = next((s for s in steps if s.step_id == step_id), None)
    if step is None:
        raise ValueError("Unknown or disabled pipeline step")
    dependencies = flow._loaded.context_dependencies
    if set(conclusions) - set(dependencies):
        raise ValueError("Fixture contains an unknown context field")
    required: set[str] = set()

    def visit(field: str) -> None:
        for upstream in dependencies.get(field, []):
            if upstream not in required:
                required.add(upstream)
                visit(upstream)

    visit(step.conclusion_field)
    if any(conclusions.get(field) is None for field in required):
        raise ValueError("Fixture lacks required upstream conclusions")
    seeded: set[str] = set()

    def seed(field: str) -> None:
        if field in seeded:
            return
        for upstream in dependencies.get(field, []):
            if upstream in conclusions:
                seed(upstream)
        flow.context.set_conclusion(field, copy.deepcopy(conclusions[field]))
        seeded.add(field)

    for field in conclusions:
        seed(field)
    flow.state_machine.jump_to(step_id)


async def execute_one_step(
    flow: Any,
    step_id: str,
    prompt: str | None,
    *,
    question_answers: list[dict[str, Any]] | None = None,
    resume: bool = False,
) -> dict[str, Any]:
    """Close the stream at a target boundary, before a successor/rollback target can run."""
    from iac_code.pipeline.engine.events import PipelineEvent, PipelineEventType
    from iac_code.types.stream_events import (
        AskUserQuestionEvent,
        CloudResourceSelectionEvent,
        MessageEndEvent,
        PermissionRequestEvent,
        ToolResultEvent,
        ToolUseEndEvent,
    )

    outcome = "failed"
    pending = None
    started_steps = []
    initial_rollbacks = flow.state_machine.rollback_count
    tool_trace: list[dict[str, Any]] = []
    tool_calls: dict[str, dict[str, Any]] = {}
    remaining_answers = copy.deepcopy(question_answers or [])
    answered_questions: list[dict[str, str]] = []
    trace_overflow = False
    input_tokens = output_tokens = 0
    # A step entered from upstream conclusions has no new user message. A synthetic
    # prompt would bypass the production Auto Wiki seed.
    if resume:
        if prompt is None:
            raise ValueError("Resuming a step requires a reply")
        stream = flow.resume(prompt)
    elif prompt is None:
        stream = flow._continue_from_current()
    else:
        stream = flow.run(prompt)
    async with aclosing(stream) as events:
        async for event in events:
            if isinstance(event, ToolUseEndEvent):
                if len(tool_trace) >= 512:
                    trace_overflow = True
                else:
                    # Keep provenance without duplicating template bodies, API responses or secrets.
                    call = {"name": event.name, "is_error": None}
                    for key in ("path", "file_path", "template_url", "resource_type", "resource_type_name"):
                        value = event.input.get(key)
                        if isinstance(value, str):
                            call[key] = value[:4096]
                    tool_trace.append(call)
                    tool_calls[event.tool_use_id] = call
            if isinstance(event, ToolResultEvent) and event.tool_use_id in tool_calls:
                tool_calls[event.tool_use_id]["is_error"] = event.is_error
            if isinstance(event, MessageEndEvent):
                input_tokens += event.usage.total_input_tokens
                output_tokens += event.usage.output_tokens
            if isinstance(event, AskUserQuestionEvent):
                await flow.persist_pending_ask_user_question(event)
                matched = next(
                    (item for item in remaining_answers
                     if any(term.casefold() in event.question.casefold() for term in item["match_terms"])), None,
                )
                if (matched is not None and event.allow_free_text and event.response_future is not None
                        and not event.response_future.done()):
                    answer = {"selected_id": "", "selected_label": "", "free_text": matched["free_text"]}
                    await flow.persist_pending_ask_user_question_answer(event.tool_use_id, answer)
                    flow.acknowledge_pending_ask_user_question(event.tool_use_id)
                    event.response_future.set_result(answer)
                    answered_questions.append({"tool_use_id": event.tool_use_id, "question": event.question,
                                               "free_text": matched["free_text"]})
                    remaining_answers.remove(matched)
                    continue
                outcome, pending = "waiting_input", {"kind": "ask_user_question", "question": event.question}
                break
            if isinstance(event, (PermissionRequestEvent, CloudResourceSelectionEvent)):
                outcome = "permission_required" if isinstance(event, PermissionRequestEvent) else "waiting_input"
                pending = {"kind": "permission" if outcome == "permission_required" else "resource_selection"}
                break
            if not isinstance(event, PipelineEvent):
                continue
            if event.type == PipelineEventType.STEP_STARTED:
                started_steps.append(event.step_id)
                if event.step_id != step_id:
                    raise RuntimeError("A different top-level step started")
            if event.type == PipelineEventType.ROLLBACK_TRIGGERED:
                outcome, pending = "rollback", copy.deepcopy(event.data)
                break
            if event.type in {PipelineEventType.STEP_FAILED, PipelineEventType.PIPELINE_ERROR,
                              PipelineEventType.BACKUP_BLOCKED}:
                break
            if event.type == PipelineEventType.STEP_COMPLETED and event.step_id == step_id:
                outcome = "completed"
                # A manual-confirmation step emits STEP_COMPLETED before USER_INPUT_REQUIRED.
                # An auto-advancing step has already advanced its state before this event.
                state = flow.state_machine
                if state.rollback_count > initial_rollbacks:
                    continue  # ROLLBACK_TRIGGERED follows STEP_COMPLETED.
                if state.is_complete or state.current_step.step_id != step_id or state.current_step.auto_advance:
                    break
            if event.type == PipelineEventType.PIPELINE_COMPLETED:
                break
            if event.type == PipelineEventType.USER_INPUT_REQUIRED and event.step_id == step_id:
                outcome, pending = "waiting_input", copy.deepcopy(event.data)
                break
    return {"outcome": outcome, "started_steps": started_steps, "pending": pending,
            "context": flow.context.snapshot(), "input_tokens": input_tokens, "output_tokens": output_tokens,
            "tool_trace": tool_trace, "trace_overflow": trace_overflow, "answered_questions": answered_questions}


def configure_permissions(config_dir: Path) -> None:
    """Do not inherit broad permissions from the copied test settings."""
    import yaml

    path = config_dir / "settings.yml"
    settings = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    settings["permissions"] = {
        "mode": "default",
        "allow": list(LOCAL_TOOLS),
        "deny": list(DENIED_TOOLS),
    }
    path.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding="utf-8")


async def run(args: argparse.Namespace, *, step_executor: Any = None) -> dict[str, Any]:
    from iac_code.config import get_active_provider_key, get_provider_config
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner
    from iac_code.services.agent_factory import AgentFactoryOptions, create_agent_runtime
    from iac_code.services.permissions.loader import load_permission_context
    from iac_code.services.session_storage import SessionStorage

    config_dir = Path(os.environ["IAC_CODE_CONFIG_DIR"]).resolve()
    if not config_dir.is_relative_to(args.run_dir):
        raise ValueError("Use the CI dispatcher with an isolated configuration")
    configure_permissions(config_dir)
    fixture = load_fixture(args.context_file)
    prompt = args.prompt or fixture.get("prompt") or None
    if prompt is None and not fixture.get("context"):
        prompt = f"请完成当前步骤：{args.step}。"
    workspace = args.run_dir / "workspace"
    workspace.mkdir(mode=0o700)
    for name, content in fixture.get("files", {}).items():
        destination = workspace / name
        destination.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        destination.write_text(content, encoding="utf-8")
    provider = args.provider or get_active_provider_key()
    if not provider:
        raise ValueError("No configured LLM provider")
    config = get_provider_config(provider)
    model = args.model or config.get("model")
    if not model:
        raise ValueError("No configured LLM model")
    os.environ["IAC_CODE_CONFIG_BACKUP_DIR"] = str(args.run_dir / "backup")
    os.environ["IAC_CODE_TELEMETRY_LOCAL_ONLY"] = "1"
    runtime = create_agent_runtime(AgentFactoryOptions(
        model=model, cwd=str(workspace), disable_external_services=True,
        provider_key_override=provider, provider_config_override={**config, "modelFallbackEnabled": False},
        cli_permission_mode="default", resource_selector_enabled=True,
    ))
    ros_requests: list[dict[str, str]] = []
    if getattr(args, "ros_endpoint", None):
        from scripts.ci.ros_endpoint import RosEndpointResolver

        runtime.aliyun_services.endpoint_resolver = RosEndpointResolver(
            runtime.aliyun_services.endpoint_resolver, args.ros_endpoint, ros_requests,
        )
    try:
        permission = load_permission_context(str(workspace), cli_mode="default")
        permission.allow_rules = {"cli_arg": list(LOCAL_TOOLS)}
        permission.deny_rules["cli_arg"] = list(DENIED_TOOLS)
        flow = PipelineRunner(
            pipeline_dir=pipeline_directory(args.pipeline), provider_manager=runtime.provider_manager,
            base_tool_registry=runtime.tool_registry, session_storage=SessionStorage(args.run_dir / "projects"),
            session_id="pipeline-step-e2e-" + uuid.uuid4().hex, cwd=str(workspace), surface=args.surface,
            permission_context_getter=lambda: permission,
            aliyun_delegated_executor_factory=runtime.aliyun_services.delegated_executor_factory,
        )
        seed_step(flow, args.step, fixture.get("context", {}))
        execute = step_executor or execute_one_step
        result = await execute(flow, args.step, prompt, question_answers=fixture.get("question_answers"))
    finally:
        await runtime.aclose()
        if getattr(args, "ros_endpoint", None):
            (args.run_dir / "ros-routing.json").write_text(json.dumps(ros_requests, indent=2), encoding="utf-8")
    (args.run_dir / "step-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    checks = {
        "only requested top-level step started": result["started_steps"] == [args.step],
        "step reached an execution boundary": result["outcome"] != "failed",
        "expected outcome matched": args.expect_outcome is None or result["outcome"] == args.expect_outcome,
    }
    return {"scenario": "pipeline-step", "status": "passed" if all(checks.values()) else "failed",
            "cleanup_status": "not-needed", "checks": checks, "outcome": result["outcome"],
            "input_tokens": result["input_tokens"], "output_tokens": result["output_tokens"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pipeline", required=True)
    parser.add_argument("--step", required=True)
    parser.add_argument("--context-file", type=Path)
    parser.add_argument("--prompt")
    parser.add_argument("--surface", choices=("repl", "web", "a2a", "a2a_rich"), default="a2a")
    parser.add_argument("--expect-outcome", choices=OUTCOMES)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--provider")
    parser.add_argument("--model")
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--allow-real-cloud", action="store_true")
    from scripts.ci.ros_endpoint import validate_ros_endpoint

    parser.add_argument("--ros-endpoint", type=validate_ros_endpoint, help="Override this runtime's ROS endpoint")
    args = parser.parse_args(argv)
    if not args.allow_real_cloud:
        parser.error("Run through run_e2e.py with isolated test credentials")
    if not 0 < args.timeout <= 7200:
        parser.error("--timeout must be between 0 and 7200 seconds")
    pipeline_directory(args.pipeline)
    load_fixture(args.context_file)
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
        summary = {"scenario": "pipeline-step", "status": "failed", "cleanup_status": "not-needed",
                   "checks": {"step execution completed": False}, "error_type": type(exc).__name__}
    summary["duration_seconds"] = round(time.monotonic() - started, 2)
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary), flush=True)
    return 0 if summary["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
