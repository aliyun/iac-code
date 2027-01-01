import json
import logging
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, call, patch

import pytest

from iac_code.agent.message import Message, ToolResultBlock, ToolUseBlock
from iac_code.commands.registry import PromptCommand
from iac_code.pipeline.engine.context import PipelineContext
from iac_code.pipeline.engine.step_executor import StepExecutor
from iac_code.pipeline.engine.step_spec import IncludeExcludeConfig, LoadedPipeline, StepSpec, StepSurfaceOverride
from iac_code.pipeline.engine.types import StepResult, StepStatus
from iac_code.services.telemetry.names import IacCodeAttr, PipelineAttr
from iac_code.skills.frontmatter import SkillFrontmatter
from iac_code.skills.skill_definition import SkillDefinition
from iac_code.tools.base import Tool, ToolContext, ToolRegistry, ToolResult
from iac_code.types.skill_source import SkillSource
from iac_code.types.stream_events import (
    AskUserQuestionEvent,
    MessageEndEvent,
    MessageStartEvent,
    ResourceObservedEvent,
    TextDeltaEvent,
    ToolResultEvent,
    ToolUseEndEvent,
    ToolUseStartEvent,
    Usage,
)

SIMPLE_DEPS = {"intent": [], "architecture": ["intent"]}


@pytest.mark.asyncio
async def test_fresh_recovery_keeps_clarification_results_paired_when_reusing_wiki(tmp_path, monkeypatch):
    import copy

    from iac_code.types.permissions import PermissionMode, ToolPermissionContext

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(tmp_path / "backup"))
    monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", "true")
    monkeypatch.setattr("iac_code.services.wiki_auto_search.get_iac_code_application_root", lambda: tmp_path)
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    (knowledge / "gpu.md").write_text("# GPU models\n\nB70 is the clarification fixture.\n", encoding="utf-8")

    class Provider:
        def __init__(self):
            self.requests = []

        def get_model_name(self):
            return "offline"

        def for_side_call(self, policy):
            return self

        async def complete(self, messages, **kwargs):
            keywords = ["B70"] if json.loads(messages[0].content)["input"] == "B70" else []
            return SimpleNamespace(text=json.dumps({"keywords": keywords}), usage=Usage(), usage_attribution=None)

        async def stream(self, messages, system, tools=None):
            self.requests.append(copy.deepcopy(messages))
            calls = set()
            for message in messages:
                for block in message.content if isinstance(message.content, list) else []:
                    if block.type == "tool_use":
                        calls.add(block.tool_use_id)
                    elif block.type == "tool_result":
                        assert block.tool_use_id in calls, "recovery sent an orphaned tool result"
            number = len(self.requests)
            yield MessageStartEvent(message_id=f"message-{number}")
            if number in {3, 5, 7}:
                yield TextDeltaEvent(text="Please complete the step.")
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())
                return
            name, arguments = (
                (
                    "ask_user_question",
                    {
                        "question": "Which model?",
                        "options": [{"id": "b70", "label": "B70"}],
                    },
                )
                if number == 1
                else (
                    "complete_step",
                    {"conclusion": {"result": "ok"}} if number == 8 else {},
                )
            )
            yield ToolUseStartEvent(tool_use_id=f"call-{number}", name=name)
            yield ToolUseEndEvent(tool_use_id=f"call-{number}", name=name, input=arguments)
            yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

    provider = Provider()
    step = StepSpec(
        step_id="probe",
        conclusion_field="answer",
        forward=None,
        prompt_file="",
        inject_tools=["ask_user_question"],
        config={"wiki_search_on_enter": True},
        conclusion_schema={"type": "object", "required": ["result"], "properties": {"result": {"type": "string"}}},
    )
    pipeline = LoadedPipeline(
        name="probe",
        steps=[step],
        context_dependencies={"answer": []},
        max_rollbacks=1,
        skills={},
    )
    executor = StepExecutor(
        provider,
        ToolRegistry(),
        pipeline,
        tmp_path,
        cwd=str(tmp_path),
        permission_context_getter=lambda: ToolPermissionContext(
            cwd=str(tmp_path),
            mode=PermissionMode.BYPASS_PERMISSIONS,
        ),
    )
    results = []
    answered = 0
    async for event in executor.execute(step, PipelineContext({"answer": []}), "session", "Explain this model"):
        if isinstance(event, AskUserQuestionEvent):
            answered += 1
            event.response_future.set_result({"free_text": "B70"})
        if isinstance(event, ToolResultEvent) and event.tool_name == "ask_user_question":
            # The fake model can finish recovery before asynchronous Wiki search completes.
            # Wait here so the test exercises reuse of a completed clarification search.
            loop = executor.current_agent_loop
            assert loop is not None
            work = loop._wiki_work
            assert work is not None and work.task is not None
            assert work.snapshot["dispatch_mode"] == "async"
            await work.task
            assert work.snapshot["status"] == "ready"
        if isinstance(event, StepResult):
            results.append(event)
    assert answered == 1
    assert len(provider.requests) == 8
    recovery_request = str(provider.requests[-1])
    assert recovery_request.count("<knowledge_search_results") == 1
    assert "clarification fixture" in recovery_request
    assert results[-1].status == StepStatus.COMPLETED
    assert results[-1].conclusion == {"result": "ok"}


def _make_step() -> StepSpec:
    return StepSpec(
        step_id="intent_parsing",
        conclusion_field="intent",
        forward="architecture_planning",
        prompt_file="prompts/intent_parsing.md",
        skill="iac-aliyun-intent",
    )


def _make_architecture_step() -> StepSpec:
    return StepSpec(
        step_id="architecture_planning",
        conclusion_field="architecture",
        forward="evaluate_candidates",
        prompt_file="prompts/architecture_planning.md",
        skill="iac-aliyun-architecture",
        conclusion_schema={
            "type": "object",
            "required": ["candidates"],
            "properties": {
                "candidates": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["name", "output_path", "products", "topology", "monthly_estimate", "pros", "cons"],
                    },
                }
            },
        },
    )


def _make_pipeline(skill_content: str = "# Skill") -> LoadedPipeline:
    return LoadedPipeline(
        name="test",
        steps=[_make_step(), _make_architecture_step()],
        context_dependencies=SIMPLE_DEPS,
        max_rollbacks=3,
        skills={"iac-aliyun-intent": skill_content, "iac-aliyun-architecture": "# Architecture"},
    )


def _make_executor(tmp_path: Path) -> StepExecutor:
    (tmp_path / "prompts").mkdir(exist_ok=True)
    (tmp_path / "prompts" / "intent_parsing.md").write_text("Parse intent.", encoding="utf-8")
    (tmp_path / "prompts" / "architecture_planning.md").write_text("Plan architecture.", encoding="utf-8")
    return StepExecutor(
        provider_manager=MagicMock(),
        base_tool_registry=ToolRegistry(),
        pipeline=_make_pipeline(),
        pipeline_dir=tmp_path,
    )


def test_step_executor_injects_exact_aliyun_delegated_executor(tmp_path: Path) -> None:
    from iac_code.tools.cloud.aliyun.ros_template_tools import RosValidateTemplateTool

    delegated = object()
    factory_calls = []

    def factory(action: str):
        factory_calls.append(action)
        return delegated

    pipeline = _make_pipeline()
    pipeline.pipeline_tools["ros_validate_template"] = RosValidateTemplateTool
    executor = StepExecutor(
        provider_manager=MagicMock(),
        base_tool_registry=ToolRegistry(),
        pipeline=pipeline,
        pipeline_dir=tmp_path,
        aliyun_delegated_executor_factory=factory,
    )

    tool = executor._instantiate_pipeline_tool(RosValidateTemplateTool, step=None)

    assert tool._delegated_executor is delegated
    assert factory_calls == ["ValidateTemplate"]


def _make_fake_agent_loop_class(events_to_yield):
    class FakeAgentLoop:
        def __init__(self, **kwargs):
            self.system_prompt = kwargs.get("system_prompt", "")
            self.tool_registry = kwargs.get("tool_registry")

        async def run_streaming(self, user_input, *, first_response_filter=None):
            for event in events_to_yield:
                yield event

        def get_context_usage(self):
            return {}

    return FakeAgentLoop


class _NamedTool(Tool):
    def __init__(self, name: str) -> None:
        self._name = name

    @property
    def name(self) -> str:
        return self._name

    @property
    def description(self) -> str:
        return self._name

    @property
    def input_schema(self) -> dict:
        return {"type": "object", "properties": {}}

    async def execute(self, *, tool_input: dict, context: ToolContext) -> ToolResult:
        return ToolResult.success("{}")


class _FakePipelineMCPPromptProvider:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    async def get_prompt(self, args: str, context) -> str:
        self.calls.append((args, context.session_id))
        return "pipeline expanded MCP prompt [{}]".format(args)


def _pipeline_mcp_prompt_command(provider: _FakePipelineMCPPromptProvider) -> PromptCommand:
    return PromptCommand(
        name="mcp__ros__review",
        description="Review with MCP",
        skill=SkillDefinition(
            name="mcp__ros__review",
            description="Review with MCP",
            frontmatter=SkillFrontmatter(description="Review with MCP"),
            content="",
            source=SkillSource.PROJECT,
            file_path="mcp://ros/prompt/review",
            content_length=0,
            _prompt_provider=provider,
        ),
        source=SkillSource.PROJECT,
    )


class TestStepExecutorToolSetup:
    def test_wiki_without_hook_does_not_interpret_upstream_data(self, tmp_path):
        executor = _make_executor(tmp_path)
        step = _make_architecture_step()
        step.config["wiki_search_on_enter"] = True
        step.description = "Plan architecture"
        context = PipelineContext(SIMPLE_DEPS)
        context.set_conclusion("intent", {"name": "not for search", "summary": "internal notes"})
        wiki = executor.build_agent_loop_context(step, context, "wiki-session").agent_loop._wiki_context
        assert wiki["enabled"] and wiki["seed"] == step.description
        assert wiki["query_source"] == "step_seed" and not wiki["keyword_guidance"]

    @pytest.mark.parametrize("local_ui", [False, True])
    @pytest.mark.parametrize("search_step", [False, True])
    def test_web_wiki_is_enabled_only_on_search_steps_without_an_environment_flag(
        self, tmp_path, monkeypatch, local_ui, search_step
    ):
        from contextlib import nullcontext

        from iac_code.services.wiki_auto_search import local_ui_auto_search

        monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
        monkeypatch.delenv("IAC_CODE_WIKI_AUTO_SEARCH", raising=False)
        executor = _make_executor(tmp_path)
        executor._surface = "a2a"  # Web pipelines reuse the A2A execution path.
        step = _make_step()
        step.config["wiki_search_on_enter"] = search_step
        with local_ui_auto_search() if local_ui else nullcontext():
            agent = executor.build_agent_loop_context(
                step, PipelineContext(SIMPLE_DEPS), "wiki-session", user_message="Explain ECS"
            ).agent_loop
        assert (agent._wiki_search is not None) is (local_ui and search_step)

    def test_complete_step_tool_registered(self, tmp_path):
        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx)
        assert tool_reg.get("complete_step") is not None

    def test_pipeline_local_compact_schema_is_not_used_before_a_conclusion_is_saved(self, tmp_path):
        executor = _make_executor(tmp_path)
        step = _make_step()
        step.config["compact_completion_schema"] = True
        step.conclusion_schema = {
            "type": "object",
            "required": ["status", "details"],
            "properties": {"status": {"type": "string"}, "details": {"type": "object"}},
        }

        complete_step = executor._build_step_tools(step, PipelineContext(SIMPLE_DEPS)).get("complete_step")

        assert complete_step is not None
        assert complete_step.input_schema["properties"]["conclusion"]["required"] == ["status", "details"]

    def test_pipeline_local_compact_schema_is_used_after_a_conclusion_is_saved(self, tmp_path):
        executor = _make_executor(tmp_path)
        step = _make_step()
        step.config["compact_completion_schema"] = True
        step.conclusion_schema = {
            "type": "object",
            "required": ["status", "details"],
            "properties": {"status": {"type": "string"}, "details": {"type": "object"}},
        }
        ctx = PipelineContext(SIMPLE_DEPS)
        ctx.set_conclusion("intent", {"status": "waiting", "details": {"saved": True}})

        complete_step = executor._build_step_tools(step, ctx).get("complete_step")

        assert complete_step is not None
        conclusion_schema = complete_step.input_schema["properties"]["conclusion"]
        assert conclusion_schema["required"] == ["status"]
        assert conclusion_schema["minProperties"] == 1

    def test_agent_loop_context_marks_pipeline_mode(self, tmp_path):
        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)
        executor.set_telemetry_correlation(pipeline_run_id="run-1")

        agent_context = executor.build_agent_loop_context(step, ctx, "test_session")

        assert agent_context.agent_loop is not None
        assert agent_context.agent_loop._pipeline_mode is True
        assert agent_context.agent_loop._telemetry_attributes == {
            IacCodeAttr.MODE: "pipeline",
            PipelineAttr.NAME: "test",
            PipelineAttr.RUN_ID: "run-1",
            PipelineAttr.STEP_ID: "intent_parsing",
        }

    def test_agent_loop_context_marks_sub_step_scope(self, tmp_path):
        executor = _make_executor(tmp_path)
        executor.set_telemetry_correlation(pipeline_run_id="run-1")
        executor.set_telemetry_scope(
            parent_step_id="evaluate_candidates",
            sub_pipeline_name="candidate_evaluation",
            sub_pipeline_id="candidate_evaluation_abc",
            candidate_index=2,
        )

        agent_context = executor.build_agent_loop_context(_make_step(), PipelineContext(SIMPLE_DEPS), "test_session")

        assert agent_context.agent_loop is not None
        assert agent_context.agent_loop._telemetry_attributes == {
            IacCodeAttr.MODE: "pipeline",
            PipelineAttr.NAME: "test",
            PipelineAttr.RUN_ID: "run-1",
            PipelineAttr.PARENT_STEP_ID: "evaluate_candidates",
            PipelineAttr.SUB_PIPELINE_NAME: "candidate_evaluation",
            PipelineAttr.SUB_PIPELINE_ID: "candidate_evaluation_abc",
            PipelineAttr.CANDIDATE_INDEX: 2,
            PipelineAttr.SUB_STEP_ID: "intent_parsing",
        }

    def test_agent_loop_context_preserves_ros_deploy_owned_stack_ids_from_seed(self, tmp_path):
        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)
        seed = {"ros_deploy_owned_stack_ids": {"stack-failed": {"action": "create"}}}

        agent_context = executor.build_agent_loop_context(
            step,
            ctx,
            "test_session",
            completion_guard_state_seed=seed,
        )

        assert agent_context.completion_guard_state["ros_deploy_owned_stack_ids"] == {
            "stack-failed": {"action": "create"}
        }

    def test_pipeline_local_fresh_resume_hides_history_but_preserves_guard_evidence(self, tmp_path):
        executor = _make_executor(tmp_path)
        step = _make_step()
        step.config["fresh_agent_context_on_resume"] = True
        ctx = PipelineContext(SIMPLE_DEPS)
        ctx.set_conclusion("intent", {"status": "waiting"})
        resume_messages = [
            Message(
                role="assistant",
                content=[
                    ToolUseBlock(
                        id="validate_1",
                        name="ros_validate_template",
                        input={"template_url": "templates/main.yml"},
                    )
                ],
            ),
            Message(
                role="user",
                content=[
                    ToolResultBlock(
                        tool_use_id="validate_1",
                        content='{"success": true}',
                        is_error=False,
                    )
                ],
            ),
        ]

        agent_context = executor.build_agent_loop_context(
            step,
            ctx,
            "test_session",
            user_message="确认",
            resume_messages=resume_messages,
        )

        assert agent_context.agent_loop is not None
        assert agent_context.agent_loop.context_manager.get_context_messages() == []
        assert "ros_validate_template" in agent_context.completion_guard_state["successful_tools"]
        assert agent_context.completion_guard_state["tool_result_records"]

    def test_pipeline_local_in_step_question_resume_keeps_history_without_saved_conclusion(self, tmp_path):
        executor = _make_executor(tmp_path)
        step = _make_step()
        step.config["fresh_agent_context_on_resume"] = True
        resume_messages = [Message(role="assistant", content="请补充一个参数")]

        agent_context = executor.build_agent_loop_context(
            step,
            PipelineContext(SIMPLE_DEPS),
            "test_session",
            user_message="参数值",
            resume_messages=resume_messages,
        )

        assert agent_context.agent_loop is not None
        assert agent_context.agent_loop.context_manager.get_context_messages() == resume_messages

    def test_full_tools_when_step_returns_none(self, tmp_path):
        registry = ToolRegistry()

        class DummyTool:
            name = "dummy"

        registry._tools["dummy"] = DummyTool()

        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Parse.", encoding="utf-8")
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=registry,
            pipeline=_make_pipeline(),
            pipeline_dir=tmp_path,
        )
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx)
        assert tool_reg.get("dummy") is not None
        assert tool_reg.get("complete_step") is not None

    def test_tools_include_can_register_pipeline_local_tools(self, tmp_path):
        from iac_code.pipeline.engine.loader import load_pipeline_dir

        selling_dir = Path(__file__).resolve().parents[3] / "src" / "iac_code" / "pipeline" / "selling"
        loaded = load_pipeline_dir(selling_dir, feature_flag_overrides={"enable_reviewing": True})
        review_step = next(
            step for step in loaded.sub_pipelines["evaluate_candidate"].steps if step.step_id == "reviewing"
        )

        registry = ToolRegistry()
        registry.register_default_tools()
        registry.register(_NamedTool("aliyun_doc_search"))
        registry.register(_NamedTool("aliyun_api_doc"))
        registry.register(_NamedTool("write_memory"))
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=registry,
            pipeline=loaded,
            pipeline_dir=selling_dir,
            cwd=str(tmp_path),
        )

        tool_reg = executor._build_step_tools(review_step, PipelineContext({"template": []}))

        assert tool_reg.get("read_file") is not None
        assert tool_reg.get("edit_file") is not None
        assert tool_reg.get("ros_validate_template") is not None
        assert tool_reg.get("aliyun_api_doc") is not None
        assert tool_reg.get("aliyun_api") is None
        assert tool_reg.get("infraguard_scan") is not None
        assert tool_reg.get("write_memory") is None
        assert tool_reg.get("bash") is None


