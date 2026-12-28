from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import yaml

from iac_code.agent.message import Message, TextBlock, ThinkingBlock, ToolResultBlock, ToolUseBlock
from iac_code.pipeline.engine.completion_nudge import COMPLETION_REMINDER
from iac_code.pipeline.engine.context import PipelineContext
from iac_code.pipeline.engine.step_executor import StepExecutor
from iac_code.pipeline.engine.step_history import bind_step_history
from iac_code.pipeline.engine.step_spec import IncludeExcludeConfig, LoadedPipeline, StepSpec
from iac_code.pipeline.engine.transcript_storage import PipelineTranscriptStorage
from iac_code.tools.base import ToolContext, ToolRegistry

STEPS = ["plan", "preview", "deploy"]


def snapshot(root, current, *, terminal=False):
    directory = root / "pipeline"
    directory.mkdir(exist_ok=True)
    steps = STEPS[: current + 1]
    metadata = {
        "step_ids": STEPS,
        "current_step": STEPS[current],
        "status": "completed" if terminal else "running",
        "state_machine": {"step_statuses": {s: "completed" if s != steps[-1] else "running" for s in steps}},
        "attempts": {
            "items": {
                f"att_{index:04d}": {
                    "step_id": step,
                    "scope": "parent",
                    "transcript_id": f"transcript_att_{index:04d}",
                    "status": "completed" if terminal or step != steps[-1] else "running",
                }
                for index, step in enumerate(steps, 1)
            }
        },
    }
    (directory / "meta.yaml").write_text(yaml.safe_dump(metadata), encoding="utf-8")
    return metadata


def load_tool(root, before=None):
    registry = ToolRegistry()
    bind_step_history(registry, root, before=before)
    return registry.get("read_step_history")


def write(root, *messages, attempt=1):
    PipelineTranscriptStorage(root / "pipeline").save("/repo", f"transcript_att_{attempt:04d}", list(messages))


async def read(tool, step="plan", **kwargs):
    return await tool.execute(tool_input={"step": step, **kwargs}, context=ToolContext())


@pytest.mark.parametrize("source", ["headless", "web"])
def test_history_binding_respects_headless_file_delivery(tmp_path, monkeypatch, source):
    from iac_code.cli.output_file import OutputFileTool
    from iac_code.cli.template_validation import TemplateValidation
    from iac_code.services.agent_factory import AgentFactoryOptions, create_agent_runtime

    monkeypatch.chdir(tmp_path)
    snapshot(tmp_path, 0, terminal=True)
    output = OutputFileTool(TemplateValidation())
    runtime = create_agent_runtime(
        AgentFactoryOptions(
            model="qwen3.6-plus",
            cwd=str(tmp_path),
            source=source,
            pipeline_history_root=tmp_path,
            headless_output_tool=output,
            disable_external_services=True,
        )
    )
    assert runtime.tool_registry.get("read_step_history") is not None
    assert "first use read_step_history" in runtime.agent_loop.system_prompt
    assert runtime.tool_registry.get("output_file") is (output if source == "headless" else None)
    assert ("call output_file alone" in runtime.agent_loop.system_prompt) == (source == "headless")


@pytest.mark.parametrize("current", [0, 1, 2])
@pytest.mark.asyncio
async def test_step_agent_exposes_only_previous_steps(tmp_path: Path, current: int):
    snapshot(tmp_path, current)
    steps = [StepSpec(step_id=s, conclusion_field=s, forward=None, prompt_file="") for s in STEPS]
    deps = {s: [] for s in STEPS}
    root_storage = MagicMock()
    root_storage.session_dir.return_value = tmp_path
    base = ToolRegistry()
    executor = StepExecutor(
        provider_manager=MagicMock(),
        base_tool_registry=base,
        root_session_storage=root_storage,
        session_storage=PipelineTranscriptStorage(tmp_path / "pipeline"),
        pipeline=LoadedPipeline(name="demo", steps=steps, context_dependencies=deps, max_rollbacks=2, skills={}),
        pipeline_dir=tmp_path,
    )
    agent = executor.build_agent_loop_context(
        steps[current], PipelineContext(deps), "root", transcript_id=f"transcript_att_{current + 1:04d}"
    ).agent_loop
    history = agent.tool_registry.get("read_step_history")
    assert not base.get("read_step_history")
    if current == 0:
        assert history is None
        return
    assert history.input_schema["properties"]["step"]["enum"] == STEPS[:current]
    for index, step in enumerate(STEPS[:current], 1):
        write(tmp_path, Message(role="assistant", content=f"from {step}"), attempt=index)
        assert f"from {step}" in (await read(history, step)).content
    assert (await read(history, STEPS[current])).is_error
    assert (await read(history, "../other")).is_error
    assert (await read(history, session_id="another")).is_error
    for tools in (IncludeExcludeConfig(include=["read_file"]), IncludeExcludeConfig(exclude=["read_step_history"])):
        steps[current].tools = tools
        restricted = executor.build_agent_loop_context(
            steps[current], PipelineContext(deps), "root", transcript_id=f"transcript_att_{current + 1:04d}"
        ).agent_loop
        assert restricted.tool_registry.get("read_step_history") is None


