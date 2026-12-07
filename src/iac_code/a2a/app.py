from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import hmac
import json
import logging
import math
import os
import signal
import uuid
from contextlib import asynccontextmanager, suppress
from email.utils import formatdate
from pathlib import Path
from time import time
from typing import Any, AsyncIterator, Awaitable, Callable, cast

from a2a.auth.user import User
from a2a.server.context import ServerCallContext
from a2a.server.routes import create_jsonrpc_routes, create_rest_routes
from a2a.types import CancelTaskRequest, TaskState
from a2a.utils.constants import AGENT_CARD_WELL_KNOWN_PATH
from google.protobuf.json_format import MessageToDict
from starlette.applications import Starlette
from starlette.authentication import AuthCredentials, SimpleUser
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import BaseRoute, Route

from iac_code import __version__
from iac_code.a2a.agent_card import agent_card_to_client_dict
from iac_code.a2a.execution_control import ExecutionControlConflictError, ExecutionControlNotFoundError
from iac_code.a2a.jsonrpc_passthrough import (
    install_jsonrpc_error_data_passthrough,
    install_v03_jsonrpc_error_data_passthrough,
)
from iac_code.a2a.projection import (
    project_a2a_data,
    project_a2a_text,
    resolve_a2a_public_path_roots,
    resolve_a2a_public_path_roots_for_data,
)
from iac_code.a2a.request_timing import FirstTokenTimingMiddleware, observe_request_data
from iac_code.a2a.types import validate_protocol_id
from iac_code.i18n import _
from iac_code.pipeline.config import get_run_mode
from iac_code.services.configuration_readiness import configuration_readiness
from iac_code.services.first_token_timing import mark_timing, timing_phase
from iac_code.services.session_backup import (
    SESSION_BACKUP_NOT_READY_CODE,
    SessionBackupError,
    SessionBackupNotReadyError,
    SessionBackupPublishing,
)
from iac_code.services.session_storage import SessionStorage

logger = logging.getLogger(__name__)
_V03_JSONRPC_METHODS = frozenset(
    {
        "message/send",
        "message/stream",
        "tasks/get",
        "tasks/cancel",
        "tasks/pushNotificationConfig/set",
        "tasks/pushNotificationConfig/get",
        "tasks/pushNotificationConfig/list",
        "tasks/pushNotificationConfig/delete",
        "tasks/resubscribe",
        "agent/getAuthenticatedExtendedCard",
    }
)
_MAX_AFTER_SEQUENCE_DIGITS = 20


class _PrincipalUser(User):
    def __init__(self, principal: str) -> None:
        self._principal = principal

    @property
    def is_authenticated(self) -> bool:
        return True

    @property
    def user_name(self) -> str:
        return self._principal


class _A2AIdleShutdownController:
    def __init__(self, timeout_seconds: float, callback: Callable[[], None]) -> None:
        self._timeout_seconds = timeout_seconds
        self._callback = callback
        self._inflight_requests = 0
        self._last_activity = 0.0

    def touch(self) -> None:
        self._last_activity = asyncio.get_running_loop().time()

    def request_started(self) -> None:
        self._inflight_requests += 1
        self.touch()

    def request_finished(self) -> None:
        self._inflight_requests = max(0, self._inflight_requests - 1)
        self.touch()

    async def monitor(self, task_store: Any) -> None:
        interval = min(1.0, max(0.05, self._timeout_seconds / 10))
        while True:
            await asyncio.sleep(interval)
            if self._inflight_requests:
                continue
            now = asyncio.get_running_loop().time()
            if now - self._last_activity < self._timeout_seconds:
                continue
            if await task_store.has_active_work():
                self._last_activity = asyncio.get_running_loop().time()
                continue
            if self._inflight_requests:
                continue
            self._callback()
            return


class _A2AIdleActivityMiddleware:
    def __init__(self, app: Any, *, controller: _A2AIdleShutdownController) -> None:
        self._app = app
        self._controller = controller

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope["type"] != "http":
            await self._app(scope, receive, send)
            return
        self._controller.request_started()
        try:
            await self._app(scope, receive, send)
        finally:
            self._controller.request_finished()


def resolve_token(cli_token: str | None) -> str | None:
    return cli_token or os.environ.get("IACCODE_A2A_HTTP_TOKEN")


def resolve_basic_credentials(cli_username: str | None, cli_password: str | None) -> tuple[str, str] | None:
    username = cli_username or os.environ.get("IACCODE_A2A_BASIC_USERNAME")
    password = cli_password or os.environ.get("IACCODE_A2A_BASIC_PASSWORD")
    if username and password:
        return username, password
    return None


def resolve_api_key(cli_api_key: str | None) -> str | None:
    return cli_api_key or os.environ.get("IACCODE_A2A_API_KEY")


def resolve_api_key_header(cli_api_key_header: str | None) -> str:
    return cli_api_key_header or os.environ.get("IACCODE_A2A_API_KEY_HEADER") or "X-API-Key"


