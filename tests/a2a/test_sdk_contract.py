import asyncio
import sys
from contextvars import ContextVar
from pathlib import Path

import pytest

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib


def test_a2a_sdk_server_contract_imports() -> None:
    import inspect

    from a2a.server.agent_execution import AgentExecutor, RequestContext
    from a2a.server.context import ServerCallContext
    from a2a.server.events import EventQueue
    from a2a.server.request_handlers import DefaultRequestHandler
    from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
    from a2a.server.tasks import TaskStore
    from a2a.types import (
        AgentCapabilities,
        AgentCard,
        AgentInterface,
        AgentProvider,
        AgentSkill,
        HTTPAuthSecurityScheme,
        Message,
        Part,
        Task,
        TaskState,
        TaskStatus,
        TaskStatusUpdateEvent,
    )

    assert AgentExecutor is not None
    assert RequestContext is not None
    assert ServerCallContext is not None
    assert EventQueue is not None
    assert TaskStore is not None
    assert DefaultRequestHandler is not None
    assert create_agent_card_routes is not None
    assert create_jsonrpc_routes is not None
    assert AgentCard is not None
    assert AgentCapabilities is not None
    assert AgentInterface is not None
    assert AgentProvider is not None
    assert AgentSkill is not None
    assert HTTPAuthSecurityScheme is not None
    assert Message is not None
    assert Part is not None
    assert Task is not None
    assert TaskState is not None
    assert TaskStatus is not None
    assert TaskStatusUpdateEvent is not None

    request_handler_sig = inspect.signature(DefaultRequestHandler)
    assert "agent_executor" in request_handler_sig.parameters
    assert "task_store" in request_handler_sig.parameters
    assert "agent_card" in request_handler_sig.parameters
    assert hasattr(RequestContext, "get_user_input")

    assert "text" in Part.DESCRIPTOR.fields_by_name
    assert "data" in Part.DESCRIPTOR.fields_by_name


@pytest.mark.asyncio
async def test_a2a_active_task_private_fields_used_by_dispatcher() -> None:
    from a2a.server.agent_execution.active_task import ActiveTask

    active_task = ActiveTask(agent_executor=object(), task_id="task-1", task_manager=object())

    try:
        assert isinstance(active_task._lock, asyncio.Lock)
        assert active_task._reference_count == 0
    finally:
        await active_task._event_queue_agent.close(immediate=True)
        await active_task._event_queue_subscribers.close(immediate=True)


@pytest.mark.asyncio
async def test_request_scoped_runtime_executes_in_senders_context() -> None:
    from a2a.server.agent_execution import RequestContext
    from a2a.server.context import ServerCallContext
    from a2a.types import Message, Part, Role, SendMessageRequest

    from iac_code.a2a.request_scoped_active_task import RequestScopedActiveTaskRegistry
    from iac_code.a2a.task_store import A2ATaskStore

    marker = ContextVar("sdk_request_context", default="outside")
    observed: list[str] = []

    class EchoExecutor:
        async def execute(self, _request_context, event_queue) -> None:
            observed.append(marker.get())
            await event_queue.enqueue_event(Message(message_id="reply", role=Role.ROLE_AGENT, parts=[Part(text="ok")]))

        async def cancel(self, _request_context, _event_queue) -> None:
            pass

    registry = RequestScopedActiveTaskRegistry(agent_executor=EchoExecutor(), task_store=A2ATaskStore())
    token = marker.set("lifecycle-starter")
    try:
        context = ServerCallContext()
        message = Message(message_id="request", role=Role.ROLE_USER, parts=[Part(text="hello")])
        active = await registry.get_or_create(
            "task-1", context, context_id="ctx-1", create_task_if_missing=True, initial_message=message
        )
        marker.set("message-sender")
        request = RequestContext(
            call_context=context, task_id="task-1", context_id="ctx-1", request=SendMessageRequest(message=message)
        )
        events = [event async for event in active.subscribe(request=request)]
        assert observed == ["message-sender"]
        assert any(isinstance(event, Message) and event.parts[0].text == "ok" for event in events)
    finally:
        marker.reset(token)
        await registry.aclose()


def test_a2a_extra_includes_server_runner_dependency() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))

    a2a_extra = pyproject["project"]["optional-dependencies"]["a2a"]

    assert any(dependency.startswith("uvicorn") for dependency in a2a_extra)
    assert any("signing" in dependency for dependency in a2a_extra)


def test_runtime_transport_extras_match_dependency_errors() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))

    optional_dependencies = pyproject["project"]["optional-dependencies"]

    assert any("signing" in dependency for dependency in optional_dependencies["a2a-signing"])
    assert any(dependency.startswith("grpcio") for dependency in optional_dependencies["a2a-grpc"])
    assert any(dependency.startswith("redis") for dependency in optional_dependencies["a2a-redis"])


