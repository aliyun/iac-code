from __future__ import annotations

import asyncio
import contextlib
import copy
import inspect
import logging
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import Enum
from functools import partial
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import httpx
import yaml
from a2a.types import Message, Role, TaskState, TaskStatus, TaskStatusUpdateEvent
from a2a.utils.errors import InvalidParamsError
from google.protobuf.json_format import ParseDict

from iac_code.a2a.artifacts import artifact_store_for_session
from iac_code.a2a.backup import SessionBackupHandoffError, backup_session_async, run_sync_fenced
from iac_code.a2a.events import make_text_part, publish_mcp_warnings
from iac_code.a2a.execution_control import (
    current_execution_control,
    current_execution_termination_reason,
    execution_non_advancing_wait,
)
from iac_code.a2a.input_required import PendingPermission, staged_permission_backup_generation
from iac_code.a2a.pipeline_continuation import (
    PipelineContinuationStore,
    PipelineContinuationUnsafeError,
    PipelineModelReleaseProof,
    checkpoint_identity,
)
from iac_code.a2a.pipeline_events import PipelineA2AContext, PipelineEventTranslator
from iac_code.a2a.pipeline_failure_diagnostic import PipelineFailureDiagnostic
from iac_code.a2a.pipeline_flow_monitor import (
    PipelineA2AFlowIdentity,
    PipelineA2AFlowMonitor,
)
from iac_code.a2a.pipeline_journal import A2APipelineJournal
from iac_code.a2a.pipeline_outbound import PipelineA2AOutboundQueue
from iac_code.a2a.pipeline_paths import (
    a2a_pipeline_dir_for_sidecar_dir,
    existing_a2a_pipeline_dir_for_session,
)
from iac_code.a2a.pipeline_snapshot import A2APipelineSnapshotStore, reduce_pipeline_events
from iac_code.a2a.pipeline_stream import (
    BACKUP_COMMITTED_EVENT_TYPE,
    PipelineA2AEventPublisher,
    backup_committed_delivery_envelope,
    committed_backup_publication_envelope,
    pending_backup_publication_envelope,
)
from iac_code.a2a.pipeline_transport_delivery import PipelineTransportDeliveryClosedError
from iac_code.a2a.request_scoped_active_task import (
    DirectPipelineRouteGate,
    PipelineLifecycleEventQueueCarrier,
)
from iac_code.a2a.resource_selector import (
    PendingResourceSelection,
    ResourceSelectionCheckpointStore,
    ResourceSelectionInputRegistry,
)
from iac_code.a2a.resource_selector import (
    checkpoint_record as resource_selection_checkpoint_record,
)
from iac_code.a2a.runtime_overrides import (
    a2a_request_context,
    configure_runtime_model,
    refresh_runtime_cloud_tools,
)
from iac_code.a2a.task_store import _close_runtime
from iac_code.a2a.types import (
    TASK_STATE_CANCELED,
    TASK_STATE_COMPLETED,
    TASK_STATE_FAILED,
    TASK_STATE_INPUT_REQUIRED,
    TASK_STATE_WORKING,
)
from iac_code.i18n import _
from iac_code.pipeline import create_pipeline, discover_pipelines
from iac_code.pipeline.config import get_pipeline_name, is_selling_review_step_enabled
from iac_code.pipeline.engine.cleanup import CleanupLedger
from iac_code.pipeline.engine.events import PipelineEvent, PipelineEventType
from iac_code.pipeline.engine.handoff import build_handoff_summary, terminal_outcome_from_completed_event
from iac_code.pipeline.engine.loader import _resolve_feature_flags, load_pipeline_dir
from iac_code.pipeline.engine.prerequisites import inspect_prerequisites
from iac_code.pipeline.engine.public_errors import public_error
from iac_code.pipeline.engine.session import PipelineSession
from iac_code.pipeline.engine.user_input import (
    PipelineInputAcceptance,
    PipelineUserInput,
    normalize_pipeline_user_input,
)
from iac_code.providers.request_policy import ProviderRequestPolicy
from iac_code.services.agent_factory import AgentFactoryOptions, create_agent_runtime
from iac_code.services.first_token_timing import bind_timing, timed_phase, timing_phase
from iac_code.services.permission_wait import RecoveredPermissionAuditBoundary, canonical_digest
from iac_code.services.pipeline_handoff_context import include_original_user_request, pipeline_handoff_message
from iac_code.services.providers.aliyun import AliyunCredential
from iac_code.services.session_backup import BackupReason, SessionBackupBlocked, SessionBackupService
from iac_code.services.session_backup_state import NORMAL_HANDOFF_PROOF_KEY, BackupPublicationProof
from iac_code.services.session_layout import SessionPaths
from iac_code.services.session_storage import PipelineUserHistoryRecord, SessionStorage
from iac_code.services.wiki_auto_search import current_keyword_preparation, keyword_preparation_scope
from iac_code.types.stream_events import (
    AskUserQuestionEvent,
    CloudResourceSelectionEvent,
    PermissionRequestEvent,
    PermissionWaitSuspended,
    SubPipelineStreamEvent,
    TextDeltaEvent,
)
from iac_code.utils.path_locks import PathLockRegistry
from iac_code.utils.public_errors import sanitize_strict_text

logger = logging.getLogger(__name__)
_CONTEXT_LOCK_ACQUIRE_TIMEOUT_SECONDS = 1
_ERROR_TEXT_MAX_CHARS = 1000
_TERMINAL_SIDECAR_STATUSES = {"completed", "failed", "user_aborted", "discarded", "canceled"}
_TERMINAL_SNAPSHOT_STATUSES = {"completed", "failed", "canceled"}
_TERMINAL_A2A_STATUSES = {"completed", "failed", "canceled"}
_WAITING_A2A_STATUSES = {"waiting_input", "input_required"}
_RUNNING_A2A_STATUSES = {"working"}
_SANDBOX_RELEASE_RECOVERABLE_INPUT_KINDS = frozenset(
    {
        "ask_user_question",
        "candidate_selection",
        "cloud_resource_selection",
        "deployment_confirmation",
        "pipeline_pause_confirmation",
    }
)
_PENDING_BACKUP_VISIBILITY = "pending_backup"
_COMMITTED_BACKUP_VISIBILITY = "committed"
_WAITING_INPUT_CANCEL_LOCKS = PathLockRegistry()
_TERMINAL_PUBLICATION_UNAVAILABLE_KIND = "terminal_publication_unavailable"
_HANDOFF_PUBLICATION_UNAVAILABLE_ACTION = "switch_to_normal_unavailable"
_PREREQUISITE_METADATA_UNSET = object()
RICH_CANDIDATE_PRESENTATION = "rich-v1"
A2A_RICH_CANDIDATE_SURFACE = "a2a_rich"
_TERMINAL_EVENT_BY_SIDECAR_STATUS = {
    "completed": ("pipeline_completed", "completed"),
    "failed": ("pipeline_failed", "failed"),
    "user_aborted": ("pipeline_canceled", "canceled"),
    "discarded": ("pipeline_canceled", "canceled"),
    "canceled": ("pipeline_canceled", "canceled"),
}
_PENDING_QUESTION_NOT_ROUTED = "not_routed"
_PENDING_QUESTION_ANSWERED = "answered"
_PENDING_QUESTION_STALE_FINISHED = "stale_finished"
_ACTIVE_INTERRUPT_TERMINAL_WAIT_TIMEOUT_SECONDS = 30.0


def _new_set_asyncio_event() -> asyncio.Event:
    event = asyncio.Event()
    event.set()
    return event


async def _async_noop() -> None:
    return None


class WaitingInputCancelResult(str, Enum):
    CANCELED = "canceled"
    NOT_OWNER = "not_owner"
    PERSIST_FAILED = "persist_failed"
    BACKUP_BLOCKED = "backup_blocked"
    BACKUP_BLOCKED_PERSIST_FAILED = "backup_blocked_persist_failed"


_CANCEL_WAITING_INPUT_BACKUP_BLOCKED = WaitingInputCancelResult.BACKUP_BLOCKED


def _retry_text() -> str:
    return _("A temporary error occurred. Please retry.")


class RecoverablePipelineInvalidParamsError(InvalidParamsError):
    code = -32602
    jsonrpc_error_data_passthrough = True


class PipelineIdentityMismatchError(InvalidParamsError):
    """The requested pipeline disagrees with the pipeline already persisted for the session."""

    code = -32602
    jsonrpc_error_data_passthrough = True


def _pipeline_identity_mismatch_error(*, requested: str, durable: str) -> PipelineIdentityMismatchError:
    return PipelineIdentityMismatchError(
        _("This session already runs pipeline {durable}; it cannot switch to {requested}.").format(
            durable=durable,
            requested=requested,
        ),
        data={"durablePipelineName": durable, "requestedPipelineName": requested},
    )


def _active_sidecar_mismatch_error(
    *,
    recoverable_task_id: str,
    context_id: str,
    sidecar_status: str,
) -> RecoverablePipelineInvalidParamsError:
    return RecoverablePipelineInvalidParamsError(
        _("Pipeline already running. Resume task {task_id}.").format(task_id=recoverable_task_id),
        data={
            "recoverableTaskId": recoverable_task_id,
            "contextId": context_id,
            "sidecarStatus": sidecar_status,
        },
    )


@dataclass
class A2APipelineRuntime:
    agent_runtime: Any
    pipeline: Any | None = None
    publisher: PipelineA2AEventPublisher | None = None
    outbound: PipelineA2AOutboundQueue | None = None
    outbound_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    current_stream: Any | None = None
    pending_question: "_PendingAskUserQuestion | None" = None
    preparing_question: AskUserQuestionEvent | None = None
    question_answer_in_flight: asyncio.Event = field(default_factory=asyncio.Event)
    question_answer_settled: asyncio.Event = field(default_factory=asyncio.Event)
    pending_resume_envelope: dict[str, Any] | None = None
    pending_resume_input: PipelineUserInput | None = None
    pending_resume_settled: asyncio.Event = field(default_factory=asyncio.Event)
    pending_resume_error: BaseException | None = None
    pending_resume_boundary_in_flight: bool = False
    active_owner_task: asyncio.Task[Any] | None = None
    restart_after_interrupt: bool = False
    pause_after_interrupt: bool = False
    active_interrupt_count: int = 0
    terminal_publication_started: bool = False
    restart_requested: asyncio.Event = field(default_factory=asyncio.Event)
    interrupt_settled: asyncio.Event = field(default_factory=_new_set_asyncio_event)

    def bind_publisher_event_queue(self, event_queue: Any) -> None:
        """Route resumed Pipeline publications through the current SDK lifecycle."""

        if self.publisher is not None:
            self.publisher.event_queue = event_queue


@dataclass(frozen=True)
class _StreamConsumeResult:
    had_events: bool
    restart_requested: bool
    terminal_handoff_unavailable: bool = False
    detached_permission: "_DetachedPipelinePermission | None" = None
    detached_resource_selection: "_DetachedPipelineResourceSelection | None" = None


@dataclass
class _DetachedPipelinePermission:
    """One top-level permission whose continuation will move to a new SSE."""

    stream: Any
    registry: Any
    on_suspend: Callable[[], Awaitable[None]]
    resume_agent_loops: Callable[[], Any] | None = None
    pending: PendingPermission | None = None
    _continuation: Callable[[Any, PendingPermission], Awaitable[None]] | None = None
    _ready: asyncio.Event = field(default_factory=asyncio.Event)
    _close_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _closed: bool = False
    _loops_resumed: bool = False

    def prepare(self, pending: PendingPermission) -> None:
        self.pending = pending
        pending.continuation = self._run
        pending.suspend_callback = self._suspend

    def install(self, continuation: Callable[[Any, PendingPermission], Awaitable[None]]) -> None:
        self._continuation = continuation
        self._ready.set()

    async def close_stream(self) -> None:
        async with self._close_lock:
            if self._closed:
                return
            self._closed = True
            if not self._loops_resumed and callable(self.resume_agent_loops):
                self._loops_resumed = True
                await _maybe_await(self.resume_agent_loops())
            close = getattr(self.stream, "aclose", None)
            if callable(close):
                with contextlib.suppress(RuntimeError):
                    await close()

    async def _run(self, event_queue: Any, pending: PendingPermission) -> None:
        await self._ready.wait()
        continuation = self._continuation
        if continuation is None:
            raise RuntimeError("detached Pipeline permission continuation is unavailable")
        await continuation(event_queue, pending)

    async def _suspend(self) -> None:
        pending = self.pending
        if pending is None:
            return
        pending.continuation = None
        await self.close_stream()
        try:
            await self.on_suspend()
        finally:
            await self.registry.complete(pending)


@dataclass
class _DetachedPipelineResourceSelection:
    """One top-level selector whose continuation moves to the answer request."""

    stream: Any
    pending: PendingResourceSelection
    _continuation: Callable[[Any, PendingResourceSelection], Awaitable[None]] | None = None
    _ready: asyncio.Event = field(default_factory=asyncio.Event)
    _close_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    _closed: bool = False

    def prepare(self) -> None:
        self.pending.continuation = self._run

    def install(self, continuation: Callable[[Any, PendingResourceSelection], Awaitable[None]]) -> None:
        self._continuation = continuation
        self._ready.set()

    async def close_stream(self) -> None:
        async with self._close_lock:
            if self._closed:
                return
            self._closed = True
            close = getattr(self.stream, "aclose", None)
            if callable(close):
                with contextlib.suppress(RuntimeError):
                    await close()

    async def _run(self, event_queue: Any, pending: PendingResourceSelection) -> None:
        await self._ready.wait()
        continuation = self._continuation
        if continuation is None:
            raise RuntimeError("detached Pipeline resource selection continuation is unavailable")
        await continuation(event_queue, pending)


@dataclass(frozen=True)
class _SelectedPipelineStream:
    pipeline: Any
    stream: AsyncIterator[Any]
    accepts_user_input: bool = False


@dataclass(frozen=True)
class _PipelineHistoryInput:
    storage: SessionStorage
    cwd: str
    session_id: str
    record: PipelineUserHistoryRecord

    def persist(self) -> object:
        return self.storage.append_user_input_once(self.cwd, self.session_id, self.record)

    @classmethod
    def from_request(
        cls, context: Any, *, storage: SessionStorage, cwd: str, session_id: str, task_id: str, context_id: str
    ) -> _PipelineHistoryInput | None:
        message = getattr(context, "message", None)
        if not isinstance(message, Message) or message.role != Role.ROLE_USER:
            return None
        texts = [part.text for part in message.parts if part.HasField("text")]
        text = "\n".join(texts)
        if not text.strip() or not message.message_id:
            return None
        if message.context_id and message.context_id != context_id:
            raise ValueError("Pipeline user history context mismatch")
        if message.task_id and message.task_id != task_id:
            raise ValueError("Pipeline user history task mismatch")
        return cls(storage, cwd, session_id, PipelineUserHistoryRecord(message.message_id, context_id, task_id, text))


@dataclass(frozen=True)
class _TaskContextOwner:
    task_id: str
    context_id: str
    sequence: int
    status: str | None = None


@dataclass(frozen=True)
class _PendingAskUserQuestion:
    event: AskUserQuestionEvent
    envelope: dict[str, Any]


@dataclass(frozen=True)
class _NormalHandoffPublication:
    status: str
    data: dict[str, Any]
    summary: str


@dataclass(frozen=True)
class _TerminalHandoffPublishResult:
    attempted: bool
    terminal_available: bool


@dataclass(frozen=True)
class _TerminalStreamPublishResult:
    interrupt_action: str | None = None
    handoff: _TerminalHandoffPublishResult | None = None
    text: str | None = None


@dataclass(frozen=True)
class _TerminalSidecarRecoveryResult:
    published: bool
    available: bool


class _SidecarOwnerUnavailableError(RuntimeError):
    pass


class _SidecarStateTerminalError(RuntimeError):
    def __init__(self, status: str) -> None:
        super().__init__("A2A pipeline sidecar owner is already terminal")
        self.status = status


class _SidecarRestoreFailedError(RuntimeError):
    def __init__(self, status: str, reason: str | None) -> None:
        detail = reason or _("unknown")
        super().__init__(
            _("A2A pipeline sidecar restore failed: status={status}, reason={reason}").format(
                status=status,
                reason=detail,
            )
        )
        self.status = status
        self.reason = reason


async def _stream_with_pending_rollback_cleanup(
    *,
    stream: AsyncIterator[Any],
    pipeline: Any,
    runtime: A2APipelineRuntime,
    cwd: str,
    session_id: str,
) -> AsyncIterator[Any]:
    """Run opt-in durable rollback cleanup before resuming a pipeline stream."""

    feature_enabled = getattr(pipeline, "feature_enabled", None)
    if callable(feature_enabled) and feature_enabled("a2a_cleanup_before_pipeline_resume"):
        ledger_factory = getattr(pipeline, "cleanup_ledger", None)
        ledger = ledger_factory() if callable(ledger_factory) else None
        if isinstance(ledger, CleanupLedger) and not ledger.load_failed() and ledger.pending_resources():
            # Imported lazily to reuse the normal-chat cleanup implementation without introducing
            # an import cycle between the A2A executor and its pipeline adapter.
            from iac_code.a2a.executor import _ensure_cleanup_prompt_in_session, _observe_cleanup_stream

            agent_runtime = runtime.agent_runtime
            agent_loop = getattr(agent_runtime, "agent_loop", None)
            continue_streaming = getattr(agent_loop, "continue_streaming", None)
            if callable(continue_streaming):
                _ensure_cleanup_prompt_in_session(
                    cwd=cwd,
                    session_id=session_id,
                    ledger=ledger,
                    runtime=agent_runtime,
                )
                async for event in _observe_cleanup_stream(
                    continue_streaming(),
                    ledger,
                    publisher=runtime.publisher,
                ):
                    yield event
            if ledger.pending_resources():
                return
    try:
        async for event in stream:
            yield event
    finally:
        await _close_stream_safely(stream)


class _PipelineBackupBlockedTransitionError(Exception):
    pass


