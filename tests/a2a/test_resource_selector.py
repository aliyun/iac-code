from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from a2a.types import Message, Part, Role, Task, TaskState, TaskStatus, TaskStatusUpdateEvent
from a2a.utils.errors import InvalidParamsError

from iac_code.a2a.execution_control import (
    ExecutionControlConflictError,
    ExecutionControlService,
    RecoverableInputAdmissionCarrier,
    current_execution_control,
)
from iac_code.a2a.executor import IacCodeA2AExecutor
from iac_code.a2a.metrics import NoOpA2AMetrics
from iac_code.a2a.persistence import A2APersistenceStore
from iac_code.a2a.pipeline_events import PipelineA2AContext, PipelineEventTranslator
from iac_code.a2a.pipeline_stream import _unified_input_projection
from iac_code.a2a.request_scoped_active_task import PipelineLifecycleEventQueueCarrier
from iac_code.a2a.resource_selector import (
    RESOURCE_SELECTION_QUERY_PREFIX,
    PendingResourceSelection,
    ResourceSelectionCheckpointStore,
    ResourceSelectionInputRegistry,
    ResourceSelectionResponse,
    checkpoint_record,
    parse_resource_selection_response,
    resource_selection_input_envelope,
)
from iac_code.a2a.task_store import A2ATaskStore
from iac_code.agent.message import Message as AgentMessage
from iac_code.resource_selector.profiles import PROFILE_HASH, get_profile
from iac_code.resource_selector.tools import SelectCloudResourceTool, resumed_selection_result
from iac_code.services.session_backup import BackupReason
from iac_code.services.session_storage import SessionStorage
from iac_code.tools.base import ToolContext
from iac_code.types.stream_events import (
    CloudResourceSelectionEvent,
    ErrorEvent,
    MessageEndEvent,
    MessageStartEvent,
    TextDeltaEvent,
    TombstoneEvent,
    Usage,
)
from iac_code.utils.state_io import atomic_write_json

from .fakes import FakeEventQueue, FakeRequestContext, FakeRuntime

_E2E_CASES = json.loads((Path(__file__).parents[1] / "resource_selector/e2e-cases.json").read_text(encoding="utf-8"))[
    "cases"
]
_ENABLED_E2E_CASES = [
    case for case in _E2E_CASES if (profile := get_profile(case["selectorId"])) is not None and profile.enabled
]


def selection_event(*, future=None) -> CloudResourceSelectionEvent:
    return CloudResourceSelectionEvent(
        tool_use_id="tool-1",
        input_id="resource-" + "a" * 32,
        question="请选择 ECS 实例",
        selector_id="ecs.instance",
        association_property="ALIYUN::ECS::Instance::InstanceId",
        output_kind="resource_id",
        association_property_metadata={"RegionId": "cn-hangzhou"},
        source=None,
        profile_hash=PROFILE_HASH,
        continuation_frame={
            "assistantMessageRef": "session.jsonl:1",
            "assistantMessageDigest": "digest",
            "orderedToolUseIds": ["tool-1"],
            "currentIndex": 0,
            "currentPayloadDigest": "payload",
        },
        response_future=future,
    )


def response(*, value="i-test123") -> ResourceSelectionResponse:
    return ResourceSelectionResponse(
        task_id="task-1",
        context_id="ctx-1",
        input_id="resource-" + "a" * 32,
        tool_use_id="tool-1",
        status="selected",
        selector_id="ecs.instance",
        value=value,
        label="app-server",
    )


@pytest.mark.parametrize(
    ("run_mode", "proven_handoff"),
    [("normal", False), ("pipeline", True)],
)
@pytest.mark.asyncio
async def test_normal_selector_answer_starts_new_execution_after_released_input_wait(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    run_mode: str,
    proven_handoff: bool,
) -> None:
    task_store = A2ATaskStore(metrics=NoOpA2AMetrics())
    owner = task_store.owner_for_context(None)
    old_control = SimpleNamespace(
        owner=owner,
        phase="terminated",
        release_ready=True,
        has_managed_work=Mock(return_value=False),
        attach_task=AsyncMock(),
    )
    new_control = SimpleNamespace(
        task_id="task-1",
        mark_execution_started=AsyncMock(),
        detach_task=AsyncMock(return_value=None),
    )
    execution_control = SimpleNamespace(
        get_for_context=Mock(return_value=old_control),
        begin_execution=AsyncMock(return_value=new_control),
        set_termination_cleanup=Mock(),
        set_resume_callback=Mock(),
    )
    executor = IacCodeA2AExecutor(
        task_store=task_store,
        model="test-model",
        execution_control_service=execution_control,
    )
    executor._execute = AsyncMock()
    handoff_probe = AsyncMock(return_value=proven_handoff)
    monkeypatch.setattr(executor, "_should_route_pipeline_handoff_to_normal", handoff_probe)
    monkeypatch.setattr("iac_code.a2a.executor.parse_resource_selection_response", lambda _message: response())

    await executor.execute(
        FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path), "run_mode": run_mode}}), FakeEventQueue()
    )

    old_control.attach_task.assert_not_called()
    execution_control.begin_execution.assert_awaited_once()
    new_control.mark_execution_started.assert_awaited_once()
    new_control.detach_task.assert_awaited_once()
    if proven_handoff:
        handoff_probe.assert_awaited_once_with(context_id="ctx-1", cwd=str(tmp_path))


