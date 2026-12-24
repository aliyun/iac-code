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
