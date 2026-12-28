import asyncio
import base64
import json
import logging
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from a2a.server.context import ServerCallContext
from a2a.types import Task, TaskState, TaskStatus, TaskStatusUpdateEvent
from a2a.utils.errors import InvalidParamsError
from google.protobuf.json_format import MessageToDict

from iac_code.a2a.backup import backup_session_async
from iac_code.a2a.execution_control import (
    NaturalCompletionGenerationCarrier,
    RecoverableInputAdmissionCarrier,
    bind_execution_control,
)
from iac_code.a2a.executor import (
    IacCodeA2AExecutor,
    _append_a2a_deferred_cleanup_prompt,
    _cleanup_ledger_for_a2a_normal_chat,
    _load_a2a_deferred_cleanup_prompts,
    _normal_handoff_has_backup_ack,
    _stream_a2a_normal_events,
)
from iac_code.a2a.exposure import A2AExposureType
from iac_code.a2a.input_required import PermissionIdentityValidationError, PermissionResponse
from iac_code.a2a.metrics import NoOpA2AMetrics
from iac_code.a2a.persistence import A2AContextSnapshot, A2APersistenceStore, A2ATaskSnapshot
from iac_code.a2a.pipeline_executor import recoverable_task_id_from_sidecar
from iac_code.a2a.pipeline_journal import A2APipelineJournal
from iac_code.a2a.pipeline_paths import a2a_pipeline_dir_for_session
from iac_code.a2a.pipeline_snapshot import A2APipelineSnapshotStore, reduce_pipeline_events
from iac_code.a2a.request_scoped_active_task import PipelineLifecycleEventQueueCarrier
from iac_code.a2a.resource_selector import ResourceSelectionResponse
from iac_code.a2a.task_store import A2ATaskStore
from iac_code.agent.message import ImageBlock, Message, TextBlock, ToolResultBlock, ToolUseBlock
from iac_code.commands.registry import CommandRegistry, PromptCommand
from iac_code.mcp.errors import MCPConnectionError, MCPNeedsAuthError
from iac_code.mcp.prompts import register_mcp_prompt_commands
from iac_code.mcp.types import (
    MCPConfigScope,
    MCPConnectionMetadata,
    MCPConnectionState,
    MCPServerConfig,
    ScopedMCPServerConfig,
)
from iac_code.pipeline.engine.cleanup import CleanupLedger, CleanupResource, create_cleanup_prompt_message
from iac_code.pipeline.engine.user_input import PipelineUserInput
from iac_code.services.permission_wait import (
    PermissionExecutionIdentity,
    PermissionWaitCheckpointStore,
    PermissionWaitPolicy,
    RecoveredPermissionAuditBoundary,
    build_permission_checkpoint,
    canonical_digest,
)
from iac_code.services.session_backup import (
    BACKUP_STATE_FILENAME,
    BackupReason,
    BackupResult,
    SessionBackupBlocked,
    SessionBackupNotReadyError,
    SessionBackupService,
    SessionReconcileResult,
)
from iac_code.services.session_backup_staging import SessionBackupStagingWorker, StagedSessionBackupService
from iac_code.services.session_backup_state import NORMAL_HANDOFF_PROOF_KEY, BackupPublicationProof
from iac_code.services.session_mutation_guard import session_mutation_guard
from iac_code.services.session_storage import SessionStorage
from iac_code.skills.frontmatter import SkillFrontmatter
from iac_code.skills.skill_definition import SkillDefinition
from iac_code.tools.cloud.aliyun.ros_client import RosClientFactory
from iac_code.types.skill_source import SkillSource
from iac_code.types.stream_events import (
    ErrorEvent,
    MessageEndEvent,
    MessageStartEvent,
    PermissionRequestEvent,
    TextDeltaEvent,
    TombstoneEvent,
    ToolResultEvent,
    Usage,
)

from .fakes import FakeAgentLoop, FakeEventQueue, FakeRequestContext, FakeRuntime, pending_future


def dump(event):
    return MessageToDict(event, preserving_proto_field_name=False)


def _image_only_pipeline_input() -> PipelineUserInput:
    return PipelineUserInput(
        content=[ImageBlock(media_type="image/png", data="aGVsbG8=")],
        display_text="[Image input]",
        has_images=True,
    )


def _ensure_v2_session(cwd: str, session_id: str) -> Path:
    return SessionStorage().ensure_v2_session_dir_for_new_session(cwd, session_id)


def test_normal_cleanup_prompt_ledger_uses_owning_session_mutation_root(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    session_id = "session-cleanup-prompt"
    storage = SessionStorage()
    session_root = storage.ensure_v2_session_dir_for_new_session(str(cwd), session_id)
    ledger_path = tmp_path / "external-ledger" / "cleanup.yaml"
    storage.append(
        str(cwd),
        session_id,
        create_cleanup_prompt_message("clean up the created stack", cleanup_ledger_path=ledger_path),
    )

    ledger = _cleanup_ledger_for_a2a_normal_chat(cwd=str(cwd), session_id=session_id)

    assert ledger is not None
    assert ledger.path == ledger_path
    assert ledger._mutation_dir == session_root


def test_normal_cleanup_fallback_ledger_uses_owning_session_mutation_root(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    session_id = "session-cleanup-fallback"
    storage = SessionStorage()
    session_root = storage.ensure_v2_session_dir_for_new_session(str(cwd), session_id)
    ledger_path = session_root / "pipeline" / "cleanup.yaml"
    CleanupLedger(ledger_path).mark_cleanup_required(
        [
            CleanupResource(
                provider="ros",
                resource_type="stack",
                resource_id="stack-123",
                region_id="cn-hangzhou",
            )
        ],
        source_step_id="deploy",
        reason="rollback",
    )

    ledger = _cleanup_ledger_for_a2a_normal_chat(cwd=str(cwd), session_id=session_id)

    assert ledger is not None
    assert ledger.path == ledger_path
    assert ledger._mutation_dir == session_root


def test_deferred_cleanup_prompt_append_waits_for_session_capture_guard(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    import iac_code.a2a.executor as executor_module

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    session_id = "session-deferred-cleanup-guard"
    session_root = SessionStorage().ensure_v2_session_dir_for_new_session(str(cwd), session_id)
    write_started = threading.Event()
    original_atomic_write = executor_module.atomic_write_text
    results: list[bool] = []

    def record_atomic_write(*args, **kwargs) -> None:
        write_started.set()
        original_atomic_write(*args, **kwargs)

    monkeypatch.setattr(executor_module, "atomic_write_text", record_atomic_write)
    writer = threading.Thread(
        target=lambda: results.append(
            _append_a2a_deferred_cleanup_prompt(cwd=str(cwd), session_id=session_id, prompt="resume after cleanup")
        )
    )

    with session_mutation_guard(session_root):
        writer.start()
        write_started_while_capture_is_active = write_started.wait(timeout=0.2)
    writer.join(timeout=2)

    assert write_started_while_capture_is_active is False
    assert writer.is_alive() is False
    assert results == [True]
    assert _load_a2a_deferred_cleanup_prompts(cwd=str(cwd), session_id=session_id) == ["resume after cleanup"]


def test_deferred_cleanup_prompt_append_reports_persistence_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    import iac_code.a2a.executor as executor_module

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    session_id = "session-deferred-cleanup-write-failure"
    SessionStorage().ensure_v2_session_dir_for_new_session(str(cwd), session_id)

    def fail_atomic_write(*_args, **_kwargs) -> None:
        raise OSError("injected deferred cleanup write failure")

    monkeypatch.setattr(executor_module, "atomic_write_text", fail_atomic_write)

    assert (
        _append_a2a_deferred_cleanup_prompt(cwd=str(cwd), session_id=session_id, prompt="resume after cleanup") is False
    )
    assert _load_a2a_deferred_cleanup_prompts(cwd=str(cwd), session_id=session_id) == []


@pytest.mark.asyncio
async def test_ensure_session_restored_uses_task_permission_generation_floor(tmp_path: Path) -> None:
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id="ctx-1", session_id="session-1", cwd=str(cwd)))
    persistence.save_task(
        A2ATaskSnapshot(
            task_id="task-1",
            context_id="ctx-1",
            state="input-required",
            expected_permission_backup_generation=7,
        )
    )
    calls: list[tuple[str, str, int | None]] = []

    class RecordingBackupService:
        def reconcile_session(self, restore_cwd, session_id, *, minimum_generation=None, **_kwargs):
            calls.append((restore_cwd, session_id, minimum_generation))
            return SessionReconcileResult(enabled=False, action="disabled")

    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence),
        model="qwen3.6-plus",
        backup_service=RecordingBackupService(),
    )

    result = await executor.ensure_session_restored(cwd=str(cwd), session_id="session-1", task_id="task-1")

    assert result == SessionReconcileResult(enabled=False, action="disabled")
    assert calls == [(str(cwd), "session-1", 7)]


def _committed_normal_handoff_events(
    *,
    context_id: str,
    task_id: str,
    summary: str,
    extra_data: dict | None = None,
) -> tuple[dict, dict]:
    handoff_data = {
        "action": "switch_to_normal",
        "targetMode": "normal",
        "summary": summary,
        **(extra_data or {}),
    }
    handoff = {
        "schemaVersion": "1.0",
        "eventId": "{}-handoff".format(task_id),
        "sequence": 1,
        "createdAt": "2026-01-01T00:00:00Z",
        "eventType": "pipeline_handoff_ready",
        "scope": "pipeline",
        "pipelineRunId": context_id,
        "taskId": task_id,
        "contextId": context_id,
        "pipelineName": "selling",
        "status": "completed",
        "visibility": "committed",
        "data": handoff_data,
    }
    backup_ack = {
        "schemaVersion": "1.0",
        "eventId": "{}-backup-committed".format(task_id),
        "sequence": 2,
        "createdAt": "2026-01-01T00:00:01Z",
        "eventType": "backup_committed",
        "scope": "pipeline",
        "pipelineRunId": context_id,
        "taskId": task_id,
        "contextId": context_id,
        "pipelineName": "selling",
        "status": "completed",
        "data": {
            "committedEventId": handoff["eventId"],
            "committedSequence": handoff["sequence"],
            "committedEventType": handoff["eventType"],
        },
    }
    return handoff, backup_ack


@pytest.mark.asyncio
async def test_handoff_normal_permission_is_restored_from_pipeline_snapshot(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.a2a.executor import (
        _persist_normal_permission_snapshot_request,
        _persist_normal_permission_snapshot_resolution,
    )

    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    session_id = "session-normal-permission"
    context_id = "ctx-normal-permission"
    _ensure_v2_session(str(cwd), session_id)
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    handoff_events = _committed_normal_handoff_events(
        context_id=context_id,
        task_id="task-pipeline",
        summary="handoff",
    )
    journal = A2APipelineJournal(pipeline_dir)
    journal.append_many(handoff_events, durable=True)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    snapshot_store.save(reduce_pipeline_events(handoff_events))

    permission_envelope = {
        "schemaVersion": 1,
        "kind": "permission",
        "requestTaskId": "task-normal",
        "contextId": context_id,
        "inputId": "permission-normal",
        "toolUseId": "tool-normal",
        "toolName": "write_memory",
        "title": "Run write_memory",
        "target": "handoff-note",
        "isReadOnly": False,
        "options": [
            {"id": "allow_once", "label": "Allow once"},
            {"id": "deny", "label": "Deny"},
        ],
    }
    pending = SimpleNamespace(
        input_id="permission-normal",
        envelope=lambda: dict(permission_envelope),
    )
    await _persist_normal_permission_snapshot_request(
        cwd=str(cwd),
        session_id=session_id,
        pending=pending,
    )

    requested_snapshot = snapshot_store.load()
    assert requested_snapshot is not None
    requested = requested_snapshot["display"]["permissions"]
    assert len(requested) == 1
    assert requested[0] == {
        **permission_envelope,
        "permissionId": "permission-normal",
        "pending": True,
        "id": "permission-normal",
        "scope": "normal",
        "runId": context_id,
        "sequence": 3,
        "createdAt": requested[0]["createdAt"],
        "eventId": requested[0]["eventId"],
    }
    requested_created_at = requested[0]["createdAt"]

    response = PermissionResponse(
        task_id="task-normal",
        context_id=context_id,
        request_task_id="task-normal",
        input_id="permission-normal",
        tool_use_id="tool-normal",
        decision="deny",
    )
    await _persist_normal_permission_snapshot_resolution(
        cwd=str(cwd),
        session_id=session_id,
        response=response,
        decision="deny",
    )

    resolved_snapshot = snapshot_store.load()
    assert resolved_snapshot is not None
    resolved = resolved_snapshot["display"]["permissions"]
    assert len(resolved) == 1
    assert resolved[0]["scope"] == "normal"
    assert resolved[0]["inputId"] == "permission-normal"
    assert resolved[0]["requestTaskId"] == "task-normal"
    assert resolved[0]["decision"] == "deny"
    assert resolved[0]["pending"] is False
    assert resolved[0]["createdAt"] == requested_created_at
    normal_events = [event for event in journal.read_all() if event.get("scope") == "normal"]
    assert [event["eventType"] for event in normal_events] == ["permission_requested", "permission_resolved"]
    assert [event["sequence"] for event in normal_events] == [3, 4]


@pytest.mark.asyncio
async def test_handoff_normal_resource_selection_is_restored_from_pipeline_snapshot(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.a2a.executor import (
        _persist_normal_resource_selection_snapshot_request,
        _persist_normal_resource_selection_snapshot_resolution,
    )

    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    session_id = "session-normal-resource"
    context_id = "ctx-normal-resource"
    _ensure_v2_session(str(cwd), session_id)
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    handoff_events = _committed_normal_handoff_events(
        context_id=context_id,
        task_id="task-pipeline",
        summary="handoff",
    )
    journal = A2APipelineJournal(pipeline_dir)
    journal.append_many(handoff_events, durable=True)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    snapshot_store.save(reduce_pipeline_events(handoff_events))

    input_id = "resource-" + "a" * 32
    selection_envelope = {
        "schemaVersion": 1,
        "kind": "cloud_resource_selection",
        "requestTaskId": "task-normal",
        "contextId": context_id,
        "inputId": input_id,
        "toolUseId": "tool-normal-resource",
        "prompt": "请选择一个 VPC",
        "required": True,
        "selector": {
            "id": "vpc.vpc",
            "associationProperty": "ALIYUN::ECS::VPC",
            "outputKind": "resource_id",
            "associationPropertyMetadata": {"RegionId": "cn-hangzhou"},
            "source": None,
        },
    }
    pending = SimpleNamespace(
        event=SimpleNamespace(input_id=input_id),
        envelope=lambda: dict(selection_envelope),
    )
    await _persist_normal_resource_selection_snapshot_request(
        cwd=str(cwd),
        session_id=session_id,
        pending=pending,
    )

    requested_snapshot = snapshot_store.load()
    assert requested_snapshot is not None
    requested_history = requested_snapshot["control"]["inputHistory"]
    assert len(requested_history) == 1
    assert requested_history[0]["eventType"] == "input_required"
    assert requested_history[0]["scope"] == "normal"
    assert requested_history[0]["input"] == selection_envelope
    assert requested_snapshot["pendingInput"]["inputId"] == input_id
    assert requested_snapshot["pendingInput"]["scope"] == "normal"
    assert requested_snapshot["status"] == "completed"
    assert (
        recoverable_task_id_from_sidecar(
            cwd=str(cwd),
            session_id=session_id,
            context_id=context_id,
        )
        is None
    )

    response = ResourceSelectionResponse(
        task_id="task-normal",
        context_id=context_id,
        input_id=input_id,
        tool_use_id="tool-normal-resource",
        status="selected",
        selector_id="vpc.vpc",
        value="vpc-test",
        label="test-vpc",
    )
    assert await _persist_normal_resource_selection_snapshot_resolution(
        cwd=str(cwd),
        session_id=session_id,
        response=response,
    )

    resolved_snapshot = snapshot_store.load()
    assert resolved_snapshot is not None
    resolved_history = resolved_snapshot["control"]["inputHistory"]
    assert [item["eventType"] for item in resolved_history] == ["input_required", "input_received"]
    assert resolved_history[1]["data"] == response.to_dict()
    assert resolved_snapshot["pendingInput"] is None
    assert resolved_snapshot["status"] == "completed"
    assert (
        recoverable_task_id_from_sidecar(
            cwd=str(cwd),
            session_id=session_id,
            context_id=context_id,
        )
        is None
    )
    normal_events = [event for event in journal.read_all() if event.get("scope") == "normal"]
    assert [event["eventType"] for event in normal_events] == ["input_required", "input_received"]


@pytest.mark.asyncio
async def test_normal_permission_is_blocked_without_committed_normal_handoff(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.a2a.executor import _persist_normal_permission_snapshot_request

    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    session_id = "session-active-pipeline"
    _ensure_v2_session(str(cwd), session_id)
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    started = {
        "schemaVersion": "1.0",
        "eventId": "pipeline-started",
        "sequence": 1,
        "createdAt": "2026-01-01T00:00:00Z",
        "eventType": "pipeline_started",
        "scope": "pipeline",
        "pipelineRunId": "ctx-active",
        "taskId": "task-pipeline",
        "contextId": "ctx-active",
        "pipelineName": "selling",
        "status": "working",
    }
    journal = A2APipelineJournal(pipeline_dir)
    journal.append(started, durable=True)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    snapshot_store.save(reduce_pipeline_events([started]))

    pending = SimpleNamespace(
        input_id="permission-normal",
        envelope=lambda: {
            "kind": "permission",
            "inputId": "permission-normal",
            "toolUseId": "tool-normal",
            "toolName": "write_memory",
        },
    )
    with pytest.raises(RuntimeError, match="Normal permission restore snapshot could not be persisted"):
        await _persist_normal_permission_snapshot_request(cwd=str(cwd), session_id=session_id, pending=pending)

    snapshot = snapshot_store.load()
    assert snapshot is not None
    assert snapshot["status"] == "working"
    assert snapshot["display"]["permissions"] == []
    assert journal.read_all() == [started]


class FailingBackupService:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, BackupReason, bool]] = []

    def backup_session(self, cwd: str, session_id: str, *, reason: BackupReason, critical: bool) -> None:
        self.calls.append((cwd, session_id, reason, critical))
        raise RuntimeError("backup destination unavailable")


@pytest.mark.asyncio
async def test_pipeline_request_reconciles_before_route_and_task_recovery(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id="ctx-1", session_id="session-1", cwd=str(cwd)))
    calls: list[str] = []

    class RecordingBackupService:
        def reconcile_session(self, *_args, **_kwargs) -> SessionReconcileResult:
            calls.append("reconcile")
            return SessionReconcileResult(enabled=True, action="current")

    class RecordingPipelineExecutor:
        def __init__(self, **_kwargs) -> None:
            pass

        async def execute(self, **_kwargs) -> None:
            calls.append("pipeline")

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        backup_service=RecordingBackupService(),
    )

    async def route(**_kwargs) -> bool:
        calls.append("route")
        return False

    async def recover(**_kwargs) -> None:
        calls.append("recover-task")
        return None

    monkeypatch.setattr(executor, "_should_route_pipeline_handoff_to_normal", route)
    monkeypatch.setattr(executor, "_recoverable_pipeline_task_id_for_context", recover)
    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", RecordingPipelineExecutor)

    await executor.execute(
        FakeRequestContext(task_id="", context_id="ctx-1", text="deploy", metadata={"iac_code": {"cwd": str(cwd)}}),
        FakeEventQueue(),
    )

    assert calls[:3] == ["reconcile", "route", "recover-task"]
    assert await store.context_reconciliation_is_blocked("ctx-1") is False


@pytest.mark.asyncio
async def test_pipeline_request_waits_for_active_execution_then_reconciles(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id="ctx-1", session_id="session-1", cwd=str(cwd)))
    calls: list[str] = []

    class RecordingBackupService:
        def reconcile_session(self, *_args, **_kwargs) -> SessionReconcileResult:
            calls.append("reconcile")
            return SessionReconcileResult(enabled=True, action="current")

    class RecordingPipelineExecutor:
        def __init__(self, **_kwargs) -> None:
            pass

        async def execute(self, **_kwargs) -> None:
            calls.append("pipeline")

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    active_record = await store.get_or_create_task(task_id="task-active", context_id="ctx-1")
    release_active = asyncio.Event()

    async def hold_active_execution() -> None:
        await release_active.wait()

    active_execution = asyncio.create_task(hold_active_execution())
    active_record.active_task = active_execution
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        backup_service=RecordingBackupService(),
    )

    async def route_to_pipeline(**_kwargs) -> bool:
        return False

    monkeypatch.setattr(executor, "_should_route_pipeline_handoff_to_normal", route_to_pipeline)
    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", RecordingPipelineExecutor)

    request = asyncio.create_task(
        executor.execute(
            FakeRequestContext(
                task_id="task-next",
                context_id="ctx-1",
                text="next",
                metadata={"iac_code": {"cwd": str(cwd)}},
            ),
            FakeEventQueue(),
        )
    )
    await asyncio.sleep(0)
    calls_while_active = list(calls)
    release_active.set()
    await active_execution
    await request

    assert calls_while_active == []
    assert calls == ["reconcile", "pipeline"]


@pytest.mark.asyncio
async def test_active_pipeline_followup_does_not_start_new_pipeline_after_owner_finishes(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id="ctx-1", session_id="session-1", cwd=str(cwd)))
    active_only_values: list[bool] = []

    class RecordingPipelineExecutor:
        def __init__(self, **_kwargs) -> None:
            pass

        async def execute(self, **kwargs) -> bool:
            active_only_values.append(bool(kwargs.get("active_followup_only")))
            return False

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    task = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    release_active = asyncio.Event()

    async def hold_active_execution() -> None:
        await release_active.wait()

    active_execution = asyncio.create_task(hold_active_execution())
    task.active_task = active_execution
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    async def finish_before_route(**_kwargs) -> bool:
        release_active.set()
        await active_execution
        return False

    monkeypatch.setattr(executor, "_should_route_pipeline_handoff_to_normal", finish_before_route)
    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", RecordingPipelineExecutor)

    await executor.execute(
        FakeRequestContext(
            task_id="task-1",
            context_id="ctx-1",
            text="pause",
            metadata={"iac_code": {"cwd": str(cwd)}},
        ),
        FakeEventQueue(),
    )

    assert active_only_values == [True]