def test_private_resume_result_preserves_empty_cancel_without_registered_tool() -> None:
    result = resumed_selection_result(
        tool_use_id="tool-1",
        input_id="resource-" + "a" * 32,
        selector_id="ecs.instance",
        profile_hash=PROFILE_HASH,
        selector={
            "id": "ecs.instance",
            "associationProperty": "ALIYUN::ECS::Instance::InstanceId",
            "outputKind": "resource_id",
            "associationPropertyMetadata": {"RegionId": "cn-hangzhou"},
            "source": None,
        },
        prompt="请选择 ECS 实例",
        response={
            "status": "canceled",
            "input_id": "resource-" + "a" * 32,
            "selector_id": "ecs.instance",
            "options_empty": True,
        },
    )

    assert result.is_error is False
    assert json.loads(result.content) == {
        "kind": "cloud_resource_selection",
        "options_empty": True,
        "reason": "user_canceled",
        "schema_version": 1,
        "selector_id": "ecs.instance",
        "should_retry": False,
        "status": "canceled",
    }


def test_parser_accepts_structured_metadata_and_ignores_ordinary_text() -> None:
    plain = Message(message_id="m-1", role=Role.ROLE_USER)
    assert parse_resource_selection_response(plain) is None

    message = Message(message_id="m-2", role=Role.ROLE_USER)
    message.metadata.update(
        {
            "iac_code": {
                "inputResponse": {
                    "schemaVersion": 1,
                    "kind": "cloud_resource_selection",
                    "status": "selected",
                    "requestTaskId": "task-1",
                    "contextId": "ctx-1",
                    "inputId": "resource-" + "a" * 32,
                    "toolUseId": "tool-1",
                    "selectorId": "ecs.instance",
                    "value": "i-test123",
                }
            }
        }
    )
    parsed = parse_resource_selection_response(message)
    assert parsed is not None
    assert parsed.value == "i-test123"


def _text_selection_message(payload: object, *, context_id: str = "ctx-1", task_id: str | None = None) -> Message:
    return Message(
        message_id="m-text",
        task_id=task_id,
        context_id=context_id,
        role=Role.ROLE_USER,
        parts=[Part(text=RESOURCE_SELECTION_QUERY_PREFIX + json.dumps(payload, separators=(",", ":")))],
    )


def test_text_protocol_parses_selected_and_canceled_responses() -> None:
    selected_payload = {
        "schemaVersion": 1,
        "kind": "cloud_resource_selection",
        "status": "selected",
        "requestTaskId": "task-1",
        "contextId": "ctx-1",
        "inputId": "resource-" + "a" * 32,
        "toolUseId": "tool-1",
        "selectorId": "ecs.instance",
        "value": "i-test123",
        "label": "app-server",
        "source": None,
    }
    parsed = parse_resource_selection_response(_text_selection_message(selected_payload))
    assert parsed == ResourceSelectionResponse(
        task_id="task-1",
        context_id="ctx-1",
        input_id="resource-" + "a" * 32,
        tool_use_id="tool-1",
        status="selected",
        selector_id="ecs.instance",
        value="i-test123",
        label="app-server",
    )

    canceled_payload = {
        "schemaVersion": 1,
        "kind": "cloud_resource_selection",
        "status": "canceled",
        "requestTaskId": "task-1",
        "contextId": "ctx-1",
        "inputId": "resource-" + "a" * 32,
        "toolUseId": "tool-1",
        "optionsEmpty": True,
    }
    canceled = parse_resource_selection_response(_text_selection_message(canceled_payload))
    assert canceled is not None
    assert canceled.status == "canceled"
    assert canceled.options_empty is True


@pytest.mark.parametrize(
    "text",
    [
        "ordinary chat IAC_CODE_RESOURCE_SELECTION:{}",
        "please use IAC_CODE_RESOURCE_SELECTION:{} later",
    ],
)
def test_text_protocol_does_not_claim_non_prefixed_natural_language(text: str) -> None:
    message = Message(message_id="m-natural", role=Role.ROLE_USER, parts=[Part(text=text)])
    assert parse_resource_selection_response(message) is None


@pytest.mark.parametrize(
    ("payload_text", "error"),
    [
        ("", "malformed JSON"),
        (" {}", "malformed JSON"),
        ("not-json", "malformed JSON"),
        ("[]", "JSON object"),
        ("{} trailing", "malformed JSON"),
    ],
)
def test_text_protocol_rejects_malformed_payload(payload_text: str, error: str) -> None:
    message = Message(
        message_id="m-invalid",
        context_id="ctx-1",
        role=Role.ROLE_USER,
        parts=[Part(text=RESOURCE_SELECTION_QUERY_PREFIX + payload_text)],
    )
    with pytest.raises(InvalidParamsError, match=error):
        parse_resource_selection_response(message)


def test_text_protocol_rejects_extra_fields_and_correlation_mismatch() -> None:
    payload = {
        "schemaVersion": 1,
        "kind": "cloud_resource_selection",
        "status": "canceled",
        "requestTaskId": "task-1",
        "contextId": "ctx-1",
        "inputId": "resource-" + "a" * 32,
        "toolUseId": "tool-1",
        "profileHash": "client-must-not-send-this",
    }
    with pytest.raises(InvalidParamsError, match="payload fields"):
        parse_resource_selection_response(_text_selection_message(payload))
    payload.pop("profileHash")
    with pytest.raises(InvalidParamsError, match="contextId mismatch"):
        parse_resource_selection_response(_text_selection_message(payload, context_id="ctx-other"))
    with pytest.raises(InvalidParamsError, match="requestTaskId mismatch"):
        parse_resource_selection_response(_text_selection_message(payload, task_id="task-other"))


def test_text_protocol_rejects_boolean_schema_version() -> None:
    payload = {
        "schemaVersion": True,
        "kind": "cloud_resource_selection",
        "status": "canceled",
        "requestTaskId": "task-1",
        "contextId": "ctx-1",
        "inputId": "resource-" + "a" * 32,
        "toolUseId": "tool-1",
    }
    with pytest.raises(InvalidParamsError, match="unsupported schema version"):
        parse_resource_selection_response(_text_selection_message(payload))


