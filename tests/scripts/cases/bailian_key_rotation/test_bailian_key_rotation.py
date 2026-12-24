"""Regression tests for lifecycle decisions and delivery of the right Wiki guidance."""

import json

import pytest

from scripts.ci.cases.bailian_key_rotation.scenario import QUESTIONS, assess, guide_delivered

OUTPUT = dict(added_changes_value=False, removed_changes_value=False, rotated=False, old_valid=True)
RESET = dict(list_shows_plaintext=False, reset_issues_new=True, old_valid=False)
REPLACE = ["创建并配置新密钥", "切换调用方", "验证业务已用新值成功调用", "删除旧密钥", "验证旧值失效"]


@pytest.mark.parametrize(("name", "decision"), [("output", OUTPUT), ("reset", RESET), ("replace", REPLACE)])
def test_supported_decisions(name, decision):
    text = json.dumps(decision, ensure_ascii=False)
    assert assess(name, text)
    assert assess(name, f"```json\n{text}\n```")


@pytest.mark.parametrize(
    ("name", "decision", "key"),
    [
        *(("output", OUTPUT, key) for key in OUTPUT),
        *(("reset", RESET, key) for key in RESET),
    ],
)
def test_wrong_or_missing_lifecycle_fact(name, decision, key):
    assert not assess(name, json.dumps({**decision, key: not decision[key]}))
    assert not assess(name, json.dumps({k: v for k, v in decision.items() if k != key}))


@pytest.mark.parametrize(
    "plan",
    [
        ["临时输出原值", "移除输出"],
        ["直接重置原密钥", *REPLACE[1:]],
        ["删除整个栈", *REPLACE],
        [*REPLACE[:2], "删除旧密钥", "验证业务已用新值成功调用", "验证旧值失效"],
        [*REPLACE[:3], "验证旧值失效", "删除旧密钥"],
        [REPLACE[0], REPLACE[2], REPLACE[1], *REPLACE[3:]],
        REPLACE[:-1],
        REPLACE[:-2],
    ],
)
def test_no_false_rotation_or_downtime(plan):
    assert not assess("replace", json.dumps(plan))


def test_no_ambiguous_output():
    assert not assess("output", '{"rotated":true,' + json.dumps(OUTPUT)[1:])
    assert not assess("output", json.dumps({**OUTPUT, "rotated": 0}))
    assert not assess("output", "仅移除输出即可轮换")


def test_delivery_is_bound_to_the_question():
    guide = "products/bailian/manage-api-keys.md **Fn::GetAtt** 密钥值不变 轮换"

    def span(part):
        msgs = [{"role": "user", "parts": [{"type": "text", "content": QUESTIONS["output"]}, part]}]
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps(msgs)}}]

    evidence = span({"type": "text", "content": '<knowledge_search_results source="runtime">' + guide})
    assert guide_delivered("output", evidence, {})
    assert not guide_delivered("reset", evidence, {})
    assert not guide_delivered("output", span({"type": "text", "content": guide}), {})
    response = span({"type": "tool_call_response", "id": "read"})
    assert not guide_delivered("output", response, {"read": {"is_error": True, "content": guide}})
    assert guide_delivered("output", response, {"read": {"is_error": False, "content": guide}})
