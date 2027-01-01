"""Single-step CI exercises the production engine; only the model/cloud tool is fake."""

import json
from argparse import Namespace

import pytest
import yaml

from iac_code.pipeline.engine.pipeline_runner import PipelineRunner
from iac_code.services.session_storage import SessionStorage
from iac_code.tools.base import Tool, ToolRegistry, ToolResult
from iac_code.types.permissions import PermissionMode, ToolPermissionContext
from iac_code.types.stream_events import (
    MessageEndEvent,
    MessageStartEvent,
    ToolUseEndEvent,
    ToolUseStartEvent,
    Usage,
)
from scripts.ci import run_e2e, run_pipeline_step


class ScriptedProvider:
    def __init__(self, action, arguments):
        self.action, self.arguments = action, arguments
        self.requests = []

    def get_model_name(self):
        return "offline"

    async def stream(self, messages, system, tools=None):
        self.requests.append({"messages": messages, "system": system, "tools": tools})
        assert len(self.requests) == 1, "Another step or model turn unexpectedly ran"
        yield MessageStartEvent(message_id="offline-message")
        yield ToolUseStartEvent(tool_use_id="call-1", name=self.action)
        yield ToolUseEndEvent(tool_use_id="call-1", name=self.action, input=self.arguments)
        yield MessageEndEvent(stop_reason="tool_use", usage=Usage(input_tokens=13, output_tokens=7))


class WriteProbe(Tool):
    name = "write_probe"
    description = "A fake cloud write that must never execute."
    input_schema = {"type": "object", "properties": {}}

    async def execute(self, *, tool_input, context):
        pytest.fail("Permission request was auto-approved")
        return ToolResult.success("unreachable")


def build_flow(tmp_path, monkeypatch, *, auto_advance=True, action="complete_step", arguments=None):
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("IAC_CODE_CONFIG_BACKUP_DIR", str(tmp_path / "backups"))
    monkeypatch.setenv("IAC_CODE_TELEMETRY_LOCAL_ONLY", "1")
    pipeline = tmp_path / "pipeline"
    pipeline.mkdir()
    for name in ("first", "target", "last"):
        (pipeline / f"{name}.md").write_text(
            "TARGET received {previous.marker}" if name == "target" else name,
            encoding="utf-8",
        )
    spec = {
        "name": "offline-single-step",
        "max_rollbacks": 3,
        "context_dependencies": {"previous": [], "answer": ["previous"], "final": ["answer"]},
        "steps": [
            {"id": "first", "conclusion_field": "previous", "forward": "target", "prompt": "first.md"},
            {
                "id": "target",
                "conclusion_field": "answer",
                "forward": "last",
                "prompt": "target.md",
                "auto_advance": auto_advance,
                "inject_tools": ["ask_user_question"],
                "context_fields": ["previous"],
            },
            {"id": "last", "conclusion_field": "final", "forward": None, "prompt": "last.md"},
        ],
    }
    (pipeline / "pipeline.yaml").write_text(yaml.safe_dump(spec), encoding="utf-8")
    provider = ScriptedProvider(action, arguments or {"conclusion": {"result": "ready"}})
    registry = ToolRegistry()
    registry.register(WriteProbe())
    permission = ToolPermissionContext(
        mode=PermissionMode.DEFAULT,
        cwd=str(tmp_path),
        ask_rules={"cli_arg": ["write_probe"]},
    )
    flow = PipelineRunner(
        pipeline_dir=pipeline,
        provider_manager=provider,
        base_tool_registry=registry,
        session_storage=SessionStorage(tmp_path / "sessions"),
        session_id="offline-step-e2e",
        cwd=str(tmp_path),
        surface="a2a",
        permission_context_getter=lambda: permission,
    )
    return flow, provider


@pytest.mark.asyncio
@pytest.mark.parametrize("prompt", [None, "Implement the selected plan"])
@pytest.mark.parametrize("auto_advance,expected", [(True, "completed"), (False, "waiting_input")])
async def test_target_uses_upstream_context_without_running_neighbors(
    tmp_path, monkeypatch, auto_advance, expected, prompt
):
    flow, provider = build_flow(tmp_path, monkeypatch, auto_advance=auto_advance)
    run_pipeline_step.seed_step(flow, "target", {"previous": {"marker": "selected-cdn-and-oss"}})
    result = await run_pipeline_step.execute_one_step(flow, "target", prompt)
    assert result["outcome"] == expected
    assert result["started_steps"] == ["target"]
    assert result["context"]["answer"] == {"result": "ready"}
    assert "final" not in result["context"]
    assert "selected-cdn-and-oss" in provider.requests[0]["system"]
    assert result["input_tokens"] == 13 and result["output_tokens"] == 7


