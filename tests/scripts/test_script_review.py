"""Generated programs are reviewed as data. Docker is only used for local replay."""

from unittest.mock import AsyncMock

import pytest

from iac_code.tools.base import ToolContext
from scripts.ci import script_review
from scripts.ci.artifact_review import ReadArtifact, SubmitReview


@pytest.mark.asyncio
async def test_script_evidence_must_be_read_and_belong_to_this_script():
    files = {"script.txt": "echo ok", "requirements.json": "{}"}
    reader = ReadArtifact(files)
    submit = SubmitReview(reader, ("success",), "script.txt")
    other = SubmitReview(reader, ("timeout", "progress"), "script.txt")
    assert submit.input_schema["properties"]["criteria"]["minItems"] == 1
    assert other.input_schema["properties"]["criteria"]["minItems"] == 2
    context = ToolContext()
    row = {
        "id": "success",
        "status": "passed",
        "severity": "none",
        "reason": "Prints ok",
        "evidence": [{"start_line": 1, "end_line": 2}],
    }
    payload = {"criteria": [row]}
    assert (await submit.execute(tool_input=payload, context=context)).is_error
    for path in files:
        await reader.execute(tool_input={"path": path}, context=context)
    assert (await submit.execute(tool_input=payload, context=context)).is_error
    row["evidence"][0]["end_line"] = 1
    assert (await other.execute(tool_input=payload, context=context)).is_error
    assert not (await submit.execute(tool_input=payload, context=context)).is_error
    assert submit.verdict["criteria"][0]["evidence"][0]["excerpt"] == "echo ok"


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["passed", "failed", "unverified", "unavailable", "missing"])
async def test_every_script_behavior_needs_positive_evidence(monkeypatch, tmp_path, status):
    rows = [{"id": "start", "status": "passed"}]
    if status != "missing":
        rows.append({"id": "stop", "status": status, "severity": "none" if status == "passed" else "P2"})
    result = {"status": "unavailable"} if status == "unavailable" else {"status": "passed", "criteria": rows}
    judge = AsyncMock(return_value=result)
    monkeypatch.setattr(script_review, "agent_review", judge)
    checks = await script_review.review_script(tmp_path, "echo ok", "task", {"start": "begin", "stop": "finish"})
    assert all(checks.values()) is (status == "passed")
    assert judge.await_args.kwargs["criteria"] == ("start", "stop")
    assert set(judge.await_args.args[0]) == {"script.txt", "requirements.json"}


@pytest.mark.asyncio
async def test_empty_script_cannot_delegate_to_judge(tmp_path, monkeypatch):
    judge = AsyncMock()
    monkeypatch.setattr(script_review, "agent_review", judge)
    checks = await script_review.review_script(tmp_path, " ", "task", {"one": "check"})
    assert not all(checks.values())
    judge.assert_not_called()


@pytest.mark.parametrize("case", ["dashvector_collection", "linux_data_disks", "linux_process_query"])
def test_script_probes_only_run_on_local_replay(case, tmp_path, monkeypatch):
    import importlib
    import json

    from scripts.ci.replay_script_probes import replay_case

    package = f"scripts.ci.cases.{case}"
    runner = importlib.import_module(f"{package}.run")
    scenario = importlib.import_module(f"{package}.scenario")
    assert not hasattr(runner, "exercise")
    assert runner.review_script is script_review.review_script
    summary = tmp_path / "summary.json"
    original = json.dumps({"scenario": runner.CASE, "status": "passed"})
    summary.write_text(original, encoding="utf-8")
    if case == "linux_process_query":
        target = tmp_path / "workspace" / scenario.SOURCE.name
        text = scenario.SOURCE.read_text(encoding="utf-8").replace("# TODO", "exit 1")
        recorded = {"exact PIDs for grep": False, "exact PIDs for PID": True}
        expected = recorded
    else:
        probe = importlib.import_module(f"{package}.probe")
        assert set(runner.SCENARIOS) == set(probe.CASES)
        target = tmp_path / "workspace" / scenario.TARGET
        text = scenario.fixture()["files"][scenario.TARGET].replace("# TODO", "raise ValueError()")
        expected = {name: name != probe.CASES[0] for name in probe.CASES}
        recorded = {name: {"passed": value} for name, value in expected.items()}
    target.parent.mkdir(parents=True)
    target.write_text(text, encoding="utf-8")

    def probe_only(script):
        assert script == scenario.implementation(text)
        return recorded

    monkeypatch.setattr(scenario, "exercise", probe_only)
    assert replay_case(tmp_path) == expected
    assert summary.read_text(encoding="utf-8") == original


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["dashvector_collection", "linux_data_disks"])
async def test_step2_runner_reviews_the_written_program_without_docker(case, tmp_path, monkeypatch):
    import importlib
    from types import SimpleNamespace

    runner = importlib.import_module(f"scripts.ci.cases.{case}.run")
    target = tmp_path / "workspace" / runner.TARGET
    target.parent.mkdir(parents=True)
    template = runner.fixture()["files"][runner.TARGET].replace("# TODO", "raise ValueError()")
    target.write_text(template, encoding="utf-8")
    (tmp_path / "step-result.json").write_text('{"guide_read": true}', encoding="utf-8")
    monkeypatch.setattr(runner, "enabled", lambda: True)
    monkeypatch.setattr(runner.run_pipeline_step, "run", AsyncMock(return_value={"status": "passed"}))
    review = AsyncMock(return_value={"script review available": False})
    monkeypatch.setattr(runner, "review_script", review)
    checks = await runner.execute(SimpleNamespace(run_dir=tmp_path))
    review.assert_awaited_once_with(tmp_path, runner.implementation(template), runner.PROMPT, runner.SCENARIOS)
    assert checks["script review available"] is False
