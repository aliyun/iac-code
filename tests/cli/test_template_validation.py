"""Single-prompt ROS validation, including probes and post-validation edits."""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from typer.testing import CliRunner

from iac_code.cli.headless import EXIT_ERROR, EXIT_MAX_TURNS, EXIT_OK, HeadlessRunner
from iac_code.cli.main import app
from iac_code.cli.output_file import OutputFileTool
from iac_code.cli.output_formats import OutputFormat
from iac_code.cli.template_validation import TemplateValidation
from iac_code.tools.base import ToolContext, ToolRegistry
from iac_code.tools.tool_executor import ToolCallRequest, ToolExecutor
from iac_code.types.stream_events import (
    MessageEndEvent,
    TextDeltaEvent,
    ToolResultEvent,
    ToolUseEndEvent,
    Usage,
)

TEMPLATE = b"ROSTemplateFormatVersion: '2015-09-01'\nResources:\n  Network:\n    Type: ALIYUN::ECS::VPC\n"


def validation(path, *, body=TEMPLATE, failed=False, call="check", generic=False):
    name = "aliyun_api" if generic else "ros_validate_template"
    args = (
        {"product": "ROS", "action": "ValidateTemplate", "params": {"TemplateURL": str(path)}}
        if generic
        else {"template_url": str(path)}
    )
    receipt = {
        "http_status": 400 if failed else 200,
        "request_id": "request-1",
        "sha256": hashlib.sha256(body).hexdigest(),
        "size_bytes": len(body),
    }
    return [
        ToolUseEndEvent(tool_use_id=call, name=name, input=args),
        ToolResultEvent(
            tool_use_id=call,
            tool_name=name,
            result="InvalidTemplate" if failed else "ok",
            is_error=failed,
            metadata={"ros_remote_validation": receipt},
        ),
    ]


async def run(events, *, required=None, fmt=OutputFormat.TEXT, stop="end_turn"):
    out = io.StringIO()
    runner = HeadlessRunner(model="test", output_format=fmt, output_stream=out, require_validated_template=required)

    async def stream(prompt):
        for event in events:
            yield event
        yield TextDeltaEvent(text="0 errors")
        yield MessageEndEvent(stop_reason=stop, usage=Usage())

    with patch.object(runner, "_create_agent_loop", return_value=SimpleNamespace(run_streaming=stream)):
        code = await runner.run("Validate the template")
    return code, out.getvalue()


@pytest.mark.asyncio
@pytest.mark.parametrize("generic", [True, False])
@pytest.mark.parametrize("fmt", list(OutputFormat))
async def test_remote_failure_overrides_success_claim_and_exposes_receipt(tmp_path, generic, fmt, capsys):
    events = validation(tmp_path / "app.yml", failed=True, generic=generic)
    code, out = await run(events, fmt=fmt)
    assert code == EXIT_ERROR
    if fmt == OutputFormat.TEXT:
        assert "validation failed" in capsys.readouterr().err
    elif fmt == OutputFormat.JSON:
        result = json.loads(out)
        assert result["error"]
        assert result["tool_uses"][0]["ros_remote_validation"]["http_status"] == 400
    else:
        records = [json.loads(line) for line in out.splitlines()]
        assert records[-1]["type"] == "error"
        assert records[1]["metadata"]["ros_remote_validation"]["request_id"] == "request-1"


@pytest.mark.asyncio
@pytest.mark.parametrize("generic", [True, False])
async def test_unregistered_validator_is_not_a_validation_attempt(tmp_path, generic):
    target = tmp_path / "app.yml"
    target.write_bytes(TEMPLATE)
    context = ToolContext(cwd=str(tmp_path))
    call = validation(target, generic=generic, call="unavailable")[0]
    request = ToolCallRequest(id=call.tool_use_id, name=call.name, input=call.input)
    (result,) = await ToolExecutor(ToolRegistry()).execute_batch([request], context)
    assert result.is_error
    events = [call, ToolResultEvent(request.id, request.name, result.content, result.is_error, result.metadata)]
    assert (await run(events))[0] == EXIT_OK
    assert (await run(events, required=target))[0] == EXIT_ERROR
    assert (await run(validation(target, failed=True) + events))[0] == EXIT_ERROR
    assert (await run(validation(target) + events, required=target))[0] == EXIT_OK

    tool = OutputFileTool(TemplateValidation())
    for event in events:
        tool.validation.handle(event)
    assert (await tool.execute(tool_input={"path": target.name}, context=context)).terminal


