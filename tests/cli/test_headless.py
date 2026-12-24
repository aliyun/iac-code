"""Tests for HeadlessRunner."""

from __future__ import annotations

import asyncio
import io
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from typer.testing import CliRunner

from iac_code.agent.message import Message
from iac_code.cli.headless import EXIT_ERROR, EXIT_MAX_TURNS, EXIT_OK, HeadlessRunner
from iac_code.cli.output_formats import OutputFormat
from iac_code.commands.registry import CommandRegistry, PromptCommand
from iac_code.providers.manager import ProviderNotConfiguredError
from iac_code.services.session_backup import SessionBackupService
from iac_code.services.session_storage import SessionStorage
from iac_code.skills.frontmatter import SkillFrontmatter
from iac_code.skills.skill_definition import SkillDefinition
from iac_code.types.skill_source import SkillSource
from iac_code.types.stream_events import (
    ErrorEvent,
    MCPProgressEvent,
    MessageEndEvent,
    PermissionRequestEvent,
    StackInstancesProgressEvent,
    StackProgressEvent,
    SubAgentToolEvent,
    TextDeltaEvent,
    ToolResultEvent,
    ToolUseStartEvent,
    Usage,
)


def _make_runner(
    output_format: OutputFormat = OutputFormat.TEXT,
    output_stream: io.StringIO | None = None,
) -> HeadlessRunner:
    return HeadlessRunner(
        model="test-model",
        output_format=output_format,
        output_stream=output_stream or io.StringIO(),
    )


async def _fake_stream(*events):
    """Create an async generator that yields the given events."""
    for event in events:
        yield event


class _FakeHeadlessMCPPromptProvider:
    def __init__(self, prompt: str = "expanded MCP prompt") -> None:
        self.prompt = prompt
        self.calls: list[tuple[str, str]] = []

    async def get_prompt(self, args: str, context) -> str:
        self.calls.append((args, context.session_id))
        return "{} [{}]".format(self.prompt, args)


def _headless_mcp_prompt_command(provider: _FakeHeadlessMCPPromptProvider) -> PromptCommand:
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


# ---------------------------------------------------------------------------
# Tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_text_output():
    """TextDeltaEvent + MessageEndEvent produces text output and exit code 0."""
    buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    events = [
        TextDeltaEvent(text="Hello, world!"),
        MessageEndEvent(stop_reason="end_turn", usage=Usage(input_tokens=10, output_tokens=5)),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    output = buf.getvalue()
    assert "Hello, world!" in output


@pytest.mark.asyncio
async def test_headless_emits_mcp_config_warnings_to_progress_stream():
    stdout = io.StringIO()
    progress = io.StringIO()
    runner = HeadlessRunner(
        model="test-model",
        output_format=OutputFormat.TEXT,
        output_stream=stdout,
        progress_stream=progress,
    )
    events = [MessageEndEvent(stop_reason="end_turn", usage=Usage())]

    def create_loop_with_mcp_warning():
        runner._mcp_config_warnings = [SimpleNamespace(message="Project MCP server 'pending' is pending approval.")]
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        return mock_loop

    with patch.object(runner, "_create_agent_loop", side_effect=create_loop_with_mcp_warning):
        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    assert "MCP warning: Project MCP server 'pending' is pending approval." in progress.getvalue()


@pytest.mark.asyncio
async def test_headless_emits_dynamic_mcp_config_warnings_to_progress_stream():
    stdout = io.StringIO()
    progress = io.StringIO()
    runner = HeadlessRunner(
        model="test-model",
        output_format=OutputFormat.TEXT,
        output_stream=stdout,
        progress_stream=progress,
    )
    warnings = []

    async def stream_with_dynamic_warning(prompt: str):
        warnings.append(SimpleNamespace(message="MCP server 'broken' prompts discovery failed."))
        yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

    def create_loop_with_warning_reference():
        runner._mcp_config_warnings = warnings
        mock_loop = AsyncMock()
        mock_loop.run_streaming = stream_with_dynamic_warning
        return mock_loop

    with patch.object(runner, "_create_agent_loop", side_effect=create_loop_with_warning_reference):
        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    assert "MCP warning: MCP server 'broken' prompts discovery failed." in progress.getvalue()


@pytest.mark.asyncio
async def test_headless_expands_mcp_prompt_command_before_streaming(monkeypatch):
    stdout = io.StringIO()
    runner = HeadlessRunner(model="test-model", output_format=OutputFormat.TEXT, output_stream=stdout)
    provider = _FakeHeadlessMCPPromptProvider()
    registry = CommandRegistry()
    registry.register(_headless_mcp_prompt_command(provider))

    class FakeLoop:
        def __init__(self) -> None:
            self.run_prompts: list[str] = []
            self.injected: list[str] = []
            self.continued = False

        def inject_user_message(self, message: str) -> None:
            self.injected.append(message)

        async def continue_streaming(self):
            self.continued = True
            yield TextDeltaEvent(text="continued from MCP prompt")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        async def run_streaming(self, prompt: str):
            self.run_prompts.append(prompt)
            yield TextDeltaEvent(text="raw prompt reached LLM")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

    loop = FakeLoop()
    runtime = SimpleNamespace(
        agent_loop=loop,
        session_id="session-headless",
        command_registry=registry,
        mcp_config_warnings=[],
        aclose=AsyncMock(),
    )
    monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", lambda options: runtime)

    exit_code = await runner.run("/mcp__ros__review template=vpc")

    assert exit_code == EXIT_OK
    assert loop.run_prompts == []
    assert loop.injected == ["expanded MCP prompt [template=vpc]"]
    assert loop.continued is True
    assert provider.calls == [("template=vpc", "session-headless")]
    assert "continued from MCP prompt" in stdout.getvalue()


@pytest.mark.asyncio
async def test_headless_closes_agent_runtime_after_run(monkeypatch):
    runner = _make_runner()
    events = [MessageEndEvent(stop_reason="end_turn", usage=Usage())]
    mock_loop = AsyncMock()
    mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
    runtime = SimpleNamespace(agent_loop=mock_loop, mcp_config_warnings=[], aclose=AsyncMock())
    monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", lambda options: runtime)

    exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    runtime.aclose.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize(("flag", "expected"), [(None, True), ("true", True), ("false", False), ("0", False)])
async def test_headless_wiki_default_is_local_to_the_runner(monkeypatch, tmp_path, flag, expected):
    from iac_code.services.wiki_auto_search import enabled

    monkeypatch.chdir(tmp_path)
    if flag is None:
        monkeypatch.delenv("IAC_CODE_WIKI_AUTO_SEARCH", raising=False)
    else:
        monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", flag)

    runner = _make_runner()
    loop = runner._create_agent_loop()
    try:
        assert (loop._wiki_search is not None) is expected
        assert enabled() is (flag == "true")
    finally:
        await runner._runtime.aclose()


def test_headless_explicit_resume_restores_backup_only_session(monkeypatch, tmp_path):
    config_dir = tmp_path / "config"
    backup_root = tmp_path / "backup"
    cwd = tmp_path / "repo"
    cwd.mkdir()
    session_id = "backup-only-headless"
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config_dir))
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(backup_root))
    monkeypatch.chdir(cwd)
    backup_storage = SessionStorage(projects_dir=backup_root / "projects")
    backup_storage.save(str(cwd), session_id, [Message(role="user", content="from backup")], git_branch=None)
    SessionBackupService(backup_storage).initialize_session(str(cwd), session_id)
    captured_options = {}
    mock_loop = AsyncMock()
    runtime = SimpleNamespace(
        agent_loop=mock_loop,
        session_id=session_id,
        mcp_config_warnings=[],
        aclose=AsyncMock(),
    )

    def fake_create_agent_runtime(options):
        captured_options["session_id"] = options.session_id
        captured_options["resume_messages"] = options.resume_messages
        return runtime

    monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", fake_create_agent_runtime)

    runner = HeadlessRunner(model="test-model", resume_session_id=session_id)

    assert runner._create_agent_loop() is mock_loop
    assert captured_options["session_id"] == session_id
    assert captured_options["resume_messages"][0].content == "from backup"
    assert SessionStorage(projects_dir=config_dir / "projects").load(str(cwd), session_id)[0].content == "from backup"


