"""Offline tests for the one-shot headless file answer."""

from __future__ import annotations

import hashlib
import io
import json
from unittest.mock import MagicMock

import pytest

from iac_code.agent.agent_loop import AgentLoop
from iac_code.agent.agent_types import AgentDefinition, filter_tools
from iac_code.cli.headless import EXIT_ERROR, EXIT_OK, HeadlessRunner
from iac_code.cli.output_file import OutputFileTool
from iac_code.cli.output_formats import OutputFormat
from iac_code.cli.template_validation import TemplateValidation
from iac_code.services.permissions.pipeline import check_tool_permission
from iac_code.tools.base import ToolContext, ToolRegistry
from iac_code.tools.read_file import ReadFileTool
from iac_code.types.permissions import ToolPermissionContext
from iac_code.types.stream_events import (
    MessageEndEvent,
    MessageStartEvent,
    TextDeltaEvent,
    ToolResultEvent,
    ToolUseEndEvent,
    ToolUseStartEvent,
    Usage,
)

TEMPLATE = b"ROSTemplateFormatVersion: '2015-09-01'\nResources:\n  Vpc:\n    Type: ALIYUN::ECS::VPC\n"


def receipt(path, data):
    yield ToolUseEndEvent(tool_use_id="check", name="ros_validate_template", input={"template_url": str(path)})
    yield ToolResultEvent(
        tool_use_id="check",
        tool_name="ros_validate_template",
        result="OK",
        metadata={"ros_remote_validation": {"http_status": 200, "sha256": hashlib.sha256(data).hexdigest()}},
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("fmt", list(OutputFormat))
@pytest.mark.parametrize("notes", [{}, {"prefix": "校验通过", "suffix": "资源清单\n\n- `Vpc`"}])
async def test_complete_file_ends_real_loop_without_model_echo(tmp_path, monkeypatch, fmt, notes):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    data = TEMPLATE + "# 完整的文件\r\n".encode() * 3500
    path = tmp_path / "template.yaml"
    path.write_bytes(data)
    out = io.StringIO()
    runner = HeadlessRunner(
        model="test", output_stream=out, output_format=fmt, require_validated_template=path, max_turns=1
    )
    provider = MagicMock()
    provider.get_model_name.return_value = "test"
    calls = []

    async def stream(messages, system, tools=None):
        calls.append(messages)
        yield MessageStartEvent(message_id="answer")
        yield TextDeltaEvent(text="Preparing the file.")
        yield ToolUseStartEvent(tool_use_id="file", name="output_file")
        args = {"path": path.name, "language": "yaml", **notes}
        yield ToolUseEndEvent(tool_use_id="file", name="output_file", input=args)
        yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

    provider.stream = stream

    def create_loop():
        registry = ToolRegistry()
        registry.register(runner._output_file)
        for event in receipt(path, data):
            runner._output_file.validation.handle(event)
        return AgentLoop(
            provider_manager=provider, system_prompt="test", tool_registry=registry, max_turns=1, cwd=str(tmp_path)
        )

    monkeypatch.setattr(runner, "_create_agent_loop", create_loop)
    assert await runner.run("Return the file") == EXIT_OK
    assert len(calls) == 1
    expected = "```yaml\n" + data.decode() + "```"
    if notes:
        expected = "校验通过\n\n" + expected + "\n\n资源清单\n\n- `Vpc`"
    if fmt == OutputFormat.TEXT:
        assert out.getvalue() == expected + "\n"
    elif fmt == OutputFormat.JSON:
        reply = json.loads(out.getvalue())
        assert reply["text"] == expected
        assert "完整的文件" not in str(reply["tool_uses"])
    else:
        records = [json.loads(line) for line in out.getvalue().splitlines()]
        assert records[-1] == {"type": "text_delta", "text": expected}
        assert "完整的文件" not in str(records[:-1])


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("language", "body", "expected"),
    [
        ("json", "{}", "```json\n{}\n```"),
        ("custom-lang", "hello\n", "```custom-lang\nhello\n```"),
        ("c++", "", "```c++\n```"),
        ("", "text", "```\ntext\n```"),
        ("md", "```sh\nls\n```\n", "````md\n```sh\nls\n```\n````"),
    ],
)
async def test_code_blocks(tmp_path, language, body, expected):
    tool = OutputFileTool(TemplateValidation())
    (tmp_path / "file").write_bytes(body.encode())
    args = {"file_path": "file", **({"language": language} if language else {})}
    assert tool.validate_input(args)[0]
    result = await tool.execute(tool_input=args, context=ToolContext(cwd=str(tmp_path)))
    assert result.terminal and not result.is_error
    assert tool.text == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("notes", "expected"),
    [
        ({"prefix": "Ready\r\n"}, "Ready\n\n```json\n{}\n```"),
        ({"suffix": "\n- one\n- two\n"}, "```json\n{}\n```\n\n- one\n- two"),
        ({"prefix": "  \n", "suffix": ""}, "```json\n{}\n```"),
        (
            {"prefix": "Ready\r\n\r\n```json", "suffix": "```\r\n\r\n- item"},
            "Ready\n\n```json\n{}\n```\n\n- item",
        ),
        ({"prefix": "```json", "suffix": "```"}, "```json\n{}\n```"),
    ],
)
async def test_optional_file_notes(tmp_path, notes, expected):
    tool = OutputFileTool(TemplateValidation())
    (tmp_path / "file").write_bytes(b"{}")
    args = {"path": "file", "language": "json", **notes}
    assert tool.validate_input(args)[0]
    result = await tool.execute(tool_input=args, context=ToolContext(cwd=str(tmp_path)))
    assert result.terminal and tool.text == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["prefix", "suffix"])