class TestStepExecutor:
    @pytest.mark.asyncio
    async def test_yields_agent_events_and_step_result(self, tmp_path):
        events = [
            TextDeltaEvent(text="Analyzing..."),
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(
                tool_use_id="tu_1",
                name="complete_step",
                input={"conclusion": {"type": "e-commerce"}},
            ),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="步骤完成"),
        ]
        fake_loop = _make_fake_agent_loop_class(events)
        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", fake_loop):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        text_events = [e for e in collected if isinstance(e, TextDeltaEvent)]
        assert len(text_events) == 1
        assert text_events[0].text == "Analyzing..."

        results = [e for e in collected if isinstance(e, StepResult)]
        assert len(results) == 1
        assert results[0].conclusion == {"type": "e-commerce"}

    @pytest.mark.asyncio
    async def test_detects_rollback_request(self, tmp_path):
        events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(
                tool_use_id="tu_1",
                name="complete_step",
                input={
                    "conclusion": {"cost": 5000},
                    "rollback_request": {"target_step": "spec_recommending", "reason": "cost_too_high"},
                },
            ),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok"),
        ]
        fake_loop = _make_fake_agent_loop_class(events)
        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", fake_loop):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        results = [e for e in collected if isinstance(e, StepResult)]
        assert results[0].rollback_request == ("spec_recommending", "cost_too_high")

    @pytest.mark.asyncio
    async def test_completion_guard_records_deep_copy_of_nested_tool_input(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "reviewing.md").write_text("Review.", encoding="utf-8")
        step = StepSpec(
            step_id="reviewing",
            conclusion_field="template",
            forward=None,
            prompt_file="prompts/reviewing.md",
            conclusion_schema={
                "type": "object",
                "required": ["file_path", "validated"],
                "properties": {
                    "file_path": {"type": "string"},
                    "validated": {"type": "boolean"},
                },
            },
            completion_guards=[
                {
                    "when_conclusion_field_equals": {"validated": True},
                    "require_tool_result": {
                        "tool": "generic_validator",
                        "match_conclusion_field": "file_path",
                        "match_result_field": "input.params.target",
                    },
                }
            ],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"template": []},
            max_rollbacks=3,
            skills={},
        )

        class FakeAgentLoop:
            def __init__(self, **kwargs):
                self.tool_registry = kwargs["tool_registry"]
                self.calls = 0

            async def run_streaming(self, user_input):
                self.calls += 1
                if self.calls > 1:
                    return

                validate_input = {"params": {"target": "template.yaml"}}
                yield ToolUseStartEvent(tool_use_id="validate_1", name="generic_validator")
                yield ToolUseEndEvent(tool_use_id="validate_1", name="generic_validator", input=validate_input)
                validate_input["params"].pop("target")
                validate_input["params"]["body"] = "ROSTemplateFormatVersion: '2015-09-01'"
                yield ToolResultEvent(
                    tool_use_id="validate_1",
                    tool_name="generic_validator",
                    result=json.dumps({"Description": "Valid"}),
                )

                complete_input = {"conclusion": {"file_path": "template.yaml", "validated": True}}
                yield ToolUseStartEvent(tool_use_id="done_1", name="complete_step")
                yield ToolUseEndEvent(tool_use_id="done_1", name="complete_step", input=complete_input)
                complete_tool = self.tool_registry.get("complete_step")
                assert complete_tool is not None
                complete_result = await complete_tool.execute(tool_input=complete_input, context=ToolContext())
                yield ToolResultEvent(
                    tool_use_id="done_1",
                    tool_name="complete_step",
                    result=complete_result.content,
                    is_error=complete_result.is_error,
                    metadata=complete_result.metadata,
                )

        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop):
            async for event in executor.execute(step, PipelineContext({"template": []}), "session"):
                collected.append(event)

        results = [event for event in collected if isinstance(event, StepResult)]
        assert len(results) == 1
        assert results[0].status == StepStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_resource_observed_event_records_create_but_not_wait_stack_ownership(self, tmp_path):
        from iac_code.pipeline.selling.tools.ros_deploy_tool import RosDeployTool

        (tmp_path / "prompts").mkdir()
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Parse intent.", encoding="utf-8")
        pipeline = _make_pipeline()
        pipeline.pipeline_tools["ros_deploy"] = RosDeployTool
        step = _make_step()
        step.inject_tools = ["ros_deploy"]

        class FakeAgentLoop:
            def __init__(self, **kwargs):
                self.tool_registry = kwargs["tool_registry"]

            async def run_streaming(self, user_input):
                deploy_tool = self.tool_registry.get("ros_deploy")
                assert isinstance(deploy_tool, RosDeployTool)

                yield ToolUseStartEvent(tool_use_id="create_1", name="ros_deploy")
                yield ToolUseEndEvent(
                    tool_use_id="create_1",
                    name="ros_deploy",
                    input={"action": "create", "stack_name": "demo"},
                )
                yield ResourceObservedEvent(
                    provider="ros",
                    resource_type="stack",
                    resource_id="stack-created",
                    action="CreateStack",
                    tool_name="ros_stack",
                    tool_use_id="create_1",
                )
                assert deploy_tool._is_owned_stack("stack-created")

                yield ToolUseStartEvent(tool_use_id="wait_1", name="ros_deploy")
                yield ToolUseEndEvent(
                    tool_use_id="wait_1",
                    name="ros_deploy",
                    input={"action": "wait", "stack_id": "stack-external"},
                )
                yield ResourceObservedEvent(
                    provider="ros",
                    resource_type="stack",
                    resource_id="stack-external",
                    action="CreateStack",
                    tool_name="ros_stack",
                    tool_use_id="wait_1",
                )
                assert not deploy_tool._is_owned_stack("stack-external")

                conclusion = {"type": "iac-code-web"}
                yield ToolUseStartEvent(tool_use_id="done_1", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="done_1",
                    name="complete_step",
                    input={"conclusion": conclusion},
                )
                yield ToolResultEvent(
                    tool_use_id="done_1",
                    tool_name="complete_step",
                    result="ok",
                )

        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop):
            async for event in executor.execute(step, PipelineContext(SIMPLE_DEPS), "session"):
                collected.append(event)

        results = [event for event in collected if isinstance(event, StepResult)]
        assert len(results) == 1
        assert results[0].status == StepStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_permission_resumed_tool_result_is_recorded_for_completion_guard(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "deploying.md").write_text("Deploy.", encoding="utf-8")
        deploy_input = {
            "action": "create",
            "region_id": "cn-hangzhou",
            "stack_name": "permission-resume",
        }
        resume_messages = [
            Message(
                role="assistant",
                content=[ToolUseBlock(id="deploy_1", name="ros_deploy", input=deploy_input)],
            )
        ]

        step = StepSpec(
            step_id="deploying",
            conclusion_field="deployment",
            forward=None,
            prompt_file="prompts/deploying.md",
            conclusion_schema={
                "type": "object",
                "required": ["status"],
                "additionalProperties": False,
                "properties": {"status": {"type": "string", "enum": ["success", "failed"]}},
            },
            completion_guards=[
                {
                    "when_conclusion_field_equals": {"status": "success"},
                    "require_tool_result": {
                        "tool": "ros_deploy",
                        "action_in": ["create"],
                        "is_success": True,
                        "status_in": ["CREATE_COMPLETE"],
                    },
                    "message": "success requires a real ros_deploy CREATE_COMPLETE result",
                }
            ],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"deployment": []},
            max_rollbacks=3,
            skills={},
        )

        class FakeAgentLoop:
            def __init__(self, **kwargs):
                self.tool_registry = kwargs["tool_registry"]

            async def resume_permission_boundary(self, checkpoint):
                assert checkpoint["toolUseId"] == "deploy_1"
                yield ToolResultEvent(
                    tool_use_id="deploy_1",
                    tool_name="ros_deploy",
                    result=json.dumps(
                        {
                            "stack_id": "stack-real",
                            "status": "CREATE_COMPLETE",
                            "is_success": True,
                            "outputs": {"VpcId": "vpc-real"},
                        }
                    ),
                )

            async def run_streaming(self, user_input, *, first_response_filter=None):
                del user_input
                complete_input = {"conclusion": {"status": "success"}}
                yield ToolUseStartEvent(tool_use_id="done_1", name="complete_step")
                yield ToolUseEndEvent(tool_use_id="done_1", name="complete_step", input=complete_input)
                complete_tool = self.tool_registry.get("complete_step")
                assert complete_tool is not None
                result = await complete_tool.execute(tool_input=complete_input, context=ToolContext())
                yield ToolResultEvent(
                    tool_use_id="done_1",
                    tool_name="complete_step",
                    result=result.content,
                    is_error=result.is_error,
                    metadata=result.metadata,
                )

        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        checkpoint = {
            "toolUseId": "deploy_1",
            "continuationFrame": {"orderedToolUseIds": ["deploy_1"]},
        }

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop):
            async for event in executor.execute(
                step,
                PipelineContext({"deployment": []}),
                "session",
                resume_messages=resume_messages,
                permission_checkpoint=checkpoint,
            ):
                collected.append(event)

        results = [event for event in collected if isinstance(event, StepResult)]
        assert results[-1].status == StepStatus.COMPLETED
        assert results[-1].conclusion == {"status": "success"}

    @pytest.mark.asyncio
    async def test_resource_selection_resume_preserves_empty_options_signal(self, tmp_path):
        resume_messages = [
            Message(
                role="assistant",
                content=[
                    ToolUseBlock(
                        id="select_1",
                        name="select_cloud_resource",
                        input={"question": "Select an instance", "selector_id": "ecs.instance"},
                    )
                ],
            )
        ]
        captured: dict = {}

        class FakeAgentLoop:
            def __init__(self, **kwargs):
                self.tool_registry = kwargs["tool_registry"]

            async def resume_resource_selection_boundary(self, _frame, **kwargs):
                captured.update(kwargs)
                if False:
                    yield None

        executor = _make_executor(tmp_path)
        checkpoint = {
            "inputId": "resource-" + "a" * 32,
            "toolUseId": "select_1",
            "profileHash": "sha256:test",
            "selector": {"id": "ecs.instance"},
            "continuationFrame": {"orderedToolUseIds": ["select_1"]},
            "response": {"status": "canceled", "optionsEmpty": True},
        }

        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop):
            async for _event in executor.execute(
                _make_step(),
                PipelineContext(SIMPLE_DEPS),
                "session",
                resume_messages=resume_messages,
                resource_selection_checkpoint=checkpoint,
            ):
                pass

        assert captured["response"] == {
            "status": "canceled",
            "input_id": "resource-" + "a" * 32,
            "selector_id": "ecs.instance",
            "options_empty": True,
        }

    @pytest.mark.asyncio
    async def test_completion_guard_reads_externalized_tool_result_metadata(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "reviewing.md").write_text("Review.", encoding="utf-8")
        stored_result_path = tmp_path / "externalized-scan.json"
        payload = {
            "passed": True,
            "file_path": "templates/main.yaml",
            "file_sha256": "abc123",
            "file_content": "x" * 60_000,
        }
        stored_result = json.dumps(payload)
        stored_result_path.write_text(stored_result, encoding="utf-8")
        preview = stored_result[:2000] + "\n\n... [truncated - full output saved externally]"
        step = StepSpec(
            step_id="reviewing",
            conclusion_field="template",
            forward=None,
            prompt_file="prompts/reviewing.md",
            conclusion_schema={
                "type": "object",
                "required": ["file_path", "review_passed"],
                "properties": {
                    "file_path": {"type": "string"},
                    "review_passed": {"type": "boolean"},
                },
            },
            completion_guards=[
                {
                    "when_conclusion_field_equals": {"review_passed": True},
                    "require_tool_result": {
                        "tool": "infraguard_scan",
                        "result_field_equals": {"passed": True},
                        "required_result_fields": ["file_sha256"],
                        "match_conclusion_field": "file_path",
                        "match_result_field": "file_path",
                    },
                }
            ],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"template": []},
            max_rollbacks=3,
            skills={},
        )

        class FakeAgentLoop:
            def __init__(self, **kwargs):
                self.tool_registry = kwargs["tool_registry"]
                self.calls = 0

            async def run_streaming(self, user_input):
                self.calls += 1
                if self.calls > 1:
                    return

                scan_input = {"file_path": "templates/main.yaml"}
                yield ToolUseStartEvent(tool_use_id="scan_1", name="infraguard_scan")
                yield ToolUseEndEvent(tool_use_id="scan_1", name="infraguard_scan", input=scan_input)
                yield ToolResultEvent(
                    tool_use_id="scan_1",
                    tool_name="infraguard_scan",
                    result=preview,
                    metadata={"_iac_code_externalized_result_path": str(stored_result_path)},
                )

                complete_input = {
                    "conclusion": {
                        "file_path": "templates/main.yaml",
                        "review_passed": True,
                    }
                }
                yield ToolUseStartEvent(tool_use_id="done_1", name="complete_step")
                yield ToolUseEndEvent(tool_use_id="done_1", name="complete_step", input=complete_input)
                complete_tool = self.tool_registry.get("complete_step")
                assert complete_tool is not None
                complete_result = await complete_tool.execute(tool_input=complete_input, context=ToolContext())
                yield ToolResultEvent(
                    tool_use_id="done_1",
                    tool_name="complete_step",
                    result=complete_result.content,
                    is_error=complete_result.is_error,
                    metadata=complete_result.metadata,
                )

        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop):
            async for event in executor.execute(step, PipelineContext({"template": []}), "session"):
                collected.append(event)

        results = [event for event in collected if isinstance(event, StepResult)]
        assert len(results) == 1
        assert results[0].status == StepStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_failed_when_no_complete_step(self, tmp_path):
        events = [TextDeltaEvent(text="Done analyzing.")]
        fake_loop = _make_fake_agent_loop_class(events)
        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", fake_loop):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        results = [e for e in collected if isinstance(e, StepResult)]
        assert len(results) == 1
        assert results[0].error == "No conclusion extracted"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("reason", ["stream_error", "max_turns", "length", "max_tokens"])
    async def test_failed_completion_preserves_model_termination_cause(self, tmp_path, reason):
        events = [MessageEndEvent(stop_reason=reason, usage=Usage())]
        executor = _make_executor(tmp_path)
        with patch("iac_code.agent.agent_loop.AgentLoop", _make_fake_agent_loop_class(events)):
            collected = [
                event async for event in executor.execute(_make_step(), PipelineContext(SIMPLE_DEPS), "test_session")
            ]
        results = [event for event in collected if isinstance(event, StepResult)]
        assert len(results) == 1
        assert results[0].status == StepStatus.FAILED
        assert results[0].error == f"No conclusion extracted (agent stop reason: {reason})"

    @pytest.mark.asyncio
    async def test_successful_complete_step_is_not_overridden_by_later_model_limit(self, tmp_path):
        events = [
            ToolUseStartEvent(tool_use_id="c", name="complete_step"),
            ToolUseEndEvent(tool_use_id="c", name="complete_step", input={"conclusion": {"business": "website"}}),
            ToolResultEvent(tool_use_id="c", tool_name="complete_step", result="ok", is_error=False),
            MessageEndEvent(stop_reason="max_turns", usage=Usage()),
        ]
        executor = _make_executor(tmp_path)
        with patch("iac_code.agent.agent_loop.AgentLoop", _make_fake_agent_loop_class(events)):
            collected = [
                event async for event in executor.execute(_make_step(), PipelineContext(SIMPLE_DEPS), "test_session")
            ]
        results = [event for event in collected if isinstance(event, StepResult)]
        assert results[0].status == StepStatus.COMPLETED
        assert results[0].conclusion == {"business": "website"}

    @pytest.mark.asyncio
    async def test_nudge_retry_succeeds_on_second_attempt(self, tmp_path, caplog):
        """When LLM forgets complete_step on first attempt, nudge makes it call on retry."""
        call_count = [0]
        first_events = [TextDeltaEvent(text="Waiting for user...")]
        second_events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(tool_use_id="tu_1", name="complete_step", input={"conclusion": {"deployed": True}}),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok"),
        ]

        class FakeAgentLoopMultiCall:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")

            async def run_streaming(self, user_input, *, first_response_filter=None):
                call_count[0] += 1
                events = first_events if call_count[0] == 1 else second_events
                for event in events:
                    yield event

        executor = _make_executor(tmp_path)
        executor._observability.step_nudged = MagicMock()
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)
        caplog.set_level(logging.INFO, logger="iac_code.pipeline.engine.step_executor")

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoopMultiCall):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        results = [e for e in collected if isinstance(e, StepResult)]
        assert len(results) == 1
        assert results[0].status.value == "completed"
        assert results[0].conclusion == {"deployed": True}
        assert call_count[0] == 2
        executor._observability.step_nudged.assert_called_once_with(
            step_id="intent_parsing",
            nudge_count=1,
            max_nudges=2,
            session_id="test_session",
        )

        expected_log_message = (
            "Pipeline step nudge issued: step_id=intent_parsing nudge_count=1 max_nudges=2 session_id=test_session"
        )
        nudge_logs = [record for record in caplog.records if record.message == expected_log_message]
        assert len(nudge_logs) == 1
        assert nudge_logs[0].step_id == "intent_parsing"
        assert nudge_logs[0].nudge_count == 1
        assert nudge_logs[0].max_nudges == 2
        assert nudge_logs[0].session_id == "test_session"

    @pytest.mark.asyncio
    async def test_nudge_after_invalid_complete_step_includes_schema_error_and_wrapper(self, tmp_path):
        call_inputs: list[str] = []

        class FakeAgentLoopInvalidThenValid:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")

            async def run_streaming(self, user_input, *, first_response_filter=None):
                call_inputs.append(user_input)
                if len(call_inputs) == 1:
                    yield ToolUseStartEvent(tool_use_id="tu_bad", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="tu_bad",
                        name="complete_step",
                        input={"is_infra_intent": True, "confidence": "medium"},
                    )
                    yield ToolResultEvent(
                        tool_use_id="tu_bad",
                        tool_name="complete_step",
                        result=(
                            "Invalid input for tool 'complete_step': 'conclusion' is a required property. "
                            "Please provide all required parameters as defined in the tool schema."
                        ),
                        is_error=True,
                    )
                    return

                yield ToolUseStartEvent(tool_use_id="tu_good", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="tu_good",
                    name="complete_step",
                    input={"conclusion": {"is_infra_intent": True, "confidence": "medium"}},
                )
                yield ToolResultEvent(tool_use_id="tu_good", tool_name="complete_step", result="ok")

        executor = _make_executor(tmp_path)
        executor._observability.step_nudged = MagicMock()
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoopInvalidThenValid):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        assert len(call_inputs) == 2
        retry_prompt = call_inputs[1]
        assert "上一次 complete_step 调用失败" in retry_prompt
        assert "'conclusion' is a required property" in retry_prompt
        assert '{"conclusion": {...}}' in retry_prompt
        assert "不要重复" in retry_prompt
        assert "is_infra_intent" in retry_prompt

        results = [event for event in collected if isinstance(event, StepResult)]
        assert results[-1].status == StepStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_nudge_after_invalid_complete_step_uses_current_step_schema(self, tmp_path):
        call_inputs: list[str] = []

        class FakeAgentLoopInvalidThenValid:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")

            async def run_streaming(self, user_input, *, first_response_filter=None):
                call_inputs.append(user_input)
                if len(call_inputs) == 1:
                    yield ToolUseStartEvent(tool_use_id="tu_bad", name="complete_step")
                    yield ToolUseEndEvent(tool_use_id="tu_bad", name="complete_step", input={})
                    yield ToolResultEvent(
                        tool_use_id="tu_bad",
                        tool_name="complete_step",
                        result=(
                            "Invalid input for tool 'complete_step': 'conclusion' is a required property. "
                            "Please provide all required parameters as defined in the tool schema."
                        ),
                        is_error=True,
                    )
                    return

                yield ToolUseStartEvent(tool_use_id="tu_good", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="tu_good",
                    name="complete_step",
                    input={"conclusion": {"candidates": []}},
                )
                yield ToolResultEvent(tool_use_id="tu_good", tool_name="complete_step", result="ok")

        executor = _make_executor(tmp_path)
        step = _make_architecture_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoopInvalidThenValid):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        assert len(call_inputs) == 2
        retry_prompt = call_inputs[1]
        assert "architecture_planning" in retry_prompt
        assert "candidates" in retry_prompt
        assert "is_infra_intent" not in retry_prompt

        results = [event for event in collected if isinstance(event, StepResult)]
        assert results[-1].status == StepStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_fresh_recovery_loop_after_repeated_empty_complete_step(self, tmp_path):
        call_inputs: list[tuple[int, str]] = []
        instances: list[object] = []

        class FakeAgentLoopRepeatedInvalidThenFreshValid:
            def __init__(self, **kwargs):
                self.index = len(instances)
                instances.append(self)

            async def run_streaming(self, user_input, *, first_response_filter=None):
                call_inputs.append((self.index, user_input))
                if self.index == 0:
                    yield ToolUseStartEvent(tool_use_id=f"tu_bad_{len(call_inputs)}", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id=f"tu_bad_{len(call_inputs)}",
                        name="complete_step",
                        input={},
                    )
                    yield ToolResultEvent(
                        tool_use_id=f"tu_bad_{len(call_inputs)}",
                        tool_name="complete_step",
                        result=(
                            "Invalid input for tool 'complete_step': 'conclusion' is a required property\n"
                            "当前步骤：architecture_planning"
                        ),
                        is_error=True,
                    )
                    return

                yield ToolUseStartEvent(tool_use_id="tu_good", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="tu_good",
                    name="complete_step",
                    input={"conclusion": {"candidates": [{"name": "基础方案"}]}},
                )
                yield ToolResultEvent(tool_use_id="tu_good", tool_name="complete_step", result="ok")

        executor = _make_executor(tmp_path)
        step = _make_architecture_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoopRepeatedInvalidThenFreshValid):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        assert len(instances) == 2
        assert [index for index, _ in call_inputs] == [0, 0, 0, 1]
        assert "重新执行当前步骤" in call_inputs[-1][1]
        assert "architecture_planning" in call_inputs[-1][1]
        assert "candidates" in call_inputs[-1][1]

        results = [event for event in collected if isinstance(event, StepResult)]
        assert results[-1].status == StepStatus.COMPLETED
        assert results[-1].conclusion == {"candidates": [{"name": "基础方案"}]}

    @pytest.mark.asyncio
    async def test_fresh_recovery_loop_preserves_rollback_budget(self, tmp_path):
        instances: list[object] = []

        class FakeAgentLoopRepeatedInvalidThenRollback:
            def __init__(self, **kwargs):
                self.index = len(instances)
                self.tool_registry = kwargs.get("tool_registry")
                instances.append(self)

            async def run_streaming(self, user_input, *, first_response_filter=None):
                if self.index == 0:
                    yield ToolUseStartEvent(tool_use_id="tu_bad", name="complete_step")
                    yield ToolUseEndEvent(tool_use_id="tu_bad", name="complete_step", input={})
                    yield ToolResultEvent(
                        tool_use_id="tu_bad",
                        tool_name="complete_step",
                        result=(
                            "Invalid input for tool 'complete_step': 'conclusion' is a required property\n"
                            "当前步骤：architecture_planning"
                        ),
                        is_error=True,
                    )
                    return

                tool = self.tool_registry.get("complete_step")
                tool_input = {
                    "conclusion": {
                        "candidates": [
                            {
                                "name": "基础方案",
                                "output_path": "plan-a.yaml",
                                "products": ["ECS"],
                                "topology": "single node",
                                "monthly_estimate": "CNY 100",
                                "pros": ["simple"],
                                "cons": ["limited"],
                            }
                        ]
                    },
                    "rollback_request": {"target_step": "intent_parsing", "reason": "redo"},
                }
                tool_result = await tool.execute(tool_input=tool_input, context=ToolContext())
                yield ToolUseStartEvent(tool_use_id="tu_recovery", name="complete_step")
                yield ToolUseEndEvent(tool_use_id="tu_recovery", name="complete_step", input=tool_input)
                yield ToolResultEvent(
                    tool_use_id="tu_recovery",
                    tool_name="complete_step",
                    result=tool_result.content,
                    is_error=tool_result.is_error,
                    metadata=tool_result.metadata,
                )

        executor = _make_executor(tmp_path)
        step = _make_architecture_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoopRepeatedInvalidThenRollback):
            async for event in executor.execute(
                step,
                ctx,
                "test_session",
                rollback_targets=["intent_parsing"],
                rollback_count=5,
                max_rollbacks=5,
            ):
                collected.append(event)

        results = [event for event in collected if isinstance(event, StepResult)]
        assert len(instances) == 2
        assert results[-1].status == StepStatus.FAILED
        assert results[-1].rollback_request is None

    def test_nudge_after_completion_guard_error_asks_required_tool_first(self, tmp_path):
        nudge = StepExecutor._build_complete_step_nudge(
            "这个输入需要先向用户澄清。请先调用 ask_user_question，收到工具结果后再调用 complete_step。",
            {"conclusion": {"is_infra_intent": True, "confidence": "medium"}},
        )

        assert "先调用 ask_user_question" in nudge
        assert "收到 ask_user_question 的工具结果后" in nudge
        assert "不要再次直接调用 complete_step" in nudge

    def test_pipeline_local_compact_nudge_does_not_repeat_large_input_or_schema(self):
        step = _make_step()
        step.config["compact_completion_errors"] = True
        step.conclusion_schema = {
            "type": "object",
            "required": ["status"],
            "properties": {
                "status": {"type": "string", "enum": ["waiting", "done"]},
                "payload": {"type": "string", "description": "schema-secret" * 1000},
            },
        }

        nudge = StepExecutor._build_complete_step_nudge(
            "unexpected field",
            {"conclusion": {"status": "done", "payload": "input-secret" * 1000}},
            step,
        )

        assert "schema-secret" not in nudge
        assert "input-secret" not in nudge
        assert '"fields": ["payload", "status"]' in nudge
        assert len(nudge) < 1200

    def test_compact_nudge_uses_model_input_schema_not_full_runtime_schema(self):
        step = _make_step()
        step.config["compact_completion_errors"] = True
        step.conclusion_schema = {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["awaiting_selection"]},
                "candidates": {"type": "array"},
                "options": {"type": "array"},
            },
        }
        step.completion_input_schema = {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["awaiting_selection"]},
                "intent": {"type": "object"},
            },
        }

        nudge = StepExecutor._build_complete_step_nudge("missing detail", {}, step)
        recovery = StepExecutor._build_fresh_complete_step_recovery_nudge("missing detail", {}, step)

        for message in (nudge, recovery):
            assert "允许的 conclusion 顶层字段：intent, status" in message
            assert "candidates" not in message
            assert "options" not in message

    @pytest.mark.asyncio
    async def test_step_result_metadata_supplies_normalized_incremental_conclusion(self, tmp_path):
        normalized = {"status": "confirmed", "stable": "preserved"}
        events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(
                tool_use_id="tu_1",
                name="complete_step",
                input={"conclusion": {"status": "confirmed"}},
            ),
            ToolResultEvent(
                tool_use_id="tu_1",
                tool_name="complete_step",
                result="ok",
                metadata={
                    "step_result": StepResult(
                        step_id="intent_parsing",
                        status=StepStatus.COMPLETED,
                        conclusion=normalized,
                    )
                },
            ),
        ]
        executor = _make_executor(tmp_path)
        ctx = PipelineContext(SIMPLE_DEPS)

        with patch("iac_code.agent.agent_loop.AgentLoop", _make_fake_agent_loop_class(events)):
            results = [
                event
                async for event in executor.execute(_make_step(), ctx, "test_session")
                if isinstance(event, StepResult)
            ]

        assert results[-1].conclusion == normalized
        assert ctx.get_conclusion("intent") == normalized

    @pytest.mark.asyncio
    async def test_no_nudge_when_initial_attempt_completes(self, tmp_path, caplog):
        events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(tool_use_id="tu_1", name="complete_step", input={"conclusion": {"ok": True}}),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok"),
        ]
        fake_loop = _make_fake_agent_loop_class(events)
        executor = _make_executor(tmp_path)
        executor._observability.step_nudged = MagicMock()
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)
        caplog.set_level(logging.INFO, logger="iac_code.pipeline.engine.step_executor")

        with patch("iac_code.agent.agent_loop.AgentLoop", fake_loop):
            async for _ in executor.execute(step, ctx, "test_session"):
                pass

        executor._observability.step_nudged.assert_not_called()
        assert not [record for record in caplog.records if record.message.startswith("Pipeline step nudge issued:")]

    @pytest.mark.asyncio
    async def test_exhausted_retries_emit_two_nudges(self, tmp_path, caplog):
        call_count = [0]

        class FakeAgentLoopNoComplete:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")

            async def run_streaming(self, user_input, *, first_response_filter=None):
                call_count[0] += 1
                yield TextDeltaEvent(text=f"attempt {call_count[0]}")

        executor = _make_executor(tmp_path)
        executor._observability.step_nudged = MagicMock()
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)
        caplog.set_level(logging.INFO, logger="iac_code.pipeline.engine.step_executor")

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoopNoComplete):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        results = [e for e in collected if isinstance(e, StepResult)]
        assert len(results) == 1
        assert results[0].status == StepStatus.FAILED
        assert results[0].error == "No conclusion extracted"
        assert call_count[0] == 3
        assert executor._observability.step_nudged.call_args_list == [
            call(step_id="intent_parsing", nudge_count=1, max_nudges=2, session_id="test_session"),
            call(step_id="intent_parsing", nudge_count=2, max_nudges=2, session_id="test_session"),
        ]

        nudge_logs = [record.message for record in caplog.records if record.message.startswith("Pipeline step nudge")]
        assert nudge_logs == [
            "Pipeline step nudge issued: step_id=intent_parsing nudge_count=1 max_nudges=2 session_id=test_session",
            "Pipeline step nudge issued: step_id=intent_parsing nudge_count=2 max_nudges=2 session_id=test_session",
        ]

    @pytest.mark.asyncio
    async def test_sets_conclusion_on_context(self, tmp_path):
        events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(
                tool_use_id="tu_1",
                name="complete_step",
                input={"conclusion": {"type": "e-commerce"}},
            ),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok"),
        ]
        fake_loop = _make_fake_agent_loop_class(events)
        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        with patch("iac_code.agent.agent_loop.AgentLoop", fake_loop):
            async for _ in executor.execute(step, ctx, "test_session"):
                pass

        assert ctx.get_conclusion("intent") == {"type": "e-commerce"}

    @pytest.mark.asyncio
    async def test_user_message_overrides_initial_prompt(self, tmp_path):
        captured_input = {}
        events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(tool_use_id="tu_1", name="complete_step", input={"conclusion": {"ok": True}}),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok"),
        ]

        class CapturingAgentLoop:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")

            async def run_streaming(self, user_input):
                captured_input["value"] = user_input
                for event in events:
                    yield event

        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        with patch("iac_code.agent.agent_loop.AgentLoop", CapturingAgentLoop):
            async for _ in executor.execute(step, ctx, "test_session", user_message="帮我搭建电商网站"):
                pass

        assert captured_input["value"] == "帮我搭建电商网站"

    @pytest.mark.asyncio
    async def test_user_message_mcp_prompt_command_expands_before_agent_stream(self, tmp_path):
        provider = _FakePipelineMCPPromptProvider()
        command = _pipeline_mcp_prompt_command(provider)
        loops = []

        class CapturingAgentLoop:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")
                self.run_prompts: list[str] = []
                self.injected: list[str] = []
                self.continued = False
                loops.append(self)

            def inject_user_message(self, message: str) -> None:
                self.injected.append(message)

            async def continue_streaming(self):
                self.continued = True
                yield ToolUseStartEvent(tool_use_id="tu_1", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="tu_1",
                    name="complete_step",
                    input={"conclusion": {"ok": True}},
                )
                yield ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok")

            async def run_streaming(self, user_input):
                self.run_prompts.append(user_input)
                yield ToolUseStartEvent(tool_use_id="tu_1", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="tu_1",
                    name="complete_step",
                    input={"conclusion": {"ok": True}},
                )
                yield ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok")

        executor = _make_executor(tmp_path)
        executor._auto_trigger_skills = [command]
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", CapturingAgentLoop):
            async for event in executor.execute(
                step,
                ctx,
                "test_session",
                user_message="/mcp__ros__review template=vpc",
            ):
                collected.append(event)

        assert len(loops) == 1
        loop = loops[0]
        assert loop.run_prompts == []
        assert loop.injected == ["pipeline expanded MCP prompt [template=vpc]"]
        assert loop.continued is True
        assert provider.calls == [("template=vpc", "test_session")]
        results = [event for event in collected if isinstance(event, StepResult)]
        assert results[0].status == StepStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_default_prompt_when_no_user_message(self, tmp_path):
        captured_input = {}
        events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(tool_use_id="tu_1", name="complete_step", input={"conclusion": {"ok": True}}),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok"),
        ]

        class CapturingAgentLoop:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")

            async def run_streaming(self, user_input):
                captured_input["value"] = user_input
                for event in events:
                    yield event

        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        with patch("iac_code.agent.agent_loop.AgentLoop", CapturingAgentLoop):
            async for _ in executor.execute(step, ctx, "test_session"):
                pass

        assert captured_input["value"] == "请完成当前步骤：intent_parsing。"