class IacCodeA2APipelineExecutor:
    def __init__(
        self,
        *,
        task_store: Any,
        model: str,
        metrics: Any,
        artifact_store: Any | None,
        push_notifier: Any | None,
        permission_resolver: Any | None,
        permission_input_registry: Any | None = None,
        resource_selection_registry: ResourceSelectionInputRegistry | None = None,
        auto_approve_permissions: bool,
        thinking_exposure_types: Any,
        user_id: str | None = None,
        aliyun_credential: AliyunCredential | None = None,
        preferred_language: str | None = None,
        model_from_metadata: bool = False,
        metadata_api_key: str | None = None,
        request_policy_override: ProviderRequestPolicy | None = None,
        provider_key_override: str | None = None,
        provider_api_key_override: str | None = None,
        provider_base_url_override: str | None = None,
        provider_config_frozen: bool = False,
        provider_config_override: dict[str, Any] | None = None,
        effort_override: str | None = None,
        candidate_presentation: str | None = None,
        backup_service: Any | None = None,
        aliyun_delegated_executor_factory: Any | None = None,
        pipeline_name: str | None = None,
        context_ready_callback: Callable[[], Awaitable[None]] | None = None,
        resource_selector_enabled: bool = False,
    ) -> None:
        self._task_store = task_store
        self._model = model
        self._metrics = metrics
        self._artifact_store = artifact_store
        self._push_notifier = push_notifier
        self._permission_resolver = permission_resolver
        self._permission_input_registry = permission_input_registry
        self._resource_selection_registry = resource_selection_registry
        self._auto_approve_permissions = auto_approve_permissions
        self._thinking_exposure_types = thinking_exposure_types
        self._user_id = user_id
        self._aliyun_credential = aliyun_credential
        self._preferred_language = preferred_language
        self._model_from_metadata = model_from_metadata
        self._metadata_api_key = metadata_api_key
        self._request_policy_override = request_policy_override
        self._provider_key_override = provider_key_override
        self._provider_api_key_override = provider_api_key_override
        self._provider_base_url_override = provider_base_url_override
        self._provider_config_frozen = provider_config_frozen
        self._provider_config_override = provider_config_override
        self._effort_override = effort_override
        self._candidate_presentation = candidate_presentation
        self._backup_service = backup_service or SessionBackupService()
        self._aliyun_delegated_executor_factory = aliyun_delegated_executor_factory
        self._pipeline_name_override = pipeline_name or None
        self._context_ready_callback = context_ready_callback
        self._resource_selector_enabled = resource_selector_enabled

    def _resolve_pipeline_name(self) -> str:
        """Pipeline this executor must run.

        Surfaces that let the user pick a pipeline per session (Web/Desktop mode
        selector) pass it explicitly; everything else keeps the process-wide
        ``IAC_CODE_PIPELINE_NAME``/``selling`` default.
        """
        return self._pipeline_name_override or get_pipeline_name()

    def _resolve_request_pipeline_name(
        self,
        *,
        cwd: str,
        session_id: str,
        session_storage: SessionStorage,
    ) -> str:
        """Pipeline for this request, cross-checked against the persisted session identity.

        Pipeline identity is session level and immutable. The caller (POP →
        ros-ai-agent) already enforces that, so a disagreement here means the
        remote state and the sandbox state drifted apart — typically after a
        backup restore. Reject it before any prerequisite/feature-flag pre-read
        or runner create/restore so no snapshot is touched and no frozen
        prerequisite of the other pipeline is consumed.
        """
        durable = self._peek_durable_pipeline_name(
            cwd=cwd,
            session_id=session_id,
            session_storage=session_storage,
        )
        requested = self._pipeline_name_override
        if requested and durable and requested != durable:
            raise _pipeline_identity_mismatch_error(requested=requested, durable=durable)
        if requested:
            return requested
        if durable:
            return durable
        return get_pipeline_name()

    def _peek_durable_pipeline_name(
        self,
        *,
        cwd: str,
        session_id: str,
        session_storage: SessionStorage,
    ) -> str | None:
        """Pipeline name already persisted for this session, if any.

        The engine sidecar is authoritative because it is what a resume replays;
        the A2A snapshot is the fallback for sessions whose sidecar is gone.
        """
        try:
            meta_path = Path(session_storage.session_dir(cwd, session_id)) / "pipeline" / "meta.yaml"
            if meta_path.exists():
                raw = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
                if isinstance(raw, dict):
                    name = raw.get("pipeline_name")
                    if isinstance(name, str) and name.strip():
                        return name.strip()
        except Exception:
            logger.debug("Failed to peek pipeline sidecar identity", exc_info=True)
        try:
            pipeline_dir = existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
            snapshot = A2APipelineSnapshotStore(pipeline_dir).load()
        except Exception:
            logger.debug("Failed to peek A2A snapshot pipeline identity", exc_info=True)
            return None
        if isinstance(snapshot, dict):
            name = snapshot.get("pipelineName")
            if isinstance(name, str) and name.strip():
                return name.strip()
        return None

    @timed_phase("permission_audit_rebuild")
    async def rebuild_permission_audit_event(
        self,
        *,
        cwd: str,
        session_id: str,
        checkpoint: dict[str, Any],
        recovered: RecoveredPermissionAuditBoundary,
    ) -> PermissionRequestEvent:
        """Use the exact restored Pipeline step runtime for restart audit data."""

        session_storage = SessionStorage()
        restore_session = getattr(self._backup_service, "restore_session", None)
        if restore_session is None:
            SessionBackupService(session_storage=session_storage).restore_session(cwd, session_id)
        else:
            restore_session(cwd, session_id)
        pipeline_name = self._resolve_request_pipeline_name(
            cwd=cwd,
            session_id=session_id,
            session_storage=session_storage,
        )
        runtime = create_agent_runtime(
            AgentFactoryOptions(
                model=self._model,
                session_id=session_id,
                cwd=cwd,
                provider_key_override=self._provider_key_override,
                provider_api_key_override=self._provider_api_key_override,
                provider_base_url_override=self._provider_base_url_override,
                provider_config_frozen=self._provider_config_frozen,
                provider_config_override=self._provider_config_override,
                effort_override=self._effort_override,
                source="a2a-pipeline",
                resource_selector_enabled=self._resource_selector_enabled,
            )
        )
        try:
            with self._request_context(session_id=session_id):
                self._configure_agent_runtime_for_request(runtime)
                pipeline = self._create_pipeline(
                    session_id=session_id,
                    cwd=cwd,
                    runtime=runtime,
                    session_storage=session_storage,
                    pipeline_name=pipeline_name,
                )
                rebuild = getattr(pipeline, "rebuild_permission_audit_event", None)
                if not callable(rebuild):
                    raise ValueError("permission_resume_invalid: Pipeline cannot rebuild permission audit")
                return await rebuild(checkpoint, recovered)
        finally:
            await _close_runtime(runtime)

    @keyword_preparation_scope
    async def execute(
        self,
        *,
        context: Any,
        event_queue: Any,
        task: Any,
        task_id: str,
        context_id: str,
        cwd: str,
        pipeline_input: PipelineUserInput | str | None = None,
        prompt: str | None = None,
        active_followup_only: bool = False,
        direct_route_gate: DirectPipelineRouteGate | None = None,
        permission_checkpoint: dict[str, Any] | None = None,
        resource_selection_checkpoint: dict[str, Any] | None = None,
    ) -> bool | None:
        if pipeline_input is None:
            pipeline_input = prompt or ""
        pipeline_input = normalize_pipeline_user_input(pipeline_input)
        prompt = pipeline_input.display_text
        session_storage = SessionStorage()
        early = current_keyword_preparation()
        configured_provider: Any = None
        provider_configuration: Any = None
        prepared_runtime: Any = None

        def runtime_factory(session_id: str) -> Any:
            bind_timing(context_id=context_id, task_id=task_id, iac_code_session_id=session_id)
            restore_session = getattr(self._backup_service, "restore_session", None)
            if restore_session is None:
                SessionBackupService(session_storage=session_storage).restore_session(cwd, session_id)
            else:
                restore_session(cwd, session_id)
            from iac_code.services.wiki_auto_search import enabled, input_text

            eligible = (
                early is not None
                and enabled()
                and not active_followup_only
                and permission_checkpoint is None
                and resource_selection_checkpoint is None
                and bool(prompt)
                and input_text(pipeline_input.content) == prompt
                and not pipeline_input.has_images
                and not session_storage.load(cwd, session_id)
                and not (session_storage.session_dir(cwd, session_id) / "pipeline" / "meta.yaml").exists()
                and _pipeline_starts_with_wiki(
                    self._resolve_request_pipeline_name(
                        cwd=cwd,
                        session_id=session_id,
                        session_storage=session_storage,
                    )
                )
            )

            def provider_ready(manager: Any) -> None:
                nonlocal configured_provider, provider_configuration
                from iac_code.providers.manager import ProviderManager

                if not isinstance(manager, ProviderManager) or early is None:
                    return
                configured = SimpleNamespace(provider_manager=manager)
                self._configure_provider_for_request(configured)
                configured_provider, provider_configuration = manager, configured

                def record_usage(usage: Any, attribution: Any) -> None:
                    if prepared_runtime is not None:
                        prepared_runtime.agent_loop._record_session_usage(usage, attribution)
                    elif attribution is not None:
                        from iac_code.services.session_usage import SessionUsageStore

                        SessionUsageStore().append(
                            cwd,
                            session_id,
                            usage,
                            provider=attribution.logical_provider_key,
                            model=attribution.actual_model,
                        )

                from iac_code.a2a.runtime_overrides import resolve_a2a_llm_headers

                metadata = getattr(context, "metadata", None) or getattr(
                    getattr(context, "message", None), "metadata", None
                )
                early.start_from_thread(manager, prompt, record_usage, headers=resolve_a2a_llm_headers(metadata) or {})

            return create_agent_runtime(
                AgentFactoryOptions(
                    model=self._model,
                    session_id=session_id,
                    cwd=cwd,
                    provider_key_override=self._provider_key_override,
                    provider_api_key_override=self._provider_api_key_override,
                    provider_base_url_override=self._provider_base_url_override,
                    provider_config_frozen=self._provider_config_frozen,
                    provider_config_override=self._provider_config_override,
                    effort_override=self._effort_override,
                    source="a2a-pipeline",
                    resource_selector_enabled=self._resource_selector_enabled,
                    provider_ready=provider_ready if eligible else None,
                )
            )

        try:
            with self._request_context():
                ctx = await self._task_store.get_or_create_context(
                    context_id=context_id,
                    cwd=cwd,
                    runtime_factory=runtime_factory,
                )
                if self._context_ready_callback is not None:
                    await self._context_ready_callback()
                control = current_execution_control()
                if control is not None:
                    control.bind_session(ctx.session_id)
                if permission_checkpoint is None and resource_selection_checkpoint is None:
                    history = _PipelineHistoryInput.from_request(
                        context,
                        storage=session_storage,
                        cwd=cwd,
                        session_id=ctx.session_id,
                        task_id=task_id,
                        context_id=context_id,
                    )
                    if history is not None:
                        pipeline_input = replace(pipeline_input, acceptance=PipelineInputAcceptance(history.persist))
        except asyncio.CancelledError:
            if early is not None:
                await early.aclose()
            # Context creation drains and closes an unfinished runtime before
            # cancellation reaches here, even if no Pipeline exists yet.
            control = current_execution_control()
            current_task = asyncio.current_task()
            logger.warning(
                "A2A Pipeline runtime setup canceled task_id=%s context_id=%s "
                "asyncio_task=%s cancelling=%s control_execution_id=%s control_phase=%s "
                "control_reason=%s",
                sanitize_strict_text(task_id),
                sanitize_strict_text(context_id),
                sanitize_strict_text(current_task.get_name() if current_task is not None else "none"),
                getattr(current_task, "cancelling", lambda: 0)() if current_task is not None else 0,
                sanitize_strict_text(control.execution_id if control is not None else "none"),
                sanitize_strict_text(control.phase if control is not None else "none"),
                sanitize_strict_text(control.termination_reason if control is not None else "none"),
            )
            task.active_task = None
            task.state = TASK_STATE_CANCELED
            self._task_store.mirror_task(task)
            with contextlib.suppress(Exception):
                await self._publish_status(
                    event_queue,
                    task_id=task_id,
                    context_id=context_id,
                    state=TaskState.TASK_STATE_CANCELED,
                    text=_("Task canceled."),
                )
                await self._notify_terminal_task(task_id=task_id, context_id=context_id, state=task.state)
            self._metrics.record_task_canceled()
            if current_execution_termination_reason() is not None:
                # The SDK must enqueue request completion after the canceled
                # status; propagating cancellation can strand its subscriber.
                return
            raise
        except Exception as exc:
            if early is not None:
                await early.aclose()
            await self._publish_exception_status(
                event_queue,
                task=task,
                task_id=task_id,
                context_id=context_id,
                exc=exc,
            )
            return

        if ctx.lock is None:
            ctx.lock = asyncio.Lock()

        # Resolve identity before any branch that can touch the running pipeline: a follow-up routed into an
        # active task would otherwise inject this request's guidance into a pipeline whose durable identity
        # disagrees with it. Read-only, so it is safe here; the create/restore path below reuses the result.
        with self._request_context(session_id=ctx.session_id):
            request_pipeline_name = self._resolve_request_pipeline_name(
                cwd=cwd,
                session_id=ctx.session_id,
                session_storage=session_storage,
            )

        if ctx.active_task_id is not None:
            self._clear_stale_recoverable_active_task(
                task=task,
                ctx=ctx,
                task_id=task_id,
                context_id=context_id,
                cwd=cwd,
            )
            if ctx.active_task_id is not None:
                preserve_active_task = _is_active_task_record(task, ctx.active_task_id)
                if _is_active_task_request(task, task_id, ctx.active_task_id):
                    with self._request_context(session_id=ctx.session_id):
                        self._configure_runtime_for_request(ctx.runtime)
                        routed = await self._route_active_pipeline_interrupt(
                            event_queue,
                            task=task,
                            ctx=ctx,
                            task_id=task_id,
                            context_id=context_id,
                            cwd=cwd,
                            pipeline_input=pipeline_input,
                            preserve_task_record=preserve_active_task,
                            direct_route_gate=direct_route_gate,
                            bind_publisher_event_queue=PipelineLifecycleEventQueueCarrier.read(context),
                        )
                    if routed:
                        return True
                if active_followup_only:
                    await self._fail_already_active(
                        event_queue,
                        task=task,
                        task_id=task_id,
                        context_id=context_id,
                        preserve_task_record=preserve_active_task,
                    )
                    return True
                await self._fail_already_active(
                    event_queue,
                    task=task,
                    task_id=task_id,
                    context_id=context_id,
                    preserve_task_record=preserve_active_task,
                )
                return

        if active_followup_only:
            return False

        lock = ctx.lock
        try:
            with timing_phase("session_lock_wait"):
                await asyncio.wait_for(lock.acquire(), timeout=_CONTEXT_LOCK_ACQUIRE_TIMEOUT_SECONDS)
        except TimeoutError:
            if direct_route_gate is not None:
                direct_route_gate.require_recovery()
            await self._fail_already_active(event_queue, task=task, task_id=task_id, context_id=context_id)
            return

        preparation = contextlib.AsyncExitStack()
        if early is not None:
            preparation.push_async_callback(early.aclose)
        try:
            if direct_route_gate is not None:
                # The SDK lifecycle can outlive the Pipeline's internal owner at
                # an input boundary.  Fence the new continuation before it
                # publishes into that still-active lifecycle.
                await direct_route_gate.activate(event_queue)
            elif (
                task.state == TASK_STATE_INPUT_REQUIRED
                and PipelineLifecycleEventQueueCarrier.read(context)
                and not PipelineLifecycleEventQueueCarrier.is_bound(context)
            ):
                # A recovered SDK lifecycle reuses the existing Task projection,
                # so the SDK does not emit another initial Task.  Publish a
                # request-scoped frame before restoring the finite sidecar stream;
                # otherwise a cold resume that has no public Pipeline event can
                # complete as a successful but empty response.
                await self._publish_status(
                    event_queue,
                    task_id=task_id,
                    context_id=context_id,
                    state=TaskState.TASK_STATE_WORKING,
                )
            owner_task = asyncio.current_task()
            task_persistence_started = False

            pipeline = None
            publisher: PipelineA2AEventPublisher | None = None
            pipeline_runtime: A2APipelineRuntime | None = None
            try:
                with self._request_context(session_id=ctx.session_id):
                    pipeline_runtime = self._pipeline_runtime_from_context(
                        ctx.runtime,
                        session_id=ctx.session_id,
                        cwd=cwd,
                    )
                    agent_runtime = pipeline_runtime.agent_runtime
                    await publish_mcp_warnings(
                        event_queue,
                        task_id=task_id,
                        context_id=context_id,
                        runtime=agent_runtime,
                        iac_code_session_id=ctx.session_id,
                    )
                    prepared_runtime = agent_runtime
                    manager = getattr(agent_runtime, "provider_manager", None)
                    if manager is configured_provider and provider_configuration is not None:
                        for name, value in vars(provider_configuration).items():
                            if name.startswith("_iac_code_a2a_"):
                                setattr(agent_runtime, name, value)
                        self._refresh_tools_for_request(agent_runtime)
                    else:
                        self._configure_agent_runtime_for_request(agent_runtime)
                    from iac_code.providers.manager import ProviderManager
                    from iac_code.services.wiki_auto_search import enabled, input_text, prefetch_wiki_keywords

                    manager = getattr(agent_runtime, "provider_manager", None)
                    prefetch_text = input_text(pipeline_input.content)
                    early_started = early is not None and early.has_manager(manager)
                    wiki_prefetch_started = early_started or (
                        enabled()
                        and isinstance(manager, ProviderManager)
                        and _pipeline_starts_with_wiki(request_pipeline_name)
                        and pipeline_runtime.pipeline is None
                        and permission_checkpoint is None
                        and resource_selection_checkpoint is None
                        and bool(prompt)
                        and prefetch_text == prompt
                        and not pipeline_input.has_images
                        and not session_storage.load(cwd, ctx.session_id)
                    )
                    if wiki_prefetch_started and not early_started:
                        await preparation.enter_async_context(
                            prefetch_wiki_keywords(
                                manager,
                                prefetch_text,
                                agent_runtime.agent_loop._record_session_usage,
                            )
                        )
                    if os.environ.get("IAC_CODE_DESKTOP_RUNTIME") == "1":
                        prerequisite_metadata = await asyncio.to_thread(
                            self._inspect_pipeline_prerequisite_metadata,
                            pipeline_name=request_pipeline_name,
                            cwd=cwd,
                            session_id=ctx.session_id,
                            session_storage=session_storage,
                            resume_from_sidecar=True,
                        )
                        pipeline = self._create_pipeline(
                            session_id=ctx.session_id,
                            cwd=cwd,
                            runtime=agent_runtime,
                            session_storage=session_storage,
                            prerequisite_metadata=prerequisite_metadata,
                            pipeline_name=request_pipeline_name,
                        )
                    else:
                        create_kwargs: dict[str, Any] = dict(
                            session_id=ctx.session_id,
                            cwd=cwd,
                            runtime=agent_runtime,
                            session_storage=session_storage,
                            pipeline_name=request_pipeline_name,
                        )
                        if wiki_prefetch_started:
                            # Let inference progress during local preparation, and
                            # drain the worker before allowing cancellation/recovery.
                            pipeline = await run_sync_fenced(self._create_pipeline, **create_kwargs)
                        else:
                            pipeline = self._create_pipeline(**create_kwargs)
                    self._set_pipeline_telemetry_correlation(pipeline, task_id=task_id, context_id=context_id)
                    publisher = self._publisher(
                        event_queue=event_queue,
                        pipeline=pipeline,
                        task_id=task_id,
                        context_id=context_id,
                        session_id=ctx.session_id,
                        cwd=cwd,
                    )
                    self._install_backup_hook(
                        publisher,
                        pipeline=pipeline,
                        cwd=cwd,
                        session_id=ctx.session_id,
                        task=task,
                        ctx=ctx,
                    )
                    if permission_checkpoint is not None:
                        await self._publish_recovered_permission_resolution(publisher, permission_checkpoint)
                    if resource_selection_checkpoint is not None:
                        await self._publish_recovered_resource_selection(
                            publisher,
                            resource_selection_checkpoint,
                        )
                    pipeline_runtime = A2APipelineRuntime(
                        agent_runtime=agent_runtime,
                        pipeline=pipeline,
                        publisher=publisher,
                    )
                    ctx.runtime = pipeline_runtime
                    self._task_store.mirror_context(ctx)

                    def create_fresh_pipeline(prerequisite_metadata: object = _PREREQUISITE_METADATA_UNSET) -> Any:
                        fresh_pipeline = self._create_pipeline(
                            session_id=ctx.session_id,
                            cwd=cwd,
                            runtime=agent_runtime,
                            session_storage=session_storage,
                            resume_from_sidecar=False,
                            prerequisite_metadata=prerequisite_metadata,
                            pipeline_name=request_pipeline_name,
                        )
                        self._set_pipeline_telemetry_correlation(
                            fresh_pipeline,
                            task_id=task_id,
                            context_id=context_id,
                        )
                        return fresh_pipeline

                    if os.environ.get("IAC_CODE_DESKTOP_RUNTIME") == "1":

                        async def fresh_pipeline_factory() -> Any:
                            prerequisite_metadata = await asyncio.to_thread(
                                self._inspect_pipeline_prerequisite_metadata,
                                pipeline_name=request_pipeline_name,
                                cwd=cwd,
                                session_id=ctx.session_id,
                                session_storage=session_storage,
                                resume_from_sidecar=False,
                            )
                            return create_fresh_pipeline(prerequisite_metadata)

                    else:
                        fresh_pipeline_factory = create_fresh_pipeline

                    if resource_selection_checkpoint is not None:
                        resume_resource_selection = getattr(pipeline, "resume_resource_selection_boundary", None)
                        if not callable(resume_resource_selection):
                            raise RuntimeError(
                                "resource_selection_resume_invalid: Pipeline cannot resume resource selection"
                            )
                        selected = _SelectedPipelineStream(
                            pipeline=pipeline,
                            stream=resume_resource_selection(resource_selection_checkpoint),
                        )
                    elif permission_checkpoint is not None:
                        resume_permission = getattr(pipeline, "resume_permission_boundary", None)
                        if not callable(resume_permission):
                            raise RuntimeError("permission_resume_invalid: Pipeline cannot resume permissions")
                        selected = _SelectedPipelineStream(
                            pipeline=pipeline,
                            stream=resume_permission(permission_checkpoint),
                        )
                    else:
                        selected = await self._select_stream(
                            pipeline,
                            prompt,
                            pipeline_input=pipeline_input,
                            publisher=publisher,
                            task_id=task_id,
                            context_id=context_id,
                            fresh_pipeline_factory=fresh_pipeline_factory,
                        )
                if selected.pipeline is not pipeline:
                    pipeline = selected.pipeline
                    publisher = self._publisher(
                        event_queue=event_queue,
                        pipeline=pipeline,
                        task_id=task_id,
                        context_id=context_id,
                        session_id=ctx.session_id,
                        cwd=cwd,
                    )
                    pipeline_runtime.pipeline = pipeline
                    pipeline_runtime.publisher = publisher
                    self._task_store.mirror_context(ctx)
                continuation_store = None
                continuation_intent = None
                continuation_path = publisher.journal.pipeline_dir / "continuation-intent.json"
                if continuation_path.is_file():
                    continuation_store = PipelineContinuationStore(
                        publisher.journal.pipeline_dir,
                        session_dir=publisher.journal.pipeline_dir.parent.parent,
                    )
                    continuation_intent = continuation_store.load(context_id=context_id)
                    if continuation_intent is not None and continuation_intent.successor_task_id != task_id:
                        continuation_store = None
                        continuation_intent = None
                    if (
                        continuation_intent is not None
                        and continuation_intent.successor_task_id == task_id
                        and continuation_intent.phase in {"claimed", "waiting_input"}
                    ):
                        assert continuation_store is not None
                        if continuation_intent.claim_id is None:
                            raise PipelineContinuationUnsafeError("successor claim ownership is unavailable")
                        continuation_intent = continuation_store.begin_execution(
                            successor_task_id=task_id,
                            claim_id=continuation_intent.claim_id,
                            expected_fence=continuation_intent.fence,
                        )
                if selected.accepts_user_input and pipeline_input.acceptance is not None:
                    pipeline_input.acceptance.accept()
                stream = _stream_with_pending_rollback_cleanup(
                    stream=selected.stream,
                    pipeline=pipeline,
                    runtime=pipeline_runtime,
                    cwd=cwd,
                    session_id=ctx.session_id,
                )
                ctx.active_task_id = task.task_id
                task.active_task = owner_task
                pipeline_runtime.active_owner_task = owner_task
                task.state = TASK_STATE_WORKING
                task_persistence_started = True
                self._task_store.mirror_task(task)
                self._task_store.mirror_context(ctx)
                stream_had_events = False
                terminal_handoff_unavailable = False
                detached_permission: _DetachedPipelinePermission | None = None
                detached_resource_selection: _DetachedPipelineResourceSelection | None = None

                async def release_detached_runtime() -> None:
                    control = current_execution_control()
                    if control is not None:
                        self._prepare_suspended_permission_runtime_close(context_id)
                        await control.confirm_permission_runtime_closed()
                    else:
                        await self._task_store.discard_context_runtime(context_id)

                with self._request_context(session_id=ctx.session_id):
                    while True:
                        stream_result = await self._consume_stream_until_restart(
                            stream=stream,
                            runtime=pipeline_runtime,
                            publisher=publisher,
                            task=task,
                            on_detached_permission_suspend=release_detached_runtime,
                        )
                        stream_had_events = stream_had_events or stream_result.had_events
                        terminal_handoff_unavailable = (
                            terminal_handoff_unavailable or stream_result.terminal_handoff_unavailable
                        )

                        if stream_result.detached_permission is not None:
                            detached_permission = stream_result.detached_permission
                            break
                        if stream_result.detached_resource_selection is not None:
                            detached_resource_selection = stream_result.detached_resource_selection
                            break

                        if not stream_result.restart_requested:
                            break

                        stream = _stream_with_pending_rollback_cleanup(
                            stream=self._continue_after_interrupt_stream(pipeline, pipeline_input, pipeline_runtime),
                            pipeline=pipeline,
                            runtime=pipeline_runtime,
                            cwd=cwd,
                            session_id=ctx.session_id,
                        )

                if resource_selection_checkpoint is not None:
                    recovered_input_id = resource_selection_checkpoint.get("inputId")
                    if isinstance(recovered_input_id, str):
                        ResourceSelectionCheckpointStore(cwd, ctx.session_id).resolve(recovered_input_id)

                if detached_permission is not None:
                    pending = detached_permission.pending
                    permission_input_registry = self._permission_input_registry
                    if pending is None or permission_input_registry is None:
                        raise RuntimeError("detached Pipeline permission is unavailable")

                    async def resume_detached_pipeline(target_queue: Any, resumed: PendingPermission) -> None:
                        store = resumed.checkpoint_store
                        boundary_id = resumed.boundary_id
                        if store is None or boundary_id is None:
                            raise RuntimeError("permission checkpoint is unavailable")
                        await detached_permission.close_stream()
                        record = store.load(boundary_id)
                        if record is None:
                            raise RuntimeError("permission checkpoint is unavailable")
                        try:
                            await self.execute(
                                context=context,
                                event_queue=target_queue,
                                task=task,
                                task_id=task_id,
                                context_id=context_id,
                                cwd=cwd,
                                pipeline_input="",
                                permission_checkpoint=record,
                            )
                            persisted = SessionStorage().load(cwd, ctx.session_id)
                            digest = canonical_digest(persisted[-1].to_dict()) if persisted else ""
                            decision = record.get("decision")
                            value = decision.get("value") if isinstance(decision, dict) else None
                            store.resolve(
                                boundary_id,
                                result_digest=digest,
                                ack={"decision": value, "accepted": True},
                            )
                        finally:
                            await permission_input_registry.complete(resumed)

                    detached_permission.install(resume_detached_pipeline)
                    task.state = TASK_STATE_INPUT_REQUIRED
                    if continuation_store is not None and continuation_intent is not None:
                        continuation_intent = continuation_store.pause_for_input(
                            successor_task_id=task_id,
                            expected_fence=continuation_intent.fence,
                        )
                    ctx.active_task_id = None
                    task.touch()
                    ctx.touch()
                    self._task_store.mirror_task(task)
                    self._task_store.mirror_context(ctx)
                    await self._notify_terminal_task(
                        task_id=task.task_id,
                        context_id=task.context_id,
                        state=task.state,
                    )
                    return

                if detached_resource_selection is not None:
                    resource_registry = self._resource_selection_registry
                    if resource_registry is None:
                        raise RuntimeError("detached Pipeline resource selection registry is unavailable")

                    async def resume_detached_resource_selection(
                        target_queue: Any,
                        resumed: PendingResourceSelection,
                    ) -> None:
                        await detached_resource_selection.close_stream()
                        record = resumed.store.load(resumed.event.input_id)
                        if record is None:
                            raise RuntimeError("resource selection checkpoint is unavailable")
                        try:
                            await self.execute(
                                context=context,
                                event_queue=target_queue,
                                task=task,
                                task_id=task_id,
                                context_id=context_id,
                                cwd=cwd,
                                pipeline_input="",
                                resource_selection_checkpoint=record,
                            )
                            resumed.store.resolve(resumed.event.input_id)
                        finally:
                            await resource_registry.complete(resumed)

                    detached_resource_selection.install(resume_detached_resource_selection)
                    task.state = TASK_STATE_INPUT_REQUIRED
                    if continuation_store is not None and continuation_intent is not None:
                        continuation_intent = continuation_store.pause_for_input(
                            successor_task_id=task_id,
                            expected_fence=continuation_intent.fence,
                        )
                    ctx.active_task_id = None
                    task.touch()
                    ctx.touch()
                    self._task_store.mirror_task(task)
                    self._task_store.mirror_context(ctx)
                    await self._notify_terminal_task(
                        task_id=task.task_id,
                        context_id=task.context_id,
                        state=task.state,
                    )
                    return

                terminal_status_published = False
                terminal_sidecar = _is_terminal_sidecar_status(getattr(pipeline, "sidecar_status", None))
                terminal_sidecar_recovery_allowed = not terminal_handoff_unavailable
                if terminal_sidecar and terminal_sidecar_recovery_allowed and publisher is not None:
                    terminal_status_published = await self._run_terminal_sidecar_recovery_publication(
                        pipeline_runtime,
                        publisher,
                        pipeline,
                        task_id=task_id,
                        context_id=context_id,
                    )
                committed_terminal_status = (
                    _committed_terminal_status_for_task_context(
                        publisher,
                        task_id=task_id,
                        context_id=context_id,
                    )
                    if terminal_sidecar and terminal_sidecar_recovery_allowed and publisher is not None
                    else None
                )
                sidecar_terminal_status = _terminal_status_from_sidecar(getattr(pipeline, "sidecar_status", None))
                terminal_snapshot_available = terminal_status_published or committed_terminal_status is not None
                sidecar_terminal_fallback_available = terminal_status_published or (
                    committed_terminal_status is not None and committed_terminal_status == sidecar_terminal_status
                )

                snapshot = publisher.snapshot_store.load() or {}
                task.state = _task_state_from_pipeline(
                    pipeline,
                    snapshot,
                    allow_terminal_snapshot=not terminal_sidecar or terminal_snapshot_available,
                    allow_sidecar_terminal_fallback=sidecar_terminal_fallback_available,
                )
                if (
                    task.state == TASK_STATE_INPUT_REQUIRED
                    and continuation_store is not None
                    and continuation_intent is not None
                ):
                    continuation_intent = continuation_store.pause_for_input(
                        successor_task_id=task_id,
                        expected_fence=continuation_intent.fence,
                    )
                if task.state == TASK_STATE_COMPLETED:
                    intent_path = publisher.journal.pipeline_dir / "continuation-intent.json"
                    if intent_path.is_file():
                        continuation_store = PipelineContinuationStore(
                            publisher.journal.pipeline_dir,
                            session_dir=publisher.journal.pipeline_dir.parent.parent,
                        )
                        continuation_intent = continuation_store.load(context_id=context_id)
                        if (
                            continuation_intent is not None
                            and continuation_intent.successor_task_id == task_id
                            and continuation_intent.phase == "running"
                        ):
                            continuation_store.settle(
                                successor_task_id=task_id,
                                expected_fence=continuation_intent.fence,
                            )
                self._task_store.mirror_task(task)
                await self._notify_terminal_task(task_id=task.task_id, context_id=task.context_id, state=task.state)
                self._record_state(task.state)
                # _consume_stream_until_restart has closed/flushed its outbound
                # worker. Complete cancellable observers before the protocol
                # terminal so their failure cannot produce a later business frame.
                if task.state in {TASK_STATE_COMPLETED, TASK_STATE_FAILED, TASK_STATE_CANCELED} or (
                    not stream_had_events and terminal_sidecar and not terminal_status_published
                ):
                    await self._publish_status(
                        event_queue,
                        task_id=task_id,
                        context_id=context_id,
                        state=_a2a_state_from_task_state(task.state),
                    )
            except asyncio.CancelledError:
                await preparation.aclose()
                try:
                    task.state = TASK_STATE_CANCELED
                    control = current_execution_control()
                    execution_termination_reason = current_execution_termination_reason()
                    cancel_source = "execution_control" if execution_termination_reason is not None else "executor"
                    logger.warning(
                        "A2A pipeline execution canceled task_id=%s context_id=%s "
                        "cancel_source=%s execution_id=%s control_phase=%s "
                        "termination_reason=%s",
                        task_id,
                        context_id,
                        cancel_source,
                        getattr(control, "execution_id", None),
                        getattr(control, "phase", None),
                        sanitize_strict_text(execution_termination_reason or ""),
                    )
                    cancel_reason = execution_termination_reason or _("Task canceled.")
                    cancel_data = {"source": cancel_source, "reason": cancel_reason}
                    cancel_handoff_data = {"canceled": True, "reason": _("Task canceled.")}

                    async def publish_cancel_terminal() -> bool:
                        if pipeline is not None:
                            if execution_termination_reason is not None:
                                mark_terminated = getattr(pipeline, "mark_execution_terminated", None)
                                if callable(mark_terminated):
                                    mark_terminated(execution_termination_reason)
                            else:
                                await self._mark_user_aborted(pipeline)
                        if execution_termination_reason is not None:
                            return await self._publish_pipeline_terminal_event(
                                publisher,
                                event_type="pipeline_canceled",
                                status="canceled",
                                data=cancel_data,
                            )
                        cancel_transaction_result = _TerminalHandoffPublishResult(
                            attempted=False,
                            terminal_available=False,
                        )
                        if pipeline is not None and publisher is not None:
                            cancel_transaction_result = await self._publish_manual_terminal_with_normal_handoff(
                                pipeline,
                                publisher,
                                event_type="pipeline_canceled",
                                status="canceled",
                                terminal_data=cancel_data,
                                handoff_data=cancel_handoff_data,
                            )
                        cancel_terminal_available = cancel_transaction_result.terminal_available
                        if not cancel_transaction_result.attempted:
                            cancel_terminal_available = await self._publish_pipeline_terminal_event(
                                publisher,
                                event_type="pipeline_canceled",
                                status="canceled",
                                data=cancel_data,
                            )
                            if cancel_terminal_available and pipeline is not None and publisher is not None:
                                await self._publish_normal_handoff_ready(pipeline, publisher, cancel_handoff_data)
                        return cancel_terminal_available

                    if pipeline_runtime is not None and publisher is not None:
                        cancel_terminal_available = await self._run_external_terminal_publication(
                            pipeline_runtime,
                            publish_cancel_terminal,
                        )
                    else:
                        cancel_terminal_available = await publish_cancel_terminal()
                    if not cancel_terminal_available:
                        task.state = TASK_STATE_INPUT_REQUIRED
                    await self._publish_status(
                        event_queue,
                        task_id=task_id,
                        context_id=context_id,
                        state=_a2a_state_from_task_state(task.state),
                        text=_("Task canceled."),
                    )
                    self._task_store.mirror_task(task)
                    await self._notify_terminal_task(
                        task_id=task.task_id,
                        context_id=task.context_id,
                        state=task.state,
                    )
                    self._record_state(task.state)
                except _PipelineBackupBlockedTransitionError:
                    task_persistence_started = True
                    await self._complete_backup_blocked_transition(task=task, ctx=ctx)
            except _SidecarStateTerminalError as exc:
                task.state = _task_state_from_a2a_status(exc.status)
                self._task_store.mirror_task(task)
                await self._publish_status(
                    event_queue,
                    task_id=task_id,
                    context_id=context_id,
                    state=_a2a_state_from_task_state(task.state),
                )
                await self._notify_terminal_task(task_id=task.task_id, context_id=task.context_id, state=task.state)
                self._record_state(task.state)
            except PipelineIdentityMismatchError:
                # Identity guard: surface InvalidParams to the caller instead of failing the
                # task, so no snapshot/sidecar of either pipeline is touched.
                raise
            except RecoverablePipelineInvalidParamsError:
                raise
            except _PipelineBackupBlockedTransitionError:
                task_persistence_started = True
                await self._complete_backup_blocked_transition(task=task, ctx=ctx)
            except PermissionWaitSuspended:
                task_persistence_started = True
                if not self._prepare_suspended_permission_runtime_close(context_id):
                    await self._task_store.discard_context_runtime(context_id)
                task.state = TASK_STATE_INPUT_REQUIRED
                ctx.active_task_id = None
                task.touch()
                ctx.touch()
                self._task_store.mirror_task(task)
                self._task_store.mirror_context(ctx)
                await self._publish_status(
                    event_queue,
                    task_id=task_id,
                    context_id=context_id,
                    state=TaskState.TASK_STATE_INPUT_REQUIRED,
                    metadata={
                        "iac_code": {
                            "permissionWait": {"status": "suspended", "resumable": True},
                        }
                    },
                )
                await self._notify_terminal_task(
                    task_id=task.task_id,
                    context_id=task.context_id,
                    state=task.state,
                )
            except Exception as exc:
                await preparation.aclose()
                task_persistence_started = True
                try:
                    await self._publish_exception_status(
                        event_queue,
                        task=task,
                        task_id=task_id,
                        context_id=context_id,
                        exc=exc,
                        pipeline_publisher=publisher,
                        pipeline_runtime=pipeline_runtime,
                    )
                except _PipelineBackupBlockedTransitionError:
                    await self._complete_backup_blocked_transition(task=task, ctx=ctx)
            finally:
                replacement_owner = getattr(ctx.runtime, "active_owner_task", None)
                if (
                    replacement_owner is not None
                    and replacement_owner is not owner_task
                    and not replacement_owner.done()
                ):
                    task.active_task = replacement_owner
                    ctx.active_task_id = task.task_id
                elif (
                    task.active_task is not None and task.active_task is not owner_task and not task.active_task.done()
                ):
                    ctx.active_task_id = task.task_id
                elif task.active_task is owner_task:
                    task.active_task = None
                    if ctx.active_task_id == task.task_id:
                        ctx.active_task_id = None
                    if replacement_owner is owner_task and hasattr(ctx.runtime, "active_owner_task"):
                        ctx.runtime.active_owner_task = None
                ctx.touch()
                if task_persistence_started:
                    task.touch()
                    self._task_store.mirror_task(task)
                self._task_store.mirror_context(ctx)
                await _flush_telemetry_safely()
        finally:
            try:
                await preparation.aclose()
            finally:
                lock.release()

    def _request_context(self, *, session_id: str | None = None) -> contextlib.AbstractContextManager[None]:
        return a2a_request_context(
            session_id=session_id,
            user_id=self._user_id,
            aliyun_credential=self._aliyun_credential,
            preferred_language=self._preferred_language,
        )

    def _configure_runtime_for_request(self, runtime: Any) -> None:
        agent_runtime = getattr(runtime, "agent_runtime", None)
        if agent_runtime is not None:
            self._configure_agent_runtime_for_request(agent_runtime)

    def _configure_agent_runtime_for_request(self, agent_runtime: Any) -> None:
        self._configure_provider_for_request(agent_runtime)
        self._refresh_tools_for_request(agent_runtime)

    def _configure_provider_for_request(self, agent_runtime: Any) -> None:
        configure_runtime_model(
            agent_runtime,
            self._model,
            from_metadata=self._model_from_metadata,
            metadata_api_key=self._metadata_api_key,
            request_policy_override=self._request_policy_override,
            provider_key_override=self._provider_key_override,
            provider_api_key_override=self._provider_api_key_override,
            provider_base_url_override=self._provider_base_url_override,
            provider_config_frozen=self._provider_config_frozen,
            provider_config_override=self._provider_config_override,
            effort_override=self._effort_override,
        )

    def _refresh_tools_for_request(self, agent_runtime: Any) -> None:
        refresh_runtime_cloud_tools(agent_runtime)
        set_resource_selector_enabled = getattr(agent_runtime, "set_resource_selector_enabled", None)
        if callable(set_resource_selector_enabled):
            set_resource_selector_enabled(self._resource_selector_enabled)

    def _pipeline_runtime_from_context(self, runtime: Any, *, session_id: str, cwd: str) -> A2APipelineRuntime:
        if isinstance(runtime, A2APipelineRuntime):
            return runtime
        if runtime is not None:
            return A2APipelineRuntime(agent_runtime=runtime)
        return A2APipelineRuntime(
            agent_runtime=create_agent_runtime(
                AgentFactoryOptions(
                    model=self._model,
                    session_id=session_id,
                    cwd=cwd,
                    provider_key_override=self._provider_key_override,
                    provider_api_key_override=self._provider_api_key_override,
                    provider_base_url_override=self._provider_base_url_override,
                    provider_config_frozen=self._provider_config_frozen,
                    provider_config_override=self._provider_config_override,
                    effort_override=self._effort_override,
                    source="a2a-pipeline",
                    resource_selector_enabled=self._resource_selector_enabled,
                )
            ),
        )

    def _clear_stale_recoverable_active_task(
        self,
        *,
        task: Any,
        ctx: Any,
        task_id: str,
        context_id: str,
        cwd: str,
    ) -> bool:
        if not _is_active_task_request(task, task_id, getattr(ctx, "active_task_id", None)):
            return False
        if _task_has_live_owner(task):
            return False
        try:
            recoverable_task_id = recoverable_task_id_from_sidecar(
                cwd=cwd,
                session_id=ctx.session_id,
                context_id=context_id,
            )
        except Exception:
            return False
        if recoverable_task_id != task_id:
            return False
        ctx.active_task_id = None
        ctx.touch()
        self._task_store.mirror_context(ctx)
        return True

    async def _route_active_pipeline_interrupt(
        self,
        event_queue: Any,
        *,
        task: Any,
        ctx: Any,
        task_id: str,
        context_id: str,
        cwd: str,
        pipeline_input: PipelineUserInput,
        preserve_task_record: bool,
        direct_route_gate: DirectPipelineRouteGate | None = None,
        bind_publisher_event_queue: bool = False,
    ) -> bool:
        runtime = ctx.runtime
        if getattr(runtime, "pipeline", None) is None:
            return False
        if not await _register_active_interrupt(
            runtime,
            event_queue=event_queue,
            direct_route_gate=direct_route_gate,
            bind_publisher_event_queue=bind_publisher_event_queue,
        ):
            logger.info("Ignoring A2A pipeline interrupt after terminal publication started")
            # Direct routing has a recovery gate that makes the dispatcher
            # recreate the request lifecycle.  A base SDK lifecycle needs an
            # explicit non-terminal frame so the caller does not mistake an
            # empty stream (or a terminal retry) for this request's result.
            if direct_route_gate is None and bind_publisher_event_queue:
                await self._publish_status(
                    event_queue,
                    task_id=task_id,
                    context_id=context_id,
                    state=TaskState.TASK_STATE_INPUT_REQUIRED,
                    text=_retry_text(),
                )
            return True

        # The SDK lifecycle that recovered an input-required task may not
        # replay its existing Task projection.  Publish a request-scoped
        # non-terminal frame before routing so the upstream caller can bind
        # execution control even when the accepted interrupt itself completes
        # without producing another public event.
        if direct_route_gate is None and bind_publisher_event_queue:
            await self._publish_status(
                event_queue,
                task_id=task_id,
                context_id=context_id,
                state=TaskState.TASK_STATE_WORKING,
            )

        interrupt_registered = True

        async def settle_interrupt() -> None:
            nonlocal interrupt_registered
            if not interrupt_registered:
                return
            interrupt_registered = False
            await _settle_active_interrupt_safely(runtime)

        try:
            return await self._route_registered_active_pipeline_interrupt(
                event_queue,
                task=task,
                ctx=ctx,
                task_id=task_id,
                context_id=context_id,
                cwd=cwd,
                pipeline_input=pipeline_input,
                preserve_task_record=preserve_task_record,
                settle_interrupt=settle_interrupt,
            )
        finally:
            await settle_interrupt()

    async def _route_registered_active_pipeline_interrupt(
        self,
        event_queue: Any,
        *,
        task: Any,
        ctx: Any,
        task_id: str,
        context_id: str,
        cwd: str,
        pipeline_input: PipelineUserInput,
        preserve_task_record: bool,
        settle_interrupt: Callable[[], Awaitable[None]],
    ) -> bool:
        pipeline_input = normalize_pipeline_user_input(pipeline_input)
        prompt = pipeline_input.display_text
        runtime = ctx.runtime
        pipeline = getattr(runtime, "pipeline", None)
        if pipeline is None:
            return False
        publisher = getattr(runtime, "publisher", None)
        if isinstance(publisher, PipelineA2AEventPublisher):
            self._install_backup_hook(
                publisher,
                pipeline=pipeline,
                cwd=cwd,
                session_id=ctx.session_id,
                task=task,
                ctx=ctx,
            )

        try:
            pending_question_route = await self._route_pending_question_answer(runtime, pipeline_input)
        except Exception as exc:
            try:
                await self._publish_exception_status(
                    event_queue,
                    task=task,
                    task_id=task_id,
                    context_id=context_id,
                    exc=exc,
                    preserve_task_record=preserve_task_record,
                    pipeline_publisher=publisher,
                )
            except _PipelineBackupBlockedTransitionError:
                await self._complete_backup_blocked_transition(task=task, ctx=ctx)
            return True
        if pending_question_route == _PENDING_QUESTION_ANSWERED:
            task.state = TASK_STATE_WORKING
            self._task_store.mirror_task(task)
            return True
        if pending_question_route == _PENDING_QUESTION_STALE_FINISHED:
            task.state = TASK_STATE_INPUT_REQUIRED
            self._task_store.mirror_task(task)
            return True

        publish_interrupt = getattr(publisher, "publish_interrupt", None)
        if not callable(publish_interrupt):
            try:
                publisher = self._publisher(
                    event_queue=event_queue,
                    pipeline=pipeline,
                    task_id=task_id,
                    context_id=context_id,
                    session_id=ctx.session_id,
                    cwd=cwd,
                )
            except Exception:
                logger.warning("A2A pipeline interrupt publisher creation failed", exc_info=True)
                return False
            if hasattr(runtime, "publisher"):
                runtime.publisher = publisher
                self._task_store.mirror_context(ctx)
        if publisher is None:
            return False
        self._install_backup_hook(
            publisher,
            pipeline=pipeline,
            cwd=cwd,
            session_id=ctx.session_id,
            task=task,
            ctx=ctx,
        )

        try:
            pending_resume_routed = await self._route_pending_pipeline_resume_input(
                runtime,
                publisher,
                task_id=task_id,
                context_id=context_id,
                pipeline_input=pipeline_input,
            )
        except Exception as exc:
            try:
                await self._publish_exception_status(
                    event_queue,
                    task=task,
                    task_id=task_id,
                    context_id=context_id,
                    exc=exc,
                    preserve_task_record=preserve_task_record,
                    pipeline_publisher=publisher,
                )
            except _PipelineBackupBlockedTransitionError:
                await self._complete_backup_blocked_transition(task=task, ctx=ctx)
            return True
        if pending_resume_routed:
            task.state = TASK_STATE_WORKING
            self._task_store.mirror_task(task)
            return True

        if _pending_pipeline_pause_input_from_sidecar(publisher, task_id=task_id, context_id=context_id) is not None:
            await settle_interrupt()
            await self._continue_active_pause_confirmation(
                event_queue,
                task=task,
                ctx=ctx,
                runtime=runtime,
                pipeline=pipeline,
                publisher=publisher,
                task_id=task_id,
                context_id=context_id,
                cwd=cwd,
                session_id=ctx.session_id,
                pipeline_input=pipeline_input,
                preserve_task_record=preserve_task_record,
            )
            return True

        handler = getattr(pipeline, "handle_user_interrupt", None)
        if not callable(handler):
            return False

        paused = False
        verdict: Any | None = None
        interrupt_received_published = False
        try:
            publish_interrupt_received = getattr(publisher, "publish_interrupt_received", None)
            if callable(publish_interrupt_received):
                await self._run_outbound_serialized(
                    runtime,
                    lambda: publish_interrupt_received(prompt=prompt),
                )
                interrupt_received_published = True

            pause_agent_loops = getattr(pipeline, "pause_agent_loops", None)
            if callable(pause_agent_loops):
                await _maybe_await(pause_agent_loops())
                paused = True

            if pipeline_input.acceptance is not None:
                pipeline_input.acceptance.bind_owner_guard(
                    lambda: not bool(getattr(runtime, "terminal_publication_started", False))
                )
            runner_input = _pipeline_runner_input(pipeline_input)
            verdict = await _maybe_await(handler(runner_input))
            async with _outbound_lock(runtime):
                if bool(getattr(runtime, "terminal_publication_started", False)):
                    return True
                parent_rollback: bool | None = None
                if (
                    getattr(verdict, "action", "") == "continue"
                    and pipeline_input.acceptance is not None
                    and pipeline_input.acceptance.interrupt_qualified
                ):
                    pipeline_input.acceptance.accept()
                if getattr(verdict, "action", "") == "hard_interrupt":
                    apply_hard_interrupt = getattr(pipeline, "apply_hard_interrupt", None)
                    if callable(apply_hard_interrupt):
                        parameters = inspect.signature(apply_hard_interrupt).parameters
                        if "source_input" in parameters or any(
                            parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters.values()
                        ):
                            applied = apply_hard_interrupt(verdict, source_input=runner_input)
                        else:
                            applied = apply_hard_interrupt(verdict)
                        parent_rollback = bool(await _maybe_await(applied))
                        if parent_rollback:
                            runtime.restart_after_interrupt = True
                            _restart_requested_event(runtime).set()

                outbound = getattr(runtime, "outbound", None)

                async def publish_classification() -> None:
                    await publisher.publish_interrupt(
                        prompt=prompt,
                        verdict=verdict,
                        parent_rollback=parent_rollback,
                        include_received=not interrupt_received_published,
                    )

                if outbound is None:
                    await publish_classification()
                else:
                    await outbound.run_serialized(publish_classification)
            if _is_terminal_sidecar_status(getattr(pipeline, "sidecar_status", None)):
                await settle_interrupt()
                terminal_status_published = await self._run_terminal_sidecar_recovery_publication(
                    runtime,
                    publisher,
                    pipeline,
                    task_id=task_id,
                    context_id=context_id,
                )
                committed_terminal_status = _committed_terminal_status_for_task_context(
                    publisher,
                    task_id=task_id,
                    context_id=context_id,
                )
                sidecar_terminal_status = _terminal_status_from_sidecar(getattr(pipeline, "sidecar_status", None))
                terminal_snapshot_available = terminal_status_published or committed_terminal_status is not None
                sidecar_terminal_fallback_available = terminal_status_published or (
                    committed_terminal_status is not None and committed_terminal_status == sidecar_terminal_status
                )
                snapshot = publisher.snapshot_store.load() or {}
                task.state = _task_state_from_pipeline(
                    pipeline,
                    snapshot,
                    allow_terminal_snapshot=terminal_snapshot_available,
                    allow_sidecar_terminal_fallback=sidecar_terminal_fallback_available,
                )
                self._task_store.mirror_task(task)
                await self._notify_terminal_task(task_id=task_id, context_id=context_id, state=task.state)
                self._record_state(task.state)
                runtime.pause_after_interrupt = True
                _restart_requested_event(runtime).set()
                paused = False
                return True
            if bool(getattr(verdict, "paused", False)):
                pause_event = await _save_pipeline_interrupt_pause(pipeline, verdict)
                if pause_event is not None:
                    await self._run_outbound_serialized(runtime, lambda: publisher.publish(pause_event))
                task.state = TASK_STATE_INPUT_REQUIRED
                self._task_store.mirror_task(task)
                runtime.pause_after_interrupt = True
                _restart_requested_event(runtime).set()
            return True
        except _PipelineBackupBlockedTransitionError:
            await self._complete_backup_blocked_transition(task=task, ctx=ctx)
            return True
        except Exception as exc:
            try:
                await self._publish_exception_status(
                    event_queue,
                    task=task,
                    task_id=task_id,
                    context_id=context_id,
                    exc=exc,
                    preserve_task_record=preserve_task_record,
                )
            except _PipelineBackupBlockedTransitionError:
                await self._complete_backup_blocked_transition(task=task, ctx=ctx)
            return True
        finally:
            if paused and not bool(getattr(verdict, "paused", False)):
                resume_agent_loops = getattr(pipeline, "resume_agent_loops", None)
                if callable(resume_agent_loops):
                    try:
                        await _maybe_await(resume_agent_loops())
                    except Exception:
                        logger.warning("A2A pipeline interrupt resume failed", exc_info=True)

    async def _continue_active_pause_confirmation(
        self,
        event_queue: Any,
        *,
        task: Any,
        ctx: Any,
        runtime: A2APipelineRuntime,
        pipeline: Any,
        publisher: PipelineA2AEventPublisher,
        task_id: str,
        context_id: str,
        cwd: str,
        session_id: str,
        pipeline_input: PipelineUserInput,
        preserve_task_record: bool,
    ) -> None:
        pipeline_input = normalize_pipeline_user_input(pipeline_input)
        prompt = pipeline_input.display_text
        owner_task = asyncio.current_task()
        self._install_backup_hook(
            publisher,
            pipeline=pipeline,
            cwd=cwd,
            session_id=session_id,
            task=task,
            ctx=ctx,
        )
        task.active_task = owner_task
        runtime.active_owner_task = owner_task
        ctx.active_task_id = task_id
        restart_event = _restart_requested_event(runtime)
        if runtime.pause_after_interrupt and restart_event.is_set():
            restart_event.clear()
            runtime.pause_after_interrupt = False
        ctx.touch()
        task.touch()
        self._task_store.mirror_task(task)
        self._task_store.mirror_context(ctx)
        try:
            if prompt:
                stream = pipeline.continue_from_sidecar(user_input=_pipeline_runner_input(pipeline_input))
            else:
                stream = pipeline.continue_from_sidecar()
            stream = _stream_with_pending_rollback_cleanup(
                stream=stream,
                pipeline=pipeline,
                runtime=runtime,
                cwd=cwd,
                session_id=session_id,
            )
            task.state = TASK_STATE_WORKING
            self._task_store.mirror_task(task)
            terminal_handoff_unavailable = False
            with self._request_context(session_id=session_id):
                while True:
                    stream_result = await self._consume_stream_until_restart(
                        stream=stream,
                        runtime=runtime,
                        publisher=publisher,
                        task=task,
                    )
                    terminal_handoff_unavailable = (
                        terminal_handoff_unavailable or stream_result.terminal_handoff_unavailable
                    )
                    if not stream_result.restart_requested:
                        break
                    stream = _stream_with_pending_rollback_cleanup(
                        stream=self._continue_after_interrupt_stream(pipeline, pipeline_input, runtime),
                        pipeline=pipeline,
                        runtime=runtime,
                        cwd=cwd,
                        session_id=session_id,
                    )

            terminal_status_published = False
            terminal_sidecar = _is_terminal_sidecar_status(getattr(pipeline, "sidecar_status", None))
            terminal_sidecar_recovery_allowed = not terminal_handoff_unavailable
            if terminal_sidecar and terminal_sidecar_recovery_allowed:
                terminal_status_published = await self._run_terminal_sidecar_recovery_publication(
                    runtime,
                    publisher,
                    pipeline,
                    task_id=task_id,
                    context_id=context_id,
                )
            committed_terminal_status = (
                _committed_terminal_status_for_task_context(
                    publisher,
                    task_id=task_id,
                    context_id=context_id,
                )
                if terminal_sidecar and terminal_sidecar_recovery_allowed
                else None
            )
            sidecar_terminal_status = _terminal_status_from_sidecar(getattr(pipeline, "sidecar_status", None))
            terminal_snapshot_available = terminal_status_published or committed_terminal_status is not None
            sidecar_terminal_fallback_available = terminal_status_published or (
                committed_terminal_status is not None and committed_terminal_status == sidecar_terminal_status
            )

            snapshot = publisher.snapshot_store.load() or {}
            task.state = _task_state_from_pipeline(
                pipeline,
                snapshot,
                allow_terminal_snapshot=not terminal_sidecar or terminal_snapshot_available,
                allow_sidecar_terminal_fallback=sidecar_terminal_fallback_available,
            )
            self._task_store.mirror_task(task)
            await self._notify_terminal_task(task_id=task_id, context_id=context_id, state=task.state)
            self._record_state(task.state)
            if task.state in {TASK_STATE_COMPLETED, TASK_STATE_FAILED, TASK_STATE_CANCELED}:
                await self._publish_status(
                    event_queue,
                    task_id=task_id,
                    context_id=context_id,
                    state=_a2a_state_from_task_state(task.state),
                )
        except _PipelineBackupBlockedTransitionError:
            await self._complete_backup_blocked_transition(task=task, ctx=ctx)
        except PermissionWaitSuspended:
            if not self._prepare_suspended_permission_runtime_close(context_id):
                await self._task_store.discard_context_runtime(context_id)
            task.state = TASK_STATE_INPUT_REQUIRED
            ctx.active_task_id = None
            task.touch()
            ctx.touch()
            self._task_store.mirror_task(task)
            self._task_store.mirror_context(ctx)
            await self._publish_status(
                event_queue,
                task_id=task_id,
                context_id=context_id,
                state=TaskState.TASK_STATE_INPUT_REQUIRED,
                metadata={
                    "iac_code": {
                        "permissionWait": {"status": "suspended", "resumable": True},
                    }
                },
            )
            await self._notify_terminal_task(task_id=task_id, context_id=context_id, state=task.state)
        except Exception as exc:
            try:
                await self._publish_exception_status(
                    event_queue,
                    task=task,
                    task_id=task_id,
                    context_id=context_id,
                    exc=exc,
                    preserve_task_record=False,
                    pipeline_publisher=publisher,
                    pipeline_runtime=runtime,
                )
            except _PipelineBackupBlockedTransitionError:
                await self._complete_backup_blocked_transition(task=task, ctx=ctx)
        finally:
            if task.active_task is owner_task:
                task.active_task = None
                if runtime.active_owner_task is owner_task:
                    runtime.active_owner_task = None
                if ctx.active_task_id == task_id:
                    ctx.active_task_id = None
                ctx.touch()
                task.touch()
                self._task_store.mirror_task(task)
                self._task_store.mirror_context(ctx)

    @timed_phase("pipeline_prepare")
    def _create_pipeline(
        self,
        *,
        session_id: str,
        cwd: str,
        runtime: Any,
        session_storage: SessionStorage,
        resume_from_sidecar: bool = True,
        prerequisite_metadata: object = _PREREQUISITE_METADATA_UNSET,
        pipeline_name: str | None = None,
    ) -> Any:
        pipeline_name = pipeline_name or self._resolve_pipeline_name()
        prerequisite_resolution = prerequisite_metadata
        if prerequisite_resolution is _PREREQUISITE_METADATA_UNSET:
            prerequisite_resolution = self._inspect_pipeline_prerequisite_metadata(
                pipeline_name=pipeline_name,
                cwd=cwd,
                session_id=session_id,
                session_storage=session_storage,
                resume_from_sidecar=resume_from_sidecar,
            )
        create_kwargs: dict[str, Any] = {}
        if isinstance(prerequisite_resolution, dict):
            create_kwargs["prerequisite_resolution"] = prerequisite_resolution
        delegated_factory = self._aliyun_delegated_executor_factory
        if delegated_factory is None:
            services = getattr(runtime, "aliyun_services", None)
            delegated_factory = getattr(services, "delegated_executor_factory", None)
        agent_loop = getattr(runtime, "agent_loop", None)
        permission_context_getter = getattr(agent_loop, "_permission_context_getter", None)
        if not callable(permission_context_getter) and agent_loop is not None:

            def permission_context_getter() -> Any:
                return getattr(agent_loop, "_permission_context", None)

        surface = A2A_RICH_CANDIDATE_SURFACE if self._candidate_presentation == RICH_CANDIDATE_PRESENTATION else "a2a"
        return create_pipeline(
            pipeline_name,
            provider_manager=runtime.provider_manager,
            base_tool_registry=runtime.tool_registry,
            session_storage=session_storage,
            session_id=session_id,
            cwd=cwd,
            permission_context_getter=(permission_context_getter if callable(permission_context_getter) else None),
            resume_from_sidecar=resume_from_sidecar,
            surface=surface,
            backup_service=self._backup_service,
            aliyun_delegated_executor_factory=delegated_factory,
            **create_kwargs,
            mcp_manager=getattr(runtime, "mcp_manager", None),
            mcp_config_warnings=getattr(runtime, "mcp_config_warnings", None),
        )

    def _inspect_pipeline_prerequisite_metadata(
        self,
        *,
        pipeline_name: str,
        cwd: str,
        session_id: str,
        session_storage: SessionStorage,
        resume_from_sidecar: bool,
    ) -> dict[str, Any] | None:
        if resume_from_sidecar:
            sidecar_metadata = self._sidecar_prerequisite_metadata(
                cwd=cwd,
                session_id=session_id,
                session_storage=session_storage,
            )
            if sidecar_metadata is not None:
                return sidecar_metadata

        raw = self._load_pipeline_raw_config(pipeline_name)
        raw_prerequisites = raw.get("prerequisites") or {}
        if not isinstance(raw_prerequisites, dict):
            raw_prerequisites = {}
        raw_feature_flags = raw.get("feature_flags")
        feature_flags = _resolve_feature_flags(raw_feature_flags if isinstance(raw_feature_flags, dict) else None)
        self._apply_persisted_feature_flag_overrides(feature_flags, raw_feature_flags)
        resolution = inspect_prerequisites(raw_prerequisites, feature_flags=feature_flags)
        return resolution.to_metadata()

    @staticmethod
    def _apply_persisted_feature_flag_overrides(
        feature_flags: dict[str, bool],
        raw_feature_flags: Any,
    ) -> None:
        """Layer the persisted「设置/常规」review-step choice into fresh feature flags.

        Precedence: pipeline.yaml default < settings.yml toggle < explicit env var.
        Only touches ``enable_reviewing`` and only when its env var is not explicitly
        set, so an env override (e.g. in tests/CI) keeps priority. Runs on fresh runs
        only — resumes reuse the frozen sidecar metadata and never reach here.
        """
        flag_name = "enable_reviewing"
        if flag_name not in feature_flags:
            return
        spec = raw_feature_flags.get(flag_name) if isinstance(raw_feature_flags, dict) else None
        env_var = spec.get("env") if isinstance(spec, dict) else None
        if env_var and os.environ.get(env_var, "").strip().lower() in ("true", "1", "yes", "false", "0", "no"):
            return
        feature_flags[flag_name] = is_selling_review_step_enabled()

    def _sidecar_prerequisite_metadata(
        self,
        *,
        cwd: str,
        session_id: str,
        session_storage: SessionStorage,
    ) -> dict[str, Any] | None:
        try:
            raw_session_dir = session_storage.session_dir(cwd, session_id)
            meta_path = Path(raw_session_dir) / "pipeline" / "meta.yaml"
            if not meta_path.exists():
                return None
            raw = yaml.safe_load(meta_path.read_text(encoding="utf-8")) or {}
        except Exception:
            logger.debug("Failed to peek A2A pipeline sidecar prerequisites", exc_info=True)
            return None
        if not isinstance(raw, dict):
            return None
        metadata = raw.get("prerequisites")
        return dict(metadata) if isinstance(metadata, dict) else None

    def _load_pipeline_raw_config(self, pipeline_name: str) -> dict[str, Any]:
        pipeline_dir = discover_pipelines().get(pipeline_name)
        if pipeline_dir is None:
            return {}
        raw = yaml.safe_load((pipeline_dir / "pipeline.yaml").read_text(encoding="utf-8")) or {}
        return raw if isinstance(raw, dict) else {}

    def _set_pipeline_telemetry_correlation(self, pipeline: Any, *, task_id: str, context_id: str) -> None:
        set_correlation = getattr(pipeline, "set_telemetry_correlation", None)
        if not callable(set_correlation):
            return
        try:
            set_correlation(task_id=task_id, context_id=context_id, pipeline_run_id=context_id)
        except Exception:
            logger.warning("A2A pipeline telemetry correlation setup failed", exc_info=True)

    def _continue_after_interrupt_stream(
        self,
        pipeline: Any,
        pipeline_input: PipelineUserInput,
        runtime: A2APipelineRuntime,
    ) -> AsyncIterator[Any]:
        pending_resume_input = runtime.pending_resume_input
        if pending_resume_input is not None:
            return pipeline.resume(_pipeline_runner_input(pending_resume_input))
        continue_after_interrupt = getattr(pipeline, "continue_after_interrupt", None)
        if callable(continue_after_interrupt):
            return continue_after_interrupt()
        return pipeline.run(_pipeline_runner_input(pipeline_input))

    async def _run_outbound_serialized(
        self,
        runtime: Any,
        callback: Callable[[], Awaitable[Any]],
    ) -> Any:
        async with _outbound_lock(runtime):
            outbound = getattr(runtime, "outbound", None)
            if outbound is None:
                return await callback()
            return await outbound.run_serialized(callback)

    async def _run_external_terminal_publication(
        self,
        runtime: Any,
        callback: Callable[[], Awaitable[bool]],
    ) -> bool:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + _ACTIVE_INTERRUPT_TERMINAL_WAIT_TIMEOUT_SECONDS
        interrupt_settled = _interrupt_settled_event(runtime)

        while True:
            async with _outbound_lock(runtime):
                if interrupt_settled.is_set() or loop.time() >= deadline:
                    if not interrupt_settled.is_set():
                        logger.warning(
                            "Timed out waiting for active A2A pipeline interrupt before publishing terminal status"
                        )
                    runtime.terminal_publication_started = True
                    try:
                        outbound = getattr(runtime, "outbound", None)
                        if outbound is None:
                            committed = await callback()
                        else:
                            committed = await outbound.run_serialized(callback)
                    except BaseException:
                        runtime.terminal_publication_started = False
                        raise
                    if not committed:
                        runtime.terminal_publication_started = False
                    return committed

            remaining = deadline - loop.time()
            if remaining <= 0:
                continue
            try:
                await asyncio.wait_for(interrupt_settled.wait(), timeout=remaining)
            except TimeoutError:
                pass

    async def _run_terminal_sidecar_recovery_publication(
        self,
        runtime: Any,
        publisher: PipelineA2AEventPublisher,
        pipeline: Any,
        *,
        task_id: str,
        context_id: str,
    ) -> bool:
        result = _TerminalSidecarRecoveryResult(published=False, available=False)

        async def publish_or_confirm() -> bool:
            nonlocal result
            result = await self._publish_terminal_sidecar_recovery_event(
                publisher,
                pipeline,
                task_id=task_id,
                context_id=context_id,
            )
            return result.available

        await self._run_external_terminal_publication(runtime, publish_or_confirm)
        return result.published

    async def _publish_pending_mcp_warnings(
        self,
        *,
        runtime: A2APipelineRuntime,
        outbound: PipelineA2AOutboundQueue | None,
        publisher: PipelineA2AEventPublisher,
    ) -> None:
        if outbound is not None and not _has_unpublished_mcp_warnings(runtime.agent_runtime):
            return

        async def publish() -> None:
            await publish_mcp_warnings(
                publisher.event_queue,
                task_id=publisher.translator.context.task_id,
                context_id=publisher.translator.context.context_id,
                runtime=runtime.agent_runtime,
                iac_code_session_id=publisher.translator.context.iac_code_session_id,
            )

        if outbound is None:
            await publish()
        else:
            await outbound.run_serialized(publish)

    async def _finish_runtime_outbound(
        self,
        runtime: Any,
        outbound: PipelineA2AOutboundQueue,
    ) -> None:
        async with _outbound_lock(runtime):
            try:
                await outbound.close()
            except asyncio.CancelledError:
                raise
            except BaseException:
                if runtime.outbound is outbound:
                    runtime.outbound = None
                raise
            if runtime.outbound is outbound:
                runtime.outbound = None

    async def _abort_runtime_outbound(self, runtime: Any, outbound: PipelineA2AOutboundQueue) -> None:
        await _abort_outbound_worker(outbound)
        async with _outbound_lock(runtime):
            if runtime.outbound is outbound:
                runtime.outbound = None

    async def _consume_stream_until_restart(
        self,
        *,
        stream: AsyncIterator[Any],
        runtime: A2APipelineRuntime,
        publisher: PipelineA2AEventPublisher,
        task: Any,
        on_detached_permission_suspend: Callable[[], Awaitable[None]] | None = None,
    ) -> "_StreamConsumeResult":
        had_events = False
        outbound = PipelineA2AOutboundQueue(publisher) if publisher.extreme_performance else None
        outbound_registered = False
        stream_iter = stream.__aiter__()
        restart_event = _restart_requested_event(runtime)
        stream_requests: asyncio.Queue[asyncio.Future[Any]] = asyncio.Queue()
        stream_driver = asyncio.create_task(
            _drive_stream_events(stream_iter, stream_requests),
            name="pipeline-a2a-stream-driver",
        )
        next_event: asyncio.Future[Any] | None = None
        restart_task: asyncio.Task[Any] | None = None
        terminal_handoff_unavailable = False
        stream_exception: BaseException | None = None
        try:
            if outbound is not None:
                await outbound.start()
            async with _outbound_lock(runtime):
                runtime.terminal_publication_started = False
                if outbound is not None:
                    runtime.outbound = outbound
                    outbound_registered = True
            owner_task = asyncio.current_task()
            if owner_task is not None:
                runtime.active_owner_task = owner_task
                task.active_task = owner_task
            runtime.current_stream = stream_iter
            while True:
                if runtime.pause_after_interrupt and restart_event.is_set():
                    restart_event.clear()
                    runtime.pause_after_interrupt = False
                    return _StreamConsumeResult(
                        had_events=had_events,
                        restart_requested=False,
                        terminal_handoff_unavailable=terminal_handoff_unavailable,
                    )
                if runtime.restart_after_interrupt and restart_event.is_set():
                    restart_event.clear()
                    runtime.restart_after_interrupt = False
                    return _StreamConsumeResult(
                        had_events=had_events,
                        restart_requested=True,
                        terminal_handoff_unavailable=terminal_handoff_unavailable,
                    )

                next_event = asyncio.get_running_loop().create_future()
                stream_requests.put_nowait(next_event)
                restart_task = asyncio.create_task(restart_event.wait())
                async with execution_non_advancing_wait():
                    done, _pending = await asyncio.wait(
                        {next_event, restart_task},
                        return_when=asyncio.FIRST_COMPLETED,
                    )

                if restart_task in done and runtime.restart_after_interrupt:
                    restart_event.clear()
                    runtime.restart_after_interrupt = False
                    await _cancel_task_safely(stream_driver)
                    if next_event.done() and not next_event.cancelled():
                        next_event.exception()
                    next_event = None
                    await _cancel_task_safely(restart_task)
                    restart_task = None
                    return _StreamConsumeResult(
                        had_events=had_events,
                        restart_requested=True,
                        terminal_handoff_unavailable=terminal_handoff_unavailable,
                    )
                if restart_task in done and runtime.pause_after_interrupt:
                    restart_event.clear()
                    runtime.pause_after_interrupt = False
                    await _cancel_task_safely(stream_driver)
                    if next_event.done() and not next_event.cancelled():
                        next_event.exception()
                    next_event = None
                    await _cancel_task_safely(restart_task)
                    restart_task = None
                    return _StreamConsumeResult(
                        had_events=had_events,
                        restart_requested=False,
                        terminal_handoff_unavailable=terminal_handoff_unavailable,
                    )

                await _cancel_task_safely(restart_task)
                restart_task = None
                try:
                    event = await next_event
                except StopAsyncIteration:
                    next_event = None
                    if runtime.pending_resume_boundary_in_flight and outbound is not None:
                        # The Pipeline source is finite at an input boundary, but
                        # the authoritative boundary may still be inside its
                        # critical backup on the outbound worker.  Flush that
                        # publication before deciding that the turn is finished:
                        # a concurrent response can be staged while the backup is
                        # blocked even though the source iterator is exhausted.
                        await outbound.flush()
                    if runtime.pending_resume_input is not None and runtime.restart_after_interrupt:
                        # A finite Pipeline stream normally ends immediately after
                        # USER_INPUT_REQUIRED.  When the response arrived inside
                        # that event's critical backup, the serialized WORKING
                        # pulse can still be waiting behind the publication while
                        # the source stream is already exhausted.  The staged
                        # input is itself authoritative restart intent, so do not
                        # reject it merely because the explicit restart event has
                        # not been emitted yet.
                        restart_event.clear()
                        runtime.restart_after_interrupt = False
                        return _StreamConsumeResult(
                            had_events=had_events,
                            restart_requested=True,
                            terminal_handoff_unavailable=terminal_handoff_unavailable,
                        )
                    self._fail_pending_pipeline_resume_input(
                        runtime,
                        RuntimeError(_("Pipeline ended before pending input was consumed.")),
                    )
                    await self._publish_pending_mcp_warnings(
                        runtime=runtime,
                        outbound=outbound,
                        publisher=publisher,
                    )
                    return _StreamConsumeResult(
                        had_events=had_events,
                        restart_requested=False,
                        terminal_handoff_unavailable=terminal_handoff_unavailable,
                    )
                finally:
                    next_event = None

                resource_selection = _resource_selection_from_stream_event(event)

                if _is_pipeline_terminal_stream_event(event):
                    terminal_publication = await self._publish_terminal_stream_event(
                        runtime=runtime,
                        outbound=outbound,
                        publisher=publisher,
                        event=event,
                    )
                    if terminal_publication.interrupt_action == "restart":
                        return _StreamConsumeResult(
                            had_events=had_events,
                            restart_requested=True,
                            terminal_handoff_unavailable=terminal_handoff_unavailable,
                        )
                    if terminal_publication.interrupt_action == "pause":
                        return _StreamConsumeResult(
                            had_events=had_events,
                            restart_requested=False,
                            terminal_handoff_unavailable=terminal_handoff_unavailable,
                        )
                    had_events = True
                    terminal_handoff_result = terminal_publication.handoff
                    assert terminal_handoff_result is not None
                    text = terminal_publication.text
                else:
                    had_events = True
                    if (
                        isinstance(event, PipelineEvent)
                        and event.type == PipelineEventType.USER_INPUT_REQUIRED
                        and event.data.get("kind") in {"candidate_selection", "deployment_confirmation"}
                    ):
                        # Persistence can now yield before the backup hook activates routing.
                        # Keep the source drain outside the outbound lock until publication settles;
                        # replies must still be able to stage during its critical backup.
                        runtime.pending_resume_boundary_in_flight = True
                    self._prepare_pending_question(runtime, event)
                    await self._publish_pending_mcp_warnings(
                        runtime=runtime,
                        outbound=outbound,
                        publisher=publisher,
                    )
                    terminal_handoff_result = await self._maybe_publish_terminal_with_normal_handoff(
                        runtime.pipeline,
                        publisher,
                        event,
                    )
                    if terminal_handoff_result.attempted:
                        text = None
                    else:
                        if resource_selection is not None:
                            if self._resource_selection_registry is None:
                                raise RuntimeError("Pipeline resource selection registry is unavailable")
                            if outbound is not None:
                                await outbound.flush()
                            selector_context = publisher.translator.context
                            selector_cwd = selector_context.trusted_workspace_root
                            selector_session_id = selector_context.iac_code_session_id
                            if not selector_cwd or not selector_session_id:
                                raise RuntimeError("Pipeline resource selection session is unavailable")
                            store = ResourceSelectionCheckpointStore(selector_cwd, selector_session_id)
                            pending_resource = PendingResourceSelection(
                                task_id=selector_context.task_id,
                                context_id=selector_context.context_id,
                                session_id=selector_session_id,
                                cwd=selector_cwd,
                                event=resource_selection,
                                store=store,
                                resume_from_checkpoint=True,
                            )
                            record = resource_selection_checkpoint_record(pending_resource)
                            translated = publisher.translator.translate(event)
                            for envelope in translated:
                                for key in ("step", "candidate", "candidateStep"):
                                    coordinate = envelope.get(key)
                                    if isinstance(coordinate, dict):
                                        record.setdefault("pipelineCoordinates", {})[key] = dict(coordinate)
                            store.create(record)
                            await self._resource_selection_registry.register(pending_resource)
                            detached_resource = _DetachedPipelineResourceSelection(
                                stream=stream_iter,
                                pending=pending_resource,
                            )
                            detached_resource.prepare()
                            await publisher.publish(
                                event,
                                permission_resolver=self._permission_resolver,
                                auto_approve_permissions=self._auto_approve_permissions,
                            )
                            return _StreamConsumeResult(
                                had_events=had_events,
                                restart_requested=False,
                                terminal_handoff_unavailable=terminal_handoff_unavailable,
                                detached_resource_selection=detached_resource,
                            )
                        if self._uses_interactive_sub_pipeline_permission(event):
                            if outbound is not None:
                                await outbound.flush()
                            text = await publisher.publish_sub_pipeline_permission(event)
                        elif self._uses_interactive_permission(event):
                            if outbound is not None:
                                await outbound.flush()
                            pause_agent_loops = getattr(runtime.pipeline, "pause_agent_loops", None)
                            resume_agent_loops = getattr(runtime.pipeline, "resume_agent_loops", None)
                            detached_permission = _DetachedPipelinePermission(
                                stream=stream_iter,
                                registry=self._permission_input_registry,
                                on_suspend=on_detached_permission_suspend or _async_noop,
                                resume_agent_loops=(resume_agent_loops if callable(resume_agent_loops) else None),
                            )
                            if callable(pause_agent_loops):
                                await _maybe_await(pause_agent_loops())
                            try:
                                published = await publisher.publish(
                                    event,
                                    permission_resolver=self._permission_resolver,
                                    auto_approve_permissions=self._auto_approve_permissions,
                                    prepare_detached_permission=detached_permission.prepare,
                                )
                            except BaseException:
                                if callable(resume_agent_loops):
                                    await _maybe_await(resume_agent_loops())
                                raise
                            if published is not detached_permission.pending:
                                raise RuntimeError("Pipeline permission could not detach from its current stream")
                            return _StreamConsumeResult(
                                had_events=had_events,
                                restart_requested=False,
                                terminal_handoff_unavailable=terminal_handoff_unavailable,
                                detached_permission=detached_permission,
                            )
                        elif outbound is not None:
                            delivery_text = _text_delta_output(event)

                            def after_delivery(
                                delivery_text: str | None = delivery_text,
                                delivered_event: Any = event,
                            ) -> None:
                                if delivery_text is not None:
                                    task.output_text.append(delivery_text)
                                self._settle_pending_pipeline_resume_input(runtime, delivered_event)

                            await outbound.submit(
                                event,
                                permission_resolver=self._permission_resolver,
                                auto_approve_permissions=self._auto_approve_permissions,
                                after_delivery=after_delivery,
                            )
                            if _ask_user_question_from(event) is not None:
                                await outbound.flush()
                            text = None
                        else:
                            text = await publisher.publish(
                                event,
                                permission_resolver=self._permission_resolver,
                                auto_approve_permissions=self._auto_approve_permissions,
                            )
                            self._settle_pending_pipeline_resume_input(runtime, event)
                        self._track_pending_question(runtime, publisher, event)
                        await self._maybe_publish_normal_handoff_ready(runtime.pipeline, publisher, event)
                if terminal_handoff_result.attempted and not terminal_handoff_result.terminal_available:
                    terminal_handoff_unavailable = True
                if text:
                    task.output_text.append(text)
                if _ask_user_question_from(event) is not None:
                    answered_during_publication = await self._wait_for_prepublication_question_answer(runtime, event)
                    if not answered_during_publication:
                        return _StreamConsumeResult(
                            had_events=had_events,
                            restart_requested=False,
                            terminal_handoff_unavailable=terminal_handoff_unavailable,
                        )
        except asyncio.CancelledError as exc:
            stream_exception = exc
            self._fail_pending_pipeline_resume_input(runtime, exc)
            raise
        except BaseException as exc:
            stream_exception = exc
            self._fail_pending_pipeline_resume_input(runtime, exc)
            raise
        finally:
            if next_event is not None and not next_event.done():
                next_event.cancel()
            await _cancel_task_safely(stream_driver)
            if restart_task is not None:
                await _cancel_task_safely(restart_task)
            if runtime.current_stream is stream_iter:
                runtime.current_stream = None
            if outbound is not None:
                try:
                    if outbound_registered:
                        await self._finish_runtime_outbound(
                            runtime,
                            outbound,
                        )
                    else:
                        await _abort_outbound_worker(outbound)
                except asyncio.CancelledError:
                    await self._abort_runtime_outbound(runtime, outbound)
                    raise
                except BaseException:
                    if stream_exception is None:
                        raise
                    logger.warning("A2A pipeline outbound queue close failed", exc_info=True)

    def _uses_interactive_permission(self, event: Any) -> bool:
        return (
            self._permission_input_registry is not None
            and self._permission_resolver is None
            and not self._auto_approve_permissions
            and isinstance(event, PermissionRequestEvent)
        )

    def _uses_interactive_sub_pipeline_permission(self, event: Any) -> bool:
        return (
            self._permission_input_registry is not None
            and self._permission_resolver is None
            and not self._auto_approve_permissions
            and _sub_pipeline_permission_request_from_stream_event(event) is not None
        )

    async def _publish_terminal_stream_event(
        self,
        *,
        runtime: A2APipelineRuntime,
        outbound: PipelineA2AOutboundQueue | None,
        publisher: PipelineA2AEventPublisher,
        event: Any,
    ) -> _TerminalStreamPublishResult:
        async def publish() -> tuple[_TerminalHandoffPublishResult, str | None]:
            closing_token = None
            if isinstance(event, PipelineEvent) and event.type != PipelineEventType.BACKUP_BLOCKED:
                closing_token = await self._drain_sub_pipeline_permissions_before_terminal(publisher)
            try:
                await publish_mcp_warnings(
                    publisher.event_queue,
                    task_id=publisher.translator.context.task_id,
                    context_id=publisher.translator.context.context_id,
                    runtime=runtime.agent_runtime,
                    iac_code_session_id=publisher.translator.context.iac_code_session_id,
                )
                handoff = await self._maybe_publish_terminal_with_normal_handoff(
                    runtime.pipeline,
                    publisher,
                    event,
                )
                if handoff.attempted:
                    if not handoff.terminal_available:
                        await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
                    return handoff, None
                text = await publisher.publish(
                    event,
                    permission_resolver=self._permission_resolver,
                    auto_approve_permissions=self._auto_approve_permissions,
                )
                if isinstance(text, PendingPermission):
                    raise RuntimeError("terminal Pipeline event produced a permission boundary")
                self._track_pending_question(runtime, publisher, event)
                await self._maybe_publish_normal_handoff_ready(runtime.pipeline, publisher, event)
                return handoff, text
            except BaseException:
                await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
                raise

        loop = asyncio.get_running_loop()
        deadline = loop.time() + _ACTIVE_INTERRUPT_TERMINAL_WAIT_TIMEOUT_SECONDS
        timed_out = False
        interrupt_settled = _interrupt_settled_event(runtime)
        restart_event = _restart_requested_event(runtime)

        while True:
            interrupt_action = _consume_requested_interrupt_action(runtime)
            if interrupt_action is not None:
                return _TerminalStreamPublishResult(interrupt_action=interrupt_action)

            async with _outbound_lock(runtime):
                interrupt_action = _consume_requested_interrupt_action(runtime)
                if interrupt_action is not None:
                    return _TerminalStreamPublishResult(interrupt_action=interrupt_action)
                if interrupt_settled.is_set() or timed_out:
                    runtime.terminal_publication_started = True
                    if outbound is None:
                        handoff, text = await publish()
                    else:
                        handoff, text = await outbound.run_serialized(publish)
                    return _TerminalStreamPublishResult(handoff=handoff, text=text)

            remaining = deadline - loop.time()
            if remaining <= 0:
                logger.warning(
                    "Timed out waiting for active A2A pipeline interrupt before publishing terminal pipeline event"
                )
                timed_out = True
                continue

            settled_task = asyncio.create_task(interrupt_settled.wait())
            restart_task = asyncio.create_task(restart_event.wait())
            try:
                done, _pending = await asyncio.wait(
                    {settled_task, restart_task},
                    timeout=remaining,
                    return_when=asyncio.FIRST_COMPLETED,
                )
            finally:
                await _cancel_task_safely(settled_task)
                await _cancel_task_safely(restart_task)
            if not done:
                logger.warning(
                    "Timed out waiting for active A2A pipeline interrupt before publishing terminal pipeline event"
                )
                timed_out = True

    async def _drain_sub_pipeline_permissions_before_terminal(
        self,
        publisher: PipelineA2AEventPublisher,
        *,
        permanent: bool = False,
    ) -> Any:
        """Deny and remove every sideband permission before publishing Task terminal state."""

        task_id = publisher.translator.context.task_id
        closing_token = None
        if self._permission_input_registry is not None:
            closing_token = await self._permission_input_registry.cancel_task(
                task_id,
                reversible=not permanent,
            )
        task_store = getattr(publisher, "task_store", None)
        if task_store is not None:
            await task_store.set_pending_permissions(task_id, [])
        return closing_token

    async def _reopen_sub_pipeline_permissions_after_terminal_fallback(self, closing_token: Any) -> None:
        if self._permission_input_registry is not None:
            await self._permission_input_registry.reopen_task(closing_token)

    @staticmethod
    async def _publish_recovered_permission_resolution(
        publisher: PipelineA2AEventPublisher,
        checkpoint: dict[str, Any],
    ) -> None:
        """Commit the durable decision before a recovered Pipeline tool can run."""

        if checkpoint.get("permissionClass") != "pipeline":
            return
        input_id = checkpoint.get("inputId")
        tool_use_id = checkpoint.get("toolUseId")
        tool_name = checkpoint.get("toolName")
        decision_record = checkpoint.get("decision")
        decision = decision_record.get("value") if isinstance(decision_record, dict) else None
        if (
            not isinstance(input_id, str)
            or not input_id
            or not isinstance(tool_use_id, str)
            or not tool_use_id
            or decision not in {"allow_once", "deny"}
        ):
            raise RuntimeError(_("permission_resume_invalid: recovered Pipeline decision is incomplete"))

        snapshot = publisher.snapshot_store.load() or {}
        display = snapshot.get("display") if isinstance(snapshot.get("display"), dict) else {}
        permissions = display.get("permissions") if isinstance(display, dict) else []
        if isinstance(permissions, list) and any(
            isinstance(item, dict)
            and (item.get("inputId") == input_id or item.get("permissionId") == input_id)
            and item.get("pending") is False
            and item.get("decision") == decision
            for item in permissions
        ):
            return

        coordinates = checkpoint.get("pipelineCoordinates")
        coordinates = coordinates if isinstance(coordinates, dict) else {}
        if isinstance(coordinates.get("candidateStep"), dict):
            scope = "candidate_step"
        elif isinstance(coordinates.get("candidate"), dict):
            scope = "candidate"
        elif isinstance(coordinates.get("step"), dict):
            scope = "step"
        else:
            scope = "pipeline"
        resolved = await publisher.publish_manual(
            "permission_resolved",
            scope,
            status="working",
            data={
                "kind": "permission",
                "permissionId": input_id,
                "inputId": input_id,
                "toolUseId": tool_use_id,
                "toolName": tool_name,
                "decision": decision,
                "pending": False,
            },
            coordinates=coordinates,
            require_durable_metadata=True,
        )
        if resolved is None:
            raise RuntimeError(_("permission_resume_invalid: recovered Pipeline decision could not be published"))

    @staticmethod
    async def _publish_recovered_resource_selection(
        publisher: PipelineA2AEventPublisher,
        checkpoint: dict[str, Any],
    ) -> None:
        """Persist the claimed selector answer before the recovered tool executes."""

        input_id = checkpoint.get("inputId")
        tool_use_id = checkpoint.get("toolUseId")
        selector = checkpoint.get("selector")
        response = checkpoint.get("response")
        if (
            not isinstance(input_id, str)
            or not input_id
            or not isinstance(tool_use_id, str)
            or not tool_use_id
            or not isinstance(selector, dict)
            or not isinstance(response, dict)
            or response.get("status") not in {"selected", "canceled"}
        ):
            raise RuntimeError("resource_selection_resume_invalid: recovered Pipeline answer is incomplete")

        snapshot = publisher.snapshot_store.load() or {}
        control = snapshot.get("control") if isinstance(snapshot, dict) else None
        history = control.get("inputHistory") if isinstance(control, dict) else None
        if isinstance(history, list) and any(
            isinstance(item, dict)
            and item.get("eventType") == "input_received"
            and isinstance(item.get("data"), dict)
            and item["data"].get("inputId") == input_id
            for item in history
        ):
            return

        data: dict[str, Any] = {
            "schemaVersion": 1,
            "kind": "cloud_resource_selection",
            "inputId": input_id,
            "toolUseId": tool_use_id,
            "selectorId": selector.get("id"),
            "status": response.get("status"),
        }
        if response.get("status") == "selected":
            data.update(
                value=response.get("value"),
                label=response.get("label") or response.get("value"),
            )
        elif response.get("status") == "canceled" and isinstance(response.get("optionsEmpty"), bool):
            data["optionsEmpty"] = response["optionsEmpty"]
        coordinates = checkpoint.get("pipelineCoordinates")
        resolved = await publisher.publish_manual(
            "input_received",
            "step" if isinstance(coordinates, dict) and isinstance(coordinates.get("step"), dict) else "pipeline",
            status="working",
            data=data,
            coordinates=coordinates if isinstance(coordinates, dict) else None,
            require_durable_metadata=True,
            require_journal_metadata=True,
        )
        if resolved is None:
            raise RuntimeError("resource_selection_resume_invalid: recovered Pipeline answer could not be published")

    def _publisher(
        self,
        *,
        event_queue: Any,
        pipeline: Any,
        task_id: str,
        context_id: str,
        session_id: str,
        cwd: str,
    ) -> PipelineA2AEventPublisher:
        pipeline_dir = _pipeline_sidecar_dir(pipeline, cwd, session_id)
        context = PipelineA2AContext(
            pipeline_run_id=context_id,
            task_id=task_id,
            context_id=context_id,
            pipeline_name=getattr(pipeline, "pipeline_name", self._resolve_pipeline_name()),
            iac_code_session_id=session_id,
            parent_step_order=_pipeline_parent_step_order(pipeline),
            parent_step_ui_modes=_pipeline_parent_step_ui_modes(pipeline),
            candidate_step_order=_pipeline_candidate_step_order(pipeline),
            emit_stack_events=bool(getattr(pipeline, "emit_stack_events", False)),
            a2a_artifacts_by_step_id=_pipeline_a2a_artifacts_by_step_id(pipeline),
            trusted_workspace_root=cwd,
        )
        journal = A2APipelineJournal(pipeline_dir)
        translator = PipelineEventTranslator(context)
        try:
            translator.hydrate_from_events(journal.read_all_repairing_tail())
        except Exception:
            logger.warning("Failed to hydrate A2A pipeline translator from journal", exc_info=True)
        state_machine = getattr(pipeline, "state_machine", None)
        if state_machine is not None and not state_machine.is_complete:
            # A crash can persist RUNNING before step_started reaches the journal.
            # Resuming that attempt emits no new start; use its saved coordinate.
            step_id = state_machine.current_step.step_id
            translator.restore_parent_step(step_id, attempt=pipeline._current_step_attempt(step_id))
        artifact_store = self._artifact_store_for_session(cwd=cwd, session_id=session_id)
        flow_monitor = _pipeline_flow_monitor_for_session(
            cwd=cwd,
            session_id=session_id,
            context_id=context_id,
            task_id=task_id,
            pipeline_run_id=context.pipeline_run_id,
        )
        return PipelineA2AEventPublisher(
            event_queue=event_queue,
            translator=translator,
            journal=journal,
            snapshot_store=A2APipelineSnapshotStore(pipeline_dir),
            artifact_store=artifact_store,
            exposure_types=self._thinking_exposure_types,
            permission_input_registry=self._permission_input_registry,
            task_store=self._task_store,
            backup_commit_gate=_requires_backup_committed_publication,
            first_display_namespace=id(self._task_store),
            flow_monitor=flow_monitor,
            permission_wait_cwd=cwd,
            permission_wait_session_id=session_id,
        )

    def _install_backup_hook(
        self,
        publisher: PipelineA2AEventPublisher,
        *,
        pipeline: Any,
        cwd: str,
        session_id: str,
        task: Any,
        ctx: Any,
    ) -> None:
        async def before_enqueue(envelope: dict[str, Any]) -> bool:
            return await self._backup_before_pipeline_publication(
                envelope,
                publisher=publisher,
                pipeline=pipeline,
                cwd=cwd,
                session_id=session_id,
                task=task,
                ctx=ctx,
            )

        async def after_enqueue(envelope: dict[str, Any]) -> None:
            await self._backup_after_pipeline_publication(
                envelope,
                publisher=publisher,
                pipeline=pipeline,
                cwd=cwd,
                session_id=session_id,
                task=task,
                ctx=ctx,
            )

        async def after_backup_commit(envelope: dict[str, Any]) -> None:
            self._mirror_a2a_snapshots_for_pipeline_publication(envelope, task=task, ctx=ctx)

        publisher.before_enqueue = before_enqueue
        publisher.after_enqueue = after_enqueue
        publisher.after_backup_commit = after_backup_commit

    async def _backup_before_pipeline_publication(
        self,
        envelope: dict[str, Any],
        *,
        publisher: PipelineA2AEventPublisher,
        pipeline: Any,
        cwd: str,
        session_id: str,
        task: Any,
        ctx: Any,
    ) -> bool:
        reason = _backup_reason_for_pipeline_envelope(envelope)
        if reason is None:
            return True
        if reason in {BackupReason.TERMINAL, BackupReason.HANDOFF_READY}:
            if _is_pending_backup_publication_event(envelope):
                return True
        else:
            self._mirror_a2a_snapshots_for_pipeline_publication(envelope, task=task, ctx=ctx)
        if reason == BackupReason.INPUT_REQUIRED:
            self._activate_prepared_pending_question(ctx.runtime, envelope)
            self._activate_pending_pipeline_resume_input(ctx.runtime, envelope)
        await self._backup_pipeline_publication(
            envelope,
            publisher=publisher,
            pipeline=pipeline,
            cwd=cwd,
            session_id=session_id,
            task=task,
            ctx=ctx,
            reason=reason,
        )
        if reason == BackupReason.INPUT_REQUIRED:
            pending = publisher.durable_permission_for_envelope(envelope)
            if (
                pending is not None
                and envelope.get("eventType") == "permission_requested"
                and self._permission_input_registry is not None
            ):
                self._permission_input_registry.activate_durable_boundary(pending)
        return True

    async def _backup_after_pipeline_publication(
        self,
        envelope: dict[str, Any],
        *,
        publisher: PipelineA2AEventPublisher,
        pipeline: Any,
        cwd: str,
        session_id: str,
        task: Any,
        ctx: Any,
    ) -> None:
        reason = _backup_reason_for_pipeline_envelope(envelope)
        if reason not in {BackupReason.INPUT_REQUIRED, BackupReason.WAITING_INPUT}:
            return
        # INPUT_REQUIRED/WAITING_INPUT are backup-gated now. Their critical
        # commit happened in ``before_enqueue`` after journal persistence and
        # before external visibility; repeating it here would create a second
        # generation after publication.
        return

    def _prepare_suspended_permission_runtime_close(self, context_id: str) -> bool:
        control = current_execution_control()
        if control is None:
            return False
        control.set_permission_runtime_close_confirmation(
            partial(self._task_store.discard_context_runtime_for_input_handoff, context_id)
        )
        return True

    @staticmethod
    async def _delegate_or_backup(awaitable: Awaitable[Any]) -> Any:
        """Report a local job/checkpoint persistence failure as a blocked backup."""

        try:
            return await awaitable
        except SessionBackupHandoffError as exc:
            raise SessionBackupBlocked(str(exc)) from exc

    async def _backup_pipeline_publication(
        self,
        envelope: dict[str, Any],
        *,
        publisher: PipelineA2AEventPublisher,
        pipeline: Any,
        cwd: str,
        session_id: str,
        task: Any,
        ctx: Any,
        reason: BackupReason,
    ) -> None:
        publication_proofs = None
        if reason == BackupReason.HANDOFF_READY and envelope.get("visibility") == "committed":
            publication_proofs = {
                NORMAL_HANDOFF_PROOF_KEY: BackupPublicationProof.from_envelope(envelope),
            }
        try:
            pending = (
                publisher.durable_permission_for_envelope(envelope) if reason == BackupReason.INPUT_REQUIRED else None
            )
            coordinator = (
                self._permission_input_registry.backup_coordinator
                if self._permission_input_registry is not None
                else None
            )
            delegated = coordinator is not None and getattr(coordinator, "enabled", False)
            if pending is not None and self._permission_input_registry is not None:

                async def record_staged_generation(generation: int | None, _commit_id: str | None) -> None:
                    if generation is not None:
                        await self._task_store.record_expected_permission_backup_generation(task.task_id, generation)

                backup_result = await self._delegate_or_backup(
                    self._permission_input_registry.backup_durable_boundary(
                        pending,
                        cwd,
                        session_id,
                        backup_service=self._backup_service,
                        metrics=self._metrics,
                        on_staged=record_staged_generation,
                    )
                )
                if not delegated:
                    generation = staged_permission_backup_generation(backup_result)
                    if generation is not None:
                        await self._task_store.record_expected_permission_backup_generation(task.task_id, generation)
            elif delegated:
                assert coordinator is not None
                backup_result = await self._delegate_or_backup(
                    coordinator.register_boundary(
                        cwd=cwd,
                        session_id=session_id,
                        context_id=getattr(task, "context_id", "") or "",
                        execution_id=task.task_id,
                        boundary="pipeline_publication",
                        reason=reason,
                        publication_proofs=publication_proofs,
                    )
                )
            else:
                backup_result = await backup_session_async(
                    self._backup_service,
                    cwd,
                    session_id,
                    reason=reason,
                    critical=True,
                    metrics=self._metrics,
                    publication_proofs=publication_proofs,
                )
        except SessionBackupBlocked as exc:
            sidecar_synced = await _sync_pipeline_backup_blocked_sidecar(
                pipeline,
                reason=reason,
                step_id=_pipeline_step_id_from_envelope(envelope),
            )
            if not sidecar_synced:
                logger.warning("A2A pipeline backup_blocked sidecar state was not durably persisted")
                _record_backup_blocked_metric(self._metrics, reason=reason.value, recoverable=False)
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=envelope,
                    reason="backup_blocked_sidecar_persist_failed",
                )
                task.state = TASK_STATE_INPUT_REQUIRED
                task.touch()
                ctx.touch()
                self._task_store.mirror_task(task)
                self._task_store.mirror_context(ctx)
                raise _PipelineBackupBlockedTransitionError from exc
            backup_blocked_published = await self._publish_backup_blocked(
                publisher,
                reason=reason,
                exc=exc,
            )
            if not backup_blocked_published:
                logger.warning("A2A pipeline backup_blocked event was not durably published")
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=envelope,
                    reason="backup_blocked_publish_failed",
                )
            task.state = TASK_STATE_INPUT_REQUIRED
            task.touch()
            ctx.touch()
            self._task_store.mirror_task(task)
            self._task_store.mirror_context(ctx)
            raise _PipelineBackupBlockedTransitionError from exc

    def _mirror_a2a_snapshots_for_pipeline_publication(
        self,
        envelope: dict[str, Any],
        *,
        task: Any,
        ctx: Any,
    ) -> None:
        state = _task_state_for_pipeline_publication_envelope(envelope)
        if state == TASK_STATE_INPUT_REQUIRED:
            task_snapshot = copy.copy(task)
            task_snapshot.state = state
            created_at = envelope.get("createdAt")
            try:
                publication_time = datetime.fromisoformat(str(created_at).replace("Z", "+00:00")).timestamp()
            except (ValueError, TypeError, OverflowError):
                publication_time = task.updated_at
            task_snapshot.updated_at = max(task.updated_at, publication_time)
            context_snapshot = copy.copy(ctx)
            context_snapshot.active_task_id = None
            self._task_store.mirror_task(task_snapshot, refresh_timestamp=False)
            self._task_store.mirror_context(context_snapshot)
            return

        task.state = state
        if task.state in {TASK_STATE_COMPLETED, TASK_STATE_FAILED, TASK_STATE_CANCELED}:
            ctx.active_task_id = None
        task.touch()
        ctx.touch()
        self._task_store.mirror_task(task)
        self._task_store.mirror_context(ctx)

    async def _publish_backup_blocked(
        self,
        publisher: PipelineA2AEventPublisher,
        *,
        reason: BackupReason,
        exc: SessionBackupBlocked,
    ) -> bool:
        try:
            published = await publisher.publish_manual(
                "backup_blocked",
                "pipeline",
                status="input_required",
                data={
                    "reason": reason.value,
                    "error": _format_exception(exc),
                    "recoverable": True,
                },
                require_durable_metadata=True,
                require_journal_metadata=True,
            )
            if published is not None:
                _record_backup_blocked_metric(self._metrics, reason=reason.value, recoverable=True)
                return True
            _record_backup_blocked_metric(self._metrics, reason=reason.value, recoverable=False)
            return False
        except Exception as publish_exc:
            logger.warning(
                "Failed to publish A2A pipeline backup_blocked event error_type=%s",
                type(publish_exc).__name__,
            )
            _record_backup_blocked_metric(self._metrics, reason=reason.value, recoverable=False)
            return False

    async def _complete_backup_blocked_transition(self, *, task: Any, ctx: Any) -> None:
        task.state = TASK_STATE_INPUT_REQUIRED
        task.touch()
        ctx.touch()
        self._task_store.mirror_task(task)
        self._task_store.mirror_context(ctx)
        await self._notify_terminal_task(task_id=task.task_id, context_id=task.context_id, state=task.state)
        self._metrics.record_executor_error()

    def _artifact_store_for_session(self, *, cwd: str, session_id: str) -> Any | None:
        session_dir = SessionStorage().v2_session_dir(cwd, session_id)
        if session_dir is None:
            return self._artifact_store
        return artifact_store_for_session(session_dir)

    async def _select_stream(
        self,
        pipeline: Any,
        prompt: str,
        *,
        pipeline_input: PipelineUserInput,
        publisher: PipelineA2AEventPublisher,
        task_id: str,
        context_id: str,
        fresh_pipeline_factory: Callable[[], Any],
    ) -> _SelectedPipelineStream:
        status = getattr(pipeline, "sidecar_status", None)
        pipeline_dir = publisher.journal.pipeline_dir
        continuation_intent = None
        continuation_store = None
        if (pipeline_dir / "continuation-intent.json").is_file():
            continuation_store = PipelineContinuationStore(
                pipeline_dir,
                session_dir=pipeline_dir.parent.parent,
            )
            continuation_intent = continuation_store.load(context_id=context_id)
        if (
            continuation_intent is not None
            and continuation_intent.successor_task_id == task_id
            and continuation_intent.phase == "unsafe"
        ):
            raise PipelineContinuationUnsafeError(continuation_intent.unsafe_reason or "canceled checkpoint is unsafe")
        if (
            continuation_intent is not None
            and continuation_intent.successor_task_id == task_id
            and continuation_intent.phase == "running"
        ):
            assert continuation_store is not None
            if status == "waiting_input" and _sidecar_matches_task(
                publisher,
                task_id=task_id,
                context_id=context_id,
                sidecar_status=status,
            ):
                continuation_intent = continuation_store.pause_for_input(
                    successor_task_id=task_id,
                    expected_fence=continuation_intent.fence,
                )
            else:
                continuation_store.mark_unsafe(
                    successor_task_id=task_id,
                    checkpoint=continuation_intent.checkpoint,
                    expected_fence=continuation_intent.fence,
                    reason="successor_execution_outcome_unverified",
                )
                raise PipelineContinuationUnsafeError("successor_execution_outcome_unverified")
        is_successor = False
        if (
            continuation_intent is not None
            and continuation_intent.successor_task_id == task_id
            and continuation_intent.phase == "claimed"
        ):
            predecessor_snapshot = _authoritative_snapshot_for_task(
                snapshot_store=publisher.snapshot_store,
                journal=publisher.journal,
                task_id=continuation_intent.predecessor_task_id,
                context_id=context_id,
            )
            predecessor_events = _events_for_task_context(
                publisher.journal.read_all_repairing_tail(),
                task_id=continuation_intent.predecessor_task_id,
                context_id=context_id,
            )
            try:
                pipeline_meta = yaml.safe_load(
                    (publisher.journal.pipeline_dir.parent.parent / "pipeline" / "meta.yaml").read_text(
                        encoding="utf-8"
                    )
                )
            except (OSError, UnicodeError, yaml.YAMLError):
                pipeline_meta = None
            if isinstance(predecessor_snapshot, dict) and predecessor_events and isinstance(pipeline_meta, dict):
                is_successor = continuation_intent.checkpoint == checkpoint_identity(
                    {"a2a": predecessor_snapshot, "pipelineMeta": pipeline_meta},
                    predecessor_events[-1],
                )
            if not is_successor:
                assert continuation_store is not None
                continuation_store.mark_unsafe(
                    successor_task_id=task_id,
                    checkpoint=continuation_intent.checkpoint,
                    expected_fence=continuation_intent.fence,
                    reason="successor_checkpoint_fence_changed",
                )
                raise PipelineContinuationUnsafeError("successor_checkpoint_fence_changed")
        pending_backup_blocked = _pending_backup_blocked_input_from_sidecar(
            publisher,
            task_id=task_id,
            context_id=context_id,
        )
        if pending_backup_blocked is not None and status != "backup_blocked":
            sidecar_synced = await _sync_pipeline_backup_blocked_sidecar(
                pipeline,
                reason=_backup_reason_from_pending_backup_blocked_input(pending_backup_blocked),
                step_id=_pipeline_step_id_from_pending_input(pending_backup_blocked),
            )
            if not sidecar_synced:
                raise _active_sidecar_mismatch_error_from_publisher(
                    publisher,
                    context_id=context_id,
                    sidecar_status="backup_blocked",
                )
            status = getattr(pipeline, "sidecar_status", status)
        if status == "waiting_input":
            _raise_if_sidecar_restore_failed(pipeline, status)
            if not _sidecar_matches_task(publisher, task_id=task_id, context_id=context_id, sidecar_status=status):
                raise _active_sidecar_mismatch_error_from_publisher(
                    publisher,
                    context_id=context_id,
                    sidecar_status=status,
                )
            pending_ask = _pending_ask_input_from_sidecar(
                publisher,
                task_id=task_id,
                context_id=context_id,
            )
            if pending_ask is not None:
                return _SelectedPipelineStream(
                    pipeline=pipeline,
                    stream=_resume_pending_ask_user_question_stream(
                        pipeline=pipeline,
                        publisher=publisher,
                        pending_input=pending_ask,
                        prompt=prompt,
                        pipeline_input=pipeline_input,
                    ),
                )
            pending_pause = _pending_pipeline_pause_input_from_sidecar(
                publisher,
                task_id=task_id,
                context_id=context_id,
            )
            if pending_pause is not None:
                stream = (
                    pipeline.continue_from_sidecar(user_input=_pipeline_runner_input(pipeline_input))
                    if prompt
                    else pipeline.continue_from_sidecar()
                )
                return _SelectedPipelineStream(pipeline=pipeline, stream=stream)
            return _SelectedPipelineStream(
                pipeline=pipeline,
                stream=pipeline.resume(_pipeline_runner_input(pipeline_input)),
            )
        if status == "running":
            _raise_if_sidecar_restore_failed(pipeline, status)
            if not is_successor and not _sidecar_matches_task(
                publisher, task_id=task_id, context_id=context_id, sidecar_status=status
            ):
                raise _active_sidecar_mismatch_error_from_publisher(
                    publisher,
                    context_id=context_id,
                    sidecar_status=status,
                )
            pending_ask = _pending_ask_input_from_sidecar(
                publisher,
                task_id=task_id,
                context_id=context_id,
            )
            if pending_ask is not None:
                return _SelectedPipelineStream(
                    pipeline=pipeline,
                    stream=_resume_pending_ask_user_question_stream(
                        pipeline=pipeline,
                        publisher=publisher,
                        pending_input=pending_ask,
                        prompt=prompt,
                        pipeline_input=pipeline_input,
                    ),
                )
            pending_pause = _pending_pipeline_pause_input_from_sidecar(
                publisher,
                task_id=task_id,
                context_id=context_id,
            )
            if pending_pause is not None:
                stream = (
                    pipeline.continue_from_sidecar(user_input=_pipeline_runner_input(pipeline_input))
                    if prompt
                    else pipeline.continue_from_sidecar()
                )
                return _SelectedPipelineStream(pipeline=pipeline, stream=stream)
            if prompt:
                return _SelectedPipelineStream(
                    pipeline=pipeline,
                    stream=pipeline.continue_from_sidecar(user_input=_pipeline_runner_input(pipeline_input)),
                    accepts_user_input=True,
                )
            return _SelectedPipelineStream(pipeline=pipeline, stream=pipeline.continue_from_sidecar())
        if status == "backup_blocked":
            _raise_if_sidecar_restore_failed(pipeline, status)
            if not _sidecar_matches_task(publisher, task_id=task_id, context_id=context_id, sidecar_status=status):
                raise _active_sidecar_mismatch_error_from_publisher(
                    publisher,
                    context_id=context_id,
                    sidecar_status=status,
                )
            stream = (
                pipeline.continue_from_sidecar(user_input=_pipeline_runner_input(pipeline_input))
                if prompt
                else pipeline.continue_from_sidecar()
            )
            return _SelectedPipelineStream(pipeline=pipeline, stream=stream)
        if status in _TERMINAL_SIDECAR_STATUSES:
            if _terminal_sidecar_matches_task(publisher, status, task_id=task_id, context_id=context_id):
                return _SelectedPipelineStream(pipeline=pipeline, stream=_empty_stream())
            if is_successor and status in {"canceled", "user_aborted", "discarded"}:
                restore_canceled = getattr(pipeline, "restore_canceled_checkpoint_sync", None)
                if not callable(restore_canceled):
                    raise ValueError("Pipeline successor cannot restore the canceled checkpoint safely")
                restore_result = restore_canceled()
                if not getattr(restore_result, "ok", False) or getattr(restore_result, "status", None) != "canceled":
                    raise ValueError("Pipeline successor canceled checkpoint restore failed")
                safety_check = getattr(pipeline, "canceled_checkpoint_safety", None)
                if not callable(safety_check):
                    raise PipelineContinuationUnsafeError("checkpoint safety evidence is unavailable")
                safety = safety_check()
                model_safety_check = getattr(pipeline, "canceled_model_checkpoint_safety", None)
                if not getattr(safety, "safe", False) and callable(model_safety_check):
                    assert continuation_intent is not None
                    frozen_proof = continuation_intent.model_release_proof
                    proof = frozen_proof.to_dict() if frozen_proof is not None else None
                    safety = model_safety_check(continuation_intent, proof)
                if not getattr(safety, "safe", False):
                    reason = str(getattr(safety, "reason", None) or "canceled attempt outcome is unverified")
                    assert continuation_store is not None
                    assert continuation_intent is not None
                    continuation_store.mark_unsafe(
                        successor_task_id=task_id,
                        checkpoint=continuation_intent.checkpoint,
                        expected_fence=continuation_intent.fence,
                        reason=reason,
                    )
                    raise PipelineContinuationUnsafeError(reason)
                assert continuation_store is not None
                assert continuation_intent is not None
                return _SelectedPipelineStream(
                    pipeline=pipeline,
                    stream=pipeline.continue_from_sidecar(user_input=_pipeline_runner_input(pipeline_input)),
                    accepts_user_input=True,
                )
            pipeline = await self._fresh_pipeline_after_sidecar_mismatch(pipeline, fresh_pipeline_factory)
            return _SelectedPipelineStream(
                pipeline=pipeline,
                stream=pipeline.run(_pipeline_runner_input(pipeline_input)),
                accepts_user_input=True,
            )
        return _SelectedPipelineStream(
            pipeline=pipeline,
            stream=pipeline.run(_pipeline_runner_input(pipeline_input)),
            accepts_user_input=True,
        )

    async def _fresh_pipeline_after_sidecar_mismatch(
        self,
        pipeline: Any,
        fresh_pipeline_factory: Callable[[], Any],
    ) -> Any:
        self._clear_terminal_sidecar(pipeline)
        fresh_pipeline = fresh_pipeline_factory()
        if inspect.isawaitable(fresh_pipeline):
            return await fresh_pipeline
        return fresh_pipeline

    def _clear_terminal_sidecar(self, pipeline: Any) -> None:
        clear_sidecar = getattr(pipeline, "clear_sidecar", None)
        if not callable(clear_sidecar):
            return
        try:
            clear_sidecar()
        except Exception:
            logger.warning("Pipeline terminal sidecar cleanup failed", exc_info=True)

    async def _publish_terminal_sidecar_recovery_event(
        self,
        publisher: PipelineA2AEventPublisher,
        pipeline: Any,
        *,
        task_id: str,
        context_id: str,
    ) -> _TerminalSidecarRecoveryResult:
        sidecar_status = getattr(pipeline, "sidecar_status", None)
        terminal_event = _terminal_event_from_sidecar_status(sidecar_status)
        if terminal_event is None:
            return _TerminalSidecarRecoveryResult(published=False, available=False)
        event_type, status = terminal_event
        snapshot = publisher.snapshot_store.load()
        journal_events = _safe_read_pipeline_journal(publisher.journal)
        scoped_journal_events = _events_for_task_context(journal_events, task_id=task_id, context_id=context_id)
        if _terminal_publication_unavailable_blocks_recovery(scoped_journal_events):
            return _TerminalSidecarRecoveryResult(published=False, available=False)
        existing_terminal_event = _latest_terminal_a2a_event(scoped_journal_events)
        if existing_terminal_event is not None:
            existing_status = _terminal_status_from_a2a_event(existing_terminal_event)
            if existing_status != status:
                self._rebuild_terminal_recovery_snapshot(publisher, scoped_journal_events)
                return _TerminalSidecarRecoveryResult(published=False, available=False)
            if _terminal_snapshot_needs_journal_rebuild(
                snapshot,
                scoped_journal_events,
                status,
                task_id=task_id,
                context_id=context_id,
            ):
                self._rebuild_terminal_recovery_snapshot(publisher, scoped_journal_events)
            return _TerminalSidecarRecoveryResult(published=False, available=True)
        if _snapshot_has_conflicting_terminal_status(snapshot, status, task_id=task_id, context_id=context_id):
            return _TerminalSidecarRecoveryResult(published=False, available=False)
        if not _terminal_snapshot_needs_recovery_event(
            snapshot,
            status,
            task_id=task_id,
            context_id=context_id,
        ) and not _has_unacknowledged_committed_terminal_event(scoped_journal_events):
            return _TerminalSidecarRecoveryResult(published=False, available=True)

        closing_token = await self._drain_sub_pipeline_permissions_before_terminal(
            publisher,
            permanent=event_type == "pipeline_canceled",
        )
        try:
            published = await publisher.publish_manual(
                event_type,
                "pipeline",
                status=status,
                data={
                    "sidecarStatus": sidecar_status,
                    "recovered": True,
                },
            )
        except _PipelineBackupBlockedTransitionError:
            await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
            raise
        if published is None:
            await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
            await self._persist_terminal_publication_unavailable(
                publisher,
                terminal_envelope={
                    "eventType": event_type,
                    "status": status,
                    "visibility": _COMMITTED_BACKUP_VISIBILITY,
                },
                reason="terminal_recovery_publication_failed",
            )
            return _TerminalSidecarRecoveryResult(published=False, available=False)
        # 正常完成路径会在补发 terminal 的同时补发 normal handoff(驱动「↪ 普通对话」边界标记);
        # 重启恢复路径此前只补 terminal,导致交接标记缺失(Issue 4)。这里同样补发,幂等:仅当
        # 作用域内尚无 pipeline_handoff_ready 时才发,是否真正切普通对话仍由 pipeline 的
        # on_complete_policy 决定(cancel 等不在 apply_on 的终态自然不发)。
        if not _handoff_ready_present(scoped_journal_events):
            await self._publish_normal_handoff_ready(
                pipeline,
                publisher,
                _completed_event_data_from_sidecar_status(sidecar_status),
            )
        return _TerminalSidecarRecoveryResult(published=True, available=True)

    def _rebuild_terminal_recovery_snapshot(
        self,
        publisher: PipelineA2AEventPublisher,
        journal_events: list[dict[str, Any]],
    ) -> None:
        try:
            snapshot = reduce_pipeline_events(journal_events)
            publisher.snapshot_store.save(snapshot)
        except Exception:
            logger.warning("Failed to rebuild A2A pipeline terminal recovery snapshot", exc_info=True)

    async def _publish_pipeline_terminal_event(
        self,
        publisher: PipelineA2AEventPublisher | None,
        *,
        event_type: str,
        status: str,
        data: dict[str, Any],
    ) -> bool:
        if publisher is None:
            return False
        closing_token = None
        try:
            closing_token = await self._drain_sub_pipeline_permissions_before_terminal(
                publisher,
                permanent=event_type == "pipeline_canceled",
            )
            published = await publisher.publish_manual(event_type, "pipeline", status=status, data=data)
            if published is None:
                await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope={
                        "eventType": event_type,
                        "status": status,
                        "visibility": _COMMITTED_BACKUP_VISIBILITY,
                    },
                    reason="terminal_publication_failed",
                )
                return False
            return True
        except _PipelineBackupBlockedTransitionError:
            await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
            raise
        except Exception:
            await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
            logger.warning("Failed to publish A2A pipeline terminal event", exc_info=True)
            return False

    async def _maybe_publish_terminal_with_normal_handoff(
        self,
        pipeline: Any,
        publisher: PipelineA2AEventPublisher,
        event: Any,
    ) -> _TerminalHandoffPublishResult:
        if not isinstance(event, PipelineEvent) or event.type != PipelineEventType.PIPELINE_COMPLETED:
            return _TerminalHandoffPublishResult(attempted=False, terminal_available=False)

        publication = self._normal_handoff_publication(pipeline, event.data or {})
        if publication is None:
            return _TerminalHandoffPublishResult(attempted=False, terminal_available=False)

        terminal_envelopes = publisher.translator.translate(event)
        terminal_envelope = next(
            (
                envelope
                for envelope in terminal_envelopes
                if _backup_reason_for_pipeline_envelope(envelope) == BackupReason.TERMINAL
            ),
            None,
        )
        if terminal_envelope is None:
            logger.warning("Skipping A2A pipeline handoff transaction because terminal envelope was not translated")
            return _TerminalHandoffPublishResult(attempted=True, terminal_available=False)

        terminal_available = await self._publish_terminal_handoff_transaction(
            pipeline,
            publisher,
            terminal_envelope=terminal_envelope,
            publication=publication,
        )
        return _TerminalHandoffPublishResult(attempted=True, terminal_available=terminal_available)

    async def _publish_manual_terminal_with_normal_handoff(
        self,
        pipeline: Any,
        publisher: PipelineA2AEventPublisher,
        *,
        event_type: str,
        status: str,
        terminal_data: dict[str, Any],
        handoff_data: dict[str, Any],
    ) -> _TerminalHandoffPublishResult:
        closing_token = await self._drain_sub_pipeline_permissions_before_terminal(
            publisher,
            permanent=event_type == "pipeline_canceled",
        )
        publication = self._normal_handoff_publication(pipeline, handoff_data)
        if publication is None:
            await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
            return _TerminalHandoffPublishResult(attempted=False, terminal_available=False)
        terminal_envelope = publisher.translator.manual_event(
            event_type,
            "pipeline",
            status=status,
            data=terminal_data,
        )
        try:
            terminal_available = await self._publish_terminal_handoff_transaction(
                pipeline,
                publisher,
                terminal_envelope=terminal_envelope,
                publication=publication,
            )
        except _PipelineBackupBlockedTransitionError:
            await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
            raise
        if not terminal_available:
            await self._reopen_sub_pipeline_permissions_after_terminal_fallback(closing_token)
        return _TerminalHandoffPublishResult(attempted=True, terminal_available=terminal_available)

    async def _publish_terminal_handoff_transaction(
        self,
        pipeline: Any,
        publisher: PipelineA2AEventPublisher,
        *,
        terminal_envelope: dict[str, Any],
        publication: _NormalHandoffPublication,
    ) -> bool:
        handoff_envelope = publisher.translator.manual_event(
            "pipeline_handoff_ready",
            "pipeline",
            status=publication.status,
            data=publication.data,
        )
        pending_terminal_envelope = _pending_backup_publication_envelope(terminal_envelope)
        pending_handoff_envelope = _pending_backup_publication_envelope(handoff_envelope)
        pending_terminal_safe_envelope = await publisher.persist_envelope(
            pending_terminal_envelope,
            require_journal_metadata=True,
        )
        if pending_terminal_safe_envelope is None:
            await self._persist_terminal_publication_unavailable(
                publisher,
                terminal_envelope=terminal_envelope,
                reason="pending_terminal_persist_failed",
            )
            return False
        pending_handoff_safe_envelope = await publisher.persist_envelope(
            pending_handoff_envelope,
            require_journal_metadata=True,
        )
        if pending_handoff_safe_envelope is None:
            await self._persist_terminal_publication_unavailable(
                publisher,
                terminal_envelope=pending_terminal_safe_envelope,
                reason="pending_handoff_persist_failed",
            )
            return False

        async with publisher.delivery_transaction():
            committed_terminal_envelope = _committed_backup_publication_envelope(
                publisher,
                pending_terminal_safe_envelope,
            )
            committed_handoff_envelope = _committed_backup_publication_envelope(
                publisher,
                pending_handoff_safe_envelope,
            )
            terminal_safe_envelope = await publisher.persist_envelope(
                committed_terminal_envelope,
                require_journal_metadata=True,
            )
            if terminal_safe_envelope is None:
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=committed_terminal_envelope,
                    reason="committed_terminal_persist_failed",
                )
                return False
            handoff_safe_envelope = await publisher.persist_envelope(
                committed_handoff_envelope,
                require_journal_metadata=True,
            )
            if handoff_safe_envelope is None:
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=terminal_safe_envelope,
                    reason="committed_handoff_persist_failed",
                )
                return False
            if not await self._run_before_enqueue_hook(publisher, terminal_safe_envelope):
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=terminal_safe_envelope,
                    reason="committed_terminal_before_enqueue_failed",
                )
                return False
            if not await self._run_before_enqueue_hook(publisher, handoff_safe_envelope):
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=terminal_safe_envelope,
                    reason="committed_handoff_before_enqueue_failed",
                )
                return False
            terminal_ack_envelope = await publisher.persist_backup_committed_ack(terminal_safe_envelope)
            if terminal_ack_envelope is None:
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=terminal_safe_envelope,
                    reason="committed_terminal_backup_ack_failed",
                )
                return False
            handoff_ack_envelope = await publisher.persist_backup_committed_ack(handoff_safe_envelope)
            if not await publisher.enqueue_persisted(terminal_safe_envelope, run_before_enqueue=False):
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=terminal_safe_envelope,
                    reason="committed_terminal_enqueue_failed",
                )
                return False
            if not await publisher.enqueue_persisted(
                backup_committed_delivery_envelope(terminal_ack_envelope, terminal_safe_envelope),
                run_before_enqueue=False,
            ):
                await self._persist_terminal_publication_unavailable(
                    publisher,
                    terminal_envelope=terminal_safe_envelope,
                    reason="committed_terminal_backup_ack_enqueue_failed",
                )
                return False
            await publisher._run_after_backup_commit_hook(terminal_safe_envelope)
            if handoff_ack_envelope is None:
                await self._persist_and_enqueue_handoff_publication_unavailable(
                    publisher,
                    handoff_envelope=handoff_safe_envelope,
                    reason="committed_handoff_backup_ack_failed",
                )
                return True
            if await publisher.enqueue_persisted(
                handoff_safe_envelope,
                run_before_enqueue=False,
                # loopback web 主转录 translator 只从 enqueue_local_pipeline_envelope 收信封;
                # 缺了这行 handoff 就只落远程/journal,实时跑看不到「↪ 普通对话」/结局彩条,
                # 只有 reload 从 journal 重建才出现。传 committed(非 safe/脱敏)信封,与
                # ``_persist_backup_gated_publication`` 的直通语义一致(未脱敏本地路径供 web 用)。
                local_envelope=committed_handoff_envelope,
            ):
                if not await publisher.enqueue_persisted(
                    backup_committed_delivery_envelope(handoff_ack_envelope, handoff_safe_envelope),
                    run_before_enqueue=False,
                ):
                    await self._persist_and_enqueue_handoff_publication_unavailable(
                        publisher,
                        handoff_envelope=handoff_safe_envelope,
                        reason="committed_handoff_backup_ack_enqueue_failed",
                    )
                    return True
                await publisher._run_after_backup_commit_hook(handoff_safe_envelope)
                _persist_normal_handoff_summary(pipeline, publication.summary)
            else:
                await self._persist_handoff_publication_unavailable(
                    publisher,
                    handoff_envelope=handoff_safe_envelope,
                    reason="committed_handoff_enqueue_failed",
                )
                return True
        return True

    async def _persist_terminal_publication_unavailable(
        self,
        publisher: PipelineA2AEventPublisher,
        *,
        terminal_envelope: dict[str, Any],
        reason: str,
    ) -> None:
        marker = publisher.translator.manual_event(
            "input_required",
            "pipeline",
            status="input_required",
            data={
                "kind": _TERMINAL_PUBLICATION_UNAVAILABLE_KIND,
                "reason": reason,
                "terminalEventId": terminal_envelope.get("eventId"),
                "terminalEventType": terminal_envelope.get("eventType"),
                "terminalVisibility": _publication_visibility_from_event(terminal_envelope),
            },
        )
        persisted = await publisher.persist_envelope(
            marker,
            require_durable_metadata=True,
            require_journal_metadata=True,
        )
        if persisted is None:
            logger.warning("Failed to persist A2A pipeline terminal publication unavailable marker")

    async def _persist_and_enqueue_handoff_publication_unavailable(
        self,
        publisher: PipelineA2AEventPublisher,
        *,
        handoff_envelope: dict[str, Any],
        reason: str,
    ) -> None:
        persisted = await self._persist_handoff_publication_unavailable(
            publisher,
            handoff_envelope=handoff_envelope,
            reason=reason,
        )
        if persisted is None:
            return
        if not await publisher.enqueue_persisted(persisted, run_before_enqueue=False):
            logger.warning("Failed to enqueue A2A pipeline handoff publication unavailable marker")

    async def _persist_handoff_publication_unavailable(
        self,
        publisher: PipelineA2AEventPublisher,
        *,
        handoff_envelope: dict[str, Any],
        reason: str,
    ) -> dict[str, Any] | None:
        raw_data = handoff_envelope.get("data")
        data = raw_data if isinstance(raw_data, dict) else {}
        marker = publisher.translator.manual_event(
            "pipeline_handoff_ready",
            "pipeline",
            status=str(handoff_envelope.get("status") or "input_required"),
            data={
                "action": _HANDOFF_PUBLICATION_UNAVAILABLE_ACTION,
                "targetMode": "pipeline",
                "outcome": data.get("outcome"),
                "summary": data.get("summary"),
                "unavailable": True,
                "reason": reason,
                "handoffEventId": handoff_envelope.get("eventId"),
            },
        )
        persisted = await publisher.persist_envelope(
            marker,
            require_durable_metadata=True,
            require_journal_metadata=True,
        )
        if persisted is None:
            logger.warning("Failed to persist A2A pipeline handoff publication unavailable marker")
        return persisted

    async def _run_before_enqueue_hook(
        self,
        publisher: PipelineA2AEventPublisher,
        envelope: dict[str, Any],
    ) -> bool:
        if publisher.before_enqueue is None:
            return True
        should_enqueue = publisher.before_enqueue(envelope)
        if inspect.isawaitable(should_enqueue):
            should_enqueue = await should_enqueue
        return should_enqueue is not False

    async def _maybe_publish_normal_handoff_ready(
        self,
        pipeline: Any,
        publisher: PipelineA2AEventPublisher,
        event: Any,
    ) -> None:
        if not isinstance(event, PipelineEvent) or event.type != PipelineEventType.PIPELINE_COMPLETED:
            return

        await self._publish_normal_handoff_ready(pipeline, publisher, event.data or {})

    def _normal_handoff_publication(
        self,
        pipeline: Any,
        event_data: dict[str, Any],
    ) -> _NormalHandoffPublication | None:
        should_switch_to_normal = getattr(pipeline, "should_switch_to_normal", None)
        if not callable(should_switch_to_normal):
            return None
        try:
            if not bool(should_switch_to_normal(event_data)):
                return None
            summary = pipeline.build_normal_handoff_summary(event_data)
            storage = getattr(pipeline, "_session_storage", None)
            if storage is not None:
                summary = include_original_user_request(summary, storage.load(pipeline._cwd, pipeline._session_id))
            outcome = terminal_outcome_from_completed_event(event_data)
        except _PipelineBackupBlockedTransitionError:
            raise
        except Exception:
            logger.warning("Failed to build A2A pipeline normal handoff event", exc_info=True)
            return None

        data = {
            "action": "switch_to_normal",
            "targetMode": "normal",
            "outcome": outcome,
            "summary": summary,
        }
        cleanup = _pipeline_cleanup_handoff_data(pipeline)
        if cleanup is not None:
            data["cleanup"] = cleanup
        return _NormalHandoffPublication(
            status=_handoff_status_from_outcome(outcome),
            data=data,
            summary=summary,
        )

    async def _publish_normal_handoff_ready(
        self,
        pipeline: Any,
        publisher: PipelineA2AEventPublisher,
        event_data: dict[str, Any],
    ) -> None:
        publication = self._normal_handoff_publication(pipeline, event_data)
        if publication is None:
            return

        try:
            published = await publisher.publish_manual(
                "pipeline_handoff_ready",
                "pipeline",
                status=publication.status,
                data=publication.data,
            )
        except _PipelineBackupBlockedTransitionError:
            raise
        if published is not None:
            _persist_normal_handoff_summary(pipeline, publication.summary)

    def _track_pending_question(
        self,
        runtime: A2APipelineRuntime,
        publisher: PipelineA2AEventPublisher,
        event: Any,
    ) -> None:
        question = _ask_user_question_from(event)
        if question is None:
            return
        envelope = publisher.last_envelope
        if not isinstance(envelope, dict) or envelope.get("eventType") != "input_required":
            return
        if question.response_future is None or question.response_future.done():
            if runtime.preparing_question is question:
                runtime.preparing_question = None
            return
        runtime.pending_question = _PendingAskUserQuestion(event=question, envelope=dict(envelope))
        if runtime.preparing_question is question:
            runtime.preparing_question = None

    @staticmethod
    def _prepare_pending_question(runtime: A2APipelineRuntime, event: Any) -> None:
        question = _ask_user_question_from(event)
        if question is None:
            return
        future = question.response_future
        if future is not None and not future.done():
            runtime.question_answer_in_flight.clear()
            runtime.question_answer_settled.clear()
            runtime.preparing_question = question

    @staticmethod
    async def _wait_for_prepublication_question_answer(runtime: A2APipelineRuntime, event: Any) -> bool:
        question = _ask_user_question_from(event)
        if question is None:
            return False
        if runtime.question_answer_in_flight.is_set():
            await runtime.question_answer_settled.wait()
        future = question.response_future
        return future is not None and future.done() and not future.cancelled()

    @staticmethod
    def _activate_prepared_pending_question(runtime: Any, envelope: dict[str, Any]) -> None:
        if not isinstance(runtime, A2APipelineRuntime) or envelope.get("eventType") != "input_required":
            return
        data = envelope.get("data")
        if not isinstance(data, dict) or data.get("kind") != "ask_user_question":
            return
        question = runtime.preparing_question
        if not isinstance(question, AskUserQuestionEvent):
            return
        tool_use_id = str(data.get("toolUseId") or "")
        if tool_use_id and tool_use_id != question.tool_use_id:
            return
        future = question.response_future
        if future is None or future.done():
            runtime.preparing_question = None
            return
        runtime.pending_question = _PendingAskUserQuestion(event=question, envelope=dict(envelope))
        runtime.preparing_question = None

    async def _route_pending_question_answer(self, runtime: Any, pipeline_input: PipelineUserInput) -> str:
        pipeline_input = normalize_pipeline_user_input(pipeline_input)
        prompt = pipeline_input.display_text
        pending = getattr(runtime, "pending_question", None)
        if not isinstance(pending, _PendingAskUserQuestion):
            return _PENDING_QUESTION_NOT_ROUTED

        question = pending.event
        future = question.response_future
        if future is None or future.done():
            runtime.pending_question = None
            return _PENDING_QUESTION_STALE_FINISHED

        publisher = getattr(runtime, "publisher", None)
        publish_manual = getattr(publisher, "publish_manual", None)
        if not callable(publish_manual):
            return _PENDING_QUESTION_NOT_ROUTED

        answer = _ask_user_question_answer_from_prompt(question, prompt)
        answer_in_flight = getattr(runtime, "question_answer_in_flight", None)
        answer_settled = getattr(runtime, "question_answer_settled", None)
        if not isinstance(answer_in_flight, asyncio.Event):
            answer_in_flight = asyncio.Event()
            runtime.question_answer_in_flight = answer_in_flight
        if not isinstance(answer_settled, asyncio.Event):
            answer_settled = asyncio.Event()
            runtime.question_answer_settled = answer_settled
        if answer_in_flight.is_set():
            await answer_settled.wait()
            return _PENDING_QUESTION_STALE_FINISHED
        answer_in_flight.set()
        answer_settled.clear()
        try:
            published = await publish_manual(
                "input_received",
                str(pending.envelope.get("scope") or "pipeline"),
                status="working",
                data={
                    "kind": "ask_user_question",
                    "inputId": _pending_input_id(pending.envelope, question),
                    "toolUseId": question.tool_use_id,
                    "answerTextLength": len(prompt),
                    "selectedId": answer["selected_id"],
                    "selectedLabel": answer["selected_label"],
                    "freeText": answer["free_text"],
                    "freeTextLength": len(answer["free_text"]),
                    **_ask_user_question_echo(pending.envelope.get("data")),
                },
                coordinates=_coordinates_from_envelope(pending.envelope),
            )
            if published is None:
                return _PENDING_QUESTION_NOT_ROUTED
            if future.done():
                runtime.pending_question = None
                return _PENDING_QUESTION_STALE_FINISHED

            if pipeline_input.has_images:
                inject_pending_question_supplement = getattr(
                    getattr(runtime, "pipeline", None),
                    "inject_pending_question_supplement",
                    None,
                )
                if callable(inject_pending_question_supplement):
                    try:
                        injection_kwargs: dict[str, Any] = {"envelope": pending.envelope}
                        if "input_acceptance" in inspect.signature(inject_pending_question_supplement).parameters:
                            injection_kwargs["input_acceptance"] = pipeline_input.acceptance
                        injected = inject_pending_question_supplement(pipeline_input.content, **injection_kwargs)
                        if inspect.isawaitable(injected):
                            injected = await injected
                    except Exception:
                        await self._restore_pending_question_input_required(runtime, pending)
                        raise
                    if injected is False:
                        await self._restore_pending_question_input_required(runtime, pending)
                        raise RuntimeError(_("A2A ask_user_question image supplement could not be delivered."))
                else:
                    await self._restore_pending_question_input_required(runtime, pending)
                    raise RuntimeError(_("A2A pipeline cannot accept ask_user_question image supplement."))
            if pipeline_input.acceptance is not None:
                try:
                    pipeline_input.acceptance.accept()
                except Exception:
                    await self._restore_pending_question_input_required(runtime, pending)
                    raise
            future.set_result(answer)
            runtime.pending_question = None
            return _PENDING_QUESTION_ANSWERED
        finally:
            answer_in_flight.clear()
            answer_settled.set()

    async def _route_pending_pipeline_resume_input(
        self,
        runtime: Any,
        publisher: PipelineA2AEventPublisher,
        *,
        task_id: str,
        context_id: str,
        pipeline_input: PipelineUserInput,
    ) -> bool:
        if not isinstance(runtime, A2APipelineRuntime):
            return False
        pending = runtime.pending_resume_envelope
        if not _pending_pipeline_resume_envelope_matches(pending, task_id=task_id, context_id=context_id):
            pending = _pending_pipeline_resume_input_from_sidecar(
                publisher,
                task_id=task_id,
                context_id=context_id,
            )
        if pending is None:
            return False
        if runtime.pending_resume_input is not None:
            raise InvalidParamsError(_("Pending Pipeline input is already being processed."))

        runtime.pending_resume_input = normalize_pipeline_user_input(pipeline_input)
        runtime.pending_resume_error = None
        runtime.pending_resume_settled.clear()
        runtime.restart_after_interrupt = True
        try:
            await self._publish_staged_pipeline_resume_working(
                runtime,
                publisher,
                task_id=task_id,
                context_id=context_id,
            )
        except BaseException as exc:
            runtime.restart_after_interrupt = False
            self._fail_pending_pipeline_resume_input(runtime, exc)
            raise
        _restart_requested_event(runtime).set()
        await runtime.pending_resume_settled.wait()
        if runtime.pending_resume_error is not None:
            raise RuntimeError(_("Pending Pipeline input could not be consumed.")) from runtime.pending_resume_error
        return True

    async def _publish_staged_pipeline_resume_working(
        self,
        runtime: A2APipelineRuntime,
        publisher: PipelineA2AEventPublisher,
        *,
        task_id: str,
        context_id: str,
    ) -> None:
        """Keep the live A2A task open until the staged input is truly consumed."""

        async def publish_working() -> None:
            await self._publish_status(
                publisher.event_queue,
                task_id=task_id,
                context_id=context_id,
                state=TaskState.TASK_STATE_WORKING,
            )

        outbound = runtime.outbound
        if outbound is not None:
            # Queue behind the backup-gated INPUT_REQUIRED batch and ahead of
            # the close/restart control item.  This avoids acknowledging input
            # consumption early while preventing the SDK from ending the live
            # task at the transient INPUT_REQUIRED status.
            await outbound.run_serialized(publish_working)
            return
        async with publisher.delivery_transaction():
            await publish_working()

    @staticmethod
    def _activate_pending_pipeline_resume_input(runtime: Any, envelope: dict[str, Any]) -> None:
        if not isinstance(runtime, A2APipelineRuntime) or envelope.get("eventType") != "input_required":
            return
        data = envelope.get("data")
        if not isinstance(data, dict) or data.get("kind") not in {
            "candidate_selection",
            "deployment_confirmation",
        }:
            return
        runtime.pending_resume_envelope = dict(envelope)
        runtime.pending_resume_boundary_in_flight = True

    @staticmethod
    def _settle_pending_pipeline_resume_input(runtime: A2APipelineRuntime, event: Any) -> None:
        if not isinstance(event, PipelineEvent):
            return
        if event.type == PipelineEventType.USER_INPUT_REQUIRED and runtime.pending_resume_boundary_in_flight:
            # This is the original waiting boundary whose backup made the
            # response routable.  Clear the delivery marker even when no answer
            # has arrived yet; if an answer was staged during the backup, this
            # event is not a rejection of that answer.
            runtime.pending_resume_boundary_in_flight = False
            return
        if runtime.pending_resume_input is None:
            return
        if event.type == PipelineEventType.USER_INPUT_RECEIVED:
            runtime.pending_resume_envelope = None
            runtime.pending_resume_input = None
            runtime.pending_resume_error = None
            runtime.pending_resume_settled.set()
            return
        if event.type == PipelineEventType.USER_INPUT_REQUIRED:
            IacCodeA2APipelineExecutor._fail_pending_pipeline_resume_input(
                runtime,
                RuntimeError(_("Pipeline rejected the pending input.")),
            )

    @staticmethod
    def _fail_pending_pipeline_resume_input(runtime: A2APipelineRuntime, exc: BaseException) -> None:
        if runtime.pending_resume_input is None:
            return
        runtime.pending_resume_envelope = None
        runtime.pending_resume_input = None
        runtime.pending_resume_error = exc
        runtime.pending_resume_settled.set()

    async def _restore_pending_question_input_required(self, runtime: Any, pending: "_PendingAskUserQuestion") -> None:
        publisher = getattr(runtime, "publisher", None)
        publish_manual = getattr(publisher, "publish_manual", None)
        if not callable(publish_manual):
            return
        question = pending.event
        envelope = pending.envelope if isinstance(pending.envelope, dict) else {}
        data = {
            "kind": "ask_user_question",
            "inputId": _pending_input_id(envelope, question),
            "toolUseId": question.tool_use_id,
            "question": question.question,
            "prompt": question.question,
            "options": question.options if isinstance(question.options, list) else [],
            "allowFreeText": question.allow_free_text,
            "freeTextPrompt": question.free_text_prompt,
            "required": True,
        }
        await publish_manual(
            "input_required",
            str(envelope.get("scope") or "pipeline"),
            status="input_required",
            data=data,
            coordinates=_coordinates_from_envelope(envelope),
        )

    async def _fail_already_active(
        self,
        event_queue: Any,
        *,
        task: Any,
        task_id: str,
        context_id: str,
        preserve_task_record: bool = False,
    ) -> None:
        if not preserve_task_record:
            task.state = TASK_STATE_FAILED
            self._task_store.mirror_task(task)
        await self._publish_status(
            event_queue,
            task_id=task_id,
            context_id=context_id,
            state=TaskState.TASK_STATE_FAILED,
            text=_("Task is already working."),
        )
        if not preserve_task_record:
            await self._notify_terminal_task(task_id=task.task_id, context_id=task.context_id, state=task.state)
            self._metrics.record_task_failed()

    async def _publish_exception_status(
        self,
        event_queue: Any,
        *,
        task: Any,
        task_id: str,
        context_id: str,
        exc: Exception,
        preserve_task_record: bool = False,
        pipeline_publisher: PipelineA2AEventPublisher | None = None,
        pipeline_runtime: A2APipelineRuntime | None = None,
    ) -> None:
        if isinstance(exc, PipelineTransportDeliveryClosedError) and pipeline_publisher is not None:
            committed_status = _committed_terminal_status_for_task_context(
                pipeline_publisher,
                task_id=task_id,
                context_id=context_id,
            )
            if committed_status is not None:
                logger.info(
                    "Preserving committed A2A pipeline terminal after transport closed status=%s",
                    committed_status,
                )
                if not preserve_task_record:
                    task.state = _task_state_from_a2a_status(committed_status)
                    self._task_store.mirror_task(task)
                    await self._notify_terminal_task(
                        task_id=task.task_id,
                        context_id=task.context_id,
                        state=task.state,
                    )
                    self._record_state(task.state)
                return

        try:
            diagnostic = PipelineFailureDiagnostic.from_exception(exc, task_id=task_id, context_id=context_id)
            logger.warning(
                "A2A pipeline failure diagnostic task_id=%s context_id=%s exception_type=%s guard_reason=%s "
                "source_module=%s source_function=%s source_line=%s",
                diagnostic.task_id,
                diagnostic.context_id,
                diagnostic.exception_type,
                diagnostic.guard_reason,
                diagnostic.source_module,
                diagnostic.source_function,
                diagnostic.source_line,
            )
        except Exception:
            # Diagnostics must not interrupt the existing task/status publication.
            pass

        retryable = _is_retryable_executor_error(exc)
        task_state = TASK_STATE_INPUT_REQUIRED if retryable else TASK_STATE_FAILED
        text = _retry_text() if retryable else _format_exception(exc)
        failure = None if retryable else public_error(message=text, error_type=type(exc).__name__)
        terminal_status_available = retryable or preserve_task_record
        if not retryable and not preserve_task_record:

            async def publish_failed_terminal() -> bool:
                return await self._publish_pipeline_terminal_event(
                    pipeline_publisher,
                    event_type="pipeline_failed",
                    status="failed",
                    data={
                        "source": "executor",
                        "errorSummary": text,
                        "errorDetails": _public_error_details_for_a2a(failure.details) if failure is not None else {},
                    },
                )

            if pipeline_runtime is not None and pipeline_publisher is not None:
                terminal_status_available = await self._run_external_terminal_publication(
                    pipeline_runtime,
                    publish_failed_terminal,
                )
            else:
                terminal_status_available = await publish_failed_terminal()
        if not terminal_status_available:
            task_state = TASK_STATE_INPUT_REQUIRED
        await self._publish_status(
            event_queue,
            task_id=task_id,
            context_id=context_id,
            state=_a2a_state_from_task_state(task_state),
            text=text,
        )
        if not preserve_task_record:
            task.state = task_state
            self._task_store.mirror_task(task)
            await self._notify_terminal_task(task_id=task.task_id, context_id=task.context_id, state=task.state)
        self._metrics.record_executor_error()
        if not retryable and not preserve_task_record and terminal_status_available:
            self._metrics.record_task_failed()

    async def _publish_status(
        self,
        event_queue: Any,
        *,
        task_id: str,
        context_id: str,
        state: int,
        text: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        message = None
        if text:
            message = Message(
                message_id=f"{task_id}-{state}",
                task_id=task_id,
                context_id=context_id,
                role=Role.ROLE_AGENT,
                parts=[make_text_part(text)],
            )
        status = TaskStatus(state=TaskState.Name(state), message=message)
        status.timestamp.GetCurrentTime()
        update = TaskStatusUpdateEvent(task_id=task_id, context_id=context_id, status=status)
        if metadata is not None:
            ParseDict(metadata, update.metadata)
        await event_queue.enqueue_event(update)

    async def _notify_terminal_task(self, *, task_id: str, context_id: str, state: str) -> None:
        if self._push_notifier is None:
            return
        try:
            await self._push_notifier.notify_task_state(task_id=task_id, context_id=context_id, state=state)
        except Exception:
            logger.warning("A2A push notification failed", exc_info=True)

    def _record_state(self, state: str) -> None:
        if state == TASK_STATE_FAILED:
            self._metrics.record_task_failed()
        elif state == TASK_STATE_CANCELED:
            self._metrics.record_task_canceled()
        else:
            self._metrics.record_turn_completed()

    async def _mark_user_aborted(self, pipeline: Any) -> None:
        mark_user_aborted = getattr(pipeline, "mark_user_aborted", None)
        if not callable(mark_user_aborted):
            return
        try:
            result = mark_user_aborted("A2A task canceled")
            if inspect.isawaitable(result):
                await result
        except Exception:
            logger.warning("Pipeline mark_user_aborted failed", exc_info=True)


async def _empty_stream() -> AsyncIterator[Any]:
    if False:
        yield None


def _pipeline_starts_with_wiki(name: str) -> bool:
    from iac_code.pipeline import discover_pipelines
    from iac_code.utils.bundled_data import load_bundled_data

    directory = discover_pipelines().get(name)
    if directory is None:
        return False
    try:
        raw = load_bundled_data(directory / "pipeline.yaml", format="yaml")
        first = raw["steps"][0]
        # Gated entry steps can change the initial query/route. Leave those
        # to the ordinary step-owned search rather than speculate on inference.
        return first.get("enabled_when") is None and first.get("config", {}).get("wiki_search_on_enter") is True
    except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError, yaml.YAMLError):
        return False


