"""Missing complete_step calls are recoverable only on a direct, text-only nudge reply."""

import json

import pytest

from iac_code.pipeline.engine.completion_nudge import COMPLETION_REMINDER, recover_completion_call
from iac_code.pipeline.engine.context import PipelineContext
from iac_code.pipeline.engine.step_executor import StepExecutor
from iac_code.pipeline.engine.step_spec import LoadedPipeline, StepSpec
from iac_code.pipeline.engine.types import StepResult, StepStatus
from iac_code.tools.base import ToolRegistry
from iac_code.types.stream_events import (
    ErrorEvent,
    MessageEndEvent,
    MessageStartEvent,
    TextDeltaEvent,
    TombstoneEvent,
    ToolResultEvent,
    ToolUseEndEvent,
    ToolUseStartEvent,
    Usage,
)

REPLY = '{"conclusion":{"status":"rejected","rejection_reason":"Question only"}}'


async def _events(*items):
    for item in items:
        yield item


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "text",
    [
        "Here is the answer: " + REPLY,
        REPLY + " done",
        "```json\n" + REPLY + "\n```",
        REPLY + REPLY,
        REPLY[:-1],
        '{"status":"rejected"}',
        '{"conclusion":[]}',
        '{"conclusion":{}}',
        '{"conclusion":{"status":"ok"},"rollback_request":{}}',
        '{"conclusion":{"status":"ok","status":"other"}}',
        '{"conclusion":{"value":NaN}}',
        '{"conclusion":{"value":1e1000}}',
    ],
)
async def test_unrecognized_nudge_reply_is_unchanged(text):
    original = [TextDeltaEvent(text), MessageEndEvent("end_turn", Usage())]
    assert [event async for event in recover_completion_call(_events(*original))] == original


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "tail",
    [
        [],
        [MessageEndEvent("max_tokens", Usage())],
        [MessageEndEvent("stream_error", Usage())],
        [TombstoneEvent(message_id="old"), TextDeltaEvent(REPLY), MessageEndEvent("end_turn", Usage())],
        [ErrorEvent(error="failed", is_retryable=False), MessageEndEvent("end_turn", Usage())],
        [
            ToolUseStartEvent("native", "ask_user_question"),
            ToolUseEndEvent("native", "ask_user_question", {}),
            MessageEndEvent("tool_use", Usage()),
        ],
    ],
)
async def test_incomplete_retried_or_native_tool_reply_is_unchanged(tail):
    original = [MessageStartEvent("old"), TextDeltaEvent(REPLY), *tail]
    assert [event async for event in recover_completion_call(_events(*original))] == original


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["recovered", "second", "native", "guard", "invalid"])
async def test_only_nudge_json_runs_through_real_complete_step(tmp_path, monkeypatch, case):
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", "false")
    requests = []

    class Provider:
        def get_model_name(self):
            return "offline"

        async def stream(self, messages, system, tools=None):
            requests.append(messages[-1].content)
            yield MessageStartEvent(f"m{len(requests)}")
            if len(requests) == 1:
                # Even a perfectly shaped first answer must not trigger a tool.
                yield TextDeltaEvent(REPLY)
            elif len(requests) == 2 and case == "second":
                yield TextDeltaEvent("not JSON")
            elif len(requests) == (3 if case == "second" else 2):
                if case == "native":
                    yield ToolUseStartEvent("native", "complete_step")
                    yield ToolUseEndEvent("native", "complete_step", json.loads(REPLY))
                    yield MessageEndEvent("tool_use", Usage())
                    return
                text = REPLY if case != "invalid" else '{"conclusion":{"status":"bogus"}}'
                yield TextDeltaEvent("  " + text[:5])
                yield TextDeltaEvent(text[5:] + "\n")
            else:
                yield TextDeltaEvent("no more calls")
            yield MessageEndEvent("end_turn", Usage())

    step = StepSpec(
        step_id="plan",
        conclusion_field="choice",
        forward=None,
        prompt_file="",
        completion_guards=[{"always": True, "require_tool": "ask_user_question"}] if case == "guard" else [],
        conclusion_schema={
            "type": "object",
            "required": ["status"],
            "properties": {"status": {"enum": ["rejected"]}},
        },
    )
    pipeline = LoadedPipeline(
        name="test", steps=[step], context_dependencies={"choice": []}, max_rollbacks=0, skills={}
    )
    executor = StepExecutor(Provider(), ToolRegistry(), pipeline, tmp_path, cwd=str(tmp_path))
    context = PipelineContext(pipeline.context_dependencies)
    events = [e async for e in executor.execute(step, context, "session", "question")]
    assert requests[1].startswith(COMPLETION_REMINDER)
    assert "禁止" in requests[1]
    calls = [e for e in events if isinstance(e, ToolUseEndEvent)]
    results = [e for e in events if isinstance(e, ToolResultEvent)]
    assert len(calls) == len(results) == 1
    assert calls[0].tool_use_id == results[0].tool_use_id
    assert calls[0].tool_use_id.startswith("call_nudge_") == (case != "native")
    assert calls[0].name == results[0].tool_name == "complete_step"
    (outcome,) = [e for e in events if isinstance(e, StepResult)]
    if case in {"guard", "invalid"}:
        assert results[0].is_error
        assert outcome.status == StepStatus.FAILED
        assert not context.get_field("choice").value
    else:
        assert not results[0].is_error
        assert outcome.status == StepStatus.COMPLETED
        assert context.get_field("choice").value == json.loads(REPLY)["conclusion"]
        assert len(requests) == (3 if case == "second" else 2)
        if case == "second":
            assert requests[2] == requests[1]
        visible = [e.text for e in events if isinstance(e, TextDeltaEvent)]
        assert visible == ([REPLY, "not JSON"] if case == "second" else [REPLY])
        if case == "native":
            assert calls[0].tool_use_id == "native"