@pytest.mark.asyncio
@pytest.mark.parametrize("terminal_state", ["COMPLETED", "CANCELED", "FAILED", "REJECTED"])
async def test_cached_sdk_lifecycle_rejects_durably_terminal_task(terminal_state: str) -> None:
    from a2a.server.agent_execution import RequestContext
    from a2a.server.context import ServerCallContext
    from a2a.types import Message, Part, Role, Task, TaskState, TaskStatus
    from a2a.utils.errors import UnsupportedOperationError

    from iac_code.a2a.request_scoped_active_task import RequestScopedActiveTaskRegistry
    from iac_code.a2a.task_store import A2ATaskStore

    executed: list[str] = []

    class Executor:
        async def execute(self, request_context, event_queue) -> None:
            executed.append(request_context.task_id)
            await event_queue.enqueue_event(Message(message_id="reply", role=Role.ROLE_AGENT, parts=[Part(text="ok")]))

        async def cancel(self, _request_context, _event_queue) -> None:
            pass

    context = ServerCallContext()
    store = A2ATaskStore()
    await store.save(
        Task(id="task-1", context_id="ctx-1", status=TaskStatus(state=TaskState.TASK_STATE_WORKING)), context
    )
    registry = RequestScopedActiveTaskRegistry(agent_executor=Executor(), task_store=store)
    try:
        active = await registry.get_or_create("task-1", context, context_id="ctx-1", create_task_if_missing=True)
        # Pipeline finalization can durably complete the task before the SDK's
        # cached lifecycle observes its final event and retires.
        await store.save(
            Task(
                id="task-1",
                context_id="ctx-1",
                status=TaskStatus(state=TaskState.Value("TASK_STATE_" + terminal_state)),
            ),
            context,
        )
        assert not active.is_finished
        with pytest.raises(UnsupportedOperationError, match="Task task-1 is in terminal state:"):
            await registry.get_or_create("task-1", context, context_id="ctx-1", create_task_if_missing=True)
        assert not active.has_unsettled_requests()
        replacement = await registry.get_or_create("task-2", context, context_id="ctx-1", create_task_if_missing=True)
        request = RequestContext(call_context=context, task_id="task-2", context_id="ctx-1")
        events = [event async for event in replacement.subscribe(request=request)]
        assert executed == ["task-2"]
        assert len(events) == 1 and isinstance(events[0], Message)
        assert events[0].parts[0].text == "ok"
    finally:
        await registry.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("with_artifact", [False, True])
async def test_sdk_delivers_terminal_event_after_executor_persists_completion(with_artifact: bool) -> None:
    from a2a.server.agent_execution import RequestContext
    from a2a.server.context import ServerCallContext
    from a2a.types import Artifact, Part, Task, TaskArtifactUpdateEvent, TaskState, TaskStatus, TaskStatusUpdateEvent

    from iac_code.a2a.request_scoped_active_task import RequestScopedActiveTaskRegistry
    from iac_code.a2a.task_store import A2ATaskStore

    context = ServerCallContext()
    store = A2ATaskStore()

    class Executor:
        async def execute(self, _request_context, event_queue) -> None:
            status = TaskStatus(state=TaskState.TASK_STATE_COMPLETED)
            await store.save(Task(id="task-1", context_id="ctx-1", status=status), context)
            if with_artifact:
                await event_queue.enqueue_event(
                    TaskArtifactUpdateEvent(
                        task_id="task-1",
                        context_id="ctx-1",
                        artifact=Artifact(artifact_id="result", parts=[Part(text="final result")]),
                    )
                )
            await event_queue.enqueue_event(TaskStatusUpdateEvent(task_id="task-1", context_id="ctx-1", status=status))

        async def cancel(self, _request_context, _event_queue) -> None:
            pass

    registry = RequestScopedActiveTaskRegistry(agent_executor=Executor(), task_store=store)
    try:
        active = await registry.get_or_create("task-1", context, context_id="ctx-1", create_task_if_missing=True)
        request = RequestContext(call_context=context, task_id="task-1", context_id="ctx-1")
        events = [event async for event in active.subscribe(request=request)]
        assert len(events) == (2 if with_artifact else 1)
        if with_artifact:
            assert isinstance(events[0], TaskArtifactUpdateEvent)
            assert events[0].artifact.parts[0].text == "final result"
        assert isinstance(events[-1], TaskStatusUpdateEvent)
        assert events[-1].status.state == TaskState.TASK_STATE_COMPLETED
        assert active.is_finished
    finally:
        await registry.aclose()
