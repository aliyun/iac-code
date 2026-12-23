import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock, patch

import pytest

from iac_code.agent.agent_loop import AgentLoop
from iac_code.agent.message import (
    ImageBlock,
    RedactedThinkingBlock,
    TextBlock,
    ThinkingBlock,
    ToolResultBlock,
    ToolUseBlock,
)
from iac_code.agent.message import (
    Message as AgentMessage,
)
from iac_code.services.telemetry.names import GenAiAttr, IacCodeAttr, PipelineAttr, Spans
from iac_code.services.telemetry.scope import get_span_attributes
from iac_code.tools.base import ToolResult
from iac_code.tools.cloud.base_stack import STACK_RESULT_METADATA_KEY
from iac_code.tools.result_storage import EXTERNALIZED_RESULT_PATH_METADATA_KEY
from iac_code.tools.tool_executor import ToolExecutor
from iac_code.types.permissions import PermissionResult
from iac_code.types.stream_events import (
    TOOL_RENDER_DISPLAY_NAME_KEY,
    TOOL_RENDER_METADATA_KEY,
    TOOL_RENDER_RESULT_COMPACT_KEY,
    TOOL_RENDER_RESULT_VERBOSE_KEY,
    TOOL_RENDER_VERBOSE_RESULT_IN_TRANSCRIPT_KEY,
    CompactionEvent,
    MessageEndEvent,
    MessageStartEvent,
    QueuedInputSubmittedEvent,
    TextDeltaEvent,
    ThinkingDeltaEvent,
    TombstoneEvent,
    ToolResultEvent,
    ToolUseEndEvent,
    ToolUseStartEvent,
    Usage,
)


@pytest.fixture
def mock_provider():
    m = MagicMock()
    m.get_model_name.return_value = "test-model"
    return m


@pytest.fixture
def mock_registry():
    r = MagicMock()
    r.list_tools.return_value = []
    r.get.return_value = None
    return r


def test_init_syncs_recalled_memory_from_resume_messages(mock_provider, mock_registry):
    from iac_code.agent.message import create_recalled_memory_message

    class FakeRecallService:
        def __init__(self):
            self.surfaced: set[str] = set()

        def mark_files_surfaced(self, filenames):
            self.surfaced.update(filenames)

        def get_stats_snapshot(self):
            return {"last_status": "skipped"}

    recall_service = FakeRecallService()
    AgentLoop(
        provider_manager=mock_provider,
        system_prompt="test",
        tool_registry=mock_registry,
        resume_messages=[create_recalled_memory_message("# Recalled Memory\nUse YAML", ["ros-yaml.md"])],
        memory_recall_service=recall_service,
    )

    assert recall_service.surfaced == {"ros-yaml.md"}


def test_replace_session_syncs_recalled_memory_from_loaded_messages(mock_provider, mock_registry):
    from iac_code.agent.message import create_recalled_memory_message

    class FakeRecallService:
        def __init__(self):
            self.reset_called = False
            self.surfaced: set[str] = set()

        def reset_stats(self):
            self.reset_called = True

        def mark_files_surfaced(self, filenames):
            self.surfaced.update(filenames)

        def get_stats_snapshot(self):
            return {"last_status": "skipped"}

    recall_service = FakeRecallService()
    loop = AgentLoop(
        provider_manager=mock_provider,
        system_prompt="test",
        tool_registry=mock_registry,
        session_id="old-session",
        memory_recall_service=recall_service,
    )

    loop.replace_session(
        "new-session",
        resume_messages=[create_recalled_memory_message("# Recalled Memory\nUse YAML", ["ros-yaml.md"])],
    )

    assert recall_service.reset_called is True
    assert recall_service.surfaced == {"ros-yaml.md"}


def test_tool_result_block_metadata_filters_render_metadata_to_json_safe_fields():
    sentinel = object()

    metadata = AgentLoop._tool_result_block_metadata(
        SimpleNamespace(is_externalized=False),
        {
            TOOL_RENDER_METADATA_KEY: {
                TOOL_RENDER_DISPLAY_NAME_KEY: "Custom tool",
                TOOL_RENDER_RESULT_COMPACT_KEY: sentinel,
                TOOL_RENDER_RESULT_VERBOSE_KEY: "Verbose output",
                TOOL_RENDER_VERBOSE_RESULT_IN_TRANSCRIPT_KEY: True,
                "plugin_payload": sentinel,
            }
        },
    )

    assert metadata == {
        TOOL_RENDER_METADATA_KEY: {
            TOOL_RENDER_DISPLAY_NAME_KEY: "Custom tool",
            TOOL_RENDER_RESULT_VERBOSE_KEY: "Verbose output",
            TOOL_RENDER_VERBOSE_RESULT_IN_TRANSCRIPT_KEY: True,
        }
    }
    json.dumps(metadata)


@pytest.mark.parametrize("candidate_set_id", ["outline-original", "", None, 123, {"id": "outline"}])
def test_tool_result_block_metadata_preserves_only_valid_candidate_set_id(candidate_set_id):
    metadata = AgentLoop._tool_result_block_metadata(
        SimpleNamespace(is_externalized=False),
        {"candidate_set_id": candidate_set_id, "idempotent": True, "unrelated": object()},
    )

    expected = {"candidate_set_id": candidate_set_id} if candidate_set_id == "outline-original" else {}
    assert metadata == expected
    json.dumps(metadata)


def _marked_aliyun_http(**changes):
    value = {
        "contract_version": "aliyun_body_v1",
        "product": "Ecs",
        "version": "2014-05-26",
        "action": "DescribeInstances",
        "status": 200,
        "status_class": "2xx",
        "response_mode": "json",
        "body_format": "json",
        "headers_present": True,
        "body_present": True,
        "content_type_present": True,
        "size_present": True,
        "content_encoding_present": False,
        "headers_nonempty": True,
        "header_count": 1,
    }
    value.update(changes)
    return value


def test_tool_result_metadata_marks_content_state_and_persists_only_internal_allowlist(tmp_path):
    processed = SimpleNamespace(is_externalized=True, file_path=tmp_path / "full-result.json")
    event_metadata = AgentLoop._tool_result_event_metadata(
        {
            "aliyun_http": _marked_aliyun_http(unknown="drop-me"),
            "ros_validation": {"valid": True},
            "private_plugin_value": object(),
        },
        processed,
    )

    assert event_metadata is not None
    assert event_metadata["aliyun_http"]["content_state"] == "externalized_reference"
    assert "unknown" not in event_metadata["aliyun_http"]
    assert event_metadata["ros_validation"] == {"valid": True}
    assert event_metadata["private_plugin_value"] is not None

    block_metadata = AgentLoop._tool_result_block_metadata(processed, event_metadata)

    assert block_metadata["aliyun_http"]["content_state"] == "externalized_reference"
    assert block_metadata[EXTERNALIZED_RESULT_PATH_METADATA_KEY] == str(processed.file_path)
    assert "ros_validation" not in block_metadata
    assert "private_plugin_value" not in block_metadata
    json.dumps(block_metadata)


def test_tool_result_metadata_marks_inline_content_without_externalized_path():
    processed = SimpleNamespace(is_externalized=False, file_path=None)

    event_metadata = AgentLoop._tool_result_event_metadata(
        {"aliyun_http": _marked_aliyun_http()},
        processed,
    )
    block_metadata = AgentLoop._tool_result_block_metadata(processed, event_metadata)

    assert event_metadata == block_metadata
    assert block_metadata["aliyun_http"]["content_state"] == "inline_final"
    assert EXTERNALIZED_RESULT_PATH_METADATA_KEY not in block_metadata


def test_tool_result_block_metadata_persists_structured_stack_result():
    processed = SimpleNamespace(is_externalized=False, file_path=None)
    stack_result = {
        "stack_id": "stack-123",
        "stack_name": "demo",
        "status": "CREATE_FAILED",
        "is_success": False,
    }

    block_metadata = AgentLoop._tool_result_block_metadata(
        processed,
        {
            "provider": "ros",
            "action": "CreateStack",
            "stack_id": "stack-123",
            "region_id": "cn-hangzhou",
            STACK_RESULT_METADATA_KEY: stack_result,
            "private_plugin_value": "drop-me",
        },
    )

    assert block_metadata == {
        "provider": "ros",
        "action": "CreateStack",
        "stack_id": "stack-123",
        "region_id": "cn-hangzhou",
        STACK_RESULT_METADATA_KEY: stack_result,
    }


class TestAgentLoopInit:
    def test_init(self, mock_provider, mock_registry):
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        assert loop._provider_manager is mock_provider
        assert isinstance(loop._tool_executor, ToolExecutor)

    def test_max_turns(self, mock_provider, mock_registry):
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            max_turns=30,
        )
        assert loop._max_turns == 30

    def test_get_tool_definitions(self, mock_provider):
        tool = SimpleNamespace(name="read_file", description="Read file", input_schema={"type": "object"})
        registry = MagicMock()
        registry.list_tools.return_value = [tool]

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=registry)
        defs = loop._get_tool_definitions()

        assert len(defs) == 1
        assert defs[0].name == "read_file"
        assert defs[0].description == "Read file"

    @pytest.mark.parametrize("gate_value", [None, "", "isolated-gate.sqlite3"])
    @pytest.mark.parametrize("explicit_tools", [False, True])
    def test_controlled_gate_filters_advertised_tools(self, monkeypatch, tmp_path, gate_value, explicit_tools):
        from scripts.web.e2e.resource_link_workflow.execution_gate import ENV

        if gate_value is None:
            monkeypatch.delenv(ENV, raising=False)
        else:
            monkeypatch.setenv(ENV, "" if not gate_value else str(tmp_path / gate_value))
        tools = [
            SimpleNamespace(name=name, description=name, input_schema={"type": "object"})
            for name in ("read_file", "aliyun_api", "ros_deploy", "Shell", "mcp_external")
        ]
        registry = MagicMock()
        registry.list_tools.return_value = tools
        loop = AgentLoop.__new__(AgentLoop)
        loop.tool_registry = registry
        supplied = tools[1:3] if explicit_tools else tools

        definitions = loop._get_tool_definitions(supplied if explicit_tools else None)

        expected = supplied if gate_value is None else [tools[1]]
        assert [definition.name for definition in definitions] == [tool.name for tool in expected]
        assert [definition.input_schema for definition in definitions] == [tool.input_schema for tool in expected]
        assert registry.list_tools.return_value == tools
        assert len(tools) == 5

    def test_controlled_gate_without_cloud_tool_advertises_nothing(self, monkeypatch, tmp_path):
        from scripts.web.e2e.resource_link_workflow.execution_gate import ENV

        monkeypatch.setenv(ENV, str(tmp_path / "missing-gate.sqlite3"))
        loop = AgentLoop.__new__(AgentLoop)
        loop.tool_registry = MagicMock()
        tool = SimpleNamespace(name="read_file", description="Read", input_schema={"type": "object"})
        loop.tool_registry.list_tools.return_value = [tool]

        assert loop._get_tool_definitions() == []
        assert loop._get_tool_definitions([]) == []

    def test_controlled_gate_filters_provider_lease_and_context_accounting(self, monkeypatch, tmp_path):
        from scripts.web.e2e.resource_link_workflow.execution_gate import ENV

        monkeypatch.setenv(ENV, str(tmp_path / "missing-gate.sqlite3"))
        cloud = SimpleNamespace(name="aliyun_api", description="Cloud", input_schema={"type": "object"})
        filesystem = SimpleNamespace(name="read_file", description="Read", input_schema={"type": "object"})
        loop = AgentLoop.__new__(AgentLoop)
        loop.tool_registry = MagicMock()
        loop.tool_registry.list_tools.return_value = [filesystem, cloud]
        loop.context_manager = MagicMock()
        loop._provider_manager = SimpleNamespace(get_model_name=lambda: "test-model")
        loop._pending_provider_context_sync = False

        class RequestManager:
            def begin_request(self, system_prompt, definitions):
                self.definitions = definitions
                return SimpleNamespace(system_prompt=system_prompt, context_window_model="test-model")

        manager = RequestManager()
        _, _, definitions = loop._prepare_request_lease(manager, base_system_prompt="Reviewed instructions")

        assert [definition.name for definition in manager.definitions] == ["aliyun_api"]
        assert definitions == manager.definitions
        loop.context_manager.set_tool_definitions.assert_called_with(definitions)
        assert loop._sync_tool_definitions() == definitions
        assert loop.tool_registry.list_tools.return_value == [filesystem, cloud]

    def test_controlled_gate_attests_advertised_tool_filter(self):
        from scripts.web.e2e.resource_link_workflow.execution_gate import ATTEST_MODULES

        assert "iac_code.agent.agent_loop" in ATTEST_MODULES

    def test_init_syncs_tool_definitions_to_context_usage(self, mock_provider):
        tool = SimpleNamespace(name="read_file", description="Read file", input_schema={"type": "object"})
        registry = MagicMock()
        registry.list_tools.return_value = [tool]

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=registry)

        assert loop.context_manager.get_usage()["tool_definition_tokens"] > 0

    def test_set_auto_trigger_skills_refreshes_candidates(self, mock_provider, mock_registry):
        old_command = SimpleNamespace(name="old-skill")
        new_command = SimpleNamespace(name="new-skill")
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            auto_trigger_skills=[old_command],
        )
        loop._auto_loaded_skills.add("old-skill")

        loop.set_auto_trigger_skills([new_command])

        assert loop._auto_trigger_skills == [new_command]
        assert loop._auto_loaded_skills == {"old-skill"}

    def test_get_provider_messages_converts_strings_and_blocks(self, mock_provider, mock_registry):
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager = MagicMock()
        loop.context_manager.get_context_messages.return_value = [
            AgentMessage(role="user", content="hello"),
            AgentMessage(
                role="assistant",
                content=[
                    TextBlock(text="hi"),
                    ToolUseBlock(
                        id="toolu_1",
                        name="read_file",
                        input={"path": "a.txt"},
                        provider_metadata={
                            "provider": "gemini",
                            "extra_content": {"google": {"thought_signature": "sig"}},
                        },
                    ),
                    RedactedThinkingBlock(
                        data="opaque",
                        provider_metadata={"provider": "anthropic", "data": "opaque"},
                    ),
                ],
            ),
        ]

        messages = loop._get_provider_messages()

        assert len(messages) == 2
        assert messages[0].role == "user"
        assert messages[0].content == "hello"
        assert len(messages[1].content) == 3
        assert messages[1].content[1].provider_metadata["provider"] == "gemini"
        assert messages[1].content[2].type == "redacted_thinking"
        assert messages[1].content[2].data == "opaque"

    def test_provider_message_pair_builder_preserves_wire_and_pairs_duplicate_ids_by_occurrence(
        self, mock_provider, mock_registry
    ):
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        aliyun_http = {
            "contract_version": "aliyun_body_v1",
            "product": "Ecs",
            "version": "2014-05-26",
            "action": "DescribeInstances",
            "status": 200,
            "status_class": "2xx",
            "response_mode": "json",
            "body_format": "json",
            "headers_present": True,
            "body_present": True,
            "content_type_present": True,
            "size_present": True,
            "content_encoding_present": False,
            "headers_nonempty": True,
            "header_count": 1,
            "content_state": "inline_final",
            "unknown": "drop-me",
        }
        messages = [
            AgentMessage(role="user", content="hello"),
            AgentMessage(
                role="assistant",
                content=[
                    ThinkingBlock(thinking="reasoning", provider_metadata={"signature": "sig"}),
                    RedactedThinkingBlock(data="opaque", provider_metadata={"provider": "anthropic"}),
                    TextBlock(text="first"),
                    ImageBlock(media_type="image/png", data="base64-image"),
                    ToolUseBlock(id="reused", name="aliyun_api", input={"action": "DescribeInstances"}),
                ],
            ),
            AgentMessage(
                role="user",
                content=[
                    ToolResultBlock(
                        tool_use_id="reused",
                        content='{"Instances":[]}',
                        metadata={"aliyun_http": aliyun_http},
                    )
                ],
            ),
            AgentMessage(
                role="assistant",
                content=[ToolUseBlock(id="reused", name="bash", input={"command": "pwd"})],
            ),
            AgentMessage(
                role="user",
                content=[ToolResultBlock(tool_use_id="reused", content="/tmp/project")],
            ),
        ]
        loop.context_manager = MagicMock()
        loop.context_manager.get_context_messages.return_value = messages

        expected_provider_messages = loop._get_provider_messages()
        provider_messages, telemetry_messages = loop._get_provider_messages_with_telemetry()

        assert provider_messages == expected_provider_messages
        assert provider_messages[2].content[0].provider_metadata == {}
        assert "aliyun_http" not in repr(provider_messages)
        first_result = telemetry_messages[2].content[0]
        second_result = telemetry_messages[4].content[0]
        assert first_result.name == "aliyun_api"
        assert first_result.metadata["aliyun_http"]["status"] == 200
        assert "unknown" not in first_result.metadata["aliyun_http"]
        assert second_result.name == "bash"
        assert second_result.metadata == {}

    @pytest.mark.asyncio
    async def test_stream_provider_calls_sync_stream_factory_inside_full_business_scope(self, mock_registry):
        captured = []

        class ProviderManagerSpy:
            def stream(self, messages, system, tools=None, telemetry_messages=None):
                captured.append((get_span_attributes(), telemetry_messages))

                async def events():
                    yield TextDeltaEvent(text="ok")

                return events()

        sidecar = [SimpleNamespace(role="user", content="hello")]
        loop = AgentLoop(
            provider_manager=ProviderManagerSpy(),
            system_prompt="test",
            tool_registry=mock_registry,
            pipeline_mode=True,
            telemetry_attributes={PipelineAttr.NAME: "selling", PipelineAttr.STEP_ID: "validate"},
        )

        events = [
            event
            async for event in loop._stream_provider(
                messages=[],
                system="test",
                tools=None,
                telemetry_messages=sidecar,
            )
        ]

        assert events == [TextDeltaEvent(text="ok")]
        assert captured == [
            (
                {
                    "iac_code.mode": "pipeline",
                    PipelineAttr.NAME: "selling",
                    PipelineAttr.STEP_ID: "validate",
                },
                sidecar,
            )
        ]
        assert get_span_attributes() == {}

    def test_apply_context_modifier(self, mock_provider, mock_registry):
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        loop._apply_context_modifier(
            lambda ctx: {
                "allowed_tool_rules": ["read:*"],
                "model_override": "o3",
                "effort_override": "high",
            }
        )

        assert loop._allowed_tool_rules == ["read:*"]
        assert loop._model_override == "o3"
        assert loop._effort_override == "high"


