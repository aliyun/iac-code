from __future__ import annotations

import asyncio
import inspect
import json
import logging
import uuid
from contextlib import AsyncExitStack, nullcontext, suppress
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncGenerator, AsyncIterator, cast

import httpx
from a2a.server.agent_execution.active_task import INTERRUPTED_TASK_STATES, TERMINAL_TASK_STATES
from a2a.server.context import ServerCallContext
from a2a.server.events.event_queue import EventQueue
from a2a.server.events.event_queue_v2 import QueueShutDown
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_jsonrpc_routes
from a2a.server.tasks import TaskManager, TaskStore
from a2a.types import (
    CancelTaskRequest,
    DeleteTaskPushNotificationConfigRequest,
    GetTaskPushNotificationConfigRequest,
    GetTaskRequest,
    ListTaskPushNotificationConfigsRequest,
    ListTaskPushNotificationConfigsResponse,
    ListTasksRequest,
    Message,
    Role,
    SendMessageRequest,
    SubscribeToTaskRequest,
    Task,
    TaskPushNotificationConfig,
    TaskState,
    TaskStatus,
    TaskStatusUpdateEvent,
)
from a2a.utils.constants import DEFAULT_LIST_TASKS_PAGE_SIZE
from a2a.utils.errors import (
    ExtensionSupportRequiredError,
    InvalidParamsError,
    TaskNotCancelableError,
    TaskNotFoundError,
)
from a2a.utils.task import apply_history_length, decode_page_token, encode_page_token
from starlette.applications import Starlette
from starlette.routing import Route

from iac_code.a2a.agent_card import build_agent_card, build_extended_agent_card
from iac_code.a2a.app import normalize_v03_jsonrpc_version
from iac_code.a2a.artifacts import A2AArtifactStore
from iac_code.a2a.backup import SessionBackupCoordinator, await_fenced
from iac_code.a2a.event_filter_sets import (
    A2AEventDeliveryFilter,
    filter_set_message_request,
    message_event_filter_set,
    task_event_filter_set,
)
from iac_code.a2a.events import make_text_part
from iac_code.a2a.execution_control import (
    NaturalCompletionGenerationCarrier,
    RecoverableInputAdmissionCarrier,
    RecoverableInputAdmissionLease,
    natural_completion_durable_receipt,
)
from iac_code.a2a.executor import IacCodeA2AExecutor, InputResponseExecutionControlConflictError
from iac_code.a2a.exposure import normalize_a2a_exposure_types
from iac_code.a2a.input_required import parse_permission_response
from iac_code.a2a.jsonrpc_passthrough import (
    install_jsonrpc_error_data_passthrough,
    install_v03_jsonrpc_error_data_passthrough,
)
from iac_code.a2a.memory_gc import MemoryGCRegistration, prepare_memory_gc
from iac_code.a2a.metrics import NoOpA2AMetrics
from iac_code.a2a.persistence import A2APersistenceStore
from iac_code.a2a.pipeline_executor import (
    _CANCEL_WAITING_INPUT_BACKUP_BLOCKED,
    WaitingInputCancelResult,
    cancel_waiting_input_task_from_sidecar,
    recoverable_task_id_from_sidecar,
    terminal_task_state_from_sidecar,
    waiting_input_task_id_from_sidecar,
)
from iac_code.a2a.pipeline_performance import a2a_extreme_performance_enabled
from iac_code.a2a.pipeline_transport_delivery import (
    acknowledge_pipeline_transport_delivery,
    bind_pipeline_transport_delivery_route,
    bind_pipeline_transport_delivery_tracker,
    close_pipeline_transport_delivery_tracker,
    create_pipeline_transport_delivery_tracker,
    mark_pipeline_transport_delivery_dequeued,
)
from iac_code.a2a.projection import (
    project_a2a_data,
    resolve_a2a_public_path_roots,
    resolve_a2a_public_path_roots_for_data,
)
from iac_code.a2a.push import (
    A2APushConfigStore,
    A2APushSender,
    InvalidPushNotificationConfigError,
    validate_push_callback_url,
)
from iac_code.a2a.push_queue import LocalFileA2APushQueue, RedisStreamsA2APushQueue, require_redis_asyncio
from iac_code.a2a.push_secrets import A2APushSecretKeyring
from iac_code.a2a.push_worker import A2APushDeliveryWorker
from iac_code.a2a.request_mode import resolve_request_run_mode
from iac_code.a2a.request_scoped_active_task import (
    DirectMessageRequestStarted,
    DirectPipelineRecoveryRequiredError,
    DirectPipelineRouteGate,
    DirectPipelineRouteGateCarrier,
    DirectPipelineRouteOutcome,
    PipelineLifecycleEventQueueCarrier,
    RequestScopedActiveTask,
    RequestScopedActiveTaskRegistry,
)
from iac_code.a2a.resource_selector import parse_resource_selection_response
from iac_code.a2a.runtime_registry import A2ARuntimeOwner, A2ARuntimeRegistration, register_runtime_owner
from iac_code.a2a.task_store import A2ATaskStore
from iac_code.a2a.types import TASK_STATE_CANCELED
from iac_code.i18n import _
from iac_code.pipeline.config import RunMode
from iac_code.services.first_token_timing import mark_timing, timed_phase
from iac_code.services.permission_wait import PermissionWaitCheckpointStore
from iac_code.services.session_backup import SessionBackupPublishing, SessionBackupService
from iac_code.services.session_backup_staging import (
    SessionBackupStagingProcess,
    create_a2a_session_backup_runtime,
)
from iac_code.services.session_storage import SessionStorage
from iac_code.utils.public_errors import sanitize_strict_text

logger = logging.getLogger(__name__)
_ACTIVE_MESSAGE_STREAM_COMPLETED = object()
_ASGI_STREAM_END = object()
_RECOVERABLE_INPUT_ADMISSION_STATE_KEY = "iac_code.recoverable_input_admission"


@dataclass
class _ASGIResponseChunk:
    body: bytes
    more_body: bool
    consumed: asyncio.Future[None]


class _DetachedPermissionEventQueue(EventQueue):
    """Minimal producer queue for resuming an already-persisted A2A task."""

    def __init__(self, queue: asyncio.Queue[Any], task_manager: TaskManager) -> None:
        self._queue = queue
        self._task_manager = task_manager

    async def enqueue_event(self, event: Any) -> None:
        # This direct continuation bypasses DefaultRequestHandler's consumer.
        # Keep GetTask in sync even when a nonstream caller discards the events
        # or the response disconnects after its decision was committed.
        await self._task_manager.process(event)
        await self._queue.put(event)


class _StreamingASGIResponseStream(httpx.AsyncByteStream):
    def __init__(
        self,
        queue: asyncio.Queue[_ASGIResponseChunk | object],
        app_task: asyncio.Task[None],
        app_error: list[BaseException],
        disconnect: asyncio.Event,
    ) -> None:
        self._queue = queue
        self._app_task = app_task
        self._app_error = app_error
        self._disconnect = disconnect
        self._pending: _ASGIResponseChunk | None = None
        self._finished = False
        self._closed = False

    async def __aiter__(self) -> AsyncIterator[bytes]:
        try:
            while True:
                entry = await self._queue.get()
                if entry is _ASGI_STREAM_END:
                    await self._finish()
                    return
                assert isinstance(entry, _ASGIResponseChunk)
                self._pending = entry
                try:
                    if entry.body:
                        yield entry.body
                finally:
                    self._acknowledge_pending()
                if not entry.more_body:
                    await self._finish()
                    return
        finally:
            self._acknowledge_pending()

    async def aclose(self) -> None:
        if self._closed:
            return
        self._closed = True
        self._acknowledge_pending()
        self._disconnect.set()
        if not self._finished and not self._app_task.done():
            self._app_task.cancel()
        with suppress(asyncio.CancelledError):
            await self._app_task

    def _acknowledge_pending(self) -> None:
        pending = self._pending
        self._pending = None
        if pending is not None and not pending.consumed.done():
            pending.consumed.set_result(None)

    async def _finish(self) -> None:
        await self._app_task
        self._finished = True
        if self._app_error:
            raise self._app_error[0]