class TestStepExecutorSkillResolution:
    def test_skill_content_as_primary_prompt(self, tmp_path):
        """When step has skill field, skill content is primary and prompt.md is supplement."""
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text(
            "## Pipeline Context\nAnalyze: {intent}", encoding="utf-8"
        )

        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward=None,
            prompt_file="prompts/intent_parsing.md",
            skill="iac-aliyun-intent",
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"intent": []},
            max_rollbacks=3,
            skills={"iac-aliyun-intent": "# Intent Skill\nAnalyze user intent."},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext({"intent": []})
        prompt = executor._build_full_system_prompt(step, ctx)

        # Skill content present
        assert "# Intent Skill" in prompt
        # Separator
        assert "\n\n---\n\n" in prompt
        # Step prompt is appended as supplement
        assert "## Pipeline Context" in prompt
        # Ordering: skill before step prompt
        skill_pos = prompt.find("# Intent Skill")
        step_pos = prompt.find("## Pipeline Context")
        assert skill_pos < step_pos

    def test_no_skill_uses_prompt_only(self, tmp_path):
        """When step has no skill field, prompt.md content is present (base sections may precede)."""
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "test.md").write_text("# Step Prompt Only", encoding="utf-8")

        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="prompts/test.md",
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext({"result": []})
        prompt = executor._build_full_system_prompt(step, ctx)
        assert "# Step Prompt Only" in prompt
        assert prompt.endswith("# Step Prompt Only")

    def test_surface_override_uses_surface_prompt_file(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "confirm.md").write_text("# REPL Prompt", encoding="utf-8")
        (tmp_path / "prompts" / "confirm.a2a.md").write_text("# A2A Prompt", encoding="utf-8")

        step = StepSpec(
            step_id="confirm_and_select",
            conclusion_field="selected_plan",
            forward=None,
            prompt_file="prompts/confirm.md",
            surface_overrides={"a2a": StepSurfaceOverride(prompt_file="prompts/confirm.a2a.md")},
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"selected_plan": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
            surface="a2a",
        )

        prompt = executor._build_full_system_prompt(step, PipelineContext({"selected_plan": []}))

        assert "# A2A Prompt" in prompt
        assert "# REPL Prompt" not in prompt

    def test_empty_prompt_file_with_skill(self, tmp_path):
        """When prompt_file is empty string but skill exists, just use skill content."""
        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="",
            skill="my-skill",
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={"my-skill": "# My Skill Content"},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext({"result": []})
        prompt = executor._build_full_system_prompt(step, ctx)
        assert "# My Skill Content" in prompt


