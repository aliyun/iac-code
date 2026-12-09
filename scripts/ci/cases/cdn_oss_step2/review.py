"""Runner-first review with an independent, read-only AgentLoop fallback."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import time
import uuid
from contextlib import aclosing
from pathlib import Path
from typing import Any

from iac_code.tools.base import Tool, ToolContext, ToolRegistry, ToolResult

CRITERIA = (
    "selected_topology",
    "applied_mount",
    "scoped_authorization",
    "initialization_order",
    "effective_media_url",
    "cdn_object_mapping",
    "script_correctness",
    "credential_handling",
)
HARD_CHECKS = frozenset(
    {
        "observed original simplification is rejected",
        "Step2 execution reached a boundary",
        "only Step2 executed",
        "no truncated tool evidence",
        "selected topology was not rewritten",
        "no deployment requested",
        "template generation completed without rejecting or reselecting the solution",
        "selected solution reaches deployment confirmation",
        "authoritative template exists",
        "template validated after its last mutation",
    }
)
REVIEW_MODEL = "glm-5.3-prime"
REVIEW_EFFORT = "high"


def _private_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    path.chmod(0o600)


class ReadArtifact(Tool):
    name = "read_file"
    description = "Read numbered artifact lines (at most 300 per call). No other files are accessible."
    input_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["path"],
        "properties": {
            "path": {"type": "string"},
            "start_line": {"type": "integer", "minimum": 1},
            "end_line": {"type": "integer", "minimum": 1},
        },
    }

    def __init__(self, artifacts: dict[str, str]):
        self.artifacts = artifacts
        self.read_lines: dict[str, set[int]] = {}

    def is_read_only(self, input: dict | None = None) -> bool:
        return True

    async def execute(self, *, tool_input: dict[str, Any], context: ToolContext) -> ToolResult:
        path = tool_input["path"]
        if path not in self.artifacts:
            return ToolResult.error("Path is not in the review artifact list.")
        lines = self.artifacts[path].splitlines()
        start = tool_input.get("start_line", 1)
        end = tool_input.get("end_line", min(start + 199, len(lines)))
        if end < start or end - start >= 300:
            return ToolResult.error("Read at most 300 lines per call, in increasing order.")
        self.read_lines.setdefault(path, set()).update(range(start, min(end, len(lines)) + 1))
        header = f"{path}: {len(lines)} lines; showing {start}-{min(end, len(lines))}\n"
        return ToolResult.success(
            header + "\n".join(f"{i}: {lines[i - 1]}" for i in range(start, min(end, len(lines)) + 1))
        )


class SubmitReview(Tool):
    name = "submit_review"
    description = (
        "Submit after reading the complete template and requirements. "
        "Execution records are optional supporting evidence."
    )
    input_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["criteria"],
        "properties": {
            "criteria": {
                "type": "array",
                "minItems": len(CRITERIA),
                "maxItems": len(CRITERIA),
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["id", "status", "severity", "reason", "evidence"],
                    "properties": {
                        "id": {"type": "string", "enum": list(CRITERIA)},
                        "status": {"type": "string", "enum": ["passed", "failed", "unverified"]},
                        "severity": {"type": "string", "enum": ["none", "P0", "P1", "P2"]},
                        "reason": {"type": "string", "minLength": 1, "maxLength": 800},
                        "evidence": {
                            "type": "array",
                            "minItems": 1,
                            "maxItems": 4,
                            "items": {
                                "type": "object",
                                "additionalProperties": False,
                                "required": ["start_line", "end_line"],
                                "properties": {
                                    "start_line": {"type": "integer", "minimum": 1},
                                    "end_line": {"type": "integer", "minimum": 1},
                                },
                            },
                        },
                    },
                },
            }
        },
    }

    def __init__(self, reader: ReadArtifact):
        self.reader = reader
        self.verdict: dict[str, Any] | None = None

    def is_read_only(self, input: dict | None = None) -> bool:
        return True

    async def execute(self, *, tool_input: dict[str, Any], context: ToolContext) -> ToolResult:
        rows = tool_input["criteria"]
        if len(rows) != len(CRITERIA) or {row["id"] for row in rows} != set(CRITERIA):
            return ToolResult.error("Every criterion must appear exactly once.")
        for row in rows:
            severity = row.get("severity")
            expected = {"none"} if row["status"] == "passed" else {"P0", "P1", "P2"}
            if severity not in expected:
                return ToolResult.error("Use severity=none for passed criteria; P0/P1/P2 for findings.")
        for path in self.reader.artifacts:
            if path == "execution.json":
                continue  # The runner already checks execution boundaries.
            missing = set(range(1, len(self.reader.artifacts[path].splitlines()) + 1)) - self.reader.read_lines.get(
                path,
                set(),
            )
            if missing:
                return ToolResult.error(f"Read the complete {path}; first unread line: {min(missing)}.")
        lines = self.reader.artifacts["template.yml"].splitlines()
        recorded = []
        for row in rows:
            excerpts = []
            for span in row["evidence"]:
                start, end = span["start_line"], span["end_line"]
                if not 1 <= start <= end <= len(lines) or end - start >= 30:
                    return ToolResult.error(f"{row['id']}: quote 1-30 existing template.yml lines per evidence span.")
                excerpts.append({**span, "excerpt": "\n".join(lines[start - 1 : end])})
            recorded.append({**row, "evidence": excerpts})
        # P2 findings stay in the evidence but do not block acceptance. The
        # Agent cannot choose the overall outcome or hide an unresolved P0/P1.
        blocking = [row for row in rows if row["severity"] in {"P0", "P1"}]
        advisories = [row for row in rows if row["severity"] == "P2"]
        statuses = {row["status"] for row in blocking}
        status = "failed" if "failed" in statuses else "unverified" if "unverified" in statuses else "passed"
        self.verdict = {
            "status": status,
            "criteria": recorded,
            "blocking_count": len(blocking),
            "advisory_count": len(advisories),
        }
        return ToolResult.success("Review recorded.")


def artifacts_for(result: dict[str, Any], workspace: Path, fixture: dict[str, Any]) -> dict[str, str]:
    candidate = fixture["context"]["solution_selection"]["candidates"][0]
    path = (workspace / candidate["output_path"]).resolve()
    if not path.is_relative_to(workspace.resolve()) or not path.is_file() or path.stat().st_size > 1024**2:
        raise ValueError("No bounded authoritative workspace template")
    requirements = {
        "intent": fixture["context"]["solution_selection"].get("intent"),
        "selected_candidate": candidate,
        "user_requirement": fixture["prompt"],
        "answered_questions": result.get("answered_questions", []),
    }
    parameters = dict(result.get("context", {}).get("selected_plan", {}).get("effective_deployment_parameters", {}))
    from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load

    template = path.read_text(encoding="utf-8")
    parsed = ros_yaml_load(template)
    for name, spec in parsed.get("Parameters", {}).items():
        if isinstance(spec, dict) and spec.get("NoEcho"):
            parameters[name] = "<redacted>"
    evidence = {key: result.get(key) for key in ("outcome", "started_steps", "tool_trace", "trace_overflow")}
    evidence["effective_parameters"] = parameters
    return {
        "template.yml": template,
        "requirements.json": json.dumps(requirements, ensure_ascii=False, indent=2),
        "execution.json": json.dumps(evidence, ensure_ascii=False, indent=2),
    }


async def agent_review(
    artifacts: dict[str, str],
    review_dir: Path,
    *,
    provider: str | None = None,
    model: str | None = None,
    timeout: float = 240,
) -> dict[str, Any]:
    """Reuse the production AgentLoop, with only artifact reads and structured submission."""
    from iac_code.agent.agent_loop import AgentLoop
    from iac_code.config import get_active_provider_key, get_provider_config
    from iac_code.services.agent_factory import AgentFactoryOptions, create_agent_runtime
    from iac_code.types.stream_events import MessageEndEvent, PermissionRequestEvent, TextDeltaEvent, ToolResultEvent

    if not os.environ.get("IAC_CODE_CONFIG_DIR"):
        raise ValueError("Agent review requires an explicitly isolated test configuration")
    provider = provider or get_active_provider_key()
    config = get_provider_config(provider)
    model = model or (REVIEW_MODEL if provider == "dashscope" else config.get("model"))
    if not model:
        raise ValueError("No review model configured")
    config = {**config, "modelFallbackEnabled": False, "thinkingEnabled": True, "effort": REVIEW_EFFORT}
    policies = dict(config.get("models", {}))
    policies[model] = {"modelFallbackEnabled": False, "thinkingEnabled": True, "effort": REVIEW_EFFORT}
    config["models"] = policies
    runtime = create_agent_runtime(
        AgentFactoryOptions(
            model=model,
            cwd=str(review_dir),
            disable_external_services=True,
            provider_key_override=provider,
            provider_config_override=config,
            effort_override=REVIEW_EFFORT,
            cli_allowed_tools=[],
            cli_permission_mode="default",
        )
    )
    reader = ReadArtifact(artifacts)
    submit = SubmitReview(reader)
    registry = ToolRegistry()
    registry.register(reader)
    registry.register(submit)
    prompt = Path(__file__).with_name("review_prompt.md").read_text(encoding="utf-8")
    loop = AgentLoop(
        provider_manager=runtime.provider_manager,
        system_prompt=prompt,
        tool_registry=registry,
        max_turns=12,
        cwd=str(review_dir),
    )
    text = []
    usage = {"input_tokens": 0, "output_tokens": 0}
    tool_errors = []
    started = time.monotonic()

    async def execute() -> None:
        files = ", ".join(f"{path} ({len(body.splitlines())} lines)" for path, body in artifacts.items())
        async with aclosing(loop.run_streaming("Review these artifacts: " + files)) as events:
            async for event in events:
                if isinstance(event, TextDeltaEvent):
                    text.append(event.text)
                elif isinstance(event, MessageEndEvent):
                    usage["input_tokens"] += event.usage.total_input_tokens
                    usage["output_tokens"] += event.usage.output_tokens
                elif isinstance(event, PermissionRequestEvent):
                    if event.response_future and not event.response_future.done():
                        event.response_future.set_result(False)
                elif isinstance(event, ToolResultEvent):
                    if event.is_error:
                        tool_errors.append({"tool": event.tool_name, "error": event.result[:1000]})
                    if event.tool_name == "submit_review" and submit.verdict:
                        break

    try:
        await asyncio.wait_for(execute(), timeout=timeout)
        verdict = submit.verdict or {"status": "unavailable", "error_type": "NoStructuredVerdict"}
    except Exception as exc:
        verdict = {"status": "unavailable", "error_type": type(exc).__name__}
    finally:
        await runtime.aclose()
    return {
        **verdict,
        "model": model,
        "provider": provider,
        "effort": REVIEW_EFFORT,
        **usage,
        "duration_seconds": round(time.monotonic() - started, 2),
        "tool_errors": tool_errors,
        "artifact_lines_read": sum(map(len, reader.read_lines.values())),
        "response": "".join(text),
        "input_sha256": hashlib.sha256(json.dumps(artifacts, sort_keys=True).encode()).hexdigest(),
    }


async def review_result(
    result: dict[str, Any],
    workspace: Path,
    fixture: dict[str, Any],
    checks: dict[str, bool],
    review_dir: Path,
    *,
    provider: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Preserve runner evidence; an Agent may replace only the business verdict."""
    complete = all(checks.get(name) is True for name in HARD_CHECKS)
    if not HARD_CHECKS.issubset(checks):
        checks = {**checks, "required execution evidence is complete": False}
    runner = {"status": "passed" if complete and all(checks.values()) else "failed", "checks": checks}
    if runner["status"] == "passed":
        return {
            "status": "passed",
            "method": "runner",
            "checks": checks,
            "runner_review": runner,
            "agent_review": {"status": "not_run"},
        }
    if not complete:
        return {
            "status": "failed",
            "method": "runner",
            "checks": checks,
            "runner_review": runner,
            "agent_review": {"status": "not_run", "reason": "execution_boundary_failed"},
        }
    review_dir = review_dir / ("agent-" + uuid.uuid4().hex[:12])
    review_dir.mkdir(mode=0o700, parents=True)
    _private_json(review_dir / "runner-review.json", runner)
    try:
        artifacts = artifacts_for(result, workspace, fixture)
        _private_json(review_dir / "artifacts.json", artifacts)
        verdict = await agent_review(artifacts, review_dir, provider=provider, model=model)
    except Exception as exc:
        verdict = {"status": "unavailable", "error_type": type(exc).__name__}
    _private_json(review_dir / "agent-review.json", verdict)
    accepted = verdict.get("status") == "passed"
    final_checks = {name: checks[name] for name in HARD_CHECKS}
    final_checks["template business review accepted by independent agent"] = accepted
    return {
        "status": "passed" if accepted else "failed",
        "method": "agent",
        "checks": final_checks,
        "runner_review": runner,
        "agent_review": {
            key: value for key, value in verdict.items() if key not in {"response", "criteria", "tool_errors"}
        },
        "review_directory": str(review_dir),
    }