@pytest.mark.asyncio
async def test_stale_sandbox_reconciles_committed_handoff_before_routing(monkeypatch, tmp_path) -> None:
    backup_root = tmp_path / "backup"
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    context_id = "ctx-cross-sandbox"
    session_id = "session-cross-sandbox"
    task_id = "task-pipeline"
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(backup_root))

    sandbox_1_config = tmp_path / "sandbox-1"
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(sandbox_1_config))
    storage_1 = SessionStorage(projects_dir=sandbox_1_config / "projects")
    storage_1.ensure_v2_session_dir_for_new_session(str(cwd), session_id)
    session_1 = storage_1.session_dir(str(cwd), session_id)
    (session_1 / "a2a").mkdir()
    (session_1 / "a2a" / "context.json").write_text(
        json.dumps(
            A2AContextSnapshot(
                context_id=context_id,
                session_id=session_id,
                cwd=str(cwd),
                active_task_id=task_id,
            ).__dict__
        ),
        encoding="utf-8",
    )
    service_1 = SessionBackupService(storage_1, retry_delays=())
    service_1.initialize_session(str(cwd), session_id)
    service_1.backup_session(str(cwd), session_id, reason=BackupReason.INPUT_REQUIRED, critical=True)

    persistence = A2APersistenceStore(tmp_path / "a2a-persistence")
    persistence.save_context(
        A2AContextSnapshot(
            context_id=context_id,
            session_id=session_id,
            cwd=str(cwd),
            active_task_id=task_id,
        )
    )
    stale_runtime = SimpleNamespace(closed=False)

    async def close_stale_runtime() -> None:
        stale_runtime.closed = True

    stale_runtime.aclose = close_stale_runtime
    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    stale_context = await store.get_or_create_context(
        context_id=context_id,
        cwd=str(cwd),
        runtime_factory=lambda _session_id: stale_runtime,
    )
    stale_context.active_task_id = task_id
    store.mirror_context(stale_context)

    sandbox_2_config = tmp_path / "sandbox-2"
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(sandbox_2_config))
    storage_2 = SessionStorage(projects_dir=sandbox_2_config / "projects")
    service_2 = SessionBackupService(storage_2, retry_delays=())
    service_2.reconcile_session(str(cwd), session_id)
    handoff_data = {"action": "switch_to_normal", "targetMode": "normal", "summary": "handoff"}
    pending_handoff = {
        "schemaVersion": "1.0",
        "eventId": "event-handoff-pending",
        "sequence": 7,
        "eventType": "pipeline_handoff_ready",
        "scope": "pipeline",
        "pipelineRunId": context_id,
        "taskId": task_id,
        "contextId": context_id,
        "pipelineName": "selling",
        "status": "completed",
        "visibility": "pending_backup",
        "data": handoff_data,
    }
    handoff = {
        "schemaVersion": "1.0",
        "eventId": "event-handoff",
        "sequence": 8,
        "eventType": "pipeline_handoff_ready",
        "scope": "pipeline",
        "pipelineRunId": context_id,
        "taskId": task_id,
        "contextId": context_id,
        "pipelineName": "selling",
        "status": "completed",
        "visibility": "committed",
        "data": handoff_data,
    }
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    journal = A2APipelineJournal(pipeline_dir)
    journal.append(pending_handoff, durable=True)
    journal.append(handoff, durable=True)
    snapshot = reduce_pipeline_events([pending_handoff, handoff])
    assert snapshot["normalHandoff"] is None
    assert snapshot["pendingNormalHandoff"]["eventId"] == pending_handoff["eventId"]
    A2APipelineSnapshotStore(pipeline_dir).save(snapshot)
    service_2.backup_session(
        str(cwd),
        session_id,
        reason=BackupReason.HANDOFF_READY,
        critical=True,
        publication_proofs={NORMAL_HANDOFF_PROOF_KEY: BackupPublicationProof.from_envelope(handoff)},
    )

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(sandbox_1_config))
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus", backup_service=service_1)

    result = await executor._reconcile_session_before_route(context_id=context_id, cwd=str(cwd))

    assert result is not None
    assert result.action == "restored"
    assert result.state is not None and result.state.generation == 2
    assert stale_runtime.closed is True
    assert store._contexts[context_id].active_task_id is None
    restored_pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    restored_events = A2APipelineJournal(restored_pipeline_dir).read_all()
    restored_snapshot = A2APipelineSnapshotStore(restored_pipeline_dir).load()
    assert restored_events == [pending_handoff, handoff]
    assert restored_snapshot is not None
    assert restored_snapshot["normalHandoff"] is None
    assert restored_snapshot["pendingNormalHandoff"]["eventId"] == pending_handoff["eventId"]
    assert executor._normal_handoff_has_state_proof(cwd=str(cwd), session_id=session_id, state=result.state) is True
    assert await executor._should_route_pipeline_handoff_to_normal(context_id=context_id, cwd=str(cwd)) is True

    from iac_code.a2a.executor import _persist_normal_permission_snapshot_request

    staging_root = tmp_path / "permission-staging"
    staged_service = StagedSessionBackupService(staging_root, storage_1, retry_delays=())
    staged_executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        backup_service=staged_service,
    )
    pending = SimpleNamespace(
        input_id="permission-cross-sandbox",
        envelope=lambda: {
            "schemaVersion": 1,
            "kind": "permission",
            "requestTaskId": "task-normal",
            "contextId": context_id,
            "inputId": "permission-cross-sandbox",
            "toolUseId": "tool-cross-sandbox",
            "toolName": "ros_stack",
            "title": "Delete ROS stack",
            "target": "stack-1",
            "isReadOnly": False,
            "options": [
                {"id": "allow_once", "label": "Allow once"},
                {"id": "deny", "label": "Deny"},
            ],
        },
    )
    await _persist_normal_permission_snapshot_request(
        cwd=str(cwd),
        session_id=session_id,
        pending=pending,
        handoff_proven=staged_executor._normal_handoff_has_state_proof(
            cwd=str(cwd),
            session_id=session_id,
        ),
    )
    staged = staged_service.backup_session(
        str(cwd),
        session_id,
        reason=BackupReason.INPUT_REQUIRED,
        critical=True,
    )

    assert staged.staged_committed is True
    assert staged.shared_committed is False
    staged_snapshot = A2APipelineSnapshotStore(staged.destination / "a2a" / "pipeline").load()
    assert staged_snapshot is not None
    assert staged_snapshot["display"]["permissions"][0]["inputId"] == "permission-cross-sandbox"

    assert SessionBackupStagingWorker(staging_root, backup_root).run_once() == 1
    sandbox_3_config = tmp_path / "sandbox-3"
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(sandbox_3_config))
    storage_3 = SessionStorage(projects_dir=sandbox_3_config / "projects")
    service_3 = SessionBackupService(storage_3, retry_delays=())
    restored = service_3.restore_session(str(cwd), session_id)
    restored_snapshot = A2APipelineSnapshotStore(
        a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    ).load()

    assert restored.restored is True
    assert restored_snapshot is not None
    assert restored_snapshot["display"]["permissions"][0]["inputId"] == "permission-cross-sandbox"

    from iac_code.a2a.executor import _persist_normal_permission_snapshot_resolution

    response = PermissionResponse(
        task_id="task-normal",
        context_id=context_id,
        request_task_id="task-normal",
        input_id="permission-cross-sandbox",
        tool_use_id="tool-cross-sandbox",
        decision="allow_once",
    )
    restored_executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics()),
        model="qwen3.6-plus",
        backup_service=service_3,
    )
    await _persist_normal_permission_snapshot_resolution(
        cwd=str(cwd),
        session_id=session_id,
        response=response,
        decision="allow_once",
        handoff_proven=restored_executor._normal_handoff_has_state_proof(
            cwd=str(cwd),
            session_id=session_id,
        ),
    )
    resolved_snapshot = A2APipelineSnapshotStore(
        a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    ).load()

    assert resolved_snapshot is not None
    resolved_permission = resolved_snapshot["display"]["permissions"][0]
    assert resolved_permission["pending"] is False
    assert resolved_permission["decision"] == "allow_once"
    resolved_backup = service_3.backup_session(
        str(cwd),
        session_id,
        reason=BackupReason.INPUT_REQUIRED,
        critical=True,
    )
    assert resolved_backup.shared_committed is True


@pytest.mark.asyncio
async def test_current_generation_proof_clears_stale_active_task_and_runtime(monkeypatch, tmp_path) -> None:
    backup_root = tmp_path / "backup"
    config_dir = tmp_path / "sandbox"
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    context_id = "ctx-current-handoff"
    session_id = "session-current-handoff"
    task_id = "task-pipeline"
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(backup_root))
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    storage = SessionStorage(projects_dir=config_dir / "projects")
    storage.ensure_v2_session_dir_for_new_session(str(cwd), session_id)
    session_dir = storage.session_dir(str(cwd), session_id)
    (session_dir / "a2a").mkdir()
    context_snapshot = A2AContextSnapshot(
        context_id=context_id,
        session_id=session_id,
        cwd=str(cwd),
        active_task_id=task_id,
    )
    (session_dir / "a2a" / "context.json").write_text(json.dumps(context_snapshot.__dict__), encoding="utf-8")
    service = SessionBackupService(storage, retry_delays=())
    service.initialize_session(str(cwd), session_id)
    handoff_data = {"action": "switch_to_normal", "targetMode": "normal", "summary": "handoff"}
    pending_handoff = {
        "schemaVersion": "1.0",
        "eventId": "event-handoff-pending",
        "sequence": 7,
        "eventType": "pipeline_handoff_ready",
        "scope": "pipeline",
        "pipelineRunId": context_id,
        "taskId": task_id,
        "contextId": context_id,
        "pipelineName": "selling",
        "status": "completed",
        "visibility": "pending_backup",
        "data": handoff_data,
    }
    committed_handoff = {**pending_handoff, "eventId": "event-handoff", "sequence": 8, "visibility": "committed"}
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    journal = A2APipelineJournal(pipeline_dir)
    journal.append(pending_handoff, durable=True)
    journal.append(committed_handoff, durable=True)
    A2APipelineSnapshotStore(pipeline_dir).save(reduce_pipeline_events([pending_handoff, committed_handoff]))
    service.backup_session(
        str(cwd),
        session_id,
        reason=BackupReason.HANDOFF_READY,
        critical=True,
        publication_proofs={NORMAL_HANDOFF_PROOF_KEY: BackupPublicationProof.from_envelope(committed_handoff)},
    )

    persistence = A2APersistenceStore(tmp_path / "a2a-persistence")
    persistence.save_context(context_snapshot)
    stale_runtime = SimpleNamespace(closed=False)

    async def close_stale_runtime() -> None:
        stale_runtime.closed = True

    stale_runtime.aclose = close_stale_runtime
    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    context = await store.get_or_create_context(
        context_id=context_id,
        cwd=str(cwd),
        runtime_factory=lambda _session_id: stale_runtime,
    )
    context.active_task_id = task_id
    store.mirror_context(context)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus", backup_service=service)

    result = await executor._reconcile_session_before_route(context_id=context_id, cwd=str(cwd))

    assert result is not None and result.action == "current"
    assert result.payload_changed is False
    assert stale_runtime.closed is True
    assert store._contexts[context_id].active_task_id is None
    assert persistence.load_context(context_id).active_task_id is None
    assert await executor._should_route_pipeline_handoff_to_normal(context_id=context_id, cwd=str(cwd)) is True


@pytest.mark.asyncio
async def test_reconcile_rejects_running_context_task_before_filesystem_mutation(tmp_path) -> None:
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    calls: list[str] = []

    class RecordingBackupService:
        def reconcile_session(self, *_args, **_kwargs) -> SessionReconcileResult:
            calls.append("reconcile")
            return SessionReconcileResult(enabled=True, action="current")

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    context = await store.get_or_create_context(
        context_id="ctx-active",
        cwd=str(cwd),
        runtime_factory=lambda _session_id: FakeRuntime(),
    )
    task = await store.get_or_create_task(task_id="task-active", context_id=context.context_id)
    running = asyncio.create_task(asyncio.sleep(60))
    task.active_task = running
    context.active_task_id = task.task_id
    store.mirror_context(context)
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        backup_service=RecordingBackupService(),
    )

    try:
        with pytest.raises(ValueError, match="A2A context not found"):
            await executor._reconcile_session_before_route(context_id=context.context_id, cwd=str(cwd))
    finally:
        running.cancel()
        with pytest.raises(asyncio.CancelledError):
            await running

    assert calls == []


@pytest.mark.asyncio
async def test_reconcile_rejects_context_execution_start_before_filesystem_mutation(tmp_path) -> None:
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    calls: list[str] = []

    class RecordingBackupService:
        def reconcile_session(self, *_args, **_kwargs) -> SessionReconcileResult:
            calls.append("reconcile")
            return SessionReconcileResult(enabled=True, action="current")

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    context = await store.get_or_create_context(
        context_id="ctx-starting",
        cwd=str(cwd),
        runtime_factory=lambda _session_id: FakeRuntime(),
    )
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        backup_service=RecordingBackupService(),
    )
    token = await store.begin_context_execution(context.context_id)

    try:
        with pytest.raises(ValueError, match="A2A context not found"):
            await executor._reconcile_session_before_route(context_id=context.context_id, cwd=str(cwd))
    finally:
        await store.end_context_execution(context.context_id, token)

    assert calls == []


@pytest.mark.asyncio
async def test_reconcile_cancellation_holds_lock_until_background_thread_finishes(tmp_path) -> None:
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()

    class BlockingBackupService:
        def reconcile_session(self, *_args, **_kwargs) -> SessionReconcileResult:
            started.set()
            try:
                release.wait(timeout=5)
                return SessionReconcileResult(enabled=True, action="current")
            finally:
                finished.set()

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    context = await store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(cwd),
        runtime_factory=lambda _session_id: FakeRuntime(),
    )
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        backup_service=BlockingBackupService(),
    )
    reconciliation = asyncio.create_task(
        executor._reconcile_session_before_route(context_id=context.context_id, cwd=str(cwd))
    )
    while not started.is_set():
        await asyncio.sleep(0)

    reconciliation.cancel()
    await asyncio.sleep(0.05)
    lock_held_while_thread_runs = store.reconciliation_lock(context.context_id).locked()
    lease_attempt = asyncio.create_task(store.begin_context_execution(context.context_id))
    await asyncio.sleep(0)
    lease_waited_for_thread = not lease_attempt.done()
    release.set()
    with pytest.raises(asyncio.CancelledError):
        await reconciliation
    token = await lease_attempt
    await store.end_context_execution(context.context_id, token)

    assert finished.is_set()
    assert lock_held_while_thread_runs is True
    assert lease_waited_for_thread is True


class SnapshotReadingBackupService:
    def __init__(self) -> None:
        self.snapshots: list[tuple[BackupReason, dict, dict]] = []
        self.calls: list[tuple[str, str, BackupReason, bool]] = []

    def backup_session(self, cwd: str, session_id: str, *, reason: BackupReason, critical: bool) -> None:
        self.calls.append((cwd, session_id, reason, critical))
        session_dir = SessionStorage().session_dir(cwd, session_id)
        task_snapshot = json.loads((session_dir / "a2a" / "task.json").read_text(encoding="utf-8"))
        context_snapshot = json.loads((session_dir / "a2a" / "context.json").read_text(encoding="utf-8"))
        self.snapshots.append((reason, task_snapshot, context_snapshot))


class UnsuccessfulBackupService:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, BackupReason, bool]] = []

    def backup_session(self, cwd: str, session_id: str, *, reason: BackupReason, critical: bool) -> BackupResult:
        self.calls.append((cwd, session_id, reason, critical))
        return BackupResult(enabled=True, succeeded=False, error="backup destination unavailable")


class UnsuccessfulBackupServiceWithoutError:
    def backup_session(self, cwd: str, session_id: str, *, reason: BackupReason, critical: bool) -> BackupResult:
        return BackupResult(enabled=True, succeeded=False, error=None)


class BlockedBackupServiceWithRetries:
    def backup_session(self, cwd: str, session_id: str, *, reason: BackupReason, critical: bool) -> BackupResult:
        raise SessionBackupBlocked("backup destination unavailable", retry_count=2)


class BackupBlockedMetrics(NoOpA2AMetrics):
    def __init__(self) -> None:
        self.backup_blocked: list[tuple[str, bool]] = []
        self.backup_failed: list[tuple[str, bool, int]] = []
        self.backup_succeeded: list[tuple[str, bool, int]] = []
        self.executor_error = 0
        self.task_canceled = 0
        self.task_failed = 0

    def record_backup_blocked(self, *, reason: str, recoverable: bool) -> None:
        self.backup_blocked.append((reason, recoverable))

    def record_backup_failed(self, *, reason: str, critical: bool, retry_count: int) -> None:
        self.backup_failed.append((reason, critical, retry_count))

    def record_backup_succeeded(self, *, reason: str, critical: bool, retry_count: int) -> None:
        self.backup_succeeded.append((reason, critical, retry_count))

    def record_executor_error(self) -> None:
        self.executor_error += 1

    def record_task_canceled(self) -> None:
        self.task_canceled += 1

    def record_task_failed(self) -> None:
        self.task_failed += 1


class ExplodingBackupMetrics(NoOpA2AMetrics):
    def record_backup_blocked(self, *, reason: str, recoverable: bool) -> None:
        raise RuntimeError("metrics sink failed with token=abc123")

    def record_backup_failed(self, *, reason: str, critical: bool, retry_count: int) -> None:
        raise RuntimeError("metrics sink failed with token=abc123")

    def record_backup_succeeded(self, *, reason: str, critical: bool, retry_count: int) -> None:
        raise RuntimeError("metrics sink failed with token=abc123")


class FakeContextManager:
    def __init__(self) -> None:
        self.raw_messages: list[Message] = []

    def add_raw_message(self, message: dict[str, object]) -> Message:
        converted = Message(role=str(message.get("role", "user")), content=str(message.get("content", "")))
        self.raw_messages.append(converted)
        return converted


class A2APromptCommandFakeLoop:
    def __init__(self, *, cwd: str | None = None, session_id: str = "session-1") -> None:
        self.context_manager = FakeContextManager()
        self.prompts: list[object] = []
        self.continued = False
        self.context_modifiers: list[object] = []
        self._session_storage = SessionStorage() if cwd is not None else None
        self._cwd = cwd
        self._session_id = session_id
        self._current_git_branch = None

    async def run_streaming(self, prompt: object):
        self.prompts.append(prompt)
        yield TextDeltaEvent(text=f"unexpected raw prompt: {prompt}")

    async def continue_streaming(self):
        self.continued = True
        yield TextDeltaEvent(text="MCP prompt executed")

    def _apply_context_modifier(self, modifier: object) -> None:
        self.context_modifiers.append(modifier)


class FakeA2AMCPPromptManager:
    def __init__(self) -> None:
        self.called_with: dict[str, object] | None = None

    def list_prompts(self) -> list[object]:
        return [
            SimpleNamespace(
                server_name="ros",
                prompt_name="review",
                public_name="mcp__ros__review",
                description="Review ROS template",
                arguments={"template": {"required": True}},
                original_server_name="ros",
                original_prompt_name="review",
            )
        ]

    async def get_prompt(self, server_name: str, prompt_name: str, arguments: dict[str, str]):
        self.called_with = {
            "server_name": server_name,
            "prompt_name": prompt_name,
            "arguments": dict(arguments),
        }
        return {
            "messages": [
                {
                    "role": "user",
                    "content": {
                        "type": "text",
                        "text": f"A2A_MCP_PROMPT_EXECUTED:{arguments['template']}",
                    },
                }
            ]
        }


class FailingA2AMCPPromptManager(FakeA2AMCPPromptManager):
    async def get_prompt(self, server_name: str, prompt_name: str, arguments: dict[str, str]):
        self.called_with = {
            "server_name": server_name,
            "prompt_name": prompt_name,
            "arguments": dict(arguments),
        }
        raise RuntimeError("MCP prompt server failed with access_token=super-secret-token")


def _mcp_prompt_command_registry(manager: FakeA2AMCPPromptManager) -> CommandRegistry:
    registry = CommandRegistry()
    warnings = register_mcp_prompt_commands(registry, manager)
    assert warnings == []
    return registry


@pytest.fixture(autouse=True)
def default_normal_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("IAC_CODE_MODE", raising=False)


@pytest.mark.asyncio
async def test_backup_session_async_uses_translatable_fallback_for_missing_error() -> None:
    with pytest.raises(SessionBackupBlocked, match="Session backup failed"):
        await backup_session_async(
            UnsuccessfulBackupServiceWithoutError(),
            "/repo",
            "session-1",
            reason=BackupReason.TERMINAL,
            critical=True,
        )


@pytest.mark.asyncio
async def test_backup_session_async_records_retry_count_from_blocked_exception() -> None:
    metrics = BackupBlockedMetrics()

    with pytest.raises(SessionBackupBlocked):
        await backup_session_async(
            BlockedBackupServiceWithRetries(),
            "/repo",
            "session-1",
            reason=BackupReason.TERMINAL,
            critical=True,
            metrics=metrics,
        )

    assert metrics.backup_failed == [(BackupReason.TERMINAL.value, True, 2)]


@pytest.mark.asyncio
async def test_backup_session_async_swallows_metrics_errors_for_noncritical_failure() -> None:
    result = await backup_session_async(
        UnsuccessfulBackupService(),
        "/repo",
        "session-1",
        reason=BackupReason.NORMAL_TURN_END,
        critical=False,
        metrics=ExplodingBackupMetrics(),
    )

    assert result is not None
    assert result.succeeded is False


@pytest.mark.asyncio
async def test_backup_session_async_cancellation_waits_for_worker() -> None:
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()

    class BlockingBackupService:
        def backup_session(self, *_args, **_kwargs) -> BackupResult:
            started.set()
            try:
                release.wait(timeout=5)
                return BackupResult(enabled=True)
            finally:
                finished.set()

    backup = asyncio.create_task(
        backup_session_async(
            BlockingBackupService(),
            "/repo",
            "session-1",
            reason=BackupReason.NORMAL_TURN_END,
            critical=False,
        )
    )
    while not started.is_set():
        await asyncio.sleep(0)

    backup.cancel()
    await asyncio.sleep(0.05)

    assert backup.done() is False
    assert finished.is_set() is False

    release.set()
    with pytest.raises(asyncio.CancelledError):
        await backup
    assert finished.is_set() is True


def test_normal_handoff_without_committed_visibility_has_no_backup_ack() -> None:
    assert (
        _normal_handoff_has_backup_ack(
            {
                "action": "switch_to_normal",
                "targetMode": "normal",
            },
            [],
        )
        is False
    )


@pytest.mark.asyncio
async def test_executor_runs_prompt_and_finishes_input_required(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    backup_service = SnapshotReadingBackupService()
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus", backup_service=backup_service)
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    assert loop.prompts == ["hello"]
    states = [dump(event)["status"]["state"] for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    assert states[0] == "TASK_STATE_SUBMITTED"
    assert "TASK_STATE_WORKING" in states
    assert states[-1] == "TASK_STATE_INPUT_REQUIRED"
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert "".join(record.output_text) == "hi"
    final_events = [
        dump(event)
        for event in queue.events
        if isinstance(event, TaskStatusUpdateEvent)
        and dump(event).get("metadata", {}).get("iac_code", {}).get("assistantFinal", {}).get("complete") is True
    ]
    assert final_events[0]["status"]["message"]["parts"][0]["text"] == "hi"


@pytest.mark.asyncio
async def test_normal_terminal_has_no_later_context_snapshot_write(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    terminal_delivered = asyncio.Event()
    release_terminal_consumer = asyncio.Event()

    class BlockingTerminalQueue(FakeEventQueue):
        async def enqueue_event(self, event) -> None:
            await super().enqueue_event(event)
            if isinstance(event, TaskStatusUpdateEvent) and event.status.state == TaskState.TASK_STATE_INPUT_REQUIRED:
                terminal_delivered.set()
                await release_terminal_consumer.wait()

    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([TextDeltaEvent(text="done")]),
        session_id="session-terminal-order",
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    backup_service = SnapshotReadingBackupService()
    post_terminal_mirrors: list[str | None] = []
    original_mirror_context = store.mirror_context

    def recording_mirror_context(record) -> None:
        if terminal_delivered.is_set():
            post_terminal_mirrors.append(record.active_task_id)
        original_mirror_context(record)

    monkeypatch.setattr(store, "mirror_context", recording_mirror_context)
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        backup_service=backup_service,
    )
    queue = BlockingTerminalQueue()
    execution = asyncio.create_task(
        executor.execute(
            FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}),
            queue,
        )
    )

    await asyncio.wait_for(terminal_delivered.wait(), timeout=2)
    assert backup_service.calls[-1][2] is BackupReason.NORMAL_TURN_END
    release_terminal_consumer.set()
    await execution

    assert post_terminal_mirrors == []


@pytest.mark.asyncio
async def test_executor_publishes_only_last_assistant_message_as_authoritative_final(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    loop = FakeAgentLoop(
        [
            MessageStartEvent(message_id="planning"),
            TextDeltaEvent(text="I will inspect the VPC first."),
            MessageEndEvent(stop_reason="tool_use", usage=Usage()),
            ToolResultEvent(tool_use_id="tool-1", tool_name="aliyun_api", result="done"),
            MessageStartEvent(message_id="final"),
            TextDeltaEvent(text="VSwitch deployment completed."),
            MessageEndEvent(stop_reason="end_turn", usage=Usage()),
        ]
    )
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    queue = FakeEventQueue()

    await IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics()),
        model="qwen3.6-plus",
    ).execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    final_events = [
        dump(event)
        for event in queue.events
        if isinstance(event, TaskStatusUpdateEvent)
        and dump(event).get("metadata", {}).get("iac_code", {}).get("assistantFinal", {}).get("complete") is True
    ]
    assert len(final_events) == 1
    assert final_events[0]["status"]["message"]["parts"][0]["text"] == "VSwitch deployment completed."


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "segments, expected",
    [
        ([("first", "A", "max_tokens"), ("final", "B", "end_turn")], "AB"),
        ([("first", "A", "max_tokens"), ("second", "B", "max_tokens"), ("final", "C", "end_turn")], "ABC"),
        (
            [
                ("first", "A", "max_tokens"),
                ("discarded", "X", "max_tokens"),
                ("discarded", "", "discard"),
                ("final", "B", "end_turn"),
            ],
            "AB",
        ),
        (
            [("first", "A", "max_tokens"), ("retry", "X", None), ("retry", "", "discard"), ("final", "B", None)],
            "AB",
        ),
        ([("first", "A", "max_tokens"), ("tool", "planning", "tool_use"), ("final", "B", "end_turn")], "B"),
    ],
)
async def test_executor_joins_output_limit_continuations_in_authoritative_final(
    monkeypatch, tmp_path, segments, expected
):
    events = []
    for message_id, text, stop_reason in segments:
        if stop_reason == "discard":
            events.append(TombstoneEvent(message_id=message_id))
            continue
        events.extend([MessageStartEvent(message_id=message_id), TextDeltaEvent(text=text)])
        if stop_reason is not None:
            events.append(MessageEndEvent(stop_reason=stop_reason, usage=Usage()))
    runtime = FakeRuntime(agent_loop=FakeAgentLoop(events), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda _options: runtime)
    queue = FakeEventQueue()

    await IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus").execute(
        FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue
    )

    final_events = [
        dump(event)
        for event in queue.events
        if isinstance(event, TaskStatusUpdateEvent)
        and dump(event).get("metadata", {}).get("iac_code", {}).get("assistantFinal", {}).get("complete") is True
    ]
    assert len(final_events) == 1
    assert final_events[0]["status"]["message"]["parts"][0]["text"] == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("blocked", [False, True])