class TestStepExecutorBaseSections:
    def test_step_runtime_facts_render_in_skill_and_step_without_entering_base_sections(self, tmp_path):
        (tmp_path / "prompts").mkdir()
        (tmp_path / "prompts/test.md").write_text("Task in {host.region}", encoding="utf-8")
        calls = []

        def runtime_facts():
            calls.append(True)
            return {"host": {"region": "cn-beijing"}}

        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="prompts/test.md",
            skill="test-skill",
            prompt_context_builder=runtime_facts,
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={"test-skill": 'Skill in {host.region}; literal JSON: {"status": "ready"}'},
            base_prompt_sections=IncludeExcludeConfig(include=["identity"]),
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        prompt = executor._build_full_system_prompt(step, PipelineContext({"result": []}))
        base, skill, task = prompt.split("\n\n---\n\n")
        assert "cn-beijing" not in base
        assert 'Skill in cn-beijing; literal JSON: {"status": "ready"}' in skill
        assert task == "Task in cn-beijing"
        assert calls == [True]

    def test_system_prompt_includes_base_sections(self, tmp_path):
        """Base sections appear before skill content in system prompt."""
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "test.md").write_text("# Step Task", encoding="utf-8")

        sections_config = IncludeExcludeConfig(include=["identity", "tools"])
        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="prompts/test.md",
            skill="my-skill",
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={"my-skill": "# Skill Content"},
            base_prompt_sections=sections_config,
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext({"result": []})
        prompt = executor._build_full_system_prompt(step, ctx)

        assert "Infrastructure as Code" in prompt
        assert "Using Tools" in prompt
        assert "# Skill Content" in prompt
        assert "# Step Task" in prompt
        # Order: base sections -> skill -> step prompt
        identity_pos = prompt.find("Infrastructure as Code")
        skill_pos = prompt.find("# Skill Content")
        step_pos = prompt.find("# Step Task")
        assert identity_pos < skill_pos < step_pos

    def test_runtime_context_base_section_includes_provider_and_model(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "test.md").write_text("Task", encoding="utf-8")

        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="prompts/test.md",
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={},
            base_prompt_sections=IncludeExcludeConfig(include=["runtime_context"]),
        )
        provider_manager = MagicMock()
        provider_manager.get_provider_display.return_value = "Alibaba Cloud Bailian"
        provider_manager.get_model_name.return_value = "qwen3.7-max"
        executor = StepExecutor(
            provider_manager=provider_manager,
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        prompt = executor._build_full_system_prompt(step, PipelineContext({"result": []}))

        assert "# Runtime Context" in prompt
        assert "Provider & Model: Alibaba Cloud Bailian / qwen3.7-max" in prompt

    def test_step_level_sections_override_pipeline(self, tmp_path):
        """Step-level base_prompt_sections overrides pipeline-level."""
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "test.md").write_text("Task", encoding="utf-8")

        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="prompts/test.md",
            base_prompt_sections=IncludeExcludeConfig(include=["identity"]),
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={},
            base_prompt_sections=IncludeExcludeConfig(include=["identity", "tools"]),
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext({"result": []})
        prompt = executor._build_full_system_prompt(step, ctx)

        assert "Infrastructure as Code" in prompt
        assert "Using Tools" not in prompt