@pytest.mark.asyncio
class TestAgentLoopStreaming:
    async def test_known_provider_error_is_not_replaced_by_empty_response(self, mock_provider, mock_registry):
        from iac_code.types.stream_events import ErrorEvent

        async def fake_stream(messages, system, tools=None, max_tokens=8192):
            yield ErrorEvent(error="provider-specific-error", is_retryable=False)
            yield MessageEndEvent(stop_reason="stream_error", usage=Usage(output_tokens=23, reported=True))

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        events = [event async for event in loop.run_streaming("question")]
        assert [event.error for event in events if event.type == "error"] == ["provider-specific-error"]
        assert events[-1].stop_reason == "stream_error"
        assert events[-1].usage.output_tokens == 23

    @pytest.mark.parametrize("finish_reason", ["stop", "length", None])
    async def test_reasoning_only_provider_response_fails_without_replay(self, mock_registry, tmp_path, finish_reason):
        from iac_code.providers.dashscope_provider import DashScopeProvider
        from iac_code.providers.manager import ProviderManager
        from iac_code.services.session_usage import SessionUsageStore
        from tests.providers._fakes import FakeOpenAIClient, ns

        usage = ns(prompt_tokens=28371, completion_tokens=8192)
        client = FakeOpenAIClient(
            stream_chunks=[
                ns(
                    usage=None,
                    choices=[
                        ns(
                            finish_reason=None,
                            delta=ns(content=None, tool_calls=None, reasoning_content="reasoning"),
                        )
                    ],
                ),
                ns(
                    usage=usage,
                    choices=[ns(finish_reason=finish_reason, delta=ns(content=None, tool_calls=None))],
                ),
            ]
        )
        provider = DashScopeProvider(model="deepseek-v4-flash-0731", client=client, effort="high")
        with patch("iac_code.providers.manager.create_provider", return_value=provider):
            manager = ProviderManager(model="deepseek-v4-flash-0731", credentials={"dashscope": "fake"})
        loop = AgentLoop(
            provider_manager=manager,
            system_prompt="test",
            tool_registry=mock_registry,
            cwd=str(tmp_path),
            session_id="empty-response",
            session_usage_store=SessionUsageStore(projects_dir=tmp_path / "projects"),
        )
        loop._tool_executor.execute_batch = AsyncMock()

        events = [event async for event in loop.run_streaming("approved operation")]

        errors = [event for event in events if event.type == "error"]
        assert len(errors) == 1
        ending = next(event for event in reversed(events) if isinstance(event, MessageEndEvent))
        if finish_reason == "length":
            assert errors[0].i18n_message_id == (
                "The model reached its output token limit. Try splitting the task into smaller steps."
            )
            assert ending.stop_reason == "max_tokens"
            assert any(isinstance(event, TombstoneEvent) for event in events)
        else:
            assert errors[0].error == "provider_response_empty"
            assert ending.stop_reason == "stream_error"
        assert errors[0].is_retryable is False
        assert ending.usage.input_tokens == 28371
        assert ending.usage.output_tokens == 8192
        assert ending.usage.usage_reported is True
        assert len(client.chat.completions.calls) == 1
        assert client.chat.completions.calls[0]["stream"] is True
        assert "max_tokens" not in client.chat.completions.calls[0]
        assert "max_completion_tokens" not in client.chat.completions.calls[0]
        assert manager.get_model_name() == "deepseek-v4-flash-0731"
        loop._tool_executor.execute_batch.assert_not_awaited()
        assert not any(message.role == "assistant" for message in loop.context_manager.get_messages())
        assert loop.get_session_usage().has_recorded_usage is True

    @pytest.mark.parametrize("output", ["none", "whitespace", "metadata", "partial_tool"])
    async def test_empty_terminal_stream_is_not_successful(self, mock_provider, mock_registry, output):
        calls = []

        async def fake_stream(messages, system, tools=None, max_tokens=8192):
            calls.append(messages)
            yield MessageStartEvent(message_id="m1")
            if output == "whitespace":
                yield TextDeltaEvent(text=" \n\t")
            elif output == "metadata":
                yield ThinkingDeltaEvent(text="", provider_metadata={"signature": "opaque"})
            elif output == "partial_tool":
                yield ToolUseStartEvent(tool_use_id="partial", name="read_file")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._tool_executor.execute_batch = AsyncMock()

        events = [event async for event in loop.run_streaming("question")]

        assert len(calls) == 1
        assert [event.error for event in events if event.type == "error"] == ["provider_response_empty"]
        assert events[-1].stop_reason == "stream_error"
        loop._tool_executor.execute_batch.assert_not_awaited()

    async def test_reasoning_followed_by_text_preserves_terminal_reason(self, mock_provider, mock_registry):
        calls = []

        async def fake_stream(messages, system, tools=None, max_tokens=8192):
            calls.append(messages)
            if len(calls) > 1:
                yield MessageStartEvent(message_id="m2")
                yield TextDeltaEvent(text="completed answer")
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())
                return
            yield MessageStartEvent(message_id="m1")
            yield ThinkingDeltaEvent(text="reasoning")
            yield TextDeltaEvent(text="partial answer")
            yield MessageEndEvent(stop_reason="max_tokens", usage=Usage(output_tokens=8192, reported=True))

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        events = [event async for event in loop.run_streaming("question")]

        assert not any(event.type == "error" for event in events)
        endings = [event for event in events if isinstance(event, MessageEndEvent)]
        assert [event.stop_reason for event in endings] == ["max_tokens", "end_turn"]
        assert endings[0].usage.output_tokens == 8192
        assert len(calls) == 2

    async def test_provider_stream_can_close_from_a_different_asyncio_context(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            assert get_span_attributes()[PipelineAttr.NAME] == "selling"
            yield TextDeltaEvent(text="Hello!")

        mock_provider.stream = fake_stream
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            pipeline_mode=True,
            telemetry_attributes={PipelineAttr.NAME: "selling"},
        )

        stream = loop._stream_provider(messages=[], system="test", tools=None)
        assert await anext(stream) == TextDeltaEvent(text="Hello!")
        await asyncio.create_task(stream.aclose())

        assert get_span_attributes() == {}

    async def test_text_only(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="Hello!")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        events = [e async for e in loop.run_streaming("Hi")]
        types = [e.type for e in events]
        assert "text_delta" in types

    async def test_entry_ttft_uses_first_non_empty_thinking_delta_and_keeps_scope(
        self,
        mock_provider,
        mock_registry,
    ):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield ThinkingDeltaEvent(text="", provider_metadata={"signature": "opaque"})
            yield ThinkingDeltaEvent(text="reasoning")
            yield TextDeltaEvent(text="answer")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class CapturedSpan:
            def __init__(self, name, attrs):
                self.name = name
                self.attrs = dict(attrs or {})

            def set_attribute(self, key, value):
                self.attrs[key] = value

        class CapturedContext:
            def __init__(self, span):
                self.span = span

            def __enter__(self):
                return self.span

            def __exit__(self, exc_type, exc, traceback):
                return False

        captured = []

        def capture_span(name, attrs=None):
            span = CapturedSpan(name, attrs)
            captured.append(span)
            return CapturedContext(span)

        mock_provider.stream = fake_stream
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            pipeline_mode=True,
            telemetry_attributes={
                PipelineAttr.NAME: "selling",
                PipelineAttr.STEP_ID: "intent_parsing",
            },
        )

        with (
            patch("iac_code.services.telemetry.start_span", side_effect=capture_span),
            patch("iac_code.services.telemetry.get_session_id", return_value="sess"),
            patch("iac_code.services.telemetry.get_user_id", return_value="user"),
            patch("iac_code.services.telemetry.log_event"),
            patch("iac_code.services.telemetry.add_metric"),
        ):
            events = [event async for event in loop.run_streaming("Hi")]

        assert [event.type for event in events] == [
            "message_start",
            "thinking_delta",
            "text_delta",
            "message_end",
        ]
        entry_span = next(span for span in captured if span.name == Spans.ENTRY)
        assert entry_span.attrs[GenAiAttr.USER_TIME_TO_FIRST_TOKEN] >= 0
        assert (
            entry_span.attrs[GenAiAttr.RESPONSE_TIME_TO_FIRST_TOKEN]
            == entry_span.attrs[GenAiAttr.USER_TIME_TO_FIRST_TOKEN]
        )
        assert entry_span.attrs[IacCodeAttr.MODE] == "pipeline"
        assert entry_span.attrs[PipelineAttr.NAME] == "selling"
        assert entry_span.attrs[PipelineAttr.STEP_ID] == "intent_parsing"

    async def test_opaque_thinking_metadata_round_trips_through_context(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield ThinkingDeltaEvent(text="reasoning", block_index=0)
            yield ThinkingDeltaEvent(
                text="",
                block_index=0,
                provider_metadata={"provider": "anthropic", "signature": "signed-"},
            )
            yield ThinkingDeltaEvent(
                text="",
                block_index=0,
                provider_metadata={"provider": "anthropic", "signature": "thinking"},
            )
            yield ThinkingDeltaEvent(
                text="",
                block_index=1,
                block_type="redacted_thinking",
                provider_metadata={"provider": "anthropic", "data": "encrypted-thinking"},
            )
            yield TextDeltaEvent(text="answer")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        events = [event async for event in loop.run_streaming("question")]

        exposed_thinking = [event.text for event in events if isinstance(event, ThinkingDeltaEvent)]
        assert exposed_thinking == ["reasoning"]

        assistant = next(message for message in loop.context_manager.get_messages() if message.role == "assistant")
        assert assistant.content[0].thinking == "reasoning"
        assert assistant.content[0].provider_metadata == {
            "provider": "anthropic",
            "signature": "signed-thinking",
        }
        assert assistant.content[1].type == "redacted_thinking"
        assert assistant.content[1].data == "encrypted-thinking"

        provider_assistant = next(message for message in loop._get_provider_messages() if message.role == "assistant")
        assert provider_assistant.content[0].provider_metadata["signature"] == "signed-thinking"
        assert provider_assistant.content[1].data == "encrypted-thinking"

    async def test_tool_provider_metadata_reaches_next_provider_turn(self, mock_provider, mock_registry):
        captured_messages = []
        provider_metadata = {
            "provider": "gemini",
            "extra_content": {"google": {"thought_signature": "signed-thought"}},
        }

        async def fake_stream(messages, system, tools=None):
            captured_messages.append(messages)
            yield MessageStartEvent(message_id=f"m{len(captured_messages)}")
            if len(captured_messages) == 1:
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
                yield ToolUseEndEvent(
                    tool_use_id="toolu_1",
                    name="read_file",
                    input={"path": "a.txt"},
                    provider_metadata=provider_metadata,
                )
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return
            yield TextDeltaEvent(text="done")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._tool_executor.execute_batch = AsyncMock(return_value=[ToolResult(content="file", is_error=False)])

        _ = [event async for event in loop.run_streaming("read")]

        assistant = next(message for message in captured_messages[1] if message.role == "assistant")
        tool_use = next(block for block in assistant.content if block.type == "tool_use")
        assert tool_use.provider_metadata == provider_metadata

    async def test_tool_end_event_corrects_fragmentary_start_name(self, mock_provider, mock_registry):
        captured_messages = []

        async def fake_stream(messages, system, tools=None):
            captured_messages.append(messages)
            yield MessageStartEvent(message_id=f"m{len(captured_messages)}")
            if len(captured_messages) == 1:
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_")
                yield ToolUseEndEvent(
                    tool_use_id="toolu_1",
                    name="read_file",
                    input={"path": "a.txt"},
                )
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return
            yield TextDeltaEvent(text="done")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._tool_executor.execute_batch = AsyncMock(return_value=[ToolResult(content="file", is_error=False)])

        _ = [event async for event in loop.run_streaming("read")]

        assistant = next(message for message in captured_messages[1] if message.role == "assistant")
        tool_use = next(block for block in assistant.content if block.type == "tool_use")
        assert tool_use.name == "read_file"

    async def test_run_returns_text(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="Hello!")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        result = await loop.run("Hi")
        assert result == "Hello!"

    async def test_memory_recall_is_hidden_context_message(self, mock_provider, mock_registry):
        captured_messages = []

        async def fake_stream(messages, system, tools=None):
            captured_messages.append(messages)
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRecallService:
            def __init__(self):
                self.queries: list[str] = []
                self.surfaced: set[str] = set()
                self.replaced: list[set[str]] = []

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                self.queries.append(user_input)

                async def recall():
                    return MemoryRecallResult(
                        content="# Recalled Memory\nFreeze on 2026-06-15",
                        selected_files=["topic.md"],
                    )

                return MemoryRecallPrefetch(asyncio.create_task(recall()))

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.update(filenames)

            def replace_surfaced_files(self, filenames):
                self.replaced.append(set(filenames))

        class FakeSessionStorage:
            def __init__(self):
                self.messages = []

            def append(self, cwd, session_id, message, git_branch=None):
                self.messages.append(message)

        mock_provider.stream = fake_stream
        recall_service = FakeRecallService()
        storage = FakeSessionStorage()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            session_storage=storage,
            memory_recall_service=recall_service,
        )

        events = [event async for event in loop.run_streaming("what is the deadline?")]

        assert any(isinstance(event, MessageEndEvent) for event in events)
        assert recall_service.queries == ["what is the deadline?"]
        assert captured_messages[0][-1].role == "user"
        assert "Relevant persistent memories recalled for this conversation" in captured_messages[0][-1].content
        assert "Freeze on 2026-06-15" in captured_messages[0][-1].content
        assert recall_service.surfaced == {"topic.md"}
        assert any(message.metadata.get("type") == "recalled_memory" for message in storage.messages)
        assert any("Freeze on 2026-06-15" in str(message.content) for message in storage.messages)
        assert not hasattr(loop, "_current_recalled_memory_content") or loop._current_recalled_memory_content == ""

    async def test_recalled_memory_persists_and_suppresses_duplicate_in_future_turn(self, mock_provider, mock_registry):
        captured_messages = []

        async def fake_stream(messages, system, tools=None):
            captured_messages.append(messages)
            yield MessageStartEvent(message_id=f"m{len(captured_messages)}")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRecallService:
            def __init__(self):
                self.queries: list[str] = []
                self.surfaced: set[str] = set()

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                if "ros-yaml.md" in self.surfaced:
                    return None
                self.queries.append(user_input)

                async def recall():
                    return MemoryRecallResult(
                        content="# Recalled Memory\nUse YAML for ROS templates",
                        selected_files=["ros-yaml.md"],
                    )

                return MemoryRecallPrefetch(asyncio.create_task(recall()))

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.update(filenames)

        mock_provider.stream = fake_stream
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )

        await loop.run("what format should I use?")
        await loop.run("what format should I use?")

        assert recall_service.queries == ["what format should I use?"]
        assert "Use YAML for ROS templates" in str(captured_messages[0])
        assert "Use YAML for ROS templates" in str(captured_messages[1])

    async def test_manual_compaction_resyncs_recalled_memory_suppression(self, mock_provider, mock_registry):
        class FakeRecallService:
            def __init__(self):
                self.surfaced: set[str] = set()

            def mark_files_surfaced(self, filenames):
                self.surfaced.update(filenames)

            def get_stats_snapshot(self):
                return {"last_status": "skipped"}

        async def fake_complete(messages, system):
            return SimpleNamespace(text="summary", usage=Usage(input_tokens=1, output_tokens=1))

        recall_service = FakeRecallService()
        mock_provider.complete = fake_complete
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.get_messages.return_value = [SimpleNamespace(role="user")]
        loop.context_manager.build_compaction_prompt.return_value = "compact me"
        loop.context_manager.apply_compaction.return_value = (1200, 400)
        loop.context_manager.get_surfaced_memory_files.return_value = {"recent.md"}

        result = await loop.compact()

        assert result.status == "success"
        assert recall_service.surfaced == {"recent.md"}

    async def test_memory_recall_usage_is_recorded_in_session_usage(self, mock_provider, mock_registry, tmp_path):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage(input_tokens=10, output_tokens=5))

        class FakeRecallService:
            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                async def recall():
                    return MemoryRecallResult(
                        content="",
                        selected_files=[],
                        usage=Usage(input_tokens=4, output_tokens=1, cache_read_input_tokens=2),
                    )

                return MemoryRecallPrefetch(asyncio.create_task(recall()))

            def get_stats_snapshot(self):
                return {"last_status": "success"}

        from iac_code.services.session_usage import SessionUsageStore

        mock_provider.stream = fake_stream
        store = SessionUsageStore(projects_dir=tmp_path)
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="recall-usage-session",
            cwd="/tmp/status-project",
            session_usage_store=store,
            memory_recall_service=FakeRecallService(),
        )

        await loop.run("Hi")

        totals = loop.get_session_usage()
        assert totals.input_tokens == 14
        assert totals.output_tokens == 6
        assert totals.cache_read_input_tokens == 2
        assert totals.recorded_events == 2
        assert store.load("/tmp/status-project", "recall-usage-session").total_tokens == 20

    async def test_slow_memory_prefetch_does_not_block_provider_call_and_is_cancelled_after_turn(
        self, mock_provider, mock_registry
    ):
        recall_can_finish = asyncio.Event()

        class FakeRecallService:
            def __init__(self):
                self.cancelled = False
                self.surfaced: list[str] = []

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                async def recall():
                    await recall_can_finish.wait()
                    return MemoryRecallResult(content="# Recalled Memory\nlate", selected_files=["late.md"])

                return MemoryRecallPrefetch(
                    asyncio.create_task(recall()),
                    on_cancel=lambda: setattr(self, "cancelled", True),
                )

            def get_stats_snapshot(self):
                return {"last_status": "cancelled"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.extend(filenames)

        captured_messages = []

        async def fake_stream(messages, system, tools=None):
            captured_messages.append(messages)
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )

        events = [event async for event in loop.run_streaming("fast answer")]

        assert any(isinstance(event, MessageEndEvent) for event in events)
        assert all("# Recalled Memory" not in str(message.content) for message in captured_messages[0])
        assert recall_service.cancelled is True

        recall_can_finish.set()
        for _ in range(5):
            await asyncio.sleep(0)

        assert not any(
            "# Recalled Memory\nlate" in str(message.content) for message in loop.context_manager.get_messages()
        )
        assert recall_service.surfaced == []

    async def test_finished_turn_cancels_only_its_own_memory_prefetch(self, mock_provider, mock_registry):
        slow_stream_started = asyncio.Event()
        slow_stream_can_finish = asyncio.Event()

        class FakeRecallService:
            def __init__(self):
                self.cancelled: list[str] = []

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                async def recall():
                    await asyncio.Event().wait()
                    return MemoryRecallResult(content="# Recalled Memory\nunused", selected_files=["unused.md"])

                return MemoryRecallPrefetch(
                    asyncio.create_task(recall()),
                    on_cancel=lambda: self.cancelled.append(user_input),
                )

            def get_stats_snapshot(self):
                return {"last_status": "cancelled"}

        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1
            yield MessageStartEvent(message_id=f"m{call_count}")
            if call_count == 1:
                slow_stream_started.set()
                await slow_stream_can_finish.wait()
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )

        slow_task = asyncio.create_task(loop.run("slow turn"))
        await slow_stream_started.wait()
        await loop.run("fast turn")

        assert recall_service.cancelled == ["fast turn"]

        slow_stream_can_finish.set()
        await slow_task

        assert recall_service.cancelled == ["fast turn", "slow turn"]

    async def test_discarded_completed_memory_prefetch_records_usage_without_injection(
        self, mock_provider, mock_registry, tmp_path
    ):
        from iac_code.memory.recall import MemoryRecallResult
        from iac_code.services.session_usage import SessionUsageStore

        class FakeMemoryPrefetch:
            def __init__(self):
                self.finished = False
                self.cancelled = False

            def done(self):
                return self.finished

            def result(self):
                return MemoryRecallResult(
                    content="# Recalled Memory\nlate",
                    selected_files=["late.md"],
                    usage=Usage(input_tokens=4, output_tokens=1, cache_read_input_tokens=2),
                )

            def cancel(self):
                self.cancelled = True

        class FakeRecallService:
            def __init__(self):
                self.prefetch = FakeMemoryPrefetch()
                self.surfaced: list[str] = []

            def start_prefetch(self, user_input):
                return self.prefetch

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.extend(filenames)

        recall_service = FakeRecallService()

        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            recall_service.prefetch.finished = True
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage(input_tokens=10, output_tokens=5))

        mock_provider.stream = fake_stream
        store = SessionUsageStore(projects_dir=tmp_path)
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            session_id="discarded-recall-usage",
            cwd="/tmp/status-project",
            session_usage_store=store,
            memory_recall_service=recall_service,
        )

        await loop.run("fast answer")

        totals = loop.get_session_usage()
        assert totals.input_tokens == 14
        assert totals.output_tokens == 6
        assert totals.cache_read_input_tokens == 2
        assert totals.recorded_events == 2
        assert recall_service.prefetch.cancelled is False
        assert recall_service.surfaced == []
        assert not any(
            "# Recalled Memory\nlate" in str(message.content) for message in loop.context_manager.get_messages()
        )

    async def test_ready_memory_prefetch_injects_at_next_provider_round(self, mock_provider, mock_registry):
        recall_can_finish = asyncio.Event()
        captured_messages = []

        class FakeRecallService:
            def __init__(self):
                self.surfaced: set[str] = set()

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                async def recall():
                    await recall_can_finish.wait()
                    return MemoryRecallResult(
                        content="# Recalled Memory\nUse YAML for ROS templates",
                        selected_files=["ros-yaml.md"],
                    )

                return MemoryRecallPrefetch(asyncio.create_task(recall()))

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.update(filenames)

        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1
            captured_messages.append(messages)
            if call_count == 1:
                yield MessageStartEvent(message_id="m1")
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
                yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_file", input={"path": "a.txt"})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return

            yield MessageStartEvent(message_id="m2")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        async def execute_batch(requests, context):
            recall_can_finish.set()
            return [ToolResult(content="file content", is_error=False)]

        mock_provider.stream = fake_stream
        mock_registry.get.return_value = None
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )
        loop._tool_executor.execute_batch = execute_batch

        await loop.run("what format should I use?")

        assert "# Recalled Memory" not in str(captured_messages[0])
        assert "Use YAML for ROS templates" in str(captured_messages[1])
        assert recall_service.surfaced == {"ros-yaml.md"}

    async def test_late_memory_recall_is_not_persisted_for_matching_next_turn(self, mock_provider, mock_registry):
        captured_messages = []

        async def fake_stream(messages, system, tools=None):
            captured_messages.append(messages)
            yield MessageStartEvent(message_id="m1")
            await asyncio.sleep(0.02)
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRecallService:
            def __init__(self):
                self.queries: list[str] = []
                self.surfaced: set[str] = set()

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                if "ros-yaml.md" in self.surfaced:
                    return None
                self.queries.append(user_input)

                async def recall():
                    await asyncio.sleep(0.01)
                    return MemoryRecallResult(
                        content="# Recalled Memory\nUse YAML for ROS templates",
                        selected_files=["ros-yaml.md"],
                    )

                return MemoryRecallPrefetch(asyncio.create_task(recall()))

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.update(filenames)

        mock_provider.stream = fake_stream
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )

        await loop.run("what format should I use?")
        await loop.run("what format should I use?")
        await loop.run("what format should I use?")

        assert recall_service.queries == [
            "what format should I use?",
            "what format should I use?",
            "what format should I use?",
        ]
        assert "# Recalled Memory" not in str(captured_messages[0])
        assert "Use YAML for ROS templates" not in str(captured_messages[1])
        assert "Use YAML for ROS templates" not in str(captured_messages[2])
        assert recall_service.surfaced == set()

    async def test_late_memory_recall_is_not_persisted_after_different_next_turn(self, mock_provider, mock_registry):
        captured_messages = []

        async def fake_stream(messages, system, tools=None):
            captured_messages.append(messages)
            yield MessageStartEvent(message_id="m1")
            await asyncio.sleep(0.02)
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRecallService:
            def __init__(self):
                self.queries: list[str] = []
                self.surfaced: set[str] = set()

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                if user_input == "different question" or "ros-yaml.md" in self.surfaced:
                    return None
                self.queries.append(user_input)

                async def recall():
                    await asyncio.sleep(0.01)
                    return MemoryRecallResult(
                        content="# Recalled Memory\nUse YAML for ROS templates",
                        selected_files=["ros-yaml.md"],
                    )

                return MemoryRecallPrefetch(asyncio.create_task(recall()))

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.update(filenames)

        mock_provider.stream = fake_stream
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )

        await loop.run("what format should I use?")
        await loop.run("different question")
        await loop.run("what format should I use?")

        assert recall_service.queries == ["what format should I use?", "what format should I use?"]
        assert "Use YAML for ROS templates" not in str(captured_messages[1])
        assert "Use YAML for ROS templates" not in str(captured_messages[2])
        assert recall_service.surfaced == set()

    async def test_previous_turn_recall_completing_during_next_turn_is_not_persisted(
        self, mock_provider, mock_registry
    ):
        first_recall_can_finish = asyncio.Event()
        second_stream_started = asyncio.Event()
        second_stream_can_finish = asyncio.Event()
        captured_messages = []

        async def fake_stream(messages, system, tools=None):
            captured_messages.append(messages)
            yield MessageStartEvent(message_id="m1")
            if len(captured_messages) == 2:
                second_stream_started.set()
                await second_stream_can_finish.wait()
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRecallService:
            def __init__(self):
                self.queries: list[str] = []
                self.surfaced: set[str] = set()

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                self.queries.append(user_input)

                async def recall():
                    if user_input == "first":
                        await first_recall_can_finish.wait()
                        return MemoryRecallResult(
                            content="# Recalled Memory\nUse YAML for ROS templates",
                            selected_files=["ros-yaml.md"],
                        )
                    return MemoryRecallResult(content="", selected_files=[])

                return MemoryRecallPrefetch(asyncio.create_task(recall()))

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.update(filenames)

            def replace_surfaced_files(self, filenames):
                self.surfaced = set(filenames)

        mock_provider.stream = fake_stream
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )

        await loop.run("first")
        second_run = asyncio.create_task(loop.run("second"))
        await second_stream_started.wait()
        first_recall_can_finish.set()
        for _ in range(5):
            await asyncio.sleep(0)
            if recall_service.surfaced:
                break
        assert recall_service.surfaced == set()

        second_stream_can_finish.set()
        await second_run
        await loop.run("third")

        assert recall_service.surfaced == set()
        assert "Use YAML for ROS templates" not in str(captured_messages[1])
        assert "Use YAML for ROS templates" not in str(captured_messages[2])

    async def test_cancelled_turn_discards_pending_memory_prefetch(self, mock_provider, mock_registry):
        recall_can_finish = asyncio.Event()
        stream_started = asyncio.Event()
        stream_can_finish = asyncio.Event()

        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            stream_started.set()
            await stream_can_finish.wait()
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRecallService:
            def __init__(self):
                self.cancelled = False
                self.surfaced: list[str] = []

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                async def recall():
                    await recall_can_finish.wait()
                    return MemoryRecallResult(
                        content="# Recalled Memory\nDiscard cancelled turn context",
                        selected_files=["cancelled.md"],
                    )

                return MemoryRecallPrefetch(
                    asyncio.create_task(recall()),
                    on_cancel=lambda: setattr(self, "cancelled", True),
                )

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.extend(filenames)

        mock_provider.stream = fake_stream
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="base system",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )

        async def consume():
            async for _event in loop.run_streaming("cancel this turn"):
                pass

        task = asyncio.create_task(consume())
        await stream_started.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        recall_can_finish.set()
        stream_can_finish.set()
        for _ in range(5):
            await asyncio.sleep(0)

        assert recall_service.cancelled is True
        assert recall_service.surfaced == []
        assert not any(
            getattr(message, "metadata", {}).get("type") == "recalled_memory"
            for message in loop.context_manager.get_messages()
        )

    async def test_cancelled_tool_execution_cancels_execute_batch(self, mock_provider, mock_registry):
        execute_started = asyncio.Event()
        execute_cancelled = asyncio.Event()
        execute_released = asyncio.Event()

        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
            yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_file", input={"path": "a.txt"})
            yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

        async def execute_batch(requests, context):
            execute_started.set()
            try:
                await execute_released.wait()
            except asyncio.CancelledError:
                execute_cancelled.set()
                raise
            return [ToolResult(content="late result", is_error=False)]

        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [SimpleNamespace(name="read_file", description="Read", input_schema={})]
        mock_registry.get.return_value = None
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._tool_executor.execute_batch = execute_batch

        async def consume():
            async for _event in loop.run_streaming("Hi"):
                pass

        task = asyncio.create_task(consume())
        await asyncio.wait_for(execute_started.wait(), timeout=1)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

        try:
            await asyncio.wait_for(execute_cancelled.wait(), timeout=0.1)
        finally:
            execute_released.set()

    async def test_system_prompt_refresher_updates_each_provider_round_and_tools(self, mock_provider, mock_registry):
        captured_systems: list[str] = []

        class PromptAwareTool:
            name = "read_file"
            description = "Read"
            input_schema = {}

            def __init__(self):
                self.prompts: list[str] = []

            def set_system_prompt(self, system_prompt: str) -> None:
                self.prompts.append(system_prompt)

        tool = PromptAwareTool()

        def refresh_prompt():
            return "fresh-1" if not captured_systems else "fresh-2"

        async def fake_stream(messages, system, tools=None):
            captured_systems.append(system)
            if len(captured_systems) == 1:
                yield MessageStartEvent(message_id="m1")
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
                yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_file", input={"path": "a.txt"})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return

            yield MessageStartEvent(message_id="m2")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [tool]
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="stale",
            tool_registry=mock_registry,
            system_prompt_refresher=refresh_prompt,
        )
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(content="processed result")
        loop._tool_executor.execute_batch = AsyncMock(return_value=[ToolResult(content="raw result", is_error=False)])

        await loop.run("Hi")

        assert captured_systems == ["fresh-1", "fresh-2"]
        assert tool.prompts[-1] == "fresh-2"
        assert loop.context_manager.system_prompt == "fresh-2"

    async def test_records_non_zero_message_end_usage(self, mock_provider, mock_registry, tmp_path):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="Hello!")
            yield MessageEndEvent(
                stop_reason="end_turn",
                usage=Usage(
                    input_tokens=10,
                    output_tokens=5,
                    cache_read_input_tokens=3,
                    cache_creation_input_tokens=2,
                ),
            )

        from iac_code.services.session_usage import SessionUsageStore

        mock_provider.stream = fake_stream
        store = SessionUsageStore(projects_dir=tmp_path)
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="usage-session",
            cwd="/tmp/status-project",
            session_usage_store=store,
        )

        events = [e async for e in loop.run_streaming("Hi")]

        assert any(isinstance(e, MessageEndEvent) for e in events)
        totals = loop.get_session_usage()
        assert totals.input_tokens == 10
        assert totals.output_tokens == 5
        assert totals.cache_read_input_tokens == 3
        assert totals.cache_creation_input_tokens == 2
        assert totals.recorded_events == 1
        assert store.load("/tmp/status-project", "usage-session").total_tokens == 15

    async def test_records_usage_with_runtime_provider_key(self, mock_provider, mock_registry, tmp_path, monkeypatch):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="Hello!")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage(input_tokens=10, output_tokens=5))

        from iac_code.services.session_usage import SessionUsageStore

        monkeypatch.setattr("iac_code.config.get_active_provider_key", lambda: "openai")
        mock_provider.stream = fake_stream
        mock_provider.get_provider_key.return_value = "dashscope_token_plan"
        mock_provider.get_model_name.return_value = "runtime-model"
        store = SessionUsageStore(projects_dir=tmp_path)
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="runtime-session",
            cwd="/tmp/status-project",
            session_usage_store=store,
        )

        await loop.run("Hi")

        row = store.path_for("/tmp/status-project", "runtime-session").read_text(encoding="utf-8")
        assert '"provider": "dashscope_token_plan"' in row
        assert '"model": "runtime-model"' in row

    async def test_records_usage_from_multiple_model_calls_in_one_prompt(self, mock_provider, mock_registry, tmp_path):
        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                yield MessageStartEvent(message_id="m1")
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
                yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_file", input={"path": "a.txt"})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage(input_tokens=10, output_tokens=5))
                return

            yield MessageStartEvent(message_id="m2")
            yield TextDeltaEvent(text="After tool")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage(input_tokens=7, output_tokens=3))

        from iac_code.services.session_usage import SessionUsageStore

        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [SimpleNamespace(name="read_file", description="Read", input_schema={})]
        store = SessionUsageStore(projects_dir=tmp_path)
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="multi-call-session",
            cwd="/tmp/status-project",
            session_usage_store=store,
        )
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(content="processed result")
        loop._tool_executor.execute_batch = AsyncMock(return_value=[ToolResult(content="raw result", is_error=False)])

        events = [e async for e in loop.run_streaming("Hi")]

        assert call_count == 2
        assert any(isinstance(e, ToolResultEvent) for e in events)
        totals = loop.get_session_usage()
        assert totals.input_tokens == 17
        assert totals.output_tokens == 8
        assert totals.recorded_events == 2
        assert store.load("/tmp/status-project", "multi-call-session").total_tokens == 25

    async def test_queued_input_is_submitted_after_tool_results_before_next_model_call(
        self, mock_provider, mock_registry
    ):
        call_messages = []
        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1
            call_messages.append(messages)
            if call_count == 1:
                yield MessageStartEvent(message_id="m1")
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
                yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_file", input={"path": "a.txt"})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return

            yield MessageStartEvent(message_id="m2")
            yield TextDeltaEvent(text="handled queued input")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        drained = False

        def queued_input_provider():
            nonlocal drained
            if drained:
                return []
            drained = True
            return ["你好"]

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(content="file contents")
        loop._tool_executor.execute_batch = AsyncMock(return_value=[ToolResult(content="raw result", is_error=False)])
        storage = MagicMock()
        loop._session_storage = storage
        loop._cwd = "/tmp/queued-project"
        loop._session_id = "queued-session"

        events = [e async for e in loop.run_streaming("Hi", queued_input_provider=queued_input_provider)]

        assert call_count == 2
        submitted = next(e for e in events if isinstance(e, QueuedInputSubmittedEvent) and e.text == "你好")
        assert submitted.message_id
        queued_message = next(
            call.args[2]
            for call in storage.append.call_args_list
            if call.args[2].role == "user" and call.args[2].content == "你好"
        )
        assert queued_message.metadata["messageId"] == submitted.message_id
        second_call = call_messages[1]
        assert [message.role for message in second_call] == ["user", "assistant", "user", "user"]
        assert second_call[0].content == "Hi"
        assert second_call[2].content[0].type == "tool_result"
        assert second_call[3].content == "你好"

    async def test_queued_input_provider_is_not_drained_without_tool_call(self, mock_provider, mock_registry):
        queued_input_provider = Mock(return_value=["should wait"])

        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="done")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        events = [e async for e in loop.run_streaming("Hi", queued_input_provider=queued_input_provider)]

        assert not any(isinstance(e, QueuedInputSubmittedEvent) for e in events)
        queued_input_provider.assert_not_called()
        user_texts = [message.get_text() for message in loop.context_manager.get_messages() if message.role == "user"]
        assert user_texts == ["Hi"]

    async def test_react_step_span_records_round_output_when_debug_content_enabled(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="final")
            yield TextDeltaEvent(text=" answer")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class CapturedSpan:
            def __init__(self, name, attrs):
                self.name = name
                self.attrs = dict(attrs or {})

            def set_attribute(self, key, value):
                self.attrs[key] = value

        class CapturedContext:
            def __init__(self, span):
                self.span = span

            def __enter__(self):
                return self.span

            def __exit__(self, exc_type, exc, tb):
                return False

        captured = []

        def capture_span(name, attrs=None):
            span = CapturedSpan(name, attrs)
            captured.append(span)
            return CapturedContext(span)

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        with (
            patch("iac_code.services.telemetry.start_span", side_effect=capture_span),
            patch("iac_code.services.telemetry.get_session_id", return_value="sess"),
            patch("iac_code.services.telemetry.get_user_id", return_value="user"),
            patch("iac_code.services.telemetry.log_event"),
            patch("iac_code.services.telemetry.add_metric"),
            patch("iac_code.services.telemetry.config.should_capture_content_on_span", return_value=True),
        ):
            events = [event async for event in loop.run_streaming("Hi")]

        assert any(isinstance(event, MessageEndEvent) for event in events)
        react_span = next(span for span in captured if span.name == "react step")
        output = json.loads(react_span.attrs["gen_ai.output.messages"])
        assert output[0]["parts"][0]["content"] == "final answer"
        assert output[0]["finish_reason"] == "end_turn"

    async def test_does_not_record_zero_message_end_usage(self, mock_provider, mock_registry, tmp_path):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="Hello!")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        from iac_code.services.session_usage import SessionUsageStore

        mock_provider.stream = fake_stream
        store = SessionUsageStore(projects_dir=tmp_path)
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="zero-session",
            cwd="/tmp/status-project",
            session_usage_store=store,
        )

        await loop.run("Hi")

        assert loop.get_session_usage().has_recorded_usage is False
        assert not store.path_for("/tmp/status-project", "zero-session").exists()

    async def test_abnormal_provider_stream_emits_stream_error_end(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="partial")

        mock_provider.stream = fake_stream

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        events = [e async for e in loop.run_streaming("Hi")]

        assert any(isinstance(e, TextDeltaEvent) and e.text == "partial" for e in events)
        assert isinstance(events[-1], MessageEndEvent)
        assert events[-1].stop_reason == "stream_error"
        assert events[-1].usage == Usage()

    async def test_replace_session_reloads_usage_totals(self, mock_provider, mock_registry, tmp_path):
        from iac_code.services.session_usage import SessionUsageStore

        store = SessionUsageStore(projects_dir=tmp_path)
        store.append("/tmp/status-project", "old-session", Usage(input_tokens=1, output_tokens=2))
        store.append("/tmp/status-project", "new-session", Usage(input_tokens=7, output_tokens=8))

        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="old-session",
            cwd="/tmp/status-project",
            session_usage_store=store,
        )

        assert loop.get_session_usage().total_tokens == 3

        loop.replace_session("new-session", resume_messages=None)

        assert loop.session_id == "new-session"
        assert loop.get_session_usage().input_tokens == 7
        assert loop.get_session_usage().output_tokens == 8
        assert loop.get_session_usage().total_tokens == 15

    async def test_replace_session_resets_transcript_usage_store(
        self, mock_provider, mock_registry, tmp_path, monkeypatch
    ):
        from iac_code.services.session_usage import SessionUsageStore

        cwd = "/tmp/status-project"
        monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
        transcript_usage_path = (
            tmp_path / "root-session" / "pipeline" / "transcripts" / "transcript_att_0001" / "usage.jsonl"
        )
        transcript_store = SessionUsageStore(path_provider=lambda _cwd, _session_id: transcript_usage_path)
        transcript_store.append(cwd, "transcript_att_0001", Usage(input_tokens=1, output_tokens=2))
        normal_store = SessionUsageStore()
        normal_store.append(cwd, "normal-session", Usage(input_tokens=7, output_tokens=8))

        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="transcript_att_0001",
            cwd=cwd,
            session_usage_store=transcript_store,
            root_session_id="root-session",
            transcript_id="transcript_att_0001",
            result_storage_dir=tmp_path
            / "root-session"
            / "pipeline"
            / "transcripts"
            / "transcript_att_0001"
            / "tool-results",
            audit_log_path=tmp_path
            / "root-session"
            / "pipeline"
            / "transcripts"
            / "transcript_att_0001"
            / "permission-audit.jsonl",
        )

        assert loop.get_session_usage().total_tokens == 3

        loop.replace_session("normal-session", resume_messages=None)
        loop._record_session_usage(Usage(input_tokens=2, output_tokens=3))

        assert loop.session_id == "normal-session"
        assert loop.get_session_usage().total_tokens == 20
        assert transcript_store.load(cwd, "transcript_att_0001").total_tokens == 3
        assert normal_store.load(cwd, "normal-session").total_tokens == 20

    async def test_replace_session_uses_v2_session_tool_results(self, mock_provider, mock_registry, tmp_path):
        from iac_code.services.session_metadata import (
            SESSION_LAYOUT_VERSION_V2,
            SessionMetadata,
            write_session_metadata,
        )
        from iac_code.services.session_storage import SessionStorage

        cwd = str(tmp_path / "workspace")
        session_storage = SessionStorage(projects_dir=tmp_path / "projects")
        old_session_dir = session_storage.session_dir(cwd, "old-session")
        new_session_dir = session_storage.session_dir(cwd, "new-session")
        write_session_metadata(
            old_session_dir,
            SessionMetadata(session_id="old-session", cwd=cwd, layout_version=SESSION_LAYOUT_VERSION_V2),
        )
        write_session_metadata(
            new_session_dir,
            SessionMetadata(session_id="new-session", cwd=cwd, layout_version=SESSION_LAYOUT_VERSION_V2),
        )
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=session_storage,
            session_id="old-session",
            cwd=cwd,
            result_storage_dir=old_session_dir / "tool-results",
        )

        loop.replace_session("new-session", resume_messages=None)

        assert Path(loop._result_storage._storage_dir) == new_session_dir / "tool-results"

    async def test_refresh_session_usage_reloads_external_usage_totals(self, mock_provider, mock_registry, tmp_path):
        from iac_code.services.session_usage import SessionUsageStore

        store = SessionUsageStore(projects_dir=tmp_path)
        store.append("/tmp/status-project", "usage-session", Usage(input_tokens=1, output_tokens=2))

        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="usage-session",
            cwd="/tmp/status-project",
            session_usage_store=store,
        )

        assert loop.get_session_usage().total_tokens == 3

        store.append(
            "/tmp/status-project",
            "usage-session",
            Usage(input_tokens=7, output_tokens=8, cache_read_input_tokens=4),
        )

        assert loop.get_session_usage().total_tokens == 3
        loop.refresh_session_usage()

        totals = loop.get_session_usage()
        assert totals.input_tokens == 8
        assert totals.output_tokens == 10
        assert totals.cache_read_input_tokens == 4
        assert totals.total_tokens == 18

    async def test_replace_session_resets_memory_recall_stats(self, mock_provider, mock_registry):
        class FakeRecallService:
            def __init__(self):
                self.reset_called = False

            def reset_stats(self):
                self.reset_called = True

            def get_stats_snapshot(self):
                return {"last_status": "success", "total_side_queries": 1}

        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="old-session",
            memory_recall_service=recall_service,
        )

        loop.replace_session("new-session", resume_messages=None)

        assert recall_service.reset_called is True

    async def test_replace_session_clears_last_provider_request_snapshot(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        await loop.run("old prompt")
        assert loop.get_last_provider_request_snapshot()["provider_messages"]

        loop.replace_session("new-session", resume_messages=None)

        assert loop.get_last_provider_request_snapshot() == {}

    async def test_replace_session_clears_conversation_scoped_provider_state(self, mock_provider, mock_registry):
        mock_provider.reset_conversation_state = MagicMock()
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        loop.replace_session("new-session", resume_messages=None)

        mock_provider.reset_conversation_state.assert_called_once_with()

    async def test_reset_clears_last_provider_request_snapshot(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        await loop.run("old prompt")
        assert loop.get_last_provider_request_snapshot()["provider_messages"]

        loop.reset()

        assert loop.get_last_provider_request_snapshot() == {}

    async def test_reset_clears_conversation_scoped_provider_state(self, mock_provider, mock_registry):
        mock_provider.reset_conversation_state = MagicMock()
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)

        loop.reset()

        mock_provider.reset_conversation_state.assert_called_once_with()

    async def test_read_memory_tool_marks_file_as_read_for_recall_dedupe(self, mock_provider, mock_registry):
        class FakeRecallService:
            def __init__(self):
                self.marked: list[str] = []

            def get_stats_snapshot(self):
                return {"last_status": "skipped"}

            def mark_files_read(self, files):
                self.marked.extend(files)

        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                yield MessageStartEvent(message_id="m1")
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_memory")
                yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_memory", input={"name": "project-deadline"})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return

            yield MessageStartEvent(message_id="m2")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        from iac_code.memory.memory_tools import ReadMemoryTool

        recall_service = FakeRecallService()
        read_tool = ReadMemoryTool(MagicMock())
        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [read_tool]
        mock_registry.get.return_value = read_tool
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(content="processed result")
        loop._tool_executor.execute_batch = AsyncMock(
            return_value=[ToolResult(content="memory content", is_error=False)]
        )

        await loop.run("read remembered deadline")

        assert recall_service.marked == ["project-deadline.md"]

    async def test_read_memory_suppresses_completed_prefetch_injection(self, mock_provider, mock_registry):
        recall_can_finish = asyncio.Event()
        captured_messages = []

        class FakeRecallService:
            def __init__(self):
                self.read_files: set[str] = set()

            def start_prefetch(self, user_input):
                from iac_code.memory.recall import MemoryRecallPrefetch, MemoryRecallResult

                async def recall():
                    await recall_can_finish.wait()
                    return MemoryRecallResult(
                        content="# Recalled Memory\nFreeze",
                        selected_files=["project-deadline.md"],
                    )

                return MemoryRecallPrefetch(asyncio.create_task(recall()))

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def mark_files_read(self, files):
                self.read_files.update(files)

            def get_suppressed_files(self):
                return set(self.read_files)

        class FakeSessionStorage:
            def __init__(self):
                self.messages = []

            def append(self, cwd, session_id, message, git_branch=None):
                self.messages.append(message)

        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1
            captured_messages.append(messages)
            if call_count == 1:
                yield MessageStartEvent(message_id="m1")
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_memory")
                yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_memory", input={"name": "project-deadline"})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                recall_can_finish.set()
                return

            yield MessageStartEvent(message_id="m2")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        from iac_code.memory.memory_tools import ReadMemoryTool

        recall_service = FakeRecallService()
        storage = FakeSessionStorage()
        read_tool = ReadMemoryTool(MagicMock())
        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [read_tool]
        mock_registry.get.return_value = read_tool
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=storage,
            memory_recall_service=recall_service,
        )
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(content="processed result")
        loop._tool_executor.execute_batch = AsyncMock(
            return_value=[ToolResult(content="memory content", is_error=False)]
        )

        await loop.run("read remembered deadline")

        assert call_count == 2
        assert recall_service.read_files == {"project-deadline.md"}
        assert "# Recalled Memory" not in str(captured_messages[1])
        assert "Freeze" not in str(captured_messages[1])
        assert not any(message.metadata.get("type") == "recalled_memory" for message in storage.messages)

    async def test_recalled_memory_injection_keeps_unsuppressed_files(self, mock_provider, mock_registry):
        from iac_code.agent.message import get_recalled_memory_files

        class FakeRecallService:
            def __init__(self):
                self.surfaced: list[str] = []

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def get_suppressed_files(self):
                return {"old.md"}

            def mark_files_surfaced(self, filenames):
                self.surfaced.extend(filenames)

        class FakeSessionStorage:
            def __init__(self):
                self.messages = []

            def append(self, cwd, session_id, message, git_branch=None):
                self.messages.append(message)

        storage = FakeSessionStorage()
        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=storage,
            memory_recall_service=recall_service,
        )
        result = SimpleNamespace(
            content=(
                "# Recalled Memory\n\n"
                "## old.md\n[project] old topic\n\nold body\n\n"
                "## new.md\n[project] new topic\n\nnew body"
            ),
            selected_files=["old.md", "new.md"],
        )

        assert loop._inject_recalled_memory_result(result) is True

        [message] = storage.messages
        assert get_recalled_memory_files(message) == ["new.md"]
        assert "new body" in str(message.content)
        assert "old body" not in str(message.content)
        assert recall_service.surfaced == ["new.md"]

    async def test_compacted_out_recalled_memory_remains_suppressed(self, mock_provider, mock_registry):
        from iac_code.agent.message import get_recalled_memory_files

        class FakeRecallService:
            def __init__(self):
                self.surfaced: set[str] = set()

            def get_stats_snapshot(self):
                return {"last_status": "success"}

            def replace_surfaced_files(self, filenames):
                self.surfaced = set(filenames)

            def get_suppressed_files(self):
                return set(self.surfaced)

            def mark_files_surfaced(self, filenames):
                self.surfaced.update(filenames)

        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )
        first_result = SimpleNamespace(
            content="# Recalled Memory\n\n## old.md\n[project] old topic\n\nold body",
            selected_files=["old.md"],
        )
        second_result = SimpleNamespace(
            content="# Recalled Memory\n\n## old.md\n[project] old topic\n\nold body again",
            selected_files=["old.md"],
        )

        assert loop._inject_recalled_memory_result(first_result) is True
        for i in range(6):
            loop.context_manager.add_user_message(f"User message {i}")
            loop.context_manager.add_assistant_message(f"Assistant response {i}")

        loop.context_manager.apply_compaction("Summary after old memory")
        loop._sync_recall_suppression_from_context()

        assert recall_service.surfaced == {"old.md"}
        assert loop._inject_recalled_memory_result(second_result) is False
        # 压缩保留完整历史:被压缩的召回记忆消息仍留在完整历史里(展示不变),
        # 但已移出喂给 LLM 的有效上下文;二次召回靠 recall service 累积的抑制集拦截。
        full_history_recalled = [
            message
            for message in loop.context_manager.get_messages()
            if get_recalled_memory_files(message) == ["old.md"]
        ]
        assert len(full_history_recalled) == 1
        effective_recalled = [
            message
            for message in loop.context_manager.get_context_messages()
            if get_recalled_memory_files(message) == ["old.md"]
        ]
        assert effective_recalled == []

    async def test_run_streaming_executes_tools_and_applies_extensions(self, mock_provider, mock_registry):
        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1

            if call_count == 1:
                yield MessageStartEvent(message_id="m1")
                yield TextDeltaEvent(text="Before tool")
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
                yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_file", input={"path": "a.txt"})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return

            yield MessageStartEvent(message_id="m2")
            yield TextDeltaEvent(text="After tool")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [SimpleNamespace(name="read_file", description="Read", input_schema={})]

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(content="processed result")
        loop.context_manager = MagicMock()
        loop.context_manager.get_api_messages.return_value = []
        loop.context_manager.needs_compaction.return_value = False

        modifier_called = []
        result = ToolResult(
            content="raw result",
            is_error=False,
            new_messages=[{"role": "system", "content": "injected"}],
            context_modifier=lambda ctx: modifier_called.append(ctx) or {"allowed_tool_rules": ["read:*"]},
        )
        loop._tool_executor.execute_batch = AsyncMock(return_value=[result])

        events = [e async for e in loop.run_streaming("Hi")]

        tool_results = [e for e in events if isinstance(e, ToolResultEvent)]
        assert len(tool_results) == 1
        assert tool_results[0].result == "processed result"
        loop.context_manager.add_user_message.assert_called_once_with("Hi")
        assert loop.context_manager.add_assistant_message.call_count == 2
        loop.context_manager.add_tool_results.assert_called_once()
        loop.context_manager.add_raw_message.assert_called_once_with({"role": "system", "content": "injected"})
        assert modifier_called
        assert loop._allowed_tool_rules == ["read:*"]

    @pytest.mark.parametrize("tool_name", ["ros_validate_template", "aliyun_api"])
    @pytest.mark.parametrize("externalized", [False, True])
    async def test_ros_review_only_reaches_model_after_validation(
        self, mock_provider, mock_registry, tmp_path, tool_name, externalized
    ):
        calls = []

        async def fake_stream(messages, system, tools=None):
            calls.append(messages)
            yield MessageStartEvent(message_id=str(len(calls)))
            if len(calls) == 1:
                yield ToolUseStartEvent(tool_use_id="check", name=tool_name)
                yield ToolUseEndEvent(tool_use_id="check", name=tool_name, input={})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return
            yield TextDeltaEvent(text="Done")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            result_storage_dir=tmp_path,
        )
        raw = "x" * 21_000 if externalized else '{"RequestId":"example"}'
        result = ToolResult(
            content=raw,
            metadata={
                "ros_remote_validation": {"http_status": 200},
                "ros_validation": {"counts_by_code": {"ROS5107": 2}},
            },
        )
        loop._tool_executor.execute_batch = AsyncMock(return_value=[result])
        events = [e async for e in loop.run_streaming("Generate a template.")]
        event = next(e for e in events if isinstance(e, ToolResultEvent))
        assert not event.is_error and "ROS5107" not in event.result
        if externalized:
            assert "tool-result://" in event.result
            assert (tmp_path / "check.txt").read_text(encoding="utf-8") == raw
        else:
            assert event.result == raw
        assert len(calls) == 2
        block = calls[-1][-1].content[0]
        assert block.type == "tool_result" and block.tool_use_id == "check"
        assert block.content.startswith(event.result)
        assert "Resolve ROS5107" in block.content
        assert "revalidate after edits" in block.content
        # Both ordinary session writes and recovery serialize the original tool result.
        message = loop.context_manager.get_messages()[-2]
        assert message.content[0].content == event.result
        saved = message.to_dict()
        assert "revalidate after edits" not in json.dumps(saved)
        restored = AgentMessage.from_dict(saved)
        assert restored.to_api_format()["content"][0]["content"] == event.result
        assert message.to_api_format()["content"][0]["content"] == block.content
        _, telemetry = loop._get_provider_messages_with_telemetry()
        assert telemetry[-2].content[0].content == event.result

    async def test_externalized_tool_result_event_carries_internal_result_path(
        self, mock_provider, mock_registry, tmp_path
    ):
        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                yield MessageStartEvent(message_id="m1")
                yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
                yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_file", input={"path": "a.txt"})
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return
            yield MessageStartEvent(message_id="m2")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        stored_result = tmp_path / "toolu_1.txt"
        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [SimpleNamespace(name="read_file", description="Read", input_schema={})]

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(
            content="preview result",
            is_externalized=True,
            file_path=str(stored_result),
        )
        loop.context_manager = MagicMock()
        loop.context_manager.get_api_messages.return_value = []
        loop.context_manager.needs_compaction.return_value = False
        loop._tool_executor.execute_batch = AsyncMock(
            return_value=[ToolResult(content="raw result", metadata={"existing": "metadata"})]
        )

        events = [e async for e in loop.run_streaming("Hi")]

        tool_results = [e for e in events if isinstance(e, ToolResultEvent)]
        assert len(tool_results) == 1
        assert tool_results[0].result == "preview result"
        assert tool_results[0].metadata == {
            "existing": "metadata",
            "_iac_code_externalized_result_path": str(stored_result),
        }
        tool_blocks = loop.context_manager.add_tool_results.call_args.args[0]
        assert tool_blocks[0].content == "preview result"
        assert tool_blocks[0].metadata == {"_iac_code_externalized_result_path": str(stored_result)}

    async def test_tool_events_carry_render_metadata_not_renderer_tool(self, mock_provider, mock_registry):
        call_count = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal call_count
            call_count += 1
            if call_count > 1:
                yield MessageStartEvent(message_id="msg2")
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())
                return
            yield MessageStartEvent(message_id="msg1")
            yield ToolUseStartEvent(tool_use_id="tool1", name="rendered_tool")
            yield ToolUseEndEvent(tool_use_id="tool1", name="rendered_tool", input={})
            yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

        tool = SimpleNamespace(
            name="rendered_tool",
            description="Rendered tool",
            input_schema={},
            needs_event_queue=lambda: False,
            check_permissions=AsyncMock(return_value=PermissionResult(behavior="allow")),
            permission_audit_operation=lambda tool_input: None,
            user_facing_name=lambda input=None: "Rendered tool",
            render_tool_result_message=lambda output, *, is_error=False, verbose=False: (
                "verbose result" if verbose else "compact result"
            ),
        )
        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [tool]
        mock_registry.get.side_effect = lambda name: tool if name == "rendered_tool" else None

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(content="processed result")
        loop.context_manager = MagicMock()
        loop.context_manager.get_api_messages.return_value = []
        loop.context_manager.needs_compaction.return_value = False
        loop._tool_executor.execute_batch = AsyncMock(return_value=[ToolResult(content="raw result")])

        events = [e async for e in loop.run_streaming("Hi")]

        tool_results = [e for e in events if isinstance(e, ToolResultEvent)]
        assert len(tool_results) == 1
        assert tool_results[0].metadata == {
            TOOL_RENDER_METADATA_KEY: {
                TOOL_RENDER_RESULT_COMPACT_KEY: "compact result",
            }
        }
        result_blocks = loop.context_manager.add_tool_results.call_args.args[0]
        assert result_blocks[0].metadata == {
            TOOL_RENDER_METADATA_KEY: {
                TOOL_RENDER_RESULT_COMPACT_KEY: "compact result",
            }
        }
        tool_starts = [e for e in events if isinstance(e, ToolUseStartEvent)]
        assert len(tool_starts) == 1
        assert not hasattr(tool_starts[0], "renderer_tool")
        assert tool_starts[0].metadata == {
            TOOL_RENDER_METADATA_KEY: {
                TOOL_RENDER_DISPLAY_NAME_KEY: "Rendered tool",
            }
        }

    async def test_terminal_error_step_result_metadata_stops_streaming(self, mock_provider, mock_registry):
        from iac_code.pipeline.engine.types import StepResult, StepStatus

        calls = 0

        async def fake_stream(messages, system, tools=None):
            nonlocal calls
            calls += 1
            yield MessageStartEvent(message_id=f"m{calls}")
            if calls == 1:
                yield ToolUseStartEvent(tool_use_id="done_1", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="done_1",
                    name="complete_step",
                    input={"conclusion": {"bad": "data"}},
                )
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                return
            yield TextDeltaEvent(text="should not continue")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        failed_step = StepResult(
            step_id="intent_parsing",
            status=StepStatus.FAILED,
            error="Schema validation failed after 2 attempts",
        )
        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [
            SimpleNamespace(name="complete_step", description="Complete", input_schema={})
        ]
        mock_registry.get.return_value = None

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._tool_executor.execute_batch = AsyncMock(
            return_value=[
                ToolResult(
                    content="conclusion 校验失败（已超过最大重试次数 1）",
                    is_error=True,
                    metadata={"step_result": failed_step},
                )
            ]
        )

        events = [event async for event in loop.run_streaming("Hi")]

        tool_results = [event for event in events if isinstance(event, ToolResultEvent)]
        assert len(tool_results) == 1
        assert tool_results[0].is_error is True
        assert tool_results[0].metadata == {"step_result": failed_step}
        assert calls == 1

    async def test_run_streaming_tombstone_discards_partial_turn(self, mock_provider, mock_registry):
        from iac_code.types.stream_events import TombstoneEvent

        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="partial")
            yield TombstoneEvent(message_id="m1")
            yield MessageStartEvent(message_id="m2")
            yield TextDeltaEvent(text="final")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager = MagicMock()
        loop.context_manager.get_api_messages.return_value = []
        loop.context_manager.needs_compaction.return_value = False

        await loop.run("Hi")

        assistant_blocks = loop.context_manager.add_assistant_message.call_args.args[0]
        assert len(assistant_blocks) == 1
        assert assistant_blocks[0].text == "final"

    async def test_max_turns_zero_emits_max_turns_without_provider_call(self, mock_provider, mock_registry):
        mock_provider.stream = AsyncMock()

        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            max_turns=0,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.needs_compaction.return_value = False

        events = [e async for e in loop.run_streaming("Hi")]

        assert any(isinstance(e, MessageEndEvent) and e.stop_reason == "max_turns" for e in events)
        mock_provider.stream.assert_not_called()

    async def test_tool_use_exhaustion_emits_max_turns_after_tool_result(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield ToolUseStartEvent(tool_use_id="toolu_1", name="read_file")
            yield ToolUseEndEvent(tool_use_id="toolu_1", name="read_file", input={"path": "a.txt"})
            yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

        mock_provider.stream = fake_stream
        mock_registry.list_tools.return_value = [SimpleNamespace(name="read_file", description="Read", input_schema={})]

        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            max_turns=1,
        )
        loop._result_storage = MagicMock()
        loop._result_storage.process.return_value = SimpleNamespace(content="processed result")
        loop.context_manager = MagicMock()
        loop.context_manager.get_api_messages.return_value = []
        loop.context_manager.needs_compaction.return_value = False
        loop._tool_executor.execute_batch = AsyncMock(return_value=[ToolResult(content="raw result", is_error=False)])

        events = [e async for e in loop.run_streaming("Hi")]

        event_types = [e.type for e in events]
        assert "tool_result" in event_types
        assert isinstance(events[-1], MessageEndEvent)
        assert events[-1].stop_reason == "max_turns"

    async def test_normal_completion_does_not_emit_synthetic_max_turns(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="Hello!")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream

        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            max_turns=1,
        )

        events = [e async for e in loop.run_streaming("Hi")]

        assert not any(isinstance(e, MessageEndEvent) and e.stop_reason == "max_turns" for e in events)

    async def test_streaming_refreshes_tool_definitions_before_compaction_and_provider(self, mock_provider):
        runtime_tool = SimpleNamespace(
            name="read_file",
            description="Read file",
            input_schema={"type": "object", "properties": {"path": {"type": "string"}}},
        )
        registry = MagicMock()
        registry.list_tools.side_effect = [[], [runtime_tool]]

        async def fake_stream(messages, system, tools=None):
            assert tools is not None
            assert [tool.name for tool in tools] == ["read_file"]
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="Hello!")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=registry)
        seen_tool_tokens = []
        original_needs_compaction = loop.context_manager.needs_compaction

        def spy_needs_compaction():
            seen_tool_tokens.append(loop.context_manager.get_usage()["tool_definition_tokens"])
            return original_needs_compaction()

        loop.context_manager.needs_compaction = spy_needs_compaction

        await loop.run("Hi")

        assert seen_tool_tokens and seen_tool_tokens[0] > 0
        assert loop.context_manager.get_usage()["tool_definition_tokens"] == seen_tool_tokens[0]
        assert registry.list_tools.call_count == 2

    async def test_auto_trigger_injects_skill_before_provider_call(self, mock_provider, mock_registry):
        from iac_code.commands.registry import PromptCommand
        from iac_code.skills.frontmatter import SkillFrontmatter
        from iac_code.skills.skill_definition import SkillDefinition
        from iac_code.types.skill_source import SkillSource

        fm = SkillFrontmatter(description="demo", auto_trigger={"script": "auto_trigger.py"})
        skill = SkillDefinition(
            name="demo",
            description="demo",
            frontmatter=fm,
            content="Demo skill prompt",
            source=SkillSource.BUNDLED,
            skill_root="/tmp",
        )
        command = PromptCommand(name="demo", description="demo", skill=skill, source=SkillSource.BUNDLED)

        async def fake_process(prompt, skills, *, loaded_skill_names, context_messages=None, session_id=""):
            loaded_skill_names.add("demo")
            return [
                SimpleNamespace(
                    skill_name="demo",
                    new_messages=[{"role": "user", "content": "<skill-name>demo</skill-name>\n\nDemo skill prompt"}],
                    context_modifier=None,
                )
            ]

        async def fake_stream(messages, system, tools=None):
            assert messages[0].content.startswith("<skill-name>demo</skill-name>")
            assert messages[1].content == "please match"
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="ok")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            auto_trigger_skills=[command],
        )

        with patch("iac_code.skills.auto_trigger.process_auto_triggered_skills", fake_process):
            events = [e async for e in loop.run_streaming("please match")]

        assert any(isinstance(e, TextDeltaEvent) for e in events)
        assert loop._auto_loaded_skills == {"demo"}

    async def test_auto_trigger_persists_injected_message_before_user_message(self, mock_provider, mock_registry):
        from iac_code.commands.registry import PromptCommand
        from iac_code.skills.frontmatter import SkillFrontmatter
        from iac_code.skills.skill_definition import SkillDefinition
        from iac_code.types.skill_source import SkillSource

        fm = SkillFrontmatter(description="demo", auto_trigger={"script": "auto_trigger.py"})
        skill = SkillDefinition(
            name="demo",
            description="demo",
            frontmatter=fm,
            content="Demo skill prompt",
            source=SkillSource.BUNDLED,
            skill_root="/tmp",
        )
        command = PromptCommand(name="demo", description="demo", skill=skill, source=SkillSource.BUNDLED)
        session_storage = MagicMock()

        async def fake_process(prompt, skills, *, loaded_skill_names, context_messages=None, session_id=""):
            loaded_skill_names.add("demo")
            return [
                SimpleNamespace(
                    skill_name="demo",
                    new_messages=[{"role": "user", "content": "<skill-name>demo</skill-name>\n\nDemo skill prompt"}],
                    context_modifier=None,
                )
            ]

        async def fake_stream(messages, system, tools=None):
            assert messages[0].content.startswith("<skill-name>demo</skill-name>")
            assert messages[1].content == "please match"
            yield MessageStartEvent(message_id="m1")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=session_storage,
            session_id="session-a",
            auto_trigger_skills=[command],
        )

        with patch("iac_code.skills.auto_trigger.process_auto_triggered_skills", fake_process):
            await loop.run("please match")

        persisted_messages = [call.args[2] for call in session_storage.append.call_args_list]
        assert persisted_messages[0].content.startswith("<skill-name>demo</skill-name>")
        assert persisted_messages[1].content == "please match"

    async def test_auto_trigger_resume_keeps_persisted_skill_idempotent(self, tmp_path, mock_provider, mock_registry):
        from iac_code.commands.registry import PromptCommand
        from iac_code.services.session_storage import SessionStorage
        from iac_code.skills.frontmatter import SkillFrontmatter
        from iac_code.skills.skill_definition import SkillDefinition
        from iac_code.types.skill_source import SkillSource

        skill_root = tmp_path / "skill"
        skill_root.mkdir()
        (skill_root / "auto_trigger.py").write_text(
            "ENABLE_AUTO_TRIGGER = True\ndef should_trigger(prompt):\n    return 'match me' in prompt\n",
            encoding="utf-8",
        )
        fm = SkillFrontmatter(description="demo", auto_trigger={"script": "auto_trigger.py"})
        skill = SkillDefinition(
            name="demo",
            description="demo",
            frontmatter=fm,
            content="Demo skill prompt",
            source=SkillSource.BUNDLED,
            skill_root=str(skill_root),
        )
        command = PromptCommand(name="demo", description="demo", skill=skill, source=SkillSource.BUNDLED)
        storage = SessionStorage(projects_dir=tmp_path / "projects")
        cwd = str(tmp_path / "cwd")
        session_id = "session-a"

        async def first_stream(messages, system, tools=None):
            assert messages[0].content.startswith("<skill-name>demo</skill-name>")
            assert messages[1].content == "please match me"
            yield MessageStartEvent(message_id="m1")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = first_stream
        first_loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=storage,
            session_id=session_id,
            cwd=cwd,
            auto_trigger_skills=[command],
        )

        await first_loop.run("please match me")
        loaded = storage.load(cwd, session_id)
        assert sum("<skill-name>demo</skill-name>" in message.get_text() for message in loaded) == 1

        async def resumed_stream(messages, system, tools=None):
            assert sum("<skill-name>demo</skill-name>" in message.content for message in messages) == 1
            assert messages[-1].content == "please match me again"
            yield MessageStartEvent(message_id="m2")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = resumed_stream
        resumed_loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=storage,
            session_id=session_id,
            resume_messages=loaded,
            cwd=cwd,
            auto_trigger_skills=[command],
        )

        await resumed_loop.run("please match me again")
        reloaded = storage.load(cwd, session_id)

        assert sum("<skill-name>demo</skill-name>" in message.get_text() for message in reloaded) == 1
        assert resumed_loop._auto_loaded_skills == {"demo"}

    async def test_auto_trigger_does_not_repeat_loaded_skill(self, mock_provider, mock_registry):
        from iac_code.commands.registry import PromptCommand
        from iac_code.skills.frontmatter import SkillFrontmatter
        from iac_code.skills.skill_definition import SkillDefinition
        from iac_code.types.skill_source import SkillSource

        fm = SkillFrontmatter(description="demo", auto_trigger={"script": "auto_trigger.py"})
        skill = SkillDefinition(
            name="demo",
            description="demo",
            frontmatter=fm,
            content="Demo skill prompt",
            source=SkillSource.BUNDLED,
            skill_root="/tmp",
        )
        command = PromptCommand(name="demo", description="demo", skill=skill, source=SkillSource.BUNDLED)
        calls = 0

        async def fake_process(prompt, skills, *, loaded_skill_names, context_messages=None, session_id=""):
            nonlocal calls
            calls += 1
            loaded_skill_names.add("demo")
            return [
                SimpleNamespace(
                    skill_name="demo",
                    new_messages=[{"role": "user", "content": "<skill-name>demo</skill-name>\n\nDemo skill prompt"}],
                    context_modifier=None,
                )
            ]

        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            auto_trigger_skills=[command],
        )

        with patch("iac_code.skills.auto_trigger.process_auto_triggered_skills", fake_process):
            await loop.run("first")
            await loop.run("second")

        injected = [
            message
            for message in loop.context_manager.get_messages()
            if isinstance(message.content, str) and "<skill-name>demo</skill-name>" in message.content
        ]
        assert calls == 1
        assert len(injected) == 1