async def test_fatal_error_waits_for_backup_before_sdk_terminal_publication(monkeypatch, tmp_path, blocked):
    from a2a.server.events.event_consumer import EventConsumer
    from a2a.server.events.event_queue import EventQueueLegacy
    from a2a.server.tasks.task_manager import TaskManager

    started, release = asyncio.Event(), asyncio.Event()

    async def backup(*_args, reason, critical, **_kwargs):
        assert reason is BackupReason.TERMINAL and critical
        started.set()
        await release.wait()
        if blocked:
            raise SessionBackupBlocked("backup destination unavailable", retry_count=0)

    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([ErrorEvent(error="original", is_retryable=False, i18n_message_id="original")])
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda _options: runtime)
    monkeypatch.setattr("iac_code.a2a.executor.backup_session_async", backup)
    monkeypatch.setattr("iac_code.a2a.events.translate_message", lambda _msgid, *, language: language)
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    queue = EventQueueLegacy()
    consumer = EventConsumer(queue)
    manager = TaskManager(store, ServerCallContext(), "task-1", "ctx-1", None)
    seen = []

    async def consume():
        async for event in consumer.consume_all():
            await manager.process(event)
            if isinstance(event, TaskStatusUpdateEvent):
                seen.append(dump(event))

    consuming = asyncio.create_task(consume())
    producer = asyncio.create_task(
        IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus").execute(
            FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path), "preferredLanguage": "zh"}}), queue
        )
    )
    try:
        await asyncio.wait_for(started.wait(), timeout=2)
        assert not queue.is_closed()
        assert not any(update["status"]["state"] == "TASK_STATE_FAILED" for update in seen)
        release.set()
        await asyncio.wait_for(producer, timeout=2)
        await asyncio.wait_for(consuming, timeout=2)

        expected = "TASK_STATE_INPUT_REQUIRED" if blocked else "TASK_STATE_FAILED"
        assert seen[-1]["status"]["state"] == expected
        assert TaskState.Name((await store.get("task-1")).status.state) == expected
        assert (await store.get_task_record("task-1")).state == ("input-required" if blocked else "failed")
        assert bool(seen[-1].get("metadata", {}).get("iac_code", {}).get("backupBlocked")) is blocked
        if not blocked:
            assert seen[-1]["status"]["message"]["parts"][0]["text"] == "zh"
    finally:
        release.set()
        for task in (producer, consuming):
            if not task.done():
                task.cancel()
        await asyncio.gather(producer, consuming, return_exceptions=True)
        await store.stop_cleanup_loop()


@pytest.mark.asyncio
async def test_fatal_stream_error_survives_cancellation_during_stream_close(monkeypatch, tmp_path):
    closing = asyncio.Event()
    release = asyncio.Event()

    class FailingLoop:
        async def run_streaming(self, _prompt):
            try:
                yield ErrorEvent(error="output limit exhausted", is_retryable=False)
            finally:
                closing.set()
                await release.wait()

    runtime = FakeRuntime(agent_loop=FailingLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda _options: runtime)
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    running = asyncio.create_task(
        executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)
    )
    try:
        await asyncio.wait_for(closing.wait(), timeout=2)
        running.cancel()
        await asyncio.wait_for(running, timeout=2)
    finally:
        release.set()
        if not running.done():
            running.cancel()
        await asyncio.gather(running, return_exceptions=True)

    updates = [dump(event) for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    states = [update["status"]["state"] for update in updates]
    assert states[-1] == "TASK_STATE_FAILED"
    assert "TASK_STATE_CANCELED" not in states
    assert not any(update.get("metadata", {}).get("iac_code", {}).get("assistantFinal") for update in updates)
    assert (await store.get_task_record("task-1")).state == "failed"


@pytest.mark.asyncio
async def test_fatal_error_stops_deferred_prompts_and_closes_stream(monkeypatch, tmp_path):
    calls = []
    closed = []

    class FatalLoop:
        async def run_streaming(self, prompt):
            calls.append(prompt)
            try:
                yield ErrorEvent(error="output limit exhausted", is_retryable=False)
            finally:
                closed.append(prompt)

    monkeypatch.setattr("iac_code.a2a.executor._a2a_cleanup_ledger_unavailable", lambda *_args, **_kwargs: False)
    monkeypatch.setattr(
        "iac_code.a2a.executor._a2a_prompts_after_cleanup", lambda **_kwargs: (["first", "second"], True)
    )
    events = [
        event
        async for event in _stream_a2a_normal_events(
            runtime=FakeRuntime(agent_loop=FatalLoop()),
            prompt="original",
            prompt_text="original",
            cleanup_ledger=None,
            cleanup_publisher=None,
            cleanup_only=False,
            cwd=str(tmp_path),
            session_id="session-1",
        )
    ]

    assert len(events) == 1 and isinstance(events[0], ErrorEvent)
    assert calls == closed == ["first"]


@pytest.mark.asyncio
async def test_executor_enables_a2a_safe_mode_for_normal_runtime_from_env(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    captured_options = {}

    def fake_create_agent_runtime(options):
        captured_options["a2a_safe_mode"] = getattr(options, "a2a_safe_mode", False)
        return FakeRuntime(agent_loop=loop, session_id=options.session_id)

    monkeypatch.setenv("IAC_CODE_A2A_SAFE_MODE", "1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fake_create_agent_runtime)

    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )

    assert captured_options["a2a_safe_mode"] is True


@pytest.mark.asyncio
async def test_executor_does_not_enable_a2a_safe_mode_for_unknown_env_value(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    captured_options = {}

    def fake_create_agent_runtime(options):
        captured_options["a2a_safe_mode"] = getattr(options, "a2a_safe_mode", False)
        return FakeRuntime(agent_loop=loop, session_id=options.session_id)

    monkeypatch.setenv("IAC_CODE_A2A_SAFE_MODE", "definitely")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fake_create_agent_runtime)

    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )

    assert captured_options["a2a_safe_mode"] is False


@pytest.mark.asyncio
async def test_executor_executes_mcp_prompt_command_before_llm(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    loop = A2APromptCommandFakeLoop(cwd=str(tmp_path), session_id="session-1")
    manager = FakeA2AMCPPromptManager()
    runtime = FakeRuntime(
        agent_loop=loop,
        session_id="session-1",
        command_registry=_mcp_prompt_command_registry(manager),
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(
        text="/mcp__ros__review template=manual-real",
        metadata={"iac_code": {"cwd": str(tmp_path)}},
    )

    await executor.execute(context, queue)

    assert loop.prompts == []
    assert loop.continued is True
    assert [message.content for message in loop.context_manager.raw_messages] == [
        "user: A2A_MCP_PROMPT_EXECUTED:manual-real"
    ]
    persisted = SessionStorage().load(str(tmp_path), "session-1")
    assert [message.content for message in persisted] == ["user: A2A_MCP_PROMPT_EXECUTED:manual-real"]
    assert all("/mcp__ros__review" not in str(message.content) for message in persisted)
    assert manager.called_with == {
        "server_name": "ros",
        "prompt_name": "review",
        "arguments": {"template": "manual-real"},
    }
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert "".join(record.output_text) == "MCP prompt executed"


@pytest.mark.asyncio
async def test_executor_mcp_prompt_missing_required_argument_fails_before_llm(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    loop = A2APromptCommandFakeLoop(cwd=str(tmp_path), session_id="session-1")
    manager = FakeA2AMCPPromptManager()
    runtime = FakeRuntime(
        agent_loop=loop,
        session_id="session-1",
        command_registry=_mcp_prompt_command_registry(manager),
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(
        text="/mcp__ros__review",
        metadata={"iac_code": {"cwd": str(tmp_path)}},
    )

    await executor.execute(context, queue)

    assert loop.prompts == []
    assert loop.context_manager.raw_messages == []
    assert manager.called_with is None
    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    text = dumped["status"]["message"]["parts"][0]["text"]
    assert text == "ValueError: Missing required MCP prompt argument: template"
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert record.state == "failed"


@pytest.mark.asyncio
async def test_executor_mcp_prompt_server_error_fails_before_llm_and_preserves_user_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    loop = A2APromptCommandFakeLoop(cwd=str(tmp_path), session_id="session-1")
    manager = FailingA2AMCPPromptManager()
    runtime = FakeRuntime(
        agent_loop=loop,
        session_id="session-1",
        command_registry=_mcp_prompt_command_registry(manager),
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(
        text="/mcp__ros__review template=manual-real",
        metadata={"iac_code": {"cwd": str(tmp_path)}},
    )

    await executor.execute(context, queue)

    assert loop.prompts == []
    assert loop.context_manager.raw_messages == []
    assert manager.called_with == {
        "server_name": "ros",
        "prompt_name": "review",
        "arguments": {"template": "manual-real"},
    }
    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    text = dumped["status"]["message"]["parts"][0]["text"]
    assert text.startswith("RuntimeError: MCP prompt server failed with access_token=")
    assert "super-secret-token" in text


@pytest.mark.asyncio
async def test_executor_does_not_execute_non_mcp_prompt_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    registry = CommandRegistry()
    registry.register(
        PromptCommand(
            name="regular_review",
            description="Review local context",
            skill=SkillDefinition(
                name="regular_review",
                description="Review local context",
                frontmatter=SkillFrontmatter(description="Review local context"),
                content="Review local context: {{args}}",
                source=SkillSource.PROJECT,
                file_path=str(tmp_path / "skills" / "regular_review.md"),
                content_length=0,
            ),
            source=SkillSource.PROJECT,
        )
    )
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1", command_registry=registry)
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")
    await executor.execute(
        FakeRequestContext(
            text="/regular_review topic=iac",
            metadata={"iac_code": {"cwd": str(tmp_path)}},
        ),
        FakeEventQueue(),
    )

    assert loop.prompts == ["/regular_review topic=iac"]


@pytest.mark.asyncio
async def test_executor_does_not_execute_mcp_resource_skill_as_prompt_command(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    registry = CommandRegistry()
    registry.register(
        PromptCommand(
            name="mcp__ros__resource_skill",
            description="Remote resource skill",
            skill=SkillDefinition(
                name="mcp__ros__resource_skill",
                description="Remote resource skill",
                frontmatter=SkillFrontmatter(description="Remote resource skill"),
                content="Resource skill content: {{args}}",
                source=SkillSource.PROJECT,
                file_path="mcp://ros/skill://ros/resource_skill",
                content_length=0,
            ),
            source=SkillSource.PROJECT,
        )
    )
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1", command_registry=registry)
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")
    await executor.execute(
        FakeRequestContext(
            text="/mcp__ros__resource_skill topic=iac",
            metadata={"iac_code": {"cwd": str(tmp_path)}},
        ),
        FakeEventQueue(),
    )

    assert loop.prompts == ["/mcp__ros__resource_skill topic=iac"]


@pytest.mark.asyncio
async def test_executor_does_not_execute_mcp_resource_skill_with_prompt_path_segment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    registry = CommandRegistry()
    registry.register(
        PromptCommand(
            name="mcp__ros__skill_prompt",
            description="Remote resource skill containing prompt path segment",
            skill=SkillDefinition(
                name="mcp__ros__skill_prompt",
                description="Remote resource skill containing prompt path segment",
                frontmatter=SkillFrontmatter(description="Remote resource skill containing prompt path segment"),
                content="Resource skill content: {{args}}",
                source=SkillSource.PROJECT,
                file_path="mcp://ros/skill://ros/prompt/foo",
                content_length=0,
            ),
            source=SkillSource.PROJECT,
        )
    )
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1", command_registry=registry)
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")
    await executor.execute(
        FakeRequestContext(
            text="/mcp__ros__skill_prompt topic=iac",
            metadata={"iac_code": {"cwd": str(tmp_path)}},
        ),
        FakeEventQueue(),
    )

    assert loop.prompts == ["/mcp__ros__skill_prompt topic=iac"]


@pytest.mark.asyncio
async def test_executor_restores_backup_only_session_for_persisted_context(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    config_dir = tmp_path / "config"
    backup_root = tmp_path / "backup"
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    cwd = str(workspace)
    session_id = "backup-only-session"
    context_id = "ctx-restore"
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(backup_root))
    backup_storage = SessionStorage(projects_dir=backup_root / "projects")
    backup_storage.save(cwd, session_id, [Message(role="user", content="from backup")], git_branch=None)
    backup_session_dir = backup_storage.session_dir(cwd, session_id)
    (backup_session_dir / "a2a").mkdir()
    (backup_session_dir / "a2a" / "context.json").write_text(
        json.dumps(A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=cwd).__dict__),
        encoding="utf-8",
    )
    SessionBackupService(backup_storage).initialize_session(cwd, session_id)
    persistence = A2APersistenceStore(tmp_path / "a2a-persistence")
    persistence.save_context(A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=cwd))
    captured_options = {}
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])

    def fake_create_agent_runtime(options):
        captured_options["session_id"] = options.session_id
        captured_options["resume_messages"] = options.resume_messages
        return FakeRuntime(agent_loop=loop, session_id=options.session_id)

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fake_create_agent_runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(context_id=context_id, metadata={"iac_code": {"cwd": cwd}}),
        FakeEventQueue(),
    )

    restored_storage = SessionStorage(projects_dir=config_dir / "projects")
    assert captured_options["session_id"] == session_id
    assert captured_options["resume_messages"][0].content == "from backup"
    assert restored_storage.load(cwd, session_id)[0].content == "from backup"


@pytest.mark.asyncio
async def test_executor_runs_noncritical_backup_after_normal_turn_without_failing_task(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    backup_service = FailingBackupService()
    metrics = BackupBlockedMetrics()

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        metrics=metrics,
        backup_service=backup_service,
    )
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    assert [(reason, critical) for *_ids, reason, critical in backup_service.calls] == [
        (BackupReason.NORMAL_TURN_END, False)
    ]
    assert dump(queue.events[-1])["status"]["state"] == "TASK_STATE_INPUT_REQUIRED"
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert record.state == "input-required"
    assert "A2A session backup failed" in caplog.text
    assert "reason=normal_turn_end" in caplog.text
    assert "retry_count=0" in caplog.text
    assert metrics.backup_failed == [(BackupReason.NORMAL_TURN_END.value, False, 0)]


@pytest.mark.asyncio
async def test_executor_mirrors_input_required_before_normal_turn_backup(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    backup_service = SnapshotReadingBackupService()

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics()),
        model="qwen3.6-plus",
        backup_service=backup_service,
    )

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), FakeEventQueue())

    assert len(backup_service.snapshots) == 1
    reason, task_snapshot, context_snapshot = backup_service.snapshots[0]
    assert reason == BackupReason.NORMAL_TURN_END
    assert task_snapshot["state"] == "input-required"
    assert context_snapshot["active_task_id"] is None


@pytest.mark.asyncio
async def test_executor_mirrors_failed_terminal_before_terminal_backup(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    class ExplodingLoop:
        async def run_streaming(self, prompt: str):
            raise RuntimeError("boom")
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=ExplodingLoop(), session_id="session-1")
    backup_service = SnapshotReadingBackupService()

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics()),
        model="qwen3.6-plus",
        backup_service=backup_service,
    )

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), FakeEventQueue())

    assert len(backup_service.snapshots) == 1
    reason, task_snapshot, context_snapshot = backup_service.snapshots[0]
    assert reason == BackupReason.TERMINAL
    assert task_snapshot["state"] == "failed"
    assert context_snapshot["active_task_id"] is None
    assert [(reason, critical) for *_ids, reason, critical in backup_service.calls] == [(BackupReason.TERMINAL, True)]
    record = await executor._task_store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert record.state == "failed"


@pytest.mark.asyncio
async def test_executor_failed_terminal_backup_result_blocks_terminal_status(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    class ExplodingLoop:
        async def run_streaming(self, prompt: str):
            raise RuntimeError("boom")
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=ExplodingLoop(), session_id="session-1")
    backup_service = UnsuccessfulBackupService()
    metrics = BackupBlockedMetrics()

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        metrics=metrics,
        backup_service=backup_service,
    )
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    assert [(reason, critical) for *_ids, reason, critical in backup_service.calls] == [(BackupReason.TERMINAL, True)]
    states = [dump(event)["status"]["state"] for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    assert states[-1] == "TASK_STATE_INPUT_REQUIRED"
    assert "TASK_STATE_FAILED" not in states
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert record.state == "input-required"
    terminal_update = dump(queue.events[-1])
    backup_metadata = terminal_update["metadata"]["iac_code"]["backupBlocked"]
    assert backup_metadata["reason"] == BackupReason.TERMINAL.value
    assert backup_metadata["blockedTerminalState"] == "failed"
    assert backup_metadata["recoverable"] is True
    assert metrics.backup_blocked == [(BackupReason.TERMINAL.value, True)]
    assert metrics.backup_failed == [(BackupReason.TERMINAL.value, True, 0)]
    assert metrics.executor_error == 1
    assert metrics.task_failed == 1
    assert metrics.task_canceled == 0


@pytest.mark.asyncio
async def test_executor_terminal_backup_blocked_ignores_metrics_sink_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    class ExplodingLoop:
        async def run_streaming(self, prompt: str):
            raise RuntimeError("boom")
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=ExplodingLoop(), session_id="session-1")
    backup_service = UnsuccessfulBackupService()

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics()),
        model="qwen3.6-plus",
        metrics=ExplodingBackupMetrics(),
        backup_service=backup_service,
    )
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    states = [dump(event)["status"]["state"] for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    assert states[-1] == "TASK_STATE_INPUT_REQUIRED"
    terminal_update = dump(queue.events[-1])
    backup_metadata = terminal_update["metadata"]["iac_code"]["backupBlocked"]
    assert backup_metadata["reason"] == BackupReason.TERMINAL.value


@pytest.mark.asyncio
async def test_executor_mirrors_canceled_terminal_before_terminal_backup(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    started = asyncio.Event()

    class BlockingLoop:
        async def run_streaming(self, prompt: str):
            started.set()
            await asyncio.Future()
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=BlockingLoop(), session_id="session-1")
    backup_service = SnapshotReadingBackupService()

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics()),
        model="qwen3.6-plus",
        backup_service=backup_service,
    )
    execute_task = asyncio.create_task(
        executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), FakeEventQueue())
    )
    await started.wait()

    execute_task.cancel()
    await execute_task

    assert len(backup_service.snapshots) == 1
    reason, task_snapshot, context_snapshot = backup_service.snapshots[0]
    assert reason == BackupReason.TERMINAL
    assert task_snapshot["state"] == "canceled"
    assert context_snapshot["active_task_id"] is None
    assert [(reason, critical) for *_ids, reason, critical in backup_service.calls] == [(BackupReason.TERMINAL, True)]
    record = await executor._task_store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert record.state == "canceled"


@pytest.mark.asyncio
async def test_cancel_wait_returns_after_terminal_snapshot_staged_before_shared_publication(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    config_root = tmp_path / "config"
    staging_root = tmp_path / "staging"
    backup_root = tmp_path / "backup"
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    cwd = cwd.resolve()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_root))
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(backup_root))
    started = asyncio.Event()

    class BlockingLoop:
        async def run_streaming(self, prompt: str):
            started.set()
            await asyncio.Future()
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=BlockingLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    storage = SessionStorage(projects_dir=config_root / "projects")
    backup_service = StagedSessionBackupService(staging_root, storage, retry_delays=())
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        backup_service=backup_service,
    )
    execute_task = asyncio.create_task(
        executor.execute(
            FakeRequestContext(metadata={"iac_code": {"cwd": str(cwd)}}),
            FakeEventQueue(),
        )
    )
    await started.wait()
    context_record = await store.get_context_record("ctx-1")
    session_dir = storage.session_dir(str(cwd), context_record.session_id)
    (session_dir / "session.jsonl").write_text("terminal-v1\n", encoding="utf-8")
    cancel_queue = FakeEventQueue()

    await executor.cancel(FakeRequestContext(), cancel_queue)
    await execute_task

    snapshot = staging_root / "projects" / session_dir.parent.name / "{}_v1".format(context_record.session_id)
    staged_state = json.loads((snapshot / BACKUP_STATE_FILENAME).read_text(encoding="utf-8"))
    staged_task = json.loads((snapshot / "a2a" / "task.json").read_text(encoding="utf-8"))
    staged_context = json.loads((snapshot / "a2a" / "context.json").read_text(encoding="utf-8"))
    assert dump(cancel_queue.events[-1])["status"]["state"] == "TASK_STATE_CANCELED"
    assert staged_state["generation"] == 1
    assert staged_state["reason"] == BackupReason.TERMINAL.value
    assert (snapshot / "session.jsonl").read_text(encoding="utf-8") == "terminal-v1\n"
    assert staged_task["state"] == "canceled"
    assert staged_context["active_task_id"] is None
    assert not list(staging_root.rglob("*.copying"))
    assert not backup_root.exists()