def test_structured_metadata_rejects_boolean_schema_version() -> None:
    message = Message(message_id="m-invalid-version", role=Role.ROLE_USER)
    message.metadata.update(
        {
            "iac_code": {
                "inputResponse": {
                    "schemaVersion": True,
                    "kind": "cloud_resource_selection",
                    "status": "canceled",
                    "requestTaskId": "task-1",
                    "contextId": "ctx-1",
                    "inputId": "resource-" + "a" * 32,
                    "toolUseId": "tool-1",
                }
            }
        }
    )

    with pytest.raises(InvalidParamsError, match="unsupported schema version"):
        parse_resource_selection_response(message)


def test_canceled_response_preserves_empty_options_signal() -> None:
    message = Message(message_id="m-canceled", role=Role.ROLE_USER)
    message.metadata.update(
        {
            "iac_code": {
                "inputResponse": {
                    "schemaVersion": 1,
                    "kind": "cloud_resource_selection",
                    "status": "canceled",
                    "requestTaskId": "task-1",
                    "contextId": "ctx-1",
                    "inputId": "resource-" + "a" * 32,
                    "toolUseId": "tool-1",
                    "optionsEmpty": True,
                }
            }
        }
    )

    parsed = parse_resource_selection_response(message)

    assert parsed is not None
    assert parsed.options_empty is True
    assert parsed.tool_response(expected_selector_id="ecs.instance")["options_empty"] is True
    assert parsed.to_dict()["optionsEmpty"] is True


def test_canceled_response_rejects_non_boolean_empty_options_signal() -> None:
    message = Message(message_id="m-invalid-canceled", role=Role.ROLE_USER)
    message.metadata.update(
        {
            "iac_code": {
                "inputResponse": {
                    "schemaVersion": 1,
                    "kind": "cloud_resource_selection",
                    "status": "canceled",
                    "requestTaskId": "task-1",
                    "contextId": "ctx-1",
                    "inputId": "resource-" + "a" * 32,
                    "toolUseId": "tool-1",
                    "optionsEmpty": "true",
                }
            }
        }
    )

    with pytest.raises(InvalidParamsError, match="optionsEmpty is invalid"):
        parse_resource_selection_response(message)


@pytest.mark.asyncio
async def test_durable_claim_is_idempotent_and_conflicting_answer_is_rejected(tmp_path) -> None:
    loop = asyncio.get_running_loop()
    event = selection_event(future=loop.create_future())
    store = ResourceSelectionCheckpointStore(str(tmp_path), "session-1")
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id="session-1",
        cwd=str(tmp_path),
        event=event,
        store=store,
    )
    store.create(checkpoint_record(pending))
    registry = ResourceSelectionInputRegistry()
    await registry.register(pending)

    accepted, replayed = await registry.answer(pending, response())
    assert accepted and not replayed
    assert await event.response_future == {
        "status": "selected",
        "input_id": event.input_id,
        "selector_id": "ecs.instance",
        "value": "i-test123",
        "label": "app-server",
    }
    accepted, replayed = await registry.answer(pending, response())
    assert accepted and replayed
    with pytest.raises(InvalidParamsError, match="conflicts"):
        await registry.answer(pending, response(value="i-other123"))


@pytest.mark.asyncio
async def test_durable_claim_commits_session_state_before_delivery_and_not_on_replay(tmp_path) -> None:
    event = selection_event(future=asyncio.get_running_loop().create_future())
    store = ResourceSelectionCheckpointStore(str(tmp_path), "session-1")
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id="session-1",
        cwd=str(tmp_path),
        event=event,
        store=store,
    )
    store.create(checkpoint_record(pending))
    registry = ResourceSelectionInputRegistry()
    await registry.register(pending)
    callback_observations: list[bool] = []

    async def before_delivery() -> None:
        callback_observations.append(event.response_future.done())

    accepted, replayed = await registry.answer(pending, response(), before_delivery=before_delivery)
    assert accepted and not replayed
    assert callback_observations == [False]
    assert event.response_future.done()

    accepted, replayed = await registry.answer(pending, response(), before_delivery=before_delivery)
    assert accepted and replayed
    assert callback_observations == [False]


@pytest.mark.asyncio
async def test_executor_resource_answer_commits_and_activates_session_headers_before_resume(tmp_path) -> None:
    task_store = A2ATaskStore(metrics=NoOpA2AMetrics())
    await task_store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    executor = IacCodeA2AExecutor(task_store=task_store, model="qwen3.6-plus")
    event = selection_event(future=asyncio.get_running_loop().create_future())
    checkpoint_store = ResourceSelectionCheckpointStore(str(tmp_path), "session-1")
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id="session-1",
        cwd=str(tmp_path),
        event=event,
        store=checkpoint_store,
    )
    checkpoint_store.create(checkpoint_record(pending))
    await executor._resource_selection_registry.register(pending)
    observations: list[tuple[str, dict[str, str]]] = []

    async def commit_headers() -> None:
        binding = await task_store.bind_context_llm_headers("ctx-1", {"X-A2A-Session": "selector-session"})
        observations.append(("commit", dict(binding)))

    async def activate_headers() -> None:
        binding = await task_store.bind_context_llm_headers("ctx-1", None)
        observations.append(("activate", dict(binding)))

    await executor._answer_resource_selection(
        SimpleNamespace(call_context=None),
        FakeEventQueue(),
        response=response(),
        commit_llm_headers=commit_headers,
        activate_bound_llm_headers=activate_headers,
    )

    assert observations == [
        ("commit", {"X-A2A-Session": "selector-session"}),
        ("activate", {"X-A2A-Session": "selector-session"}),
    ]
    assert event.response_future.done()