class _StreamingASGITransport(httpx.AsyncBaseTransport):
    def __init__(self, app: Any) -> None:
        self._app = app

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        assert isinstance(request.stream, httpx.AsyncByteStream)
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": request.method,
            "headers": [(key.lower(), value) for key, value in request.headers.raw],
            "scheme": request.url.scheme,
            "path": request.url.path,
            "raw_path": request.url.raw_path.split(b"?")[0],
            "query_string": request.url.query,
            "server": (request.url.host, request.url.port),
            "client": ("127.0.0.1", 0),
            "root_path": "",
        }
        request_chunks = request.stream.__aiter__()
        request_complete = False
        response_started = asyncio.Event()
        response_complete = False
        response_status: int | None = None
        response_headers: list[tuple[bytes, bytes]] | None = None
        response_queue: asyncio.Queue[_ASGIResponseChunk | object] = asyncio.Queue()
        disconnect = asyncio.Event()
        app_error: list[BaseException] = []

        async def receive() -> dict[str, Any]:
            nonlocal request_complete
            if request_complete:
                await disconnect.wait()
                return {"type": "http.disconnect"}
            try:
                body = await anext(request_chunks)
            except StopAsyncIteration:
                request_complete = True
                return {"type": "http.request", "body": b"", "more_body": False}
            return {"type": "http.request", "body": body, "more_body": True}

        async def send(message: dict[str, Any]) -> None:
            nonlocal response_complete, response_headers, response_status
            message_type = message["type"]
            if message_type == "http.response.start":
                if response_started.is_set():
                    raise RuntimeError("ASGI application sent duplicate response start")
                response_status = int(message["status"])
                response_headers = list(message.get("headers", []))
                response_started.set()
                return
            if message_type != "http.response.body":
                return
            if response_status is None or response_complete:
                raise RuntimeError("ASGI application sent an invalid response body")
            more_body = bool(message.get("more_body", False))
            chunk = _ASGIResponseChunk(
                body=bytes(message.get("body", b"")),
                more_body=more_body,
                consumed=asyncio.get_running_loop().create_future(),
            )
            await response_queue.put(chunk)
            await chunk.consumed
            response_complete = not more_body

        async def run_app() -> None:
            try:
                await self._app(scope, receive, send)
            except BaseException as exc:
                app_error.append(exc)
            finally:
                response_started.set()
                if not response_complete:
                    await response_queue.put(_ASGI_STREAM_END)

        app_task = asyncio.create_task(run_app(), name="a2a-streaming-asgi-dispatch")
        try:
            await response_started.wait()
            if response_status is None or response_headers is None:
                await app_task
                if app_error:
                    raise app_error[0]
                raise RuntimeError("ASGI application did not start a response")
        except BaseException:
            disconnect.set()
            if not app_task.done():
                app_task.cancel()
            with suppress(asyncio.CancelledError):
                await app_task
            raise
        stream = _StreamingASGIResponseStream(response_queue, app_task, app_error, disconnect)
        return httpx.Response(response_status, headers=response_headers, stream=stream)


@dataclass
class A2ARuntimeComponents:
    handler: DefaultRequestHandler
    task_store: A2ATaskStore
    card: Any
    app: Starlette
    _exit_stack: AsyncExitStack
    backup_service: Any | None = None
    push_worker: Any | None = None
    push_queue: Any | None = None
    runtime_registration: A2ARuntimeRegistration | None = None
    backup_staging_process: SessionBackupStagingProcess | None = None
    execution_control_service: Any | None = None
    backup_coordinator: SessionBackupCoordinator | None = None
    memory_gc: MemoryGCRegistration | None = None

    async def start_background_services(self) -> None:
        from iac_code.a2a.warmup import warmup_enabled, warmup_runtime

        if self.memory_gc is None:
            has_active_work = getattr(self.task_store, "has_active_work", None)
            if callable(has_active_work):
                self.memory_gc = prepare_memory_gc(has_active_work)
        try:
            if warmup_enabled():
                await asyncio.to_thread(warmup_runtime)
            if self.backup_staging_process is not None:
                self.backup_staging_process.start()
            if self.backup_coordinator is not None:
                # Crash recovery is an admission barrier: accepting a request before
                # all local captures are durably handed off can select stale state.
                await self.backup_coordinator.recover()
            if self.memory_gc is not None:
                self.memory_gc.start()
        except BaseException:
            if self.memory_gc is not None:
                await self.memory_gc.aclose()
                self.memory_gc = None
            raise

    async def aclose(self) -> None:
        if self.memory_gc is not None:
            await self.memory_gc.aclose()
            self.memory_gc = None
        if self.runtime_registration is not None:
            self.runtime_registration.unregister()
            self.runtime_registration = None
        await self.task_store.stop_cleanup_loop()
        if self.execution_control_service is not None:
            await self.execution_control_service.close()
        executor = getattr(self.handler, "agent_executor", None)
        if executor is not None:
            artifact_store = getattr(executor, "artifact_store", None)
            if artifact_store is not None:
                close = getattr(artifact_store, "aclose", None)
                if close is not None:
                    await close()
        detached_producers = tuple(getattr(self.handler, "_detached_message_producers", ()))
        for producer in detached_producers:
            producer.cancel()
        if detached_producers:
            await asyncio.gather(*detached_producers, return_exceptions=True)
        push_sender = getattr(self.handler, "_push_sender", None)
        if push_sender is not None:
            close = getattr(push_sender, "aclose", None)
            if close is not None:
                await close()
        if self.push_worker is not None:
            close = getattr(self.push_worker, "aclose", None)
            if close is not None:
                await close()
        if self.push_queue is not None:
            close = getattr(self.push_queue, "aclose", None)
            if close is not None:
                result = close()
                if inspect.isawaitable(result):
                    await result
        await self._exit_stack.aclose()
        if self.backup_coordinator is not None:
            await self.backup_coordinator.aclose()
        if self.backup_staging_process is not None:
            self.backup_staging_process.close()


def create_runtime_components(
    *,
    model: str,
    host: str,
    port: int,
    token: str | None = None,
    basic_username: str | None = None,
    basic_password: str | None = None,
    api_key: str | None = None,
    api_key_header: str = "X-API-Key",
    persistence_dir: str | Path | None = None,
    artifact_dir: str | Path | None = None,
    signing_secret: str | None = None,
    signing_key_id: str = "default",
    push_notifications: bool = False,
    push_queue: str = "local-file",
    push_redis_url: str | None = None,
    push_stream: str = "iac-code:a2a:push",
    push_retry_key: str = "iac-code:a2a:push:retry",
    push_dead_stream: str = "iac-code:a2a:push:dead",
    push_consumer_group: str = "iac-code-push",
    push_consumer_name: str | None = None,
    push_lease_timeout_ms: int = 300_000,
    supported_interfaces: list[dict[str, str]] | None = None,
    agent_extensions: object | None = None,
    auto_approve_permissions: bool = False,
    permission_wait: object | None = None,
    thinking_exposure: object | None = None,
    backup_service: Any | None = None,
) -> A2ARuntimeComponents:
    from iac_code.services.permission_wait import PermissionWaitPolicy

    metrics = NoOpA2AMetrics()
    permission_wait_policy = PermissionWaitPolicy.from_config(permission_wait)
    thinking_exposure_types = normalize_a2a_exposure_types(thinking_exposure)
    backup_staging_process = None
    if backup_service is None:
        backup_runtime = create_a2a_session_backup_runtime()
        backup_service = backup_runtime.service
        backup_staging_process = backup_runtime.staging_process
    persistence = A2APersistenceStore(persistence_dir) if persistence_dir is not None else None
    artifact_store = A2AArtifactStore(artifact_dir) if artifact_dir is not None else None
    push_config_store = None
    push_sender = None
    push_worker = None
    push_queue_instance = None
    push_secret_keyring = None
    if push_notifications and persistence is None:
        from iac_code.config import get_config_dir

        persistence = A2APersistenceStore(get_config_dir() / "a2a")
    task_store = A2ATaskStore(metrics=metrics, persistence=persistence, backup_service=backup_service)
    from iac_code.a2a.execution_control import ExecutionControlService

    if backup_staging_process is not None:
        backup_staging_process.coordinator_state_root = Path(persistence.root) if persistence is not None else None
    backup_coordinator = SessionBackupCoordinator(
        backup_service,
        state_root=Path(persistence.root) if persistence is not None else None,
        metrics=metrics,
    )
    execution_control_service = ExecutionControlService(
        persistence_root=Path(persistence.root) if persistence is not None else None,
        backup_service=backup_service,
        backup_coordinator=backup_coordinator,
    )
    set_execution_control_provider = getattr(task_store, "set_execution_control_provider", None)
    if callable(set_execution_control_provider):
        set_execution_control_provider(
            execution_control_service.snapshot_for_context,
            execution_control_service.has_active_work,
            execution_control_service.reserve_recoverable_input_continuation,
            execution_control_service.release_recoverable_input_continuation,
        )
    if push_notifications:
        assert persistence is not None
        push_secret_keyring = A2APushSecretKeyring(Path(persistence.root) / "push_keys.json")
        push_config_store = A2APushConfigStore(persistence=persistence, secret_keyring=push_secret_keyring)
        if push_queue == "redis-streams":
            if not push_redis_url:
                raise RuntimeError("--push-redis-url is required for --push-queue redis-streams.")
            redis_module = require_redis_asyncio()
            redis_client = redis_module.from_url(push_redis_url)
            push_queue_instance = RedisStreamsA2APushQueue(
                redis=redis_client,
                stream=push_stream,
                retry_key=push_retry_key,
                dead_stream=push_dead_stream,
                consumer_group=push_consumer_group,
                consumer_name=push_consumer_name or "",
                lease_timeout_ms=push_lease_timeout_ms,
                owns_redis=True,
                secret_keyring=push_secret_keyring,
            )
        elif push_queue == "local-file":
            push_queue_instance = LocalFileA2APushQueue(
                Path(persistence.root) / "push_queue",
                secret_keyring=push_secret_keyring,
            )
        else:
            raise RuntimeError("--push-queue must be local-file or redis-streams.")
        push_sender = A2APushSender(config_store=push_config_store, queue=push_queue_instance, metrics=metrics)
        push_worker = A2APushDeliveryWorker(
            queue=push_queue_instance,
            metrics=metrics,
            header_resolver=push_config_store.resolve_headers_for_dispatch,
            path_roots_resolver=lambda task_id: resolve_a2a_public_path_roots(task_store, task_id=task_id),
        )
    executor = IacCodeA2AExecutor(
        task_store=task_store,
        model=model,
        metrics=metrics,
        artifact_store=artifact_store,
        auto_approve_permissions=auto_approve_permissions,
        permission_wait_policy=permission_wait_policy,
        thinking_exposure_types=thinking_exposure_types,
        backup_service=backup_service,
        execution_control_service=execution_control_service,
    )
    card = build_agent_card(
        host=host,
        port=port,
        token_enabled=bool(token),
        basic_enabled=bool(basic_username and basic_password),
        api_key_enabled=bool(api_key),
        api_key_header=api_key_header,
        signing_secret=signing_secret,
        signing_key_id=signing_key_id,
        push_notifications=push_notifications,
        supported_interfaces=supported_interfaces,
        agent_extensions=agent_extensions,
        thinking_exposure_types=thinking_exposure_types,
    )
    handler = IacCodeRequestHandler(
        agent_executor=executor,
        task_store=task_store,
        agent_card=card,
        push_config_store=push_config_store,
        push_sender=push_sender,
        extended_agent_card=build_extended_agent_card(card),
        backup_service=backup_service,
        metrics=metrics,
    )
    app = _create_dispatch_app(handler)
    runtime_registration = register_runtime_owner(
        A2ARuntimeOwner(
            task_store=task_store,
            model=model,
            metrics=metrics,
            persistence_root=persistence.root if persistence is not None else None,
            artifact_store=artifact_store,
            auto_approve_permissions=auto_approve_permissions,
            thinking_exposure_types=thinking_exposure_types,
        )
    )
    return A2ARuntimeComponents(
        handler=handler,
        task_store=task_store,
        card=card,
        app=app,
        _exit_stack=AsyncExitStack(),
        backup_service=backup_service,
        push_worker=push_worker,
        push_queue=push_queue_instance,
        runtime_registration=runtime_registration,
        backup_staging_process=backup_staging_process,
        execution_control_service=execution_control_service,
        backup_coordinator=backup_coordinator,
    )