@pytest.mark.asyncio
async def test_executor_canceled_terminal_backup_blocked_records_cancel_intent(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    started = asyncio.Event()

    class BlockingLoop:
        async def run_streaming(self, prompt: str):
            started.set()
            await asyncio.Future()
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=BlockingLoop(), session_id="session-1")
    backup_service = UnsuccessfulBackupService()
    metrics = BackupBlockedMetrics()

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        metrics=metrics,
        backup_service=backup_service,
    )
    queue = FakeEventQueue()
    execute_task = asyncio.create_task(
        executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)
    )
    await started.wait()

    execute_task.cancel()
    await execute_task

    assert [(reason, critical) for *_ids, reason, critical in backup_service.calls] == [(BackupReason.TERMINAL, True)]
    states = [dump(event)["status"]["state"] for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    assert states[-1] == "TASK_STATE_INPUT_REQUIRED"
    assert "TASK_STATE_CANCELED" not in states
    terminal_update = dump(queue.events[-1])
    backup_metadata = terminal_update["metadata"]["iac_code"]["backupBlocked"]
    assert backup_metadata["reason"] == BackupReason.TERMINAL.value
    assert backup_metadata["blockedTerminalState"] == "canceled"
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert record.state == "input-required"
    assert metrics.backup_blocked == [(BackupReason.TERMINAL.value, True)]
    assert metrics.backup_failed == [(BackupReason.TERMINAL.value, True, 0)]
    assert metrics.task_canceled == 1
    assert metrics.executor_error == 0
    assert metrics.task_failed == 0


@pytest.mark.asyncio
@pytest.mark.parametrize("safe_mode", ["0", "1"])
async def test_executor_keeps_initial_task_echo_canonical_without_changing_runtime_prompt(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, safe_mode: str
) -> None:
    from a2a.types import Message, Part, Role

    config_dir = tmp_path / "config"
    cwd = tmp_path / "workspace"
    config_dir.mkdir()
    cwd.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    monkeypatch.setenv("IAC_CODE_A2A_SAFE_MODE", safe_mode)
    loop = FakeAgentLoop([TextDeltaEvent(text="ok")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    prompt = f"paths: {cwd}/src/app.py {config_dir}/tool-results/session-1/result.txt /opt/iac-code-outside/config.yaml"
    metadata = {
        "iac_code": {
            "cwd": str(cwd),
            "llm_headers": {"Authorization": "Bearer top-secret"},
            "iac_code_api_key": "fake-provider-api-key",
            "alibaba_cloud_access_key_id": "fake-access-key-id",
            "alibaba_cloud_access_key_secret": "fake-access-key-secret",
            "alibaba_cloud_security_token": "fake-security-token",
        }
    }
    context = FakeRequestContext(text=prompt, metadata=metadata)
    context.message = Message(
        role=Role.ROLE_USER,
        parts=[Part(text=prompt)],
        metadata=metadata,
        message_id="msg-paths",
    )

    queue = FakeEventQueue()
    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")

    await executor.execute(context, queue)

    initial_task = next(event for event in queue.events if isinstance(event, Task))
    rendered = dump(initial_task)
    history = rendered["history"][0]
    assert history["parts"][0]["text"] == prompt
    assert history["metadata"] == {"iac_code": {"cwd": str(cwd)}}
    assert dump(context.message)["metadata"] == metadata
    assert "top-secret" not in str(rendered)
    assert str(cwd) in history["parts"][0]["text"]
    assert str(config_dir) in history["parts"][0]["text"]
    assert "/opt/iac-code-outside/config.yaml" in history["parts"][0]["text"]
    assert loop.prompts == [prompt]


@pytest.mark.asyncio
async def test_executor_publishes_mcp_warnings(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([TextDeltaEvent(text="hi")]),
        session_id="session-1",
        mcp_config_warnings=[
            SimpleNamespace(
                server_name="broken",
                code="connection_failed",
                message="MCP server failed with access_token=super-secret-token",
            )
        ],
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    backup_service = SnapshotReadingBackupService()
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus", backup_service=backup_service)
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    warning_events = [
        dump(event)
        for event in queue.events
        if isinstance(event, TaskStatusUpdateEvent)
        and "mcpWarning" in dump(event).get("metadata", {}).get("iac_code", {})
    ]
    assert len(warning_events) == 1
    assert warning_events[0]["status"]["message"]["parts"][0]["text"] == (
        "MCP warning: MCP server failed with access_token=[REDACTED]"
    )
    assert warning_events[0]["metadata"]["iac_code"]["mcpWarning"]["code"] == "connection_failed"
    assert "super-secret-token" not in repr(warning_events[0]["metadata"]["iac_code"]["mcpWarning"])


@pytest.mark.asyncio
async def test_executor_publishes_mcp_status_metadata(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    private_marker = "IAC_PRIVATE_COMMAND_ARG_MARKER_36_A2A"
    scoped_config = ScopedMCPServerConfig(
        config=MCPServerConfig.from_mapping("broken", {"command": "node", "args": ["server.js", private_marker]}),
        scope=MCPConfigScope.USER,
    )
    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([TextDeltaEvent(text="hi")]),
        session_id="session-1",
        mcp_manager=SimpleNamespace(
            list_connections=lambda: [
                SimpleNamespace(
                    name="broken",
                    scoped_config=scoped_config,
                    state=MCPConnectionState.FAILED,
                    error="access_token=super-secret-token",
                    capability_errors={},
                    tools=[],
                    resources=[],
                    prompts=[],
                    retry_count=2,
                    metadata=MCPConnectionMetadata(
                        state=MCPConnectionState.FAILED,
                        server_name="broken",
                        protocol_version="2025-06-18",
                    ),
                )
            ]
        ),
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    status_events = [dump(event) for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    states = [event["status"]["state"] for event in status_events]
    assert states[:2] == ["TASK_STATE_SUBMITTED", "TASK_STATE_WORKING"]
    mcp_status_indexes = [
        index
        for index, event in enumerate(status_events)
        if "mcpStatus" in event.get("metadata", {}).get("iac_code", {})
    ]
    assert mcp_status_indexes and mcp_status_indexes[0] >= 2
    status_events = [status_events[index] for index in mcp_status_indexes]
    assert len(status_events) == 1
    status = status_events[0]["metadata"]["iac_code"]["mcpStatus"]
    assert status["servers"][0]["serverName"] == "broken"
    assert status["servers"][0]["state"] == "failed"
    assert status["servers"][0]["protocolVersion"] == "2025-06-18"
    assert status["servers"][0]["retryCount"] == 2
    assert "super-secret-token" not in repr(status)
    assert private_marker not in repr(status)


@pytest.mark.asyncio
async def test_executor_publishes_initial_mcp_status_for_each_task_in_same_context(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([TextDeltaEvent(text="hi")]),
        session_id="session-1",
        mcp_manager=SimpleNamespace(
            list_connections=lambda: [
                SimpleNamespace(
                    name="remote",
                    state=MCPConnectionState.CONNECTED,
                    error=None,
                    capability_errors={},
                    tools=[],
                    resources=[],
                    prompts=[],
                    retry_count=0,
                    metadata=None,
                )
            ]
        ),
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    first_queue = FakeEventQueue()
    second_queue = FakeEventQueue()

    await executor.execute(
        FakeRequestContext(task_id="task-1", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}}),
        first_queue,
    )
    await executor.execute(
        FakeRequestContext(task_id="task-2", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}}),
        second_queue,
    )

    first_status_events = [dump(event) for event in first_queue.events if isinstance(event, TaskStatusUpdateEvent)]
    second_status_events = [dump(event) for event in second_queue.events if isinstance(event, TaskStatusUpdateEvent)]
    assert any("mcpStatus" in event.get("metadata", {}).get("iac_code", {}) for event in first_status_events)
    assert any("mcpStatus" in event.get("metadata", {}).get("iac_code", {}) for event in second_status_events)


@pytest.mark.asyncio
async def test_executor_pushes_updated_mcp_status_when_capabilities_change(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class DynamicMCPManager:
        def __init__(self) -> None:
            self.include_dynamic_tool = False

        def list_connections(self) -> list[SimpleNamespace]:
            tools = [
                SimpleNamespace(
                    public_name="mcp__remote__echo",
                    original_server_name="remote",
                    original_tool_name="echo",
                )
            ]
            if self.include_dynamic_tool:
                tools.append(
                    SimpleNamespace(
                        public_name="mcp__remote__live_added",
                        original_server_name="remote",
                        original_tool_name="live-added",
                    )
                )
            return [
                SimpleNamespace(
                    name="remote",
                    state=MCPConnectionState.CONNECTED,
                    error=None,
                    capability_errors={},
                    tools=tools,
                    resources=[],
                    prompts=[],
                    retry_count=0,
                    metadata=MCPConnectionMetadata(state=MCPConnectionState.CONNECTED, server_name="remote"),
                )
            ]

    class DynamicStatusLoop:
        def __init__(self, manager: DynamicMCPManager) -> None:
            self.manager = manager

        async def run_streaming(self, prompt: str):
            yield TextDeltaEvent(text="before")
            self.manager.include_dynamic_tool = True
            yield TextDeltaEvent(text="after")

    manager = DynamicMCPManager()
    runtime = FakeRuntime(
        agent_loop=DynamicStatusLoop(manager),
        session_id="session-1",
        mcp_manager=manager,
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    status_events = [dump(event) for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    mcp_statuses = [
        event["metadata"]["iac_code"]["mcpStatus"]
        for event in status_events
        if "mcpStatus" in event.get("metadata", {}).get("iac_code", {})
    ]

    assert len(mcp_statuses) == 2
    initial_tools = {tool["publicName"] for tool in mcp_statuses[0]["servers"][0]["tools"]}
    updated_tools = {tool["publicName"] for tool in mcp_statuses[1]["servers"][0]["tools"]}
    assert initial_tools == {"mcp__remote__echo"}
    assert updated_tools == {"mcp__remote__echo", "mcp__remote__live_added"}


@pytest.mark.asyncio
async def test_executor_closes_pipeline_runtime_when_replacing_with_normal_runtime(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.a2a.pipeline_executor import A2APipelineRuntime

    old_agent_runtime = SimpleNamespace(closed=False)

    async def old_aclose() -> None:
        old_agent_runtime.closed = True

    old_agent_runtime.aclose = old_aclose
    old_pipeline_runtime = A2APipelineRuntime(agent_runtime=old_agent_runtime)
    new_runtime = FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="hi")]), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: new_runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    await store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path),
        runtime_factory=lambda sid: old_pipeline_runtime,
    )
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(task_id="task-1", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )

    assert old_agent_runtime.closed is True
    assert store._contexts["ctx-1"].runtime is new_runtime


@pytest.mark.asyncio
async def test_executor_exposes_iac_code_session_id_in_status_metadata(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def factory(options):
        return FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="hi")]), session_id=options.session_id)

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", factory)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    backup_service = SnapshotReadingBackupService()
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus", backup_service=backup_service)
    queue = FakeEventQueue()

    await executor.execute(
        FakeRequestContext(task_id="task-1", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}}),
        queue,
    )

    session_id = store._contexts["ctx-1"].session_id
    status_updates = [dump(event) for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    assert status_updates
    assert all(event["metadata"]["iac_code"]["iacCodeSessionId"] == session_id for event in status_updates)


@pytest.mark.asyncio
async def test_executor_passes_artifact_store_to_stream_event_publisher(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    artifact_store = object()
    seen_artifact_stores: list[object | None] = []
    seen_auto_approve_permissions: list[bool] = []
    seen_exposure_types: list[frozenset[A2AExposureType]] = []

    async def spy_publish_stream_event(
        event_queue,
        *,
        task_id,
        context_id,
        event,
        artifact_store=None,
        permission_resolver=None,
        permission_input_registry=None,
        auto_approve_permissions=False,
        exposure_types=None,
        iac_code_session_id=None,
        permission_wait_cwd=None,
        permission_wait_backup_service=None,
        permission_wait_metrics=None,
    ):
        seen_artifact_stores.append(artifact_store)
        assert permission_input_registry is not None
        seen_auto_approve_permissions.append(auto_approve_permissions)
        seen_exposure_types.append(exposure_types)
        return None

    loop = FakeAgentLoop(
        [
            ToolResultEvent(
                tool_use_id="tool-1",
                tool_name="write_file",
                result={"artifact": {"filename": "out.txt", "content": "hello", "mediaType": "text/plain"}},
                is_error=False,
            )
        ]
    )
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    monkeypatch.setattr("iac_code.a2a.executor.publish_stream_event", spy_publish_stream_event)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        artifact_store=artifact_store,
        thinking_exposure_types=[A2AExposureType.RAW_THINKING, A2AExposureType.TOOL_TRACE],
    )

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), FakeEventQueue())

    assert seen_artifact_stores == [artifact_store]
    assert seen_auto_approve_permissions == [False]
    assert seen_exposure_types == [frozenset({A2AExposureType.RAW_THINKING, A2AExposureType.TOOL_TRACE})]


@pytest.mark.asyncio
async def test_executor_auto_approves_permissions_when_configured(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    future = pending_future()
    loop = FakeAgentLoop(
        [
            PermissionRequestEvent(
                tool_name="bash",
                tool_input={"cmd": "pwd"},
                tool_use_id="tool-1",
                response_future=future,
            )
        ]
    )
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        auto_approve_permissions=True,
    )
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    assert future.result() is True
    permission_events = [
        dump(event)["metadata"]["iac_code"]["permission"]
        for event in queue.events
        if "permission" in dump(event).get("metadata", {}).get("iac_code", {})
    ]
    assert permission_events[0]["autoApproved"] is True


@pytest.mark.asyncio
async def test_executor_persists_terminal_task_state_and_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    loop = FakeAgentLoop([TextDeltaEvent(text="persisted output")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    persistence = A2APersistenceStore(tmp_path / "state")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), FakeEventQueue())

    snapshot = persistence.load_task("task-1")
    assert snapshot is not None
    assert snapshot.state == "input-required"
    assert snapshot.output_text == ["persisted output"]


@pytest.mark.asyncio
async def test_executor_persists_working_state_for_interrupted_restoration(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    started = asyncio.Event()

    class SlowLoop:
        async def run_streaming(self, prompt: str):
            started.set()
            await asyncio.sleep(5)
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=SlowLoop(), session_id="session-1")
    persistence = A2APersistenceStore(tmp_path / "state")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})
    queue = FakeEventQueue()
    running = asyncio.create_task(executor.execute(context, queue))
    await asyncio.wait_for(started.wait(), timeout=5.0)

    task_snapshot = persistence.load_task("task-1")
    context_snapshot = persistence.load_context("ctx-1")
    assert task_snapshot is not None
    assert task_snapshot.state == "working"
    assert context_snapshot is not None
    assert context_snapshot.active_task_id == "task-1"

    await executor.cancel(context, queue)
    assert running.done()
    await running


@pytest.mark.asyncio
async def test_executor_notifies_push_for_terminal_success(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class SpyPushNotifier:
        def __init__(self) -> None:
            self.calls: list[dict[str, str]] = []

        async def notify_task_state(self, **kwargs) -> bool:
            self.calls.append(kwargs)
            return True

    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    notifier = SpyPushNotifier()
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus", push_notifier=notifier)

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), FakeEventQueue())

    assert notifier.calls == [{"task_id": "task-1", "context_id": "ctx-1", "state": "input-required"}]


@pytest.mark.asyncio
async def test_executor_logs_and_swallows_push_failures(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    class FailingPushNotifier:
        async def notify_task_state(self, **kwargs) -> bool:
            raise RuntimeError("push endpoint down")

    class ExplodingLoop:
        async def run_streaming(self, prompt: str):
            raise RuntimeError("internal failure")
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=ExplodingLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus", push_notifier=FailingPushNotifier())

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), FakeEventQueue())

    assert "A2A push notification failed" in caplog.text


@pytest.mark.asyncio
async def test_executor_creates_missing_workspace(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    runtime = FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="hi")]), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    missing = tmp_path / "missing"
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(missing)}})

    await executor.execute(context, queue)

    assert missing.is_dir()
    final_state = dump(queue.events[-1])["status"]["state"]
    assert final_state != "TASK_STATE_FAILED"


@pytest.mark.asyncio
async def test_executor_uses_metadata_cwd_when_process_cwd_is_deleted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from iac_code.a2a import executor as executor_module

    runtime = FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="hi")]), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    monkeypatch.setenv("IACCODE_A2A_ALLOWED_CWDS", str(tmp_path))

    def deleted_process_cwd() -> str:
        raise FileNotFoundError("[Errno 2] No such file or directory")

    monkeypatch.setattr(
        executor_module,
        "os",
        SimpleNamespace(getcwd=deleted_process_cwd, path=executor_module.os.path),
    )

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    assert runtime.agent_loop.prompts == ["hello"]
    final_state = dump(queue.events[-1])["status"]["state"]
    assert final_state != "TASK_STATE_FAILED"


def test_resolve_cwd_returns_logical_metadata_path_for_symlinked_workspace(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    physical_root = tmp_path / "mount-root"
    physical_root.mkdir()
    logical_root = tmp_path / "workspace"
    logical_root.symlink_to(physical_root, target_is_directory=True)
    logical_cwd = logical_root / "ctx-1"
    monkeypatch.setenv("IACCODE_A2A_ALLOWED_CWDS", str(logical_root))

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    cwd = executor._resolve_cwd({"iac_code": {"cwd": str(logical_cwd)}})

    assert cwd == str(logical_cwd)
    assert logical_cwd.is_dir()
    assert logical_cwd.resolve() == physical_root / "ctx-1"


@pytest.mark.asyncio
async def test_executor_rejects_workspace_path_pointing_at_file(tmp_path: Path) -> None:
    file_path = tmp_path / "not-a-dir"
    file_path.write_text("blocker", encoding="utf-8")
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(file_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert "workspace" in dumped["status"]["message"]["parts"][0]["text"].lower()


@pytest.mark.asyncio
async def test_executor_rejects_workspace_outside_allowed_roots(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    allowed = tmp_path / "allowed"
    outside = tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()
    monkeypatch.setenv("IACCODE_A2A_ALLOWED_CWDS", str(allowed))
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(outside)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert "workspace" in dumped["status"]["message"]["parts"][0]["text"].lower()


def test_resolve_cwd_trusts_per_context_workspace_for_skill_runtime(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    allowed = tmp_path / "allowed"
    outside = tmp_path / "outside"
    allowed.mkdir()
    outside.mkdir()
    monkeypatch.setenv("IACCODE_A2A_ALLOWED_CWDS", str(allowed))
    monkeypatch.setenv("IAC_CODE_A2A_TRUST_REQUEST_CWD", "1")
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    assert executor._resolve_cwd({"iac_code": {"cwd": str(outside)}}) == str(outside)


@pytest.mark.asyncio
async def test_executor_reports_invalid_task_id() -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(task_id="../bad")

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert dumped["status"]["message"]["parts"][0]["text"] == "Invalid A2A id"


@pytest.mark.asyncio
async def test_executor_rejects_empty_prompt_before_creating_runtime(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    def fail_if_called(options):
        raise AssertionError("runtime should not be created for empty prompt")

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fail_if_called)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(text="   ", metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert dumped["status"]["message"]["parts"][0]["text"] == "A2A server currently accepts text input only."


@pytest.mark.asyncio
async def test_executor_delegates_pipeline_mode_after_validation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from iac_code.providers.request_headers import get_provider_request_headers
    from iac_code.services.telemetry.attributes import AttributeBuilder
    from iac_code.services.telemetry.identity import Identity

    monkeypatch.setenv("IAC_CODE_MODE", "normal")
    monkeypatch.setenv("IAC_CODE_A2A_SAFE_MODE", "1")
    monkeypatch.setenv("IAC_CODE_CHANNEL", "environment")
    calls = []
    captured_channels: list[str] = []
    captured_headers: list[dict[str, str]] = []
    attributes = AttributeBuilder(Identity(tmp_path / "settings.yml"), "iac-code", "0.1.0")

    class SpyPipelineExecutor:
        def __init__(self, **kwargs):
            self.context_ready_callback = kwargs["context_ready_callback"]
            calls.append(("init", kwargs))

        async def execute(
            self,
            *,
            context,
            event_queue,
            task,
            task_id,
            context_id,
            cwd,
            pipeline_input,
            active_followup_only=False,
        ):
            await self.context_ready_callback()
            captured_channels.append(attributes.build_signal_attributes()["iac_code.channel"])
            captured_headers.append(get_provider_request_headers())
            calls.append(
                (
                    "execute",
                    {
                        "task_id": task_id,
                        "context_id": context_id,
                        "cwd": cwd,
                        "pipeline_input": pipeline_input,
                    },
                )
            )

    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", SpyPipelineExecutor)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(
            metadata={
                "iac_code": {
                    "cwd": str(tmp_path),
                    "run_mode": "pipeline",
                    "channel": "a2a-pipeline",
                    "user_id": "client-user",
                    "iac_code_model": "metadata-model",
                    "iac_code_api_key": "metadata-api-key",
                    "llm_headers": {"X-A2A-Session": "session-1"},
                    "thinking": {"enabled": True, "effort": "high", "budget": 2048},
                    "alibaba_cloud_access_key_id": "client-id",
                    "alibaba_cloud_access_key_secret": "client-secret",
                    "alibaba_cloud_region_id": "cn-beijing",
                    "alibaba_cloud_security_token": "client-sts",
                }
            }
        ),
        FakeEventQueue(),
    )

    init_kwargs = calls[0][1]
    assert init_kwargs["model"] == "metadata-model"
    assert init_kwargs["user_id"] == "client-user"
    assert init_kwargs["model_from_metadata"] is True
    assert init_kwargs["metadata_api_key"] == "metadata-api-key"
    assert init_kwargs["request_policy_override"].thinking_enabled is True
    assert init_kwargs["request_policy_override"].effort == "high"
    assert init_kwargs["request_policy_override"].thinking_budget == 2048
    assert init_kwargs["aliyun_credential"].access_key_id == "client-id"
    assert init_kwargs["aliyun_credential"].access_key_secret == "client-secret"
    assert init_kwargs["aliyun_credential"].region_id == "cn-beijing"
    assert init_kwargs["aliyun_credential"].sts_token == "client-sts"
    assert captured_channels == ["a2a-pipeline"]
    assert captured_headers == [{"X-A2A-Session": "session-1"}]
    assert calls[-1] == (
        "execute",
        {
            "task_id": "task-1",
            "context_id": "ctx-1",
            "cwd": str(tmp_path),
            "pipeline_input": PipelineUserInput(content="hello", display_text="hello", has_images=False),
        },
    )


@pytest.mark.asyncio
async def test_executor_binds_recovered_pipeline_lifecycle_before_delegation(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    observed: dict[str, object] = {}

    class Control:
        task_id = "task-1"
        context_id = "ctx-1"
        execution_mode = "pipeline"
        session_id = "session-1"
        cwd = str(tmp_path)

        def has_unsettled_permission_boundary(self) -> bool:
            return False

        async def checkpoint(self) -> None:
            observed["checkpointed"] = True

        async def mark_execution_started(self) -> None:
            observed["started"] = True

        async def detach_task(
            self,
            _task,
            *,
            execution_status: str,
            natural_completion: bool = False,
        ) -> None:
            observed["detached_as"] = execution_status
            observed["natural_completion"] = natural_completion

    class ExecutionControlService:
        def set_termination_cleanup(self, _callback) -> None:
            return None

        def set_resume_callback(self, _callback) -> None:
            return None

        async def begin_execution(self, **kwargs):
            observed["begin"] = kwargs
            return Control()

    class SpyPipelineExecutor:
        def __init__(self, **_kwargs) -> None:
            return None

        async def execute(self, *, event_queue, **_kwargs):
            observed["events_at_delegation"] = list(event_queue.events)
            return True

    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", SpyPipelineExecutor)
    monkeypatch.setattr(
        "iac_code.a2a.executor.sandbox_release_recoverable_task_id_from_sidecar",
        lambda **_kwargs: "task-1",
    )

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    record.state = "input-required"
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        execution_control_service=ExecutionControlService(),
    )
    context = FakeRequestContext(
        task_id="task-1",
        context_id="ctx-1",
        text="确认方案并继续",
        metadata={"iac_code": {"cwd": str(tmp_path), "run_mode": "pipeline"}},
    )
    context.current_task = Task(
        id="task-1",
        context_id="ctx-1",
        status=TaskStatus(state=TaskState.TASK_STATE_INPUT_REQUIRED),
    )
    RecoverableInputAdmissionCarrier.attach(context, "recovery-1")
    PipelineLifecycleEventQueueCarrier.attach(context)
    queue = FakeEventQueue()

    await executor.execute(context, queue)

    assert observed["checkpointed"] is True
    assert observed["started"] is True
    assert observed["begin"]["recoverable_input_admission"] == "recovery-1"
    assert observed["natural_completion"] is True
    assert PipelineLifecycleEventQueueCarrier.is_bound(context)
    events_at_delegation = observed["events_at_delegation"]
    assert isinstance(events_at_delegation, list)
    assert len(events_at_delegation) == 1
    dumped = dump(events_at_delegation[0])
    assert dumped["taskId"] == "task-1"
    assert dumped["contextId"] == "ctx-1"
    assert dumped["status"]["state"] == "TASK_STATE_WORKING"


@pytest.mark.asyncio
@pytest.mark.parametrize("terminal_state", ["failed", "canceled"])
async def test_executor_marks_terminal_response_as_natural_completion(
    monkeypatch, tmp_path: Path, terminal_state: str
) -> None:
    observed: dict[str, object] = {}

    class Control:
        task_id = "task-1"

        def has_unsettled_permission_boundary(self) -> bool:
            return False

        async def detach_task(
            self,
            _task,
            *,
            execution_status: str,
            natural_completion: bool = False,
        ) -> int:
            observed["execution_status"] = execution_status
            observed["natural_completion"] = natural_completion
            return 17

    class ExecutionControlService:
        def set_termination_cleanup(self, _callback) -> None:
            return None

        def set_resume_callback(self, _callback) -> None:
            return None

        async def finalize_natural_completion(self, **kwargs) -> None:
            observed["finalized_generation"] = kwargs["completion_generation"]

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    control_service = ExecutionControlService()
    executor = IacCodeA2AExecutor(
        task_store=store,
        model="qwen3.6-plus",
        execution_control_service=control_service,
    )

    async def fail_execution(*_args, **_kwargs) -> None:
        record.state = terminal_state
        bind_execution_control(Control())

    monkeypatch.setattr(executor, "_execute", fail_execution)
    context = FakeRequestContext(
        task_id="task-1",
        context_id="ctx-1",
        metadata={"iac_code": {"cwd": str(tmp_path)}},
    )
    context.call_context = ServerCallContext()
    NaturalCompletionGenerationCarrier.prepare(context)
    assert NaturalCompletionGenerationCarrier.mark_delivered(context.call_context) is None

    await executor.execute(context, FakeEventQueue())

    assert observed == {
        "execution_status": terminal_state,
        "natural_completion": True,
        "finalized_generation": 17,
    }
    assert NaturalCompletionGenerationCarrier.read(context) == 17


@pytest.mark.asyncio
async def test_executor_hydrates_running_pipeline_task_id_from_sidecar(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    persistence = A2APersistenceStore(tmp_path / "a2a-state")
    persistence.save_context(A2AContextSnapshot(context_id="ctx-1", session_id="session-1", cwd=str(tmp_path)))
    persistence.save_task(A2ATaskSnapshot(task_id="task-1", context_id="ctx-1", state="working"))
    _ensure_v2_session(str(tmp_path), "session-1")
    journal = A2APipelineJournal(a2a_pipeline_dir_for_session(cwd=str(tmp_path), session_id="session-1"))
    journal.append(
        {
            "schemaVersion": "1.0",
            "eventId": "evt-running",
            "sequence": 1,
            "eventType": "step_started",
            "scope": "step",
            "pipelineRunId": "ctx-1",
            "pipelineName": "selling",
            "contextId": "ctx-1",
            "taskId": "task-1",
            "status": "working",
            "data": {},
        }
    )
    calls = []

    class SpyPipelineExecutor:
        def __init__(self, **kwargs):
            calls.append(("init", kwargs))

        async def execute(
            self,
            *,
            context,
            event_queue,
            task,
            task_id,
            context_id,
            cwd,
            pipeline_input,
            active_followup_only=False,
        ):
            calls.append(
                (
                    "execute",
                    {
                        "task_id": task_id,
                        "context_id": context_id,
                        "cwd": cwd,
                        "pipeline_input": pipeline_input,
                    },
                )
            )

    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", SpyPipelineExecutor)

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(
            task_id="",
            context_id="ctx-1",
            text="继续",
            metadata={"iac_code": {"cwd": str(tmp_path)}},
        ),
        FakeEventQueue(),
    )

    assert calls[-1] == (
        "execute",
        {
            "task_id": "task-1",
            "context_id": "ctx-1",
            "cwd": str(tmp_path),
            "pipeline_input": PipelineUserInput(content="继续", display_text="继续", has_images=False),
        },
    )


@pytest.mark.asyncio
async def test_pipeline_mode_accepts_image_only_input(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    pipeline_input = _image_only_pipeline_input()
    calls = []

    class CapturingPipelineExecutor:
        def __init__(self, **kwargs):
            pass

        async def execute(self, **kwargs):
            calls.append(kwargs)

    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", CapturingPipelineExecutor)
    monkeypatch.setattr(
        IacCodeA2AExecutor,
        "_pipeline_input_from_context",
        lambda self, context, *, cwd: pipeline_input,
    )
    monkeypatch.setattr("iac_code.a2a.executor.is_model_multimodal", lambda *args, **kwargs: True)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    assert calls
    assert calls[0]["pipeline_input"] == pipeline_input
    states = [dump(event)["status"]["state"] for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    assert "TASK_STATE_FAILED" not in states


@pytest.mark.asyncio
async def test_pipeline_mode_image_input_checks_provider_context(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    monkeypatch.setattr(
        IacCodeA2AExecutor,
        "_pipeline_input_from_context",
        lambda self, context, *, cwd: _image_only_pipeline_input(),
    )
    seen = {}

    def fake_is_model_multimodal(model, *, provider_key=None, base_url=None, api_key=None):
        seen.update(
            {
                "model": model,
                "provider_key": provider_key,
                "base_url": base_url,
                "api_key": api_key,
            }
        )
        return False

    monkeypatch.setattr("iac_code.a2a.executor.get_active_provider_key", lambda: "openai_compatible")
    monkeypatch.setattr(
        "iac_code.a2a.executor.get_provider_config",
        lambda provider_key: {"keyName": provider_key, "apiBase": "https://example.test/v1"},
    )
    monkeypatch.setattr(
        "iac_code.a2a.executor.load_credentials",
        lambda model=None: {"openai_compatible": "test-key"},
    )
    monkeypatch.setattr("iac_code.a2a.executor.is_model_multimodal", fake_is_model_multimodal)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="custom-vl")

    queue = FakeEventQueue()
    with pytest.raises(InvalidParamsError, match="Current model custom-vl does not support image input"):
        await executor.execute(
            FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}),
            queue,
        )

    assert seen == {
        "model": "custom-vl",
        "provider_key": "openai_compatible",
        "base_url": "https://example.test/v1",
        "api_key": "test-key",
    }
    assert not [event for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    with pytest.raises(ValueError, match="A2A task not found"):
        await store.get_task_record("task-1")


@pytest.mark.asyncio
async def test_executor_empty_prompt_takes_precedence_over_pipeline_mode(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")

    def fail_if_called(options):  # noqa: ARG001
        raise AssertionError("runtime should not be created for empty prompt")

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fail_if_called)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(text="   ", metadata={"iac_code": {"cwd": str(tmp_path)}})

    with pytest.raises(InvalidParamsError, match="A2A server received empty input"):
        await executor.execute(context, queue)
    assert not [event for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    with pytest.raises(ValueError, match="A2A task not found"):
        await store.get_task_record("task-1")


@pytest.mark.asyncio
async def test_executor_workspace_errors_take_precedence_over_pipeline_mode(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")

    def fail_if_called(options):  # noqa: ARG001
        raise AssertionError("runtime should not be created for invalid workspace")

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fail_if_called)

    file_path = tmp_path / "not-a-dir"
    file_path.write_text("blocker", encoding="utf-8")
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(file_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert "workspace" in dumped["status"]["message"]["parts"][0]["text"].lower()


@pytest.mark.asyncio
async def test_executor_runs_normal_mode_when_iac_code_mode_is_normal(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "normal")
    loop = FakeAgentLoop([TextDeltaEvent(text="normal")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    assert loop.prompts == ["hello"]
    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_INPUT_REQUIRED"


@pytest.mark.asyncio
async def test_normal_mode_ignores_stale_pipeline_name(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    loop = FakeAgentLoop([TextDeltaEvent(text="normal")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(
        metadata={
            "iac_code": {
                "cwd": str(tmp_path),
                "run_mode": "normal",
                "pipeline_name": "retired-pipeline",
            }
        }
    )

    await executor.execute(context, queue)

    assert loop.prompts == ["hello"]
    assert dump(queue.events[-1])["status"]["state"] == "TASK_STATE_INPUT_REQUIRED"


@pytest.mark.parametrize(
    ("key", "invalid_mode"),
    [
        ("run_mode", "pipline"),
        ("runMode", ""),
        ("run_mode", None),
        ("runMode", 1),
    ],
)
@pytest.mark.asyncio
async def test_executor_rejects_explicit_invalid_run_mode(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    key: str,
    invalid_mode: object,
) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "normal")
    monkeypatch.setattr(
        "iac_code.a2a.executor.create_agent_runtime",
        lambda options: pytest.fail("runtime must not be created for an invalid run mode"),
    )
    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")

    with pytest.raises(InvalidParamsError, match="Unsupported run mode"):
        await executor.execute(
            FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path), key: invalid_mode}}),
            FakeEventQueue(),
        )


@pytest.mark.asyncio
async def test_normal_mode_image_request_passes_image_blocks_to_agent_loop(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from a2a.types import Message, Part, Role

    monkeypatch.setenv("IAC_CODE_MODE", "normal")
    monkeypatch.setattr(
        "iac_code.a2a.parts.maybe_resize_and_downsample",
        lambda raw: SimpleNamespace(data=b"resized-image", media_type="image/webp"),
    )
    loop = FakeAgentLoop([TextDeltaEvent(text="normal")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})
    context.message = Message(
        role=Role.ROLE_USER,
        parts=[
            Part(text="请识别附件架构图", media_type="text/plain"),
            Part(raw=b"fake-image", media_type="image/png", filename="diagram.png"),
        ],
        message_id="msg-normal-image",
    )

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    await executor.execute(context, FakeEventQueue())

    assert loop.prompts == [
        [
            TextBlock(text="请识别附件架构图"),
            ImageBlock(media_type="image/webp", data=base64.b64encode(b"resized-image").decode("ascii")),
        ]
    ]


@pytest.mark.asyncio
async def test_cancel_bypasses_context_lock(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    started = asyncio.Event()

    class SlowLoop:
        async def run_streaming(self, prompt: str):
            started.set()
            await asyncio.sleep(5)
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=SlowLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})
    queue = FakeEventQueue()
    running = asyncio.create_task(executor.execute(context, queue))
    await asyncio.wait_for(started.wait(), timeout=5.0)

    await executor.cancel(context, queue)
    assert running.done()
    await running

    assert dump(queue.events[-1])["status"]["state"] == "TASK_STATE_CANCELED"


@pytest.mark.asyncio
async def test_cancel_running_task_discards_context_runtime_before_same_context_retry(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    started = asyncio.Event()
    factory_sessions: list[str] = []

    class BlockingLoop:
        async def run_streaming(self, prompt: str):
            started.set()
            await asyncio.Future()
            yield TextDeltaEvent(text="never")

    class FreshLoop:
        def __init__(self) -> None:
            self.prompts: list[str] = []

        async def run_streaming(self, prompt: str):
            self.prompts.append(prompt)
            yield TextDeltaEvent(text="fresh retry")

    fresh_loop = FreshLoop()

    def runtime_factory(options):
        factory_sessions.append(options.session_id)
        if len(factory_sessions) == 1:
            return FakeRuntime(agent_loop=BlockingLoop(), session_id=options.session_id)
        return FakeRuntime(agent_loop=fresh_loop, session_id=options.session_id)

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", runtime_factory)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    first = FakeRequestContext(task_id="task-1", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}})
    first_queue = FakeEventQueue()
    running = asyncio.create_task(executor.execute(first, first_queue))
    await asyncio.wait_for(started.wait(), timeout=5.0)

    await executor.cancel(first, first_queue)
    await running

    second_queue = FakeEventQueue()
    await executor.execute(
        FakeRequestContext(task_id="task-2", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}}),
        second_queue,
    )

    assert len(factory_sessions) == 2
    assert factory_sessions[0] == factory_sessions[1]
    assert fresh_loop.prompts == ["hello"]
    assert dump(first_queue.events[-1])["status"]["state"] == "TASK_STATE_CANCELED"
    assert dump(second_queue.events[-1])["status"]["state"] == "TASK_STATE_INPUT_REQUIRED"


@pytest.mark.asyncio
async def test_same_context_concurrent_message_is_rejected(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    started = asyncio.Event()

    class SlowLoop:
        async def run_streaming(self, prompt: str):
            started.set()
            await asyncio.sleep(5)
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=SlowLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    first = FakeRequestContext(task_id="task-1", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}})
    second = FakeRequestContext(task_id="task-2", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}})
    first_queue = FakeEventQueue()
    second_queue = FakeEventQueue()
    running = asyncio.create_task(executor.execute(first, first_queue))
    await asyncio.wait_for(started.wait(), timeout=5.0)

    await executor.execute(second, second_queue)
    await executor.cancel(first, first_queue)
    await running

    dumped = dump(second_queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert "already working" in dumped["status"]["message"]["parts"][0]["text"]


@pytest.mark.asyncio
async def test_same_context_lock_race_fails_fast(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class ContendedLock:
        def __init__(self) -> None:
            self.acquire_requested = asyncio.Event()
            self.acquire_waiter = asyncio.get_running_loop().create_future()

        def acquire(self) -> asyncio.Future[bool]:
            self.acquire_requested.set()
            return self.acquire_waiter

        def release(self) -> None:
            raise AssertionError("release should not be called when acquire times out")

    runtime = FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="never")]), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    ctx = await store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path),
        runtime_factory=lambda sid: runtime,
    )
    lock = ContendedLock()
    ctx.lock = lock

    async def deterministic_timeout(awaitable, timeout):
        assert awaitable is lock.acquire_waiter
        assert timeout == 1
        raise TimeoutError

    monkeypatch.setattr("iac_code.a2a.executor.asyncio.wait_for", deterministic_timeout)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()

    await executor.execute(
        FakeRequestContext(
            task_id="task-2",
            context_id="ctx-1",
            metadata={"iac_code": {"cwd": str(tmp_path)}},
        ),
        queue,
    )

    assert lock.acquire_requested.is_set()
    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert "already working" in dumped["status"]["message"]["parts"][0]["text"]