@pytest.mark.asyncio
async def test_early_exit_survives_restart_and_pages_without_dropping_text(tmp_path):
    snapshot(tmp_path, 0, terminal=True)
    quote = "quoted 22 servers\n" + "data and amounts\n" * 800 + "total 1234"
    write(tmp_path, Message(role="user", content="make a quote"), Message(role="assistant", content=quote))
    page = json.loads((await read(load_tool(tmp_path), query="servers")).content)
    assert page["next_offset"] == 12000
    rest = json.loads((await read(load_tool(tmp_path), query="servers", offset=page["next_offset"])).content)
    assert rest["next_offset"] is None
    assert page["text"] + rest["text"] == f"[assistant]\n{quote}\n"
    assert (await read(load_tool(tmp_path), query="absent")).is_error


@pytest.mark.asyncio
async def test_prior_turns_are_data_not_raw_internal_messages(tmp_path):
    snapshot(tmp_path, 0, terminal=True)
    write(
        tmp_path,
        Message(role="user", content="请完成当前步骤：plan。"),
        Message(role="user", content="private summary", metadata={"type": "compaction_summary"}),
        Message(role="user", content="你还没有成功调用 complete_step 工具提交结论。"),
        Message(role="user", content=COMPLETION_REMINDER),
        Message(role="user", content="upload a list"),
        Message(
            role="assistant",
            content=[
                ThinkingBlock(thinking="private reasoning"),
                TextBlock(text="previous quote"),
                ToolUseBlock(name="other", id="tool", input={"secret": "private arguments"}),
                ToolUseBlock(name="ask_user_question", id="ask", input={"question": "Region?"}),
            ],
        ),
        Message(
            role="user",
            content=[
                ToolResultBlock(tool_use_id="tool", content="private result"),
                ToolResultBlock(tool_use_id="ask", content='{"selected_label":"Hangzhou","free_text":"Zone B"}'),
            ],
        ),
        Message(role="assistant", content="password=private_password"),
    )
    tool = load_tool(tmp_path)
    assert tool.is_read_only()
    result = await read(tool)
    assert not result.is_error
    text = json.loads(result.content)["text"]
    assert all(t in text for t in ["upload a list", "previous quote", "Region?", "Hangzhou Zone B"])
    assert "private" not in text and "当前步骤" not in text and "complete_step" not in text


def test_retries_and_rollback_do_not_leak_old_attempts(tmp_path):
    meta = snapshot(tmp_path, 2, terminal=True)
    meta["state_machine"]["step_statuses"]["preview"] = "stale"
    items = meta["attempts"]["items"]
    items["att_0004"] = {**items["att_0001"], "status": "rolled_back"}
    items["att_0005"] = {**items["att_0001"], "scope": "candidate"}
    (tmp_path / "pipeline/meta.yaml").write_text(yaml.safe_dump(meta), encoding="utf-8")
    assert load_tool(tmp_path).input_schema["properties"]["step"]["enum"] == ["deploy"]


@pytest.mark.asyncio
async def test_already_bound_reader_rechecks_checkpoint_after_rollback(tmp_path):
    meta = snapshot(tmp_path, 1)
    write(tmp_path, Message(role="assistant", content="old choice"))
    reader = load_tool(tmp_path, before="preview")
    assert "old choice" in (await read(reader)).content
    meta["state_machine"]["step_statuses"]["plan"] = "stale"
    (tmp_path / "pipeline/meta.yaml").write_text(yaml.safe_dump(meta), encoding="utf-8")
    assert (await read(reader)).is_error


def test_repl_rebinds_on_handoff_and_clears_on_session_switch(tmp_path):
    from iac_code.pipeline.config import RunMode
    from iac_code.ui.repl import InlineREPL

    snapshot(tmp_path, 0, terminal=True)
    repl = InlineREPL.__new__(InlineREPL)
    repl.tool_registry = ToolRegistry()
    repl._session_storage = MagicMock()
    repl._session_id = "first"
    repl._session_storage.session_dir.return_value = tmp_path
    repl._set_runtime_mode(RunMode.NORMAL)
    assert repl.tool_registry.get("read_step_history")
    repl._session_id = "other"
    repl._session_storage.session_dir.return_value = tmp_path / "other"
    repl._set_runtime_mode(RunMode.NORMAL)
    assert not repl.tool_registry.get("read_step_history")


@pytest.mark.asyncio
async def test_unavailable_and_symlinked_conversations_fail_closed(tmp_path):
    assert load_tool(tmp_path) is None
    snapshot(tmp_path, 0, terminal=True)
    history = load_tool(tmp_path)
    assert (await read(history)).is_error
    other = tmp_path / "other"
    other.mkdir()
    write(other, Message(role="assistant", content="unrelated"))
    path = tmp_path / "pipeline/transcripts"
    try:
        path.symlink_to(other / "pipeline/transcripts", target_is_directory=True)
    except OSError:
        pytest.skip("directory symlinks unavailable")
    assert (await read(history)).is_error