async def test_file_notes_cannot_add_another_fenced_block(tmp_path, field):
    tool = OutputFileTool(TemplateValidation())
    (tmp_path / "file").write_bytes(b"ok")
    assert not tool.validate_input({"path": "file", field: ["text"]})[0]
    for fence in ["```yaml", "  ~~~"]:
        args = {"path": "file", field: "Notes\n" + fence}
        result = await tool.execute(tool_input=args, context=ToolContext(cwd=str(tmp_path)))
        assert result.is_error and not result.terminal and tool.text is None
    args = {"path": "file", "language": "json", "prefix": "```yaml", "suffix": "```"}
    result = await tool.execute(tool_input=args, context=ToolContext(cwd=str(tmp_path)))
    assert result.is_error and tool.text is None


@pytest.mark.asyncio
async def test_no_unsafe_or_unreadable_output(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    tool = OutputFileTool(TemplateValidation())
    for name, content in (("../outside", b"private"), (".env", b"private"), ("binary", b"a\0b"), ("invalid", b"\xff")):
        (root / name).write_bytes(content)
    for name in ("../outside", ".env", "missing", ".", "binary", "invalid"):
        result = await tool.execute(tool_input={"path": name}, context=ToolContext(cwd=str(root)))
        assert result.is_error and not result.terminal and tool.text is None
    for label in ["yaml\ntext", "```", "x y"]:
        assert not tool.validate_input({"path": "file", "language": label})[0]


@pytest.mark.asyncio
async def test_only_a_successful_standalone_call_finishes_the_prompt(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    (tmp_path / "result").write_bytes(b"final")
    out = io.StringIO()
    runner = HeadlessRunner(model="test", output_stream=out)
    provider = MagicMock()
    provider.get_model_name.return_value = "test"
    requests = []

    async def stream(messages, system, tools=None):
        requests.append(messages)
        count = len(requests)
        yield MessageStartEvent(message_id=str(count))
        if count == 1:
            yield ToolUseStartEvent(tool_use_id="read", name="read_file")
            yield ToolUseEndEvent(tool_use_id="read", name="read_file", input={"path": "result"})
        args = {"path": "missing" if count == 2 else "result", "language": "hcl"}
        yield ToolUseStartEvent(tool_use_id=str(count), name="output_file")
        yield ToolUseEndEvent(tool_use_id=str(count), name="output_file", input=args)
        yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

    provider.stream = stream

    def create_loop():
        registry = ToolRegistry()
        registry.register(runner._output_file)
        registry.register(ReadFileTool())
        return AgentLoop(
            provider_manager=provider, system_prompt="test", tool_registry=registry, max_turns=4, cwd=str(tmp_path)
        )

    monkeypatch.setattr(runner, "_create_agent_loop", create_loop)
    assert await runner.run("Return the file") == EXIT_OK
    assert len(requests) == 3
    assert out.getvalue() == "```hcl\nfinal\n```\n"


@pytest.mark.asyncio
@pytest.mark.parametrize("denied", ["read_file", "output_file"])
async def test_file_delivery_honors_permission_denials(tmp_path, denied):
    tool = OutputFileTool(TemplateValidation())
    context = ToolPermissionContext(cwd=str(tmp_path), deny_rules={"cli": [denied]})
    decision = await check_tool_permission(tool, {"path": "app.yaml"}, context)
    assert decision.behavior == "deny"


@pytest.mark.asyncio
async def test_symlink_cannot_export_outside_file(tmp_path):
    folder = tmp_path / "folder"
    folder.mkdir()
    (tmp_path / "outside").write_bytes(b"private")
    try:
        (folder / "link").symlink_to(tmp_path / "outside")
    except OSError:
        pytest.skip("symlinks unavailable")
    tool = OutputFileTool(TemplateValidation())
    result = await tool.execute(tool_input={"path": "link"}, context=ToolContext(cwd=str(folder)))
    assert result.is_error and tool.text is None


@pytest.mark.asyncio
async def test_strict_output_requires_same_path_and_validated_bytes(tmp_path):
    target = tmp_path / "app.yaml"
    other = tmp_path / "other.yaml"
    target.write_bytes(TEMPLATE)
    other.write_bytes(TEMPLATE)
    tool = OutputFileTool(TemplateValidation(target))
    context = ToolContext(cwd=str(tmp_path))
    assert (await tool.execute(tool_input={"path": target.name}, context=context)).is_error
    for event in receipt(target, TEMPLATE):
        tool.validation.handle(event)
    assert (await tool.execute(tool_input={"path": other.name}, context=context)).is_error
    target.write_bytes(TEMPLATE + b"# changed")
    assert (await tool.execute(tool_input={"path": target.name}, context=context)).is_error
    assert tool.text is None


@pytest.mark.asyncio
async def test_no_file_emitted_if_changed_after_selection(tmp_path, monkeypatch):
    target = tmp_path / "app.yaml"
    target.write_bytes(TEMPLATE)
    out = io.StringIO()
    runner = HeadlessRunner(model="test", output_stream=out, require_validated_template=target)

    async def stream(prompt):
        for event in receipt(target, TEMPLATE):
            yield event
        result = await runner._output_file.execute(
            tool_input={"path": target.name, "prefix": "OK", "suffix": "Vpc"}, context=ToolContext(cwd=str(tmp_path))
        )
        assert result.terminal
        target.write_bytes(TEMPLATE + b"# changed")

    loop = MagicMock()
    loop.run_streaming = stream
    monkeypatch.setattr(runner, "_create_agent_loop", lambda: loop)
    assert await runner.run("Return the file") == EXIT_ERROR
    assert out.getvalue() == ""


def test_file_tool_not_in_default_tools_or_subagents():
    registry = ToolRegistry()
    registry.register_default_tools()
    assert registry.get("output_file") is None
    registry.register(OutputFileTool(TemplateValidation()))
    assert filter_tools(registry, AgentDefinition(agent_type="child", when_to_use="test")).get("output_file") is None