@pytest.mark.asyncio
async def test_headless_backs_up_successful_turn(monkeypatch):
    from iac_code.services.session_backup import BackupReason

    runner = _make_runner()
    events = [MessageEndEvent(stop_reason="end_turn", usage=Usage())]
    mock_loop = AsyncMock()
    mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
    mock_loop._cwd = "/repo"
    mock_loop._session_id = "session-headless"
    mock_loop._session_storage = object()
    runtime = SimpleNamespace(
        agent_loop=mock_loop,
        session_id="session-headless",
        mcp_config_warnings=[],
        aclose=AsyncMock(),
    )
    calls = []

    class FakeBackupService:
        def __init__(self, *, session_storage=None):
            self.session_storage = session_storage

        def backup_session(self, cwd, session_id, *, reason, critical):
            calls.append((self.session_storage, cwd, session_id, reason, critical))

    monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", lambda options: runtime)
    monkeypatch.setattr("iac_code.cli.headless.SessionBackupService", FakeBackupService, raising=False)

    exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    assert calls == [(mock_loop._session_storage, "/repo", "session-headless", BackupReason.NORMAL_TURN_END, False)]


@pytest.mark.asyncio
async def test_headless_logs_non_critical_backup_result_failure(monkeypatch):
    from iac_code.services.session_backup import BackupReason, BackupResult

    runner = _make_runner()
    events = [MessageEndEvent(stop_reason="end_turn", usage=Usage())]
    mock_loop = AsyncMock()
    mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
    mock_loop._cwd = "/repo"
    mock_loop._session_id = "session-headless"
    mock_loop._session_storage = object()
    runtime = SimpleNamespace(
        agent_loop=mock_loop,
        session_id="session-headless",
        mcp_config_warnings=[],
        aclose=AsyncMock(),
    )

    class FakeBackupService:
        def __init__(self, *, session_storage=None):
            self.session_storage = session_storage

        def backup_session(self, cwd, session_id, *, reason, critical):
            assert (self.session_storage, cwd, session_id, reason, critical) == (
                mock_loop._session_storage,
                "/repo",
                "session-headless",
                BackupReason.NORMAL_TURN_END,
                False,
            )
            return BackupResult(enabled=True, succeeded=False, error="[PATH]", retry_count=2)

    monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", lambda options: runtime)
    monkeypatch.setattr("iac_code.cli.headless.SessionBackupService", FakeBackupService, raising=False)

    with patch("iac_code.cli.headless.logger.warning") as warning:
        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    warning.assert_called_once_with(
        "Headless session backup failed (reason={}, retry_count={}): {}",
        "normal_turn_end",
        2,
        "[PATH]",
    )


@pytest.mark.asyncio
async def test_headless_backup_exception_warning_does_not_include_exception_message(monkeypatch):
    from iac_code.services.session_backup import BackupReason

    runner = _make_runner()
    events = [MessageEndEvent(stop_reason="end_turn", usage=Usage())]
    mock_loop = AsyncMock()
    mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
    mock_loop._cwd = "/repo"
    mock_loop._session_id = "session-headless"
    mock_loop._session_storage = object()
    runtime = SimpleNamespace(
        agent_loop=mock_loop,
        session_id="session-headless",
        mcp_config_warnings=[],
        aclose=AsyncMock(),
    )

    class FakeBackupService:
        def __init__(self, *, session_storage=None):
            self.session_storage = session_storage

        def backup_session(self, cwd, session_id, *, reason, critical):
            assert (self.session_storage, cwd, session_id, reason, critical) == (
                mock_loop._session_storage,
                "/repo",
                "session-headless",
                BackupReason.NORMAL_TURN_END,
                False,
            )
            raise RuntimeError("/mnt/oss/customer-bucket/session source failed")

    monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", lambda options: runtime)
    monkeypatch.setattr("iac_code.cli.headless.SessionBackupService", FakeBackupService, raising=False)

    with patch("iac_code.cli.headless.logger.warning") as warning:
        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    warning.assert_called_once_with(
        "Headless session backup failed (reason={}, retry_count={}, error_type={})",
        "normal_turn_end",
        0,
        "RuntimeError",
    )
    assert "/mnt/oss/customer-bucket" not in " ".join(str(arg) for arg in warning.call_args.args)