class IacCodeRequestHandler(DefaultRequestHandler):
    task_store: TaskStore

    def __init__(
        self,
        *args: Any,
        backup_service: Any | None = None,
        metrics: Any | None = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        self._active_task_registry = RequestScopedActiveTaskRegistry(
            agent_executor=self.agent_executor,
            task_store=self.task_store,
            push_sender=self._push_sender,
        )
        self._backup_service = backup_service or SessionBackupService()
        self._metrics = metrics or NoOpA2AMetrics()
        self._detached_message_producers: set[asyncio.Task[Any]] = set()

    async def on_get_task(self, params: GetTaskRequest, context):
        self._validate_extensions(context)
        return await super().on_get_task(params, context)

    async def on_list_tasks(self, params: ListTasksRequest, context):
        self._validate_extensions(context)
        return await super().on_list_tasks(params, context)

    @timed_phase("sdk_task_prepare")
    async def _setup_active_task(self, params: SendMessageRequest, call_context):
        active_task, request_context = await super()._setup_active_task(params, call_context)
        PipelineLifecycleEventQueueCarrier.attach(request_context)
        NaturalCompletionGenerationCarrier.prepare(request_context)
        admission = self._peek_recoverable_input_admission(call_context)
        lease = None
        if admission is not None and isinstance(self.task_store, A2ATaskStore):
            lease = RecoverableInputAdmissionLease(
                admission,
                acknowledge_enqueue=lambda token: self._acknowledge_recoverable_input_enqueue(call_context, token),
                release=self.task_store.release_recoverable_input_admission,
            )
        RecoverableInputAdmissionCarrier.attach(request_context, lease)
        return active_task, request_context

    @staticmethod
    def _peek_recoverable_input_admission(call_context) -> str | None:
        state = getattr(call_context, "state", None)
        admission = state.get(_RECOVERABLE_INPUT_ADMISSION_STATE_KEY) if isinstance(state, dict) else None
        return admission if isinstance(admission, str) and admission else None

    @staticmethod
    def _acknowledge_recoverable_input_enqueue(call_context, admission: str) -> bool:
        state = getattr(call_context, "state", None)
        if not isinstance(state, dict) or state.get(_RECOVERABLE_INPUT_ADMISSION_STATE_KEY) != admission:
            return False
        state.pop(_RECOVERABLE_INPUT_ADMISSION_STATE_KEY, None)
        return True

    @staticmethod
    def _stage_recoverable_input_admission(call_context, admission: str | None) -> None:
        state = getattr(call_context, "state", None)
        if not isinstance(state, dict):
            if admission is None:
                return
            raise RuntimeError("Server call context cannot carry a recovery admission")
        state.pop(_RECOVERABLE_INPUT_ADMISSION_STATE_KEY, None)
        if admission is not None:
            state[_RECOVERABLE_INPUT_ADMISSION_STATE_KEY] = admission

    @staticmethod
    def _take_recoverable_input_admission(call_context) -> str | None:
        state = getattr(call_context, "state", None)
        if isinstance(state, dict):
            admission = state.pop(_RECOVERABLE_INPUT_ADMISSION_STATE_KEY, None)
            return admission if isinstance(admission, str) and admission else None
        return None

    async def _reconcile_and_replace_recovered_sdk_task(
        self,
        params: SendMessageRequest,
        context: Any,
    ) -> str | None:
        task_id = params.message.task_id
        if not task_id:
            return None
        context_id = params.message.context_id
        if not context_id:
            return None
        registry = cast("RequestScopedActiveTaskRegistry | None", getattr(self, "_active_task_registry", None))
        if registry is None:
            return await self._reconcile_recoverable_pipeline_task(params, context)
        reconcile_and_replace = getattr(registry, "reconcile_and_replace_for_recovery", None)
        if not callable(reconcile_and_replace):
            return await self._reconcile_recoverable_pipeline_task(params, context)
        return await reconcile_and_replace(
            task_id,
            call_context=context,
            context_id=context_id,
            acquire_admission=lambda: self._reconcile_recoverable_pipeline_task(params, context),
            release_admission=(
                self.task_store.release_recoverable_input_admission
                if isinstance(self.task_store, A2ATaskStore)
                else None
            ),
        )

    async def _reject_explicit_canceled_pipeline_task(self, params: SendMessageRequest, context: Any) -> None:
        """Keep an old lifecycle ledger from masking the SDK's terminal refusal."""

        message = params.message
        task_id = getattr(message, "task_id", None)
        context_id = getattr(message, "context_id", None)
        if (
            not task_id
            or not context_id
            or resolve_request_run_mode(message) is not RunMode.PIPELINE
            or parse_permission_response(message) is not None
            or parse_resource_selection_response(message) is not None
            or not isinstance(self.task_store, A2ATaskStore)
        ):
            return
        task = await self.task_store.get(task_id, context)
        if (
            task is None
            or task.id != task_id
            or task.context_id != context_id
            or task.status.state != TaskState.TASK_STATE_CANCELED
        ):
            return
        record = await self.task_store.get_task_record(task_id)
        if (
            record.task_id != task_id
            or record.context_id != context_id
            or record.owner != self.task_store.owner_for_context(context)
            or record.state != TASK_STATE_CANCELED
        ):
            return
        # This refuses an unaccepted hint only. The omitted-task resolver must
        # independently prove writer release, reserve its successor, and win CAS.
        raise InvalidParamsError(f"Task {task.id} is in terminal state: {task.status.state}")

    async def _release_untransferred_recovery(
        self,
        params: SendMessageRequest,
        context: Any,
    ) -> None:
        admission = self._take_recoverable_input_admission(context)
        if admission is None:
            return
        task_id = params.message.task_id
        if task_id:
            registry = cast("RequestScopedActiveTaskRegistry", self._active_task_registry)
            await registry.cancel_recovery_reservation(task_id, admission)
        if isinstance(self.task_store, A2ATaskStore):
            await self.task_store.release_recoverable_input_admission(admission)

    async def _finalize_natural_execution(self, params: SendMessageRequest, context: Any) -> None:
        """Settle the execution only after the request's response stream is exhausted."""

        await self._finalize_natural_execution_boundary(
            task_id=getattr(params.message, "task_id", None),
            context_id=getattr(params.message, "context_id", None),
            context=context,
        )

    async def _finalize_natural_execution_boundary(self, *, task_id: Any, context_id: Any, context: Any) -> None:
        """Settle a pending natural completion once its response stream is delivered.

        The generation is carried on the delivering request's ``ServerCallContext``;
        when it is absent (e.g. a bare observer that did not deliver the executor
        turn) ``mark_delivered`` returns ``None`` and this is a no-op, so the
        controller never claims natural completion from a non-delivering path.
        """

        completion_generation = NaturalCompletionGenerationCarrier.mark_delivered(context)
        finalize = getattr(getattr(self, "agent_executor", None), "finalize_natural_execution", None)
        if (
            not callable(finalize)
            or not task_id
            or not context_id
            or completion_generation is None
            or not isinstance(self.task_store, A2ATaskStore)
        ):
            return
        finalized_state = await finalize(
            context_id=context_id,
            task_id=task_id,
            owner=self.task_store.owner_for_context(context),
            completion_generation=completion_generation,
        )
        if (
            natural_completion_durable_receipt(
                finalized_state,
                context_id=context_id,
                task_id=task_id,
                completion_generation=completion_generation,
            )
            is None
        ):
            state = finalized_state if isinstance(finalized_state, dict) else {}
            blockers = state.get("blockers")
            blocker_counts = (
                {
                    item["kind"]: item["count"]
                    for item in blockers
                    if isinstance(item, dict)
                    and item.get("kind")
                    in {
                        "execution",
                        "agent_loop",
                        "background_agent",
                        "permission_cleanup",
                        "tool",
                        "tool_batch",
                        "llm",
                    }
                    and type(item.get("count")) is int
                    and 0 < item["count"] <= 10000
                }
                if isinstance(blockers, list)
                else {}
            )
            logger.warning(
                "A2A natural handoff unavailable: phase=%s status=%s blocker_counts=%s",
                state.get("phase"),
                state.get("executionStatus"),
                json.dumps(blocker_counts, sort_keys=True),
            )
            raise RuntimeError("Natural completion did not produce an exact durable handoff receipt")

    async def _settle_nonstream_input_required_result(
        self,
        result: Message | Task,
        params: SendMessageRequest,
        context: Any,
    ) -> Message | Task:
        """Wait for the accepted request before finalizing an input boundary."""

        if (
            not isinstance(result, Task)
            or result.status.state != TaskState.TASK_STATE_INPUT_REQUIRED
            or bool(getattr(getattr(params, "configuration", None), "return_immediately", False))
        ):
            return result
        get_active_task = getattr(self._active_task_registry, "get", None)
        if not callable(get_active_task):
            return result
        active_task = await get_active_task(result.id)
        if isinstance(active_task, RequestScopedActiveTask):
            await active_task.wait_for_accepted_requests()
            refreshed = await self.task_store.get(result.id, context)
            if refreshed is not None:
                return apply_history_length(refreshed, params.configuration)
        return result

    async def on_message_send(self, params: SendMessageRequest, context):
        mark_timing("a2a_handler_entered", once=True)
        self._validate_extensions(context)
        await self._prepare_message_request(params)
        permission_response = parse_permission_response(params.message)
        resource_selection_response = parse_resource_selection_response(params.message)
        input_response = permission_response or resource_selection_response
        if input_response is None:
            await self._reject_explicit_canceled_pipeline_task(params, context)
        if input_response is not None and not params.message.task_id:
            params.message.task_id = input_response.task_id
        if permission_response is not None:
            resolve = getattr(getattr(self, "agent_executor", None), "resolve_sideband_permission", None)
            if callable(resolve):
                ack = await resolve(permission_response, metadata=params.message)
                if ack is not None:
                    return ack
            if isinstance(self.task_store, A2ATaskStore) and not await self.task_store.is_task_active(
                permission_response.task_id
            ):
                task = await self.task_store.get(permission_response.task_id, context)
                if task is not None:
                    async for _event in self._on_inactive_input_response_send_stream(
                        params,
                        context,
                        task=task,
                    ):
                        pass
                    await self._finalize_natural_execution(params, context)
                    refreshed = await self.task_store.get(permission_response.task_id, context)
                    return refreshed or task
        elif resource_selection_response is not None and isinstance(self.task_store, A2ATaskStore):
            if not await self.task_store.is_task_active(resource_selection_response.task_id):
                task = await self.task_store.get(resource_selection_response.task_id, context)
                if task is not None:
                    async for _event in self._on_inactive_input_response_send_stream(
                        params,
                        context,
                        task=task,
                    ):
                        pass
                    await self._finalize_natural_execution(params, context)
                    refreshed = await self.task_store.get(resource_selection_response.task_id, context)
                    return refreshed or task
        await self._hydrate_pipeline_task_id_for_request(params, context)
        admission = await self._reconcile_and_replace_recovered_sdk_task(params, context)
        self._stage_recoverable_input_admission(context, admission)
        try:
            try:
                result = await super().on_message_send(params, context)
            except InputResponseExecutionControlConflictError:
                if resolve_request_run_mode(params.message) is not RunMode.PIPELINE:
                    raise
                admission = await self._wait_for_direct_pipeline_recovery(params, context)
                self._stage_recoverable_input_admission(context, admission)
                result = await super().on_message_send(params, context)
            result = await self._settle_nonstream_input_required_result(
                result,
                params,
                context,
            )
            await self._finalize_natural_execution(params, context)
            return result
        finally:
            await self._release_untransferred_recovery(params, context)

    async def on_message_send_stream(self, params: SendMessageRequest, context):
        filter_set = message_event_filter_set(params)
        delivery = A2AEventDeliveryFilter(filter_set)
        stream = self._on_message_send_stream_unfiltered(filter_set_message_request(params, filter_set), context)
        try:
            async for event in stream:
                projected = delivery.project(event)
                if projected is not None:
                    yield projected
        finally:
            await stream.aclose()

    async def _on_message_send_stream_unfiltered(self, params: SendMessageRequest, context):
        mark_timing("a2a_handler_entered", once=True)
        self._validate_extensions(context)
        await self._prepare_message_request(params)
        permission_response = parse_permission_response(params.message)
        resource_selection_response = parse_resource_selection_response(params.message)
        input_response = permission_response or resource_selection_response
        if input_response is None:
            await self._reject_explicit_canceled_pipeline_task(params, context)
        if input_response is not None and not params.message.task_id:
            params.message.task_id = input_response.task_id
        if permission_response is not None:
            task_active = False
            task_id_for_check = params.message.task_id
            task_store = getattr(self, "task_store", None)
            if task_id_for_check and isinstance(task_store, A2ATaskStore):
                task_active = await task_store.is_task_active(task_id_for_check)
            if not task_active:
                resolve = getattr(getattr(self, "agent_executor", None), "resolve_sideband_permission", None)
                if callable(resolve):
                    ack = await resolve(permission_response, metadata=params.message)
                    if ack is not None:
                        yield ack
                        return
        if input_response is None:
            await self._hydrate_pipeline_task_id_for_request(params, context)
            admission = await self._reconcile_and_replace_recovered_sdk_task(params, context)
        else:
            admission = None
        self._stage_recoverable_input_admission(context, admission)
        try:
            task_id = params.message.task_id or None
            if task_id and isinstance(self.task_store, A2ATaskStore) and await self.task_store.is_task_active(task_id):
                task = await self.task_store.get(task_id, context)
                active_task = await self._active_task_registry.get(task_id)
                if (
                    task is not None
                    and active_task is not None
                    and task.status.state not in TERMINAL_TASK_STATES
                    and (task.status.state not in INTERRUPTED_TASK_STATES or input_response is not None)
                ):
                    route_gate = (
                        DirectPipelineRouteGate()
                        if input_response is None and resolve_request_run_mode(params.message) is RunMode.PIPELINE
                        else None
                    )
                    active_stream = self._on_active_message_send_stream(
                        params,
                        context,
                        task=task,
                        active_task=active_task,
                        route_gate=route_gate,
                    )
                    recovery_required = False
                    try:
                        try:
                            async for event in active_stream:
                                yield event
                        except (DirectPipelineRecoveryRequiredError, InputResponseExecutionControlConflictError):
                            recovery_required = True
                    finally:
                        await active_stream.aclose()
                    if not recovery_required:
                        await self._finalize_natural_execution(params, context)
                        return
                    admission = await self._wait_for_direct_pipeline_recovery(params, context)
                    self._stage_recoverable_input_admission(context, admission)
            if input_response is not None and isinstance(self.task_store, A2ATaskStore):
                task = await self.task_store.get(input_response.task_id, context)
                if task is not None:
                    direct_stream = self._on_inactive_input_response_send_stream(params, context, task=task)
                    try:
                        async for event in direct_stream:
                            yield event
                    finally:
                        await direct_stream.aclose()
                    await self._finalize_natural_execution(params, context)
                    return
            pipeline_mode = resolve_request_run_mode(params.message) is RunMode.PIPELINE
            natural_boundary_delivered = False
            stream_exhausted = False
            close_after_natural_boundary = False
            base_event_delivered = False
            try:
                for attempt in range(2):
                    base_stream = super().on_message_send_stream(params, context)
                    tracked_stream = (
                        base_stream
                        if pipeline_mode
                        else _iterate_with_pipeline_transport_tracking(
                            base_stream,
                            task_id=getattr(params.message, "task_id", None) or None,
                            context_id=getattr(params.message, "context_id", None) or None,
                        )
                    )
                    try:
                        async for event in tracked_stream:
                            mark_pipeline_transport_delivery_dequeued(event)
                            event_state = _task_event_state(event)
                            natural_boundary_delivered = not pipeline_mode and (
                                event_state in TERMINAL_TASK_STATES
                                or event_state == TaskState.TASK_STATE_INPUT_REQUIRED
                            )
                            yield event
                            base_event_delivered = True
                            acknowledge_pipeline_transport_delivery(event)
                        stream_exhausted = True
                        break
                    except InputResponseExecutionControlConflictError:
                        if not pipeline_mode or attempt != 0 or base_event_delivered:
                            raise
                        admission = await self._wait_for_direct_pipeline_recovery(params, context)
                        self._stage_recoverable_input_admission(context, admission)
                    except GeneratorExit:
                        close_after_natural_boundary = natural_boundary_delivered
                        raise
                    finally:
                        await tracked_stream.aclose()
            finally:
                if stream_exhausted or close_after_natural_boundary:
                    await self._finalize_natural_execution(params, context)
        finally:
            await self._release_untransferred_recovery(params, context)

    async def _on_inactive_input_response_send_stream(self, params: SendMessageRequest, context, *, task: Task):
        """Resume an existing input boundary without asking the SDK to recreate its task."""

        a2a_task_store = self.task_store if isinstance(self.task_store, A2ATaskStore) else None
        if resolve_request_run_mode(params.message) is RunMode.PIPELINE:
            wait = getattr(self.agent_executor, "wait_until_recoverable_pipeline_input", None)
            if parse_permission_response(params.message) is not None:
                wait = getattr(self.agent_executor, "wait_until_recoverable_permission_input", wait)
            if callable(wait):
                await wait(context_id=task.context_id, task_id=task.id)
            if a2a_task_store is not None:
                try:
                    await a2a_task_store.wait_until_task_inactive(task.id, timeout=30)
                except TimeoutError as exc:
                    raise InvalidParamsError(
                        "Pipeline continuation is still finalizing; retry the same request."
                    ) from exc

        request_context = await self._request_context_builder.build(
            params=params,
            task_id=task.id,
            context_id=params.message.context_id,
            task=task,
            context=context,
        )
        admission = self._peek_recoverable_input_admission(context)
        if admission is not None and a2a_task_store is not None:
            lease = RecoverableInputAdmissionLease(
                admission,
                acknowledge_enqueue=lambda token: self._acknowledge_recoverable_input_enqueue(context, token),
                release=a2a_task_store.release_recoverable_input_admission,
            )
            RecoverableInputAdmissionCarrier.attach(request_context, lease)
        completed = object()
        queue: asyncio.Queue[Any] = asyncio.Queue(maxsize=1024)

        async def run_permission_response() -> None:
            nonlocal request_context
            try:
                task_manager = TaskManager(
                    task_id=task.id,
                    context_id=task.context_id,
                    task_store=self.task_store,
                    context=context,
                    initial_message=None,
                )
                event_queue = _DetachedPermissionEventQueue(queue, task_manager)
                RecoverableInputAdmissionCarrier.acknowledge_enqueued(request_context, asyncio.current_task())
                try:
                    await self.agent_executor.execute(request_context, event_queue)
                except InputResponseExecutionControlConflictError:
                    if resolve_request_run_mode(params.message) is not RunMode.PIPELINE:
                        raise
                    if a2a_task_store is None:
                        raise
                    wait = getattr(self.agent_executor, "wait_until_recoverable_pipeline_input", None)
                    if callable(wait):
                        await wait(context_id=task.context_id, task_id=task.id)
                    admission = await self._reconcile_and_replace_recovered_sdk_task(params, context)
                    if admission is None:
                        raise
                    self._stage_recoverable_input_admission(context, admission)
                    request_context = await self._request_context_builder.build(
                        params=params,
                        task_id=task.id,
                        context_id=params.message.context_id,
                        task=task,
                        context=context,
                    )
                    lease = RecoverableInputAdmissionLease(
                        admission,
                        acknowledge_enqueue=lambda token: self._acknowledge_recoverable_input_enqueue(context, token),
                        release=a2a_task_store.release_recoverable_input_admission,
                    )
                    RecoverableInputAdmissionCarrier.attach(request_context, lease)
                    RecoverableInputAdmissionCarrier.acknowledge_enqueued(request_context, asyncio.current_task())
                    await self.agent_executor.execute(request_context, event_queue)
            except BaseException as exc:
                await queue.put(exc)
            finally:
                await queue.put(completed)

        producer = asyncio.create_task(run_permission_response())
        handed_off = False
        try:
            while True:
                event = await queue.get()
                if event is completed:
                    break
                if isinstance(event, BaseException):
                    raise event
                if isinstance(event, Task):
                    self._validate_task_id_match(task.id, event.id)
                    yield apply_history_length(event, params.configuration)
                else:
                    yield event
            await producer
        except (asyncio.CancelledError, GeneratorExit):
            # The decision may already be committed. Let the same continuation
            # finish exactly once even if the response transport disappears.
            handed_off = True
            drain_task = asyncio.create_task(
                self._drain_inactive_permission_response(
                    queue,
                    producer,
                    completed,
                    params=params,
                    context=context,
                ),
                name=f"a2a-detached-permission-producer-{task.id}",
            )
            self._detached_message_producers.add(drain_task)
            drain_task.add_done_callback(self._detached_message_producers.discard)
            raise
        finally:
            if not handed_off and not producer.done():
                producer.cancel()
                with suppress(asyncio.CancelledError):
                    await producer

    async def _on_inactive_permission_send_stream(self, params: SendMessageRequest, context, *, task: Task):
        """Backward-compatible alias for the generic input-required resume path."""

        async for event in self._on_inactive_input_response_send_stream(params, context, task=task):
            yield event

    async def _drain_inactive_permission_response(
        self,
        queue: asyncio.Queue[Any],
        producer: asyncio.Task[None],
        completed: object,
        *,
        params: SendMessageRequest,
        context: Any,
    ) -> None:
        try:
            while True:
                value = await queue.get()
                if value is completed:
                    break
            await producer
            await self._finalize_natural_execution(params, context)
        except asyncio.CancelledError:
            if not producer.done():
                producer.cancel()
                await asyncio.gather(producer, return_exceptions=True)
            raise
        except BaseException:
            logger.debug("Detached permission response continuation failed", exc_info=True)

    async def _on_active_message_send_stream(
        self,
        params: SendMessageRequest,
        context,
        *,
        task: Task,
        active_task,
        route_gate: DirectPipelineRouteGate | None = None,
    ):
        request_context = await self._request_context_builder.build(
            params=params,
            task_id=task.id,
            context_id=params.message.context_id,
            task=task,
            context=context,
        )
        if route_gate is not None:
            DirectPipelineRouteGateCarrier.attach(request_context, route_gate)
        direct_message_lock = active_task.direct_message_lock
        await direct_message_lock.acquire()
        reference_registered = False
        tapped_queue = None
        producer_task = None
        producer_owns_lock = False
        delivery_tracker = None

        try:
            async with active_task._lock:
                if active_task._is_finished.is_set():
                    raise InvalidParamsError(
                        _("Task {task_id} is already completed.").format(task_id=active_task.task_id)
                    )
                active_task._reference_count += 1
                reference_registered = True
            tapped_queue = await active_task._event_queue_subscribers.tap()
            request_started = route_gate.marker if route_gate is not None else DirectMessageRequestStarted()
            if route_gate is None:
                await active_task._event_queue_agent.enqueue_event(request_started)

            async def run_active_message() -> None:
                try:
                    await self.agent_executor.execute(request_context, active_task._event_queue_agent)
                finally:
                    try:
                        await self._wait_for_active_message_events(active_task)
                        with suppress(QueueShutDown):
                            await tapped_queue._put_internal((_ACTIVE_MESSAGE_STREAM_COMPLETED, None))
                    finally:
                        direct_message_lock.release()

            delivery_tracker = create_pipeline_transport_delivery_tracker()
            with bind_pipeline_transport_delivery_route(
                delivery_tracker,
                task_id=task.id,
                context_id=getattr(task, "context_id", None) or params.message.context_id,
            ):
                with bind_pipeline_transport_delivery_tracker(delivery_tracker):
                    producer_task = asyncio.create_task(run_active_message())
                    producer_owns_lock = True

                boundary_reached = False
                while True:
                    try:
                        dequeued = await tapped_queue.dequeue_event()
                    except QueueShutDown:
                        break
                    event, updated_task = cast(Any, dequeued)
                    try:
                        if event is _ACTIVE_MESSAGE_STREAM_COMPLETED:
                            break
                        if isinstance(event, DirectMessageRequestStarted):
                            if event is request_started:
                                boundary_reached = True
                            continue
                        if not boundary_reached:
                            continue
                        if isinstance(event, BaseException):
                            raise event
                        if RequestScopedActiveTask.is_stale_terminal_projection(event, updated_task):
                            continue
                        mark_pipeline_transport_delivery_dequeued(event)
                        if isinstance(event, Task):
                            self._validate_task_id_match(task.id, event.id)
                            yield apply_history_length(event, params.configuration)
                        else:
                            yield event
                    finally:
                        tapped_queue.task_done()
                    acknowledge_pipeline_transport_delivery(event)
            assert producer_task is not None
            completed_producer = producer_task
            producer_task = None
            await completed_producer
            if route_gate is not None:
                if route_gate.outcome is DirectPipelineRouteOutcome.RECOVERY_REQUIRED:
                    raise DirectPipelineRecoveryRequiredError
                if route_gate.outcome is DirectPipelineRouteOutcome.PENDING:
                    raise RuntimeError("Active Pipeline follow-up did not resolve its route gate")
        except (asyncio.CancelledError, GeneratorExit):
            raise
        finally:
            if delivery_tracker is not None:
                close_pipeline_transport_delivery_tracker(delivery_tracker)
            if tapped_queue is not None:
                await tapped_queue.close(immediate=True)
            if reference_registered:
                async with active_task._lock:
                    active_task._reference_count -= 1
                await active_task._maybe_cleanup()
            if not producer_owns_lock:
                direct_message_lock.release()
            if producer_task is not None:
                if route_gate is not None:
                    cleanup_task = asyncio.create_task(
                        self._finish_detached_active_pipeline_request(
                            producer_task,
                            params=params,
                            context=context,
                            route_gate=route_gate,
                        ),
                        name=f"a2a-detached-pipeline-recovery-{task.id}",
                    )
                    self._track_detached_message_producer(cleanup_task)
                elif producer_task.done():
                    await self._cleanup_active_message_producer(producer_task, task.id)
                else:
                    cleanup_task = asyncio.create_task(
                        self._cleanup_active_message_producer(producer_task, task.id),
                        name=f"a2a-detached-message-producer-{task.id}",
                    )
                    self._track_detached_message_producer(cleanup_task)

    def _track_detached_message_producer(self, task: asyncio.Task[Any]) -> None:
        detached_producers = getattr(self, "_detached_message_producers", None)
        if detached_producers is None:
            detached_producers = set()
            self._detached_message_producers = detached_producers
        detached_producers.add(task)
        task.add_done_callback(detached_producers.discard)

    async def _finish_detached_active_pipeline_request(
        self,
        producer_task: asyncio.Task[Any],
        *,
        params: SendMessageRequest,
        context: Any,
        route_gate: DirectPipelineRouteGate,
    ) -> None:
        task_id = params.message.task_id or "unknown"
        detached_context = self._copy_detached_recovery_context(context)
        base_stream = None
        try:
            await producer_task
            if route_gate.outcome is DirectPipelineRouteOutcome.ACTIVE:
                return
            if route_gate.outcome is DirectPipelineRouteOutcome.PENDING:
                raise RuntimeError("Active Pipeline follow-up did not resolve its route gate")

            admission = await self._wait_for_direct_pipeline_recovery(params, detached_context)
            self._stage_recoverable_input_admission(detached_context, admission)
            base_stream = DefaultRequestHandler.on_message_send_stream(self, params, detached_context)
            async for _event in base_stream:
                pass
        except asyncio.CancelledError:
            if not producer_task.done():
                producer_task.cancel()
                await asyncio.gather(producer_task, return_exceptions=True)
            raise
        except Exception as exc:
            logger.error(
                "Detached active Pipeline recovery task_id=%s failed: %s",
                sanitize_strict_text(task_id),
                sanitize_strict_text(str(exc)),
            )
        finally:
            if base_stream is not None:
                await base_stream.aclose()
            await self._release_untransferred_recovery(params, detached_context)

    @staticmethod
    def _copy_detached_recovery_context(context: ServerCallContext) -> ServerCallContext:
        state = dict(context.state)
        state.pop(_RECOVERABLE_INPUT_ADMISSION_STATE_KEY, None)
        return ServerCallContext(
            state=state,
            user=context.user,
            tenant=context.tenant,
            requested_extensions=set(context.requested_extensions),
        )

    async def _wait_for_direct_pipeline_recovery(
        self,
        params: SendMessageRequest,
        context: Any,
    ) -> str:
        task_id = params.message.task_id
        context_id = params.message.context_id
        if not task_id or not context_id:
            raise InvalidParamsError("Pipeline recovery requires task and context ids")
        wait = getattr(getattr(self, "agent_executor", None), "wait_until_recoverable_pipeline_input", None)
        if callable(wait):
            await wait(context_id=context_id, task_id=task_id)
        if isinstance(self.task_store, A2ATaskStore):
            try:
                await self.task_store.wait_until_task_inactive(task_id, timeout=30)
            except TimeoutError as exc:
                raise InvalidParamsError("Pipeline continuation is still finalizing; retry the same request.") from exc
        admission = await self._reconcile_and_replace_recovered_sdk_task(params, context)
        if admission is None:
            raise InvalidParamsError("Pipeline continuation is not ready; retry the same request.")
        return admission

    async def _hydrate_recoverable_pipeline_task_id(self, params: SendMessageRequest, context: Any = None) -> None:
        if resolve_request_run_mode(params.message) is not RunMode.PIPELINE or not isinstance(
            self.task_store, A2ATaskStore
        ):
            return
        message = getattr(params, "message", None)
        if message is None:
            return
        # Correlated control messages must keep their explicit boundary identity;
        # they are never ordinary business turns eligible for a successor.
        if parse_permission_response(message) is not None or parse_resource_selection_response(message) is not None:
            return
        if getattr(message, "task_id", None):
            return
        context_id = getattr(message, "context_id", None)
        if not isinstance(context_id, str) or not context_id:
            return
        try:
            context_record = await self.task_store.get_context_record(context_id)
        except ValueError:
            # A context supplied for a brand-new business turn is created by
            # the normal SDK/executor path; there is nothing to hydrate yet.
            return
        try:
            if not SessionStorage().exists(context_record.cwd, context_record.session_id):
                reconcile = getattr(self.agent_executor, "_reconcile_session_before_route", None)
                if callable(reconcile):
                    await reconcile(context_id=context_id, cwd=context_record.cwd)
            resolve = getattr(self.agent_executor, "resolve_omitted_pipeline_task_id", None)
            if not callable(resolve):
                return
            invocation_id = getattr(message, "message_id", None) or "dispatch-" + uuid.uuid4().hex
            task_id = await resolve(
                context_id=context_id,
                cwd=context_record.cwd,
                invocation_id=invocation_id,
            )
        except Exception:
            logger.debug("Failed to hydrate A2A pipeline task id for context %s", context_id, exc_info=True)
            raise
        if task_id:
            try:
                existing_record = await self.task_store.get_task_record(task_id)
            except ValueError:
                existing_record = None
            request_owner = self.task_store.owner_for_context(context)
            if existing_record is not None and existing_record.owner and existing_record.owner != request_owner:
                # Preserve SDK owner isolation: binding the id is sufficient;
                # the scoped store must surface TaskNotFound to this caller.
                message.task_id = task_id
                return
            await self.task_store.get_or_create_task(task_id=task_id, context_id=context_id, restore_interrupted=False)
            if await self.task_store.get(task_id, context) is None:
                await self.task_store.save(
                    Task(
                        id=task_id,
                        context_id=context_id,
                        status=TaskStatus(state=TaskState.TASK_STATE_SUBMITTED),
                    ),
                    context,
                )
            message.task_id = task_id

    @timed_phase("pipeline_task_identity_resolve")
    async def _hydrate_pipeline_task_id_for_request(self, params: SendMessageRequest, context: Any) -> None:
        hydrate = self._hydrate_recoverable_pipeline_task_id
        if len(inspect.signature(hydrate).parameters) == 1:
            await hydrate(params)
            return
        await hydrate(params, context)

    @timed_phase("pipeline_recovery_route")
    async def _reconcile_recoverable_pipeline_task(self, params: SendMessageRequest, context) -> str | None:
        if resolve_request_run_mode(params.message) is not RunMode.PIPELINE or not isinstance(
            self.task_store, A2ATaskStore
        ):
            return None
        message = getattr(params, "message", None)
        if message is None:
            return None
        task_id = getattr(message, "task_id", None)
        if not isinstance(task_id, str) or not task_id:
            return None
        try:
            task = await self.task_store.get(task_id, context)
        except Exception:
            logger.debug("Failed to load A2A task %s before pipeline reconciliation", task_id, exc_info=True)
            return None
        if task is None or (
            task.status.state not in TERMINAL_TASK_STATES and task.status.state != TaskState.TASK_STATE_INPUT_REQUIRED
        ):
            return None

        context_id = getattr(message, "context_id", None) or getattr(task, "context_id", None)
        if not isinstance(context_id, str) or not context_id:
            return None
        try:
            context_record = await self.task_store.get_context_record(context_id)
            recoverable_task_id = recoverable_task_id_from_sidecar(
                cwd=context_record.cwd,
                session_id=context_record.session_id,
                context_id=context_id,
                include_running=False,
            )
        except Exception:
            logger.debug("Failed to inspect recoverable A2A pipeline task %s", task_id, exc_info=True)
            return None
        if recoverable_task_id != task_id:
            return None

        if task.status.state in TERMINAL_TASK_STATES:
            task.status.CopyFrom(TaskStatus(state=TaskState.Name(TaskState.TASK_STATE_INPUT_REQUIRED)))
            task.status.timestamp.GetCurrentTime()
        if self.task_store.can_continue_local_input_required_task(context_id=context_id, task_id=task_id):
            return None
        can_continue_live = getattr(getattr(self, "agent_executor", None), "can_continue_live_pipeline_input", None)
        if callable(can_continue_live) and can_continue_live(context_id=context_id, task_id=task_id):
            return None
        wait = getattr(getattr(self, "agent_executor", None), "wait_until_recoverable_pipeline_input", None)
        if callable(wait):
            await wait(context_id=context_id, task_id=task_id)
        admission = await self.task_store.reconcile_recoverable_input_required_task(task, context_record, context)
        if admission is None:
            raise InvalidParamsError("Pipeline continuation is already being recovered; retry the same request.")
        return admission

    async def _wait_for_active_message_events(self, active_task) -> None:
        event_queue_agent = getattr(active_task, "_event_queue_agent", None)
        if event_queue_agent is not None:
            join_incoming = getattr(event_queue_agent, "test_only_join_incoming_queue", None)
            if callable(join_incoming):
                await join_incoming()
            agent_queue = getattr(event_queue_agent, "queue", None)
            join_agent_queue = getattr(agent_queue, "join", None)
            if callable(join_agent_queue):
                await join_agent_queue()

        event_queue_subscribers = getattr(active_task, "_event_queue_subscribers", None)
        join_subscribers = getattr(event_queue_subscribers, "test_only_join_incoming_queue", None)
        if callable(join_subscribers):
            await join_subscribers()

    async def _cleanup_active_message_producer(self, producer_task: asyncio.Task, task_id: str) -> None:
        try:
            await producer_task
        except asyncio.CancelledError:
            return
        except Exception as exc:
            logger.error(
                "Active task message producer task_id=%s failed: %s",
                sanitize_strict_text(task_id),
                sanitize_strict_text(str(exc)),
            )

    async def on_cancel_task(self, params: CancelTaskRequest, context) -> Task | None:
        self._validate_extensions(context)
        task = await self.task_store.get(params.id, context)
        if task is None:
            raise TaskNotFoundError(f"Task {params.id} not found")
        if isinstance(self.task_store, A2ATaskStore):
            publication_in_progress = getattr(self._backup_service, "publication_in_progress", None)
            if callable(publication_in_progress):
                try:
                    context_record = await self.task_store.get_context_record(task.context_id)
                except ValueError:
                    context_record = None
                if context_record is not None and publication_in_progress(
                    context_record.cwd,
                    context_record.session_id,
                ):
                    raise SessionBackupPublishing("Session backup is publishing.")
        if isinstance(self.task_store, A2ATaskStore) and not await self.task_store.is_task_active(params.id):
            durable_cancel = await self._claim_inactive_durable_permission_cancel(task)
            if durable_cancel == "lost":
                return await self._reconcile_inactive_pipeline_input_required_task(task, context)
            if durable_cancel == "normal":
                canceled = await self._cancel_inactive_normal_input_required_task(task, context)
                if canceled is not None:
                    return canceled
                raise TaskNotCancelableError
            canceled_task = await self._cancel_inactive_pipeline_waiting_input_task(task, context)
            if canceled_task is not None:
                return canceled_task
            canceled_task = await self._cancel_inactive_normal_input_required_task(task, context)
            if canceled_task is not None:
                return canceled_task
            raise TaskNotCancelableError
        return await super().on_cancel_task(params, context)

    async def _claim_inactive_durable_permission_cancel(self, task: Task) -> str | None:
        """Let the checkpoint lock decide a restart-time answer/cancel race."""

        if not isinstance(self.task_store, A2ATaskStore) or not _task_is_input_required(task):
            return None
        try:
            context_record = await self.task_store.get_context_record(task.context_id)
            store = PermissionWaitCheckpointStore(context_record.cwd, context_record.session_id)
            record = next(
                (
                    value
                    for value in store.list_active(include_canceled=True)
                    if value.get("taskId") == task.id and value.get("contextId") == task.context_id
                ),
                None,
            )
        except Exception:
            logger.debug("Failed to inspect durable permission wait during cancellation", exc_info=True)
            return None
        if record is None:
            return None
        boundary_id = str(record.get("boundaryId") or "")
        try:
            canceled = await asyncio.to_thread(store.cancel, boundary_id)
        except ValueError:
            # The same checkpoint file lock serializes this with a permission
            # decision. A claimed decision wins and cancellation must not
            # terminalize the task underneath its recovery.
            try:
                current = await asyncio.to_thread(store.load, boundary_id)
            except ValueError:
                current = None
            if isinstance(current, dict) and current.get("phase") == "CANCELED":
                canceled = current
            else:
                return "lost"
        return "normal" if canceled.get("permissionClass") == "normal" else "pipeline"

    async def _cancel_inactive_pipeline_waiting_input_task(self, task: Task, context) -> Task | None:
        if not isinstance(self.task_store, A2ATaskStore) or not _task_is_input_required(task):
            return None
        try:
            context_record = await self.task_store.get_context_record(task.context_id)
        except Exception:
            return None
        try:
            task_record = await self.task_store.get_task_record(task.id)
        except Exception:
            task_record = None
        cancel_result = await asyncio.to_thread(
            cancel_waiting_input_task_from_sidecar,
            cwd=context_record.cwd,
            session_id=context_record.session_id,
            context_id=task.context_id,
            task_id=task.id,
            reason=_("Task canceled while waiting for input."),
            backup_service=self._backup_service,
            task_store=self.task_store,
            task_record=task_record,
            context_record=context_record,
            metrics=self._metrics,
        )
        if cancel_result in {
            _CANCEL_WAITING_INPUT_BACKUP_BLOCKED,
            WaitingInputCancelResult.BACKUP_BLOCKED_PERSIST_FAILED,
        }:
            return await self._reconcile_inactive_pipeline_input_required_task(task, context)
        if cancel_result == WaitingInputCancelResult.PERSIST_FAILED:
            return None
        if cancel_result == WaitingInputCancelResult.NOT_OWNER:
            terminal_state = terminal_task_state_from_sidecar(
                cwd=context_record.cwd,
                session_id=context_record.session_id,
                context_id=task.context_id,
                task_id=task.id,
            )
            if terminal_state is None:
                return None
            return await self._reconcile_inactive_terminal_task(task, context, terminal_state)

        if cancel_result != WaitingInputCancelResult.CANCELED:
            return None
        return await self._reconcile_inactive_terminal_task(task, context, "canceled")

    async def _has_normal_permission_boundary(self, task: Task) -> bool:
        if not isinstance(self.task_store, A2ATaskStore):
            return False
        try:
            context_record = await self.task_store.get_context_record(task.context_id)
        except Exception:
            return False
        store = PermissionWaitCheckpointStore(context_record.cwd, context_record.session_id)
        records = await asyncio.to_thread(store.list_active, include_canceled=True)
        return any(
            record.get("taskId") == task.id
            and record.get("contextId") == task.context_id
            and record.get("permissionClass") == "normal"
            for record in records
        )

    async def _cancel_inactive_normal_input_required_task(self, task: Task, context) -> Task | None:
        if not isinstance(self.task_store, A2ATaskStore):
            return None
        if not _task_is_cancelable_normal_input_required(task) and not await self._has_normal_permission_boundary(task):
            return None
        try:
            context_record = await self.task_store.get_context_record(task.context_id)
        except Exception:
            return None
        try:
            waiting_task_id = await asyncio.to_thread(
                waiting_input_task_id_from_sidecar,
                cwd=context_record.cwd,
                session_id=context_record.session_id,
                context_id=task.context_id,
            )
        except Exception:
            logger.debug("Failed to inspect A2A pipeline waiting-input sidecar", exc_info=True)
            return None
        if waiting_task_id is not None:
            return None
        committed = await self.task_store.cancel_inactive_input_required_task(
            task_id=task.id,
            context_id=task.context_id,
        )
        if not committed:
            return None
        canceled = await self._reconcile_inactive_terminal_task(
            task,
            context,
            "canceled",
        )
        await self.task_store.discard_context_runtime(task.context_id)
        return canceled

    async def _reconcile_inactive_pipeline_input_required_task(self, task: Task, context) -> Task:
        task.status.CopyFrom(TaskStatus(state=TaskState.Name(TaskState.TASK_STATE_INPUT_REQUIRED)))
        task.status.timestamp.GetCurrentTime()
        await self.task_store.save(task, context)
        return task

    async def _reconcile_inactive_terminal_task(self, task: Task, context, terminal_state: str) -> Task:
        proto_state = {
            "completed": TaskState.TASK_STATE_COMPLETED,
            "failed": TaskState.TASK_STATE_FAILED,
            "canceled": TaskState.TASK_STATE_CANCELED,
        }.get(terminal_state, TaskState.TASK_STATE_CANCELED)
        message_text = {
            TaskState.TASK_STATE_COMPLETED: _("Task completed."),
            TaskState.TASK_STATE_FAILED: _("Task failed."),
            TaskState.TASK_STATE_CANCELED: _("Task canceled."),
        }[proto_state]
        task.status.CopyFrom(
            TaskStatus(
                state=TaskState.Name(proto_state),
                message=Message(
                    message_id=f"{task.id}-{proto_state}",
                    task_id=task.id,
                    context_id=task.context_id,
                    role=Role.ROLE_AGENT,
                    parts=[make_text_part(message_text)],
                ),
            )
        )
        task.status.timestamp.GetCurrentTime()
        await self.task_store.save(task, context)
        if self._push_sender is not None:
            try:
                await self._push_sender.send_notification(
                    task.id,
                    TaskStatusUpdateEvent(task_id=task.id, context_id=task.context_id, status=task.status),
                )
            except Exception as exc:
                logger.warning(
                    "Failed to enqueue A2A push notification for terminal task %s: %s",
                    task.id,
                    sanitize_strict_text(str(exc))[:500],
                )
        return task

    async def on_subscribe_to_task(self, params: SubscribeToTaskRequest, context):
        self._validate_extensions(context)
        task = await self.task_store.get(params.id, context)
        if task is None:
            raise TaskNotFoundError(f"Task {params.id} not found")
        delivery = A2AEventDeliveryFilter(task_event_filter_set(task))
        if isinstance(self.task_store, A2ATaskStore) and not await self.task_store.is_task_active(params.id):
            raise TaskNotFoundError(f"Task {params.id} is not active")
        active_task_registry = getattr(self, "_active_task_registry", None)
        active_task = await active_task_registry.get(params.id) if active_task_registry is not None else None
        terminal_state_seen = False
        interrupted = False
        async for event in super().on_subscribe_to_task(params, context):
            event_state = _task_event_state(event)
            terminal_state_seen = terminal_state_seen or event_state in TERMINAL_TASK_STATES
            projected = delivery.project(event)
            if projected is not None:
                yield projected
            if terminal_state_seen:
                break
            if event_state in INTERRUPTED_TASK_STATES:
                interrupted = True
                break
        if not interrupted and not terminal_state_seen:
            # a2a-sdk 1.1 can close its subscriber queue after the producer finishes but
            # before the consumer publishes the last update. Recover the persisted terminal
            # snapshot so subscribers do not observe a silent, non-terminal stream ending.
            if active_task is not None:
                await active_task._is_finished.wait()
            final_task = await self.task_store.get(params.id, context)
            if final_task is not None and final_task.status.state in TERMINAL_TASK_STATES:
                projected = delivery.project(final_task)
                if projected is not None:
                    yield projected
        # Settle any natural completion the delivered executor turn registered. Draining
        # the accepted request first ensures the executor turn's finally has registered
        # its natural-completion generation, so the finalize claims and settles the
        # release synchronously before this subscriber stream closes instead of leaving
        # the controller pinned until a later GET retry. No-op unless this delivering
        # request carried a natural-completion generation.
        if active_task is not None:
            try:
                await active_task.wait_for_accepted_requests()
            except InvalidParamsError:
                pass
        await self._finalize_natural_execution_boundary(
            task_id=params.id,
            context_id=task.context_id,
            context=context,
        )

    async def on_create_task_push_notification_config(
        self, params: TaskPushNotificationConfig, context
    ) -> TaskPushNotificationConfig:
        self._validate_extensions(context)
        try:
            validate_push_callback_url(params.url)
        except InvalidPushNotificationConfigError as exc:
            raise InvalidParamsError(str(exc)) from exc
        return await super().on_create_task_push_notification_config(params, context)

    async def on_get_task_push_notification_config(self, params: GetTaskPushNotificationConfigRequest, context):
        self._validate_extensions(context)
        return await super().on_get_task_push_notification_config(params, context)

    async def on_list_task_push_notification_configs(
        self, params: ListTaskPushNotificationConfigsRequest, context
    ) -> ListTaskPushNotificationConfigsResponse:
        self._validate_extensions(context)
        task = await self.task_store.get(params.task_id, context)
        if task is None:
            raise TaskNotFoundError(f"Task {params.task_id} not found")
        if self._push_config_store is None:
            return await super().on_list_task_push_notification_configs(params, context)
        configs = await self._push_config_store.get_info(params.task_id, context)
        configs.sort(key=lambda config: config.id)
        start_idx = 0
        if params.page_token:
            start_config_id = decode_page_token(params.page_token)
            for idx, config in enumerate(configs):
                if config.id == start_config_id:
                    start_idx = idx
                    break
            else:
                raise InvalidParamsError(f"Invalid page token: {params.page_token}")
        page_size = params.page_size or DEFAULT_LIST_TASKS_PAGE_SIZE
        end_idx = start_idx + page_size
        next_page_token = encode_page_token(configs[end_idx].id) if end_idx < len(configs) else None
        return ListTaskPushNotificationConfigsResponse(
            configs=configs[start_idx:end_idx],
            next_page_token=next_page_token or "",
        )

    async def on_delete_task_push_notification_config(
        self, params: DeleteTaskPushNotificationConfigRequest, context
    ) -> None:
        self._validate_extensions(context)
        await super().on_delete_task_push_notification_config(params, context)

    async def _prepare_message_request(self, params: SendMessageRequest) -> None:
        store = getattr(self, "task_store", None)
        persistence = store._persistence if isinstance(store, A2ATaskStore) else None
        context_id = getattr(params.message, "context_id", None)
        prefetch = None
        if (
            a2a_extreme_performance_enabled()
            and resolve_request_run_mode(params.message) is RunMode.PIPELINE
            and persistence is not None
            and context_id
            and isinstance(store, A2ATaskStore)
            and context_id not in store._contexts
        ):
            # Submit immediately: create_task(to_thread(...)) would not run until
            # synchronous workspace validation has already finished.
            from contextvars import copy_context

            try:
                prefetch = asyncio.get_running_loop().run_in_executor(
                    None, copy_context().run, persistence.prefetch_context, context_id
                )
            except RuntimeError:
                pass
        try:
            self._validate_pipeline_message_request(params)
        finally:
            if prefetch is not None:
                try:
                    await await_fenced(prefetch)
                except Exception:
                    pass

    def _validate_pipeline_message_request(self, params: SendMessageRequest) -> None:
        if resolve_request_run_mode(params.message) != RunMode.PIPELINE:
            return
        executor = getattr(self, "agent_executor", None)
        if isinstance(executor, IacCodeA2AExecutor):
            executor.validate_pipeline_message_request(params.message)

    def _validate_extensions(self, context) -> None:
        requested = set(getattr(context, "requested_extensions", set()) or set())
        required = sorted(extension.uri for extension in self._agent_card.capabilities.extensions if extension.required)
        missing = [uri for uri in required if uri not in requested]
        if missing:
            raise ExtensionSupportRequiredError(f"Required A2A extensions were not requested: {', '.join(missing)}")


async def _iterate_with_pipeline_transport_tracking(
    events,
    *,
    task_id: str | None = None,
    context_id: str | None = None,
) -> AsyncGenerator[Any, None]:
    iterator = events.__aiter__()
    delivery_tracker = create_pipeline_transport_delivery_tracker()
    route = (
        bind_pipeline_transport_delivery_route(delivery_tracker, task_id=task_id, context_id=context_id)
        if task_id and context_id
        else nullcontext()
    )
    with route:
        try:
            while True:
                with bind_pipeline_transport_delivery_tracker(delivery_tracker):
                    try:
                        event = await anext(iterator)
                    except StopAsyncIteration:
                        return
                yield event
        finally:
            close_pipeline_transport_delivery_tracker(delivery_tracker)
            close = getattr(iterator, "aclose", None)
            if callable(close):
                await close()


def _task_is_input_required(task: Task) -> bool:
    try:
        return TaskState.Name(task.status.state) == TaskState.Name(TaskState.TASK_STATE_INPUT_REQUIRED)
    except Exception:
        return str(task.status.state) in {"TASK_STATE_INPUT_REQUIRED", "input-required"}


def _task_is_cancelable_normal_input_required(task: Task) -> bool:
    if not _task_is_input_required(task):
        return False
    message = getattr(getattr(task, "status", None), "message", None)
    parts = getattr(message, "parts", None) or []
    retryable_messages = {
        _("A temporary error occurred. Please retry."),
        _("Authentication required. Configure credentials and retry."),
    }
    for part in parts:
        text = getattr(part, "text", None)
        if isinstance(text, str) and text in retryable_messages:
            return True
    return False


def _task_event_state(event: Any) -> int | None:
    status = getattr(event, "status", None)
    state = getattr(status, "state", None)
    return state if isinstance(state, int) else None


def _create_dispatch_app(handler: DefaultRequestHandler) -> Starlette:
    install_jsonrpc_error_data_passthrough()
    jsonrpc_endpoint = create_jsonrpc_routes(handler, rpc_url="/", enable_v0_3_compat=True)[0].endpoint
    install_v03_jsonrpc_error_data_passthrough(jsonrpc_endpoint)

    async def handle_jsonrpc(request):
        await normalize_v03_jsonrpc_version(request)
        return await jsonrpc_endpoint(request)

    return Starlette(routes=[Route("/", handle_jsonrpc, methods=["POST"])])


class A2AJsonRpcDispatcher:
    def __init__(self, components: A2ARuntimeComponents) -> None:
        self._components = components
        self._http_client = httpx.AsyncClient(
            transport=_StreamingASGITransport(self._components.app),
            base_url="http://transport.local",
        )

    async def dispatch(self, payload: dict[str, Any]) -> dict[str, Any]:
        response = await self._http_client.post("/", json=payload, headers={"A2A-Version": "1.0"})
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, dict):
            raise ValueError("A2A dispatcher response must be a JSON object")
        roots = await resolve_a2a_public_path_roots_for_data(
            getattr(self._components, "task_store", None),
            response_data=data,
            request_data=payload,
        )
        return project_a2a_data(data, public_path_roots=roots)

    async def dispatch_stream(self, payload: dict[str, Any]) -> AsyncIterator[dict[str, Any]]:
        async with self._http_client.stream("POST", "/", json=payload, headers={"A2A-Version": "1.0"}) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if line.startswith("data:"):
                    data = json.loads(line.removeprefix("data:").strip())
                    roots = await resolve_a2a_public_path_roots_for_data(
                        getattr(self._components, "task_store", None),
                        response_data=data,
                        request_data=payload,
                    )
                    yield project_a2a_data(data, public_path_roots=roots)

    async def aclose(self) -> None:
        await self._http_client.aclose()