class A2AAuthMiddleware(BaseHTTPMiddleware):
    def __init__(
        self,
        app,
        *,
        token: str | None,
        basic_username: str | None,
        basic_password: str | None,
        api_key: str | None,
        api_key_header: str,
    ) -> None:
        super().__init__(app)
        self._token = token
        self._basic_username = basic_username
        self._basic_password = basic_password
        self._api_key = api_key
        self._api_key_header = api_key_header

    @property
    def _auth_enabled(self) -> bool:
        return bool(self._token or (self._basic_username and self._basic_password) or self._api_key)

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        principal = self._authorized_principal(request)
        if self._auth_enabled and principal is None:
            return JSONResponse({"error": "Unauthorized"}, status_code=401)
        if principal is not None:
            request.scope["auth"] = AuthCredentials([principal.partition(":")[0]])
            request.scope["user"] = SimpleUser(principal)
        return await call_next(request)

    def _authorized_principal(self, request: Request) -> str | None:
        auth = request.headers.get("authorization", "")
        if self._token and auth.startswith("Bearer ") and hmac.compare_digest(auth[7:], self._token):
            return "bearer"
        if self._basic_username and self._basic_password and self._valid_basic_auth(auth):
            return f"basic:{self._basic_username}"
        api_key = request.headers.get(self._api_key_header)
        if self._api_key and api_key and hmac.compare_digest(api_key, self._api_key):
            return f"api-key:{self._api_key_header}"
        if not self._auth_enabled:
            return None
        return None

    def _valid_basic_auth(self, auth: str) -> bool:
        if not auth.startswith("Basic "):
            return False
        try:
            decoded = base64.b64decode(auth[6:], validate=True).decode("utf-8")
        except (binascii.Error, UnicodeDecodeError):
            return False
        username, separator, password = decoded.partition(":")
        if not separator:
            return False
        if not username or not password:
            return False
        return hmac.compare_digest(username, self._basic_username or "") and hmac.compare_digest(
            password, self._basic_password or ""
        )