@pytest.mark.asyncio
@pytest.mark.parametrize("continued", [False, True])
@pytest.mark.parametrize("failed", [False, True])
async def test_normal_resource_selection_closes_original_stream_and_resumes_from_checkpoint(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    continued: bool,
    failed: bool,
) -> None:
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    event = selection_event(future=asyncio.get_running_loop().create_future())
    original_stream_closed = asyncio.Event()
    resumed = asyncio.Event()

    class RecordingBackup:
        def __init__(self):
            self.calls = []

        async def backup(self, _service, _cwd, _session_id, *, reason, critical, **_kwargs):
            self.calls.append((reason, critical))
            return None

    backup = RecordingBackup()
    monkeypatch.setattr("iac_code.a2a.executor.backup_session_async", backup.backup)

    class OriginalLoop:
        async def run_streaming(self, _prompt):
            owner = asyncio.current_task()
            try:
                yield event
                raise AssertionError("the original stream must not continue after the selection boundary")
            finally:
                assert asyncio.current_task() is owner
                original_stream_closed.set()

    class RecoveryLoop:
        async def resume_resource_selection_boundary(self, *_args, **_kwargs):
            resumed.set()
            if continued:
                yield MessageStartEvent(message_id="prefix")
                yield TextDeltaEvent(text="Resource selected. ")
                yield MessageEndEvent(stop_reason="max_tokens", usage=Usage())
                yield MessageStartEvent(message_id="discarded")
                yield TextDeltaEvent(text="discarded text")
                yield MessageEndEvent(stop_reason="max_tokens", usage=Usage())
                yield TombstoneEvent(message_id="discarded")
            yield MessageStartEvent(message_id="after-selection")
            yield TextDeltaEvent(text="selection accepted")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())
            if failed:
                yield ErrorEvent(error="output limit exhausted", is_retryable=False)

        async def run_streaming(self, _prompt):
            yield MessageStartEvent(message_id="next-turn")
            yield TextDeltaEvent(text="next turn accepted")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

    class RecoveryRuntime(FakeRuntime):
        def set_resource_selector_enabled(self, enabled: bool) -> None:
            self.resource_selector_enabled = enabled

    runtimes = [
        FakeRuntime(agent_loop=OriginalLoop(), session_id="session-1"),
        RecoveryRuntime(agent_loop=RecoveryLoop(), session_id="session-1"),
    ]
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda _options: runtimes.pop(0))
    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")
    queue = FakeEventQueue()

    try:
        await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)
        assert original_stream_closed.is_set()
        assert not event.response_future.done()

        await executor._answer_resource_selection(
            SimpleNamespace(call_context=None),
            queue,
            response=response(),
        )

        assert resumed.is_set()
        assert not runtimes
        assert not await executor._resource_selection_registry.has_pending_task("task-1")
        record = await executor._task_store.get_task_record("task-1")
        assert "selection accepted" in record.output_text
        final_status = next(event for event in reversed(queue.events) if isinstance(event, TaskStatusUpdateEvent))
        expected = (
            "output limit exhausted" if failed else ("Resource selected. " if continued else "") + "selection accepted"
        )
        assert final_status.status.message.parts[0].text == expected
        assert record.state == ("failed" if failed else "input-required")
        reason = BackupReason.TERMINAL if failed else BackupReason.NORMAL_TURN_END
        assert (reason, failed) in backup.calls

        await executor.execute(
            FakeRequestContext(
                task_id="task-2",
                context_id="ctx-1",
                text="select another resource",
                metadata={"iac_code": {"cwd": str(tmp_path)}},
            ),
            queue,
        )
        next_record = await executor._task_store.get_task_record("task-2")
        assert "next turn accepted" in next_record.output_text
    finally:
        await executor._resource_selection_registry.cancel_task("task-1")
        await executor._task_store.stop_cleanup_loop()


@pytest.mark.asyncio
@pytest.mark.parametrize("feature_enabled", [False, True])
async def test_persisted_resource_selection_recovery_reuses_request_scoped_runtime_overrides(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    feature_enabled: bool,
) -> None:
    from iac_code.a2a.runtime_overrides import get_a2a_preferred_language
    from iac_code.services.providers.aliyun import AliyunCredentials
    from iac_code.services.telemetry import get_user_id

    if feature_enabled:
        monkeypatch.setenv("IAC_CODE_A2A_RESOURCE_SELECTOR_ENABLED", "true")
    else:
        monkeypatch.delenv("IAC_CODE_A2A_RESOURCE_SELECTOR_ENABLED", raising=False)

    observations: list[tuple[str, str | None, str | None]] = []

    class RecoveryLoop:
        async def resume_resource_selection_boundary(self, *_args, **_kwargs):
            credential = AliyunCredentials.load()
            observations.append(
                (
                    get_user_id(),
                    get_a2a_preferred_language(),
                    credential.access_key_id if credential else None,
                )
            )
            yield MessageStartEvent(message_id="recovered")
            yield TextDeltaEvent(text="done")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

    class RecoveryRuntime(SimpleNamespace):
        def set_resource_selector_enabled(self, enabled: bool) -> None:
            self.resource_selector_enabled = enabled

    task_store = A2ATaskStore(metrics=NoOpA2AMetrics())
    context_record = await task_store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path),
        runtime_factory=lambda session_id: RecoveryRuntime(session_id=session_id),
    )
    await task_store.discard_context_runtime("ctx-1")
    await task_store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    SessionStorage().append(
        str(tmp_path),
        context_record.session_id,
        AgentMessage(role="user", content="select a resource"),
    )
    event = selection_event(future=asyncio.get_running_loop().create_future())
    checkpoint_store = ResourceSelectionCheckpointStore(str(tmp_path), context_record.session_id)
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id=context_record.session_id,
        cwd=str(tmp_path),
        event=event,
        store=checkpoint_store,
    )
    checkpoint_store.create(checkpoint_record(pending))

    runtime_options = []
    configured = []
    refreshed: list[tuple[str | None, str | None]] = []

    def create_runtime(options):
        credential = AliyunCredentials.load()
        runtime_options.append((options, credential.access_key_id if credential else None))
        return RecoveryRuntime(agent_loop=RecoveryLoop(), session_id=options.session_id)

    def configure_runtime(runtime, model, **kwargs):
        configured.append((runtime, model, kwargs))

    def refresh_runtime(_runtime):
        credential = AliyunCredentials.load()
        refreshed.append(
            (
                get_a2a_preferred_language(),
                credential.access_key_id if credential else None,
            )
        )

    async def skip_backup(*_args, **_kwargs):
        return None

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", create_runtime)
    monkeypatch.setattr("iac_code.a2a.executor.configure_runtime_model", configure_runtime)
    monkeypatch.setattr("iac_code.a2a.executor.refresh_runtime_cloud_tools", refresh_runtime)
    monkeypatch.setattr("iac_code.a2a.executor.backup_session_async", skip_backup)
    monkeypatch.setattr("iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config", lambda: None)

    executor = IacCodeA2AExecutor(task_store=task_store, model="server-model")
    await executor._answer_resource_selection(
        SimpleNamespace(
            call_context=None,
            metadata={
                "iac_code": {
                    "user_id": "request-user",
                    "preferredLanguage": "ja-JP",
                    "iac_code_model": "request-model",
                    "iac_code_api_key": "request-key",
                    "thinking": {"enabled": True, "effort": "high", "budget": 1024},
                    "alibaba_cloud_access_key_id": "request-ak",
                    "alibaba_cloud_access_key_secret": "request-secret",
                    "alibaba_cloud_region_id": "cn-hangzhou",
                    "alibaba_cloud_security_token": "request-token",
                }
            },
            message=None,
        ),
        FakeEventQueue(),
        response=response(),
    )

    assert runtime_options[0][0].model == "request-model"
    assert runtime_options[0][1] == "request-ak"
    assert runtime_options[0][0].resource_selector_enabled is feature_enabled
    assert configured[0][0].resource_selector_enabled is feature_enabled
    assert configured[0][1] == "request-model"
    assert configured[0][2]["from_metadata"] is True
    assert configured[0][2]["metadata_api_key"] == "request-key"
    policy = configured[0][2]["request_policy_override"]
    assert policy.thinking_enabled is True
    assert policy.effort == "high"
    assert policy.thinking_budget == 1024
    assert refreshed == [("ja", "request-ak")]
    assert observations == [("request-user", "ja", "request-ak")]


