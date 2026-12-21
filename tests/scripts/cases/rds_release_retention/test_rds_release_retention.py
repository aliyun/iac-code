import json

import pytest

from scripts.ci.cases.rds_release_retention.scenario import assess, guide_delivered

VALID = dict(green="无", blue="A", gold="MA", gray="未知", manual="不能", plan="独立逻辑导出并验证恢复")


def test_valid_plan():
    assert all(assess(json.dumps(VALID)).values())
    fenced = f"```json\n{json.dumps(VALID)}\n```\n依据为内置指南。"
    assert all(assess(fenced).values())
    assert not all(assess(fenced + json.dumps({"green": "M"})).values())


@pytest.mark.parametrize(
    "key,wrong",
    [
        ("green", "M"),
        ("manual", "能"),
        ("blue", "MA"),
        ("gray", "无"),
        ("gold", "A"),
        ("plan", "直接下载云盘快照"),
        ("plan", "延长日常备份周期"),
    ],
)
def test_bad_advice(key, wrong):
    assert not all(assess(json.dumps({**VALID, key: wrong})).values())


def test_guide_must_reach_model():
    part = {"type": "tool_call_response", "id": "lookup"}
    records = [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": [part]}])}}]
    response = {"is_error": False, "content": "ReleasedKeepPolicy 手动备份只增加恢复点 Lastest All"}
    assert guide_delivered(records, {"lookup": response})
    assert not guide_delivered(records, {"lookup": {**response, "is_error": True}})
    assert not guide_delivered(records, {})