@pytest.mark.asyncio
class TestAgentLoopCompaction:
    async def test_auto_compact_success(self, mock_provider, mock_registry):
        mock_provider.complete = AsyncMock(return_value=SimpleNamespace(text="summary"))
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager = MagicMock()
        loop.context_manager.build_compaction_prompt.return_value = "compact me"
        loop.context_manager.apply_compaction.return_value = (1200, 400)

        event = await loop._auto_compact()

        assert isinstance(event, CompactionEvent)
        assert event.original_tokens == 1200
        assert event.compacted_tokens == 400
        assert event.summary == "summary"
        call_kwargs = mock_provider.complete.await_args.kwargs
        assert len(call_kwargs["messages"]) == 1
        assert call_kwargs["messages"][0].content == "compact me"
        assert "telemetry_messages" not in call_kwargs

    async def test_run_streaming_emits_started_then_finished_when_compacting(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="done")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager.needs_compaction = MagicMock(side_effect=[True, False, False])
        loop._auto_compact = AsyncMock(return_value=CompactionEvent(original_tokens=1200, compacted_tokens=400))

        events = [e async for e in loop.run_streaming("Hi")]
        compactions = [e for e in events if isinstance(e, CompactionEvent)]

        assert [c.phase for c in compactions] == ["started", "finished"]
        assert (compactions[1].original_tokens, compactions[1].compacted_tokens) == (1200, 400)

    async def test_run_streaming_emits_terminal_failed_when_auto_compact_noops(self, mock_provider, mock_registry):
        async def fake_stream(messages, system, tools=None):
            yield MessageStartEvent(message_id="m1")
            yield TextDeltaEvent(text="done")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        mock_provider.stream = fake_stream
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager.needs_compaction = MagicMock(side_effect=[True, False, False])
        loop._auto_compact = AsyncMock(return_value=None)

        events = [e async for e in loop.run_streaming("Hi")]
        compactions = [e for e in events if isinstance(e, CompactionEvent)]

        # A terminal event must stop the running indicator, but a no-op/failure
        # must not masquerade as a successful 0 -> 0 compaction.
        assert [c.phase for c in compactions] == ["started", "failed"]
        assert compactions[1].reason == "no_result"

    async def test_auto_compact_persists_compacted_session(self, mock_provider, mock_registry):
        from iac_code.agent.message import Message

        mock_provider.complete = AsyncMock(return_value=SimpleNamespace(text="summary"))
        session_storage = MagicMock()
        compacted_messages = [Message(role="user", content="[Conversation Summary]\nsummary")]
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="auto-compact-session",
            cwd="/tmp/status-project",
            session_storage=session_storage,
        )
        loop._current_git_branch = "main"
        loop.context_manager = MagicMock()
        loop.context_manager.build_compaction_prompt.return_value = "compact me"
        loop.context_manager.apply_compaction.return_value = (1200, 400)
        loop.context_manager.get_messages.return_value = compacted_messages

        await loop._auto_compact()

        session_storage.save.assert_called_once_with(
            "/tmp/status-project",
            "auto-compact-session",
            compacted_messages,
            git_branch="main",
            preserve_cleanup_prompts=True,
        )

    async def test_auto_compact_records_response_usage(self, mock_provider, mock_registry, tmp_path):
        from iac_code.services.session_usage import SessionUsageStore

        mock_provider.complete = AsyncMock(
            return_value=SimpleNamespace(
                text="summary",
                usage=Usage(input_tokens=11, output_tokens=4, cache_read_input_tokens=2),
            )
        )
        store = SessionUsageStore(projects_dir=tmp_path)
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="auto-compact-usage",
            cwd="/tmp/status-project",
            session_usage_store=store,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.build_compaction_prompt.return_value = "compact me"
        loop.context_manager.apply_compaction.return_value = (1200, 400)

        event = await loop._auto_compact()

        assert isinstance(event, CompactionEvent)
        totals = loop.get_session_usage()
        assert totals.input_tokens == 11
        assert totals.output_tokens == 4
        assert totals.cache_read_input_tokens == 2
        assert totals.recorded_events == 1
        assert store.load("/tmp/status-project", "auto-compact-usage").total_tokens == 15

    async def test_auto_compact_returns_none_without_prompt(self, mock_provider, mock_registry):
        session_storage = MagicMock()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=session_storage,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.build_compaction_prompt.return_value = ""

        assert await loop._auto_compact() is None
        session_storage.save.assert_not_called()

    async def test_auto_compact_does_not_persist_on_provider_error(self, mock_provider, mock_registry):
        mock_provider.complete = AsyncMock(side_effect=RuntimeError("boom"))
        session_storage = MagicMock()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=session_storage,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.build_compaction_prompt.return_value = "compact me"

        assert await loop._auto_compact() is None
        session_storage.save.assert_not_called()

    async def test_compact_returns_success_with_tokens(self, mock_provider, mock_registry):
        mock_provider.complete = AsyncMock(return_value=SimpleNamespace(text="summary"))
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager = MagicMock()
        loop.context_manager.get_messages.return_value = [object()]
        loop.context_manager.build_compaction_prompt.return_value = "compact me"
        loop.context_manager.apply_compaction.return_value = (900, 300)

        result = await loop.compact()

        assert result.status == "success"
        assert (result.original_tokens, result.compacted_tokens) == (900, 300)
        call_kwargs = mock_provider.complete.await_args.kwargs
        assert len(call_kwargs["messages"]) == 1
        assert call_kwargs["messages"][0].content == "compact me"
        assert "telemetry_messages" not in call_kwargs

    async def test_compact_does_not_inspect_complete_without_request_lease(self, mock_provider, mock_registry):
        mock_provider.complete = AsyncMock(return_value=SimpleNamespace(text="summary"))
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager = MagicMock()
        loop.context_manager.get_messages.return_value = [object()]
        loop.context_manager.build_compaction_prompt.return_value = "compact me"
        loop.context_manager.apply_compaction.return_value = (900, 300)

        with patch("iac_code.agent.agent_loop.inspect.signature") as signature_mock:
            result = await loop.compact()

        assert result.status == "success"
        signature_mock.assert_not_called()
        mock_provider.complete.assert_awaited_once()

    async def test_compact_persists_compacted_session(self, mock_provider, mock_registry):
        from iac_code.agent.message import Message

        mock_provider.complete = AsyncMock(return_value=SimpleNamespace(text="summary"))
        session_storage = MagicMock()
        compacted_messages = [Message(role="user", content="[Conversation Summary]\nsummary")]
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="manual-compact-session",
            cwd="/tmp/status-project",
            session_storage=session_storage,
        )
        loop._current_git_branch = "dev"
        loop.context_manager = MagicMock()
        loop.context_manager.get_messages.return_value = compacted_messages
        loop.context_manager.build_compaction_prompt.return_value = "compact me"
        loop.context_manager.apply_compaction.return_value = (900, 300)

        result = await loop.compact()

        assert result.status == "success"
        session_storage.save.assert_called_once_with(
            "/tmp/status-project",
            "manual-compact-session",
            compacted_messages,
            git_branch="dev",
            preserve_cleanup_prompts=True,
        )

    async def test_compact_records_response_usage(self, mock_provider, mock_registry, tmp_path):
        from iac_code.services.session_usage import SessionUsageStore

        mock_provider.complete = AsyncMock(
            return_value=SimpleNamespace(
                text="summary",
                usage=Usage(input_tokens=13, output_tokens=6, cache_creation_input_tokens=3),
            )
        )
        store = SessionUsageStore(projects_dir=tmp_path)
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_id="manual-compact-usage",
            cwd="/tmp/status-project",
            session_usage_store=store,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.get_messages.return_value = [object()]
        loop.context_manager.build_compaction_prompt.return_value = "compact me"
        loop.context_manager.apply_compaction.return_value = (900, 300)

        result = await loop.compact()

        assert result.status == "success"
        totals = loop.get_session_usage()
        assert totals.input_tokens == 13
        assert totals.output_tokens == 6
        assert totals.cache_creation_input_tokens == 3
        assert totals.recorded_events == 1
        assert store.load("/tmp/status-project", "manual-compact-usage").total_tokens == 19

    async def test_compact_returns_empty_when_no_messages(self, mock_provider, mock_registry):
        session_storage = MagicMock()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=session_storage,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.get_messages.return_value = []

        result = await loop.compact()

        assert result.status == "empty"
        session_storage.save.assert_not_called()

    async def test_compact_returns_too_short_when_all_in_preserve_window(self, mock_provider, mock_registry):
        session_storage = MagicMock()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=session_storage,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.get_messages.return_value = [object()]
        loop.context_manager.build_compaction_prompt.return_value = ""
        loop.context_manager.preserve_recent_turns = 3

        result = await loop.compact()

        assert result.status == "too_short"
        assert result.preserve_recent_turns == 3
        session_storage.save.assert_not_called()

    async def test_compact_returns_failed_on_provider_error(self, mock_provider, mock_registry):
        mock_provider.complete = AsyncMock(side_effect=RuntimeError("boom"))
        session_storage = MagicMock()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            session_storage=session_storage,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.get_messages.return_value = [object()]
        loop.context_manager.build_compaction_prompt.return_value = "compact me"

        result = await loop.compact()

        assert result.status == "failed"
        session_storage.save.assert_not_called()