@pytest.mark.asyncio
@pytest.mark.parametrize("feature_enabled", [False, True])
async def test_persisted_pipeline_resource_selection_recomputes_server_gate(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    feature_enabled: bool,
) -> None:
    if feature_enabled:
        monkeypatch.setenv("IAC_CODE_A2A_RESOURCE_SELECTOR_ENABLED", "true")
    else:
        monkeypatch.delenv("IAC_CODE_A2A_RESOURCE_SELECTOR_ENABLED", raising=False)

    task_store = A2ATaskStore(metrics=NoOpA2AMetrics())
    context_record = await task_store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path),
        runtime_factory=lambda session_id: SimpleNamespace(session_id=session_id),
    )
    await task_store.discard_context_runtime("ctx-1")
    await task_store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    event = selection_event(future=asyncio.get_running_loop().create_future())
    assert event.continuation_frame is not None
    event.continuation_frame["assistantMessageRef"] = "pipeline/transcripts/step.jsonl:1"
    checkpoint_store = ResourceSelectionCheckpointStore(str(tmp_path), context_record.session_id)
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id=context_record.session_id,
        cwd=str(tmp_path),
        event=event,
        store=checkpoint_store,
    )
    checkpoint_store.create(checkpoint_record(pending))
    observed: list[tuple[bool, object, dict]] = []

    class RecoveryPipelineExecutor:
        def __init__(self, **kwargs):
            self._kwargs = kwargs

        async def execute(self, **kwargs):
            observed.append(
                (
                    self._kwargs["resource_selector_enabled"],
                    self._kwargs["aliyun_credential"],
                    kwargs["resource_selection_checkpoint"],
                )
            )

    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", RecoveryPipelineExecutor)
    monkeypatch.setattr("iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config", lambda: None)
    monkeypatch.setattr(
        "iac_code.services.providers.aliyun.AliyunCredentials._load_from_aliyun_cli",
        lambda config_path=None: None,
    )
    for name in (
        "ALIBABA_CLOUD_ACCESS_KEY_ID",
        "ALIBABA_CLOUD_ACCESS_KEY_SECRET",
        "ALIBABA_CLOUD_SECURITY_TOKEN",
    ):
        monkeypatch.delenv(name, raising=False)

    executor = IacCodeA2AExecutor(task_store=task_store, model="server-model")
    await executor._answer_resource_selection(
        SimpleNamespace(call_context=None, metadata={"iac_code": {}}, message=None),
        FakeEventQueue(),
        response=response(),
    )

    assert len(observed) == 1
    assert observed[0][0] is feature_enabled
    assert observed[0][1] is None
    assert observed[0][2]["inputId"] == event.input_id
    assert checkpoint_store.load(event.input_id)["state"] == "resolved"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("mode", "lifecycle"),
    [("normal", False), ("pipeline", False), ("pipeline", True)],
    ids=["normal", "pipeline-direct", "pipeline-sdk"],
)
@pytest.mark.parametrize("status", ["selected", "canceled"])
@pytest.mark.parametrize(
    "recovery", ["released", "dead-owner", "live", "live-owner", "unsettled", "external-operation", "begin-failed"]
)
async def test_resource_selection_resume_binds_execution_before_first_event(
    monkeypatch, tmp_path, mode, lifecycle, status, recovery
):
    from google.protobuf.json_format import MessageToDict

    cold = recovery != "live"
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setattr("iac_code.services.providers.aliyun.AliyunCredentials.load", lambda: None)
    persistence = A2APersistenceStore(tmp_path / "a2a")
    store = A2ATaskStore(persistence=persistence, owner_resolver=lambda context: str(context or ""))
    ctx = await store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path),
        runtime_factory=lambda session_id: FakeRuntime(session_id=session_id),
    )
    await store.discard_context_runtime("ctx-1")
    task = await store.get_or_create_task(task_id="task-1", context_id="ctx-1", owner="owner-1")
    task.state = "input-required"
    store.mirror_task(task)
    event = selection_event()
    assert event.continuation_frame is not None
    if mode == "pipeline":
        event.continuation_frame["assistantMessageRef"] = "pipeline/transcripts/step.jsonl:1"
    checkpoints = ResourceSelectionCheckpointStore(str(tmp_path), ctx.session_id)
    pending = PendingResourceSelection(
        task_id=task.task_id,
        context_id=ctx.context_id,
        session_id=ctx.session_id,
        cwd=str(tmp_path),
        event=event,
        store=checkpoints,
        resume_from_checkpoint=True,
    )
    checkpoints.create(checkpoint_record(pending))
    source = ExecutionControlService(persistence_root=tmp_path / "a2a", backup_service=None)
    original = await source.begin_execution(
        context_id="ctx-1", task_id="task-1", owner="owner-1", cwd=str(tmp_path), execution_mode=mode
    )
    original.bind_session(ctx.session_id)
    current_task = asyncio.current_task()
    assert current_task is not None
    await original.detach_task(current_task, execution_status="input-required")
    if recovery == "released":
        # Model the durable release of the old sandbox, not an active owner's takeover.
        original.phase = "terminated"
        original.release_ready = True
        original.revision += 1
        await original._persist_snapshot(original.snapshot())
    elif recovery != "live":
        # Exercise legacy records using local PID liveness, without the new process identity.
        # This does not assert that a PID probe can prove another container's owner dead.
        snapshot = original.snapshot()
        snapshot.pop("ownerIdentity", None)
        snapshot["ownerPid"] = os.getpid() + 1
        if recovery == "unsettled":
            snapshot["revision"] += 1
        elif recovery == "external-operation":
            snapshot["externalOperations"] = [{"operationId": "external-1"}]
        atomic_write_json(tmp_path / "a2a" / "execution-control" / "ctx-1.json", snapshot)
        monkeypatch.setattr("iac_code.a2a.execution_control._pid_alive", lambda _pid: recovery == "live-owner")
    service = ExecutionControlService(persistence_root=tmp_path / "a2a", backup_service=None) if cold else source
    if recovery == "begin-failed":

        async def fail_begin(**_kwargs):
            raise ExecutionControlConflictError("test begin failure")

        monkeypatch.setattr(service, "begin_execution", fail_begin)
    # A new sandbox reloads only persisted task/context records and has no live registry.
    if cold:
        await store.stop_cleanup_loop()
        store = A2ATaskStore(persistence=persistence, owner_resolver=lambda context: str(context or ""))
    store.set_execution_control_provider(service.snapshot_for_context, service.has_active_work)
    executor = IacCodeA2AExecutor(task_store=store, model="test", execution_control_service=service)

    observations = []

    async def assert_execution_bound():
        control = current_execution_control()
        assert control is not None
        snapshot = await service.observe(context_id="ctx-1", owner="owner-1")
        assert snapshot["taskId"] == "task-1"
        assert snapshot["contextId"] == "ctx-1"
        assert snapshot["phase"] == "running"
        assert snapshot["executionStatus"] == "working"
        assert control.execution_mode == mode
        assert control.session_id == ctx.session_id
        assert (control.execution_id != original.execution_id) is cold
        observations.append(snapshot)

    class BindingQueue(FakeEventQueue):
        async def enqueue_event(self, output):
            # ROS binds execution control as soon as it sees the first response frame.
            await assert_execution_bound()
            await super().enqueue_event(output)

    queue = BindingQueue()

    class RecoveryPipelineExecutor:
        def __init__(self, **_kwargs):
            pass

        async def execute(self, **kwargs):
            await assert_execution_bound()
            assert kwargs["resource_selection_checkpoint"]["response"] == reply.to_dict()
            assert kwargs["resource_selection_checkpoint"]["state"] == "claimed"
            if lifecycle:
                assert queue.events  # Bind the SDK lifecycle before restoring Pipeline sidecars.
                assert PipelineLifecycleEventQueueCarrier.is_bound(request)
            else:
                await executor._publish_status(
                    kwargs["event_queue"], task_id="task-1", context_id="ctx-1", state=TaskState.TASK_STATE_WORKING
                )
            kwargs["task"].state = "input-required"
            store.mirror_task(kwargs["task"])

    class RecoveryLoop:
        async def resume_resource_selection_boundary(self, *_args, **_kwargs):
            await assert_execution_bound()
            yield TextDeltaEvent(text="selection resumed")

    class RecoveryRuntime(FakeRuntime):
        def set_resource_selector_enabled(self, enabled):
            pass

    async def skip_backup(*_args, **_kwargs):
        pass

    async def live_continuation(_queue, resumed):
        await assert_execution_bound()
        await executor._resource_selection_registry.complete(resumed)

    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", RecoveryPipelineExecutor)
    monkeypatch.setattr(
        "iac_code.a2a.executor.create_agent_runtime",
        lambda options: RecoveryRuntime(session_id=options.session_id, agent_loop=RecoveryLoop()),
    )
    monkeypatch.setattr("iac_code.a2a.executor.configure_runtime_model", lambda *_args, **_kwargs: None)
    monkeypatch.setattr("iac_code.a2a.executor.refresh_runtime_cloud_tools", lambda _runtime: None)
    monkeypatch.setattr("iac_code.a2a.executor.backup_session_async", skip_backup)
    reply = (
        response()
        if status == "selected"
        else ResourceSelectionResponse(
            task_id="task-1", context_id="ctx-1", input_id=event.input_id, tool_use_id="tool-1", status="canceled"
        )
    )
    # A handoff-normal selector still arrives through the Pipeline transport metadata.
    request = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path), "run_mode": "pipeline"}})
    request.call_context = "owner-1"
    request.message = _text_selection_message(reply.to_dict(), task_id="task-1")
    request.current_task = Task(
        id="task-1", context_id="ctx-1", status=TaskStatus(state=TaskState.TASK_STATE_INPUT_REQUIRED)
    )
    if lifecycle:
        PipelineLifecycleEventQueueCarrier.attach(request)
    if recovery == "released":
        admission = await service.reserve_recoverable_input_continuation(
            context_id="ctx-1", task_id="task-1", owner="owner-1"
        )
        assert admission is not None
        RecoverableInputAdmissionCarrier.attach(request, admission)
    elif not cold:
        pending.continuation = live_continuation
        await executor._resource_selection_registry.register(pending)
    try:
        if recovery in {"live-owner", "unsettled", "external-operation", "begin-failed"}:
            error = "test begin failure" if recovery == "begin-failed" else "active in another process"
            with pytest.raises(ExecutionControlConflictError, match=error):
                await executor.execute(request, queue)
            assert not observations
            assert not queue.events
            assert service.get_for_context("ctx-1") is None
            assert not service._recoverable_input_admissions.has_active("ctx-1")
            return
        await executor.execute(request, queue)
        assert observations
        assert checkpoints.load(event.input_id)["state"] == "resolved"
        if cold and mode == "pipeline":
            first = MessageToDict(queue.events[0])
            assert first["taskId"] == "task-1"
            assert first["contextId"] == "ctx-1"
            assert first["status"]["state"] == "TASK_STATE_WORKING"
        assert not service.get_for_context("ctx-1").has_managed_work()
    finally:
        await service.close()
        if cold:
            await source.close()
        await store.stop_cleanup_loop()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("caller", "answer", "error"),
    [
        ("owner-b", response(), "different owner"),
        ("owner-a", response(value="invalid instance ID"), "selector value is invalid"),
    ],
    ids=["cross-owner", "invalid-selection"],
)
async def test_executor_rejects_invalid_resource_answer_before_execution_claim_or_header_commit(
    tmp_path, caller, answer, error
) -> None:
    task_store = A2ATaskStore(metrics=NoOpA2AMetrics(), owner_resolver=lambda context: str(context or ""))
    await task_store.get_or_create_task(task_id="task-1", context_id="ctx-1", owner="owner-a")
    await task_store.bind_context_llm_headers("ctx-1", {"Authorization": "Bearer victim"})
    service = ExecutionControlService(persistence_root=tmp_path / "a2a", backup_service=None)
    executor = IacCodeA2AExecutor(task_store=task_store, model="qwen3.6-plus", execution_control_service=service)
    event = selection_event(future=asyncio.get_running_loop().create_future())
    checkpoint_store = ResourceSelectionCheckpointStore(str(tmp_path), "session-1")
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id="session-1",
        cwd=str(tmp_path),
        event=event,
        store=checkpoint_store,
    )
    checkpoint_store.create(checkpoint_record(pending))
    await executor._resource_selection_registry.register(pending)
    commit_called = False

    async def commit_headers() -> None:
        nonlocal commit_called
        commit_called = True
        await task_store.bind_context_llm_headers("ctx-1", {"Authorization": "Bearer attacker"})

    with pytest.raises(InvalidParamsError, match=error):
        await executor._answer_resource_selection(
            SimpleNamespace(call_context=caller),
            FakeEventQueue(),
            response=answer,
            commit_llm_headers=commit_headers,
        )

    assert not commit_called
    assert not event.response_future.done()
    assert checkpoint_store.load(event.input_id)["state"] == "pending"
    assert await task_store.resolve_context_llm_headers("ctx-1", None) == {"Authorization": "Bearer victim"}
    assert service.get_for_context("ctx-1") is None
    await service.close()


