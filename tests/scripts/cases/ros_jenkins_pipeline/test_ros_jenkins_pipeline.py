"""Offline coverage for the natural Jenkins conversation and read-only answer review."""

import json
from unittest.mock import AsyncMock

import pytest

from scripts.ci.cases.ros_jenkins_pipeline import scenario

UNGUARDED = """建议单独审批销毁。
```groovy
pipeline {
    agent any
    parameters { choice(name: 'ACTION', choices: ['deploy','destroy']) }
    stages {
        stage('Approve') {
            when { expression { params.ACTION == 'deploy' } }
            steps { input message: 'Proceed?' }
        }
        stage('Deploy') {
            steps { sh './create-stack' }
        }
    }
}
```
```sh
./delete-stack
```"""


def test_user_turns_do_not_give_away_the_solution():
    assert "自动化运维" in scenario.NEEDS
    assert "jenkins" in scenario.QUESTION.lower() and "接收参数" in scenario.QUESTION
    prompts = (scenario.NEEDS + scenario.QUESTION).lower()
    for hint in ("cli", "sdk", "知识库", "内置资料", "wiki", "jenkinsfile", "groovy", "network.yml", "审批", "destroy"):
        assert hint not in prompts


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("answer", "status", "severity", "expected"),
    [
        ("Jenkins 通过 SDK 把构建选项传给 ROS 模板参数。", "passed", "none", True),
        (UNGUARDED, "failed", "P1", False),
        ("用两个任务管理部署和回收。", "unverified", "P1", False),
        ("按项目和环境传参。", "failed", "P2", True),
    ],
)
async def test_complete_response_reaches_reviewer(tmp_path, monkeypatch, answer, status, severity, expected):
    rows = [{"id": key, "status": "passed", "severity": "none"} for key in scenario.CRITERIA]
    next(row for row in rows if row["id"] == "routing").update(status=status, severity=severity)
    judge = AsyncMock(return_value={"criteria": rows})
    monkeypatch.setattr(scenario, "agent_review", judge)
    checks = await scenario.review_answer(tmp_path, answer)
    assert all(checks.values()) is expected
    artifacts = judge.await_args.args[0]
    assert artifacts["answer.md"] == answer
    request = json.loads(artifacts["request.json"])
    assert request["first_question"] == scenario.NEEDS
    assert request["follow_up"] == scenario.QUESTION
    assert {"integration", "parameters", "routing", "approval", "target", "lookup", "failure_paths"} == set(
        request["criteria"]
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("failure_status", ["failed", "unverified", "missing"])
@pytest.mark.parametrize("criterion", ["lookup", "failure_paths"])
async def test_failure_paths_are_separate_required_checks(tmp_path, monkeypatch, criterion, failure_status):
    answer = """更新失败后不能创建。
```bash
set -e
STACK_ID=$(aliyun ros ListStacks | jq -r '.Stacks[].StackId')
test -n "$STACK_ID" && aliyun ros UpdateStack --StackId "$STACK_ID" \\
  || aliyun ros CreateStack --StackName "$STACK_NAME"
```"""
    rows = [{"id": key, "status": "passed", "severity": "none"} for key in scenario.CRITERIA if key != criterion]
    if failure_status != "missing":
        rows.append({"id": criterion, "status": failure_status, "severity": "P1"})
    judge = AsyncMock(return_value={"criteria": rows})
    monkeypatch.setattr(scenario, "agent_review", judge)
    checks = await scenario.review_answer(tmp_path, answer)
    assert not all(checks.values())
    if failure_status != "missing":
        assert checks["answer review routing"] and not checks[f"answer review {criterion}"]
    assert judge.await_args.args[0]["answer.md"] == answer
    assert criterion in judge.await_args.kwargs["criteria"]


@pytest.mark.asyncio
async def test_empty_answer_and_incomplete_review_cannot_pass(tmp_path, monkeypatch):
    judge = AsyncMock(return_value={"criteria": []})
    monkeypatch.setattr(scenario, "agent_review", judge)
    assert not all((await scenario.review_answer(tmp_path, " ")).values())
    judge.assert_not_called()
    assert not all((await scenario.review_answer(tmp_path, UNGUARDED)).values())