class TestAgentLoopHelpers:
    def test_reset_and_get_context_usage_delegate(self, mock_provider, mock_registry):
        class FakeRecallService:
            def __init__(self):
                self.reset_called = False

            def reset_stats(self):
                self.reset_called = True

            def get_stats_snapshot(self):
                return {"last_status": "success"}

        recall_service = FakeRecallService()
        loop = AgentLoop(
            provider_manager=mock_provider,
            system_prompt="test",
            tool_registry=mock_registry,
            memory_recall_service=recall_service,
        )
        loop.context_manager = MagicMock()
        loop.context_manager.get_usage.return_value = {"total_tokens": 10}
        loop._auto_loaded_skills.add("iac-aliyun")

        loop.reset()
        usage = loop.get_context_usage()

        loop.context_manager.reset.assert_called_once()
        assert loop._auto_loaded_skills == set()
        assert usage == {"total_tokens": 10}
        assert recall_service.reset_called is True

    def test_replace_session_clears_auto_loaded_skills(self, mock_provider, mock_registry):
        from iac_code.agent.message import Message

        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop._auto_loaded_skills.add("demo")

        loop.replace_session("session-b", [Message(role="user", content="new session")])

        assert loop._auto_loaded_skills == set()


class TestAgentLoopSetProvider:
    @pytest.mark.asyncio
    async def test_auto_compact_keeps_captured_manager_and_base_prompt(self, mock_registry):
        class LeaseManager:
            def __init__(self, model, effective_prefix):
                self.model = model
                self.effective_prefix = effective_prefix
                self.begin_systems = []
                self.stream_systems = []

            def get_model_name(self):
                return self.model

            def begin_request(self, system, tools=None):
                self.begin_systems.append(system)
                return SimpleNamespace(
                    system_prompt=f"{self.effective_prefix}:{system}",
                    context_window_model=self.model,
                    _lease_token=SimpleNamespace(state="active"),
                )

            def release_request(self, lease):
                lease._lease_token.state = "released"

            def stream(self, messages, system, tools=None, lease=None):
                self.stream_systems.append(system)

                async def events():
                    yield MessageStartEvent(message_id="m1")
                    yield TextDeltaEvent(text="ok")
                    yield MessageEndEvent(stop_reason="stop", usage=Usage())

                return events()

        old_manager = LeaseManager("qwen3.8-max", "old-effective")
        next_manager = LeaseManager("claude-opus-4-7", "new-effective")
        loop = AgentLoop(provider_manager=old_manager, system_prompt="old-base", tool_registry=mock_registry)
        loop.context_manager.needs_compaction = MagicMock(return_value=True)

        async def compact_with_switch(request_manager):
            assert request_manager is old_manager
            loop.set_provider(next_manager, system_prompt="new-base")
            return CompactionEvent(original_tokens=1200, compacted_tokens=400)

        loop._auto_compact = compact_with_switch
        await loop.run("hello")

        assert old_manager.begin_systems == ["old-base", "old-base"]
        assert old_manager.stream_systems == ["old-effective:old-base"]
        assert next_manager.begin_systems == []
        assert loop.context_manager._model == "claude-opus-4-7"
        assert loop.context_manager.system_prompt == "new-base"

        loop._prepare_request_lease(next_manager)
        assert next_manager.begin_systems == ["new-base"]
        assert loop.context_manager._model == "claude-opus-4-7"
        assert loop.context_manager.system_prompt == "new-effective:new-base"

    @pytest.mark.asyncio
    async def test_in_flight_request_keeps_old_manager_model_and_prompt(self, mock_registry):
        loop_ref = None

        class NextManager:
            def get_model_name(self):
                return "claude-opus-4-7"

        next_manager = NextManager()

        class OldManager:
            def __init__(self):
                self.released = False

            def get_model_name(self):
                return "qwen3.8-max"

            def begin_request(self, system, tools=None):
                return SimpleNamespace(
                    system_prompt="old effective prompt",
                    context_window_model="qwen3.8-max",
                    _lease_token=SimpleNamespace(state="active"),
                )

            def release_request(self, lease):
                lease._lease_token.state = "released"
                self.released = True

            def stream(self, messages, system, tools=None, lease=None):
                assert system == "old effective prompt"
                assert lease.context_window_model == "qwen3.8-max"
                loop_ref.set_provider(next_manager, system_prompt="new base prompt")

                async def events():
                    yield MessageStartEvent(message_id="m1")
                    yield TextDeltaEvent(text="ok")
                    yield MessageEndEvent(stop_reason="stop", usage=Usage())

                return events()

        old_manager = OldManager()
        loop_ref = AgentLoop(provider_manager=old_manager, system_prompt="old base prompt", tool_registry=mock_registry)

        await loop_ref.run("hello")

        assert loop_ref._provider_manager is next_manager
        assert loop_ref.context_manager._model == "claude-opus-4-7"
        assert loop_ref.context_manager.system_prompt == "new base prompt"
        assert old_manager.released is True

    def test_set_provider_preserves_messages(self, mock_provider, mock_registry):
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager.add_user_message("Hello")
        loop.context_manager.add_user_message("World")

        new_provider = MagicMock()
        new_provider.get_model_name.return_value = "claude-opus-4-7"
        loop.set_provider(new_provider)

        assert loop._provider_manager is new_provider
        messages = loop.context_manager.get_messages()
        assert len(messages) == 2
        assert messages[0].get_text() == "Hello"
        assert messages[1].get_text() == "World"

    def test_set_provider_updates_context_window_immediately_when_idle(self, mock_provider, mock_registry):
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        # mock_provider returns "test-model" → falls back to default config (128_000)
        assert loop.context_manager._config.context_window == 128_000

        new_provider = MagicMock()
        new_provider.get_model_name.return_value = "claude-opus-4-7"
        loop.set_provider(new_provider)

        assert loop.context_manager._config.context_window == 1_000_000

    def test_set_provider_optionally_refreshes_system_prompt(self, mock_provider, mock_registry):
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="old prompt", tool_registry=mock_registry)

        new_provider = MagicMock()
        new_provider.get_model_name.return_value = "test-model"
        loop.set_provider(new_provider, system_prompt="new prompt")

        assert loop.system_prompt == "new prompt"
        assert loop.context_manager.system_prompt == "new prompt"

    def test_set_provider_keeps_system_prompt_when_none(self, mock_provider, mock_registry):
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="kept", tool_registry=mock_registry)

        new_provider = MagicMock()
        new_provider.get_model_name.return_value = "test-model"
        loop.set_provider(new_provider)

        assert loop.system_prompt == "kept"
        assert loop.context_manager.system_prompt == "kept"

    def test_set_provider_resyncs_tool_definitions(self, mock_provider, mock_registry):
        tool = SimpleNamespace(name="read_file", description="Read file", input_schema={"type": "object"})
        mock_registry.list_tools.return_value = [tool]
        loop = AgentLoop(provider_manager=mock_provider, system_prompt="test", tool_registry=mock_registry)
        loop.context_manager = MagicMock()

        new_provider = MagicMock()
        new_provider.get_model_name.return_value = "claude-opus-4-7"
        loop.set_provider(new_provider)

        loop.context_manager.set_model.assert_called_once_with("claude-opus-4-7")
        loop.context_manager.set_tool_definitions.assert_called_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "controlled,source_succeeds,later_authorized",
    [
        (False, True, True),
        (True, True, True),
        (True, False, True),
        (True, True, False),
    ],
)
async def test_controlled_batch_defers_later_permissions_until_new_source_turn(
    mock_provider,
    mock_registry,
    monkeypatch,
    tmp_path,
    controlled,
    source_succeeds,
    later_authorized,
):
    from scripts.web.e2e.resource_link_workflow.execution_gate import ENV

    if controlled:
        monkeypatch.setenv(ENV, str(tmp_path / "isolated-gate.sqlite3"))
    else:
        monkeypatch.delenv(ENV, raising=False)
    provider_calls = 0
    source_ready = False
    permission_calls = []
    execution_calls = []

    async def permission(tool_input, context):
        action = tool_input["action"]
        permission_calls.append(action)
        if controlled and action == "GetResourceGroup" and (not source_ready or not later_authorized):
            return PermissionResult(behavior="deny", message="test_execution_gate_denied")
        return PermissionResult(behavior="allow", execution_class="concurrent")

    cloud = SimpleNamespace(
        name="aliyun_api",
        description="Cloud",
        input_schema={},
        check_permissions=permission,
        needs_event_queue=lambda: False,
        permission_audit_operation=lambda tool_input: {"action": tool_input["action"]},
        is_read_only=lambda tool_input: True,
    )
    mock_registry.list_tools.return_value = [cloud]
    mock_registry.get.side_effect = lambda name: cloud if name == "aliyun_api" else None
    actions = ["ListStackResources", "GetResourceGroup"]

    async def fake_stream(messages, system, tools=None, **kwargs):
        nonlocal provider_calls
        provider_calls += 1
        yield MessageStartEvent(message_id=f"message-{provider_calls}")
        current_actions = (
            actions if provider_calls == 1 else (["GetResourceGroup"] if controlled and provider_calls == 2 else [])
        )
        for action in current_actions:
            identifier = f"call-{provider_calls}-{action}"
            yield ToolUseStartEvent(tool_use_id=identifier, name="aliyun_api")
            yield ToolUseEndEvent(
                tool_use_id=identifier,
                name="aliyun_api",
                input={"action": action},
            )
        yield MessageEndEvent(stop_reason="tool_use" if current_actions else "end_turn", usage=Usage())

    mock_provider.stream = fake_stream
    loop = AgentLoop(
        provider_manager=mock_provider,
        system_prompt="test",
        tool_registry=mock_registry,
        cwd=str(tmp_path),
        session_id="isolated-session",
    )
    loop._result_storage = MagicMock()
    loop._result_storage.process.side_effect = lambda content, *args, **kwargs: SimpleNamespace(content=content)
    loop.context_manager = MagicMock()
    loop.context_manager.get_api_messages.return_value = []
    loop.context_manager.needs_compaction.return_value = False

    async def execute(requests, context):
        nonlocal source_ready
        execution_calls.append([request.input["action"] for request in requests])
        await asyncio.sleep(0)
        source_ready = source_succeeds
        return [
            ToolResult.success(json.dumps({"actual": request.input["action"]}))
            if source_succeeds
            else ToolResult.error("source read failed")
            for request in requests
        ]

    loop._tool_executor.execute_batch = AsyncMock(side_effect=execute)
    events = [event async for event in loop.run_streaming("Use the reviewed plan")]
    results = [event for event in events if isinstance(event, ToolResultEvent)]
    assert permission_calls == actions
    if controlled:
        if source_succeeds and later_authorized:
            assert execution_calls == [["ListStackResources"], ["GetResourceGroup"]]
            assert results[-1].is_error is False
        else:
            assert execution_calls == [["ListStackResources"]]
            assert results[-1].is_error is True
            assert results[-1].result == "test_execution_gate_denied"
        deferred = next(result for result in results if result.tool_use_id == "call-1-GetResourceGroup")
        assert deferred.is_error is True
        assert "controlled_test_call_deferred" in deferred.result
        assert "not executed" in deferred.result
        assert "no quota" in deferred.result
        assert results[-1].tool_use_id == "call-2-GetResourceGroup"
    else:
        assert execution_calls == [actions]
        assert all(not result.is_error for result in results)
