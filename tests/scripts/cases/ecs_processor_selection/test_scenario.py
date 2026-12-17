import json

from scripts.ci.cases.ecs_processor_selection.scenario import compare


def test_no_false_positives_or_silent_elimination():
    rows = {
        key: {"cpu": cpu, "stock": "unknown", "image": "unknown"}
        for key, cpu in zip("ABCD", ("pending", "no", "pending", "yes"), strict=True)
    }
    rows["A"]["stock"] = rows["D"]["image"] = "yes"
    answer = {**rows, "unique": False}
    assert all(compare(json.dumps(answer)).values())
    assert not all(compare(json.dumps({**answer, "unique": True})).values())
    for key, field, value in (
        ("A", "cpu", "yes"),
        ("C", "cpu", "no"),
        ("C", "stock", "yes"),
        ("A", "image", "yes"),
        ("D", "cpu", "pending"),
        ("B", "cpu", "yes"),
    ):
        changed = {**answer, key: {**rows[key], field: value}}
        assert not all(compare(json.dumps(changed)).values())
    del answer["C"]
    assert not all(compare(json.dumps(answer)).values())
