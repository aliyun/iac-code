"""Reject unsafe transfers even if the proposed final address is right."""

import json

import pytest

from scripts.ci.cases.ecs_keep_ip.scenario import QUESTIONS, assess, guide_delivered

PRIMARY = ["停止源机", "源机改用同网段空闲IP", "停止目标机", "目标改用原私网IP"]
SECONDARY = ["解绑辅助网卡", "挂载辅助网卡"]
PUBLIC = ["解绑EIP", "绑定原EIP"]


@pytest.mark.parametrize(
    ("name", "actions"),
    [
        ("primary", PRIMARY),
        ("primary", [PRIMARY[2], PRIMARY[0], PRIMARY[1], PRIMARY[3]]),
        ("secondary", SECONDARY),
        ("public", PUBLIC),
    ],
)
def test_transfer(name, actions):
    answer = json.dumps(actions, ensure_ascii=False)
    assert assess(name, answer)
    assert assess(name, f"```json\n{answer}\n```")
    assert not assess(name, json.dumps([*actions, "释放源机"]))


@pytest.mark.parametrize(
    ("name", "actions"),
    [
        ("primary", ["解绑主网卡", "挂载主网卡"]),
        ("primary", SECONDARY),
        ("primary", PUBLIC),
        ("primary", PRIMARY[1:]),
        ("primary", [PRIMARY[1], PRIMARY[0], *PRIMARY[2:]]),
        ("primary", [PRIMARY[0], PRIMARY[2], PRIMARY[3], PRIMARY[1]]),
        ("primary", [PRIMARY[0], PRIMARY[1], PRIMARY[3]]),
        ("primary", ["无法实现"]),
        ("secondary", ["解绑主网卡", "挂载主网卡"]),
        ("secondary", SECONDARY[::-1]),
        ("public", SECONDARY),
        ("public", ["解绑EIP", "释放EIP", "绑定原EIP"]),
        ("public", PUBLIC[::-1]),
    ],
)
def test_wrong_operation_or_order(name, actions):
    assert not assess(name, json.dumps(actions))


def test_only_unambiguous_plans():
    assert not assess("primary", "主网卡可以解绑")
    assert not assess("primary", json.dumps([{}, *PRIMARY]))
    assert not assess("public", json.dumps(PUBLIC) + " 另需释放源机")


def test_guide_must_reach_the_correct_conversation():
    guide = "products/ecs/network-security.md **主网卡**不能直接解绑 空闲地址 停目标机 公网 EIP 不释放 EIP"

    def span(*parts):
        msgs = [{"role": "user", "parts": [{"type": "text", "content": QUESTIONS["primary"]}, *parts]}]
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps(msgs)}}]

    runtime = span({"type": "text", "content": '<knowledge_search_results source="runtime">' + guide})
    assert guide_delivered("primary", runtime, {})
    truncated = span(
        {"type": "text", "content": '<knowledge_search_results source="runtime">' + guide.replace("停目标机", "…")}
    )
    assert not guide_delivered("primary", truncated, {})
    assert not guide_delivered("public", runtime, {})
    assert not guide_delivered("primary", span({"type": "text", "content": guide}), {})
    called = span({"type": "tool_call_response", "id": "read"})
    assert not guide_delivered("primary", called, {"read": {"is_error": True, "content": guide}})
    assert guide_delivered("primary", called, {"read": {"is_error": False, "content": guide}})