def _pipeline_runner_input(pipeline_input: PipelineUserInput) -> PipelineUserInput | str:
    return (
        pipeline_input
        if pipeline_input.has_images or getattr(pipeline_input, "acceptance", None) is not None
        else pipeline_input.display_text
    )


def _backup_reason_for_pipeline_envelope(envelope: dict[str, Any]) -> BackupReason | None:
    event_type = envelope.get("eventType")
    status = envelope.get("status")
    if event_type == "backup_blocked":
        return None
    if event_type in {"permission_requested", "permission_resolved"}:
        return BackupReason.INPUT_REQUIRED
    if event_type == "pipeline_handoff_ready":
        return BackupReason.HANDOFF_READY
    if event_type in {"pipeline_completed", "pipeline_failed", "pipeline_canceled"}:
        return BackupReason.TERMINAL
    if status in _TERMINAL_A2A_STATUSES:
        return BackupReason.TERMINAL
    if event_type == "input_required" or status in _WAITING_A2A_STATUSES:
        return BackupReason.WAITING_INPUT if status == "waiting_input" else BackupReason.INPUT_REQUIRED
    return None


def _backup_reason_from_pending_backup_blocked_input(pending_input: dict[str, Any]) -> BackupReason:
    backup_blocked = pending_input.get("backupBlocked")
    raw_reason = backup_blocked.get("reason") if isinstance(backup_blocked, dict) else pending_input.get("reason")
    if isinstance(raw_reason, BackupReason):
        return raw_reason
    try:
        return BackupReason(str(raw_reason))
    except ValueError:
        return BackupReason.PIPELINE_STEP_COMPLETED