@pytest.mark.asyncio
async def test_explicit_task_termination_removes_pending_wait_without_timeout(tmp_path) -> None:
    event = selection_event(future=asyncio.get_running_loop().create_future())
    store = ResourceSelectionCheckpointStore(str(tmp_path), "session-1")
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id="session-1",
        cwd=str(tmp_path),
        event=event,
        store=store,
    )
    store.create(checkpoint_record(pending))
    registry = ResourceSelectionInputRegistry()
    await registry.register(pending)

    assert await registry.has_pending_task("task-1")
    assert await registry.cancel_task("task-1") == 1
    assert not await registry.has_pending_task("task-1")
    assert store.load(event.input_id)["state"] == "resolved"
    assert not event.response_future.done()


@pytest.mark.asyncio
async def test_derived_selection_callback_must_echo_the_pending_source(tmp_path) -> None:
    source = {
        "selector_id": "redis.instance",
        "value": "r-test123",
        "association_property_metadata": {"RegionId": "cn-hangzhou"},
    }
    event = CloudResourceSelectionEvent(
        tool_use_id="tool-1",
        input_id="resource-" + "b" * 32,
        question="请选择 Redis 连接地址",
        selector_id="redis.connection_url",
        association_property="ALIYUN::Redis::Instance::ConnectionURL",
        output_kind="endpoint",
        association_property_metadata={"RegionId": "cn-hangzhou", "InstanceId": "r-test123"},
        source=source,
        profile_hash=PROFILE_HASH,
        continuation_frame={
            "assistantMessageRef": "session.jsonl:1",
            "assistantMessageDigest": "digest",
            "orderedToolUseIds": ["tool-1"],
            "currentIndex": 0,
            "currentPayloadDigest": "payload",
        },
        response_future=asyncio.get_running_loop().create_future(),
    )
    store = ResourceSelectionCheckpointStore(str(tmp_path), "session-derived")
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id="session-derived",
        cwd=str(tmp_path),
        event=event,
        store=store,
    )
    store.create(checkpoint_record(pending))
    registry = ResourceSelectionInputRegistry()
    await registry.register(pending)
    missing_source = ResourceSelectionResponse(
        task_id="task-1",
        context_id="ctx-1",
        input_id=event.input_id,
        tool_use_id="tool-1",
        status="selected",
        selector_id="redis.connection_url",
        value="redis://r-test123.example:6379",
    )
    with pytest.raises(InvalidParamsError, match="source mismatch"):
        await registry.answer(pending, missing_source)

    selected = ResourceSelectionResponse(
        task_id="task-1",
        context_id="ctx-1",
        input_id=event.input_id,
        tool_use_id="tool-1",
        status="selected",
        selector_id="redis.connection_url",
        value="redis://r-test123.example:6379",
        source=source,
    )
    accepted, replayed = await registry.answer(pending, selected)
    assert accepted and not replayed