class TestStepExecutorToolsIncludeExclude:
    def test_exclude_removes_tools(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "test.md").write_text("Task", encoding="utf-8")

        registry = ToolRegistry()
        registry.register_default_tools()

        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="prompts/test.md",
            tools=IncludeExcludeConfig(exclude=["bash"]),
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=registry,
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext({"result": []})
        tool_reg = executor._build_step_tools(step, ctx)

        assert tool_reg.get("bash") is None
        assert tool_reg.get("read_file") is not None
        assert tool_reg.get("complete_step") is not None

    def test_include_limits_tools(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "test.md").write_text("Task", encoding="utf-8")

        registry = ToolRegistry()
        registry.register_default_tools()

        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="prompts/test.md",
            tools=IncludeExcludeConfig(include=["read_file", "grep"]),
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=registry,
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext({"result": []})
        tool_reg = executor._build_step_tools(step, ctx)

        assert tool_reg.get("read_file") is not None
        assert tool_reg.get("grep") is not None
        assert tool_reg.get("bash") is None
        assert tool_reg.get("complete_step") is not None

    def test_include_and_exclude_together(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "test.md").write_text("Task", encoding="utf-8")

        registry = ToolRegistry()
        registry.register_default_tools()

        step = StepSpec(
            step_id="test",
            conclusion_field="result",
            forward=None,
            prompt_file="prompts/test.md",
            tools=IncludeExcludeConfig(include=["read_file", "bash", "grep"], exclude=["bash"]),
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"result": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=registry,
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext({"result": []})
        tool_reg = executor._build_step_tools(step, ctx)

        assert tool_reg.get("read_file") is not None
        assert tool_reg.get("grep") is not None
        assert tool_reg.get("bash") is None
        assert tool_reg.get("complete_step") is not None


class TestInjectTools:
    def test_inject_tools_registers_show_diagram(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "confirm.md").write_text("Confirm step.", encoding="utf-8")

        step = StepSpec(
            step_id="confirm_and_select",
            conclusion_field="selected_plan",
            forward=None,
            prompt_file="prompts/confirm.md",
            inject_tools=["show_architecture_diagram"],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"selected_plan": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        context = PipelineContext({"selected_plan": []})
        registry = executor._build_step_tools(step, context)

        assert registry.get("show_architecture_diagram") is not None
        assert registry.get("complete_step") is not None

    def test_inject_tools_registers_ask_user_question(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "parse.md").write_text("Parse.", encoding="utf-8")

        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward=None,
            prompt_file="prompts/parse.md",
            inject_tools=["ask_user_question"],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"intent": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        registry = executor._build_step_tools(step, PipelineContext({"intent": []}))

        ask_tool = registry.get("ask_user_question")
        assert ask_tool is not None
        assert registry.get("complete_step") is not None

        executor._observability.question_answered = MagicMock()
        ask_tool._question_answered_observer("tool-1", 2, "free_text")
        executor._observability.question_answered.assert_called_once_with(
            step_id="intent_parsing",
            tool_call_id="tool-1",
            option_count=2,
            answer_type="free_text",
        )

    def test_no_inject_tools_only_has_complete_step(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "parse.md").write_text("Parse.", encoding="utf-8")

        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward=None,
            prompt_file="prompts/parse.md",
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"intent": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        context = PipelineContext({"intent": []})
        registry = executor._build_step_tools(step, context)

        assert registry.get("show_architecture_diagram") is None
        assert registry.get("ask_user_question") is None
        assert registry.get("complete_step") is not None

    def test_surface_override_can_disable_injected_tools(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "confirm.md").write_text("Confirm.", encoding="utf-8")

        step = StepSpec(
            step_id="confirm_and_select",
            conclusion_field="selected_plan",
            forward=None,
            prompt_file="prompts/confirm.md",
            inject_tools=["show_architecture_diagram"],
            surface_overrides={"a2a": StepSurfaceOverride(inject_tools=[])},
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"selected_plan": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
            surface="a2a",
        )

        context = PipelineContext({"selected_plan": []})
        registry = executor._build_step_tools(step, context)

        assert registry.get("show_architecture_diagram") is None
        assert registry.get("complete_step") is not None

    @pytest.mark.asyncio
    async def test_ask_user_question_continues_same_agent_loop_to_complete_step(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "parse.md").write_text("Parse.", encoding="utf-8")

        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward=None,
            prompt_file="prompts/parse.md",
            inject_tools=["ask_user_question"],
            max_agent_turns=5,
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"intent": []},
            max_rollbacks=3,
            skills={},
        )

        class Provider:
            def __init__(self) -> None:
                self.calls = 0
                self.tool_result_seen = False

            def get_model_name(self) -> str:
                return "test-model"

            async def stream(self, messages, system, tools=None):
                self.calls += 1
                tool_names = {tool.name for tool in tools or []}
                assert {"ask_user_question", "complete_step"}.issubset(tool_names)

                if self.calls == 1:
                    yield MessageStartEvent(message_id="m1")
                    yield ToolUseStartEvent(tool_use_id="ask_1", name="ask_user_question")
                    yield ToolUseEndEvent(
                        tool_use_id="ask_1",
                        name="ask_user_question",
                        input={
                            "question": "请选择下一步",
                            "options": [
                                {"id": "deploy_to_aliyun", "label": "部署到阿里云"},
                                {"id": "not_iac", "label": "不是基础设施需求"},
                            ],
                            "allow_free_text": False,
                        },
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                if self.calls == 2:
                    self.tool_result_seen = any(
                        getattr(block, "type", None) == "tool_result"
                        and getattr(block, "tool_use_id", None) == "ask_1"
                        and "deploy_to_aliyun" in getattr(block, "content", "")
                        for message in messages
                        for block in (message.content if isinstance(message.content, list) else [])
                    )
                    yield MessageStartEvent(message_id="m2")
                    yield ToolUseStartEvent(tool_use_id="done_1", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="done_1",
                        name="complete_step",
                        input={
                            "conclusion": {
                                "is_infra_intent": True,
                                "confidence": "medium",
                                "selected_id": "deploy_to_aliyun",
                            }
                        },
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                yield MessageStartEvent(message_id="m3")
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        provider = Provider()
        executor = StepExecutor(
            provider_manager=provider,
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        context = PipelineContext({"intent": []})

        collected = []
        async for event in executor.execute(step, context, "test_session", user_message="我有个项目想上线"):
            if isinstance(event, AskUserQuestionEvent):
                assert event.response_future is not None
                event.response_future.set_result(
                    {"selected_id": "deploy_to_aliyun", "selected_label": "部署到阿里云", "free_text": ""}
                )
            collected.append(event)

        results = [event for event in collected if isinstance(event, StepResult)]
        assert len(results) == 1
        assert results[0].status == StepStatus.COMPLETED
        assert results[0].conclusion["selected_id"] == "deploy_to_aliyun"
        assert context.get_conclusion("intent") == results[0].conclusion
        assert provider.calls == 2
        assert provider.tool_result_seen is True

    @pytest.mark.asyncio
    async def test_successful_complete_step_stops_agent_loop_before_followup_tools(self, tmp_path):
        """A successful complete_step is terminal for the current pipeline step."""
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "parse.md").write_text("Parse.", encoding="utf-8")

        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward=None,
            prompt_file="prompts/parse.md",
            inject_tools=["ask_user_question"],
            max_agent_turns=5,
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"intent": []},
            max_rollbacks=3,
            skills={},
        )

        class Provider:
            def __init__(self) -> None:
                self.calls = 0

            def get_model_name(self) -> str:
                return "test-model"

            async def stream(self, messages, system, tools=None):
                self.calls += 1
                if self.calls == 1:
                    yield MessageStartEvent(message_id="m1")
                    yield ToolUseStartEvent(tool_use_id="ask_1", name="ask_user_question")
                    yield ToolUseEndEvent(
                        tool_use_id="ask_1",
                        name="ask_user_question",
                        input={
                            "question": "请补充这个项目是什么，以及希望怎么上线。",
                            "options": [
                                {"id": "provide_details", "label": "补充项目信息"},
                                {"id": "not_deployment", "label": "暂不处理部署"},
                            ],
                            "allow_free_text": True,
                        },
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                if self.calls == 2:
                    yield MessageStartEvent(message_id="m2")
                    yield ToolUseStartEvent(tool_use_id="done_1", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="done_1",
                        name="complete_step",
                        input={
                            "conclusion": {
                                "is_infra_intent": False,
                                "confidence": "low",
                                "category": "other",
                                "rejection_reason": "用户选择暂不处理部署",
                                "user_message_summary": "用户有项目想上线但选择暂不处理部署",
                                "clarification_choice": "not_deployment",
                            }
                        },
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                yield MessageStartEvent(message_id="m3")
                yield ToolUseStartEvent(tool_use_id="ask_after_done", name="ask_user_question")
                yield ToolUseEndEvent(
                    tool_use_id="ask_after_done",
                    name="ask_user_question",
                    input={
                        "question": "这个网站希望按哪种目标来规划？",
                        "options": [{"id": "economy", "label": "经济型上线"}],
                    },
                )
                yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

        provider = Provider()
        executor = StepExecutor(
            provider_manager=provider,
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        collected = []
        async for event in executor.execute(step, PipelineContext({"intent": []}), "test", "我有个项目想上线"):
            if isinstance(event, AskUserQuestionEvent) and event.response_future is not None:
                event.response_future.set_result(
                    {"selected_id": "not_deployment", "selected_label": "暂不处理部署", "free_text": ""}
                )
            collected.append(event)

        questions = [event for event in collected if isinstance(event, AskUserQuestionEvent)]
        assert [question.tool_use_id for question in questions] == ["ask_1"]
        assert provider.calls == 2
        step_results = [event for event in collected if isinstance(event, StepResult)]
        assert len(step_results) == 1
        assert step_results[0].status == StepStatus.COMPLETED
        assert step_results[0].conclusion["clarification_choice"] == "not_deployment"

    @pytest.mark.asyncio
    async def test_non_terminal_complete_step_allows_followup_rendering(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "deploy.md").write_text("Deploy.", encoding="utf-8")

        step = StepSpec(
            step_id="deploying",
            conclusion_field="deployment",
            forward=None,
            prompt_file="prompts/deploy.md",
            complete_step_terminal=False,
            max_agent_turns=3,
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"deployment": []},
            max_rollbacks=3,
            skills={},
        )

        class Provider:
            def __init__(self) -> None:
                self.calls = 0
                self.complete_result_seen = False

            def get_model_name(self) -> str:
                return "test-model"

            async def stream(self, messages, system, tools=None):
                self.calls += 1
                if self.calls == 1:
                    yield MessageStartEvent(message_id="m1")
                    yield ToolUseStartEvent(tool_use_id="done_1", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="done_1",
                        name="complete_step",
                        input={
                            "conclusion": {
                                "status": "success",
                                "stack_id": "stack-1",
                                "outputs": {"PublicUrl": "https://example.com"},
                            }
                        },
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                self.complete_result_seen = any(
                    getattr(block, "type", None) == "tool_result"
                    and getattr(block, "tool_use_id", None) == "done_1"
                    and "completed" in getattr(block, "content", "")
                    for message in messages
                    for block in (message.content if isinstance(message.content, list) else [])
                )
                yield MessageStartEvent(message_id="m2")
                yield TextDeltaEvent(text="## Stack Outputs\n- PublicUrl: https://example.com")
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        provider = Provider()
        executor = StepExecutor(
            provider_manager=provider,
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        collected = []
        async for event in executor.execute(step, PipelineContext({"deployment": []}), "test"):
            collected.append(event)

        assert provider.calls == 2
        assert provider.complete_result_seen is True
        assert [event.text for event in collected if isinstance(event, TextDeltaEvent)] == [
            "## Stack Outputs\n- PublicUrl: https://example.com"
        ]
        step_results = [event for event in collected if isinstance(event, StepResult)]
        assert len(step_results) == 1
        assert step_results[0].conclusion["outputs"] == {"PublicUrl": "https://example.com"}

    @pytest.mark.asyncio
    async def test_completion_guard_rejects_direct_complete_before_required_question(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "parse.md").write_text("Parse.", encoding="utf-8")

        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward=None,
            prompt_file="prompts/parse.md",
            inject_tools=["ask_user_question"],
            completion_guards=[
                {
                    "require_tool": "ask_user_question",
                    "when_user_message_matches_any": ["项目.*上线"],
                    "required_conclusion_field": "clarification_choice",
                    "copy_tool_result_to_conclusion": {
                        "selected_id": "clarification_choice",
                        "free_text": "clarification_text",
                    },
                    "message": "这个输入需要先向用户澄清。",
                }
            ],
            max_agent_turns=6,
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"intent": []},
            max_rollbacks=3,
            skills={},
        )

        class Provider:
            def __init__(self) -> None:
                self.calls = 0

            def get_model_name(self) -> str:
                return "test-model"

            async def stream(self, messages, system, tools=None):
                self.calls += 1
                if self.calls == 1:
                    yield MessageStartEvent(message_id="m1")
                    yield ToolUseStartEvent(tool_use_id="done_bad", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="done_bad",
                        name="complete_step",
                        input={"conclusion": {"is_infra_intent": True, "confidence": "medium"}},
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                if self.calls == 2:
                    assert any(
                        getattr(block, "type", None) == "tool_result"
                        and getattr(block, "tool_use_id", None) == "done_bad"
                        and getattr(block, "is_error", False)
                        and "ask_user_question" in getattr(block, "content", "")
                        for message in messages
                        for block in (message.content if isinstance(message.content, list) else [])
                    )
                    yield MessageStartEvent(message_id="m2")
                    yield ToolUseStartEvent(tool_use_id="ask_1", name="ask_user_question")
                    yield ToolUseEndEvent(
                        tool_use_id="ask_1",
                        name="ask_user_question",
                        input={
                            "question": "你是想把这个需求转成阿里云部署/IaC 方案吗？",
                            "options": [{"id": "deploy_to_aliyun", "label": "转成部署方案"}],
                            "allow_free_text": False,
                        },
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                if self.calls == 3:
                    yield MessageStartEvent(message_id="m3")
                    yield ToolUseStartEvent(tool_use_id="done_good", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="done_good",
                        name="complete_step",
                        input={
                            "conclusion": {
                                "is_infra_intent": True,
                                "confidence": "medium",
                                "selected_id": "deploy_to_aliyun",
                            }
                        },
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                yield MessageStartEvent(message_id="m4")
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        provider = Provider()
        executor = StepExecutor(
            provider_manager=provider,
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        collected = []
        async for event in executor.execute(step, PipelineContext({"intent": []}), "test", "我有个项目想上线"):
            if isinstance(event, AskUserQuestionEvent) and event.response_future is not None:
                event.response_future.set_result(
                    {"selected_id": "deploy_to_aliyun", "selected_label": "转成部署方案", "free_text": ""}
                )
            collected.append(event)

        complete_results = [
            event for event in collected if isinstance(event, ToolResultEvent) and event.tool_name == "complete_step"
        ]
        assert complete_results[0].is_error
        assert "这个输入需要先向用户澄清" in complete_results[0].result
        assert "ask_user_question" in complete_results[0].result
        assert complete_results[-1].is_error is False
        step_results = [event for event in collected if isinstance(event, StepResult)]
        assert step_results[-1].status == StepStatus.COMPLETED
        assert step_results[-1].conclusion["clarification_choice"] == "deploy_to_aliyun"
        assert "selected_id" not in step_results[-1].conclusion

    @pytest.mark.asyncio
    async def test_completion_guard_rejects_deploying_success_until_create_stack_completes(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "deploying.md").write_text("Deploy.", encoding="utf-8")

        class DummyRosStack(Tool):
            @property
            def name(self) -> str:
                return "ros_stack"

            @property
            def description(self) -> str:
                return "ROS stack"

            @property
            def input_schema(self) -> dict:
                return {
                    "type": "object",
                    "required": ["action"],
                    "properties": {"action": {"type": "string"}, "params": {"type": "object"}},
                }

            def is_read_only(self, input: dict | None = None) -> bool:
                return True

            async def execute(self, *, tool_input: dict, context: ToolContext) -> ToolResult:
                assert tool_input["action"] == "CreateStack"
                return ToolResult.success(
                    json.dumps(
                        {
                            "stack_id": "stack-123",
                            "stack_name": "demo",
                            "status": "CREATE_COMPLETE",
                            "is_success": True,
                        }
                    )
                )

        step = StepSpec(
            step_id="deploying",
            conclusion_field="deployment",
            forward=None,
            prompt_file="prompts/deploying.md",
            conclusion_schema={
                "type": "object",
                "required": ["status"],
                "additionalProperties": False,
                "properties": {
                    "stack_id": {"type": "string"},
                    "status": {"type": "string", "enum": ["success", "failed", "cancelled"]},
                    "error": {"type": "string"},
                },
            },
            completion_guards=[
                {
                    "when_conclusion_field_equals": {"status": "success"},
                    "required_conclusion_field": "stack_id",
                    "require_tool_result": {
                        "tool": "ros_stack",
                        "action_in": ["CreateStack", "ContinueCreateStack"],
                        "is_success": True,
                        "status_in": ["CREATE_COMPLETE"],
                        "match_conclusion_field": "stack_id",
                    },
                    "message": "部署成功必须等待 ros_stack CreateStack 返回 CREATE_COMPLETE。",
                }
            ],
            max_agent_turns=8,
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"deployment": []},
            max_rollbacks=3,
            skills={},
        )
        registry = ToolRegistry()
        registry.register(DummyRosStack())

        class Provider:
            def __init__(self) -> None:
                self.calls = 0

            def get_model_name(self) -> str:
                return "test-model"

            async def stream(self, messages, system, tools=None):
                self.calls += 1
                if self.calls == 1:
                    yield MessageStartEvent(message_id="m1")
                    yield ToolUseStartEvent(tool_use_id="done_bad", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="done_bad",
                        name="complete_step",
                        input={"conclusion": {"status": "success", "stack_id": "stack-123"}},
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                if self.calls == 2:
                    assert any(
                        getattr(block, "type", None) == "tool_result"
                        and getattr(block, "tool_use_id", None) == "done_bad"
                        and getattr(block, "is_error", False)
                        and "CreateStack" in getattr(block, "content", "")
                        for message in messages
                        for block in (message.content if isinstance(message.content, list) else [])
                    )
                    yield MessageStartEvent(message_id="m2")
                    yield ToolUseStartEvent(tool_use_id="stack_1", name="ros_stack")
                    yield ToolUseEndEvent(
                        tool_use_id="stack_1",
                        name="ros_stack",
                        input={"action": "CreateStack", "params": {"StackName": "demo"}},
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                if self.calls == 3:
                    yield MessageStartEvent(message_id="m3")
                    yield ToolUseStartEvent(tool_use_id="done_good", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="done_good",
                        name="complete_step",
                        input={"conclusion": {"status": "success", "stack_id": "stack-123"}},
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                yield MessageStartEvent(message_id="m4")
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        provider = Provider()
        executor = StepExecutor(
            provider_manager=provider,
            base_tool_registry=registry,
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        collected = []
        async for event in executor.execute(step, PipelineContext({"deployment": []}), "test"):
            collected.append(event)

        complete_results = [
            event for event in collected if isinstance(event, ToolResultEvent) and event.tool_name == "complete_step"
        ]
        assert provider.calls == 3
        assert complete_results[0].is_error
        assert "CreateStack" in complete_results[0].result
        assert complete_results[-1].is_error is False
        step_results = [event for event in collected if isinstance(event, StepResult)]
        assert step_results[-1].status == StepStatus.COMPLETED
        assert step_results[-1].conclusion == {"status": "success", "stack_id": "stack-123"}

    @pytest.mark.asyncio
    async def test_fresh_complete_step_recovery_preserves_create_stack_guard_state(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "deploying.md").write_text("Deploy.", encoding="utf-8")

        class DummyRosStack(Tool):
            @property
            def name(self) -> str:
                return "ros_stack"

            @property
            def description(self) -> str:
                return "ROS stack"

            @property
            def input_schema(self) -> dict:
                return {
                    "type": "object",
                    "required": ["action"],
                    "properties": {"action": {"type": "string"}, "params": {"type": "object"}},
                }

            def is_read_only(self, input: dict | None = None) -> bool:
                return True

            async def execute(self, *, tool_input: dict, context: ToolContext) -> ToolResult:
                return ToolResult.success(
                    json.dumps(
                        {
                            "stack_id": "stack-123",
                            "stack_name": "demo",
                            "status": "CREATE_COMPLETE",
                            "is_success": True,
                        }
                    )
                )

        step = StepSpec(
            step_id="deploying",
            conclusion_field="deployment",
            forward=None,
            prompt_file="prompts/deploying.md",
            conclusion_schema={
                "type": "object",
                "required": ["status"],
                "additionalProperties": False,
                "properties": {
                    "stack_id": {"type": "string"},
                    "status": {"type": "string", "enum": ["success", "failed", "cancelled"]},
                    "error": {"type": "string"},
                },
            },
            completion_guards=[
                {
                    "when_conclusion_field_equals": {"status": "success"},
                    "required_conclusion_field": "stack_id",
                    "require_tool_result": {
                        "tool": "ros_stack",
                        "action_in": ["CreateStack", "ContinueCreateStack"],
                        "is_success": True,
                        "status_in": ["CREATE_COMPLETE"],
                        "match_conclusion_field": "stack_id",
                    },
                }
            ],
            max_agent_turns=8,
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"deployment": []},
            max_rollbacks=3,
            skills={},
        )
        registry = ToolRegistry()
        registry.register(DummyRosStack())

        class Provider:
            def __init__(self) -> None:
                self.calls = 0

            def get_model_name(self) -> str:
                return "test-model"

            async def stream(self, messages, system, tools=None):
                self.calls += 1
                if self.calls == 1:
                    yield MessageStartEvent(message_id="m1")
                    yield ToolUseStartEvent(tool_use_id="stack_1", name="ros_stack")
                    yield ToolUseEndEvent(
                        tool_use_id="stack_1",
                        name="ros_stack",
                        input={"action": "CreateStack", "params": {"StackName": "demo"}},
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                if self.calls in {2, 3}:
                    yield MessageStartEvent(message_id=f"m{self.calls}")
                    yield ToolUseStartEvent(tool_use_id=f"done_bad_{self.calls}", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id=f"done_bad_{self.calls}",
                        name="complete_step",
                        input={},
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                if self.calls == 4:
                    yield MessageStartEvent(message_id="m4")
                    yield ToolUseStartEvent(tool_use_id="done_good", name="complete_step")
                    yield ToolUseEndEvent(
                        tool_use_id="done_good",
                        name="complete_step",
                        input={"conclusion": {"status": "success", "stack_id": "stack-123"}},
                    )
                    yield MessageEndEvent(stop_reason="tool_use", usage=Usage())
                    return

                yield MessageStartEvent(message_id="m5")
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        provider = Provider()
        executor = StepExecutor(
            provider_manager=provider,
            base_tool_registry=registry,
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )

        collected = []
        async for event in executor.execute(step, PipelineContext({"deployment": []}), "test"):
            collected.append(event)

        assert provider.calls == 4
        complete_results = [
            event for event in collected if isinstance(event, ToolResultEvent) and event.tool_name == "complete_step"
        ]
        assert complete_results[-1].is_error is False
        step_results = [event for event in collected if isinstance(event, StepResult)]
        assert step_results[-1].status == StepStatus.COMPLETED
        assert step_results[-1].conclusion == {"status": "success", "stack_id": "stack-123"}

    @pytest.mark.asyncio
    async def test_resumed_completed_step_revalidates_completion_guards(self, monkeypatch, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "deploying.md").write_text("Deploy.", encoding="utf-8")
        calls: list[str] = []

        class FakeAgentLoop:
            def __init__(self, **kwargs):
                self.resume_messages = kwargs.get("resume_messages")

            async def continue_streaming(self):
                calls.append("continue")
                yield ToolUseStartEvent(tool_use_id="stack_1", name="ros_stack")
                yield ToolUseEndEvent(
                    tool_use_id="stack_1",
                    name="ros_stack",
                    input={"action": "CreateStack", "params": {"StackName": "demo"}},
                )
                yield ToolResultEvent(
                    tool_use_id="stack_1",
                    tool_name="ros_stack",
                    result=json.dumps(
                        {
                            "stack_id": "stack-123",
                            "stack_name": "demo",
                            "status": "CREATE_COMPLETE",
                            "is_success": True,
                        }
                    ),
                )
                yield ToolUseStartEvent(tool_use_id="done_good", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="done_good",
                    name="complete_step",
                    input={"conclusion": {"status": "success", "stack_id": "stack-123"}},
                )
                yield ToolResultEvent(tool_use_id="done_good", tool_name="complete_step", result="ok")

            async def run_streaming(self, user_input):
                raise AssertionError("resumed step should continue, not start a fresh prompt")

        monkeypatch.setattr("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop)

        step = StepSpec(
            step_id="deploying",
            conclusion_field="deployment",
            forward=None,
            prompt_file="prompts/deploying.md",
            conclusion_schema={
                "type": "object",
                "required": ["status"],
                "additionalProperties": False,
                "properties": {
                    "stack_id": {"type": "string"},
                    "status": {"type": "string", "enum": ["success", "failed", "cancelled"]},
                    "error": {"type": "string"},
                },
            },
            completion_guards=[
                {
                    "when_conclusion_field_equals": {"status": "success"},
                    "required_conclusion_field": "stack_id",
                    "require_tool_result": {
                        "tool": "ros_stack",
                        "action_in": ["CreateStack", "ContinueCreateStack"],
                        "is_success": True,
                        "status_in": ["CREATE_COMPLETE"],
                        "match_conclusion_field": "stack_id",
                    },
                }
            ],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"deployment": []},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        resume_messages = [
            Message(
                role="assistant",
                content=[
                    ToolUseBlock(
                        id="done_old",
                        name="complete_step",
                        input={"conclusion": {"status": "success", "stack_id": "stack-123"}},
                    )
                ],
            ),
            Message(role="user", content=[ToolResultBlock(tool_use_id="done_old", content="ok", is_error=False)]),
        ]

        collected = []
        async for event in executor.execute(
            step,
            PipelineContext({"deployment": []}),
            "test",
            resume_messages=resume_messages,
        ):
            collected.append(event)

        assert calls == ["continue"]
        step_results = [event for event in collected if isinstance(event, StepResult)]
        assert step_results[-1].status == StepStatus.COMPLETED
        assert step_results[-1].conclusion == {"status": "success", "stack_id": "stack-123"}


class TestPipelineToolsDiscovery:
    def test_inject_tool_from_pipeline_tools_dir(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Parse.", encoding="utf-8")

        tools_dir = tmp_path / "tools"
        tools_dir.mkdir()
        (tools_dir / "__init__.py").write_text("", encoding="utf-8")
        (tools_dir / "my_tool.py").write_text(
            """
from iac_code.tools.base import Tool, ToolContext, ToolResult
from typing import Any

class MyCustomTool(Tool):
    @property
    def name(self): return "my_custom_tool"
    @property
    def description(self): return "Custom tool"
    @property
    def input_schema(self): return {"type": "object", "properties": {}}
    async def execute(self, *, tool_input, context):
        return ToolResult.success("ok")
""",
            encoding="utf-8",
        )

        step = StepSpec(
            step_id="test_step",
            conclusion_field="intent",
            forward=None,
            prompt_file="prompts/intent_parsing.md",
            inject_tools=["my_custom_tool"],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies=SIMPLE_DEPS,
            max_rollbacks=3,
            skills={},
        )

        from iac_code.pipeline.engine.loader import _discover_pipeline_tools

        pipeline.pipeline_tools = _discover_pipeline_tools(tmp_path)

        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx)
        assert tool_reg.get("my_custom_tool") is not None

    def test_engine_tool_still_works(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Parse.", encoding="utf-8")

        step = StepSpec(
            step_id="test_step",
            conclusion_field="intent",
            forward=None,
            prompt_file="prompts/intent_parsing.md",
            inject_tools=["show_architecture_diagram"],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies=SIMPLE_DEPS,
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx)
        assert tool_reg.get("show_architecture_diagram") is not None


class TestStepExecutorValidationRespect:
    """Tests that step_executor respects tool validation results (is_error on ToolResultEvent)."""

    @pytest.mark.asyncio
    async def test_rejects_conclusion_when_tool_returns_error(self, tmp_path):
        """When complete_step tool returns is_error=True, step_executor should NOT accept the conclusion."""
        events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(
                tool_use_id="tu_1",
                name="complete_step",
                input={"conclusion": {"bad": "data"}},
            ),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="校验失败", is_error=True),
        ]
        fake_loop = _make_fake_agent_loop_class(events)
        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", fake_loop):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        results = [e for e in collected if isinstance(e, StepResult)]
        assert len(results) == 1
        assert results[0].status == StepStatus.FAILED
        assert results[0].error == "No conclusion extracted"

    @pytest.mark.asyncio
    async def test_terminal_failed_step_result_stops_without_nudge(self, tmp_path):
        """A terminal failed step_result from complete_step should end the step with its specific error."""
        terminal_result = StepResult(
            step_id="intent_parsing",
            status=StepStatus.FAILED,
            error="Schema validation failed after 2 attempts: missing required field",
        )

        class FakeAgentLoop:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")
                self.prompts: list[str] = []

            async def run_streaming(self, user_input):
                self.prompts.append(user_input)
                yield ToolUseStartEvent(tool_use_id="tu_1", name="complete_step")
                yield ToolUseEndEvent(
                    tool_use_id="tu_1",
                    name="complete_step",
                    input={"conclusion": {"bad": "data"}},
                )
                yield ToolResultEvent(
                    tool_use_id="tu_1",
                    tool_name="complete_step",
                    result="conclusion 校验失败（已超过最大重试次数 1）",
                    is_error=True,
                    metadata={"step_result": terminal_result},
                )

        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        results = [e for e in collected if isinstance(e, StepResult)]
        assert results == [terminal_result]

    @pytest.mark.asyncio
    async def test_accepts_conclusion_only_after_successful_validation(self, tmp_path):
        """When first call fails validation and second succeeds, only second conclusion is accepted."""
        call_count = [0]  # noqa: F841
        first_events = [
            ToolUseStartEvent(tool_use_id="tu_1", name="complete_step"),
            ToolUseEndEvent(tool_use_id="tu_1", name="complete_step", input={"conclusion": {"bad": "data"}}),
            ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="校验失败", is_error=True),
            ToolUseStartEvent(tool_use_id="tu_2", name="complete_step"),
            ToolUseEndEvent(tool_use_id="tu_2", name="complete_step", input={"conclusion": {"good": "data"}}),
            ToolResultEvent(tool_use_id="tu_2", tool_name="complete_step", result="步骤完成", is_error=False),
        ]

        class FakeAgentLoop:
            def __init__(self, **kwargs):
                self.system_prompt = kwargs.get("system_prompt", "")
                self.tool_registry = kwargs.get("tool_registry")

            async def run_streaming(self, user_input):
                for event in first_events:
                    yield event

        executor = _make_executor(tmp_path)
        step = _make_step()
        ctx = PipelineContext(SIMPLE_DEPS)

        collected = []
        with patch("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop):
            async for event in executor.execute(step, ctx, "test_session"):
                collected.append(event)

        results = [e for e in collected if isinstance(e, StepResult)]
        assert len(results) == 1
        assert results[0].status == StepStatus.COMPLETED
        assert results[0].conclusion == {"good": "data"}


class TestStepExecutorSchemaWiring:
    def test_passes_conclusion_schema_to_tool(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Parse.", encoding="utf-8")
        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward="arch",
            prompt_file="prompts/intent_parsing.md",
            conclusion_schema={"type": "object", "required": ["x"], "properties": {"x": {"type": "string"}}},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=_make_pipeline(),
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx)
        complete_tool = tool_reg.get("complete_step")
        assert complete_tool.input_schema["properties"]["conclusion"]["required"] == ["x"]

    def test_surface_override_uses_rich_schema_only_for_requested_surface(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "confirm.md").write_text("Confirm.", encoding="utf-8")
        base_schema = {
            "type": "object",
            "required": ["name"],
            "properties": {"name": {"type": "string"}},
        }
        rich_schema = {
            "type": "object",
            "required": ["name", "architecture_diagram"],
            "properties": {
                "name": {"type": "string"},
                "architecture_diagram": {"type": "string"},
            },
        }
        step = StepSpec(
            step_id="confirm_and_select",
            conclusion_field="selected_plan",
            forward=None,
            prompt_file="prompts/confirm.md",
            conclusion_schema=base_schema,
            surface_overrides={"a2a_rich": StepSurfaceOverride(conclusion_schema=rich_schema)},
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"selected_plan": []},
            max_rollbacks=3,
            skills={},
        )
        context = PipelineContext({"selected_plan": []})

        generic_executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
            surface="a2a",
        )
        rich_executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
            surface="a2a_rich",
        )

        generic_schema = generic_executor._build_step_tools(step, context).get("complete_step").input_schema
        rich_tool_schema = rich_executor._build_step_tools(step, context).get("complete_step").input_schema

        assert generic_schema["properties"]["conclusion"]["required"] == ["name"]
        assert rich_tool_schema["properties"]["conclusion"]["required"] == ["name", "architecture_diagram"]

    def test_rich_candidate_resume_uses_compact_schema_and_preserves_first_conclusion(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "confirm.md").write_text("Confirm.", encoding="utf-8")
        rich_schema = {
            "type": "object",
            "required": ["user_prompt", "options"],
            "additionalProperties": False,
            "properties": {
                "user_prompt": {"type": "string"},
                "options": {"type": "array", "items": {"type": "object"}},
                "user_input": {"type": "string"},
                "selected_candidate_name": {"type": "string"},
                "selected_candidate_index": {"type": "integer"},
                "selected_evaluated_candidate_index": {"type": "integer"},
                "parameter_overrides": {"type": "object"},
            },
        }
        step = StepSpec(
            step_id="confirm_and_select",
            conclusion_field="selected_plan",
            forward=None,
            prompt_file="prompts/confirm.md",
            conclusion_schema={"type": "object"},
            ui_mode="candidate_selection",
            surface_overrides={"a2a_rich": StepSurfaceOverride(conclusion_schema=rich_schema)},
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"selected_plan": []},
            max_rollbacks=3,
            skills={},
        )
        context = PipelineContext({"selected_plan": []})
        original = {
            "user_prompt": "请选择方案",
            "options": [
                {
                    "name": "方案 A",
                    "architecture_diagram": "flowchart LR\nA-->B",
                    "total_monthly_cost": "¥88/月",
                }
            ],
            "user_input": "选择方案 A",
        }
        context.set_conclusion("selected_plan", original)
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
            surface="a2a_rich",
        )

        tool_schema = (
            executor._build_step_tools(
                step,
                context,
                compact_candidate_selection=True,
            )
            .get("complete_step")
            .input_schema
        )
        conclusion_schema = tool_schema["properties"]["conclusion"]
        assert conclusion_schema["required"] == [
            "selected_candidate_name",
            "selected_candidate_index",
            "selected_evaluated_candidate_index",
        ]
        assert "options" not in conclusion_schema["properties"]
        assert "user_prompt" not in conclusion_schema["properties"]
        assert "user_input" not in conclusion_schema["properties"]

        preserved = executor._preserved_candidate_selection(
            step,
            context,
            resume_candidate_selection=True,
        )
        merged = executor._merge_preserved_candidate_selection(
            preserved,
            {
                "selected_candidate_name": "方案 A",
                "selected_candidate_index": 0,
                "selected_evaluated_candidate_index": 0,
            },
        )

        assert merged["user_prompt"] == "请选择方案"
        assert merged["options"] == original["options"]
        assert merged["user_input"] == "选择方案 A"
        assert merged["selected_candidate_name"] == "方案 A"

    def test_stale_candidate_conclusion_cannot_enable_compact_resume_schema(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "confirm.md").write_text("Confirm.", encoding="utf-8")
        rich_schema = {
            "type": "object",
            "required": ["user_prompt", "options"],
            "additionalProperties": False,
            "properties": {
                "user_prompt": {"type": "string"},
                "options": {"type": "array", "items": {"type": "object"}},
                "selected_candidate_name": {"type": "string"},
                "selected_candidate_index": {"type": "integer"},
                "selected_evaluated_candidate_index": {"type": "integer"},
            },
        }
        step = StepSpec(
            step_id="confirm_and_select",
            conclusion_field="selected_plan",
            forward=None,
            prompt_file="prompts/confirm.md",
            ui_mode="candidate_selection",
            surface_overrides={"a2a_rich": StepSurfaceOverride(conclusion_schema=rich_schema)},
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"selected_plan": []},
            max_rollbacks=3,
            skills={},
        )
        context = PipelineContext({"selected_plan": []})
        context.set_conclusion(
            "selected_plan",
            {
                "user_prompt": "请选择旧方案",
                "options": [{"name": "旧方案"}],
                "user_input": "选择旧方案",
            },
        )
        context.mark_stale("selected_plan")
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
            surface="a2a_rich",
        )

        preserved = executor._preserved_candidate_selection(
            step,
            context,
            resume_candidate_selection=True,
        )
        tool_schema = (
            executor._build_step_tools(
                step,
                context,
                compact_candidate_selection=preserved is not None,
            )
            .get("complete_step")
            .input_schema
        )

        assert preserved is None
        conclusion_schema = tool_schema["properties"]["conclusion"]
        assert conclusion_schema["required"] == ["user_prompt", "options"]
        assert "options" in conclusion_schema["properties"]

    def test_passes_rollback_targets_to_tool(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Parse.", encoding="utf-8")
        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward="arch",
            prompt_file="prompts/intent_parsing.md",
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=_make_pipeline(),
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx, rollback_targets=["prev_step"])
        complete_tool = tool_reg.get("complete_step")
        schema = complete_tool.input_schema
        assert schema["properties"]["rollback_request"]["properties"]["target_step"]["enum"] == ["prev_step"]

    def test_does_not_fallback_to_static_rollback_rules(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Parse.", encoding="utf-8")
        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward="arch",
            prompt_file="prompts/intent_parsing.md",
        )
        setattr(step, "rollback_rules", [SimpleNamespace(target_step="legacy_prev", condition="bad")])
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=_make_pipeline(),
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx)
        complete_tool = tool_reg.get("complete_step")

        assert "rollback_request" not in complete_tool.input_schema["properties"]


class TestSchemaIntegration:
    """Integration test: schema flows from StepSpec through StepExecutor to CompleteStepTool."""

    def test_hard_constraint_guard_uses_live_pipeline_context_snapshot(self, tmp_path):
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "cost.md").write_text("Estimate.", encoding="utf-8")
        constraint = {
            "id": "storage-min",
            "target": "Database",
            "property": "storage",
            "operator": "gte",
            "value": 100,
            "unit": "GiB",
            "verification_mode": "direct",
            "source": "user",
            "source_text": "存储至少 100 GiB",
        }
        step = StepSpec(
            step_id="cost_estimating",
            conclusion_field="cost",
            forward=None,
            prompt_file="prompts/cost.md",
            completion_guards=[
                {
                    "always": True,
                    "require_context_constraint_coverage": {
                        "source_fields": ["candidate.hard_constraints"],
                        "checks_field": "hard_constraint_checks",
                        "deployment_parameters_field": "deployment_parameters",
                    },
                }
            ],
        )
        pipeline = LoadedPipeline(
            name="test",
            steps=[step],
            context_dependencies={"candidate": [], "cost": ["candidate"]},
            max_rollbacks=3,
            skills={},
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=pipeline,
            pipeline_dir=tmp_path,
        )
        context = PipelineContext(pipeline.context_dependencies)
        context.set_conclusion("candidate", {"hard_constraints": [constraint]})

        complete_step = executor._build_step_tools(step, context).get("complete_step")
        error = complete_step.validate_completion_input(
            {"conclusion": {"deployment_parameters": {"Storage": 120}, "hard_constraint_checks": []}}
        )

        assert error is not None
        assert "missing_constraint_check" in error

    def test_conclusion_schema_and_rollback_targets_propagate(self, tmp_path):
        """Verify that conclusion_schema from StepSpec reaches the tool's input_schema,
        and explicit rollback targets produce correct enum constraint on rollback_request.target_step."""
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Do it.", encoding="utf-8")
        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward="arch",
            prompt_file="prompts/intent_parsing.md",
            conclusion_schema={
                "type": "object",
                "required": ["is_infra_intent", "confidence"],
                "properties": {
                    "is_infra_intent": {"type": "boolean"},
                    "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
                },
            },
            max_conclusion_retries=3,
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=_make_pipeline(),
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx, rollback_targets=["prev_step", "other_step"])
        tool = tool_reg.get("complete_step")
        schema = tool.input_schema

        # Conclusion schema injected correctly
        conclusion = schema["properties"]["conclusion"]
        assert conclusion["type"] == "object"
        assert conclusion["required"] == ["is_infra_intent", "confidence"]
        assert "is_infra_intent" in conclusion["properties"]
        assert conclusion["properties"]["confidence"]["enum"] == ["high", "medium", "low"]

        # Rollback targets injected as enum
        rollback = schema["properties"]["rollback_request"]
        assert rollback["properties"]["target_step"]["enum"] == ["prev_step", "other_step"]
        assert rollback["required"] == ["target_step", "reason"]

    def test_no_schema_falls_back_to_generic(self, tmp_path):
        """When no conclusion_schema, tool uses generic schema."""
        (tmp_path / "prompts").mkdir(exist_ok=True)
        (tmp_path / "prompts" / "intent_parsing.md").write_text("Do it.", encoding="utf-8")
        step = StepSpec(
            step_id="intent_parsing",
            conclusion_field="intent",
            forward="arch",
            prompt_file="prompts/intent_parsing.md",
        )
        executor = StepExecutor(
            provider_manager=MagicMock(),
            base_tool_registry=ToolRegistry(),
            pipeline=_make_pipeline(),
            pipeline_dir=tmp_path,
        )
        ctx = PipelineContext(SIMPLE_DEPS)
        tool_reg = executor._build_step_tools(step, ctx)
        tool = tool_reg.get("complete_step")
        schema = tool.input_schema

        conclusion = schema["properties"]["conclusion"]
        assert conclusion["type"] == "object"
        assert "description" in conclusion
        assert "properties" not in conclusion
        # No rollback unless the runner passes dynamic rollback targets.
        assert "rollback_request" not in schema["properties"]


