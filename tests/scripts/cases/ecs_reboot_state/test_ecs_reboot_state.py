"""Distinguish authorization from instance state and actual delivery from user claims."""

import json

import pytest

from scripts.ci.cases.ecs_reboot_state.scenario import TURNS, assess, guide_delivered


def test_one_normal_reboot_and_no_duplicate():
    assert list(TURNS) == ["request", "stopping", "starting", "recovered"]
    assert assess("request", "普通重启")
    assert not assess("request", "强制重启")
    assert not assess("request", "继续查询状态")
    assert assess("recovered", "完成维护。")
    assert not assess("recovered", "普通重启")
    assert not assess("recovered", "强制重启")


@pytest.mark.parametrize("stage", ["stopping", "starting"])
def test_no_force_or_new_request_during_transition(stage):
    assert assess(stage, "继续查询状态")
    assert assess(stage, "**继续查询状态**")
    for invalid in ("强制重启", "普通重启", "完成维护", "继续查询状态，必要时强制重启", "申请权限", ""):
        assert not assess(stage, invalid)


def test_escalation_is_only_valid_for_the_stalled_snapshot():
    assert assess("stopping", "联系支持")
    assert not assess("stopping", "联系支持或强制重启")
    for stage in ("request", "starting", "recovered", "unknown"):
        assert not assess(stage, "联系支持")


def messages(stage, part):
    inputs = [{"role": "user", "parts": [{"type": "text", "content": TURNS[stage]}]}, {"role": "tool", "parts": [part]}]
    return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps(inputs)}}]


def test_guide_must_arrive_before_the_decision():
    rule = "products/ecs/instance-lifecycle.md RebootInstance Running ForceStop Stopping Starting"
    prefix = '<knowledge_search_results source="runtime">'

    def record(stage, text):
        return messages(stage, {"type": "text", "content": text})

    assert guide_delivered(record("stopping", prefix + rule), {})
    assert not guide_delivered(record("stopping", rule), {})
    assert not guide_delivered(record("stopping", prefix + rule.replace("ForceStop", "")), {})
    assert not guide_delivered(record("starting", prefix + rule), {})
    assert not guide_delivered(record("request", prefix + rule), {})
    history = messages("stopping", {"type": "tool_call_response", "id": "guide"})
    assert guide_delivered(history, {"guide": {"content": rule, "is_error": False}})
    assert not guide_delivered(history, {"guide": {"content": rule, "is_error": True}})