def test_pipeline_event_projects_authoritative_custom_input_required() -> None:
    translator = PipelineEventTranslator(
        PipelineA2AContext(
            pipeline_run_id="run-1",
            task_id="task-1",
            context_id="ctx-1",
            pipeline_name="selling",
        )
    )
    envelope = translator.translate(selection_event())[0]
    assert envelope["eventType"] == "input_required"
    assert envelope["status"] == "input_required"
    assert envelope["input"]["kind"] == "cloud_resource_selection"
    projection = _unified_input_projection(envelope)
    assert projection == {
        "schemaVersion": 1,
        "kind": "cloud_resource_selection",
        "requestTaskId": "task-1",
        "contextId": "ctx-1",
        "inputId": "resource-" + "a" * 32,
        "prompt": "请选择 ECS 实例",
        "required": True,
        "toolUseId": "tool-1",
        "selector": {
            "id": "ecs.instance",
            "associationProperty": "ALIYUN::ECS::Instance::InstanceId",
            "outputKind": "resource_id",
            "associationPropertyMetadata": {"RegionId": "cn-hangzhou"},
            "source": None,
        },
        "pipelineName": "selling",
        "pipelineRunId": "run-1",
        "scope": "pipeline",
        "options": [],
    }
    direct = resource_selection_input_envelope(selection_event(), task_id="task-1", context_id="ctx-1")
    assert "profileHash" not in direct["selector"]