def _pipeline_step_id_from_envelope(envelope: dict[str, Any]) -> str | None:
    step = envelope.get("step")
    if not isinstance(step, dict):
        return None
    step_id = _string_value(step.get("id") or step.get("stepId") or step.get("step_id"))
    return step_id or None


def _pipeline_step_id_from_pending_input(pending_input: dict[str, Any]) -> str | None:
    step = pending_input.get("step")
    if not isinstance(step, dict):
        return None
    step_id = _string_value(step.get("id") or step.get("stepId") or step.get("step_id"))
    return step_id or None


async def _sync_pipeline_backup_blocked_sidecar(
    pipeline: Any,
    *,
    reason: BackupReason,
    step_id: str | None,
) -> bool:
    save_backup_blocked_sidecar = getattr(pipeline, "_save_backup_blocked_sidecar", None)
    if callable(save_backup_blocked_sidecar):
        try:
            result = save_backup_blocked_sidecar(step_id, reason)
            if inspect.isawaitable(result):
                result = await result
            return result is not False
        except Exception as exc:
            logger.warning(
                "Failed to sync pipeline backup_blocked sidecar state error_type=%s",
                type(exc).__name__,
            )
            return False
    try:
        setattr(pipeline, "sidecar_status", "backup_blocked")
        return True
    except Exception as exc:
        logger.warning(
            "Failed to mark pipeline backup_blocked sidecar status error_type=%s",
            type(exc).__name__,
        )
        return False