@pytest.mark.asyncio
async def test_only_last_validation_of_required_file_matters(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    target = tmp_path / "result.yml"
    target.write_bytes(TEMPLATE)
    probe = tmp_path / "probe.yml"
    probe.write_bytes(TEMPLATE)
    failed = validation(target, failed=True)
    other = validation(probe, call="probe")
    repaired = validation("./result.yml", call="fixed")
    assert (await run([], required=target))[0] == EXIT_ERROR
    assert (await run(other, required=target))[0] == EXIT_ERROR
    assert (await run(failed + other, required=target))[0] == EXIT_ERROR
    assert (await run(failed + repaired, required=target))[0] == EXIT_OK
    assert (await run(failed + repaired))[0] == EXIT_OK
    assert (await run(validation("child/../result.yml"), required=target))[0] == EXIT_OK
    assert (await run(repaired + validation(probe, failed=True, call="probe"), required=target))[0] == EXIT_OK
    assert (await run(repaired + failed, required=target))[0] == EXIT_ERROR
    assert (await run(failed, required=target, stop="max_turns"))[0] == EXIT_MAX_TURNS


@pytest.mark.asyncio
async def test_missing_receipt_or_changed_file_cannot_pass(tmp_path):
    target = tmp_path / "app.yml"
    events = validation(target)
    assert (await run(events, required=target))[0] == EXIT_ERROR
    target.write_bytes(TEMPLATE.replace(b"Network", b"Changed"))
    assert (await run(events, required=target))[0] == EXIT_ERROR
    assert (await run(events))[0] == EXIT_ERROR
    target.write_bytes(TEMPLATE)
    events[-1].metadata["ros_remote_validation"]["http_status"] = 403
    assert (await run(events, required=target))[0] == EXIT_ERROR
    events[-1].metadata = {"ros_validation": {"error_count": 0}}
    assert (await run(events, required=target))[0] == EXIT_ERROR


@pytest.mark.asyncio
async def test_remote_url_and_inline_checks_do_not_validate_a_local_file(tmp_path):
    target = tmp_path / "app.yml"
    target.write_bytes(TEMPLATE)
    remote = validation("oss://example/app.yml")
    inline = validation(target, generic=True)
    inline[0].input["params"] = {"TemplateBody": TEMPLATE.decode()}
    for events in (remote, inline, []):
        assert (await run(events))[0] == EXIT_OK
        assert (await run(events, required=target))[0] == EXIT_ERROR


@pytest.mark.asyncio
@pytest.mark.parametrize("section", [b"", b"Resources: {}", b"Resources: []"])
async def test_remote_200_on_partial_template_does_not_satisfy_generation(tmp_path, section):
    target = tmp_path / "partial.yaml"
    body = b"ROSTemplateFormatVersion: '2015-09-01'\nParameters: {}\n" + section
    target.write_bytes(body)
    events = validation(target, body=body)
    assert (await run(events, required=target))[0] == EXIT_ERROR
    assert (await run(events))[0] == EXIT_OK


def test_cli_requires_single_prompt_for_validation_target():
    cli = CliRunner()
    args = ["--require-validated-template", "app.yaml"]
    assert cli.invoke(app, args).exit_code != 0
    with patch("iac_code.cli.headless.HeadlessRunner") as runner:
        runner.return_value.run = AsyncMock(return_value=0)
        result = cli.invoke(app, [*args, "--prompt", "Generate a template"])
        assert result.exit_code == 0
        assert runner.call_args.kwargs["require_validated_template"] == Path("app.yaml")