@pytest.mark.asyncio
@pytest.mark.parametrize("case", _ENABLED_E2E_CASES, ids=lambda case: case["selectorId"])
async def test_all_selectors_round_trip_through_a2a_input_required_protocol(case, tmp_path) -> None:
    queue: asyncio.Queue = asyncio.Queue()
    tool = SelectCloudResourceTool(lambda: "cn-hangzhou")
    tool_use_id = "tool-{}".format(case["selectorId"])
    tool_input = {
        "question": "请选择资源",
        "selector_id": case["selectorId"],
        "association_property_metadata": case["metadata"],
    }
    if case["source"] is not None:
        tool_input["source"] = case["source"]

    task = asyncio.create_task(
        tool.execute(tool_input=tool_input, context=ToolContext(event_queue=queue, tool_use_id=tool_use_id))
    )
    event = await asyncio.wait_for(queue.get(), timeout=1)
    assert isinstance(event, CloudResourceSelectionEvent)
    assert event.selector_id == case["selectorId"]
    assert event.profile_hash == PROFILE_HASH
    if case["source"] is None:
        assert event.source is None
    else:
        assert event.source is not None
        assert event.source["selector_id"] == case["source"]["selector_id"]
        assert event.source["value"] == case["source"]["value"]

    envelope = PipelineEventTranslator(
        PipelineA2AContext(
            pipeline_run_id="run-1",
            task_id="task-1",
            context_id="ctx-1",
            pipeline_name="selling",
        )
    ).translate(event)[0]
    assert envelope["eventType"] == "input_required"
    assert envelope["input"]["selector"]["id"] == case["selectorId"]

    # The production agent loop attaches this frame before handing the event
    # to A2A.  This focused protocol test supplies an equivalent durable frame
    # because it invokes the tool directly.
    event.continuation_frame = {
        "assistantMessageRef": "session.jsonl:1",
        "assistantMessageDigest": "digest",
        "orderedToolUseIds": [tool_use_id],
        "currentIndex": 0,
        "currentPayloadDigest": "payload",
    }
    store = ResourceSelectionCheckpointStore(str(tmp_path), "session-" + case["selectorId"].replace(".", "-"))
    pending = PendingResourceSelection(
        task_id="task-1",
        context_id="ctx-1",
        session_id="session-" + case["selectorId"].replace(".", "-"),
        cwd=str(tmp_path),
        event=event,
        store=store,
    )
    store.create(checkpoint_record(pending))
    registry = ResourceSelectionInputRegistry()
    await registry.register(pending)

    input_response = {
        "schemaVersion": 1,
        "kind": "cloud_resource_selection",
        "status": "selected",
        "requestTaskId": "task-1",
        "contextId": "ctx-1",
        "inputId": event.input_id,
        "toolUseId": event.tool_use_id,
        "selectorId": event.selector_id,
        "value": str(case["expected"]["value"]),
        "label": str(case["expected"]["value"]),
    }
    if case["source"] is not None:
        # ROS echoes the source contract from the input-required event, which
        # may contain server-normalized metadata beyond the original tool arg.
        input_response["source"] = event.source
    callback = Message(message_id="ros-callback", role=Role.ROLE_USER)
    callback.metadata.update({"iac_code": {"inputResponse": input_response}})
    parsed = parse_resource_selection_response(callback)
    assert parsed is not None
    accepted, replayed = await registry.answer(pending, parsed)
    assert accepted and not replayed

    result = json.loads((await task).content)
    assert result["selector_id"] == case["selectorId"]
    assert result["value"] == str(case["expected"]["value"])
    await registry.complete(pending)