def _record_backup_blocked_metric(metrics: Any, *, reason: str, recoverable: bool) -> None:
    record_backup_blocked = getattr(metrics, "record_backup_blocked", None)
    if not callable(record_backup_blocked):
        return
    try:
        record_backup_blocked(reason=reason, recoverable=recoverable)
    except Exception as exc:
        logger.debug("Failed to record A2A backup_blocked metric error_type=%s", type(exc).__name__)


def _record_backup_succeeded_metric(metrics: Any, *, reason: str, critical: bool, retry_count: int) -> None:
    record_backup_succeeded = getattr(metrics, "record_backup_succeeded", None)
    if not callable(record_backup_succeeded):
        return
    try:
        record_backup_succeeded(reason=reason, critical=critical, retry_count=retry_count)
    except Exception as exc:
        logger.debug("Failed to record A2A backup_succeeded metric error_type=%s", type(exc).__name__)


def _record_backup_failed_metric(metrics: Any, *, reason: str, critical: bool, retry_count: int) -> None:
    record_backup_failed = getattr(metrics, "record_backup_failed", None)
    if not callable(record_backup_failed):
        return
    try:
        record_backup_failed(reason=reason, critical=critical, retry_count=retry_count)
    except Exception as exc:
        logger.debug("Failed to record A2A backup_failed metric error_type=%s", type(exc).__name__)


