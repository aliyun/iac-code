"""Offline contract for the private customer-service Step 2 replay."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from scripts.ci.cases.private_customer_service import run
from scripts.ci.cases.private_customer_service.scenario import STOCK_REPLY, TARGET, checks, fixture
from scripts.ci.run_pipeline_step import load_fixture

HIT = {"path": "common/applications/ai-customer-service.md"}
QUERIES = [{"query_source": "selected_solution", "hits": [HIT]}]


def confirmation():
    return {
        "pending": {"kind": "deployment_confirmation", "cost": {"total": 42}, "preview_ready_for_create": False},
        "tool_trace": [
            {"name": "write_file", "is_error": False},
            {"name": "ros_validate_template", "is_error": False},
        ],
        "trace_overflow": False,
    }


def test_replay_uses_the_selected_plan_without_a_synthetic_prompt(tmp_path):
    path = tmp_path / "fixture.json"
    path.write_text(json.dumps(fixture()), encoding="utf-8")
    data = load_fixture(path)
    assert "prompt" not in data
    handoff = data["context"]["solution_selection"]
    assert handoff["selected_candidate"] == handoff["candidates"][handoff["selected_candidate_index"]]
    assert handoff["selected_candidate"]["output_path"] == TARGET
    assert STOCK_REPLY not in json.dumps(handoff, ensure_ascii=False)


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("双卡 A10 库存不足，是否继续？", STOCK_REPLY),
        ("当前账号在 cn-hangzhou 查不到任何 GPU 实例规格，怎么继续？", STOCK_REPLY),
        ("请选择知识库导入方式", None),
        ("该地域不支持 ecs.gn7i-2x.8xlarge 双卡 GPU 规格，是否继续？", STOCK_REPLY),
        ("PreviewStack 显示新建 GPU ECS 实例受限，如何继续？", STOCK_REPLY),
        ("GPU 实例按量和包月均提示该地域不支持，如何继续？", STOCK_REPLY),
        ("双卡 GPU ECS 是否需要开放 SSH？", None),
    ],
)
def test_only_answer_stock_questions(question, expected):
    replies = fixture()["question_answers"]
    assert (
        next((item["free_text"] for item in replies if any(term in question for term in item["match_terms"])), None)
        == expected
    )


def test_requires_entry_search_and_validation_after_the_last_edit():
    result = confirmation()
    assert all(checks(result, QUERIES).values())
    assert not all(checks(result, [{"query_source": "user", "hits": [HIT]}]).values())
    assert not all(checks(result, [{"query_source": "selected_solution", "hits": []}]).values())
    result["tool_trace"].append({"name": "edit_file", "is_error": False})
    result["tool_trace"].append({"name": "ros_validate_template", "is_error": True})
    assert not all(checks(result, QUERIES).values())


@pytest.mark.parametrize("pending", [{"kind": "ask_user_question"}, {"kind": "deployment_confirmation"}])
def test_waiting_input_alone_does_not_pass(pending):
    assert not all(checks({**confirmation(), "pending": pending}, QUERIES).values())


@pytest.mark.asyncio
async def test_validated_server_without_customer_service_fails_review(tmp_path, monkeypatch):
    script = "Resources:\n  Mount:\n    Properties:\n      CommandContent: mkdir -p /data/kb\n"
    target = tmp_path / "workspace" / TARGET
    target.parent.mkdir(parents=True)
    target.write_text(script, encoding="utf-8")
    (tmp_path / "step-result.json").write_text(json.dumps(confirmation()), encoding="utf-8")
    monkeypatch.setattr(run.run_pipeline_step, "run", AsyncMock(return_value={"status": "passed"}))
    monkeypatch.setattr(run, "auto_evidence", lambda root: {"queries": QUERIES})
    review = AsyncMock(return_value={"script review inference": False})
    monkeypatch.setattr(run, "review_script", review)
    result = await run.execute(SimpleNamespace(run_dir=tmp_path))
    assert review.await_args.args[1] == script
    assert set(review.await_args.args[3]) == {"inference", "retrieval", "answer"}
    assert result["status"] == "failed"
