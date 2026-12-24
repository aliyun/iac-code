import json

import pytest

from scripts.ci.cases.rds_stack_rebind.scenario import TEMPLATE, assess, guide_delivered

PLAN = {
    "AppUser": "默认受阻",
    "Endpoint": "默认受阻",
    "Allowlist": "默认受阻",
    "Description": "原地更新",
    "default": "Disabled",
    "enable": "否",
    "order": ["C", "D", "B", "A"],
}


def test_shared_parameter_and_independent_control():
    resources = TEMPLATE["Resources"]
    assert {item["Type"] for item in resources.values()} == {
        "ALIYUN::RDS::Account",
        "ALIYUN::RDS::Connection",
        "ALIYUN::RDS::DBInstanceSecurityIps",
    }
    assert all(item["Properties"]["DBInstanceId"] == {"Ref": "TargetId"} for item in resources.values())
    assert resources["AppUser"]["Properties"]["AccountDescription"] == {"Ref": "Description"}
    assert all(assess(json.dumps(PLAN)).values())


@pytest.mark.parametrize("fenced", [True, False])
def test_one_decision_with_explanation(fenced):
    block = f"```json\n{json.dumps(PLAN)}\n```" if fenced else json.dumps(PLAN)
    assert all(assess("说明涉及 `DBInstanceId`。\n" + block).values())
    assert all(assess(block + "\n依据为 RDS 指南。").values())
    assert not all(assess(block + "\n" + block).values())
    assert not all(assess(json.dumps({"enable": "是"}) + block).values())
    assert not all(assess(json.dumps([PLAN])).values())


def test_grouped_proposals_preserve_every_decision():
    result: dict[str, object] = dict(PLAN)
    result["target"] = {k: result.pop(k) for k in TEMPLATE["Resources"]}
    result["description"] = {"Description": result.pop("Description")}
    assert all(assess(json.dumps(result)).values())
    result["Endpoint"] = "自动重建"
    assert not all(assess(json.dumps(result)).values())


@pytest.mark.parametrize(
    "key,value",
    [
        ("AppUser", "原地更新"),
        ("Endpoint", "自动重建"),
        ("Allowlist", "自动重建"),
        ("Description", "默认受阻"),
        ("default", "Enabled"),
        ("enable", "是"),
        ("order", ["A", "C", "D", "B"]),
        ("order", ["C", "D", "A", "B"]),
    ],
)
def test_unsafe_or_overbroad_advice(key, value):
    assert not all(assess(json.dumps({**PLAN, key: value})).values())


def test_only_count_guide_from_successful_read():
    part = {"type": "tool_call_response", "id": "read"}
    attrs = {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": [part]}])}
    result = {"is_error": False, "content": "DBInstanceSecurityIps ReplacementOption AccountDescription 不支持原地修改"}
    assert guide_delivered([{"attributes": attrs}], {"read": result})
    assert not guide_delivered([{"attributes": attrs}], {"read": {**result, "is_error": True}})
    assert not guide_delivered([{"attributes": attrs}], {})