@pytest.mark.asyncio
async def test_user_followup_resumes_the_same_step_without_advancing(tmp_path, monkeypatch):
    flow, provider = build_flow(
        tmp_path,
        monkeypatch,
        auto_advance=False,
        arguments={"conclusion": {"status": "awaiting_confirmation"}},
    )
    next(step for step in flow._loaded.steps if step.step_id == "target").ui_mode = "deployment_confirmation"
    run_pipeline_step.seed_step(flow, "target", {"previous": {"marker": "selected"}})
    await run_pipeline_step.execute_one_step(flow, "target", "Implement")
    provider.requests.clear()
    result = await run_pipeline_step.execute_one_step(flow, "target", "Use a directory mount", resume=True)
    assert result["outcome"] == "waiting_input" and result["started_steps"] == []
    assert "final" not in result["context"] and flow.state_machine.current_step.step_id == "target"
    assert "Use a directory mount" in str(provider.requests[0]["messages"])


@pytest.mark.asyncio
async def test_rollback_uses_real_engine_but_does_not_run_rollback_target(tmp_path, monkeypatch):
    flow, provider = build_flow(
        tmp_path,
        monkeypatch,
        arguments={
            "conclusion": {"status": "reselect_requested"},
            "rollback_request": {"target_step": "first", "reason": "Cannot preserve the selected connections"},
        },
    )
    run_pipeline_step.seed_step(flow, "target", {"previous": {"marker": "selected"}})
    result = await run_pipeline_step.execute_one_step(flow, "target", "Implement")
    assert result["outcome"] == "rollback"
    assert result["started_steps"] == ["target"]
    assert flow.state_machine.current_step.step_id == "first"
    assert len(provider.requests) == 1


@pytest.mark.asyncio
async def test_clarification_is_persisted_without_answering_or_advancing(tmp_path, monkeypatch):
    flow, provider = build_flow(
        tmp_path,
        monkeypatch,
        action="ask_user_question",
        arguments={
            "question": "Which domain should CDN use?",
            "options": [{"id": "supply", "label": "Supply a domain"}],
        },
    )
    run_pipeline_step.seed_step(flow, "target", {"previous": {"marker": "selected"}})
    result = await run_pipeline_step.execute_one_step(flow, "target", "Implement")
    assert result["outcome"] == "waiting_input"
    assert result["pending"]["question"] == "Which domain should CDN use?"
    assert "answer" not in result["context"]
    assert len(provider.requests) == 1
    assert any(
        "Which domain should CDN use?" in path.read_text(encoding="utf-8") for path in tmp_path.rglob("meta.yaml")
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("ask_twice", [False, True])
async def test_fixture_reply_uses_the_real_question_result_and_is_consumed_once(tmp_path, monkeypatch, ask_twice):
    flow, provider = build_flow(tmp_path, monkeypatch, auto_advance=False)
    calls = []

    async def stream(messages, system, tools=None):
        calls.append(messages)
        assert len(calls) <= 2, "A different step or another unplanned reply was executed"
        if len(calls) == 2:
            results = [
                block
                for message in messages
                for block in message.content
                if getattr(block, "type", None) == "tool_result" and getattr(block, "tool_use_id", None) == "domain-1"
            ]
            assert len(results) == 1
            assert not results[0].is_error
            assert json.loads(results[0].content)["free_text"] == "cdn-ci.example.com"
        name = "ask_user_question" if len(calls) == 1 or ask_twice else "complete_step"
        arguments = (
            {
                "question": "Which domain should CDN use?",
                "options": [{"id": "supply", "label": "Supply a domain"}],
                "allow_free_text": True,
            }
            if name == "ask_user_question"
            else {"conclusion": {"domain": "cdn-ci.example.com"}}
        )
        call_id = f"domain-{len(calls)}"
        yield MessageStartEvent(message_id=call_id)
        yield ToolUseStartEvent(tool_use_id=call_id, name=name)
        yield ToolUseEndEvent(tool_use_id=call_id, name=name, input=arguments)
        yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

    monkeypatch.setattr(provider, "stream", stream)
    run_pipeline_step.seed_step(flow, "target", {"previous": {"marker": "selected"}})
    result = await run_pipeline_step.execute_one_step(
        flow,
        "target",
        "Implement",
        question_answers=[
            {
                "match_terms": ["domain"],
                "free_text": "cdn-ci.example.com",
            }
        ],
    )
    assert len(calls) == 2 and result["started_steps"] == ["target"]
    assert len(result["answered_questions"]) == 1
    assert "final" not in result["context"]
    if ask_twice:
        assert result["pending"]["kind"] == "ask_user_question"
        assert "answer" not in result["context"]
    else:
        assert result["context"]["answer"] == {"domain": "cdn-ci.example.com"}
        assert flow.pending_ask_user_question() is None


@pytest.mark.asyncio
async def test_fixture_reply_does_not_answer_an_unrelated_question(tmp_path, monkeypatch):
    flow, provider = build_flow(
        tmp_path,
        monkeypatch,
        action="ask_user_question",
        arguments={
            "question": "Which operating system?",
            "options": [{"id": "linux", "label": "Linux"}],
        },
    )
    run_pipeline_step.seed_step(flow, "target", {"previous": {"marker": "selected"}})
    result = await run_pipeline_step.execute_one_step(
        flow,
        "target",
        "Implement",
        question_answers=[
            {
                "match_terms": ["domain"],
                "free_text": "cdn-ci.example.com",
            }
        ],
    )
    assert len(provider.requests) == 1 and result["answered_questions"] == []
    assert result["pending"]["kind"] == "ask_user_question"


@pytest.mark.parametrize(
    "answers",
    [
        None,
        [{}],
        [{"match_terms": "domain", "free_text": "example"}],
        [{"match_terms": ["domain"], "free_text": ""}],
        [{}] * 11,
    ],
)
def test_fixture_rejects_invalid_or_unbounded_question_replies(tmp_path, answers):
    path = tmp_path / "input.json"
    path.write_text(json.dumps({"question_answers": answers}), encoding="utf-8")
    with pytest.raises(ValueError, match="replies|question_answers"):
        run_pipeline_step.load_fixture(path)


@pytest.mark.asyncio
async def test_cloud_write_waits_for_permission_and_is_never_executed(tmp_path, monkeypatch):
    flow, _ = build_flow(tmp_path, monkeypatch, action="write_probe", arguments={"probe": True})
    run_pipeline_step.seed_step(flow, "target", {"previous": {"marker": "selected"}})
    result = await run_pipeline_step.execute_one_step(flow, "target", "Implement")
    assert result["outcome"] == "permission_required"
    assert result["started_steps"] == ["target"]
    assert "answer" not in result["context"]


def test_seed_validates_upstream_and_orders_conclusions_by_dependencies(tmp_path, monkeypatch):
    flow, provider = build_flow(tmp_path, monkeypatch)
    for step, context in (("missing", {}), ("target", {}), ("target", {"unknown": {}})):
        with pytest.raises(ValueError):
            run_pipeline_step.seed_step(flow, step, context)
    run_pipeline_step.seed_step(
        flow,
        "target",
        {
            "answer": {"old": True},
            "previous": {"marker": "selected"},
        },
    )
    assert not flow.context.to_snapshot()["answer"]["stale"]
    assert not provider.requests


@pytest.mark.parametrize("name", ["../outside", "/outside", "C:/outside", "a\\outside", "."])
def test_fixture_rejects_paths_outside_workspace(tmp_path, name):
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps({"files": {name: "contents"}}), encoding="utf-8")
    with pytest.raises(ValueError, match="relative workspace"):
        run_pipeline_step.load_fixture(path)