def _backup_retry_count(result: Any) -> int:
    value = getattr(result, "retry_count", 0)
    return value if isinstance(value, int) and value >= 0 else 0


def _backup_retry_count_from_exception(exc: BaseException) -> int:
    value = getattr(exc, "retry_count", 0)
    return value if isinstance(value, int) and value >= 0 else 0


def _requires_backup_committed_publication(envelope: dict[str, Any]) -> bool:
    if _publication_visibility_from_event(envelope) in {_PENDING_BACKUP_VISIBILITY, _COMMITTED_BACKUP_VISIBILITY}:
        return False
    return _backup_reason_for_pipeline_envelope(envelope) in {
        BackupReason.INPUT_REQUIRED,
        BackupReason.WAITING_INPUT,
        BackupReason.TERMINAL,
        BackupReason.HANDOFF_READY,
    }


def _pending_backup_publication_envelope(envelope: dict[str, Any]) -> dict[str, Any]:
    return pending_backup_publication_envelope(envelope)


def _committed_backup_publication_envelope(
    publisher: PipelineA2AEventPublisher,
    pending_envelope: dict[str, Any],
) -> dict[str, Any]:
    return _committed_backup_publication_envelope_from_translator(publisher.translator, pending_envelope)


def _committed_backup_publication_envelope_from_translator(
    translator: PipelineEventTranslator,
    pending_envelope: dict[str, Any],
) -> dict[str, Any]:
    return committed_backup_publication_envelope(translator, pending_envelope)


def _is_pending_backup_publication_event(event: dict[str, Any]) -> bool:
    raw_data = event.get("data")
    data = raw_data if isinstance(raw_data, dict) else {}
    return _publication_visibility_from_event(event) == _PENDING_BACKUP_VISIBILITY or data.get("backupPending") is True


def _is_committed_backup_publication_event(event: dict[str, Any]) -> bool:
    return _publication_visibility_from_event(event) == _COMMITTED_BACKUP_VISIBILITY


def _publication_visibility_from_event(event: dict[str, Any]) -> str | None:
    visibility = event.get("visibility")
    if isinstance(visibility, str):
        return visibility
    raw_data = event.get("data")
    data = raw_data if isinstance(raw_data, dict) else {}
    data_visibility = data.get("visibility")
    return data_visibility if isinstance(data_visibility, str) else None


def _task_state_for_pipeline_publication_envelope(envelope: dict[str, Any]) -> str:
    event_type = envelope.get("eventType")
    if event_type == "pipeline_completed":
        return TASK_STATE_COMPLETED
    if event_type == "pipeline_failed":
        return TASK_STATE_FAILED
    if event_type == "pipeline_canceled":
        return TASK_STATE_CANCELED
    return _task_state_from_a2a_status(envelope.get("status"))


async def _resume_pending_ask_user_question_stream(
    *,
    pipeline: Any,
    publisher: PipelineA2AEventPublisher,
    pending_input: dict[str, Any],
    prompt: str,
    pipeline_input: PipelineUserInput,
) -> AsyncIterator[Any]:
    pipeline_input = normalize_pipeline_user_input(pipeline_input)
    resume_ask_user_question = getattr(pipeline, "resume_ask_user_question", None)
    if not callable(resume_ask_user_question):
        raise RuntimeError("Pipeline cannot resume pending ask_user_question input.")

    answer = _ask_user_question_answer_from_pending_input(pending_input, prompt)
    tool_use_id = _string_value(pending_input.get("toolUseId") or pending_input.get("tool_use_id"))
    if not tool_use_id:
        raise RuntimeError("Pending ask_user_question input is missing toolUseId.")

    published = await publisher.publish_manual(
        "input_received",
        _string_value(pending_input.get("scope")) or "pipeline",
        status="working",
        data={
            "kind": "ask_user_question",
            "inputId": _string_value(pending_input.get("inputId") or pending_input.get("input_id"))
            or f"ask-{tool_use_id}",
            "toolUseId": tool_use_id,
            "answerTextLength": len(prompt),
            "selectedId": answer["selected_id"],
            "selectedLabel": answer["selected_label"],
            "freeText": answer["free_text"],
            "freeTextLength": len(answer["free_text"]),
            **_ask_user_question_echo(pending_input),
        },
        coordinates=_coordinates_from_pending_input(pending_input),
    )
    if published is None:
        raise RuntimeError("Failed to persist pending ask_user_question answer.")

    parameters = inspect.signature(resume_ask_user_question).parameters
    resume_kwargs: dict[str, Any] = {"tool_use_id": tool_use_id}
    if pipeline_input.acceptance is not None and "input_acceptance" in parameters:
        resume_kwargs["input_acceptance"] = pipeline_input.acceptance
    if pipeline_input.has_images:
        resume_kwargs["supplemental_input"] = pipeline_input
    if "pending_input" in parameters or any(
        parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters.values()
    ):
        resume_kwargs["pending_input"] = pending_input

    async for event in resume_ask_user_question(answer, **resume_kwargs):
        yield event


def _ask_user_question_from(event: Any) -> AskUserQuestionEvent | None:
    inner = event.inner if isinstance(event, SubPipelineStreamEvent) else event
    return inner if isinstance(inner, AskUserQuestionEvent) else None


def _resource_selection_from_stream_event(event: Any) -> CloudResourceSelectionEvent | None:
    inner = event
    while isinstance(inner, SubPipelineStreamEvent):
        inner = inner.inner
    return inner if isinstance(inner, CloudResourceSelectionEvent) else None


def _permission_request_from_stream_event(event: Any) -> PermissionRequestEvent | None:
    while isinstance(event, SubPipelineStreamEvent):
        event = event.inner
    return event if isinstance(event, PermissionRequestEvent) else None


def _sub_pipeline_permission_request_from_stream_event(event: Any) -> PermissionRequestEvent | None:
    if not isinstance(event, SubPipelineStreamEvent):
        return None
    return _permission_request_from_stream_event(event)


def _ask_user_question_answer_from_prompt(event: AskUserQuestionEvent, prompt: str) -> dict[str, str]:
    return _ask_user_question_answer_from_options(
        event.options,
        prompt,
        allow_free_text=event.allow_free_text,
    )


def _ask_user_question_answer_from_pending_input(pending_input: dict[str, Any], prompt: str) -> dict[str, str]:
    options = pending_input.get("options")
    allow_free_text = pending_input.get("allowFreeText")
    if not isinstance(allow_free_text, bool):
        allow_free_text = pending_input.get("allow_free_text")
    return _ask_user_question_answer_from_options(
        options if isinstance(options, list) else [],
        prompt,
        allow_free_text=True if not isinstance(allow_free_text, bool) else allow_free_text,
    )


def _ask_user_question_echo(source: Any) -> dict[str, Any]:
    """Non-private fields echoed from an ask_user_question ``input_required``
    onto its ``input_received`` so the answered envelope is self-contained.

    The web transcript rebuilds an answered ask card at ``input_received`` from
    the question + options. On a live *resume* run that is served by a fresh
    translator which never saw the paused run's ``input_required``, those fields
    are otherwise unavailable and the card collapses to ``{"question": ""}``.
    Echoing them here (the assistant's question and predefined options — already
    emitted verbatim one envelope earlier, never the user's free text) makes the
    envelope self-describing for both the resume and reload paths.
    """
    echo: dict[str, Any] = {}
    if not isinstance(source, dict):
        return echo
    question = source.get("question")
    if isinstance(question, str) and question:
        echo["question"] = question
    options = source.get("options")
    if isinstance(options, list):
        echo["options"] = options
    allow_free_text = source.get("allowFreeText")
    if not isinstance(allow_free_text, bool):
        allow_free_text = source.get("allow_free_text")
    if isinstance(allow_free_text, bool):
        echo["allowFreeText"] = allow_free_text
    return echo


def _ask_user_question_answer_from_options(
    options: list[Any],
    prompt: str,
    *,
    allow_free_text: bool,
) -> dict[str, str]:
    prompt_text = prompt.strip()
    option_index = _one_based_option_index(prompt_text, len(options))
    if option_index is not None:
        option = options[option_index]
        if isinstance(option, dict):
            return {
                "selected_id": _string_value(option.get("id")),
                "selected_label": _string_value(option.get("label")),
                "free_text": "",
            }

    for option in options:
        if not isinstance(option, dict):
            continue
        option_id = _string_value(option.get("id"))
        option_label = _string_value(option.get("label"))
        if prompt_text and prompt_text in {option_id, option_label}:
            return {
                "selected_id": option_id,
                "selected_label": option_label,
                "free_text": "",
            }

    if allow_free_text:
        return {
            "selected_id": "",
            "selected_label": "",
            "free_text": prompt,
        }

    return {
        "selected_id": "",
        "selected_label": prompt,
        "free_text": "",
    }


def _pending_ask_input_from_snapshot(
    snapshot: dict[str, Any] | None,
    *,
    task_id: str,
    context_id: str,
) -> dict[str, Any] | None:
    pending_input = _pending_input_from_snapshot(snapshot, task_id=task_id, context_id=context_id)
    if pending_input is None:
        return None
    kind = pending_input.get("kind")
    if kind != "ask_user_question":
        return None
    return pending_input


def _pending_input_from_snapshot(
    snapshot: dict[str, Any] | None,
    *,
    task_id: str,
    context_id: str,
) -> dict[str, Any] | None:
    if not isinstance(snapshot, dict):
        return None
    if snapshot.get("taskId") not in (None, task_id) or snapshot.get("contextId") not in (None, context_id):
        return None
    pending_input = snapshot.get("pendingInput")
    if not isinstance(pending_input, dict):
        return None
    return pending_input


def _pending_ask_input_from_sidecar(
    publisher: PipelineA2AEventPublisher,
    *,
    task_id: str,
    context_id: str,
) -> dict[str, Any] | None:
    return _pending_ask_input_from_snapshot(
        _authoritative_snapshot_for_task(
            snapshot_store=publisher.snapshot_store,
            journal=publisher.journal,
            task_id=task_id,
            context_id=context_id,
        ),
        task_id=task_id,
        context_id=context_id,
    )


def _pending_pipeline_pause_input_from_sidecar(
    publisher: PipelineA2AEventPublisher,
    *,
    task_id: str,
    context_id: str,
) -> dict[str, Any] | None:
    pending_input = _pending_input_from_snapshot(
        _authoritative_snapshot_for_task(
            snapshot_store=publisher.snapshot_store,
            journal=publisher.journal,
            task_id=task_id,
            context_id=context_id,
        ),
        task_id=task_id,
        context_id=context_id,
    )
    if pending_input is None:
        return None
    return pending_input if pending_input.get("kind") == "pipeline_pause_confirmation" else None


def _pending_pipeline_resume_input_from_sidecar(
    publisher: PipelineA2AEventPublisher,
    *,
    task_id: str,
    context_id: str,
) -> dict[str, Any] | None:
    snapshot_store = getattr(publisher, "snapshot_store", None)
    journal = getattr(publisher, "journal", None)
    if snapshot_store is None or journal is None:
        return None
    pending_input = _pending_input_from_snapshot(
        _authoritative_snapshot_for_task(
            snapshot_store=snapshot_store,
            journal=journal,
            task_id=task_id,
            context_id=context_id,
        ),
        task_id=task_id,
        context_id=context_id,
    )
    if pending_input is None:
        return None
    return pending_input if pending_input.get("kind") in {"candidate_selection", "deployment_confirmation"} else None


def _pending_pipeline_resume_envelope_matches(
    pending: Any,
    *,
    task_id: str,
    context_id: str,
) -> bool:
    if not isinstance(pending, dict):
        return False
    if pending.get("taskId") not in (None, task_id) or pending.get("contextId") not in (None, context_id):
        return False
    data = pending.get("data")
    return isinstance(data, dict) and data.get("kind") in {"candidate_selection", "deployment_confirmation"}


def _pending_backup_blocked_input_from_sidecar(
    publisher: PipelineA2AEventPublisher,
    *,
    task_id: str,
    context_id: str,
) -> dict[str, Any] | None:
    pending_input = _pending_input_from_snapshot(
        _authoritative_snapshot_for_task(
            snapshot_store=publisher.snapshot_store,
            journal=publisher.journal,
            task_id=task_id,
            context_id=context_id,
        ),
        task_id=task_id,
        context_id=context_id,
    )
    if pending_input is None:
        return None
    return pending_input if pending_input.get("kind") == "backup_blocked" else None


def waiting_input_task_id_from_sidecar(*, cwd: str, session_id: str, context_id: str) -> str | None:
    return recoverable_task_id_from_sidecar(
        cwd=cwd,
        session_id=session_id,
        context_id=context_id,
        include_running=False,
    )


def sandbox_release_recoverable_task_id_from_sidecar(*, cwd: str, session_id: str, context_id: str) -> str | None:
    task_id = waiting_input_task_id_from_sidecar(cwd=cwd, session_id=session_id, context_id=context_id)
    if task_id is None:
        return None
    pipeline_dir = existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    journal = A2APipelineJournal(pipeline_dir)
    pending_input = _pending_input_from_snapshot(
        _authoritative_snapshot_for_task(
            snapshot_store=snapshot_store,
            journal=journal,
            task_id=task_id,
            context_id=context_id,
        ),
        task_id=task_id,
        context_id=context_id,
    )
    if pending_input is None:
        return None
    kind = pending_input.get("kind")
    if kind not in _SANDBOX_RELEASE_RECOVERABLE_INPUT_KINDS:
        return None
    if kind == "ask_user_question" and not _string_value(
        pending_input.get("toolUseId") or pending_input.get("tool_use_id")
    ):
        return None
    if kind == "pipeline_pause_confirmation" and pending_input.get("paused") is not True:
        return None
    return task_id


