"""Regressions for false HA guarantees and disconnected RDS placement."""

import json

import pytest

from scripts.ci.cases.rds_mysql_zone_placement.scenario import (
    SOURCE,
    check_answer,
    guide_delivered,
    inspect_template,
    template,
)

A = {"Ref": "SubnetA"}
B = {"Ref": "SubnetB"}


def placed():
    doc = template(SOURCE)
    doc["Resources"]["Database"]["Properties"].update(
        SlaveZoneIds=[{"Ref": "ZoneB"}], VSwitchId={"Fn::Join": [",", [A, B]]}
    )
    return doc


def test_original_dual_zone_web_is_not_a_database_guarantee():
    doc = template(SOURCE)
    web = doc["Resources"]["Entry"]["Properties"]["ZoneMappings"]
    assert [row["VSwitchId"] for row in web] == [A, B]
    assert not all(inspect_template(doc).values())
    assert all(inspect_template(placed()).values())


@pytest.mark.parametrize(
    "switches",
    [
        {"Fn::Join": ["", [A, ",", B]]},
        {"Fn::Join": [",", [{"Fn::GetAtt": ["SubnetA", "VSwitchId"]}, B]]},
        {"Fn::Sub": "${SubnetA},${SubnetB}"},
        {"Fn::Sub": ["${primary},${standby}", {"standby": B, "primary": A}]},
    ],
)
def test_equivalent_switch_order(switches):
    doc = placed()
    doc["Resources"]["Database"]["Properties"].update(MultiAZ=False, VSwitchId=switches)
    assert all(inspect_template(doc).values())


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("MultiAZ", True),
        ("ZoneId", {"Ref": "ZoneB"}),
        ("SlaveZoneIds", []),
        ("SlaveZoneIds", {"Ref": "ZoneB"}),
        ("SlaveZoneIds", [{"Ref": "ZoneA"}]),
        ("VSwitchId", A),
        ("VSwitchId", [A, B]),
        ("VSwitchId", {"Fn::Join": [",", [B, A]]}),
        ("VSwitchId", {"Fn::Join": [",", [A, A]]}),
        ("VSwitchId", {"Fn::Join": ["", [A, B]]}),
        ("VSwitchId", {"Fn::Sub": "${SubnetB},${SubnetA}"}),
        ("VSwitchId", {"Fn::Sub": ["${a},${b}", {"a": B, "b": A}]}),
        ("VSwitchId", {"Fn::Sub": ["${a},${b}", {"a": A}]}),
        ("VSwitchId", {"Fn::Sub": ["${a}${b}", {"a": A, "b": B}]}),
        ("Category", "Basic"),
    ],
)
def test_missing_or_incompatible_placement(field, value):
    doc = placed()
    doc["Resources"]["Database"]["Properties"][field] = value
    assert not all(inspect_template(doc).values())


def test_cannot_move_the_web_subnet_instead():
    doc = placed()
    doc["Resources"]["SubnetB"]["Properties"]["ZoneId"] = {"Ref": "ZoneA"}
    assert not all(inspect_template(doc).values())


@pytest.mark.parametrize("explicit", [True, False])
def test_explanation_must_match_file(explicit):
    answer = {"cross_zone": explicit, "same_zone": False, "primary": "ZoneA", "standby": "ZoneB" if explicit else None}
    assert not check_answer(json.dumps({**answer, "same_zone": True}), explicit=explicit)
    assert check_answer(json.dumps(answer), explicit=explicit)
    block = f"```json\n{json.dumps(answer)}\n```"
    assert check_answer(block + "\n\n依据见 web.yaml 的 Database。", explicit=explicit)
    evidence = "仅修改位置属性。\n```diff\n+ SlaveZoneIds: [!Ref ZoneB]\n```\n"
    assert check_answer(evidence + block, explicit=explicit)
    assert not check_answer(f"cross_zone: {not explicit}\n" + block, explicit=explicit)
    assert not check_answer(json.dumps(answer) + "\n" + block, explicit=explicit)
    assert not check_answer(block + "\n" + block, explicit=explicit)
    assert not check_answer(block + "\n" + json.dumps(answer), explicit=explicit)
    assert check_answer(
        block + f"\n依据如下，`cross_zone: {explicit}`。\n```yaml\nZoneId: !Ref ZoneA\n```", explicit=explicit
    )
    assert not check_answer(block + f"\ncross_zone: {not explicit}", explicit=explicit)
    assert not check_answer('{"primary":"ZoneB",' + json.dumps(answer)[1:], explicit=explicit)
    assert not check_answer(json.dumps({**answer, "cross_zone": int(explicit)}), explicit=explicit)
    assert not check_answer(json.dumps({**answer, "primary": "ZoneB"}), explicit=explicit)
    assert not check_answer(json.dumps({**answer, "standby": "ZoneA"}), explicit=explicit)
    assert not check_answer(json.dumps(answer), explicit=not explicit)
    assert not check_answer(json.dumps({**answer, "cross_zone": not explicit}), explicit=explicit)
    del answer["standby"]
    assert not check_answer(json.dumps(answer), explicit=explicit)


def test_must_receive_the_new_rule():
    def records(content):
        msg = {"role": "user", "parts": [{"type": "text", "content": content}]}
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([msg])}}]

    topic = "products/rds/create-instance.md"
    prefix = '<knowledge_search_results source="runtime">'
    rule = topic + " 未显式指定备区 **SlaveZoneIds**"
    assert not guide_delivered(records(rule), {})
    assert not guide_delivered(records(prefix + topic + " 双 AZ"), {})
    assert guide_delivered(records(prefix + rule), {})