def test_permissions_do_not_inherit_auto_approve_cloud_write(tmp_path):
    settings = tmp_path / "settings.yml"
    settings.write_text("permissions:\n  mode: bypassPermissions\n  allow: ['*']\nuserID: e2e\n", encoding="utf-8")
    run_pipeline_step.configure_permissions(tmp_path)
    value = yaml.safe_load(settings.read_text(encoding="utf-8"))
    assert value["permissions"]["mode"] == "default"
    assert "*" not in value["permissions"]["allow"]
    assert "bash" in value["permissions"]["deny"]
    assert value["userID"] == "e2e"


def test_dispatcher_selects_one_step_and_passes_fixture_options(tmp_path):
    fixture = tmp_path / "context.json"
    fixture.write_text('{"context":{}}', encoding="utf-8")
    args = run_e2e.parse_args(
        [
            "--pipeline",
            "selling_solution_first",
            "--step",
            "materialize_selected_candidate",
            "--context-file",
            str(fixture),
            "--step-prompt",
            "Check the chosen plan",
            "--expect-outcome",
            "waiting_input",
            "--step-timeout",
            "120",
            "--list",
        ]
    )
    cases = run_e2e.select_cases(args)
    assert len(cases) == 1
    case = cases[0]
    assert case.live_runner == "pipeline_step" and case.suite == "live" and not case.cloud_write
    assert case.timeout == 150
    assert "--context-file" in case.args and str(fixture) in case.args
    assert "--prompt" in case.args and "Check the chosen plan" in case.args


@pytest.mark.parametrize(
    "options",
    [
        ["--pipeline", "selling_solution_first"],
        ["--context-file", "fixture.json"],
        ["--step-surface", "web"],
        ["--step-timeout", "120"],
        ["--pipeline", "../outside", "--step", "x"],
        ["--pipeline", "selling_solution_first", "--step", "unknown"],
        ["--pipeline", "selling_solution_first", "--step", "materialize_selected_candidate", "--allow-cloud-write"],
    ],
)
def test_dispatcher_rejects_invalid_or_mixed_step_selection(options):
    with pytest.raises(SystemExit) as error:
        run_e2e.parse_args([*options, "--list"])
    assert error.value.code == 2


