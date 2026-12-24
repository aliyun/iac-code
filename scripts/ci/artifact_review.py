"""Read-only, evidence-backed review shared across live E2E cases."""

from __future__ import annotations

import asyncio
import copy
import hashlib
import json
import os
import time
from contextlib import aclosing
from pathlib import Path
from typing import Any

from iac_code.tools.base import Tool, ToolContext, ToolRegistry, ToolResult

REVIEW_MODEL = "glm-5.3-prime"
REVIEW_EFFORT = "high"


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
        "Submit after reading the complete artifact and requirements. "
        "Execution records are optional supporting evidence."
    )
    input_schema = {
        "type": "object",
        "additionalProperties": False,
        "required": ["criteria"],
        "properties": {
            "criteria": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["id", "status", "severity", "reason", "evidence"],
                    "properties": {
                        "id": {"type": "string"},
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

    def __init__(self, reader: ReadArtifact, criteria: tuple[str, ...], evidence_path: str):
        self.criteria = criteria
        self.evidence_path = evidence_path
        self.input_schema = copy.deepcopy(type(self).input_schema)
        rows = self.input_schema["properties"]["criteria"]
        rows.update(minItems=len(criteria), maxItems=len(criteria))
        rows["items"]["properties"]["id"]["enum"] = list(criteria)
        self.reader = reader
        self.verdict: dict[str, Any] | None = None

    def is_read_only(self, input: dict | None = None) -> bool:
        return True

    async def execute(self, *, tool_input: dict[str, Any], context: ToolContext) -> ToolResult:
        rows = tool_input["criteria"]
        if len(rows) != len(self.criteria) or {row["id"] for row in rows} != set(self.criteria):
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
        lines = self.reader.artifacts[self.evidence_path].splitlines()
        recorded = []
        for row in rows:
            excerpts = []
            for span in row["evidence"]:
                start, end = span["start_line"], span["end_line"]
                if not 1 <= start <= end <= len(lines) or end - start >= 30:
                    return ToolResult.error(
                        f"{row['id']}: quote 1-30 existing {self.evidence_path} lines per evidence span."
                    )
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


async def agent_review(
    artifacts: dict[str, str],
    review_dir: Path,
    *,
    criteria: tuple[str, ...],
    evidence_path: str,
    prompt: str,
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
    submit = SubmitReview(reader, criteria, evidence_path)
    registry = ToolRegistry()
    registry.register(reader)
    registry.register(submit)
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