class A2AProjectionMiddleware(BaseHTTPMiddleware):
    """Apply the current A2A delivery policy at the HTTP wire boundary."""

    def __init__(self, app: Any, *, task_store: Any) -> None:
        super().__init__(app)
        self._task_store = task_store

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        mark_timing("request_admitted", once=True)
        request_data = await _a2a_request_data(request)
        response = await call_next(request)
        request_data = _with_a2a_path_parameters(request, request_data)
        if request.url.path in {"/health", "/iac-code/readiness", AGENT_CARD_WELL_KNOWN_PATH}:
            return response

        content_type = response.headers.get("content-type", "").lower()
        streaming_response = cast(Any, response)
        if content_type.startswith("text/event-stream"):
            streaming_response.body_iterator = self._project_sse(
                streaming_response.body_iterator,
                request_data=request_data,
            )
            return response
        if "json" not in content_type:
            return response

        body = b"".join([_response_chunk_bytes(chunk) async for chunk in streaming_response.body_iterator])
        try:
            data = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            return Response(
                body,
                status_code=response.status_code,
                headers=_response_headers_without_length(response),
                background=response.background,
            )
        roots = await self._resolve_roots(data, request_data)
        projected = project_a2a_data(data, public_path_roots=roots)
        return Response(
            json.dumps(projected, ensure_ascii=False, separators=(",", ":")).encode("utf-8"),
            status_code=response.status_code,
            headers=_response_headers_without_length(response),
            background=response.background,
        )

    async def _project_sse(self, body_iterator: Any, *, request_data: Any) -> AsyncIterator[bytes]:
        pending = b""
        async for chunk in body_iterator:
            pending += _response_chunk_bytes(chunk)
            while True:
                frame, separator, pending = _take_sse_frame(pending)
                if separator is None:
                    pending = frame
                    break
                yield await self._project_sse_frame(frame, request_data=request_data) + separator
        if pending:
            yield await self._project_sse_frame(pending, request_data=request_data)

    async def _project_sse_frame(self, frame: bytes, *, request_data: Any) -> bytes:
        output: list[bytes] = []
        for line in frame.splitlines(keepends=True):
            stripped = line.lstrip()
            if not stripped.startswith(b"data:"):
                output.append(line)
                continue
            prefix_length = len(line) - len(stripped)
            payload_with_ending = stripped.removeprefix(b"data:")
            ending = b""
            if payload_with_ending.endswith(b"\r\n"):
                payload_with_ending, ending = payload_with_ending[:-2], b"\r\n"
            elif payload_with_ending.endswith(b"\n"):
                payload_with_ending, ending = payload_with_ending[:-1], b"\n"
            try:
                data = json.loads(payload_with_ending.strip())
            except (UnicodeDecodeError, json.JSONDecodeError):
                output.append(line)
                continue
            roots = await self._resolve_roots(data, request_data)
            projected = project_a2a_data(data, public_path_roots=roots)
            encoded = json.dumps(projected, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            output.append(line[:prefix_length] + b"data: " + encoded + ending)
        return b"".join(output)

    async def _resolve_roots(self, response_data: Any, request_data: Any) -> list[dict[str, str]]:
        return await resolve_a2a_public_path_roots_for_data(
            self._task_store,
            response_data=response_data,
            request_data=request_data,
        )


async def _a2a_request_data(request: Request) -> Any:
    data: dict[str, Any] = dict(request.query_params)
    if request.method in {"POST", "PUT", "PATCH"}:
        try:
            with timing_phase("request_parse"):
                body = await request.json()
        except Exception:
            body = None
        if isinstance(body, dict):
            data.update(body)
        elif body is not None:
            data["body"] = body
    observe_request_data(data)
    return data


def _with_a2a_path_parameters(request: Request, request_data: Any) -> dict[str, Any]:
    """Add REST route identity after routing has populated ``path_params``."""

    data = dict(request_data) if isinstance(request_data, dict) else {"body": request_data}
    path_params = request.scope.get("path_params")
    if not isinstance(path_params, dict):
        return data
    task_id = path_params.get("id")
    if isinstance(task_id, str) and task_id and "/tasks/" in request.url.path:
        data.setdefault("taskId", task_id)
    context_id = path_params.get("context_id") or path_params.get("contextId")
    if isinstance(context_id, str) and context_id:
        data.setdefault("contextId", context_id)
    return data


def _response_chunk_bytes(chunk: Any) -> bytes:
    if isinstance(chunk, bytes):
        return chunk
    if isinstance(chunk, memoryview):
        return chunk.tobytes()
    return str(chunk).encode("utf-8")


def _response_headers_without_length(response: Response) -> dict[str, str]:
    return {key: value for key, value in response.headers.items() if key.lower() != "content-length"}


def _take_sse_frame(data: bytes) -> tuple[bytes, bytes | None, bytes]:
    candidates = [(index, separator) for separator in (b"\r\n\r\n", b"\n\n") if (index := data.find(separator)) >= 0]
    if not candidates:
        return data, None, b""
    index, separator = min(candidates, key=lambda item: item[0])
    return data[:index], separator, data[index + len(separator) :]


async def health(request: Request) -> JSONResponse:
    return JSONResponse({"status": "healthy", "version": __version__, "mode": get_run_mode().value})


async def normalize_v03_jsonrpc_version(request: Request) -> None:
    try:
        body = await request.json()
    except Exception:
        return
    if not isinstance(body, dict) or body.get("method") not in _V03_JSONRPC_METHODS:
        return

    headers = [(name, value) for name, value in request.scope["headers"] if name.lower() != b"a2a-version"]
    headers.append((b"a2a-version", b"0.3"))
    request.scope["headers"] = headers
    if hasattr(request, "_headers"):
        delattr(request, "_headers")


def create_app(
    *,
    host: str,
    port: int,
    token: str | None,
    model: str,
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
    idle_shutdown_seconds: float = 0,
    idle_shutdown_callback: Callable[[], None] | None = None,
) -> Starlette:
    from iac_code.a2a.transports.dispatcher import create_runtime_components

    components = create_runtime_components(
        model=model,
        host=host,
        port=port,
        token=token,
        basic_username=basic_username,
        basic_password=basic_password,
        api_key=api_key,
        api_key_header=api_key_header,
        persistence_dir=persistence_dir,
        artifact_dir=artifact_dir,
        signing_secret=signing_secret,
        signing_key_id=signing_key_id,
        push_notifications=push_notifications,
        push_queue=push_queue,
        push_redis_url=push_redis_url,
        push_stream=push_stream,
        push_retry_key=push_retry_key,
        push_dead_stream=push_dead_stream,
        push_consumer_group=push_consumer_group,
        push_consumer_name=push_consumer_name,
        push_lease_timeout_ms=push_lease_timeout_ms,
        supported_interfaces=supported_interfaces,
        agent_extensions=agent_extensions,
        auto_approve_permissions=auto_approve_permissions,
        permission_wait=permission_wait,
        thinking_exposure=thinking_exposure,
    )
    from iac_code.a2a.pipeline_recovery import A2APipelineRecoveryService, client_pipeline_state

    idle_controller: _A2AIdleShutdownController | None = None
    if idle_shutdown_seconds > 0:
        idle_controller = _A2AIdleShutdownController(
            idle_shutdown_seconds,
            idle_shutdown_callback or (lambda: os.kill(os.getpid(), signal.SIGTERM)),
        )

    @asynccontextmanager
    async def lifespan(app: Starlette):
        push_worker_task: asyncio.Task[None] | None = None
        idle_shutdown_task: asyncio.Task[None] | None = None
        await components.start_background_services()
        try:
            await components.task_store.start_cleanup_loop()
            if components.push_worker is not None:
                push_worker_task = asyncio.create_task(components.push_worker.serve_forever())
            if idle_controller is not None:
                idle_controller.touch()
                idle_shutdown_task = asyncio.create_task(idle_controller.monitor(components.task_store))
            yield
        finally:
            if idle_shutdown_task is not None:
                idle_shutdown_task.cancel()
                with suppress(asyncio.CancelledError):
                    await idle_shutdown_task
            if push_worker_task is not None:
                push_worker_task.cancel()
                with suppress(asyncio.CancelledError):
                    await push_worker_task
            await components.aclose()

    card_data = agent_card_to_client_dict(components.card)
    card_etag = _agent_card_etag(card_data)
    card_last_modified = formatdate(time(), usegmt=True)
    card_cache_headers = {
        "Cache-Control": "public, max-age=60",
        "ETag": card_etag,
        "Last-Modified": card_last_modified,
    }

    async def get_agent_card(request: Request) -> Response:
        if request.headers.get("if-none-match") == card_etag:
            return Response(status_code=304, headers=card_cache_headers)
        return JSONResponse(card_data, headers=card_cache_headers)

    async def get_readiness(request: Request) -> JSONResponse:
        return JSONResponse(configuration_readiness(model=model))

    async def receive_wiki_keywords(request: Request) -> JSONResponse:
        from iac_code.services.wiki_keyword_handoff import offer_keywords

        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 8192:
                return JSONResponse({"accepted": False}, status_code=413)
        try:
            payload = json.loads(body)
        except (ValueError, UnicodeDecodeError):
            return JSONResponse({"accepted": False}, status_code=400)
        return JSONResponse({"accepted": offer_keywords(payload)})

    async def ensure_session_restored(request: Request) -> JSONResponse:
        try:
            payload = await request.json()
        except Exception:
            return JSONResponse({"error": "Invalid session restore request."}, status_code=400)
        if not isinstance(payload, dict):
            return JSONResponse({"error": "Invalid session restore request."}, status_code=400)
        observe_request_data(payload)
        raw_cwd = payload.get("cwd")
        raw_session_id = payload.get("sessionId")
        raw_task_id = payload.get("taskId")
        if (
            not isinstance(raw_cwd, str)
            or not raw_cwd
            or not isinstance(raw_session_id, str)
            or (raw_task_id is not None and not isinstance(raw_task_id, str))
        ):
            return JSONResponse({"error": "Invalid session restore request."}, status_code=400)

        executor = getattr(components.handler, "agent_executor", None)
        resolve_cwd = getattr(executor, "_resolve_cwd", None)
        ensure_restored = getattr(executor, "ensure_session_restored", None)
        if not callable(resolve_cwd) or not callable(ensure_restored):
            return JSONResponse({"error": "Session restore is unavailable."}, status_code=503)
        try:
            session_id = validate_protocol_id(raw_session_id)
            task_id = validate_protocol_id(raw_task_id) if raw_task_id is not None else None
            cwd = resolve_cwd({"iac_code": {"cwd": raw_cwd}})
            result = await ensure_restored(cwd=cwd, session_id=session_id, task_id=task_id)
            exists = SessionStorage().exists(cwd, session_id)
        except ValueError:
            return JSONResponse({"error": "Invalid session restore request."}, status_code=400)
        except SessionBackupNotReadyError as exc:
            return JSONResponse(
                {
                    "error": {
                        "code": SESSION_BACKUP_NOT_READY_CODE,
                        "message": str(exc),
                        "retryable": True,
                    }
                },
                status_code=409,
            )
        except SessionBackupError as exc:
            logger.warning("A2A session restore failed error_type=%s", type(exc).__name__)
            return JSONResponse({"error": "Unable to restore the A2A session."}, status_code=503)
        except Exception as exc:
            logger.warning("A2A session restore failed error_type=%s", type(exc).__name__)
            return JSONResponse({"error": "Unable to restore the A2A session."}, status_code=503)

        if not exists:
            return JSONResponse({"status": "not_found"}, status_code=404)
        status = "restored" if getattr(result, "action", None) == "restored" else "current"
        return JSONResponse({"status": status})

    recovery_service = A2APipelineRecoveryService(task_store=components.task_store)

    async def recovery_path_roots(*, context_id: str | None, task_id: str | None) -> list[dict[str, str]]:
        return await resolve_a2a_public_path_roots(
            components.task_store,
            task_id=task_id,
            context_id=context_id,
        )

    async def get_pipeline_state(request: Request) -> JSONResponse:
        context_id = request.query_params.get("contextId") or None
        task_id = request.query_params.get("taskId") or None
        if not context_id and not task_id:
            return JSONResponse({"error": _("contextId or taskId is required")}, status_code=400)

        after_sequence, parse_error = _parse_after_sequence(request.query_params.get("afterSequence"))
        if parse_error is not None:
            return JSONResponse({"error": parse_error}, status_code=400)
        lean = _parse_lean(request.query_params.get("lean"))
        include_snapshot = _parse_include_snapshot(request.query_params.get("includeSnapshot"))
        if not include_snapshot and after_sequence is None:
            return JSONResponse({"error": _("afterSequence must be a non-negative integer")}, status_code=400)

        call_context = _call_context_from_request(request)
        try:
            state = await recovery_service.get_state(
                context_id=context_id,
                task_id=task_id,
                after_sequence=after_sequence,
                call_context=call_context,
            )
        except ValueError as exc:
            roots = await recovery_path_roots(
                context_id=context_id,
                task_id=task_id,
            )
            return JSONResponse(
                {"error": project_a2a_text(str(exc), public_path_roots=roots)},
                status_code=404,
            )
        roots = await recovery_path_roots(
            context_id=context_id,
            task_id=task_id,
        )
        # 先裁掉不发给客户端的字段，再投影：既少发一大半字节，也少一大半要脱敏的字符串
        return JSONResponse(
            project_a2a_data(
                client_pipeline_state(
                    state,
                    lean=lean,
                    include_snapshot=include_snapshot,
                    after_sequence=after_sequence,
                ),
                public_path_roots=roots,
            )
        )

    def execution_owner(request: Request) -> str:
        return components.task_store.owner_for_context(_call_context_from_request(request))

    async def execution_control_from_request(request: Request, context_id: str):
        service = components.execution_control_service
        if service is None:
            raise ExecutionControlNotFoundError("Execution control is unavailable")
        return await service.require(
            context_id=validate_protocol_id(context_id),
            owner=execution_owner(request),
        )

    async def execution_error_response(exc: Exception) -> JSONResponse:
        if isinstance(exc, ExecutionControlNotFoundError):
            return JSONResponse({"error": str(exc)}, status_code=404)
        if isinstance(exc, ExecutionControlConflictError):
            return JSONResponse({"error": str(exc)}, status_code=409)
        if isinstance(exc, (TypeError, ValueError)):
            return JSONResponse({"error": "Invalid execution control request."}, status_code=400)
        logger.exception("A2A execution control request failed")
        return JSONResponse({"error": "Execution control is unavailable."}, status_code=503)

    async def read_control_payload(request: Request) -> dict[str, Any]:
        payload = await request.json()
        if not isinstance(payload, dict):
            raise ValueError("payload must be an object")
        return payload

    def required_string(payload: dict[str, Any], name: str) -> str:
        value = payload.get(name)
        if not isinstance(value, str) or not value:
            raise ValueError(f"{name} is required")
        return value

    def required_epoch(payload: dict[str, Any]) -> int:
        value = payload.get("connectionEpoch")
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("connectionEpoch is required")
        return value

    async def pause_execution(request: Request) -> JSONResponse:
        try:
            payload = await read_control_payload(request)
            context_id = required_string(payload, "contextId")
            control = await execution_control_from_request(request, context_id)
            timeout = payload.get("reconnectTimeoutSeconds", 300)
            if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
                raise ValueError("invalid reconnect timeout")
            state = await control.pause(
                task_id=validate_protocol_id(required_string(payload, "taskId")),
                expected_execution_id=validate_protocol_id(required_string(payload, "expectedExecutionId")),
                request_id=validate_protocol_id(required_string(payload, "requestId")),
                connection_epoch=required_epoch(payload),
                reason=required_string(payload, "reason"),
                reconnect_timeout_seconds=float(timeout),
            )
            state = control.protocol_snapshot(state)
            return JSONResponse(state, status_code=200 if state["phase"] == "paused" else 202)
        except Exception as exc:
            return await execution_error_response(exc)

    async def get_execution_state(request: Request) -> JSONResponse:
        try:
            context_id = request.query_params.get("contextId")
            if not context_id:
                raise ValueError("contextId is required")
            service = components.execution_control_service
            if service is None:
                raise ExecutionControlNotFoundError("Execution control is unavailable")
            state = await service.observe(
                context_id=validate_protocol_id(context_id),
                owner=execution_owner(request),
            )
            expected_execution_id = request.query_params.get("executionId")
            pause_id = request.query_params.get("pauseId")
            if expected_execution_id is not None and expected_execution_id != state.get("executionId"):
                retired_receipt = service.natural_handoff_receipt(validate_protocol_id(expected_execution_id))
                if retired_receipt is not None:
                    return JSONResponse(
                        {
                            "executionId": expected_execution_id,
                            "phase": "retired",
                            "naturalHandoff": retired_receipt,
                        }
                    )
                raise ExecutionControlConflictError("executionId does not identify the current execution")
            if pause_id is not None and pause_id != state.get("pauseId"):
                raise ExecutionControlConflictError("pauseId does not identify the current pause")
            return JSONResponse(state)
        except Exception as exc:
            return await execution_error_response(exc)

    async def resume_execution(request: Request) -> JSONResponse:
        try:
            payload = await read_control_payload(request)
            context_id = required_string(payload, "contextId")
            control = await execution_control_from_request(request, context_id)
            state = await control.resume(
                execution_id=validate_protocol_id(required_string(payload, "executionId")),
                pause_id=validate_protocol_id(required_string(payload, "pauseId")),
                request_id=validate_protocol_id(required_string(payload, "requestId")),
                connection_epoch=required_epoch(payload),
            )
            state = control.protocol_snapshot(state)
            return JSONResponse(state, status_code=200 if state["phase"] == "running" else 202)
        except Exception as exc:
            return await execution_error_response(exc)

    async def stop_admission(request: Request) -> JSONResponse:
        try:
            payload = await read_control_payload(request)
            action = required_string(payload, "action")
            task_id = required_string(payload, "taskId")
            if action not in {"prepare", "commit"}:
                raise ValueError("invalid stop-admission action")
            call_context = _call_context_from_request(request)
            task = await components.task_store.get(task_id, call_context)
            if task is None:
                return JSONResponse({"error": "Task not found."}, status_code=404)
            context_record = await components.task_store.get_context_record(task.context_id)
            backup_service = components.backup_service
            publication_in_progress = getattr(backup_service, "publication_in_progress", None)
            if callable(publication_in_progress) and publication_in_progress(
                context_record.cwd,
                context_record.session_id,
            ):
                return JSONResponse({"error": "Session backup is publishing."}, status_code=409)
            if action == "prepare":
                return JSONResponse(
                    {
                        "status": "prepared",
                        "operationId": uuid.uuid4().hex,
                        "taskId": task_id,
                    }
                )
            canceled_task = await components.handler.on_cancel_task(
                CancelTaskRequest(id=task_id),
                call_context,
            )
            state = getattr(getattr(canceled_task, "status", None), "state", None)
            state_name = TaskState.Name(state) if isinstance(state, int) else str(state) if state is not None else None
            return JSONResponse(
                {
                    "status": "accepted",
                    "taskId": task_id,
                    "taskState": state_name,
                }
            )
        except SessionBackupPublishing as exc:
            return JSONResponse({"error": str(exc)}, status_code=409)
        except Exception as exc:
            return await execution_error_response(exc)

    async def terminate_execution(request: Request) -> JSONResponse:
        try:
            payload = await read_control_payload(request)
            context_id = required_string(payload, "contextId")
            control = await execution_control_from_request(request, context_id)
            reason = payload.get("reason", "explicit_terminate")
            if not isinstance(reason, str) or not reason:
                raise ValueError("reason must be a non-empty string")
            pause_id = payload.get("pauseId")
            if pause_id is not None:
                if not isinstance(pause_id, str) or not pause_id:
                    raise ValueError("pauseId must be a non-empty string")
                pause_id = validate_protocol_id(pause_id)
            state = await control.terminate(
                execution_id=validate_protocol_id(required_string(payload, "expectedExecutionId")),
                request_id=validate_protocol_id(required_string(payload, "requestId")),
                connection_epoch=required_epoch(payload),
                reason=reason,
                pause_id=pause_id,
            )
            state = control.protocol_snapshot(state)
            return JSONResponse(state, status_code=200 if state["phase"] == "terminated" else 202)
        except Exception as exc:
            return await execution_error_response(exc)

    async def get_session_recovery(request: Request) -> JSONResponse:
        try:
            context_id = request.query_params.get("contextId")
            execution_id = request.query_params.get("executionId")
            if not context_id or not execution_id:
                raise ValueError("contextId and executionId are required")
            control = await execution_control_from_request(request, context_id)
            if execution_id != control.execution_id:
                raise ExecutionControlConflictError("executionId does not identify the current execution")
            task_id = control.task_id
            context_record = await components.task_store.get_context_record(context_id)
            session_id = context_record.session_id
            task_record = await components.task_store.get_task_record(task_id)
            task = await components.task_store.get(task_id, _call_context_from_request(request))
            if task is None:
                raise ExecutionControlNotFoundError("Execution was not found")
            messages = await asyncio.to_thread(SessionStorage().load, context_record.cwd, session_id)
            roots = await recovery_path_roots(context_id=context_id, task_id=task_id)
            current_context = await components.task_store.get_context_record(context_id)
            service = components.execution_control_service
            current_control = service.get_for_context(context_id) if service is not None else None
            if (
                current_control is not control
                or control.execution_id != execution_id
                or control.task_id != task_id
                or current_context.session_id != session_id
                or current_context.cwd != context_record.cwd
            ):
                raise ExecutionControlConflictError("executionId does not identify the current execution")
            # No awaits after identity validation: rollover must not mix a new
            # execution's control with the task/messages read above.
            recovery = {
                "contextId": context_id,
                "taskId": task_id,
                "executionId": execution_id,
                "revision": control.revision,
                "executionStatus": task_record.state,
                "outputText": list(task_record.output_text),
                "task": MessageToDict(task, preserving_proto_field_name=False),
                "messages": [message.to_dict() for message in messages],
                "executionControl": control.protocol_snapshot(control.snapshot()),
            }
            return JSONResponse(project_a2a_data(recovery, public_path_roots=roots))
        except Exception as exc:
            return await execution_error_response(exc)

    routes: list[BaseRoute] = [
        Route("/health", health, methods=["GET"]),
        Route(AGENT_CARD_WELL_KNOWN_PATH, get_agent_card, methods=["GET"]),
        Route("/iac-code/readiness", get_readiness, methods=["GET"]),
        Route("/iac-code/wiki/keywords", receive_wiki_keywords, methods=["POST"]),
        Route("/iac-code/session/ensure-restored", ensure_session_restored, methods=["POST"]),
        Route("/iac-code/pipeline/state", get_pipeline_state, methods=["GET"]),
        Route("/iac-code/execution/pause", pause_execution, methods=["POST"]),
        Route("/iac-code/execution/state", get_execution_state, methods=["GET"]),
        Route("/iac-code/execution/resume", resume_execution, methods=["POST"]),
        Route("/iac-code/execution/terminate", terminate_execution, methods=["POST"]),
        Route("/iac-code/execution/stop-admission", stop_admission, methods=["POST"]),
        Route("/iac-code/session/recovery", get_session_recovery, methods=["GET"]),
    ]
    install_jsonrpc_error_data_passthrough()
    jsonrpc_endpoint = create_jsonrpc_routes(components.handler, rpc_url="/", enable_v0_3_compat=True)[0].endpoint
    install_v03_jsonrpc_error_data_passthrough(jsonrpc_endpoint)

    async def handle_jsonrpc(request: Request) -> Response:
        await normalize_v03_jsonrpc_version(request)
        return await jsonrpc_endpoint(request)

    routes.append(Route("/", handle_jsonrpc, methods=["POST"]))
    routes.extend(create_rest_routes(components.handler, enable_v0_3_compat=True))
    app = Starlette(routes=routes, lifespan=lifespan)
    app.state.a2a_components = components
    app.add_middleware(A2AProjectionMiddleware, task_store=components.task_store)
    app.add_middleware(
        A2AAuthMiddleware,
        token=token,
        basic_username=basic_username,
        basic_password=basic_password,
        api_key=api_key,
        api_key_header=api_key_header,
    )
    if idle_controller is not None:
        app.add_middleware(_A2AIdleActivityMiddleware, controller=idle_controller)
    app.add_middleware(FirstTokenTimingMiddleware)
    return app


def _call_context_from_request(request: Request) -> ServerCallContext | None:
    user = request.scope.get("user")
    principal = getattr(user, "username", None) or getattr(user, "display_name", None)
    if not isinstance(principal, str) or not principal:
        return None
    return ServerCallContext(user=_PrincipalUser(principal))


def _agent_card_etag(card: dict[str, object]) -> str:
    body = json.dumps(card, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return f'"sha256-{hashlib.sha256(body).hexdigest()}"'


#: ``?lean=`` 认得的开启值：其余值一律按全量处理，只在日志里留痕。
#: 这个开关只影响响应体积，认不出来时给全量数据（慢但完整）比报错拒绝更安全。
_LEAN_TRUTHY_VALUES = frozenset({"1", "true"})


def _parse_lean(value: str | None) -> bool:
    if value is None or value == "":
        return False
    normalized = value.strip().lower()
    if normalized in _LEAN_TRUTHY_VALUES:
        return True
    if normalized not in {"0", "false"}:
        logger.warning("Ignoring unrecognized pipeline state lean value %r; returning the full snapshot", value)
    return False


def _parse_include_snapshot(value: str | None) -> bool:
    """Default to the compatible full response unless omission is explicit."""

    if value is None or value == "":
        return True
    normalized = value.strip().lower()
    if normalized in {"0", "false"}:
        return False
    if normalized not in _LEAN_TRUTHY_VALUES:
        logger.warning("Ignoring unrecognized pipeline state includeSnapshot value %r", value)
    return True


def _parse_after_sequence(value: str | None) -> tuple[int | None, str | None]:
    if value is None or value == "":
        return None, None
    if len(value) > _MAX_AFTER_SEQUENCE_DIGITS:
        return None, _("afterSequence must be a non-negative integer")
    if value.isascii() and value.isdecimal():
        try:
            return int(value), None
        except ValueError:
            pass
    return None, _("afterSequence must be a non-negative integer")


def run_server(
    *,
    host: str,
    port: int,
    token: str | None,
    model: str,
    basic_username: str | None,
    basic_password: str | None,
    api_key: str | None,
    api_key_header: str,
    persistence_dir: str | Path | None = None,
    artifact_dir: str | Path | None = None,
    signing_secret: str | None = None,
    signing_key_id: str = "default",
    push_notifications: bool = False,
    transport: str = "http",
    socket_path: str | None = None,
    ws_path: str = "/a2a",
    grpc_host: str | None = None,
    grpc_port: int | None = None,
    redis_url: str | None = None,
    request_stream: str = "iac-code:a2a:requests",
    response_stream: str = "iac-code:a2a:responses",
    consumer_group: str = "iac-code",
    push_queue: str = "local-file",
    push_redis_url: str | None = None,
    push_stream: str = "iac-code:a2a:push",
    push_retry_key: str = "iac-code:a2a:push:retry",
    push_dead_stream: str = "iac-code:a2a:push:dead",
    push_consumer_group: str = "iac-code-push",
    push_consumer_name: str | None = None,
    push_lease_timeout_ms: int = 300_000,
    auto_approve_permissions: bool = False,
    permission_wait: object | None = None,
    thinking_exposure: object | None = None,
    idle_shutdown_seconds: float = 0,
) -> None:
    from iac_code.a2a.transports.base import normalize_transport_name, validate_transport_for_platform

    normalized_transport = normalize_transport_name(transport)
    if isinstance(idle_shutdown_seconds, bool) or not isinstance(idle_shutdown_seconds, (int, float)):
        raise ValueError("idle_shutdown_seconds must be a non-negative number.")
    idle_shutdown_seconds = float(idle_shutdown_seconds)
    if not math.isfinite(idle_shutdown_seconds):
        raise ValueError("idle_shutdown_seconds must be a non-negative number.")
    if idle_shutdown_seconds < 0:
        raise ValueError("idle_shutdown_seconds must be a non-negative number.")
    if idle_shutdown_seconds > 0 and normalized_transport != "http":
        raise RuntimeError("idle_shutdown_seconds is only supported with the HTTP transport.")
    if persistence_dir is None:
        from iac_code.config import get_config_dir

        persistence_dir = get_config_dir() / "a2a"
    if artifact_dir is None:
        artifact_dir = Path(persistence_dir) / "artifacts"

    if normalized_transport == "unix" and not socket_path:
        raise RuntimeError("--socket-path is required for --transport unix.")
    if normalized_transport == "redis-streams" and not redis_url:
        raise RuntimeError("--redis-url is required for --transport redis-streams.")
    if push_queue == "redis-streams" and not push_redis_url:
        raise RuntimeError("--push-redis-url is required for --push-queue redis-streams.")

    validate_transport_for_platform(normalized_transport)

    supported_interfaces = _supported_interfaces(
        transport=normalized_transport,
        host=host,
        port=port,
        socket_path=socket_path,
        ws_path=ws_path,
        grpc_host=grpc_host,
        grpc_port=grpc_port,
        redis_url=redis_url,
        request_stream=request_stream,
        response_stream=response_stream,
        consumer_group=consumer_group,
    )

    from iac_code.a2a.transports.dispatcher import create_runtime_components

    common_kwargs = {
        "model": model,
        "host": host,
        "port": port,
        "token": token,
        "basic_username": basic_username,
        "basic_password": basic_password,
        "api_key": api_key,
        "api_key_header": api_key_header,
        "persistence_dir": persistence_dir,
        "artifact_dir": artifact_dir,
        "signing_secret": signing_secret,
        "signing_key_id": signing_key_id,
        "push_notifications": push_notifications,
        "push_queue": push_queue,
        "push_redis_url": push_redis_url,
        "push_stream": push_stream,
        "push_retry_key": push_retry_key,
        "push_dead_stream": push_dead_stream,
        "push_consumer_group": push_consumer_group,
        "push_consumer_name": push_consumer_name,
        "push_lease_timeout_ms": push_lease_timeout_ms,
        "supported_interfaces": supported_interfaces,
        "auto_approve_permissions": auto_approve_permissions,
        "permission_wait": permission_wait,
        "thinking_exposure": thinking_exposure,
    }

    if normalized_transport == "stdio":
        from iac_code.a2a.transports.stdio import StdioA2AServer

        components = create_runtime_components(**common_kwargs)
        asyncio.run(_serve_async_transport(StdioA2AServer(components=components), components=components))
        return

    if normalized_transport == "unix":
        from iac_code.a2a.transports.unix import UnixA2AServer

        components = create_runtime_components(**common_kwargs)
        asyncio.run(
            _serve_async_transport(
                UnixA2AServer(components=components, socket_path=socket_path or ""),
                components=components,
            )
        )
        return

    if normalized_transport == "grpc":
        from iac_code.a2a.transports.grpc import GrpcA2AServer

        components = create_runtime_components(**common_kwargs)
        resolved_grpc_port = port if grpc_port is None else grpc_port
        asyncio.run(
            _serve_async_transport(
                GrpcA2AServer(components=components, host=grpc_host or host, port=resolved_grpc_port),
                components=components,
            )
        )
        return

    if normalized_transport == "grpc-jsonrpc":
        from iac_code.a2a.transports.grpc_jsonrpc import GrpcJsonRpcA2AServer

        components = create_runtime_components(**common_kwargs)
        resolved_grpc_port = port if grpc_port is None else grpc_port
        asyncio.run(
            _serve_async_transport(
                GrpcJsonRpcA2AServer(components=components, host=grpc_host or host, port=resolved_grpc_port),
                components=components,
            )
        )
        return

    if normalized_transport == "redis-streams":
        from iac_code.a2a.transports.redis_streams import RedisStreamsA2AServer, require_redis

        redis_module = require_redis()
        components = create_runtime_components(**common_kwargs)
        redis = redis_module.from_url(redis_url)
        asyncio.run(
            _serve_async_transport(
                RedisStreamsA2AServer(
                    redis=redis,
                    components=components,
                    request_stream=request_stream,
                    response_stream=response_stream,
                    consumer_group=consumer_group,
                ),
                components=components,
            )
        )
        return

    idle_server_holder: dict[str, Any] = {}

    def request_idle_shutdown() -> None:
        server = idle_server_holder.get("server")
        if server is not None:
            server.should_exit = True

    if normalized_transport == "websocket":
        from iac_code.a2a.transports.websocket import WebSocketA2AServerApp

        components = create_runtime_components(**common_kwargs)
        app = WebSocketA2AServerApp(components=components, path=ws_path).create_app()
    else:
        app = create_app(
            host=host,
            port=port,
            token=token,
            model=model,
            basic_username=basic_username,
            basic_password=basic_password,
            api_key=api_key,
            api_key_header=api_key_header,
            persistence_dir=persistence_dir,
            artifact_dir=artifact_dir,
            signing_secret=signing_secret,
            signing_key_id=signing_key_id,
            push_notifications=push_notifications,
            push_queue=push_queue,
            push_redis_url=push_redis_url,
            push_stream=push_stream,
            push_retry_key=push_retry_key,
            push_dead_stream=push_dead_stream,
            push_consumer_group=push_consumer_group,
            push_consumer_name=push_consumer_name,
            push_lease_timeout_ms=push_lease_timeout_ms,
            supported_interfaces=supported_interfaces,
            auto_approve_permissions=auto_approve_permissions,
            permission_wait=permission_wait,
            thinking_exposure=thinking_exposure,
            idle_shutdown_seconds=idle_shutdown_seconds,
            idle_shutdown_callback=request_idle_shutdown,
        )

    try:
        import uvicorn
    except ImportError as exc:
        raise RuntimeError("A2A server dependencies are missing. Install with: pip install 'iac-code[a2a]'") from exc

    if idle_shutdown_seconds > 0:
        server = uvicorn.Server(uvicorn.Config(app, host=host, port=port))
        idle_server_holder["server"] = server
        server.run()
    else:
        uvicorn.run(
            app,
            host=host,
            port=port,
        )


async def _serve_async_transport(server, *, components) -> None:
    push_worker_task: asyncio.Task[None] | None = None
    start_background_services = getattr(components, "start_background_services", None)
    if start_background_services is not None:
        await start_background_services()
    try:
        await components.task_store.start_cleanup_loop()
        if components.push_worker is not None:
            push_worker_task = asyncio.create_task(components.push_worker.serve_forever())
            await asyncio.sleep(0)
        await server.serve()
    finally:
        if push_worker_task is not None:
            push_worker_task.cancel()
            with suppress(asyncio.CancelledError):
                await push_worker_task
        try:
            await server.aclose()
        finally:
            await components.aclose()


def _supported_interfaces(
    *,
    transport: str,
    host: str,
    port: int,
    socket_path: str | None,
    ws_path: str,
    grpc_host: str | None,
    grpc_port: int | None,
    redis_url: str | None,
    request_stream: str,
    response_stream: str,
    consumer_group: str,
) -> list[dict[str, str]] | None:
    if transport == "http":
        return [
            {"url": f"http://{host}:{port}/", "protocolBinding": "JSONRPC", "protocolVersion": "1.0"},
            {"url": f"http://{host}:{port}", "protocolBinding": "HTTP+JSON", "protocolVersion": "1.0"},
        ]
    if transport == "stdio":
        return [{"url": "stdio://iac-code", "protocolBinding": "stdio", "protocolVersion": "1.0"}]
    if transport == "unix" and socket_path:
        return [{"url": f"unix://{socket_path}", "protocolBinding": "unix", "protocolVersion": "1.0"}]
    if transport == "websocket":
        return [{"url": f"ws://{host}:{port}{ws_path}", "protocolBinding": "websocket", "protocolVersion": "1.0"}]
    if transport == "grpc":
        return [
            {
                "url": f"grpc://{grpc_host or host}:{port if grpc_port is None else grpc_port}",
                "protocolBinding": "grpc",
                "protocolVersion": "1.0",
            }
        ]
    if transport == "grpc-jsonrpc":
        return [
            {
                "url": f"grpc-jsonrpc://{grpc_host or host}:{port if grpc_port is None else grpc_port}",
                "protocolBinding": "grpc-jsonrpc",
                "protocolVersion": "1.0",
            }
        ]
    if transport == "redis-streams" and redis_url:
        return [
            {
                "url": f"redis-streams://{redis_url}/{request_stream}/{response_stream}/{consumer_group}",
                "protocolBinding": "redis-streams",
                "protocolVersion": "1.0",
            }
        ]
    return None