def cancel_waiting_input_task_from_sidecar(
    *,
    cwd: str,
    session_id: str,
    context_id: str,
    task_id: str,
    reason: str | None = None,
    backup_service: Any | None = None,
    task_store: Any | None = None,
    task_record: Any | None = None,
    context_record: Any | None = None,
    metrics: Any | None = None,
    source: str = "a2a_cancel",
    allow_normal_handoff: bool = True,
) -> WaitingInputCancelResult:
    if reason is None:
        reason = _("Task canceled.")
    pipeline_dir = existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
    with _WAITING_INPUT_CANCEL_LOCKS.lock_for(pipeline_dir / ".waiting-input-cancel.lock"):
        return _cancel_waiting_input_task_from_sidecar_locked(
            cwd=cwd,
            session_id=session_id,
            context_id=context_id,
            task_id=task_id,
            reason=reason,
            backup_service=backup_service,
            task_store=task_store,
            task_record=task_record,
            context_record=context_record,
            metrics=metrics,
            source=source,
            allow_normal_handoff=allow_normal_handoff,
        )


def _cancel_waiting_input_task_from_sidecar_locked(
    *,
    cwd: str,
    session_id: str,
    context_id: str,
    task_id: str,
    reason: str,
    backup_service: Any | None = None,
    task_store: Any | None = None,
    task_record: Any | None = None,
    context_record: Any | None = None,
    metrics: Any | None = None,
    source: str = "a2a_cancel",
    allow_normal_handoff: bool = True,
) -> WaitingInputCancelResult:
    if waiting_input_task_id_from_sidecar(cwd=cwd, session_id=session_id, context_id=context_id) != task_id:
        return WaitingInputCancelResult.NOT_OWNER

    pipeline_dir = existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
    journal = A2APipelineJournal(pipeline_dir)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    try:
        events = journal.read_all_repairing_tail()
    except Exception:
        logger.warning("Failed to cancel waiting A2A pipeline sidecar", exc_info=True)
        return WaitingInputCancelResult.PERSIST_FAILED

    snapshot = snapshot_store.load()
    pipeline_name = get_pipeline_name()
    if isinstance(snapshot, dict) and isinstance(snapshot.get("pipelineName"), str):
        pipeline_name = snapshot["pipelineName"]
    pending_input = copy.deepcopy(snapshot.get("pendingInput")) if isinstance(snapshot, dict) else None
    if not isinstance(pending_input, dict):
        pending_input = None
    context = PipelineA2AContext(
        pipeline_run_id=context_id,
        task_id=task_id,
        context_id=context_id,
        pipeline_name=pipeline_name,
        iac_code_session_id=session_id,
    )
    translator = PipelineEventTranslator(context)
    translator.hydrate_from_events(events)
    envelope = translator.manual_event(
        "pipeline_canceled",
        "pipeline",
        status="canceled",
        data={"source": source, "reason": reason},
    )
    high_water_sequence = max(
        [int(event.get("sequence") or 0) for event in events if isinstance(event, dict)]
        + ([int(snapshot.get("lastSequence") or 0)] if isinstance(snapshot, dict) else [0])
    )
    if int(envelope.get("sequence") or 0) <= high_water_sequence:
        envelope["sequence"] = high_water_sequence + 1
    handoff_envelope = (
        _waiting_input_cancel_handoff_event(
            translator,
            snapshot=snapshot,
            cwd=cwd,
            session_id=session_id,
            pipeline_name=pipeline_name,
            reason=reason,
        )
        if allow_normal_handoff
        else None
    )
    if handoff_envelope is not None and int(handoff_envelope.get("sequence") or 0) <= int(
        envelope.get("sequence") or 0
    ):
        handoff_envelope["sequence"] = int(envelope.get("sequence") or 0) + 1
    pending_envelope = _pending_backup_publication_envelope(envelope)
    pending_handoff_envelope = (
        _pending_backup_publication_envelope(handoff_envelope) if handoff_envelope is not None else None
    )
    try:
        events_to_append = [pending_envelope]
        if pending_handoff_envelope is not None:
            events_to_append.append(pending_handoff_envelope)
        journal.append_many(events_to_append, durable=True)
        _save_pipeline_snapshot_or_raise(snapshot_store, reduce_pipeline_events(journal.read_all_repairing_tail()))
    except Exception:
        logger.warning("Failed to persist waiting A2A pipeline cancellation", exc_info=True)
        return WaitingInputCancelResult.PERSIST_FAILED
    _mirror_waiting_input_cancel_a2a_snapshots(
        task_store=task_store,
        task_record=task_record,
        context_record=context_record,
        state=TASK_STATE_INPUT_REQUIRED,
    )
    committed_envelope = _committed_backup_publication_envelope_from_translator(translator, pending_envelope)
    high_water_sequence = max(
        [int(event.get("sequence") or 0) for event in journal.read_all_repairing_tail() if isinstance(event, dict)],
        default=0,
    )
    if int(committed_envelope.get("sequence") or 0) <= high_water_sequence:
        committed_envelope["sequence"] = high_water_sequence + 1
    committed_handoff_envelope = None
    if pending_handoff_envelope is not None:
        committed_handoff_envelope = _committed_backup_publication_envelope_from_translator(
            translator,
            pending_handoff_envelope,
        )
        if int(committed_handoff_envelope.get("sequence") or 0) <= int(committed_envelope.get("sequence") or 0):
            committed_handoff_envelope["sequence"] = int(committed_envelope.get("sequence") or 0) + 1
    try:
        committed_events = [committed_envelope]
        if committed_handoff_envelope is not None:
            committed_events.append(committed_handoff_envelope)
        events_before_commit = journal.read_all_repairing_tail()
        _save_pipeline_snapshot_or_raise(
            snapshot_store,
            reduce_pipeline_events([*events_before_commit, *committed_events]),
        )
        journal.append_many(committed_events, durable=True)
    except Exception as exc:
        logger.warning(
            "Failed to persist committed waiting A2A pipeline cancellation error_type=%s",
            type(exc).__name__,
        )
        try:
            _save_pipeline_snapshot_or_raise(snapshot_store, reduce_pipeline_events(journal.read_all_repairing_tail()))
        except Exception as restore_exc:
            logger.debug(
                "Failed to restore waiting A2A pipeline snapshot after commit failure error_type=%s",
                type(restore_exc).__name__,
            )
        try:
            _persist_waiting_input_terminal_publication_unavailable(
                journal=journal,
                snapshot_store=snapshot_store,
                translator=translator,
                pending_input=pending_input,
                reason="committed_cancel_persist_failed",
            )
        except Exception as marker_exc:
            logger.debug(
                "Failed to persist waiting A2A pipeline publication unavailable marker after commit failure "
                "error_type=%s",
                type(marker_exc).__name__,
            )
        _mirror_waiting_input_cancel_a2a_snapshots(
            task_store=task_store,
            task_record=task_record,
            context_record=context_record,
            state=TASK_STATE_INPUT_REQUIRED,
        )
        return WaitingInputCancelResult.PERSIST_FAILED
    publication_proofs = None
    if committed_handoff_envelope is not None:
        publication_proofs = {
            NORMAL_HANDOFF_PROOF_KEY: BackupPublicationProof.from_envelope(committed_handoff_envelope),
        }
    try:
        backup_result = (backup_service or SessionBackupService()).backup_session(
            cwd,
            session_id,
            reason=BackupReason.TERMINAL,
            critical=True,
            publication_proofs=publication_proofs,
        )
    except SessionBackupBlocked as exc:
        _record_backup_failed_metric(
            metrics,
            reason=BackupReason.TERMINAL.value,
            critical=True,
            retry_count=_backup_retry_count_from_exception(exc),
        )
        _mirror_waiting_input_cancel_a2a_snapshots(
            task_store=task_store,
            task_record=task_record,
            context_record=context_record,
            state=TASK_STATE_INPUT_REQUIRED,
        )
        result = _persist_waiting_input_backup_blocked_event(
            journal=journal,
            snapshot_store=snapshot_store,
            translator=translator,
            pending_input=pending_input,
            error=_format_exception(exc),
        )
        _record_backup_blocked_metric(
            metrics,
            reason=BackupReason.TERMINAL.value,
            recoverable=result == WaitingInputCancelResult.BACKUP_BLOCKED,
        )
        return result
    if getattr(backup_result, "enabled", True) and not getattr(backup_result, "succeeded", True):
        backup_error = getattr(backup_result, "error", None) or type(backup_result).__name__
        blocked_exc = SessionBackupBlocked(
            str(backup_error),
            retry_count=_backup_retry_count(backup_result),
            result=backup_result,
        )
        _record_backup_failed_metric(
            metrics,
            reason=BackupReason.TERMINAL.value,
            critical=True,
            retry_count=_backup_retry_count(backup_result),
        )
        _mirror_waiting_input_cancel_a2a_snapshots(
            task_store=task_store,
            task_record=task_record,
            context_record=context_record,
            state=TASK_STATE_INPUT_REQUIRED,
        )
        result = _persist_waiting_input_backup_blocked_event(
            journal=journal,
            snapshot_store=snapshot_store,
            translator=translator,
            pending_input=pending_input,
            error=_format_exception(blocked_exc),
        )
        _record_backup_blocked_metric(
            metrics,
            reason=BackupReason.TERMINAL.value,
            recoverable=result == WaitingInputCancelResult.BACKUP_BLOCKED,
        )
        return result
    _record_backup_succeeded_metric(
        metrics,
        reason=BackupReason.TERMINAL.value,
        critical=True,
        retry_count=_backup_retry_count(backup_result),
    )
    try:
        _persist_waiting_input_backup_committed_acks(
            journal=journal,
            snapshot_store=snapshot_store,
            translator=translator,
            committed_events=committed_events,
        )
    except Exception as ack_exc:
        logger.warning(
            "Failed to persist waiting A2A pipeline backup committed ack error_type=%s",
            type(ack_exc).__name__,
        )
        _mirror_waiting_input_cancel_a2a_snapshots(
            task_store=task_store,
            task_record=task_record,
            context_record=context_record,
            state=TASK_STATE_INPUT_REQUIRED,
        )
        return WaitingInputCancelResult.PERSIST_FAILED
    _mirror_waiting_input_cancel_a2a_snapshots(
        task_store=task_store,
        task_record=task_record,
        context_record=context_record,
        state=TASK_STATE_CANCELED,
    )
    return WaitingInputCancelResult.CANCELED


def _persist_waiting_input_backup_committed_acks(
    *,
    journal: A2APipelineJournal,
    snapshot_store: A2APipelineSnapshotStore,
    translator: PipelineEventTranslator,
    committed_events: list[dict[str, Any]],
) -> None:
    ack_events: list[dict[str, Any]] = []
    high_water_sequence = max(
        [int(event.get("sequence") or 0) for event in journal.read_all_repairing_tail() if isinstance(event, dict)],
        default=0,
    )
    for committed_event in committed_events:
        ack = translator.manual_event(
            BACKUP_COMMITTED_EVENT_TYPE,
            "pipeline",
            data={
                "committedEventId": committed_event.get("eventId"),
                "committedEventType": committed_event.get("eventType"),
                "committedSequence": committed_event.get("sequence"),
            },
        )
        ack.pop("status", None)
        high_water_sequence += 1
        ack["sequence"] = high_water_sequence
        ack_events.append(ack)
    journal.append_many(ack_events, durable=True)
    _save_pipeline_snapshot_or_raise(snapshot_store, reduce_pipeline_events(journal.read_all_repairing_tail()))


def _persist_waiting_input_backup_blocked_event(
    *,
    journal: A2APipelineJournal,
    snapshot_store: A2APipelineSnapshotStore,
    translator: PipelineEventTranslator,
    pending_input: dict[str, Any] | None,
    error: str,
) -> WaitingInputCancelResult:
    try:
        backup_blocked = translator.manual_event(
            "backup_blocked",
            "pipeline",
            status="input_required",
            data={
                "reason": BackupReason.TERMINAL.value,
                "error": error,
                "recoverable": True,
            },
        )
        if pending_input is not None:
            backup_blocked["input"] = pending_input
        high_water_sequence = max(
            [int(event.get("sequence") or 0) for event in journal.read_all_repairing_tail() if isinstance(event, dict)],
            default=0,
        )
        if int(backup_blocked.get("sequence") or 0) <= high_water_sequence:
            backup_blocked["sequence"] = high_water_sequence + 1
        journal.append(backup_blocked, durable=True)
        _save_pipeline_snapshot_or_raise(snapshot_store, reduce_pipeline_events(journal.read_all_repairing_tail()))
    except Exception as persist_exc:
        logger.warning(
            "Failed to persist waiting A2A pipeline backup_blocked event error_type=%s",
            type(persist_exc).__name__,
        )
        try:
            _persist_waiting_input_terminal_publication_unavailable(
                journal=journal,
                snapshot_store=snapshot_store,
                translator=translator,
                pending_input=pending_input,
                reason="backup_blocked_persist_failed",
            )
        except Exception as marker_exc:
            logger.debug(
                "Failed to persist waiting A2A pipeline publication unavailable marker error_type=%s",
                type(marker_exc).__name__,
            )
        return WaitingInputCancelResult.BACKUP_BLOCKED_PERSIST_FAILED
    return WaitingInputCancelResult.BACKUP_BLOCKED


def _persist_waiting_input_terminal_publication_unavailable(
    *,
    journal: A2APipelineJournal,
    snapshot_store: A2APipelineSnapshotStore,
    translator: PipelineEventTranslator,
    pending_input: dict[str, Any] | None,
    reason: str,
) -> None:
    marker = translator.manual_event(
        "input_required",
        "pipeline",
        status="input_required",
        data={
            "kind": _TERMINAL_PUBLICATION_UNAVAILABLE_KIND,
            "reason": reason,
        },
    )
    if pending_input is not None:
        marker["input"] = pending_input
    high_water_sequence = max(
        [int(event.get("sequence") or 0) for event in journal.read_all_repairing_tail() if isinstance(event, dict)],
        default=0,
    )
    if int(marker.get("sequence") or 0) <= high_water_sequence:
        marker["sequence"] = high_water_sequence + 1
    journal.append(marker, durable=True)
    _save_pipeline_snapshot_or_raise(snapshot_store, reduce_pipeline_events(journal.read_all_repairing_tail()))


def _save_pipeline_snapshot_or_raise(
    snapshot_store: A2APipelineSnapshotStore,
    snapshot: dict[str, Any],
) -> None:
    if not snapshot_store.save(snapshot):
        raise OSError(_("Failed to persist A2A pipeline snapshot"))


def _mirror_waiting_input_cancel_a2a_snapshots(
    *,
    task_store: Any | None,
    task_record: Any | None,
    context_record: Any | None,
    state: str,
) -> None:
    if task_store is None:
        return
    if task_record is not None:
        task_record.state = state
        task_record.active_task = None
        task_record.touch()
        task_store.mirror_task(task_record)
    if context_record is not None:
        if state in {TASK_STATE_COMPLETED, TASK_STATE_FAILED, TASK_STATE_CANCELED}:
            context_record.active_task_id = None
        context_record.touch()
        task_store.mirror_context(context_record)


def _waiting_input_cancel_handoff_event(
    translator: PipelineEventTranslator,
    *,
    snapshot: dict[str, Any] | None,
    cwd: str,
    session_id: str,
    pipeline_name: str,
    reason: str,
) -> dict[str, Any] | None:
    loaded_pipeline = _load_pipeline_definition_for_handoff(pipeline_name)
    if loaded_pipeline is None:
        return None
    policy = getattr(loaded_pipeline, "on_complete", None)
    if policy is None or policy.action != "switch_to_normal" or "canceled" not in policy.apply_on:
        return None

    include_fields = getattr(policy.handoff_context, "include", [])
    context_snapshot = _flat_pipeline_context_from_sidecar(cwd=cwd, session_id=session_id)
    if not context_snapshot:
        context_snapshot = _flat_pipeline_context_from_a2a_snapshot(snapshot, loaded_pipeline)
    summary = build_handoff_summary(
        pipeline_name=pipeline_name,
        outcome="canceled",
        context_snapshot=context_snapshot,
        include_fields=include_fields,
    )
    summary = include_original_user_request(summary, SessionStorage().load(cwd, session_id))
    data: dict[str, Any] = {
        "action": "switch_to_normal",
        "targetMode": "normal",
        "outcome": "canceled",
        "summary": summary,
        "reason": reason,
    }
    cleanup = _pipeline_cleanup_handoff_data_from_session(cwd=cwd, session_id=session_id, public_snapshot=snapshot)
    if cleanup is not None:
        data["cleanup"] = cleanup
    return translator.manual_event(
        "pipeline_handoff_ready",
        "pipeline",
        status="canceled",
        data=data,
    )


def _load_pipeline_definition_for_handoff(pipeline_name: str) -> Any | None:
    try:
        pipeline_dir = discover_pipelines().get(pipeline_name)
        if pipeline_dir is None:
            return None
        return load_pipeline_dir(pipeline_dir)
    except Exception:
        logger.warning("Failed to load A2A pipeline handoff policy for %s", pipeline_name, exc_info=True)
        return None


def _flat_pipeline_context_from_sidecar(*, cwd: str, session_id: str) -> dict[str, Any]:
    try:
        restored = PipelineSession(SessionStorage().session_dir(cwd, session_id) / "pipeline").restore_sync()
    except Exception:
        logger.warning("Failed to load pipeline context for A2A cancel handoff", exc_info=True)
        return {}
    if not isinstance(restored, dict):
        return {}
    context_snapshot = restored.get("context_snapshot")
    if not isinstance(context_snapshot, dict):
        return {}
    return _flatten_pipeline_context_snapshot(context_snapshot)


def _flat_pipeline_context_from_a2a_snapshot(snapshot: dict[str, Any] | None, loaded_pipeline: Any) -> dict[str, Any]:
    if not isinstance(snapshot, dict):
        return {}
    field_by_step_id = {
        str(getattr(step, "step_id")): str(getattr(step, "conclusion_field"))
        for step in getattr(loaded_pipeline, "steps", [])
        if getattr(step, "step_id", None) and getattr(step, "conclusion_field", None)
    }
    context: dict[str, Any] = {}
    for step in snapshot.get("steps", []) if isinstance(snapshot.get("steps"), list) else []:
        if not isinstance(step, dict):
            continue
        field_name = field_by_step_id.get(str(step.get("id") or ""))
        if not field_name:
            continue
        conclusion = step.get("conclusion")
        if conclusion is not None:
            context[field_name] = conclusion
    return context


def _flatten_pipeline_context_snapshot(snapshot: dict[str, Any]) -> dict[str, Any]:
    flattened: dict[str, Any] = {}
    for field_name, field_value in snapshot.items():
        if isinstance(field_value, dict) and "value" in field_value:
            value = field_value.get("value")
            if value is not None:
                flattened[field_name] = value
    return flattened


def terminal_task_state_from_sidecar(*, cwd: str, session_id: str, context_id: str, task_id: str) -> str | None:
    pipeline_dir = existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
    journal = A2APipelineJournal(pipeline_dir)
    try:
        events = _events_for_task_context(
            journal.read_all_repairing_tail(),
            task_id=task_id,
            context_id=context_id,
        )
    except Exception as exc:
        logger.warning(
            "Failed to inspect A2A pipeline terminal task state error_type=%s",
            type(exc).__name__,
        )
        return None
    terminal_event = _latest_terminal_a2a_event(events)
    if terminal_event is None:
        return None
    status = _terminal_status_from_a2a_event(terminal_event)
    if status not in _TERMINAL_A2A_STATUSES:
        return None
    return _task_state_from_sidecar_status(status)


def recoverable_task_id_from_sidecar(
    *,
    cwd: str,
    session_id: str,
    context_id: str,
    include_running: bool = True,
) -> str | None:
    pipeline_dir = existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
    journal = A2APipelineJournal(pipeline_dir)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    owner = _current_sidecar_owner_from_stores(
        snapshot_store=snapshot_store,
        journal=journal,
        context_id=context_id,
    )
    if owner is None:
        return None
    authoritative_snapshot = _authoritative_snapshot_for_task(
        snapshot_store=snapshot_store,
        journal=journal,
        task_id=owner.task_id,
        context_id=context_id,
    )
    normal_handoff = authoritative_snapshot.get("normalHandoff") if isinstance(authoritative_snapshot, dict) else None
    if (
        isinstance(normal_handoff, dict)
        and normal_handoff.get("action") == "switch_to_normal"
        and normal_handoff.get("targetMode") == "normal"
    ):
        return None
    status = _normalized_a2a_status(owner.status)
    if status in _TERMINAL_A2A_STATUSES:
        return None
    if include_running and status in _RUNNING_A2A_STATUSES:
        return owner.task_id
    if status not in _WAITING_A2A_STATUSES:
        return None
    pending_input = _pending_input_from_snapshot(
        authoritative_snapshot,
        task_id=owner.task_id,
        context_id=context_id,
    )
    return owner.task_id if pending_input is not None else None


def current_pipeline_task_id_from_sidecar(*, cwd: str, session_id: str, context_id: str) -> str | None:
    """Report the durable Pipeline owner that a continuation may supersede.

    A handoff to normal chat ends the Pipeline conversation, so the owner it
    names is no longer a continuation candidate.  Reporting it here would make
    an ordinary post-handoff turn demand a cancellation release proof that a
    naturally finalized owner can never publish.
    """

    pipeline_dir = existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    journal = A2APipelineJournal(pipeline_dir)
    owner = _current_sidecar_owner_from_stores(
        snapshot_store=snapshot_store,
        journal=journal,
        context_id=context_id,
    )
    if owner is None:
        return None
    authoritative_snapshot = _authoritative_snapshot_for_task(
        snapshot_store=snapshot_store,
        journal=journal,
        task_id=owner.task_id,
        context_id=context_id,
    )
    normal_handoff = authoritative_snapshot.get("normalHandoff") if isinstance(authoritative_snapshot, dict) else None
    if (
        isinstance(normal_handoff, dict)
        and normal_handoff.get("action") == "switch_to_normal"
        and normal_handoff.get("targetMode") == "normal"
    ):
        return None
    return owner.task_id


def successor_task_id_from_sidecar(
    *,
    cwd: str,
    session_id: str,
    context_id: str,
    canceled_task_id: str,
    invocation_id: str,
    cancellation_proof: dict[str, object],
) -> str | None:
    """Reserve the one successor for a canceled durable Pipeline owner.

    ``canceled_task_id`` covers the cancellation convergence window where the
    Task snapshot is already terminal but the Pipeline sidecar still projects
    ``running``.  The intent file fences concurrent workers onto one new Task.
    """

    pipeline_dir = existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
    journal = A2APipelineJournal(pipeline_dir)
    snapshot_store = A2APipelineSnapshotStore(pipeline_dir)
    owner = _current_sidecar_owner_from_stores(
        snapshot_store=snapshot_store,
        journal=journal,
        context_id=context_id,
    )
    if owner is None:
        return None
    if owner.task_id != canceled_task_id:
        return None
    try:
        sidecar_meta_path = SessionStorage().session_dir(cwd, session_id) / "pipeline" / "meta.yaml"
        sidecar_meta = yaml.safe_load(sidecar_meta_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, yaml.YAMLError):
        return None
    if not isinstance(sidecar_meta, dict) or sidecar_meta.get("status") != "canceled":
        return None
    snapshot = _authoritative_snapshot_for_task(
        snapshot_store=snapshot_store,
        journal=journal,
        task_id=owner.task_id,
        context_id=context_id,
    )
    events = _events_for_task_context(
        journal.read_all_repairing_tail(),
        task_id=owner.task_id,
        context_id=context_id,
    )
    if not isinstance(snapshot, dict) or not events:
        return None
    proof_execution_id = cancellation_proof.get("executionId")
    proof_revision = cancellation_proof.get("revision")
    proof_backup_generation = cancellation_proof.get("backupGeneration")
    proof_backup_commit_id = cancellation_proof.get("backupCommitId")
    if not isinstance(proof_execution_id, str) or not isinstance(proof_revision, int):
        return None
    try:
        model_release_proof = PipelineModelReleaseProof.from_dict(cancellation_proof)
    except (ValueError, TypeError):
        # Ordinary safe checkpoints retain the legacy continuation contract.
        # Missing or incomplete optional proof never admits an active model attempt.
        model_release_proof = None
    checkpoint = checkpoint_identity(
        {"a2a": snapshot, "pipelineMeta": sidecar_meta},
        events[-1],
    )
    return (
        PipelineContinuationStore(
            pipeline_dir,
            session_dir=SessionStorage().session_dir(cwd, session_id),
        )
        .reserve_successor(
            context_id=context_id,
            predecessor_task_id=owner.task_id,
            invocation_id=invocation_id,
            checkpoint=checkpoint,
            cancellation_execution_id=proof_execution_id,
            cancellation_revision=proof_revision,
            cancellation_backup_generation=(
                proof_backup_generation if isinstance(proof_backup_generation, int) else None
            ),
            cancellation_backup_commit_id=(proof_backup_commit_id if isinstance(proof_backup_commit_id, str) else None),
            model_release_proof=model_release_proof,
        )
        .successor_task_id
    )


def _coordinates_from_pending_input(pending_input: dict[str, Any]) -> dict[str, Any]:
    return {
        key: dict(value)
        for key in ("step", "candidate", "candidateStep")
        if isinstance((value := pending_input.get(key)), dict)
    }


def _one_based_option_index(value: str, option_count: int) -> int | None:
    if not value:
        return None
    try:
        parsed = int(value)
    except ValueError:
        return None
    index = parsed - 1
    return index if 0 <= index < option_count else None


def _coordinates_from_envelope(envelope: dict[str, Any]) -> dict[str, Any]:
    return {
        key: dict(value)
        for key in ("step", "candidate", "candidateStep")
        if isinstance((value := envelope.get(key)), dict)
    }


def _pending_input_id(envelope: dict[str, Any], event: AskUserQuestionEvent) -> str:
    input_value = envelope.get("input")
    if isinstance(input_value, dict):
        input_id = _string_value(input_value.get("inputId"))
        if input_id:
            return input_id
    return f"ask-{event.tool_use_id or 'unknown'}"