def test_public_report_does_not_export_step_context():
    summary = run_e2e._public_live_summary(
        {
            "scenario": "pipeline-step",
            "status": "passed",
            "context": {"private": "selected-candidate"},
            "pending": {"question": "private-domain"},
            "outcome": "waiting_input",
        }
    )
    assert "private" not in json.dumps(summary)
    assert summary["outcome"] == "waiting_input"


def test_execution_error_details_stay_in_private_artifact(tmp_path, monkeypatch, capsys):
    async def fail(_args):
        raise ValueError("private-customer-domain")

    monkeypatch.setattr(run_pipeline_step, "run", fail)
    assert (
        run_pipeline_step.main(
            [
                "--pipeline",
                "selling_solution_first",
                "--step",
                "materialize_selected_candidate",
                "--run-dir",
                str(tmp_path),
                "--allow-real-cloud",
            ]
        )
        == 1
    )
    assert "private-customer-domain" in (tmp_path / "error.txt").read_text(encoding="utf-8")
    assert "private-customer-domain" not in capsys.readouterr().out
    assert "private-customer-domain" not in (tmp_path / "summary.json").read_text(encoding="utf-8")


def test_step_rerun_command_keeps_selection_without_exporting_fixture_or_prompt(tmp_path):
    fixture = tmp_path / "customer-step-context.json"
    fixture.write_text('{"context": {}}', encoding="utf-8")
    args = run_e2e.parse_args(
        [
            "--pipeline",
            "selling_solution_first",
            "--step",
            "materialize_selected_candidate",
            "--context-file",
            str(fixture),
            "--step-prompt",
            "customer-private-data",
            "--expect-outcome",
            "rollback",
            "--list",
        ]
    )
    rerun = run_e2e._rerun_configuration(run_e2e.select_cases(args)[0], None)
    command = rerun["localCommand"]
    assert "--pipeline selling_solution_first" in command
    assert "--step materialize_selected_candidate" in command
    assert "--case " not in command and "--suite " not in command
    assert "customer-private-data" not in command
    assert fixture.name not in command
    assert "/path/to/private-step-fixture.json" in command
    assert "--expect-outcome rollback" in command


@pytest.mark.asyncio
async def test_full_runtime_can_write_template_and_finish_target_with_isolated_settings(tmp_path, monkeypatch):
    from iac_code.providers.manager import ProviderManager

    build_flow(tmp_path, monkeypatch)
    config = tmp_path / "config"
    config.mkdir(exist_ok=True)
    (config / "settings.yml").write_text(
        "activeProvider: openai\nproviders:\n  openai:\n    model: offline-model\n",
        encoding="utf-8",
    )
    (config / ".credentials.yml").write_text("openai: offline-placeholder\n", encoding="utf-8")
    fixture = tmp_path / "input.json"
    fixture.write_text(json.dumps({"context": {"previous": {"marker": "from-fixture"}}}), encoding="utf-8")
    calls = []

    async def stream(_manager, messages, system, tools=None, **kwargs):
        assert "from-fixture" in system
        calls.append(messages)
        assert len(calls) <= 2, "Runner executed beyond the requested step"
        action, arguments = (
            ("write_file", {"file_path": "templates/target.yml", "content": "Resources: {}\n"})
            if len(calls) == 1
            else ("complete_step", {"conclusion": {"result": "ready"}})
        )
        call_id = f"runtime-{len(calls)}"
        yield MessageStartEvent(message_id=call_id)
        yield ToolUseStartEvent(tool_use_id=call_id, name=action)
        yield ToolUseEndEvent(tool_use_id=call_id, name=action, input=arguments)
        yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

    monkeypatch.setattr(ProviderManager, "stream", stream)
    monkeypatch.setattr(run_pipeline_step, "pipeline_directory", lambda _: tmp_path / "pipeline")
    summary = await run_pipeline_step.run(
        Namespace(
            pipeline="offline",
            step="target",
            context_file=fixture,
            prompt="Implement",
            run_dir=tmp_path.resolve(),
            provider=None,
            model=None,
            surface="a2a",
            expect_outcome="completed",
        )
    )
    assert summary["status"] == "passed" and len(calls) == 2
    assert (tmp_path / "workspace/templates/target.yml").read_text(encoding="utf-8") == "Resources: {}\n"
    result = json.loads((tmp_path / "step-result.json").read_text(encoding="utf-8"))
    assert result["started_steps"] == ["target"] and result["context"]["answer"] == {"result": "ready"}
