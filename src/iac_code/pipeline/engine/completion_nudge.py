"""Recover a complete_step call only on a direct reply to a missing-call reminder."""

from __future__ import annotations

import json
import uuid
from collections.abc import AsyncIterator
from dataclasses import replace
from typing import Any

from iac_code.types.stream_events import (
    MessageEndEvent,
    MessageStartEvent,
    StreamEvent,
    TextDeltaEvent,
    ThinkingDeltaEvent,
    ToolUseEndEvent,
    ToolUseStartEvent,
)

COMPLETION_REMINDER = "请立即调用 complete_step 工具提交结论。禁止将工具参数以普通文本或 JSON 代码块的形式输出。"


def _unique_fields(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def _completion_input(text: str) -> dict[str, Any] | None:
    try:
        value = json.loads(text, object_pairs_hook=_unique_fields)
        if not isinstance(value, dict) or value.keys() != {"conclusion"}:
            return None
        if not isinstance(value["conclusion"], dict) or not value["conclusion"]:
            return None
        # Reject non-finite numbers and unpaired surrogates before creating a tool call.
        json.dumps(value, allow_nan=False, ensure_ascii=False).encode("utf-8")
        return value
    except (ValueError, RecursionError):
        return None


async def recover_completion_call(events: AsyncIterator[StreamEvent]) -> AsyncIterator[StreamEvent]:
    """Hold a possible JSON object until a clean end. Pass native calls and errors through unchanged."""
    chunks: list[TextDeltaEvent] = []
    end = None
    started = False
    async for event in events:
        if end is None:
            if isinstance(event, MessageStartEvent) and not started and not chunks:
                started = True
                yield event
                continue
            if isinstance(event, ThinkingDeltaEvent) and not chunks:
                yield event
                continue
            if isinstance(event, TextDeltaEvent):
                if chunks or not event.text.strip() or event.text.lstrip().startswith("{"):
                    chunks.append(event)
                    continue
            if isinstance(event, MessageEndEvent) and event.stop_reason in {"stop", "end_turn"} and chunks:
                end = event
                continue

        # Any other event disqualifies this response, including a native tool call or a retry.
        for chunk in chunks:
            yield chunk
        if end is not None:
            yield end
        yield event
        async for remaining in events:
            yield remaining
        return

    arguments = _completion_input("".join(chunk.text for chunk in chunks)) if end else None
    if end is not None and arguments is not None:
        call_id = f"call_nudge_{uuid.uuid4().hex[:24]}"
        yield ToolUseStartEvent(tool_use_id=call_id, name="complete_step")
        yield ToolUseEndEvent(tool_use_id=call_id, name="complete_step", input=arguments)
        yield replace(end, stop_reason="tool_use")
        return
    for chunk in chunks:
        yield chunk
    if end is not None:
        yield end