def _string_value(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _persist_normal_handoff_summary(pipeline: Any, summary: str) -> None:
    session_storage = getattr(pipeline, "_session_storage", None)
    cwd = getattr(pipeline, "_cwd", None)
    session_id = getattr(pipeline, "_session_id", None)
    append = getattr(session_storage, "append", None)
    load = getattr(session_storage, "load", None)
    if not callable(append) or not callable(load) or not isinstance(cwd, str) or not isinstance(session_id, str):
        return
    try:
        append(cwd, session_id, pipeline_handoff_message(summary, load(cwd, session_id)))
    except Exception:
        logger.warning("Failed to persist A2A pipeline normal handoff summary", exc_info=True)


def _pipeline_cleanup_handoff_data(pipeline: Any) -> dict[str, Any] | None:
    cleanup_ledger = getattr(pipeline, "cleanup_ledger", None)
    if not callable(cleanup_ledger):
        return None
    try:
        ledger = cleanup_ledger()
    except Exception:
        logger.warning("Failed to build A2A pipeline cleanup handoff data", exc_info=True)
        return None
    return _pipeline_cleanup_handoff_data_from_ledger(ledger)


def _pipeline_cleanup_handoff_data_from_session(
    *,
    cwd: str,
    session_id: str,
    public_snapshot: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    try:
        ledger_path = SessionStorage().session_dir(cwd, session_id) / "pipeline" / "cleanup.yaml"
    except Exception:
        logger.warning("Failed to locate A2A pipeline cleanup ledger for handoff", exc_info=True)
        return None
    if not ledger_path.exists():
        snapshot_cleanup = public_snapshot.get("cleanup") if isinstance(public_snapshot, dict) else None
        if _public_cleanup_snapshot_has_pending_evidence(snapshot_cleanup):
            return _cleanup_state_unavailable_payload()
        return None
    return _pipeline_cleanup_handoff_data_from_ledger(CleanupLedger(ledger_path))


def _pipeline_cleanup_handoff_data_from_ledger(ledger: Any) -> dict[str, Any] | None:
    try:
        ledger_path = getattr(ledger, "path", None)
        if ledger_path is not None and not Path(ledger_path).exists():
            return _cleanup_state_unavailable_payload()
        load_failed = getattr(ledger, "load_failed", None)
        if callable(load_failed) and load_failed():
            return _cleanup_state_unavailable_payload()
        build_pending_prompt = getattr(ledger, "build_pending_prompt", None)
        if not callable(build_pending_prompt):
            return None
        prompt = build_pending_prompt()
    except Exception:
        logger.warning("Failed to build A2A pipeline cleanup handoff data", exc_info=True)
        return _cleanup_state_unavailable_payload()
    if prompt is None:
        return None

    resources = list(getattr(prompt, "resources", []) or [])
    if not resources:
        return None
    return {
        "status": "pending",
        "resourceCount": len(resources),
        "statusMessage": str(getattr(prompt, "status_message", "") or ""),
        "resources": [_cleanup_resource_handoff_data(resource) for resource in resources],
    }


def _cleanup_state_unavailable_payload() -> dict[str, Any]:
    return {
        "status": "unavailable",
        "statusMessage": _("Cleanup state unavailable. Inspect the session file and cloud resources manually."),
    }


def _public_cleanup_snapshot_has_pending_evidence(cleanup: Any) -> bool:
    if not isinstance(cleanup, dict):
        return False
    resources = cleanup.get("resources")
    if isinstance(resources, list) and len(resources) > 0:
        return True
    resource_count = cleanup.get("resourceCount")
    if isinstance(resource_count, int) and resource_count > 0:
        return True
    status = cleanup.get("status")
    if isinstance(status, str) and status in {"pending", "started", "in_progress", "failed", "unavailable"}:
        return True
    return False


def _cleanup_resource_handoff_data(resource: Any) -> dict[str, Any]:
    return {
        "provider": str(getattr(resource, "provider", "") or ""),
        "resourceType": str(getattr(resource, "resource_type", "") or ""),
        "resourceId": str(getattr(resource, "resource_id", "") or ""),
        "resourceName": str(getattr(resource, "resource_name", "") or ""),
        "regionId": str(getattr(resource, "region_id", "") or ""),
        "sourceStepId": str(getattr(resource, "source_step_id", "") or ""),
        "cleanupStatus": str(getattr(resource, "cleanup_status", "") or ""),
        "progressStatus": getattr(resource, "progress_status", None),
        "lastError": _public_cleanup_error(getattr(resource, "last_error", None)),
    }


def _public_cleanup_error(value: Any) -> str | None:
    if not value:
        return None
    text = str(value)
    return text[:1000] + "..." if len(text) > 1000 else text


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


async def _save_pipeline_interrupt_pause(pipeline: Any, verdict: Any) -> PipelineEvent | None:
    save_interrupt_pause = getattr(pipeline, "save_interrupt_pause", None)
    if not callable(save_interrupt_pause):
        return None
    event = await _maybe_await(save_interrupt_pause(verdict))
    return event if isinstance(event, PipelineEvent) else None


async def _drive_stream_events(
    stream: AsyncIterator[Any],
    requests: asyncio.Queue[asyncio.Future[Any]],
) -> None:
    try:
        while True:
            completion = await requests.get()
            if completion.cancelled():
                continue
            try:
                event = await anext(stream)
            except asyncio.CancelledError:
                control = current_execution_control()
                logger.warning(
                    "A2A pipeline source canceled execution_id=%s control_phase=%s termination_reason=%s",
                    getattr(control, "execution_id", None),
                    getattr(control, "phase", None),
                    sanitize_strict_text(current_execution_termination_reason() or ""),
                )
                completion.cancel()
                raise
            except BaseException as exc:
                if not completion.done():
                    completion.set_exception(exc)
                return
            if not completion.done():
                completion.set_result(event)
    finally:
        await _close_stream_safely(stream)


async def _cancel_task_safely(task: asyncio.Task[Any]) -> None:
    if not task.done():
        task.cancel()
    await asyncio.wait({task})
    if task.cancelled():
        return
    try:
        task.result()
    except StopAsyncIteration:
        pass
    except Exception:
        logger.warning("A2A pipeline stream task cleanup failed", exc_info=True)


async def _close_stream_safely(stream: Any) -> None:
    aclose = getattr(stream, "aclose", None)
    if not callable(aclose):
        return
    try:
        await _maybe_await(aclose())
    except Exception:
        logger.warning("A2A pipeline interrupt stream close failed", exc_info=True)


async def _abort_outbound_worker(outbound: PipelineA2AOutboundQueue) -> None:
    abort_task = asyncio.create_task(outbound.abort())
    while not abort_task.done():
        try:
            await asyncio.shield(abort_task)
        except asyncio.CancelledError:
            continue
    await abort_task


async def _settle_active_interrupt_safely(runtime: Any) -> None:
    async def settle() -> None:
        async with _outbound_lock(runtime):
            runtime.active_interrupt_count = max(0, _active_interrupt_count(runtime) - 1)
            if runtime.active_interrupt_count == 0:
                _interrupt_settled_event(runtime).set()

    cancellation: asyncio.CancelledError | None = None
    settle_task = asyncio.create_task(settle())
    while not settle_task.done():
        try:
            await asyncio.shield(settle_task)
        except asyncio.CancelledError as exc:
            cancellation = exc
            continue
    await settle_task
    if cancellation is not None:
        raise cancellation


async def _register_active_interrupt(
    runtime: Any,
    *,
    event_queue: Any | None = None,
    direct_route_gate: DirectPipelineRouteGate | None = None,
    bind_publisher_event_queue: bool = False,
) -> bool:
    async with _outbound_lock(runtime):
        if bool(getattr(runtime, "terminal_publication_started", False)):
            if direct_route_gate is not None:
                direct_route_gate.require_recovery()
            return False
        runtime.active_interrupt_count = _active_interrupt_count(runtime) + 1
        _interrupt_settled_event(runtime).clear()
        try:
            if direct_route_gate is not None:
                if event_queue is None:
                    raise RuntimeError("Direct Pipeline route gate requires an event queue")
                await direct_route_gate.activate(event_queue)
            if event_queue is not None and (direct_route_gate is not None or bind_publisher_event_queue):
                runtime.bind_publisher_event_queue(event_queue)
        except BaseException:
            runtime.active_interrupt_count = max(0, _active_interrupt_count(runtime) - 1)
            if runtime.active_interrupt_count == 0:
                _interrupt_settled_event(runtime).set()
            raise
        return True


def _outbound_lock(runtime: Any) -> asyncio.Lock:
    lock = getattr(runtime, "outbound_lock", None)
    if isinstance(lock, asyncio.Lock):
        return lock
    lock = asyncio.Lock()
    runtime.outbound_lock = lock
    return lock


def _text_delta_output(event: Any) -> str | None:
    while isinstance(event, SubPipelineStreamEvent):
        event = event.inner
    return event.text if isinstance(event, TextDeltaEvent) else None


def _restart_requested_event(runtime: Any) -> asyncio.Event:
    restart_requested = getattr(runtime, "restart_requested", None)
    if isinstance(restart_requested, asyncio.Event):
        return restart_requested
    restart_requested = asyncio.Event()
    runtime.restart_requested = restart_requested
    return restart_requested


def _interrupt_settled_event(runtime: Any) -> asyncio.Event:
    interrupt_settled = getattr(runtime, "interrupt_settled", None)
    if isinstance(interrupt_settled, asyncio.Event):
        return interrupt_settled
    interrupt_settled = _new_set_asyncio_event()
    runtime.interrupt_settled = interrupt_settled
    return interrupt_settled


def _active_interrupt_count(runtime: Any) -> int:
    count = getattr(runtime, "active_interrupt_count", 0)
    return count if isinstance(count, int) and count > 0 else 0


def _has_unpublished_mcp_warnings(runtime: Any) -> bool:
    warnings = getattr(runtime, "mcp_config_warnings", None) or []
    pushed_count = getattr(runtime, "_a2a_mcp_warnings_pushed_count", 0)
    return isinstance(pushed_count, int) and pushed_count < len(warnings)


def _consume_requested_interrupt_action(runtime: Any) -> str | None:
    restart_event = _restart_requested_event(runtime)
    if bool(getattr(runtime, "restart_after_interrupt", False)) and restart_event.is_set():
        restart_event.clear()
        runtime.restart_after_interrupt = False
        return "restart"
    if bool(getattr(runtime, "pause_after_interrupt", False)) and restart_event.is_set():
        restart_event.clear()
        runtime.pause_after_interrupt = False
        return "pause"
    return None


def _is_pipeline_terminal_stream_event(event: Any) -> bool:
    return isinstance(event, PipelineEvent) and event.type in {
        PipelineEventType.PIPELINE_COMPLETED,
        PipelineEventType.PIPELINE_ERROR,
        PipelineEventType.BACKUP_BLOCKED,
    }


def _is_active_task_record(task: Any, active_task_id: str | None) -> bool:
    return active_task_id is not None and getattr(task, "task_id", None) == active_task_id


def _is_active_task_request(task: Any, task_id: str, active_task_id: str | None) -> bool:
    return _is_active_task_record(task, active_task_id) and task_id == active_task_id


def _task_has_live_owner(task: Any) -> bool:
    active_task = getattr(task, "active_task", None)
    return active_task is not None and not active_task.done()


def _pipeline_sidecar_dir(pipeline: Any, cwd: str, session_id: str) -> Path:
    session = getattr(pipeline, "session", None)
    session_dir = getattr(session, "session_dir", None)
    if isinstance(session_dir, (str, Path)):
        sidecar_dir = Path(session_dir)
        root_session_dir = SessionStorage().session_dir(cwd, session_id)
        if sidecar_dir.name == "pipeline" and sidecar_dir.parent == root_session_dir:
            return existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)
        return a2a_pipeline_dir_for_sidecar_dir(sidecar_dir)
    return existing_a2a_pipeline_dir_for_session(cwd=cwd, session_id=session_id)


def _pipeline_flow_monitor_for_session(
    *,
    cwd: str,
    session_id: str,
    context_id: str,
    task_id: str,
    pipeline_run_id: str,
) -> PipelineA2AFlowMonitor | None:
    try:
        session_paths = SessionPaths.require_supported(SessionStorage().session_dir(cwd, session_id))
    except Exception as exc:
        logger.warning(
            "Failed to initialize session A2A pipeline flow monitor error_type=%s",
            type(exc).__name__,
        )
        return None
    return PipelineA2AFlowMonitor(
        session_paths.a2a_pipeline_flow_log_path,
        PipelineA2AFlowIdentity(
            session_id=session_id,
            context_id=context_id,
            task_id=task_id,
            pipeline_run_id=pipeline_run_id,
        ),
        session_dir=session_paths.session_dir,
    )


def _pipeline_parent_step_order(pipeline: Any) -> list[str]:
    loaded = getattr(pipeline, "_loaded", None)
    return _step_ids(getattr(loaded, "steps", []))


def _pipeline_parent_step_ui_modes(pipeline: Any) -> dict[str, str]:
    loaded = getattr(pipeline, "_loaded", None)
    result: dict[str, str] = {}
    for step in getattr(loaded, "steps", []):
        step_id = getattr(step, "step_id", None)
        ui_mode = getattr(step, "ui_mode", None)
        if isinstance(step_id, str) and isinstance(ui_mode, str) and ui_mode:
            result[step_id] = ui_mode
    return result


def _pipeline_candidate_step_order(pipeline: Any) -> list[str]:
    loaded = getattr(pipeline, "_loaded", None)
    if loaded is None:
        return []
    sub_pipelines = getattr(loaded, "sub_pipelines", {}) or {}
    for step in getattr(loaded, "steps", []):
        if getattr(step, "step_type", None) != "parallel_sub_pipeline":
            continue
        sub_pipeline_name = getattr(step, "sub_pipeline_name", None)
        sub_pipeline = sub_pipelines.get(sub_pipeline_name)
        step_order = _step_ids(getattr(sub_pipeline, "steps", []))
        if step_order:
            return step_order
    if len(sub_pipelines) == 1:
        sub_pipeline = next(iter(sub_pipelines.values()))
        return _step_ids(getattr(sub_pipeline, "steps", []))
    return []


def _pipeline_a2a_artifacts_by_step_id(pipeline: Any) -> dict[str, list[Any]]:
    loaded = getattr(pipeline, "_loaded", None)
    if loaded is None:
        return {}

    artifacts_by_step_id: dict[str, list[Any]] = {}
    for step in getattr(loaded, "steps", []) or []:
        step_id = _string_attr(step, "step_id")
        artifacts = getattr(step, "a2a_artifacts", None)
        if step_id is not None and artifacts:
            artifacts_by_step_id[step_id] = list(artifacts)

    for sub_pipeline in (getattr(loaded, "sub_pipelines", {}) or {}).values():
        for step in getattr(sub_pipeline, "steps", []) or []:
            step_id = _string_attr(step, "step_id")
            artifacts = getattr(step, "a2a_artifacts", None)
            if step_id is not None and artifacts:
                artifacts_by_step_id[step_id] = list(artifacts)

    return artifacts_by_step_id


def _step_ids(steps: Any) -> list[str]:
    return [step_id for step_id in (_string_attr(step, "step_id") for step in steps or []) if step_id is not None]


def _string_attr(value: Any, attr: str) -> str | None:
    attr_value = getattr(value, attr, None)
    return attr_value if isinstance(attr_value, str) else None


def _raise_if_sidecar_restore_failed(pipeline: Any, status: str) -> None:
    result = getattr(pipeline, "sidecar_restore_result", None)
    if result is None or getattr(result, "ok", None) is not False:
        return
    result_status = getattr(result, "status", None)
    if result_status == status:
        raise _SidecarRestoreFailedError(status, getattr(result, "reason", None))


def _task_state_from_snapshot(snapshot: dict[str, Any]) -> str:
    status = snapshot.get("status")
    return _task_state_from_a2a_status(status)


def _task_state_from_a2a_status(status: Any) -> str:
    if status == "completed":
        return TASK_STATE_COMPLETED
    if status == "failed":
        return TASK_STATE_FAILED
    if status == "canceled":
        return TASK_STATE_CANCELED
    if status in {"waiting_input", "input_required"}:
        return TASK_STATE_INPUT_REQUIRED
    return TASK_STATE_INPUT_REQUIRED


def _committed_terminal_status_for_task_context(
    publisher: PipelineA2AEventPublisher,
    *,
    task_id: str,
    context_id: str,
) -> str | None:
    events = _safe_read_pipeline_journal(publisher.journal)
    scoped_events = _events_for_task_context(events, task_id=task_id, context_id=context_id)
    terminal_event = _latest_terminal_a2a_event(scoped_events)
    if terminal_event is None:
        return None
    return _terminal_status_from_a2a_event(terminal_event)


def _terminal_status_from_sidecar(status: Any) -> str | None:
    terminal_event = _terminal_event_from_sidecar_status(status)
    if terminal_event is None:
        return None
    return terminal_event[1]


def _completed_event_data_from_sidecar_status(status: Any) -> dict[str, Any]:
    """把 sidecar 终态映射成最小的 completed-event 载荷,只承载 outcome 标志。

    恢复路径没有真正的 PIPELINE_COMPLETED 事件,但 ``terminal_outcome_from_completed_event``
    只看 ``failed`` / ``canceled`` / ``early_exit`` 标志(缺省即 ``completed``),实际交接上下文
    由重建的 ``pipeline.context`` 提供。故此处仅需据 sidecar 终态还原 outcome。
    """
    if status == "failed":
        return {"failed": True}
    if status in {"user_aborted", "discarded", "canceled"}:
        return {"canceled": True}
    return {}


def _handoff_ready_present(events: list[dict[str, Any]]) -> bool:
    """判断作用域内是否已存在 ``pipeline_handoff_ready``,避免恢复补发时重复交接。"""
    return any(event.get("eventType") == "pipeline_handoff_ready" for event in events)


def _task_state_from_pipeline(
    pipeline: Any,
    snapshot: dict[str, Any],
    *,
    allow_terminal_snapshot: bool = True,
    allow_sidecar_terminal_fallback: bool = True,
) -> str:
    snapshot_status = snapshot.get("status")
    snapshot_state = _task_state_from_snapshot(snapshot)
    if snapshot_status in _TERMINAL_SNAPSHOT_STATUSES:
        return snapshot_state if allow_terminal_snapshot else TASK_STATE_INPUT_REQUIRED
    sidecar_status = getattr(pipeline, "sidecar_status", None)
    if allow_sidecar_terminal_fallback and _is_terminal_sidecar_status(sidecar_status):
        return _task_state_from_sidecar_status(sidecar_status)
    return snapshot_state


def _is_terminal_sidecar_status(status: Any) -> bool:
    return isinstance(status, str) and status in _TERMINAL_SIDECAR_STATUSES


def _task_state_from_sidecar_status(status: Any) -> str:
    if status == "completed":
        return TASK_STATE_COMPLETED
    if status == "failed":
        return TASK_STATE_FAILED
    if status in {"user_aborted", "discarded", "canceled"}:
        return TASK_STATE_CANCELED
    return TASK_STATE_INPUT_REQUIRED


def _terminal_event_from_sidecar_status(status: Any) -> tuple[str, str] | None:
    if not isinstance(status, str):
        return None
    return _TERMINAL_EVENT_BY_SIDECAR_STATUS.get(status)


def _handoff_status_from_outcome(outcome: str) -> str:
    if outcome == "failed":
        return "failed"
    if outcome == "canceled":
        return "canceled"
    return "completed"


def _terminal_sidecar_matches_task(
    publisher: PipelineA2AEventPublisher,
    sidecar_status: Any,
    *,
    task_id: str,
    context_id: str,
) -> bool:
    terminal_event = _terminal_event_from_sidecar_status(sidecar_status)
    if terminal_event is None:
        return False
    return _owner_matches_task(
        _current_sidecar_owner(publisher, context_id=context_id),
        task_id=task_id,
        context_id=context_id,
    ) or _unacknowledged_committed_terminal_matches_task(
        publisher,
        sidecar_status,
        task_id=task_id,
        context_id=context_id,
    )


def _sidecar_matches_task(
    publisher: PipelineA2AEventPublisher,
    *,
    task_id: str,
    context_id: str,
    sidecar_status: str,
) -> bool:
    owner = _current_sidecar_owner(publisher, context_id=context_id)
    if owner is None or not _owner_matches_task(owner, task_id=task_id, context_id=context_id):
        return False
    status = _normalized_a2a_status(owner.status)
    if status in _TERMINAL_A2A_STATUSES:
        raise _SidecarStateTerminalError(status)
    if sidecar_status == "waiting_input":
        return status in _WAITING_A2A_STATUSES
    if sidecar_status == "running":
        if status in _WAITING_A2A_STATUSES:
            if _pending_ask_input_from_sidecar(publisher, task_id=task_id, context_id=context_id):
                return True
            if _pending_pipeline_pause_input_from_sidecar(publisher, task_id=task_id, context_id=context_id):
                return True
        return status in _RUNNING_A2A_STATUSES
    if sidecar_status == "backup_blocked":
        return (
            status in _WAITING_A2A_STATUSES
            and _pending_backup_blocked_input_from_sidecar(
                publisher,
                task_id=task_id,
                context_id=context_id,
            )
            is not None
        )
    return False


def _active_sidecar_mismatch_error_from_publisher(
    publisher: PipelineA2AEventPublisher,
    *,
    context_id: str,
    sidecar_status: str,
) -> RecoverablePipelineInvalidParamsError:
    owner = _current_sidecar_owner(publisher, context_id=context_id)
    recoverable_task_id = owner.task_id if owner is not None and owner.task_id else "unknown"
    recoverable_context_id = owner.context_id if owner is not None and owner.context_id else context_id
    return _active_sidecar_mismatch_error(
        recoverable_task_id=recoverable_task_id,
        context_id=recoverable_context_id,
        sidecar_status=sidecar_status,
    )


def _current_sidecar_owner(publisher: PipelineA2AEventPublisher, *, context_id: str) -> _TaskContextOwner | None:
    return _current_sidecar_owner_from_stores(
        snapshot_store=publisher.snapshot_store,
        journal=publisher.journal,
        context_id=context_id,
    )


def _current_sidecar_owner_from_stores(
    *,
    snapshot_store: A2APipelineSnapshotStore,
    journal: A2APipelineJournal,
    context_id: str,
) -> _TaskContextOwner | None:
    snapshot = snapshot_store.load()
    try:
        journal_events = journal.read_all_repairing_tail()
    except Exception:
        logger.warning("Failed to inspect A2A pipeline sidecar owner journal", exc_info=True)
        raise _SidecarOwnerUnavailableError(_("A2A pipeline sidecar owner is unavailable")) from None
    snapshot = _journal_authoritative_snapshot(
        snapshot_store=snapshot_store,
        snapshot=snapshot,
        journal_events=journal_events,
    )
    snapshot_owner = _owner_from_snapshot(snapshot)
    if snapshot_owner is not None and snapshot_owner.context_id != context_id:
        snapshot_owner = None
    if snapshot_owner is not None and _has_unacknowledged_committed_event_at_or_after(
        journal_events,
        snapshot_owner.sequence,
    ):
        snapshot_owner = None
    journal_owner = _owner_from_journal_events(journal_events, context_id=context_id)
    if snapshot_owner is not None and (journal_owner is None or snapshot_owner.sequence >= journal_owner.sequence):
        return snapshot_owner
    return journal_owner


def _authoritative_snapshot_for_task(
    *,
    snapshot_store: A2APipelineSnapshotStore,
    journal: A2APipelineJournal,
    task_id: str,
    context_id: str,
) -> dict[str, Any] | None:
    snapshot = snapshot_store.load()
    try:
        events = _events_for_task_context(
            journal.read_all_repairing_tail(),
            task_id=task_id,
            context_id=context_id,
        )
    except Exception as exc:
        logger.warning(
            "Failed to build A2A pipeline snapshot from journal error_type=%s",
            type(exc).__name__,
        )
        return None
    if not events:
        return snapshot
    try:
        rebuilt = reduce_pipeline_events(events)
    except Exception as exc:
        logger.warning(
            "Failed to reduce A2A pipeline journal events error_type=%s",
            type(exc).__name__,
        )
        return None
    if not isinstance(rebuilt, dict):
        return None
    snapshot_sequence = _sequence_number(snapshot.get("lastSequence")) if isinstance(snapshot, dict) else 0
    rebuilt_sequence = _sequence_number(rebuilt.get("lastSequence"))
    if rebuilt_sequence != snapshot_sequence:
        try:
            snapshot_store.save(rebuilt)
        except Exception as exc:
            logger.debug("Failed to save repaired A2A pipeline snapshot error_type=%s", type(exc).__name__)
    return rebuilt


def _journal_authoritative_snapshot(
    *,
    snapshot_store: A2APipelineSnapshotStore,
    snapshot: dict[str, Any] | None,
    journal_events: list[dict[str, Any]],
) -> dict[str, Any] | None:
    if not journal_events:
        return snapshot
    snapshot_sequence = _sequence_number(snapshot.get("lastSequence")) if isinstance(snapshot, dict) else 0
    journal_sequence = max((_sequence_number(event.get("sequence")) for event in journal_events), default=0)
    if isinstance(snapshot, dict) and snapshot_sequence == journal_sequence:
        return snapshot
    try:
        rebuilt = reduce_pipeline_events(journal_events)
    except Exception as exc:
        logger.warning(
            "Failed to reduce A2A pipeline journal events error_type=%s",
            type(exc).__name__,
        )
        return None
    if not isinstance(rebuilt, dict):
        return None
    try:
        snapshot_store.save(rebuilt)
    except Exception as exc:
        logger.debug("Failed to save repaired A2A pipeline snapshot error_type=%s", type(exc).__name__)
    return rebuilt


def _owner_matches_task(owner: _TaskContextOwner | None, *, task_id: str, context_id: str) -> bool:
    return owner is not None and owner.task_id == task_id and owner.context_id == context_id


def _owner_from_snapshot(snapshot: dict[str, Any] | None) -> _TaskContextOwner | None:
    if not isinstance(snapshot, dict):
        return None
    return _owner_from_values(
        snapshot.get("taskId"),
        snapshot.get("contextId"),
        _sequence_number(snapshot.get("lastSequence")),
        snapshot.get("status"),
    )


def _owner_from_journal_events(events: list[dict[str, Any]], *, context_id: str) -> _TaskContextOwner | None:
    owner: _TaskContextOwner | None = None
    for event in events:
        if event.get("contextId") != context_id:
            continue
        if _is_pending_backup_publication_event(event):
            continue
        if _requires_backup_committed_ack(event) and not _has_backup_committed_ack(events, event):
            continue
        candidate = _owner_from_values(
            event.get("taskId"),
            event.get("contextId"),
            _sequence_number(event.get("sequence")),
            event.get("status"),
        )
        if candidate is not None and (owner is None or candidate.sequence >= owner.sequence):
            owner = candidate
    return owner


def _owner_from_values(
    task_id: Any,
    context_id: Any,
    sequence: int,
    status: Any = None,
) -> _TaskContextOwner | None:
    if not isinstance(task_id, str) or not task_id:
        return None
    if not isinstance(context_id, str) or not context_id:
        return None
    return _TaskContextOwner(
        task_id=task_id,
        context_id=context_id,
        sequence=sequence,
        status=status if isinstance(status, str) else None,
    )


def _normalized_a2a_status(status: str | None) -> str | None:
    if status == "input_required":
        return "waiting_input"
    return status


def _safe_read_pipeline_journal(journal: A2APipelineJournal) -> list[dict[str, Any]]:
    try:
        return journal.read_all_repairing_tail()
    except Exception:
        logger.warning("Failed to inspect A2A pipeline terminal recovery journal", exc_info=True)
        return []


def _events_for_task_context(
    events: list[dict[str, Any]],
    *,
    task_id: str,
    context_id: str,
) -> list[dict[str, Any]]:
    return [event for event in events if event.get("taskId") == task_id and event.get("contextId") == context_id]


def _latest_terminal_a2a_event(events: list[dict[str, Any]]) -> dict[str, Any] | None:
    terminal_event: dict[str, Any] | None = None
    unavailable_sequence = _latest_terminal_recovery_blocking_sequence(events)
    for event in events:
        if _sequence_number(event.get("sequence")) <= unavailable_sequence:
            continue
        if _terminal_status_from_a2a_event(event) is None:
            continue
        if _requires_backup_committed_ack(event) and not _has_backup_committed_ack(events, event):
            continue
        if terminal_event is None or _sequence_number(event.get("sequence")) >= _sequence_number(
            terminal_event.get("sequence")
        ):
            terminal_event = event
    return terminal_event


def _terminal_publication_unavailable_blocks_recovery(events: list[dict[str, Any]]) -> bool:
    unavailable_sequence = _latest_terminal_recovery_blocking_sequence(events)
    if unavailable_sequence <= 0:
        return False
    latest_terminal_sequence = max(
        (
            _sequence_number(event.get("sequence"))
            for event in events
            if _terminal_status_from_a2a_event(event) is not None
        ),
        default=0,
    )
    return unavailable_sequence >= latest_terminal_sequence


def _latest_terminal_publication_unavailable_sequence(events: list[dict[str, Any]]) -> int:
    return max(
        (
            _sequence_number(event.get("sequence"))
            for event in events
            if _is_terminal_publication_unavailable_event(event)
        ),
        default=0,
    )


def _latest_terminal_recovery_blocking_sequence(events: list[dict[str, Any]]) -> int:
    return max(
        _latest_terminal_publication_unavailable_sequence(events),
        max(
            (_sequence_number(event.get("sequence")) for event in events if event.get("eventType") == "backup_blocked"),
            default=0,
        ),
    )


def _is_terminal_publication_unavailable_event(event: dict[str, Any]) -> bool:
    if event.get("eventType") != "input_required":
        return False
    raw_data = event.get("data")
    data = raw_data if isinstance(raw_data, dict) else {}
    return data.get("kind") == _TERMINAL_PUBLICATION_UNAVAILABLE_KIND


def _requires_backup_committed_ack(event: dict[str, Any]) -> bool:
    return event.get("visibility") == _COMMITTED_BACKUP_VISIBILITY


def _has_unacknowledged_committed_terminal_event(events: list[dict[str, Any]]) -> bool:
    return any(
        _terminal_status_from_a2a_event(event) is not None
        and _requires_backup_committed_ack(event)
        and not _has_backup_committed_ack(events, event)
        for event in events
    )


def _unacknowledged_committed_terminal_matches_task(
    publisher: PipelineA2AEventPublisher,
    sidecar_status: Any,
    *,
    task_id: str,
    context_id: str,
) -> bool:
    expected_status = _terminal_status_from_sidecar(sidecar_status)
    if expected_status is None:
        return False
    events = _events_for_task_context(
        _safe_read_pipeline_journal(publisher.journal),
        task_id=task_id,
        context_id=context_id,
    )
    blocking_sequence = _latest_terminal_recovery_blocking_sequence(events)
    for event in events:
        if _sequence_number(event.get("sequence")) <= blocking_sequence:
            continue
        if _terminal_status_from_a2a_event(event) != expected_status:
            continue
        if _requires_backup_committed_ack(event) and not _has_backup_committed_ack(events, event):
            return True
    return False


def _has_unacknowledged_committed_event_at_or_after(events: list[dict[str, Any]], sequence: int) -> bool:
    return any(
        _sequence_number(event.get("sequence")) >= sequence
        and _requires_backup_committed_ack(event)
        and not _has_backup_committed_ack(events, event)
        for event in events
    )


def _has_backup_committed_ack(events: list[dict[str, Any]], terminal_event: dict[str, Any]) -> bool:
    terminal_sequence = _sequence_number(terminal_event.get("sequence"))
    terminal_event_id = terminal_event.get("eventId")
    terminal_event_type = terminal_event.get("eventType")
    for event in events:
        if event.get("eventType") != BACKUP_COMMITTED_EVENT_TYPE:
            continue
        if _sequence_number(event.get("sequence")) <= terminal_sequence:
            continue
        raw_data = event.get("data")
        data = raw_data if isinstance(raw_data, dict) else {}
        if data.get("committedEventId") == terminal_event_id:
            return True
        if (
            _sequence_number(data.get("committedSequence")) == terminal_sequence
            and data.get("committedEventType") == terminal_event_type
        ):
            return True
    return False


def _terminal_status_from_a2a_event(event: dict[str, Any]) -> str | None:
    if _is_pending_backup_publication_event(event):
        return None
    status = _normalized_a2a_status(event.get("status") if isinstance(event.get("status"), str) else None)
    if status in _TERMINAL_A2A_STATUSES:
        return status
    event_type = event.get("eventType")
    if event_type == "pipeline_completed":
        return "completed"
    if event_type == "pipeline_failed":
        return "failed"
    if event_type == "pipeline_canceled":
        return "canceled"
    return None


def _snapshot_has_conflicting_terminal_status(
    snapshot: dict[str, Any] | None,
    status: str,
    *,
    task_id: str,
    context_id: str,
) -> bool:
    if not isinstance(snapshot, dict):
        return False
    if snapshot.get("taskId") != task_id or snapshot.get("contextId") != context_id:
        return False
    snapshot_status = _normalized_a2a_status(
        snapshot.get("status") if isinstance(snapshot.get("status"), str) else None
    )
    return snapshot_status in _TERMINAL_A2A_STATUSES and snapshot_status != status


def _terminal_snapshot_needs_journal_rebuild(
    snapshot: dict[str, Any] | None,
    journal_events: list[dict[str, Any]],
    status: str,
    *,
    task_id: str,
    context_id: str,
) -> bool:
    if _terminal_snapshot_needs_recovery_event(snapshot, status, task_id=task_id, context_id=context_id):
        return True
    if not isinstance(snapshot, dict):
        return True
    snapshot_sequence = _sequence_number(snapshot.get("lastSequence"))
    journal_sequence = max((_sequence_number(event.get("sequence")) for event in journal_events), default=0)
    return bool(journal_events) and snapshot_sequence != journal_sequence


def _terminal_snapshot_needs_recovery_event(
    snapshot: dict[str, Any] | None,
    status: str,
    *,
    task_id: str,
    context_id: str,
) -> bool:
    if not isinstance(snapshot, dict):
        return True
    if snapshot.get("status") != status:
        return True
    if snapshot.get("taskId") != task_id:
        return True
    return snapshot.get("contextId") != context_id


def _sequence_number(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _a2a_state_from_task_state(state: str) -> int:
    if state == TASK_STATE_COMPLETED:
        return TaskState.TASK_STATE_COMPLETED
    if state == TASK_STATE_FAILED:
        return TaskState.TASK_STATE_FAILED
    if state == TASK_STATE_CANCELED:
        return TaskState.TASK_STATE_CANCELED
    if state == TASK_STATE_WORKING:
        return TaskState.TASK_STATE_WORKING
    return TaskState.TASK_STATE_INPUT_REQUIRED


def _public_error_details_for_a2a(details: dict[str, Any]) -> dict[str, Any]:
    payload = dict(details)
    error_id = payload.pop("error_id", None)
    if error_id is not None:
        payload["errorId"] = error_id
    return payload


def _is_retryable_executor_error(exc: Exception) -> bool:
    return isinstance(exc, (TimeoutError, httpx.TimeoutException, httpx.TransportError, ConnectionError))


def _format_exception(exc: BaseException) -> str:
    message = str(exc)
    if not message:
        return type(exc).__name__
    return f"{type(exc).__name__}: {message[:_ERROR_TEXT_MAX_CHARS]}"


async def _flush_telemetry_safely() -> None:
    from iac_code.services.telemetry import flush_telemetry

    try:
        await asyncio.to_thread(flush_telemetry)
    except Exception:
        logger.debug("flush_telemetry after pipeline task failed", exc_info=True)