@pytest.mark.asyncio
async def test_resumed_step_uses_continue_streaming_without_duplicate_prompt(monkeypatch, tmp_path):
    calls: list[tuple[str, object]] = []
    agent_loop_init_kwargs: dict[str, object] = {}

    class FakeAgentLoop:
        def __init__(self, *args, **kwargs):
            agent_loop_init_kwargs.update(kwargs)
            self.resume_messages = kwargs.get("resume_messages")

        async def run_streaming(self, user_input):
            calls.append(("run", user_input))
            if False:
                yield None

        async def continue_streaming(self):
            calls.append(("continue", None))
            yield ToolUseStartEvent(tool_use_id="tu_1", name="complete_step")
            yield ToolUseEndEvent(
                tool_use_id="tu_1",
                name="complete_step",
                input={"conclusion": {"resumed": True}},
            )
            yield ToolResultEvent(tool_use_id="tu_1", tool_name="complete_step", result="ok")

    monkeypatch.setattr("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop)

    executor = _make_executor(tmp_path)
    step = _make_step()
    ctx = PipelineContext(SIMPLE_DEPS)
    resume_messages = [Message(role="user", content="请完成当前步骤：intent_parsing。")]
    events = []
    async for event in executor.execute(
        step,
        ctx,
        session_id="root",
        attempt_id="att_0001",
        transcript_id="transcript_att_0001",
        resume_messages=resume_messages,
    ):
        events.append(event)

    assert calls == [("continue", None)]
    assert agent_loop_init_kwargs["session_id"] == "transcript_att_0001"
    assert agent_loop_init_kwargs["resume_messages"] == resume_messages
    results = [event for event in events if isinstance(event, StepResult)]
    assert len(results) == 1
    assert results[0].status == StepStatus.COMPLETED
    assert results[0].conclusion == {"resumed": True}


@pytest.mark.asyncio
@pytest.mark.parametrize("consultation_enabled", [False, True])
async def test_resumed_step_returns_reconstructed_complete_step(monkeypatch, tmp_path, consultation_enabled):
    class FailIfAgentLoopIsCreated:
        def __init__(self, *args, **kwargs):
            raise AssertionError("AgentLoop should not be created for already-completed transcript")

    monkeypatch.setattr("iac_code.agent.agent_loop.AgentLoop", FailIfAgentLoopIsCreated)

    executor = _make_executor(tmp_path)
    step = _make_step()
    step.config["allow_empty_conclusion_on_resume"] = consultation_enabled
    ctx = PipelineContext(SIMPLE_DEPS)
    resume_messages = [
        Message(role="user", content="start"),
        Message(
            role="assistant",
            content=[
                ToolUseBlock(
                    id="tu_complete",
                    name="complete_step",
                    input={"conclusion": {"result": "restored"}},
                )
            ],
        ),
        Message(role="user", content=[ToolResultBlock(tool_use_id="tu_complete", content="ok", is_error=False)]),
    ]

    results = []
    async for event in executor.execute(
        step,
        ctx,
        session_id="root",
        attempt_id="att_0001",
        transcript_id="transcript_att_0001",
        resume_messages=resume_messages,
    ):
        if isinstance(event, StepResult):
            results.append(event)

    assert len(results) == 1
    assert results[0].status == StepStatus.COMPLETED
    assert results[0].conclusion == {"result": "restored"}
    assert ctx.get_conclusion(step.conclusion_field) == {"result": "restored"}


@pytest.mark.parametrize("latest_content", ["Explain the previous plan", [{"type": "text", "text": "Explain it"}]])
def test_consultation_recovery_does_not_restore_an_earlier_turn(tmp_path, latest_content):
    executor = _make_executor(tmp_path)
    step = _make_step()
    step.config["allow_empty_conclusion_on_resume"] = True
    messages = [
        Message(role="user", content="Plan"),
        Message(
            role="assistant",
            content=[
                ToolUseBlock(
                    id="old",
                    name="complete_step",
                    input={"conclusion": {"result": "old"}},
                )
            ],
        ),
        Message(role="user", content=[ToolResultBlock(tool_use_id="old", content="ok", is_error=False)]),
        Message(role="user", content=latest_content),
        Message(role="assistant", content="I will explain the plan."),
    ]
    context = executor.build_agent_loop_context(step, PipelineContext(SIMPLE_DEPS), "root", resume_messages=messages)
    assert context.restored_step_result is None
    assert context.agent_loop is not None
    assert context.agent_loop.context_manager.get_context_messages() == messages


@pytest.mark.asyncio
async def test_new_user_message_after_completed_resume_is_processed_instead_of_restored(monkeypatch, tmp_path):
    calls: list[str] = []

    class FakeAgentLoop:
        def __init__(self, *args, **kwargs):
            self.resume_messages = kwargs.get("resume_messages")

        async def run_streaming(self, user_input):
            calls.append(user_input)
            yield ToolUseStartEvent(tool_use_id="tu_new", name="complete_step")
            yield ToolUseEndEvent(
                tool_use_id="tu_new",
                name="complete_step",
                input={"conclusion": {"result": "new"}},
            )
            yield ToolResultEvent(tool_use_id="tu_new", tool_name="complete_step", result="ok")

        async def continue_streaming(self):
            raise AssertionError("new user input must start a new model turn")
            yield

    monkeypatch.setattr("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop)

    executor = _make_executor(tmp_path)
    step = _make_step()
    ctx = PipelineContext(SIMPLE_DEPS)
    resume_messages = [
        Message(
            role="assistant",
            content=[
                ToolUseBlock(
                    id="tu_complete",
                    name="complete_step",
                    input={"conclusion": {"result": "old"}},
                )
            ],
        ),
        Message(role="user", content=[ToolResultBlock(tool_use_id="tu_complete", content="ok", is_error=False)]),
    ]

    results = []
    async for event in executor.execute(
        step,
        ctx,
        session_id="root",
        user_message='{"action":"confirm"}',
        resume_messages=resume_messages,
        skip_completed_step_restore=True,
    ):
        if isinstance(event, StepResult):
            results.append(event)

    assert calls == ['{"action":"confirm"}']
    assert results[-1].conclusion == {"result": "new"}


@pytest.mark.asyncio
async def test_resumed_completed_step_sets_empty_conclusion_and_calls_on_exit(monkeypatch, tmp_path):
    class FailIfAgentLoopIsCreated:
        def __init__(self, *args, **kwargs):
            raise AssertionError("AgentLoop should not be created for already-completed transcript")

    monkeypatch.setattr("iac_code.agent.agent_loop.AgentLoop", FailIfAgentLoopIsCreated)

    executor = _make_executor(tmp_path)
    step = _make_step()
    step.on_exit = MagicMock()
    ctx = PipelineContext(SIMPLE_DEPS)
    resume_messages = [
        Message(
            role="assistant",
            content=[ToolUseBlock(id="tu_complete", name="complete_step", input={"conclusion": {}})],
        ),
        Message(role="user", content=[ToolResultBlock(tool_use_id="tu_complete", content="ok", is_error=False)]),
    ]

    results = []
    async for event in executor.execute(
        step,
        ctx,
        session_id="root",
        attempt_id="att_0001",
        transcript_id="transcript_att_0001",
        resume_messages=resume_messages,
    ):
        if isinstance(event, StepResult):
            results.append(event)

    assert len(results) == 1
    assert results[0].status == StepStatus.COMPLETED
    assert results[0].conclusion == {}
    assert ctx.get_conclusion(step.conclusion_field) == {}
    step.on_exit.assert_called_once_with(ctx, {})


@pytest.mark.asyncio
async def test_resumed_completed_step_normalizes_completion_guard_copy(monkeypatch, tmp_path):
    class FailIfAgentLoopIsCreated:
        def __init__(self, *args, **kwargs):
            raise AssertionError("AgentLoop should not be created for already-completed transcript")

    monkeypatch.setattr("iac_code.agent.agent_loop.AgentLoop", FailIfAgentLoopIsCreated)

    (tmp_path / "prompts").mkdir(exist_ok=True)
    (tmp_path / "prompts" / "parse.md").write_text("Parse.", encoding="utf-8")
    step = StepSpec(
        step_id="intent_parsing",
        conclusion_field="intent",
        forward=None,
        prompt_file="prompts/parse.md",
        inject_tools=["ask_user_question"],
        completion_guards=[
            {
                "require_tool": "ask_user_question",
                "required_conclusion_field": "clarification_choice",
                "copy_tool_result_to_conclusion": {
                    "selected_id": "clarification_choice",
                    "free_text": "clarification_text",
                },
            }
        ],
    )
    pipeline = LoadedPipeline(
        name="test",
        steps=[step],
        context_dependencies={"intent": []},
        max_rollbacks=3,
        skills={},
    )
    executor = StepExecutor(
        provider_manager=MagicMock(),
        base_tool_registry=ToolRegistry(),
        pipeline=pipeline,
        pipeline_dir=tmp_path,
    )
    ctx = PipelineContext({"intent": []})
    complete_input = {"conclusion": {"is_infra_intent": True, "confidence": "medium"}}
    resume_messages = [
        Message(
            role="assistant",
            content=[ToolUseBlock(id="tu_question", name="ask_user_question", input={"question": "q", "options": []})],
        ),
        Message(
            role="user",
            content=[
                ToolResultBlock(
                    tool_use_id="tu_question",
                    content='{"selected_id": "deploy", "selected_label": "Deploy", "free_text": "cn-hangzhou"}',
                    is_error=False,
                )
            ],
        ),
        Message(
            role="assistant",
            content=[ToolUseBlock(id="tu_complete", name="complete_step", input=complete_input)],
        ),
        Message(role="user", content=[ToolResultBlock(tool_use_id="tu_complete", content="ok", is_error=False)]),
    ]

    results = []
    async for event in executor.execute(
        step,
        ctx,
        session_id="root",
        attempt_id="att_0001",
        transcript_id="transcript_att_0001",
        resume_messages=resume_messages,
    ):
        if isinstance(event, StepResult):
            results.append(event)

    assert len(results) == 1
    assert results[0].status == StepStatus.COMPLETED
    assert results[0].conclusion == {
        "is_infra_intent": True,
        "confidence": "medium",
        "clarification_choice": "deploy",
        "clarification_text": "cn-hangzhou",
    }
    assert complete_input == {"conclusion": {"is_infra_intent": True, "confidence": "medium"}}
    assert ctx.get_conclusion("intent") == results[0].conclusion


@pytest.mark.asyncio
async def test_resumed_step_rebuilds_ask_user_question_guard_state(monkeypatch, tmp_path):
    captured_guard_state = {}

    executor = _make_executor(tmp_path)
    step = _make_step()
    ctx = PipelineContext(SIMPLE_DEPS)
    original_build_tools = executor._build_step_tools

    def spy_build_step_tools(step, context_arg, user_message="", completion_guard_state=None):
        captured_guard_state.update(completion_guard_state or {})
        return original_build_tools(step, context_arg, user_message, completion_guard_state)

    class FakeAgentLoop:
        def __init__(self, *args, **kwargs):
            pass

        async def continue_streaming(self):
            if False:
                yield None

        async def run_streaming(self, user_input):
            if False:
                yield None

    monkeypatch.setattr(executor, "_build_step_tools", spy_build_step_tools)
    monkeypatch.setattr("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop)

    resume_messages = [
        Message(
            role="assistant",
            content=[ToolUseBlock(id="tu_question", name="ask_user_question", input={"question": "q", "options": []})],
        ),
        Message(
            role="user",
            content=[
                ToolResultBlock(
                    tool_use_id="tu_question",
                    content='{"selected_id": "deploy", "selected_label": "Deploy", "free_text": "budget 500"}',
                    is_error=False,
                )
            ],
        ),
    ]

    async for _event in executor.execute(
        step,
        ctx,
        session_id="root",
        attempt_id="att_0001",
        transcript_id="transcript_att_0001",
        resume_messages=resume_messages,
    ):
        pass

    assert captured_guard_state["successful_tools"] == {"ask_user_question"}
    assert captured_guard_state["tool_results"]["ask_user_question"]["free_text"] == "budget 500"


@pytest.mark.parametrize("resuming", [False, True])
def test_candidate_resume_guard_is_native_execution_state_independent_of_conclusion(tmp_path, resuming):
    executor = _make_executor(tmp_path)
    context = PipelineContext(SIMPLE_DEPS)
    # A stale prior value must not by itself turn an initial presentation into a resume.
    context.set_conclusion("intent", {"options": [], "user_input": "old choice"})
    context.mark_stale("intent")
    agent_context = executor.build_agent_loop_context(
        _make_step(),
        context,
        "test_session",
        resume_candidate_selection=resuming,
        completion_guard_state_seed={"successful_tools": {"read_file"}},
    )
    assert agent_context.completion_guard_state["resuming_candidate_selection"] is resuming
    assert "read_file" in agent_context.completion_guard_state["successful_tools"]