@pytest.mark.asyncio
async def test_json_output():
    """TextDeltaEvent + MessageEndEvent produces valid JSON output and exit code 0."""
    buf = io.StringIO()
    runner = _make_runner(OutputFormat.JSON, buf)

    events = [
        TextDeltaEvent(text="result text"),
        MessageEndEvent(stop_reason="end_turn", usage=Usage(input_tokens=10, output_tokens=5)),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    output = buf.getvalue()
    parsed = json.loads(output)
    assert parsed["text"] == "result text"


@pytest.mark.asyncio
async def test_json_output_reports_local_runtime_creation_error():
    """Creation-time failures should be represented in the machine-readable JSON output."""
    buf = io.StringIO()
    runner = _make_runner(OutputFormat.JSON, buf)

    with patch.object(
        runner,
        "_create_agent_loop",
        side_effect=RuntimeError("DB_PASSWORD=hunter2 at /Users/alice/.iac-code/settings.yml"),
    ):
        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_ERROR
    parsed = json.loads(buf.getvalue())
    assert "error" in parsed
    assert parsed["error_id"]
    assert "hunter2" in parsed["error"]
    assert "/Users/alice" in parsed["error"]


@pytest.mark.asyncio
async def test_stream_json_output_reports_local_runtime_creation_error():
    """Creation-time failures should be represented in the machine-readable stream-json output."""
    buf = io.StringIO()
    runner = _make_runner(OutputFormat.STREAM_JSON, buf)

    with patch.object(
        runner,
        "_create_agent_loop",
        side_effect=RuntimeError("DB_PASSWORD=hunter2 at /Users/alice/.iac-code/settings.yml"),
    ):
        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_ERROR
    parsed = json.loads(buf.getvalue())
    assert parsed["type"] == "error"
    assert parsed["error_id"]
    assert "hunter2" in parsed["error"]
    assert "/Users/alice" in parsed["error"]


@pytest.mark.asyncio
async def test_permission_auto_approved():
    """PermissionRequestEvent future is auto-approved with True."""
    buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    loop = asyncio.get_running_loop()
    future: asyncio.Future[bool] = loop.create_future()

    events = [
        PermissionRequestEvent(
            tool_name="bash",
            tool_input={"command": "ls"},
            tool_use_id="tu_1",
            response_future=future,
        ),
        MessageEndEvent(stop_reason="end_turn", usage=Usage()),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    assert future.result() is True


@pytest.mark.asyncio
async def test_error_returns_exit_code_1():
    """ErrorEvent causes exit code 1."""
    buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    events = [
        ErrorEvent(error="something went wrong", is_retryable=False),
        MessageEndEvent(stop_reason="end_turn", usage=Usage()),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_ERROR


@pytest.mark.asyncio
async def test_max_turns_returns_exit_code_2():
    """MessageEndEvent with stop_reason='max_turns' causes exit code 2."""
    buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    events = [
        TextDeltaEvent(text="partial"),
        MessageEndEvent(stop_reason="max_turns", usage=Usage()),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_MAX_TURNS


# ---------------------------------------------------------------------------
# CLI Flag Wiring Tests
# ---------------------------------------------------------------------------

runner_cli = CliRunner()


class TestCLIFlags:
    def test_prompt_flag_triggers_headless(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            runner_cli.invoke(app, ["-p", "hello"])

            mock_runner.assert_called_once()
            mock_instance.run.assert_called_once_with("hello")

    def test_prompt_flag_does_not_start_update_checker(self):
        from iac_code.cli.main import app

        with (
            patch("iac_code.cli.headless.HeadlessRunner") as mock_runner,
            patch("iac_code.services.update_checker.start_background_update_check") as update_checker,
        ):
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            result = runner_cli.invoke(app, ["-p", "hello"])

            assert result.exit_code == 0
            mock_runner.assert_called_once()
            mock_instance.run.assert_called_once_with("hello")
            update_checker.assert_not_called()

    def test_prompt_flag_rejects_pipeline_mode(self, monkeypatch):
        from iac_code.cli.main import app

        monkeypatch.setenv("IAC_CODE_MODE", "pipeline")
        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            result = runner_cli.invoke(app, ["-p", "hello"])

        assert result.exit_code == 1
        assert "Single-prompt headless mode does not support pipelines" in result.output
        assert "iac-code web" in result.output
        assert "IAC_CODE_MODE=normal" in result.output
        mock_runner.assert_not_called()

    def test_acp_server_does_not_start_update_checker(self):
        import sys
        import types

        from iac_code.cli.main import app

        fake_acp = types.ModuleType("iac_code.acp")
        fake_acp.acp_main = MagicMock()
        fake_acp.acp_main_http = MagicMock()

        with (
            patch.dict(sys.modules, {"iac_code.acp": fake_acp}),
            patch("iac_code.services.update_checker.start_background_update_check") as update_checker,
        ):
            result = runner_cli.invoke(app, ["acp"])

        assert result.exit_code == 0
        fake_acp.acp_main.assert_called_once()
        update_checker.assert_not_called()

    def test_a2a_server_does_not_start_update_checker(self):
        import sys
        import types

        from iac_code.cli.main import app

        fake_a2a_app = types.ModuleType("iac_code.a2a.app")
        fake_a2a_app.run_server = MagicMock()
        fake_a2a_app.resolve_token = MagicMock(return_value=None)
        fake_a2a_app.resolve_basic_credentials = MagicMock(return_value=None)
        fake_a2a_app.resolve_api_key = MagicMock(return_value=None)
        fake_a2a_app.resolve_api_key_header = MagicMock(return_value=None)

        with (
            patch.dict(sys.modules, {"iac_code.a2a.app": fake_a2a_app}),
            patch("iac_code.services.update_checker.start_background_update_check") as update_checker,
        ):
            result = runner_cli.invoke(app, ["a2a"])

        assert result.exit_code == 0
        fake_a2a_app.run_server.assert_called_once()
        update_checker.assert_not_called()

    def test_a2a_client_call_does_not_start_update_checker(self):
        from iac_code.cli.main import app

        with (
            patch("iac_code.cli.main._run_a2a_call", new=AsyncMock(return_value="")) as run_a2a_call,
            patch("iac_code.services.update_checker.start_background_update_check") as update_checker,
        ):
            result = runner_cli.invoke(
                app,
                ["a2a-client", "call", "--url", "http://example.test/a2a", "--prompt", "hello"],
            )

        assert result.exit_code == 0
        run_a2a_call.assert_awaited_once()
        update_checker.assert_not_called()

    def test_output_format_passed_to_headless(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            runner_cli.invoke(app, ["-p", "hello", "--output-format", "json"])

            call_kwargs = mock_runner.call_args[1]
            assert call_kwargs["output_format"] == OutputFormat.JSON

    def test_invalid_output_format_exits_before_headless_runner(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            result = runner_cli.invoke(app, ["-p", "hello", "--output-format", "invalid"])

        assert result.exit_code != 0
        assert "Invalid --output-format 'invalid'" in result.output
        assert "Valid values: text, json, stream-json" in result.output
        assert "Traceback" not in result.output
        mock_runner.assert_not_called()

    def test_invalid_output_format_exits_before_provider_env_lookup(self, monkeypatch):
        from iac_code.cli.main import app

        monkeypatch.setenv("IAC_CODE_PROVIDER", "NotAProvider")
        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            result = runner_cli.invoke(app, ["-p", "hello", "--output-format", "invalid"])

        assert result.exit_code != 0
        assert "Invalid --output-format 'invalid'" in result.output
        assert "Invalid IAC_CODE_PROVIDER" not in result.output
        mock_runner.assert_not_called()

    def test_output_format_is_case_insensitive(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            result = runner_cli.invoke(app, ["-p", "hello", "--output-format", "TEXT"])

        assert result.exit_code == 0
        call_kwargs = mock_runner.call_args[1]
        assert call_kwargs["output_format"] == OutputFormat.TEXT

    def test_verbose_passed_to_headless(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            result = runner_cli.invoke(app, ["-p", "hello", "--verbose"])

        assert result.exit_code == 0
        call_kwargs = mock_runner.call_args[1]
        assert call_kwargs["verbose"] is True

    def test_thinking_enabled_passed_to_headless(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            result = runner_cli.invoke(app, ["-p", "hello", "--no-thinking-enabled"])

        assert result.exit_code == 0
        call_kwargs = mock_runner.call_args[1]
        assert call_kwargs["thinking_enabled"] is False

    def test_thinking_enabled_defaults_to_enabled_for_headless(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            result = runner_cli.invoke(app, ["-p", "hello"])

        assert result.exit_code == 0
        call_kwargs = mock_runner.call_args[1]
        assert call_kwargs["thinking_enabled"] is True

    @pytest.mark.parametrize(
        ("flag", "expected"),
        [
            ("--thinking-enabled", True),
            ("--no-thinking-enabled", False),
        ],
    )
    def test_headless_cli_thinking_enabled_reaches_agent_runtime(self, monkeypatch, flag, expected):
        from iac_code.cli.main import app

        captured = {}

        class FakeLoop:
            async def run_streaming(self, prompt):
                captured["prompt"] = prompt
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRuntime:
            agent_loop = FakeLoop()
            mcp_config_warnings = []

            async def aclose(self):
                captured["closed"] = True

        def fake_create_agent_runtime(options):
            captured["options"] = options
            return FakeRuntime()

        monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", fake_create_agent_runtime)

        result = runner_cli.invoke(app, ["-p", "hello", flag])

        assert result.exit_code == 0
        assert captured["prompt"] == "hello"
        assert captured["options"].request_policy_override.thinking_enabled is expected
        assert captured["closed"] is True

    def test_headless_cli_without_thinking_flag_enables_thinking_by_default(self, monkeypatch):
        from iac_code.cli.main import app

        captured = {}

        class FakeLoop:
            async def run_streaming(self, prompt):
                captured["prompt"] = prompt
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRuntime:
            agent_loop = FakeLoop()
            mcp_config_warnings = []

            async def aclose(self):
                captured["closed"] = True

        def fake_create_agent_runtime(options):
            captured["options"] = options
            return FakeRuntime()

        monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", fake_create_agent_runtime)

        result = runner_cli.invoke(
            app,
            [
                "-p",
                "hello",
                "--output-format",
                "json",
                "--max-turns",
                "3",
            ],
        )

        assert result.exit_code == 0
        assert captured["prompt"] == "hello"
        assert captured["options"].request_policy_override.thinking_enabled is True
        assert captured["options"].max_turns == 3
        assert captured["closed"] is True

    def test_headless_cli_without_thinking_flag_keeps_dashscope_default_thinking_enabled(self, monkeypatch):
        from iac_code.cli.main import app
        from iac_code.providers.manager import create_provider

        captured = {}

        class FakeLoop:
            async def run_streaming(self, prompt):
                captured["prompt"] = prompt
                yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

        class FakeRuntime:
            agent_loop = FakeLoop()
            mcp_config_warnings = []

            async def aclose(self):
                captured["closed"] = True

        def fake_create_agent_runtime(options):
            captured["options"] = options
            return FakeRuntime()

        monkeypatch.setattr("iac_code.services.agent_factory.create_agent_runtime", fake_create_agent_runtime)
        monkeypatch.setattr("iac_code.config.get_provider_config", lambda provider_key: {})

        result = runner_cli.invoke(app, ["-p", "hello", "--model", "glm-5.2"])

        assert result.exit_code == 0
        assert captured["options"].model == "glm-5.2"
        assert captured["options"].request_policy_override.thinking_enabled is True
        provider = create_provider(
            captured["options"].model,
            credentials={"dashscope": "key"},
            provider_key_override="dashscope",
            request_policy_override=captured["options"].request_policy_override,
        )
        assert provider._build_thinking_kwargs() == {"extra_body": {"enable_thinking": True}}

    def test_max_turns_passed_to_headless(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            runner_cli.invoke(app, ["-p", "hello", "--max-turns", "5"])

            call_kwargs = mock_runner.call_args[1]
            assert call_kwargs["max_turns"] == 5

    def test_stdin_prompt(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            mock_instance = MagicMock()
            mock_instance.run = AsyncMock(return_value=0)
            mock_runner.return_value = mock_instance

            runner_cli.invoke(app, ["-p", "-"], input="hello from stdin")

            mock_instance.run.assert_called_once_with("hello from stdin")

    def test_piped_mcp_without_controlling_tty_returns_cli_guidance(self, monkeypatch):
        from iac_code.cli.main import app

        def fail_open(path, flags):
            _ = flags
            if path in {"/dev/tty", "CONIN$"}:
                raise OSError("No such device or address: '/dev/tty'")
            raise AssertionError(path)

        monkeypatch.setattr("iac_code.cli.main.os.open", fail_open)

        result = runner_cli.invoke(app, ["tui"], input="/mcp\n")

        assert result.exit_code == 1
        assert isinstance(result.exception, SystemExit)
        assert "Interactive REPL input requires a terminal." in result.output
        assert "iac-code mcp --help" in result.output
        assert "Traceback" not in result.output
        assert "/dev/tty" not in result.output

    def test_invalid_provider_env_prints_error_not_traceback(self, monkeypatch):
        from iac_code.cli.main import app

        monkeypatch.setenv("IAC_CODE_PROVIDER", "NotAProvider")
        result = runner_cli.invoke(app, ["tui"])
        assert result.exit_code != 0
        assert "Invalid IAC_CODE_PROVIDER" in result.output

    def test_invalid_permission_mode_exits_before_headless_runner(self):
        from iac_code.cli.main import app

        with patch("iac_code.cli.headless.HeadlessRunner") as mock_runner:
            result = runner_cli.invoke(app, ["-p", "write", "--permission-mode", "nonsense"])

        assert result.exit_code != 0
        assert "Invalid --permission-mode 'nonsense'" in result.output
        mock_runner.assert_not_called()


@pytest.mark.asyncio
async def test_permission_without_response_future_is_ignored_and_writer_finalized():
    buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    events = [
        PermissionRequestEvent(
            tool_name="bash",
            tool_input={"command": "ls"},
            tool_use_id="tu_1",
            response_future=None,
        ),
        MessageEndEvent(stop_reason="end_turn", usage=Usage()),
    ]

    with (
        patch("iac_code.cli.headless.start_background_housekeeping") as housekeeping,
        patch("iac_code.cli.headless.create_writer") as create_writer,
        patch.object(runner, "_create_agent_loop") as mock_create,
    ):
        writer = MagicMock()
        create_writer.return_value = writer
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    housekeeping.assert_called_once()
    writer.finalize.assert_called_once()


@pytest.mark.asyncio
async def test_verbose_progress_writes_tool_events_to_progress_stream():
    stdout = io.StringIO()
    progress = io.StringIO()
    runner = HeadlessRunner(
        model="test-model",
        output_format=OutputFormat.TEXT,
        output_stream=stdout,
        verbose=True,
        progress_stream=progress,
    )

    events = [
        ToolUseStartEvent(tool_use_id="tu_1", name="bash"),
        TextDeltaEvent(text="done"),
        ToolResultEvent(tool_use_id="tu_1", tool_name="bash", result="ok", is_error=False),
        MessageEndEvent(stop_reason="end_turn", usage=Usage()),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    assert stdout.getvalue() == "done\n"
    progress_output = progress.getvalue()
    assert "Tool started: bash" in progress_output
    assert "Tool finished: bash" in progress_output


@pytest.mark.asyncio
async def test_verbose_progress_preserves_json_stdout():
    stdout = io.StringIO()
    progress = io.StringIO()
    runner = HeadlessRunner(
        model="test-model",
        output_format=OutputFormat.JSON,
        output_stream=stdout,
        verbose=True,
        progress_stream=progress,
    )

    events = [
        ToolUseStartEvent(tool_use_id="tu_1", name="bash"),
        TextDeltaEvent(text="done"),
        ToolResultEvent(tool_use_id="tu_1", tool_name="bash", result="ok", is_error=False),
        MessageEndEvent(stop_reason="end_turn", usage=Usage(input_tokens=1, output_tokens=2)),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    parsed = json.loads(stdout.getvalue())
    assert parsed["text"] == "done"
    assert parsed["tool_uses"][0]["name"] == "bash"
    assert "Tool started: bash" in progress.getvalue()
    assert "Tool started: bash" not in stdout.getvalue()


@pytest.mark.asyncio
async def test_verbose_progress_preserves_stream_json_stdout():
    stdout = io.StringIO()
    progress = io.StringIO()
    runner = HeadlessRunner(
        model="test-model",
        output_format=OutputFormat.STREAM_JSON,
        output_stream=stdout,
        verbose=True,
        progress_stream=progress,
    )

    events = [
        ToolUseStartEvent(tool_use_id="tu_1", name="bash"),
        TextDeltaEvent(text="done"),
        ToolResultEvent(tool_use_id="tu_1", tool_name="bash", result="ok", is_error=False),
        MessageEndEvent(stop_reason="end_turn", usage=Usage(input_tokens=1, output_tokens=2)),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    lines = stdout.getvalue().splitlines()
    assert [json.loads(line)["type"] for line in lines] == [
        "tool_use_start",
        "text_delta",
        "tool_result",
        "message_end",
    ]
    assert "Tool started: bash" in progress.getvalue()
    assert "Tool started: bash" not in stdout.getvalue()


@pytest.mark.asyncio
async def test_verbose_progress_marks_failed_tool_results():
    stdout = io.StringIO()
    progress = io.StringIO()
    runner = HeadlessRunner(
        model="test-model",
        output_format=OutputFormat.TEXT,
        output_stream=stdout,
        verbose=True,
        progress_stream=progress,
    )

    events = [
        ToolResultEvent(tool_use_id="tu_1", tool_name="bash", result="boom", is_error=True),
        MessageEndEvent(stop_reason="end_turn", usage=Usage()),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    assert "Tool failed: bash" in progress.getvalue()


@pytest.mark.asyncio
async def test_verbose_false_does_not_write_progress_stream():
    stdout = io.StringIO()
    progress = io.StringIO()
    runner = HeadlessRunner(
        model="test-model",
        output_format=OutputFormat.TEXT,
        output_stream=stdout,
        verbose=False,
        progress_stream=progress,
    )

    events = [
        ToolUseStartEvent(tool_use_id="tu_1", name="bash"),
        ToolResultEvent(tool_use_id="tu_1", tool_name="bash", result="ok", is_error=False),
        MessageEndEvent(stop_reason="end_turn", usage=Usage()),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    assert progress.getvalue() == ""


@pytest.mark.asyncio
async def test_verbose_progress_writes_subagent_and_stack_events():
    stdout = io.StringIO()
    progress = io.StringIO()
    runner = HeadlessRunner(
        model="test-model",
        output_format=OutputFormat.TEXT,
        output_stream=stdout,
        verbose=True,
        progress_stream=progress,
    )

    events = [
        SubAgentToolEvent(parent_tool_use_id="parent", child_tool_name="read_file", child_tool_input={}),
        SubAgentToolEvent(
            parent_tool_use_id="parent",
            child_tool_name="read_file",
            child_tool_input={},
            is_done=True,
        ),
        StackProgressEvent(
            stack_id="sid",
            stack_name="stack",
            status="CREATE_IN_PROGRESS",
            progress_percentage=42.5,
            resources=[],
            elapsed_seconds=3,
        ),
        StackInstancesProgressEvent(
            stack_group_name="group",
            operation_id="op",
            status="RUNNING",
            progress_percentage=67,
            instances=[],
            elapsed_seconds=4,
        ),
        MCPProgressEvent(
            server_name="live",
            tool_name="echo",
            progress=1,
            total=2,
            message="halfway api_key=sk-live-secret /Users/alice/.iac-code/settings.yml",
            tool_use_id="tu_mcp",
        ),
        MessageEndEvent(stop_reason="end_turn", usage=Usage()),
    ]

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = lambda prompt: _fake_stream(*events)
        mock_create.return_value = mock_loop

        exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_OK
    progress_output = progress.getvalue()
    assert "Child tool started: read_file" in progress_output
    assert "Child tool finished: read_file" in progress_output
    assert "Stack stack: CREATE_IN_PROGRESS (42.5%)" in progress_output
    assert "Stack group group: RUNNING (67%)" in progress_output
    assert "MCP live:echo: 1/2: halfway api_key=[REDACTED] [PATH]" in progress_output
    assert "sk-live-secret" not in progress_output
    assert "/Users/alice" not in progress_output


class FakeToolRegistry:
    def __init__(self):
        self.registered = []
        self.default_registered = False

    def register_default_tools(self):
        self.default_registered = True

    def register(self, tool):
        self.registered.append(tool)


class FakeCommandRegistry:
    def __init__(self, existing=None):
        self.existing = existing or {}
        self.registered = []
        self.skill_commands = ["skill-cmd"]

    def get(self, name):
        return self.existing.get(name)

    def register(self, cmd):
        self.registered.append(cmd)
        self.existing[cmd.name] = cmd

    def get_model_invocable_skills(self):
        return self.skill_commands


def _install_headless_fakes(monkeypatch, *, creds=None, skills=None, existing_command=None):
    captured = {}
    fake_registry = FakeToolRegistry()
    fake_command_registry = FakeCommandRegistry(existing=existing_command or {})
    fake_session_dir = Path("/tmp/iac-config")

    class FakeProviderManager:
        def __init__(
            self,
            *,
            model,
            credentials,
            provider_key_override=None,
            base_url_override=None,
            request_policy_override=None,
            effort_override=None,
            ignore_llm_source=False,
        ):
            captured["provider_manager"] = {
                "model": model,
                "credentials": credentials,
                "request_policy_override": request_policy_override,
                "effort_override": effort_override,
                "ignore_llm_source": ignore_llm_source,
            }

    class FakeSessionStorage:
        def __init__(self, projects_dir=None):
            captured["projects_dir"] = projects_dir

        def read_metadata(self, cwd, session_id):
            return None

    class FakeMemoryManager:
        def __init__(self, *, memory_dir):
            captured["memory_dir"] = memory_dir
            captured.setdefault("memory_dirs", []).append(memory_dir)

        def get_prompt_content(self):
            return "memory prompt"

    class FakeProjectMemoryRuntime:
        def __init__(self, cwd):
            captured["project_memory_cwd"] = cwd
            self.memory_manager = FakeMemoryManager(memory_dir=str(fake_session_dir / "projects" / "fake" / "memory"))

        def build_memory_context(self):
            context = SimpleNamespace(instruction_memory_content="memory prompt")
            captured["memory_context"] = context
            return context

    class FakeMemoryRecallService:
        def __init__(self, *, memory_manager, provider_manager):
            self.memory_manager = memory_manager
            self.provider_manager = provider_manager
            captured["memory_recall_service"] = self

    class FakeTaskManager:
        pass

    class FakeNotificationQueue:
        pass

    class FakeReadMemoryTool:
        def __init__(self, manager):
            self.kind = "read_memory"
            self.manager = manager

    class FakeWriteMemoryTool:
        def __init__(self, manager):
            self.kind = "write_memory"
            self.manager = manager

    class FakeTaskListTool:
        def __init__(self, manager):
            self.kind = "task_list"

    class FakeTaskGetTool:
        def __init__(self, manager):
            self.kind = "task_get"

    class FakeTaskStopTool:
        def __init__(self, manager):
            self.kind = "task_stop"

    class FakeAgentTool:
        def __init__(self, **kwargs):
            self.kind = "agent"
            captured["agent_tool_kwargs"] = kwargs

    class FakeSkillTool:
        def __init__(self, **kwargs):
            self.kind = "skill"
            captured["skill_tool_kwargs"] = kwargs

    class FakeAgentLoop:
        def __init__(self, **kwargs):
            captured["agent_loop_kwargs"] = kwargs

    class FakeCloudCredentials:
        pass

    class FakeAliyunServices:
        credential_provider = None

        async def aclose(self):
            return None

    fake_aliyun_services = FakeAliyunServices()
    captured["aliyun_services"] = fake_aliyun_services

    class FakePromptCommand:
        def __init__(self, name="prompt", **kwargs):
            self.name = name
            for key, value in kwargs.items():
                setattr(self, key, value)

    import iac_code.skills.management  # noqa: F401

    monkeypatch.setattr("iac_code.config._load_yaml", lambda path: creds)
    monkeypatch.setattr("iac_code.config.get_credentials_path", lambda: Path("/tmp/creds.yml"))
    monkeypatch.setattr("iac_code.config.get_config_dir", lambda: fake_session_dir)
    monkeypatch.setattr("iac_code.providers.manager.ProviderManager", FakeProviderManager)
    monkeypatch.setattr("iac_code.tools.base.ToolRegistry", lambda: fake_registry)
    monkeypatch.setattr(
        "iac_code.tools.cloud.registry.register_cloud_tools",
        lambda registry, creds, services: captured.setdefault("cloud_tools", []).append((registry, creds, services)),
    )
    monkeypatch.setattr(
        "iac_code.tools.cloud.aliyun.runtime.create_aliyun_runtime_services",
        lambda **kwargs: fake_aliyun_services,
    )
    monkeypatch.setattr("iac_code.services.cloud_credentials.CloudCredentials", FakeCloudCredentials)
    monkeypatch.setattr("iac_code.services.session_storage.SessionStorage", FakeSessionStorage)
    monkeypatch.setattr("iac_code.memory.memory_manager.MemoryManager", FakeMemoryManager)
    monkeypatch.setattr("iac_code.memory.project_memory.ProjectMemoryRuntime", FakeProjectMemoryRuntime)
    monkeypatch.setattr("iac_code.memory.recall.MemoryRecallService", FakeMemoryRecallService)
    monkeypatch.setattr("iac_code.memory.memory_tools.ReadMemoryTool", FakeReadMemoryTool)
    monkeypatch.setattr("iac_code.memory.memory_tools.WriteMemoryTool", FakeWriteMemoryTool)
    monkeypatch.setattr("iac_code.tasks.task_state.TaskManager", FakeTaskManager)
    monkeypatch.setattr("iac_code.tasks.notification_queue.NotificationQueue", FakeNotificationQueue)
    monkeypatch.setattr("iac_code.tasks.task_tools.TaskListTool", FakeTaskListTool)
    monkeypatch.setattr("iac_code.tasks.task_tools.TaskGetTool", FakeTaskGetTool)
    monkeypatch.setattr("iac_code.tasks.task_tools.TaskStopTool", FakeTaskStopTool)
    monkeypatch.setattr("iac_code.agent.agent_tool.AgentTool", FakeAgentTool)
    monkeypatch.setattr("iac_code.skills.skill_tool.SkillTool", FakeSkillTool)
    monkeypatch.setattr("iac_code.agent.agent_loop.AgentLoop", FakeAgentLoop)
    monkeypatch.setattr("iac_code.commands.create_default_registry", lambda: fake_command_registry)
    monkeypatch.setattr("iac_code.commands.registry.PromptCommand", FakePromptCommand)
    monkeypatch.setattr("iac_code.skills.bundled.init_bundled_skills", lambda: captured.setdefault("bundled_init", 0))
    monkeypatch.setattr("iac_code.skills.discovery.discover_all_skills", lambda cwd: skills or [])
    monkeypatch.setattr(
        "iac_code.skills.discovery.skill_to_command",
        lambda skill: SimpleNamespace(name=skill.name),
    )
    monkeypatch.setattr(
        "iac_code.skills.management.skill_to_command",
        lambda skill: SimpleNamespace(name=skill.name),
    )
    monkeypatch.setattr("iac_code.skills.listing.build_skill_listing", lambda skill_commands: "skill listing")
    monkeypatch.setattr(
        "iac_code.agent.system_prompt.build_system_prompt",
        lambda **kwargs: f"prompt:{kwargs.get('cwd')}:{kwargs.get('memory_context')}:{kwargs.get('skill_listing')}",
    )
    monkeypatch.setattr("os.getcwd", lambda: "/worktree")
    monkeypatch.setattr("uuid.uuid4", lambda: SimpleNamespace(__str__=lambda self: "12345678-aaaa"))

    return captured, fake_registry, fake_command_registry


def test_create_agent_loop_builds_expected_dependencies(monkeypatch):
    runner = _make_runner()
    captured, fake_registry, fake_command_registry = _install_headless_fakes(
        monkeypatch,
        creds={
            "anthropic": "ak",
            "openai": "ok",
            "bailian": "bk",
            "openai_compatible": "compat",
        },
        skills=[],
    )

    loop = runner._create_agent_loop()

    assert loop is not None
    assert fake_registry.default_registered is True
    assert runner._output_file in fake_registry.registered
    assert "output_file" in captured["agent_loop_kwargs"]["system_prompt"]
    assert "prefix or suffix" in captured["agent_loop_kwargs"]["system_prompt"]
    pm = captured["provider_manager"]
    assert pm["model"] == "test-model"
    assert pm["credentials"]["anthropic"] == "ak"
    assert pm["credentials"]["openai"] == "ok"
    assert pm["credentials"]["dashscope"] == "bk"
    assert pm["credentials"]["openai_compatible"] == "compat"
    # Session storage is now project-partitioned and constructs its own
    # default projects_dir from get_config_dir(), so we just assert the
    # storage was instantiated rather than checking a specific path.
    assert "projects_dir" in captured
    assert captured["project_memory_cwd"] == "/worktree"
    assert str(Path("/tmp/iac-config/projects/fake/memory")) in captured["memory_dirs"]
    assert str(Path("/tmp/iac-config/memory")) in captured["memory_dirs"]
    assert any(getattr(tool, "kind", "") == "agent" for tool in fake_registry.registered)
    assert any(getattr(tool, "kind", "") == "skill" for tool in fake_registry.registered)
    assert captured["cloud_tools"][0][2] is captured["aliyun_services"]
    assert captured["agent_loop_kwargs"]["max_turns"] == 100
    assert captured["agent_loop_kwargs"]["session_storage"] is not None
    assert captured["agent_loop_kwargs"]["memory_recall_service"] is captured["memory_recall_service"]
    assert fake_command_registry.registered == []


def test_create_agent_loop_passes_headless_thinking_policy(monkeypatch):
    runner = HeadlessRunner(model="test-model", thinking_enabled=False)
    captured, _fake_registry, _fake_command_registry = _install_headless_fakes(
        monkeypatch,
        creds={"openai": "ok"},
        skills=[],
    )

    runner._create_agent_loop()

    policy = captured["provider_manager"]["request_policy_override"]
    assert policy is not None
    assert policy.thinking_enabled is False
    assert policy.effort is None


def test_create_agent_loop_enables_thinking_by_default(monkeypatch):
    runner = HeadlessRunner(model="test-model")
    captured, _fake_registry, _fake_command_registry = _install_headless_fakes(
        monkeypatch,
        creds={"openai": "ok"},
        skills=[],
    )

    runner._create_agent_loop()

    policy = captured["provider_manager"]["request_policy_override"]
    assert policy is not None
    assert policy.thinking_enabled is True


def test_create_agent_loop_handles_credential_load_failure_and_skill_conflict(monkeypatch):
    runner = _make_runner()
    existing_cmd = {"skill-one": object()}
    skill = SkillDefinition(
        name="skill-one",
        description="skill-one description",
        frontmatter=SkillFrontmatter(description="skill-one description"),
        content="",
    )
    captured, fake_registry, fake_command_registry = _install_headless_fakes(
        monkeypatch,
        creds=None,
        skills=[skill],
        existing_command=existing_cmd,
    )
    monkeypatch.setattr("iac_code.config._load_yaml", lambda path: (_ for _ in ()).throw(RuntimeError("boom")))

    with patch("iac_code.cli.headless.logger.warning") as warning:
        runner._create_agent_loop()

    creds = captured["provider_manager"]["credentials"]
    for key in ("anthropic", "openai", "dashscope", "dashscope_token_plan", "deepseek", "openai_compatible"):
        assert creds[key] == ""
    warning.assert_called_once()
    assert fake_command_registry.registered == []
    assert any(getattr(tool, "kind", "") == "skill" for tool in fake_registry.registered)


@pytest.mark.asyncio
async def test_provider_not_configured_prints_friendly_error():
    """ValueError from _ensure_provider prints a friendly message, not a traceback."""
    buf = io.StringIO()
    err_buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    async def _raise_on_stream(prompt):
        raise ProviderNotConfiguredError("Cannot determine provider for model: custom-model. Run /auth to configure.")
        yield  # make it an async generator

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = _raise_on_stream
        mock_create.return_value = mock_loop

        with patch("sys.stderr", err_buf):
            exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_ERROR
    err_output = err_buf.getvalue()
    assert "Cannot determine provider for model: custom-model" in err_output
    assert "IAC_CODE_API_KEY" in err_output
    assert "/auth" in err_output


@pytest.mark.asyncio
async def test_no_api_key_prints_friendly_error():
    """ValueError about missing API key also shows the friendly message."""
    buf = io.StringIO()
    err_buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    async def _raise_on_stream(prompt):
        raise ProviderNotConfiguredError(
            "No API key configured for provider 'anthropic' (model: claude-sonnet-4-6). Run /auth to configure."
        )
        yield  # make it an async generator

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = _raise_on_stream
        mock_create.return_value = mock_loop

        with patch("sys.stderr", err_buf):
            exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_ERROR
    err_output = err_buf.getvalue()
    assert "No API key configured for provider" in err_output
    assert "/auth" in err_output


@pytest.mark.asyncio
async def test_provider_not_configured_preserves_local_stderr_details():
    buf = io.StringIO()
    err_buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    async def _raise_on_stream(prompt):
        raise ProviderNotConfiguredError(
            "Cannot load provider from /Users/alice/.iac-code/settings.yml; Authorization: Bearer sk-headlesssecret123"
        )
        yield  # make it an async generator

    with patch.object(runner, "_create_agent_loop") as mock_create:
        mock_loop = AsyncMock()
        mock_loop.run_streaming = _raise_on_stream
        mock_create.return_value = mock_loop

        with patch("sys.stderr", err_buf):
            exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_ERROR
    err_output = err_buf.getvalue()
    assert "Cannot load provider" in err_output
    assert "sk-headlesssecret123" in err_output
    assert "Authorization: Bearer" in err_output
    assert "/Users/alice" in err_output
    assert "/auth" in err_output


@pytest.mark.asyncio
async def test_provider_not_configured_during_runtime_creation_preserves_local_stderr():
    buf = io.StringIO()
    err_buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    with patch.object(
        runner,
        "_create_agent_loop",
        side_effect=ProviderNotConfiguredError(
            r"Cannot load provider from C:\Users\Alice Smith\.iac-code\settings.yml; "
            "api_key=sk-createagentsecret123"
        ),
    ):
        with patch("sys.stderr", err_buf):
            exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_ERROR
    err_output = err_buf.getvalue()
    assert "Cannot load provider" in err_output
    assert "sk-createagentsecret123" in err_output
    assert r"C:\Users" in err_output
    assert r"Alice Smith\.iac-code" in err_output
    assert "/auth" in err_output


@pytest.mark.asyncio
async def test_unexpected_error_during_runtime_creation_preserves_local_stderr():
    buf = io.StringIO()
    err_buf = io.StringIO()
    runner = _make_runner(OutputFormat.TEXT, buf)

    with patch.object(
        runner,
        "_create_agent_loop",
        side_effect=RuntimeError(
            r"runtime failed from C:\Users\Alice Smith\.iac-code\settings.yml; "
            '{"api_key": "plain-secret"}'
        ),
    ):
        with patch("sys.stderr", err_buf):
            exit_code = await runner.run("test prompt")

    assert exit_code == EXIT_ERROR
    err_output = err_buf.getvalue()
    assert "runtime failed" in err_output
    assert "plain-secret" in err_output
    assert r"C:\Users" in err_output
    assert r"Alice Smith\.iac-code" in err_output