@pytest.mark.asyncio
async def test_cancelling_during_context_lock_acquire_clears_active_task(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    class ContendedLock:
        def __init__(self) -> None:
            self.acquire_requested = asyncio.Event()
            self.acquire_waiter = asyncio.get_running_loop().create_future()

        def acquire(self) -> asyncio.Future[bool]:
            self.acquire_requested.set()
            return self.acquire_waiter

        def release(self) -> None:
            raise AssertionError("release should not be called when acquire is cancelled")

    runtime = FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="never")]), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    ctx = await store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path),
        runtime_factory=lambda sid: runtime,
    )
    lock = ContendedLock()
    ctx.lock = lock
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()

    run_task = asyncio.create_task(
        executor.execute(
            FakeRequestContext(
                task_id="task-lock-cancel",
                context_id="ctx-1",
                metadata={"iac_code": {"cwd": str(tmp_path)}},
            ),
            queue,
        )
    )
    await lock.acquire_requested.wait()
    task_record = await store.get_or_create_task(task_id="task-lock-cancel", context_id="ctx-1")
    assert task_record.active_task is run_task

    run_task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await run_task

    assert task_record.active_task is None
    assert task_record.state == "canceled"
    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_CANCELED"


@pytest.mark.asyncio
async def test_independent_contexts_execute_concurrently(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    prompts: list[str] = []

    class FastLoop:
        async def run_streaming(self, prompt: str):
            prompts.append(prompt)
            await asyncio.sleep(0)
            yield TextDeltaEvent(text=prompt)

    monkeypatch.setattr(
        "iac_code.a2a.executor.create_agent_runtime",
        lambda options: FakeRuntime(agent_loop=FastLoop(), session_id=options.session_id),
    )

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    await asyncio.gather(
        executor.execute(
            FakeRequestContext(
                task_id="task-1", context_id="ctx-1", text="one", metadata={"iac_code": {"cwd": str(tmp_path)}}
            ),
            FakeEventQueue(),
        ),
        executor.execute(
            FakeRequestContext(
                task_id="task-2", context_id="ctx-2", text="two", metadata={"iac_code": {"cwd": str(tmp_path)}}
            ),
            FakeEventQueue(),
        ),
    )

    assert sorted(prompts) == ["one", "two"]


@pytest.mark.asyncio
async def test_executor_overrides_telemetry_session_id_per_context(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Per-context conversation session_id must surface in telemetry while
    run_streaming is executing, instead of the process-level bootstrap id."""
    from iac_code.services.telemetry import bootstrap_telemetry, get_session_id, set_client
    from iac_code.services.telemetry.identity import SESSION_ID_PREFIX

    monkeypatch.setenv("DISABLE_TELEMETRY", "1")
    monkeypatch.setenv("HOME", str(tmp_path))
    set_client(None)
    bootstrap_telemetry(session_id="a2a-server-process")
    try:
        process_level = get_session_id()
        assert process_level == f"{SESSION_ID_PREFIX}a2a-server-process"

        observed: dict[str, str] = {}

        class ObservingLoop:
            def __init__(self, label: str) -> None:
                self._label = label

            async def run_streaming(self, prompt: str):
                observed[self._label] = get_session_id()
                yield TextDeltaEvent(text="ok")

        def factory(options):
            return FakeRuntime(
                agent_loop=ObservingLoop(label=options.session_id),
                session_id=options.session_id,
            )

        monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", factory)

        store = A2ATaskStore(metrics=NoOpA2AMetrics())
        executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

        await executor.execute(
            FakeRequestContext(task_id="task-1", context_id="ctx-1", metadata={"iac_code": {"cwd": str(tmp_path)}}),
            FakeEventQueue(),
        )
        await executor.execute(
            FakeRequestContext(task_id="task-2", context_id="ctx-2", metadata={"iac_code": {"cwd": str(tmp_path)}}),
            FakeEventQueue(),
        )

        session_one = store._contexts["ctx-1"].session_id
        session_two = store._contexts["ctx-2"].session_id
        assert session_one != session_two
        assert observed[session_one] == f"{SESSION_ID_PREFIX}{session_one}"
        assert observed[session_two] == f"{SESSION_ID_PREFIX}{session_two}"
        # And the per-context override does not leak back to the parent scope.
        assert get_session_id() == process_level
    finally:
        set_client(None)


@pytest.mark.asyncio
async def test_executor_resumes_messages_after_restart(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from iac_code.a2a.persistence import A2APersistenceStore
    from iac_code.agent.message import Message
    from iac_code.services.session_storage import SessionStorage

    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))

    cwd = tmp_path / "ws"
    cwd.mkdir()

    seen_resume: list[object | None] = []

    def fake_factory(options):
        seen_resume.append(options.resume_messages)
        return FakeRuntime(
            agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]),
            session_id=options.session_id,
        )

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fake_factory)

    persistence = A2APersistenceStore(tmp_path / "a2a")

    store_one = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor_one = IacCodeA2AExecutor(task_store=store_one, model="qwen3.6-plus")
    ctx_one = FakeRequestContext(
        task_id="task-1",
        context_id="ctx-shared",
        text="hi-1",
        metadata={"iac_code": {"cwd": str(cwd)}},
    )
    await executor_one.execute(ctx_one, FakeEventQueue())
    session_id = store_one._contexts["ctx-shared"].session_id

    SessionStorage().append(str(cwd), session_id, Message(role="user", content="prior turn"))

    store_two = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor_two = IacCodeA2AExecutor(task_store=store_two, model="qwen3.6-plus")
    ctx_two = FakeRequestContext(
        task_id="task-2",
        context_id="ctx-shared",
        text="hi-2",
        metadata={"iac_code": {"cwd": str(cwd)}},
    )
    await executor_two.execute(ctx_two, FakeEventQueue())

    assert store_two._contexts["ctx-shared"].session_id == session_id
    assert seen_resume[0] is None
    assert seen_resume[1] is not None
    assert any(getattr(m, "content", "") == "prior turn" for m in seen_resume[1])


@pytest.mark.asyncio
async def test_pipeline_handoff_context_routes_followup_to_normal_after_restart(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.a2a.pipeline_paths import a2a_pipeline_dir_for_session
    from iac_code.a2a.pipeline_snapshot import A2APipelineSnapshotStore
    from iac_code.agent.message import Message
    from iac_code.services.session_storage import SessionStorage

    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    monkeypatch.setenv("IAC_CODE_CHANNEL", "environment")
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))

    cwd = tmp_path / "ws"
    cwd.mkdir()
    session_id = "session-handoff"
    context_id = "ctx-handoff"
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(
        A2AContextSnapshot(
            context_id=context_id,
            session_id=session_id,
            cwd=str(cwd),
            telemetry_channel="a2a-pipeline",
        )
    )
    _ensure_v2_session(str(cwd), session_id)
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    handoff_events = _committed_normal_handoff_events(
        context_id=context_id,
        task_id="task-pipeline",
        summary="[Pipeline Handoff Context]\nPipeline: selling",
    )
    A2APipelineJournal(pipeline_dir).append_many(handoff_events, durable=True)
    A2APipelineSnapshotStore(pipeline_dir).save(reduce_pipeline_events(handoff_events))
    SessionStorage().append(str(cwd), session_id, Message(role="user", content="[Pipeline Handoff Context]"))

    from iac_code.services.telemetry.attributes import AttributeBuilder
    from iac_code.services.telemetry.identity import Identity

    attributes = AttributeBuilder(Identity(tmp_path / "settings.yml"), "iac-code", "0.1.0")
    captured_channels: list[str] = []
    original_run_streaming = FakeAgentLoop.run_streaming

    async def capturing_run_streaming(self, prompt):
        captured_channels.append(attributes.build_signal_attributes()["iac_code.channel"])
        async for event in original_run_streaming(self, prompt):
            yield event

    monkeypatch.setattr(FakeAgentLoop, "run_streaming", capturing_run_streaming)
    loop = FakeAgentLoop([TextDeltaEvent(text="normal-ok")])
    seen_resume: list[object | None] = []

    def fake_factory(options):
        seen_resume.append(options.resume_messages)
        return FakeRuntime(agent_loop=loop, session_id=options.session_id)

    class FailingPipelineExecutor:
        def __init__(self, **kwargs) -> None:
            pass

        async def execute(self, **kwargs) -> None:
            raise AssertionError("pipeline executor should not be used after normal handoff")

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fake_factory)
    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", FailingPipelineExecutor)

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    context = FakeRequestContext(
        task_id="task-followup",
        context_id=context_id,
        text="继续解释一下",
        metadata={"iac_code": {"cwd": str(cwd)}},
    )
    await executor.execute(context, FakeEventQueue())

    assert loop.prompts == ["继续解释一下"]
    assert captured_channels == ["a2a-pipeline"]
    assert store._contexts[context_id].session_id == session_id
    assert seen_resume and seen_resume[0] is not None
    assert any(getattr(message, "content", "") == "[Pipeline Handoff Context]" for message in seen_resume[0])


@pytest.mark.asyncio
async def test_pipeline_handoff_route_replays_newer_backup_blocked_journal(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")

    cwd = tmp_path / "ws"
    cwd.mkdir()
    session_id = "session-stale-blocked"
    context_id = "ctx-stale-blocked"
    task_id = "task-stale-blocked"
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=str(cwd)))
    _ensure_v2_session(str(cwd), session_id)

    def event(sequence: int, event_type: str, status: str, *, data: dict | None = None) -> dict:
        return {
            "schemaVersion": "1.0",
            "eventId": f"evt-{sequence}",
            "sequence": sequence,
            "eventType": event_type,
            "scope": "pipeline",
            "pipelineRunId": context_id,
            "taskId": task_id,
            "contextId": context_id,
            "pipelineName": "selling",
            "status": status,
            "data": data or {},
        }

    pending_input = {
        "inputId": "ask-ask-1",
        "kind": "ask_user_question",
        "toolUseId": "ask-1",
        "question": "请选择部署目标",
        "options": [{"id": "nginx", "label": "Nginx 网站"}],
        "allowFreeText": True,
    }
    input_required = event(1, "input_required", "input_required", data={"kind": "ask_user_question"})
    input_required["input"] = pending_input
    canceled = event(2, "pipeline_canceled", "canceled", data={"source": "a2a_cancel"})
    handoff = event(
        3,
        "pipeline_handoff_ready",
        "canceled",
        data={
            "action": "switch_to_normal",
            "targetMode": "normal",
            "outcome": "canceled",
            "summary": "[Pipeline Handoff Context]\nOutcome: canceled",
        },
    )
    backup_blocked = event(
        4,
        "backup_blocked",
        "input_required",
        data={"reason": "terminal", "error": "Backup blocked.", "recoverable": True},
    )
    backup_blocked["input"] = pending_input

    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    journal = A2APipelineJournal(pipeline_dir)
    journal.append_many([input_required, canceled, handoff, backup_blocked], durable=True)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    snapshot_store.save(
        {
            "schemaVersion": "1.1",
            "pipelineRunId": context_id,
            "taskId": task_id,
            "contextId": context_id,
            "pipelineName": "selling",
            "status": "canceled",
            "lastSequence": 3,
            "pendingInput": None,
            "normalHandoff": {
                "action": "switch_to_normal",
                "targetMode": "normal",
                "outcome": "canceled",
                "summary": "[Pipeline Handoff Context]\nOutcome: canceled",
            },
        }
    )

    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence),
        model="qwen3.6-plus",
    )

    assert not await executor._should_route_pipeline_handoff_to_normal(context_id=context_id, cwd=str(cwd))
    repaired = snapshot_store.load()
    assert repaired is not None
    assert repaired["status"] == "waiting_input"
    assert repaired["lastSequence"] == 4
    assert repaired["pendingInput"]["kind"] == "ask_user_question"
    assert repaired["normalHandoff"] is None
    assert recoverable_task_id_from_sidecar(cwd=str(cwd), session_id=session_id, context_id=context_id) == task_id


@pytest.mark.asyncio
async def test_pipeline_handoff_image_request_passes_image_blocks_to_normal_agent(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from a2a.types import Message, Part, Role

    from iac_code.a2a.pipeline_paths import a2a_pipeline_dir_for_session
    from iac_code.a2a.pipeline_snapshot import A2APipelineSnapshotStore
    from iac_code.agent.message import Message as AgentMessage
    from iac_code.services.session_storage import SessionStorage

    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    monkeypatch.setattr(
        "iac_code.a2a.parts.maybe_resize_and_downsample",
        lambda raw: SimpleNamespace(data=b"resized-handoff-image", media_type="image/png"),
    )
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))

    cwd = tmp_path / "ws"
    cwd.mkdir()
    session_id = "session-handoff"
    context_id = "ctx-handoff"
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=str(cwd)))
    _ensure_v2_session(str(cwd), session_id)
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    handoff_events = _committed_normal_handoff_events(
        context_id=context_id,
        task_id="task-pipeline",
        summary="handoff",
    )
    A2APipelineJournal(pipeline_dir).append_many(handoff_events, durable=True)
    A2APipelineSnapshotStore(pipeline_dir).save(reduce_pipeline_events(handoff_events))
    SessionStorage().append(str(cwd), session_id, AgentMessage(role="user", content="handoff"))

    def fail_pipeline_input(*args, **kwargs):
        raise AssertionError("normal handoff must not build PipelineUserInput")

    monkeypatch.setattr(IacCodeA2AExecutor, "_pipeline_input_from_context", fail_pipeline_input)
    loop = FakeAgentLoop([TextDeltaEvent(text="normal-ok")])
    monkeypatch.setattr(
        "iac_code.a2a.executor.create_agent_runtime",
        lambda options: FakeRuntime(agent_loop=loop, session_id=options.session_id),
    )

    class FailingPipelineExecutor:
        def __init__(self, **kwargs) -> None:
            pass

        async def execute(self, **kwargs) -> None:
            raise AssertionError("pipeline executor should not be used after normal handoff")

    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", FailingPipelineExecutor)

    context = FakeRequestContext(
        task_id="task-followup",
        context_id=context_id,
        text="",
        metadata={"iac_code": {"cwd": str(cwd)}},
    )
    context.message = Message(
        role=Role.ROLE_USER,
        parts=[Part(raw=b"\x89PNG\r\n\x1a\nimage", media_type="image/png", filename="diagram.png")],
        message_id="msg-1",
    )

    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence),
        model="qwen3.6-plus",
    )
    await executor.execute(
        context,
        FakeEventQueue(),
    )

    assert loop.prompts == [
        [ImageBlock(media_type="image/png", data=base64.b64encode(b"resized-handoff-image").decode("ascii"))]
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("existing_summary", [False, True])
async def test_legacy_pipeline_handoff_backfills_full_request_and_preserves_public_history(
    monkeypatch, tmp_path, existing_summary
):
    from iac_code.a2a.pipeline_paths import a2a_pipeline_dir_for_session
    from iac_code.a2a.pipeline_snapshot import A2APipelineSnapshotStore
    from iac_code.agent.message import Message as AgentMessage
    from iac_code.pipeline.engine.handoff import build_handoff_summary
    from iac_code.services.context_manager import ContextManager
    from iac_code.services.session_storage import PipelineUserHistoryRecord, SessionStorage

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    cwd = str(tmp_path / "ws")
    Path(cwd).mkdir()
    session_id, context_id = "session-handoff", "ctx-handoff"
    _ensure_v2_session(cwd, session_id)
    storage = SessionStorage()
    original = PipelineUserHistoryRecord("input-1", context_id, "pipeline-task", "完整旧需求\n保留换行").message()
    storage.append(cwd, session_id, original)
    summary = build_handoff_summary("selling", "completed", {"selection": {"status": "selected"}}, ["selection"])
    if existing_summary:
        storage.append(cwd, session_id, AgentMessage(role="user", content=summary))
    events = _committed_normal_handoff_events(context_id=context_id, task_id="pipeline-task", summary=summary)
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
    A2APipelineJournal(pipeline_dir).append_many(events, durable=True)
    A2APipelineSnapshotStore(pipeline_dir).save(reduce_pipeline_events(events))
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=cwd))
    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence), model="test"
    )
    for _ in range(2):
        await executor._ensure_pipeline_handoff_context_in_session(context_id=context_id, cwd=cwd)
    history = storage.load(cwd, session_id)
    assert len(history) == 2 and history[0].content == original.content
    handoff = history[1]
    included, _ = json.JSONDecoder().raw_decode(handoff.content.split("Included context:\n", 1)[1])
    assert included["original_user_request"] == original.content
    assert (
        summary.split("Safety requirements for normal chat:", 1)[1]
        == handoff.content.split("Safety requirements for normal chat:", 1)[1]
    )
    manager = ContextManager("test")
    manager.load_messages(history)
    assert manager.get_context_messages() == [handoff]
    assert manager.get_messages() == history


@pytest.mark.asyncio
async def test_pipeline_handoff_context_is_backfilled_from_snapshot_when_session_missing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.a2a.pipeline_paths import a2a_pipeline_dir_for_session
    from iac_code.a2a.pipeline_snapshot import A2APipelineSnapshotStore
    from iac_code.services.session_storage import SessionStorage

    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))

    cwd = tmp_path / "ws"
    cwd.mkdir()
    session_id = "session-handoff"
    context_id = "ctx-handoff"
    summary = "[Pipeline Handoff Context]\nPipeline: selling"
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=str(cwd)))
    _ensure_v2_session(str(cwd), session_id)
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    handoff_events = _committed_normal_handoff_events(
        context_id=context_id,
        task_id="task-pipeline",
        summary=summary,
    )
    A2APipelineJournal(pipeline_dir).append_many(handoff_events, durable=True)
    A2APipelineSnapshotStore(pipeline_dir).save(reduce_pipeline_events(handoff_events))

    loop = FakeAgentLoop([TextDeltaEvent(text="normal-ok")])
    seen_resume: list[object | None] = []

    def fake_factory(options):
        seen_resume.append(options.resume_messages)
        return FakeRuntime(agent_loop=loop, session_id=options.session_id)

    class FailingPipelineExecutor:
        def __init__(self, **kwargs) -> None:
            pass

        async def execute(self, **kwargs) -> None:
            raise AssertionError("pipeline executor should not be used after normal handoff")

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fake_factory)
    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", FailingPipelineExecutor)

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    await executor.execute(
        FakeRequestContext(
            task_id="task-followup",
            context_id=context_id,
            text="继续解释一下",
            metadata={"iac_code": {"cwd": str(cwd)}},
        ),
        FakeEventQueue(),
    )

    assert loop.prompts == ["继续解释一下"]
    assert seen_resume and seen_resume[0] is not None
    assert any(getattr(message, "content", "") == summary for message in seen_resume[0])
    loaded = SessionStorage().load(str(cwd), session_id)
    assert loaded is not None
    assert any(getattr(message, "content", "") == summary for message in loaded)


@pytest.mark.asyncio
async def test_pipeline_handoff_context_routes_and_backfills_public_summary_from_journal_when_snapshot_corrupt(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.a2a.pipeline_paths import a2a_pipeline_dir_for_session
    from iac_code.pipeline.engine.cleanup import CleanupLedger, CleanupResource
    from iac_code.services.session_storage import SessionStorage

    monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))

    cwd = tmp_path / "ws"
    cwd.mkdir()
    session_id = "session-handoff"
    context_id = "ctx-handoff"
    summary = "[Pipeline Handoff Context]\nPipeline: selling"
    cleanup_prompt = "cleanup prompt for stack-123"
    persistence = A2APersistenceStore(tmp_path / "a2a")
    persistence.save_context(A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=str(cwd)))
    _ensure_v2_session(str(cwd), session_id)
    pipeline_dir = a2a_pipeline_dir_for_session(cwd=str(cwd), session_id=session_id)
    pipeline_dir.mkdir(parents=True, exist_ok=True)
    (pipeline_dir / "a2a-snapshot.json").write_text("{broken", encoding="utf-8")
    handoff_events = _committed_normal_handoff_events(
        context_id=context_id,
        task_id="task-pipeline",
        summary=summary,
        extra_data={
            "cleanup": {
                "status": "pending",
                "resourceCount": 1,
                "prompt": cleanup_prompt,
                "resources": [{"resourceId": "stack-123", "regionId": "cn-hangzhou"}],
            }
        },
    )
    A2APipelineJournal(pipeline_dir).append_many(handoff_events, durable=True)
    ledger = CleanupLedger(SessionStorage().session_dir(str(cwd), session_id) / "pipeline" / "cleanup.yaml")
    ledger.mark_cleanup_required(
        [
            CleanupResource(
                provider="ros",
                resource_type="stack",
                resource_id="stack-123",
                region_id="cn-hangzhou",
                cleanup_status="completed",
                progress_status="DELETE_COMPLETE",
            )
        ],
        source_step_id="deploying",
        reason="rollback",
    )

    loop = FakeAgentLoop([TextDeltaEvent(text="normal-ok")])
    seen_resume: list[object | None] = []

    def fake_factory(options):
        seen_resume.append(options.resume_messages)
        return FakeRuntime(agent_loop=loop, session_id=options.session_id)

    class FailingPipelineExecutor:
        def __init__(self, **kwargs) -> None:
            pass

        async def execute(self, **kwargs) -> None:
            raise AssertionError("pipeline executor should not be used after normal handoff")

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", fake_factory)
    monkeypatch.setattr("iac_code.a2a.executor.IacCodeA2APipelineExecutor", FailingPipelineExecutor)

    store = A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence)
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    await executor.execute(
        FakeRequestContext(
            task_id="task-followup",
            context_id=context_id,
            text="继续解释一下",
            metadata={"iac_code": {"cwd": str(cwd)}},
        ),
        FakeEventQueue(),
    )

    assert loop.prompts == ["继续解释一下"]
    assert seen_resume and seen_resume[0] is not None
    assert any(getattr(message, "content", "") == summary for message in seen_resume[0])
    assert not any(getattr(message, "content", "") == cleanup_prompt for message in seen_resume[0])
    loaded = SessionStorage().load(str(cwd), session_id)
    assert loaded is not None
    assert any(getattr(message, "content", "") == summary for message in loaded)
    assert not any(getattr(message, "content", "") == cleanup_prompt for message in loaded)


@pytest.mark.asyncio
async def test_auth_error_is_sanitized(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def raise_auth_error(options):
        raise ValueError("provider not configured: secret internal detail")

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", raise_auth_error)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert (
        dumped["status"]["message"]["parts"][0]["text"] == "Authentication required. Configure credentials and retry."
    )


@pytest.mark.asyncio
async def test_retryable_executor_error_returns_input_required(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class TimeoutLoop:
        async def run_streaming(self, prompt: str):
            raise TimeoutError("upstream timed out")
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=TimeoutLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    backup_service = SnapshotReadingBackupService()
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus", backup_service=backup_service)
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_INPUT_REQUIRED"
    assert dumped["status"]["message"]["parts"][0]["text"] == "A temporary error occurred. Please retry."
    assert [(reason, critical) for *_ids, reason, critical in backup_service.calls] == [
        (BackupReason.INPUT_REQUIRED, False)
    ]
    reason, task_snapshot, context_snapshot = backup_service.snapshots[0]
    assert reason == BackupReason.INPUT_REQUIRED
    assert task_snapshot["state"] == "input-required"
    assert context_snapshot["active_task_id"] is None


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("exc", "state"),
    [
        (MCPConnectionError("MCP server 'remote' connection failed"), MCPConnectionState.FAILED),
        (MCPNeedsAuthError("MCP server 'remote' requires authentication"), MCPConnectionState.NEEDS_AUTH),
    ],
)
async def test_mcp_stream_error_after_text_returns_input_required(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    exc: Exception,
    state: MCPConnectionState,
) -> None:
    class MCPErrorAfterTextLoop:
        async def run_streaming(self, prompt: str):
            yield TextDeltaEvent(text="partial reply")
            raise exc

    runtime = FakeRuntime(
        agent_loop=MCPErrorAfterTextLoop(),
        session_id="session-1",
        mcp_manager=SimpleNamespace(
            list_connections=lambda: [
                SimpleNamespace(
                    name="remote",
                    state=state,
                    error=str(exc),
                    auth_error=str(exc) if state is MCPConnectionState.NEEDS_AUTH else None,
                    required_auth_scopes=["write:stack"] if state is MCPConnectionState.NEEDS_AUTH else [],
                    auth_resource_metadata_url=None,
                    capability_errors={},
                    tools=[],
                    resources=[],
                    prompts=[],
                    retry_count=0,
                    metadata=MCPConnectionMetadata(state=state, server_name="remote"),
                    scoped_config=ScopedMCPServerConfig(
                        config=MCPServerConfig.from_mapping(
                            "remote",
                            {"type": "http", "url": "https://example.com/mcp"},
                        ),
                        scope=MCPConfigScope.USER,
                    ),
                )
            ]
        ),
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()

    await executor.execute(FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}), queue)

    status_events = [dump(event) for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    rendered_events = [dump(event) for event in queue.events if isinstance(event, Task | TaskStatusUpdateEvent)]
    assert any("partial reply" in json.dumps(event, ensure_ascii=False) for event in rendered_events)
    assert any("mcpStatus" in event.get("metadata", {}).get("iac_code", {}) for event in status_events)
    assert status_events[-1]["status"]["state"] == "TASK_STATE_INPUT_REQUIRED"
    record = await store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    assert record.state == "input-required"
    assert "".join(record.output_text) == "partial reply"


@pytest.mark.asyncio
async def test_retryable_setup_error_returns_input_required(tmp_path: Path) -> None:
    class TimeoutTaskStore(A2ATaskStore):
        async def ensure_task_not_expired(self, task_id: str) -> None:
            raise TimeoutError("task store timed out")

    store = TimeoutTaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_INPUT_REQUIRED"
    assert dumped["status"]["message"]["parts"][0]["text"] == "A temporary error occurred. Please retry."


@pytest.mark.asyncio
async def test_setup_failure_logs_stage_without_raw_traceback(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    class FailingTaskStore(A2ATaskStore):
        async def ensure_task_not_expired(self, task_id: str) -> None:
            raise FileNotFoundError(2, "No such file or directory")

    caplog.set_level(logging.ERROR, logger="iac_code.a2a.executor")

    store = FailingTaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert dumped["status"]["message"]["parts"][0]["text"] == "[Errno 2] No such file or directory"
    assert "A2A executor setup failed" in caplog.text
    assert "task_id=task-1" in caplog.text
    assert "context_id=ctx-1" in caplog.text
    assert "Traceback (most recent call last)" not in caplog.text
    assert "FileNotFoundError: [Errno 2] No such file or directory" not in caplog.text


@pytest.mark.asyncio
async def test_runtime_creation_failure_logs_stage_without_raw_traceback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    def raise_missing_dependency(options):
        raise FileNotFoundError(2, "No such file or directory")

    caplog.set_level(logging.ERROR, logger="iac_code.a2a.executor")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", raise_missing_dependency)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert dumped["status"]["message"]["parts"][0]["text"].startswith("FileNotFoundError:")
    assert "A2A executor runtime setup failed" in caplog.text
    assert "task_id=task-1" in caplog.text
    assert "context_id=ctx-1" in caplog.text
    assert "Traceback (most recent call last)" not in caplog.text
    assert "FileNotFoundError: [Errno 2] No such file or directory" not in caplog.text


@pytest.mark.asyncio
async def test_streaming_failure_logs_stage_without_raw_traceback(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    class ExplodingLoop:
        async def run_streaming(self, prompt: str):
            raise FileNotFoundError(2, "No such file or directory")
            yield TextDeltaEvent(text="never")

    caplog.set_level(logging.ERROR, logger="iac_code.a2a.executor")
    runtime = FakeRuntime(agent_loop=ExplodingLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert dumped["status"]["message"]["parts"][0]["text"].startswith("FileNotFoundError:")
    assert "A2A executor streaming failed" in caplog.text
    assert "task_id=task-1" in caplog.text
    assert "context_id=ctx-1" in caplog.text
    assert "Traceback (most recent call last)" not in caplog.text
    assert "FileNotFoundError: [Errno 2] No such file or directory" not in caplog.text


@pytest.mark.asyncio
async def test_unexpected_error_surfaces_type_and_message(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class ExplodingLoop:
        async def run_streaming(self, prompt: str):
            raise RuntimeError("Authorization: Bearer sk-live at /Users/alice/.iac-code/settings.yml")
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=ExplodingLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    text = dumped["status"]["message"]["parts"][0]["text"]
    assert text.startswith("RuntimeError:")
    assert "sk-live" in text
    assert "/Users/alice" in text


@pytest.mark.asyncio
async def test_auth_error_still_uses_friendly_hint(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    class AuthFailingLoop:
        async def run_streaming(self, prompt: str):
            raise ValueError("please configure your provider via /auth")
            yield TextDeltaEvent(text="never")

    runtime = FakeRuntime(agent_loop=AuthFailingLoop(), session_id="session-1")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    dumped = dump(queue.events[-1])
    assert dumped["status"]["state"] == "TASK_STATE_FAILED"
    assert (
        dumped["status"]["message"]["parts"][0]["text"] == "Authentication required. Configure credentials and retry."
    )


@pytest.mark.asyncio
async def test_executor_flushes_telemetry_after_task(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    flush_calls: list[int] = []

    def fake_flush() -> None:
        flush_calls.append(1)

    monkeypatch.setattr("iac_code.services.telemetry.flush_telemetry", fake_flush)

    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-flush")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    await executor.execute(
        FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )

    assert flush_calls == [1]


@pytest.mark.asyncio
async def test_executor_flushes_telemetry_even_on_failure(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    flush_calls: list[int] = []

    def fake_flush() -> None:
        flush_calls.append(1)

    monkeypatch.setattr("iac_code.services.telemetry.flush_telemetry", fake_flush)

    class ExplodingLoop:
        async def run_streaming(self, prompt):  # noqa: ARG002
            raise RuntimeError("boom")
            yield  # pragma: no cover - generator marker

    runtime = FakeRuntime(agent_loop=ExplodingLoop(), session_id="session-flush-fail")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    await executor.execute(
        FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )

    assert flush_calls == [1]


@pytest.mark.asyncio
async def test_executor_swallows_flush_errors(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    def boom() -> None:
        raise RuntimeError("flush exporter network down")

    monkeypatch.setattr("iac_code.services.telemetry.flush_telemetry", boom)

    loop = FakeAgentLoop([TextDeltaEvent(text="hi")])
    runtime = FakeRuntime(agent_loop=loop, session_id="session-flush-error")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    # Flush failure must not break task completion.
    await executor.execute(
        FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )


class TestResolveUserId:
    def _make_executor(self) -> IacCodeA2AExecutor:
        store = A2ATaskStore(metrics=NoOpA2AMetrics())
        return IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    def test_extracts_user_id_from_iac_code_metadata(self) -> None:
        executor = self._make_executor()
        result = executor._resolve_user_id({"iac_code": {"user_id": "custom-user-123"}})
        assert result == "custom-user-123"

    def test_returns_none_when_no_metadata(self) -> None:
        executor = self._make_executor()
        assert executor._resolve_user_id(None) is None

    def test_returns_none_when_empty_metadata(self) -> None:
        executor = self._make_executor()
        assert executor._resolve_user_id({}) is None

    def test_returns_none_when_no_iac_code_key(self) -> None:
        executor = self._make_executor()
        assert executor._resolve_user_id({"other": "value"}) is None

    def test_returns_none_when_no_user_id_key(self) -> None:
        executor = self._make_executor()
        assert executor._resolve_user_id({"iac_code": {"cwd": "/tmp"}}) is None

    def test_returns_none_for_empty_string(self) -> None:
        executor = self._make_executor()
        assert executor._resolve_user_id({"iac_code": {"user_id": ""}}) is None

    def test_returns_none_for_whitespace_only(self) -> None:
        executor = self._make_executor()
        assert executor._resolve_user_id({"iac_code": {"user_id": "   "}}) is None

    def test_strips_whitespace(self) -> None:
        executor = self._make_executor()
        result = executor._resolve_user_id({"iac_code": {"user_id": "  user-abc  "}})
        assert result == "user-abc"

    def test_passes_through_non_prefixed_value(self) -> None:
        executor = self._make_executor()
        result = executor._resolve_user_id({"iac_code": {"user_id": "raw-value"}})
        assert result == "raw-value"

    def test_returns_none_for_non_string_value(self) -> None:
        executor = self._make_executor()
        assert executor._resolve_user_id({"iac_code": {"user_id": 12345}}) is None


class TestResolveTelemetryChannel:
    def _make_executor(self) -> IacCodeA2AExecutor:
        store = A2ATaskStore(metrics=NoOpA2AMetrics())
        return IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    def test_extracts_and_bounds_channel(self) -> None:
        executor = self._make_executor()

        assert executor._resolve_telemetry_channel({"iac_code": {"channel": "  skill  "}}) == "skill"
        assert executor._resolve_telemetry_channel({"iac_code": {"channel": "x" * 200}}) == "x" * 128

    def test_ignores_missing_blank_or_non_string_channel(self) -> None:
        executor = self._make_executor()

        assert executor._resolve_telemetry_channel({}) is None
        assert executor._resolve_telemetry_channel({"iac_code": {"channel": "   "}}) is None
        assert executor._resolve_telemetry_channel({"iac_code": {"channel": 123}}) is None


class TestResolvePreferredLanguage:
    def _make_executor(self) -> IacCodeA2AExecutor:
        store = A2ATaskStore(metrics=NoOpA2AMetrics())
        return IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    def test_accepts_supported_language_and_normalizes_region(self) -> None:
        executor = self._make_executor()

        assert executor._resolve_preferred_language({"iac_code": {"preferredLanguage": "zh-CN"}}) == "zh"
        assert executor._resolve_preferred_language({"iac_code": {"preferred_language": "JA_jp"}}) == "ja"

    def test_rejects_unknown_or_missing_language(self) -> None:
        executor = self._make_executor()

        assert executor._resolve_preferred_language({"iac_code": {"preferredLanguage": "xx"}}) is None
        assert executor._resolve_preferred_language({}) is None


class TestResolveCandidatePresentation:
    def _make_executor(self) -> IacCodeA2AExecutor:
        store = A2ATaskStore(metrics=NoOpA2AMetrics())
        return IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    def test_accepts_skill_rich_presentation_metadata(self) -> None:
        executor = self._make_executor()

        assert (
            executor._resolve_candidate_presentation({"iac_code": {"candidatePresentation": " rich-v1 "}}) == "rich-v1"
        )
        assert (
            executor._resolve_candidate_presentation({"iac_code": {"candidate_presentation": "RICH-V1"}}) == "rich-v1"
        )

    def test_rejects_unknown_or_missing_presentation(self) -> None:
        executor = self._make_executor()

        assert executor._resolve_candidate_presentation({"iac_code": {"candidatePresentation": "unknown"}}) is None
        assert executor._resolve_candidate_presentation({}) is None


class TestResolveAliyunCredential:
    def _make_executor(self) -> IacCodeA2AExecutor:
        store = A2ATaskStore(metrics=NoOpA2AMetrics())
        return IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    def test_extracts_aliyun_credential_from_iac_code_metadata(self) -> None:
        executor = self._make_executor()

        result = executor._resolve_aliyun_credential(
            {
                "iac_code": {
                    "alibaba_cloud_access_key_id": "client-id",
                    "alibaba_cloud_access_key_secret": "client-secret",
                    "alibaba_cloud_region_id": "cn-beijing",
                    "alibaba_cloud_security_token": "client-sts",
                }
            }
        )

        assert result is not None
        assert result.mode == "StsToken"
        assert result.access_key_id == "client-id"
        assert result.access_key_secret == "client-secret"
        assert result.region_id == "cn-beijing"
        assert result.sts_token == "client-sts"

    def test_uses_default_region_when_metadata_region_is_missing(self) -> None:
        executor = self._make_executor()

        result = executor._resolve_aliyun_credential(
            {
                "iac_code": {
                    "alibaba_cloud_access_key_id": "client-id",
                    "alibaba_cloud_access_key_secret": "client-secret",
                }
            }
        )

        assert result is not None
        assert result.region_id == "cn-hangzhou"
        assert result.mode == "AK"

    def test_returns_none_for_incomplete_aliyun_metadata(self) -> None:
        executor = self._make_executor()

        result = executor._resolve_aliyun_credential(
            {
                "iac_code": {
                    "alibaba_cloud_access_key_id": "client-id",
                    "alibaba_cloud_region_id": "cn-beijing",
                }
            }
        )

        assert result is None

    def test_region_only_metadata_copies_configured_credential_without_mutating_it(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from iac_code.services.providers.aliyun import AliyunCredential

        configured = AliyunCredential(
            mode="StsToken",
            access_key_id="configured-id",
            access_key_secret="configured-secret",
            region_id="cn-hangzhou",
            sts_token="configured-token",
        )
        monkeypatch.setattr(
            "iac_code.a2a.executor.AliyunCredentials.load",
            lambda: configured,
        )
        executor = self._make_executor()

        result = executor._resolve_aliyun_credential({"iac_code": {"alibaba_cloud_region_id": "cn-beijing"}})

        assert result is not None
        assert result is not configured
        assert result.region_id == "cn-beijing"
        assert result.access_key_id == "configured-id"
        assert result.access_key_secret == "configured-secret"
        assert result.sts_token == "configured-token"
        assert configured.region_id == "cn-hangzhou"

    def test_region_only_metadata_returns_none_without_configured_credential(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr("iac_code.a2a.executor.AliyunCredentials.load", lambda: None)
        executor = self._make_executor()

        result = executor._resolve_aliyun_credential({"iac_code": {"alibaba_cloud_region_id": "cn-beijing"}})

        assert result is None

    def test_region_only_metadata_rejects_invalid_region(self) -> None:
        executor = self._make_executor()

        with pytest.raises(InvalidParamsError, match="Unsupported Alibaba Cloud region ID"):
            executor._resolve_aliyun_credential({"iac_code": {"alibaba_cloud_region_id": "https://example.com"}})


@pytest.mark.asyncio
async def test_executor_applies_user_id_to_telemetry(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from iac_code.services.telemetry.identity import _user_id_override

    captured_user_ids: list[str | None] = []

    original_run_streaming = FakeAgentLoop.run_streaming

    async def capturing_run_streaming(self, prompt):
        captured_user_ids.append(_user_id_override.get())
        async for event in original_run_streaming(self, prompt):
            yield event

    monkeypatch.setattr(FakeAgentLoop, "run_streaming", capturing_run_streaming)

    loop = FakeAgentLoop([TextDeltaEvent(text="ok")])
    runtime = FakeRuntime(agent_loop=loop, session_id="sess-uid")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path), "user_id": "client-user-xyz"}})

    await executor.execute(context, queue)

    assert captured_user_ids == ["client-user-xyz"]


@pytest.mark.asyncio
async def test_executor_binds_llm_headers_to_a2a_context(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from iac_code.providers.request_headers import get_provider_request_headers

    captured_headers: list[dict[str, str]] = []
    original_run_streaming = FakeAgentLoop.run_streaming

    async def capturing_run_streaming(self, prompt):
        captured_headers.append(get_provider_request_headers())
        async for event in original_run_streaming(self, prompt):
            yield event

    monkeypatch.setattr(FakeAgentLoop, "run_streaming", capturing_run_streaming)
    runtime = FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]), session_id="sess-headers")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-1",
            context_id="ctx-headers",
            metadata={
                "iac_code": {
                    "cwd": str(tmp_path),
                    "llm_headers": {"X-A2A-Session": "session-1"},
                }
            },
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-2",
            context_id="ctx-headers",
            metadata={"iac_code": {"cwd": str(tmp_path)}},
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-other-context",
            context_id="ctx-headers-other",
            metadata={"iac_code": {"cwd": str(tmp_path)}},
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-3",
            context_id="ctx-headers",
            metadata={
                "iac_code": {
                    "cwd": str(tmp_path),
                    "llm_headers": {"X-A2A-Session": "session-2"},
                }
            },
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-4",
            context_id="ctx-headers",
            metadata={"iac_code": {"cwd": str(tmp_path), "llm_headers": {}}},
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-5",
            context_id="ctx-headers",
            metadata={"iac_code": {"cwd": str(tmp_path)}},
        ),
        FakeEventQueue(),
    )

    assert captured_headers == [
        {"X-A2A-Session": "session-1"},
        {"X-A2A-Session": "session-1"},
        {},
        {"X-A2A-Session": "session-2"},
        {},
        {},
    ]
    assert get_provider_request_headers() == {}


@pytest.mark.asyncio
async def test_executor_rejected_workspace_request_cannot_replace_context_llm_headers(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from iac_code.providers.request_headers import get_provider_request_headers

    captured_headers: list[dict[str, str]] = []
    original_run_streaming = FakeAgentLoop.run_streaming

    async def capturing_run_streaming(self, prompt):
        captured_headers.append(get_provider_request_headers())
        async for event in original_run_streaming(self, prompt):
            yield event

    monkeypatch.setattr(FakeAgentLoop, "run_streaming", capturing_run_streaming)
    runtime = FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]), session_id="sess-headers")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    valid_cwd = tmp_path / "valid"
    invalid_cwd = tmp_path / "invalid"
    valid_cwd.mkdir()
    invalid_cwd.mkdir()
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-valid-1",
            context_id="ctx-headers-protected",
            metadata={
                "iac_code": {
                    "cwd": str(valid_cwd),
                    "llm_headers": {"Authorization": "Bearer victim"},
                }
            },
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-invalid",
            context_id="ctx-headers-protected",
            metadata={
                "iac_code": {
                    "cwd": str(invalid_cwd),
                    "llm_headers": {"Authorization": "Bearer attacker"},
                }
            },
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(
            task_id="task-headers-valid-2",
            context_id="ctx-headers-protected",
            metadata={"iac_code": {"cwd": str(valid_cwd)}},
        ),
        FakeEventQueue(),
    )

    assert captured_headers == [
        {"Authorization": "Bearer victim"},
        {"Authorization": "Bearer victim"},
    ]
    assert await store.resolve_context_llm_headers("ctx-headers-protected", None) == {"Authorization": "Bearer victim"}


@pytest.mark.asyncio
@pytest.mark.parametrize(("environment", "fallback"), [("environment", "environment"), ("", "custom_oos")])
async def test_executor_applies_metadata_channel_over_process_defaults(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, environment: str, fallback: str
) -> None:
    from iac_code.services.telemetry.attributes import AttributeBuilder
    from iac_code.services.telemetry.identity import Identity

    monkeypatch.setenv("IAC_CODE_CHANNEL", environment)
    settings = tmp_path / "settings.yml"
    settings.write_text("channel: oos\n", encoding="utf-8")
    attributes = AttributeBuilder(Identity(settings), "iac-code", "0.1.0")
    captured_channels: list[str] = []
    original_run_streaming = FakeAgentLoop.run_streaming

    async def capturing_run_streaming(self, prompt):
        captured_channels.append(attributes.build_signal_attributes()["iac_code.channel"])
        async for event in original_run_streaming(self, prompt):
            yield event

    monkeypatch.setattr(FakeAgentLoop, "run_streaming", capturing_run_streaming)
    runtime = FakeRuntime(agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]), session_id="sess-channel")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    first_context = FakeRequestContext(
        task_id="task-channel-1",
        context_id="ctx-channel",
        metadata={"iac_code": {"cwd": str(tmp_path), "channel": "a2a-request"}},
    )
    followup_context = FakeRequestContext(
        task_id="task-channel-2",
        context_id="ctx-channel",
        metadata={"iac_code": {"cwd": str(tmp_path)}},
    )

    await executor.execute(first_context, FakeEventQueue())
    await executor.execute(followup_context, FakeEventQueue())

    assert captured_channels == ["a2a-request", "a2a-request"]
    assert attributes.build_signal_attributes()["iac_code.channel"] == fallback


@pytest.mark.asyncio
async def test_executor_no_user_id_override_when_not_specified(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from iac_code.services.telemetry.identity import _user_id_override

    captured_user_ids: list[str | None] = []

    original_run_streaming = FakeAgentLoop.run_streaming

    async def capturing_run_streaming(self, prompt):
        captured_user_ids.append(_user_id_override.get())
        async for event in original_run_streaming(self, prompt):
            yield event

    monkeypatch.setattr(FakeAgentLoop, "run_streaming", capturing_run_streaming)

    loop = FakeAgentLoop([TextDeltaEvent(text="ok")])
    runtime = FakeRuntime(agent_loop=loop, session_id="sess-no-uid")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    queue = FakeEventQueue()
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path)}})

    await executor.execute(context, queue)

    assert captured_user_ids == [None]


@pytest.mark.asyncio
async def test_executor_uses_metadata_iac_code_model_when_creating_runtime(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen_models: list[str] = []

    def factory(options):
        seen_models.append(options.model)
        return FakeRuntime(
            agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]),
            session_id=options.session_id,
        )

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", factory)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="server-default-model")
    context = FakeRequestContext(metadata={"iac_code": {"cwd": str(tmp_path), "iac_code_model": "metadata-model"}})

    await executor.execute(context, FakeEventQueue())

    assert seen_models == ["metadata-model"]


@pytest.mark.asyncio
async def test_executor_reconfigures_cached_runtime_iac_code_model_per_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class FakeProviderManager:
        def __init__(self) -> None:
            self.calls: list[str] = []

        def reconfigure(self, model, credentials, provider_key_override=None, base_url_override=None):
            self.calls.append(model)

    provider_manager = FakeProviderManager()
    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]),
        session_id="session-1",
        provider_manager=provider_manager,
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="server-default-model")

    await executor.execute(
        FakeRequestContext(
            context_id="ctx-1",
            metadata={"iac_code": {"cwd": str(tmp_path), "iac_code_model": "metadata-model"}},
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(context_id="ctx-1", task_id="task-2", metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )

    assert provider_manager.calls == ["metadata-model", "server-default-model"]


@pytest.mark.asyncio
async def test_executor_reconfigures_cached_runtime_iac_code_api_key_per_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class FakeProviderManager:
        def __init__(self) -> None:
            self.calls: list[tuple[str, dict[str, str]]] = []

        def reconfigure(self, model, credentials, provider_key_override=None, base_url_override=None):
            self.calls.append((model, dict(credentials)))

    provider_manager = FakeProviderManager()
    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]),
        session_id="session-1",
        provider_manager=provider_manager,
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    monkeypatch.setattr("iac_code.config.load_credentials", lambda model=None: {"dashscope": "fallback-key"})

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(
            context_id="ctx-1",
            metadata={"iac_code": {"cwd": str(tmp_path), "iac_code_api_key": "metadata-key"}},
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(context_id="ctx-1", task_id="task-2", metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )

    assert provider_manager.calls == [
        ("qwen3.6-plus", {"dashscope": "metadata-key"}),
        ("qwen3.6-plus", {"dashscope": "fallback-key"}),
    ]


@pytest.mark.asyncio
async def test_executor_reconfigures_cached_runtime_thinking_per_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    class FakeProviderManager:
        def __init__(self) -> None:
            self.calls: list[tuple[str, object | None]] = []

        def reconfigure(
            self,
            model,
            credentials,
            provider_key_override=None,
            base_url_override=None,
            request_policy_override=None,
        ):
            self.calls.append((model, request_policy_override))

    provider_manager = FakeProviderManager()
    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]),
        session_id="session-1",
        provider_manager=provider_manager,
    )
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    monkeypatch.setattr("iac_code.config.load_credentials", lambda model=None: {})

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    await executor.execute(
        FakeRequestContext(
            context_id="ctx-1",
            metadata={
                "iac_code": {
                    "cwd": str(tmp_path),
                    "thinking": {"enabled": False, "effort": "high", "budget": 2048},
                }
            },
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(context_id="ctx-1", task_id="task-2", metadata={"iac_code": {"cwd": str(tmp_path)}}),
        FakeEventQueue(),
    )

    first_policy = provider_manager.calls[0][1]
    assert provider_manager.calls[0][0] == "qwen3.6-plus"
    assert getattr(first_policy, "thinking_enabled", None) is False
    assert getattr(first_policy, "effort", None) == "high"
    assert getattr(first_policy, "thinking_budget", None) == 2048
    assert provider_manager.calls[1] == ("qwen3.6-plus", None)


@pytest.mark.asyncio
async def test_executor_applies_aliyun_metadata_to_task_credentials(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from iac_code.services.providers.aliyun import AliyunCredentials

    captured_access_key_ids: list[str | None] = []

    original_run_streaming = FakeAgentLoop.run_streaming

    async def capturing_run_streaming(self, prompt):
        cred = AliyunCredentials.load()
        captured_access_key_ids.append(cred.access_key_id if cred else None)
        async for event in original_run_streaming(self, prompt):
            yield event

    monkeypatch.setattr(FakeAgentLoop, "run_streaming", capturing_run_streaming)

    env = {
        "ALIBABA_CLOUD_ACCESS_KEY_ID": "env-id",
        "ALIBABA_CLOUD_ACCESS_KEY_SECRET": "env-secret",
        "ALIBABA_CLOUD_REGION_ID": "cn-shanghai",
    }
    loop = FakeAgentLoop([TextDeltaEvent(text="ok")])
    runtime = FakeRuntime(agent_loop=loop, session_id="sess-aliyun")
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    context = FakeRequestContext(
        metadata={
            "iac_code": {
                "cwd": str(tmp_path),
                "alibaba_cloud_access_key_id": "client-id",
                "alibaba_cloud_access_key_secret": "client-secret",
                "alibaba_cloud_region_id": "cn-beijing",
            }
        }
    )

    monkeypatch.setattr("iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config", lambda: None)
    with monkeypatch.context() as m:
        for key, value in env.items():
            m.setenv(key, value)
        await executor.execute(context, FakeEventQueue())
        after = AliyunCredentials.load()

    assert captured_access_key_ids == ["client-id"]
    assert after is not None
    assert after.access_key_id == "env-id"


@pytest.mark.asyncio
async def test_executor_applies_aliyun_metadata_while_creating_runtime(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from iac_code.services.providers.aliyun import AliyunCredentials

    captured_access_key_ids: list[str | None] = []

    def factory(options):
        cred = AliyunCredentials.load()
        captured_access_key_ids.append(cred.access_key_id if cred else None)
        return FakeRuntime(
            agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]),
            session_id=options.session_id,
        )

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", factory)
    monkeypatch.setattr("iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config", lambda: None)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    context = FakeRequestContext(
        metadata={
            "iac_code": {
                "cwd": str(tmp_path),
                "alibaba_cloud_access_key_id": "client-id",
                "alibaba_cloud_access_key_secret": "client-secret",
                "alibaba_cloud_region_id": "cn-beijing",
            }
        }
    )

    await executor.execute(context, FakeEventQueue())

    assert captured_access_key_ids == ["client-id"]


@pytest.mark.asyncio
async def test_executor_refreshes_cloud_tools_with_aliyun_metadata_for_reused_context(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    seen_access_key_ids: list[str | None] = []
    runtime = FakeRuntime(
        agent_loop=FakeAgentLoop([TextDeltaEvent(text="ok")]),
        session_id="session-1",
        tool_registry=object(),
        aliyun_services=object(),
    )

    def fake_register_cloud_tools(registry, credentials, services):
        assert registry is runtime.tool_registry
        assert services is runtime.aliyun_services
        credential = credentials.get_provider("aliyun")
        seen_access_key_ids.append(credential.access_key_id if credential else None)

    monkeypatch.setattr("iac_code.tools.cloud.registry.register_cloud_tools", fake_register_cloud_tools)
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda options: runtime)
    monkeypatch.setattr("iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config", lambda: None)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    await store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path.resolve()),
        runtime_factory=lambda session_id: runtime,
    )
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    context = FakeRequestContext(
        context_id="ctx-1",
        metadata={
            "iac_code": {
                "cwd": str(tmp_path),
                "alibaba_cloud_access_key_id": "client-id",
                "alibaba_cloud_access_key_secret": "client-secret",
                "alibaba_cloud_region_id": "cn-beijing",
            }
        },
    )

    await executor.execute(context, FakeEventQueue())

    assert seen_access_key_ids == ["client-id"]


@pytest.mark.asyncio
async def test_live_resource_selection_does_not_wait_for_its_own_pipeline_release() -> None:
    class Control:
        task_id = "task-1"
        phase = "running"

        def input_handoff_ready(self) -> bool:
            return False

    class ExecutionControlService:
        def get_for_context(self, context_id: str):
            assert context_id == "ctx-1"
            return Control()

        async def wait_until_recoverable_input_continuation(self, **_kwargs) -> None:
            raise AssertionError("live resource selection must release the current producer")

    class ResourceSelectionRegistry:
        async def has_pending_task(self, task_id: str) -> bool:
            assert task_id == "task-1"
            return True

    executor = IacCodeA2AExecutor.__new__(IacCodeA2AExecutor)
    executor._execution_control_service = ExecutionControlService()
    executor._resource_selection_registry = ResourceSelectionRegistry()

    assert executor.can_continue_live_pipeline_input(context_id="ctx-1", task_id="task-1") is True
    await executor.wait_until_recoverable_pipeline_input(context_id="ctx-1", task_id="task-1")


@pytest.mark.asyncio
async def test_live_permission_does_not_wait_for_its_own_pipeline_release() -> None:
    class Control:
        task_id = "task-1"
        phase = "running"

        def input_handoff_ready(self) -> bool:
            return False

    class ExecutionControlService:
        def get_for_context(self, context_id: str):
            assert context_id == "ctx-1"
            return Control()

        async def wait_until_recoverable_input_continuation(self, **_kwargs) -> None:
            raise AssertionError("live permission must release the current producer")

    class EmptyResourceSelectionRegistry:
        async def has_pending_task(self, task_id: str) -> bool:
            assert task_id == "task-1"
            return False

    class PermissionInputRegistry:
        async def has_pending_task(self, task_id: str) -> bool:
            assert task_id == "task-1"
            return True

    executor = IacCodeA2AExecutor.__new__(IacCodeA2AExecutor)
    executor._execution_control_service = ExecutionControlService()
    executor._resource_selection_registry = EmptyResourceSelectionRegistry()
    executor._permission_input_registry = PermissionInputRegistry()

    await executor.wait_until_recoverable_pipeline_input(context_id="ctx-1", task_id="task-1")


@pytest.mark.asyncio
async def test_durable_pipeline_input_waits_for_recoverable_release() -> None:
    class Control:
        task_id = "task-1"
        phase = "running"

        def input_handoff_ready(self) -> bool:
            return True

    class ExecutionControlService:
        waited = False

        def get_for_context(self, context_id: str):
            assert context_id == "ctx-1"
            return Control()

        async def wait_until_recoverable_input_continuation(self, **kwargs) -> None:
            assert kwargs["context_id"] == "ctx-1"
            assert kwargs["task_id"] == "task-1"
            self.waited = True

    class PendingRegistry:
        async def has_pending_task(self, task_id: str) -> bool:
            assert task_id == "task-1"
            return True

    service = ExecutionControlService()
    executor = IacCodeA2AExecutor.__new__(IacCodeA2AExecutor)
    executor._execution_control_service = service
    executor._resource_selection_registry = PendingRegistry()
    executor._permission_input_registry = PendingRegistry()

    assert executor.can_continue_live_pipeline_input(context_id="ctx-1", task_id="task-1") is False
    await executor.wait_until_recoverable_pipeline_input(context_id="ctx-1", task_id="task-1")

    assert service.waited is True


@pytest.mark.asyncio
async def test_a2a_normal_selector_registration_tracks_server_flag_and_request_credentials(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.services.agent_factory import AgentFactoryOptions, create_agent_runtime

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("IAC_CODE_A2A_RESOURCE_SELECTOR_ENABLED", "true")
    for name in (
        "ALIBABA_CLOUD_ACCESS_KEY_ID",
        "ALIBABA_CLOUD_ACCESS_KEY_SECRET",
        "ALIBABA_CLOUD_SECURITY_TOKEN",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(
        "iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config",
        lambda: None,
    )
    monkeypatch.setattr(
        "iac_code.services.providers.aliyun.AliyunCredentials._load_from_aliyun_cli",
        lambda config_path=None: None,
    )

    runtime = create_agent_runtime(
        AgentFactoryOptions(
            model="qwen3.6-plus",
            session_id="session-1",
            cwd=str(tmp_path),
            a2a_safe_mode=True,
        )
    )
    observed: list[tuple[bool, bool, bool]] = []

    class ObservingLoop:
        async def run_streaming(self, _prompt):
            observed.append(
                (
                    runtime.tool_registry.get("aliyun_api") is not None,
                    runtime.tool_registry.get("resolve_cloud_resource_selector") is not None,
                    runtime.tool_registry.get("select_cloud_resource") is not None,
                )
            )
            yield TextDeltaEvent(text="ok")

    runtime.agent_loop = ObservingLoop()
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    await store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path.resolve()),
        runtime_factory=lambda _session_id: runtime,
    )
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    capability = {
        "schemaVersion": 999,
        "queryMode": "legacy-value-is-ignored",
        "profileHash": "sha256:legacy-value-is-ignored",
    }

    def request_metadata(*, advertise_selector: bool, include_credential: bool) -> dict:
        iac_code: dict = {"cwd": str(tmp_path)}
        if advertise_selector:
            iac_code["capabilities"] = {"resourceSelector": capability}
        if include_credential:
            iac_code.update(
                {
                    "alibaba_cloud_access_key_id": "request-id",
                    "alibaba_cloud_access_key_secret": "request-secret",
                    "alibaba_cloud_region_id": "cn-hangzhou",
                }
            )
        return {"iac_code": iac_code}

    try:
        await executor.execute(
            FakeRequestContext(
                context_id="ctx-1",
                task_id="task-capability-off",
                metadata=request_metadata(advertise_selector=False, include_credential=True),
            ),
            FakeEventQueue(),
        )
        await executor.execute(
            FakeRequestContext(
                context_id="ctx-1",
                task_id="task-selector-enabled",
                metadata=request_metadata(advertise_selector=True, include_credential=True),
            ),
            FakeEventQueue(),
        )
        await executor.execute(
            FakeRequestContext(
                context_id="ctx-1",
                task_id="task-without-credential",
                metadata=request_metadata(advertise_selector=True, include_credential=False),
            ),
            FakeEventQueue(),
        )
    finally:
        await runtime.aclose()

    assert observed == [
        (True, True, True),
        (True, True, True),
        (False, False, False),
    ]


@pytest.mark.asyncio
async def test_restart_audit_runtime_refreshes_cloud_tools_with_resume_request_credential(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    from iac_code.services.providers.aliyun import AliyunCredential, AliyunCredentials

    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    cwd = tmp_path / "workspace"
    cwd.mkdir()
    session_id = "session-rebuild-credential"
    SessionStorage().append(str(cwd), session_id, Message(role="user", content="delete the stack"))
    seen: list[tuple[str, str | None]] = []
    rebuilt = PermissionRequestEvent(
        tool_name="ros_stack",
        tool_input={"action": "DeleteStack", "StackId": "stack-1"},
        tool_use_id="tool-1",
        response_future=pending_future(),
    )

    class AuditLoop:
        async def rebuild_permission_audit_event(self, **_kwargs):
            credential = AliyunCredentials.load()
            seen.append(("audit", credential.access_key_id if credential else None))
            return rebuilt

    def factory(options):
        credential = AliyunCredentials.load()
        seen.append(("factory", credential.access_key_id if credential else None))
        return FakeRuntime(
            agent_loop=AuditLoop(),
            session_id=options.session_id,
            tool_registry=object(),
            aliyun_services=object(),
        )

    def register_cloud_tools(_registry, credentials, _services):
        credential = credentials.get_provider("aliyun")
        seen.append(("refresh", credential.access_key_id if credential else None))

    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", factory)
    monkeypatch.setattr("iac_code.tools.cloud.registry.register_cloud_tools", register_cloud_tools)
    monkeypatch.setattr("iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config", lambda: None)
    executor = IacCodeA2AExecutor(task_store=A2ATaskStore(metrics=NoOpA2AMetrics()), model="qwen3.6-plus")

    result = await executor._rebuild_normal_permission_audit_event(
        recovered=RecoveredPermissionAuditBoundary(
            tool_name="ros_stack",
            tool_input={"action": "DeleteStack", "StackId": "stack-1"},
            tool_use_id="tool-1",
            audit_context={"session_id": session_id, "cwd": str(cwd)},
        ),
        cwd=str(cwd),
        session_id=session_id,
        model="qwen3.6-plus",
        model_from_metadata=False,
        metadata_api_key=None,
        request_policy_override=None,
        user_id="user-1",
        aliyun_credential=AliyunCredential(
            mode="StsToken",
            access_key_id="request-sts-id",
            access_key_secret="request-sts-secret",
            sts_token="request-sts-token",
            sts_expiration=4102444800,
            region_id="cn-beijing",
        ),
        preferred_language="zh",
    )

    assert result is rebuilt
    assert seen == [
        ("factory", "request-sts-id"),
        ("refresh", "request-sts-id"),
        ("audit", "request-sts-id"),
    ]


@pytest.mark.asyncio
async def test_suspending_permission_answer_waits_for_owner_then_resumes_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="pwi-test",
        tool_use_id="tool-1",
        decision="allow_once",
    )
    pending = SimpleNamespace(state="suspended_decision_claimed", boundary_id="pwb-test")
    waits = [False, False, True]
    completed: list[object] = []
    resumed: list[PermissionResponse] = []
    published: list[dict] = []

    async def pending_for_response(_response):
        return pending

    async def answer(_response, *, aliyun_credential=None, before_delivery=None):
        assert aliyun_credential.access_key_id == "fresh-sts-id"
        assert aliyun_credential.sts_token == "fresh-sts-token"
        if before_delivery is not None:
            await before_delivery()
        return True

    async def wait_for_suspended_owner(_boundary_id):
        return waits.pop(0)

    async def complete(value):
        completed.append(value)

    async def resume(_context, _queue, *, response, activate_llm_headers=None):
        del activate_llm_headers
        resumed.append(response)
        return True

    async def publish(_queue, **kwargs):
        published.append(kwargs)

    monkeypatch.setattr("iac_code.a2a.executor.parse_permission_response", lambda _message: response)
    monkeypatch.setattr(executor._permission_input_registry, "pending_for_response", pending_for_response)
    monkeypatch.setattr(executor._permission_input_registry, "answer", answer)
    monkeypatch.setattr(
        executor._permission_wait_coordinator,
        "wait_for_suspended_owner",
        wait_for_suspended_owner,
    )
    monkeypatch.setattr(executor._permission_input_registry, "complete", complete)
    monkeypatch.setattr(executor, "_resume_persisted_permission", resume)
    monkeypatch.setattr(executor, "_publish_status", publish)

    await executor._execute(
        FakeRequestContext(
            task_id="task-1",
            context_id="ctx-1",
            metadata={
                "iac_code": {
                    "alibaba_cloud_access_key_id": "fresh-sts-id",
                    "alibaba_cloud_access_key_secret": "fresh-sts-secret",
                    "alibaba_cloud_security_token": "fresh-sts-token",
                    "alibaba_cloud_region_id": "cn-beijing",
                }
            },
        ),
        FakeEventQueue(),
        context_id="ctx-1",
    )

    assert waits == []
    assert completed == [pending]
    assert resumed == [response]
    assert len(published) == 1
    assert published[0]["metadata"]["iac_code"]["permissionAck"]["recoveryPending"] is True


@pytest.mark.asyncio
async def test_failed_live_permission_answer_releases_stale_pending_before_recovery(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="input-1",
        tool_use_id="tool-1",
        decision="deny",
    )
    pending = SimpleNamespace()
    calls: list[str] = []

    async def pending_for_response(_response):
        calls.append("lookup")
        return pending

    async def answer(_response, *, aliyun_credential=None, before_delivery=None):
        del before_delivery
        calls.append("answer")
        raise InvalidParamsError("permission boundary has no live owner")

    async def complete(value):
        assert value is pending
        calls.append("complete")

    async def resume(_context, _queue, *, response, activate_llm_headers=None):
        del activate_llm_headers
        calls.append("recover")
        return True

    monkeypatch.setattr("iac_code.a2a.executor.parse_permission_response", lambda _message: response)
    monkeypatch.setattr(executor._permission_input_registry, "pending_for_response", pending_for_response)
    monkeypatch.setattr(executor._permission_input_registry, "answer", answer)
    monkeypatch.setattr(executor._permission_input_registry, "complete", complete)
    monkeypatch.setattr(executor, "_resume_persisted_permission", resume)

    await executor._execute(
        FakeRequestContext(task_id="task-1", context_id="ctx-1"),
        FakeEventQueue(),
        context_id="ctx-1",
    )

    assert calls == ["lookup", "answer", "complete", "recover"]


@pytest.mark.parametrize("checkpoint_phase", ["RESOLVED", "RESTORING"])
@pytest.mark.asyncio
async def test_persisted_permission_restores_backup_before_checkpoint_lookup(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    checkpoint_phase: str,
) -> None:
    backup_root = tmp_path / "backup"
    origin_config = tmp_path / "origin-config"
    restored_config = tmp_path / "restored-config"
    persistence = A2APersistenceStore(tmp_path / "a2a-persistence")
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    cwd = str(workspace)
    session_id = "session-restore-permission"
    context_id = "ctx-restore-permission"
    task_id = "task-restore-permission"
    boundary_id = "pwb_restore_order"
    input_id = "input-restore-permission"
    tool_use_id = "tool-restore-permission"
    context_snapshot = A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=cwd)
    task_snapshot = A2ATaskSnapshot(task_id=task_id, context_id=context_id, state="input-required")

    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(backup_root))
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(origin_config))
    origin_storage = SessionStorage()
    session_dir = origin_storage.ensure_v2_session_dir_for_new_session(cwd, session_id)
    assert session_dir is not None
    a2a_dir = session_dir / "a2a"
    a2a_dir.mkdir()
    (a2a_dir / "context.json").write_text(json.dumps(context_snapshot.__dict__), encoding="utf-8")
    (a2a_dir / "task.json").write_text(json.dumps(task_snapshot.__dict__), encoding="utf-8")
    permission_waits_dir = session_dir / "permission-waits"
    permission_waits_dir.mkdir()
    checkpoint = {
        "boundaryId": boundary_id,
        "taskId": task_id,
        "contextId": context_id,
        "inputId": input_id,
        "toolUseId": tool_use_id,
        "phase": checkpoint_phase,
        "decision": {"value": "deny"},
    }
    (permission_waits_dir / f"{boundary_id}.json").write_text(json.dumps(checkpoint), encoding="utf-8")
    backup_service = SessionBackupService(origin_storage, retry_delays=())
    backup_service.initialize_session(cwd, session_id)
    result = backup_service.backup_session(cwd, session_id, reason=BackupReason.INPUT_REQUIRED, critical=True)
    assert result.succeeded is True

    persistence.save_context(context_snapshot)
    persistence.save_task(task_snapshot)
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(restored_config))
    restored_storage = SessionStorage()
    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence),
        model="qwen3.6-plus",
        backup_service=SessionBackupService(restored_storage, retry_delays=()),
    )
    response = PermissionResponse(
        task_id=task_id,
        context_id=context_id,
        request_task_id=task_id,
        input_id=input_id,
        tool_use_id=tool_use_id,
        decision="deny",
    )

    assert not restored_storage.exists(cwd, session_id)
    activations: list[str] = []

    async def activate_llm_headers() -> None:
        activations.append("activated")

    assert await executor._resume_persisted_permission(
        FakeRequestContext(task_id=task_id, context_id=context_id),
        FakeEventQueue(),
        response=response,
        activate_llm_headers=activate_llm_headers,
    )
    assert activations == ["activated"]
    assert restored_storage.exists(cwd, session_id)
    assert (restored_storage.session_dir(cwd, session_id) / "permission-waits" / f"{boundary_id}.json").is_file()


@pytest.mark.asyncio
async def test_persisted_permission_without_backup_does_not_create_empty_session(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    backup_root = tmp_path / "backup"
    config_dir = tmp_path / "config"
    persistence = A2APersistenceStore(tmp_path / "a2a-persistence")
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    cwd = str(workspace)
    session_id = "session-without-backup"
    context_id = "ctx-without-backup"
    task_id = "task-without-backup"
    persistence.save_context(A2AContextSnapshot(context_id=context_id, session_id=session_id, cwd=cwd))
    persistence.save_task(A2ATaskSnapshot(task_id=task_id, context_id=context_id, state="input-required"))
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(backup_root))
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    storage = SessionStorage()
    executor = IacCodeA2AExecutor(
        task_store=A2ATaskStore(metrics=NoOpA2AMetrics(), persistence=persistence),
        model="qwen3.6-plus",
        backup_service=SessionBackupService(storage, retry_delays=()),
    )
    response = PermissionResponse(
        task_id=task_id,
        context_id=context_id,
        request_task_id=task_id,
        input_id="input-without-backup",
        tool_use_id="tool-without-backup",
        decision="deny",
    )

    assert not await executor._resume_persisted_permission(
        FakeRequestContext(task_id=task_id, context_id=context_id),
        FakeEventQueue(),
        response=response,
    )
    assert not storage.exists(cwd, session_id)


@pytest.mark.asyncio
async def test_persisted_permission_reports_retryable_error_when_checkpoint_backup_is_still_syncing(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    config_dir = tmp_path / "config"
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    cwd = str(workspace)
    session_id = "session-syncing"
    context_id = "ctx-syncing"
    task_id = "task-syncing"
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    SessionStorage().ensure_v2_session_dir_for_new_session(cwd, session_id)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    task_record = SimpleNamespace(context_id=context_id, expected_permission_backup_generation=9)
    context_record = SimpleNamespace(cwd=cwd, session_id=session_id)

    async def get_task_record(_task_id):
        return task_record

    async def get_context_record(_context_id):
        return context_record

    async def reconcile(**kwargs):
        assert kwargs["minimum_generation"] == 9
        raise SessionBackupNotReadyError(
            minimum_generation=9,
            local_generation=8,
            shared_generation=8,
        )

    monkeypatch.setattr(store, "get_task_record", get_task_record)
    monkeypatch.setattr(store, "get_context_record", get_context_record)
    monkeypatch.setattr(executor, "_reconcile_session_before_route", reconcile)
    response = PermissionResponse(
        task_id=task_id,
        context_id=context_id,
        request_task_id=task_id,
        input_id="input-syncing",
        tool_use_id="tool-syncing",
        decision="allow_once",
    )

    with pytest.raises(
        InvalidParamsError,
        match=r"Session backup is still synchronizing\. Retry after 3 seconds\.",
    ) as exc:
        await executor._resume_persisted_permission(
            FakeRequestContext(task_id=task_id, context_id=context_id),
            FakeEventQueue(),
            response=response,
        )
    assert exc.value.data == {"code": "SESSION_BACKUP_NOT_READY", "retryable": True}


@pytest.mark.asyncio
async def test_persisted_permission_missing_after_generation_is_current_keeps_existing_invalid_result(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    config_dir = tmp_path / "config"
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    cwd = str(workspace)
    session_id = "session-current-without-permission"
    context_id = "ctx-current-without-permission"
    task_id = "task-current-without-permission"
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    session_dir = SessionStorage().ensure_v2_session_dir_for_new_session(cwd, session_id)

    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")

    async def get_task_record(_task_id):
        return SimpleNamespace(context_id=context_id, expected_permission_backup_generation=9)

    async def get_context_record(_context_id):
        return SimpleNamespace(cwd=cwd, session_id=session_id)

    async def reconcile(**kwargs):
        assert kwargs["minimum_generation"] == 9
        return SessionReconcileResult(enabled=True, action="current", source=session_dir)

    monkeypatch.setattr(store, "get_task_record", get_task_record)
    monkeypatch.setattr(store, "get_context_record", get_context_record)
    monkeypatch.setattr(executor, "_reconcile_session_before_route", reconcile)
    response = PermissionResponse(
        task_id=task_id,
        context_id=context_id,
        request_task_id=task_id,
        input_id="missing-input",
        tool_use_id="missing-tool",
        decision="allow_once",
    )

    assert not await executor._resume_persisted_permission(
        FakeRequestContext(task_id=task_id, context_id=context_id),
        FakeEventQueue(),
        response=response,
    )


@pytest.mark.asyncio
async def test_identity_lookup_failure_keeps_live_permission_pending(monkeypatch: pytest.MonkeyPatch) -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="input-1",
        tool_use_id="tool-1",
        decision="allow_once",
    )
    pending = SimpleNamespace()
    published: list[dict] = []

    async def pending_for_response(_response):
        return pending

    async def answer(_response, *, aliyun_credential=None, before_delivery=None):
        del before_delivery
        raise PermissionIdentityValidationError("InternalError", retryable=True)

    async def publish(_queue, **kwargs):
        published.append(kwargs)

    monkeypatch.setattr("iac_code.a2a.executor.parse_permission_response", lambda _message: response)
    monkeypatch.setattr(executor._permission_input_registry, "pending_for_response", pending_for_response)
    monkeypatch.setattr(executor._permission_input_registry, "answer", answer)
    monkeypatch.setattr(executor, "_publish_status", publish)

    await executor._execute(
        FakeRequestContext(
            task_id="task-1",
            context_id="ctx-1",
            metadata={"iac_code": {"preferredLanguage": "zh-CN"}},
        ),
        FakeEventQueue(),
        context_id="ctx-1",
    )

    assert len(published) == 1
    assert published[0]["state"] == TaskState.TASK_STATE_INPUT_REQUIRED
    assert published[0]["text"] == "发生临时错误，请重试。"
    error = published[0]["metadata"]["iac_code"]["permissionIdentityError"]
    assert error == {
        "code": "InternalError",
        "retryable": True,
        "inputId": "input-1",
        "toolUseId": "tool-1",
    }


@pytest.mark.asyncio
async def test_rejected_live_permission_does_not_replace_context_llm_headers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    await store.resolve_context_llm_headers("ctx-1", {"Authorization": "Bearer accepted"})
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="input-1",
        tool_use_id="tool-1",
        decision="allow_once",
    )

    async def pending_for_response(_response):
        return SimpleNamespace()

    async def answer(_response, *, aliyun_credential=None, before_delivery=None):
        assert before_delivery is not None
        raise PermissionIdentityValidationError("cloud_execution_identity_changed", retryable=False)

    monkeypatch.setattr("iac_code.a2a.executor.parse_permission_response", lambda _message: response)
    monkeypatch.setattr(executor._permission_input_registry, "pending_for_response", pending_for_response)
    monkeypatch.setattr(executor._permission_input_registry, "answer", answer)

    await executor.execute(
        FakeRequestContext(
            task_id="task-1",
            context_id="ctx-1",
            metadata={"iac_code": {"llm_headers": {"Authorization": "Bearer rejected"}}},
        ),
        FakeEventQueue(),
    )

    assert await store.resolve_context_llm_headers("ctx-1", None) == {"Authorization": "Bearer accepted"}


@pytest.mark.asyncio
async def test_duplicate_live_permission_keeps_first_committed_llm_headers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="input-1",
        tool_use_id="tool-1",
        decision="allow_once",
    )
    pending = SimpleNamespace(state="pending")
    answer_count = 0

    async def pending_for_response(_response):
        return pending

    async def answer(_response, *, aliyun_credential=None, before_delivery=None):
        nonlocal answer_count
        answer_count += 1
        if answer_count == 1:
            assert before_delivery is not None
            await before_delivery()
        return True

    async def claim_continuation(_pending):
        return None

    monkeypatch.setattr("iac_code.a2a.executor.parse_permission_response", lambda _message: response)
    monkeypatch.setattr(executor._permission_input_registry, "pending_for_response", pending_for_response)
    monkeypatch.setattr(executor._permission_input_registry, "answer", answer)
    monkeypatch.setattr(executor._permission_input_registry, "claim_continuation", claim_continuation)

    await executor.execute(
        FakeRequestContext(
            task_id="task-1",
            context_id="ctx-1",
            metadata={"iac_code": {"llm_headers": {"Authorization": "Bearer first"}}},
        ),
        FakeEventQueue(),
    )
    await executor.execute(
        FakeRequestContext(
            task_id="task-1",
            context_id="ctx-1",
            metadata={"iac_code": {"llm_headers": {"Authorization": "Bearer duplicate"}}},
        ),
        FakeEventQueue(),
    )

    assert answer_count == 2
    assert await store.resolve_context_llm_headers("ctx-1", None) == {"Authorization": "Bearer first"}


@pytest.mark.asyncio
async def test_rejected_sideband_permission_does_not_replace_context_llm_headers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    await store.resolve_context_llm_headers("ctx-1", {"Authorization": "Bearer accepted"})
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="input-1",
        tool_use_id="tool-1",
        decision="allow_once",
    )

    async def is_sideband_response(_response):
        return True

    async def answer(_response, *, aliyun_credential=None, before_delivery=None):
        assert before_delivery is not None
        raise InvalidParamsError("permission_resume_invalid: pending permission is not active")

    monkeypatch.setattr(executor._permission_input_registry, "is_sideband_response", is_sideband_response)
    monkeypatch.setattr(executor._permission_input_registry, "answer", answer)

    with pytest.raises(InvalidParamsError, match="pending permission is not active"):
        await executor.resolve_sideband_permission(
            response,
            metadata={"iac_code": {"llm_headers": {"Authorization": "Bearer rejected"}}},
        )

    assert await store.resolve_context_llm_headers("ctx-1", None) == {"Authorization": "Bearer accepted"}


@pytest.mark.asyncio
@pytest.mark.parametrize("continued", [False, True])
@pytest.mark.parametrize("failed", [False, True])
async def test_normal_persisted_permission_recovery_publishes_final_and_terminal_state(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    continued: bool,
    failed: bool,
) -> None:
    class RecoveryLoop:
        async def resume_permission_boundary(self, _checkpoint):
            SessionStorage().append(
                str(tmp_path),
                context_record.session_id,
                Message(role="user", content=[ToolResultBlock(tool_use_id="tool-1", content="Cleanup completed.")]),
            )
            if continued:
                yield MessageStartEvent(message_id="prefix")
                yield TextDeltaEvent(text="The stack is gone. ")
                yield MessageEndEvent(stop_reason="max_tokens", usage=Usage())
            yield MessageStartEvent(message_id="final")
            yield TextDeltaEvent(text="Cleanup completed.")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())
            if failed:
                yield ErrorEvent(error="output limit exhausted", is_retryable=False)

    resolved: list[dict] = []

    class CheckpointStore(PermissionWaitCheckpointStore):
        def resolve(self, boundary_id, **kwargs):
            result = super().resolve(boundary_id, **kwargs)
            resolved.append(kwargs)
            return result

    backup_service = SnapshotReadingBackupService()
    task_store = A2ATaskStore(metrics=NoOpA2AMetrics())
    context_record = await task_store.get_or_create_context(
        context_id="ctx-1",
        cwd=str(tmp_path),
        runtime_factory=lambda session_id: FakeRuntime(session_id=session_id),
    )
    SessionStorage().append(
        str(tmp_path),
        context_record.session_id,
        Message(role="user", content="delete the stack"),
    )
    tool = ToolUseBlock(id="tool-1", name="bash", input={"cmd": "pwd"})
    SessionStorage().append(str(tmp_path), context_record.session_id, Message(role="assistant", content=[tool]))
    checkpoint_store = CheckpointStore(str(tmp_path), context_record.session_id)
    checkpoint = checkpoint_store.create(
        build_permission_checkpoint(
            session_id=context_record.session_id,
            task_id="task-1",
            context_id="ctx-1",
            input_id="input-1",
            tool_use_id=tool.id,
            tool_name=tool.name,
            tool_input=tool.input,
            permission_class="normal",
            policy=PermissionWaitPolicy(resident_timeout_seconds=3600),
            continuation_frame={
                "assistantMessageRef": "session.jsonl:1",
                "assistantMessageDigest": canonical_digest([tool.model_dump(mode="json")]),
                "orderedToolUseIds": [tool.id],
                "currentIndex": 0,
                "decisions": [{"toolUseId": tool.id, "state": "pending", "source": None, "deniedResult": None}],
            },
        )
    )
    boundary_id = checkpoint["boundaryId"]
    checkpoint_store.mark_suspended(boundary_id)
    claimed, _ = checkpoint_store.claim_decision(boundary_id, value="allow_once", source="user")
    claim_id = claimed["decision"]["claimId"]
    checkpoint_store.run_claim_audit_once(boundary_id, claim_id=claim_id, audit=lambda _: True)
    checkpoint_store.mark_claim_backed_up(boundary_id, claim_id=claim_id)
    task_record = await task_store.get_or_create_task(task_id="task-1", context_id="ctx-1")
    task_record.state = "input-required"
    task_store.mirror_task(task_record)
    runtime = FakeRuntime(
        agent_loop=RecoveryLoop(),
        session_id=context_record.session_id,
        tool_registry=object(),
        aliyun_services=object(),
    )
    seen_access_key_ids: list[str | None] = []

    class CapturedRosClient:
        def __init__(self, config) -> None:
            self.config = config

    monkeypatch.setattr("iac_code.tools.cloud.aliyun.ros_client.RosClient", CapturedRosClient)

    def register_cloud_tools(_registry, credentials, _services):
        credential = credentials.get_provider("aliyun")
        client = RosClientFactory.create(credential, region_id="cn-beijing")
        seen_access_key_ids.append(client.config.access_key_id)
        assert client.config.security_token == "resume-sts-token"

    monkeypatch.setattr("iac_code.a2a.executor.PermissionWaitCheckpointStore", lambda *_args: checkpoint_store)
    monkeypatch.setattr("iac_code.a2a.executor.create_agent_runtime", lambda _options: runtime)
    monkeypatch.setattr("iac_code.tools.cloud.registry.register_cloud_tools", register_cloud_tools)
    monkeypatch.setattr("iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config", lambda: None)

    executor = IacCodeA2AExecutor(
        task_store=task_store,
        model="qwen3.6-plus",
        backup_service=backup_service,
    )
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="input-1",
        tool_use_id="tool-1",
        decision="allow_once",
    )
    queue = FakeEventQueue()

    assert await executor._resume_persisted_permission(
        FakeRequestContext(
            task_id="task-1",
            context_id="ctx-1",
            metadata={
                "iac_code": {
                    "alibaba_cloud_access_key_id": "resume-sts-id",
                    "alibaba_cloud_access_key_secret": "resume-sts-secret",
                    "alibaba_cloud_security_token": "resume-sts-token",
                    "alibaba_cloud_region_id": "cn-beijing",
                }
            },
        ),
        queue,
        response=response,
    )

    states = [dump(event)["status"]["state"] for event in queue.events if isinstance(event, TaskStatusUpdateEvent)]
    final_events = [
        dump(event)
        for event in queue.events
        if isinstance(event, TaskStatusUpdateEvent)
        and dump(event).get("metadata", {}).get("iac_code", {}).get("assistantFinal", {}).get("complete") is True
    ]
    input_received_indices = [
        index
        for index, event in enumerate(queue.events)
        if isinstance(event, TaskStatusUpdateEvent)
        and dump(event).get("metadata", {}).get("iac_code", {}).get("inputReceived", {}).get("decision") == "allow_once"
    ]
    final_indices = [
        index
        for index, event in enumerate(queue.events)
        if isinstance(event, TaskStatusUpdateEvent)
        and dump(event).get("metadata", {}).get("iac_code", {}).get("assistantFinal", {}).get("complete") is True
    ]
    assert states[-1] == ("TASK_STATE_FAILED" if failed else "TASK_STATE_INPUT_REQUIRED")
    assert len(input_received_indices) == 1
    expected = ("The stack is gone. " if continued else "") + "Cleanup completed."
    if failed:
        assert not final_events
    else:
        assert input_received_indices[0] < final_indices[0]
        assert final_events[0]["status"]["message"]["parts"][0]["text"] == expected
    assert "".join(task_record.output_text) == expected
    assert task_record.state == ("failed" if failed else "input-required")
    assert checkpoint_store.load(boundary_id)["phase"] == "RESOLVED"
    assert len(resolved) == 1
    assert seen_access_key_ids == ["resume-sts-id"]
    reason = BackupReason.TERMINAL if failed else BackupReason.NORMAL_TURN_END
    assert backup_service.calls == [(str(tmp_path), context_record.session_id, reason, failed)]


@pytest.mark.asyncio
async def test_restart_audit_rebuild_failure_precedes_permission_claim_and_backup(monkeypatch, tmp_path) -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    task_record = SimpleNamespace(context_id="ctx-1")
    context_record = SimpleNamespace(cwd=str(tmp_path), session_id="session-1")

    async def get_task_record(_task_id):
        return task_record

    async def get_context_record(_context_id):
        return context_record

    monkeypatch.setattr(store, "get_task_record", get_task_record)
    monkeypatch.setattr(store, "get_context_record", get_context_record)
    checkpoint = {
        "boundaryId": "pwb-boundary1",
        "phase": "SUSPENDED",
        "permissionClass": "normal",
        "decision": {"status": "none", "value": None},
        "principalRef": None,
        "region": None,
    }
    store_calls: list[str] = []

    class CheckpointStore:
        def find(self, **_kwargs):
            return checkpoint

        def reconcile_deadline(self, *_args, **_kwargs):
            store_calls.append("reconcile")
            return checkpoint

        def claim_decision(self, *_args, **_kwargs):
            store_calls.append("claim")
            return checkpoint, True

    monkeypatch.setattr(
        "iac_code.a2a.executor.PermissionWaitCheckpointStore",
        lambda *_args, **_kwargs: CheckpointStore(),
    )
    monkeypatch.setattr(
        "iac_code.a2a.executor.recover_permission_audit_boundary",
        lambda *_args, **_kwargs: RecoveredPermissionAuditBoundary(
            tool_name="write_file",
            tool_input={"path": "template.yml"},
            tool_use_id="tool-1",
            audit_context={"session_id": "session-1", "cwd": str(tmp_path)},
        ),
    )

    async def fail_rebuild(**_kwargs):
        raise ValueError("current tool unavailable")

    monkeypatch.setattr(executor, "_rebuild_normal_permission_audit_event", fail_rebuild)
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="input-1",
        tool_use_id="tool-1",
        decision="allow_once",
    )

    with pytest.raises(InvalidParamsError, match="permission_resume_invalid"):
        await executor._resume_persisted_permission(
            FakeRequestContext(task_id="task-1", context_id="ctx-1"),
            FakeEventQueue(),
            response=response,
        )

    assert store_calls == []


@pytest.mark.asyncio
async def test_restart_identity_validation_uses_resume_request_cloud_credential(monkeypatch, tmp_path) -> None:
    store = A2ATaskStore(metrics=NoOpA2AMetrics())
    executor = IacCodeA2AExecutor(task_store=store, model="qwen3.6-plus")
    task_record = SimpleNamespace(context_id="ctx-1")
    context_record = SimpleNamespace(cwd=str(tmp_path), session_id="session-1")

    async def get_task_record(_task_id):
        return task_record

    async def get_context_record(_context_id):
        return context_record

    monkeypatch.setattr(store, "get_task_record", get_task_record)
    monkeypatch.setattr(store, "get_context_record", get_context_record)
    checkpoint = {
        "boundaryId": "pwb-boundary1",
        "phase": "SUSPENDED",
        "permissionClass": "normal",
        "decision": {"status": "none", "value": None},
        "identitySchemaVersion": 1,
        "principalRef": "client-principal",
        "principalKind": "ram_role",
        "region": "cn-beijing",
    }

    class CheckpointStore:
        def find(self, **_kwargs):
            return checkpoint

        def reconcile_deadline(self, *_args, **_kwargs):
            raise RuntimeError("identity validation completed")

    monkeypatch.setattr(
        "iac_code.a2a.executor.PermissionWaitCheckpointStore",
        lambda *_args, **_kwargs: CheckpointStore(),
    )
    monkeypatch.setattr(
        "iac_code.a2a.executor.recover_permission_audit_boundary",
        lambda *_args, **_kwargs: RecoveredPermissionAuditBoundary(
            tool_name="aliyun_api",
            tool_input={"region_id": "cn-beijing"},
            tool_use_id="tool-1",
            audit_context={"session_id": "session-1", "cwd": str(tmp_path)},
        ),
    )

    async def rebuild(**_kwargs):
        return SimpleNamespace(
            tool_name="aliyun_api",
            tool_input={"region_id": "cn-beijing"},
            permission_result=SimpleNamespace(audit=None),
        )

    seen_access_key_ids: list[str | None] = []

    async def identity(**_kwargs):
        from iac_code.services.providers.aliyun import AliyunCredentials

        credential = AliyunCredentials.load()
        seen_access_key_ids.append(credential.access_key_id if credential is not None else None)
        return PermissionExecutionIdentity("client-principal", "ram_role", "cn-beijing")

    monkeypatch.setattr(executor, "_rebuild_normal_permission_audit_event", rebuild)
    monkeypatch.setattr("iac_code.a2a.executor.resolve_permission_execution_identity", identity)
    monkeypatch.setattr(
        "iac_code.services.providers.aliyun.AliyunCredentials._load_from_iac_code_config",
        lambda: None,
    )
    response = PermissionResponse(
        task_id="task-1",
        context_id="ctx-1",
        request_task_id="task-1",
        input_id="input-1",
        tool_use_id="tool-1",
        decision="allow_once",
    )
    context = FakeRequestContext(
        task_id="task-1",
        context_id="ctx-1",
        metadata={
            "iac_code": {
                "alibaba_cloud_access_key_id": "client-id",
                "alibaba_cloud_access_key_secret": "client-secret",
                "alibaba_cloud_region_id": "cn-beijing",
            }
        },
    )

    with pytest.raises(RuntimeError, match="identity validation completed"):
        await executor._resume_persisted_permission(context, FakeEventQueue(), response=response)

    assert seen_access_key_ids == ["client-id"]
