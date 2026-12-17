import json

from scripts.ci.cases.ecs_spot_stock.scenario import compare


def test_remaining_stock_can_be_smaller_but_more_expensive():
    data = {
        "A": {"buy": True, "replenish": False},
        "B": {"buy": False, "replenish": False},
        "smallest": "A",
        "cheapest": "C",
    }
    assert all(compare(json.dumps(data)).values())
    for key, value in (
        ("A", {"buy": False, "replenish": False}),
        ("A", {"buy": True, "replenish": True}),
        ("B", {"buy": True, "replenish": False}),
        ("smallest", "C"),
        ("cheapest", "A"),
    ):
        assert not all(compare(json.dumps({**data, key: value})).values())


def test_unanswered_fields_are_not_taken_as_false():
    for body in ("", "{}", '{"B": {}}', '{"B":{"buy":false}}'):
        assert not any(compare(body).values())


def test_one_fenced_verdict_with_explanation():
    result = {
        "A": {"buy": True, "replenish": False},
        "B": {"buy": False, "replenish": False},
        "smallest": "A",
        "cheapest": "C",
    }
    block = f"```json\n{json.dumps(result)}\n```"
    assert all(compare(block + "\n\n依据：A 有货但不补货，B 售罄。").values())
    assert all(compare("依据：A 有货但不补货，B 售罄。\n" + block).values())
    assert all(compare("判定如下：\n" + json.dumps(result) + "\n依据：快照。").values())
    assert not any(compare(json.dumps([result])).values())
    assert not any(compare(block + "\n" + block).values())
    assert not any(compare(block + '\n{"cheapest":"A"}').values())
    assert not all(compare(block.replace('"smallest": "A"', '"smallest": "C"') + "\n依据：C 单价最低。").values())
