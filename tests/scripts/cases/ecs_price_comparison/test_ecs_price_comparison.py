import json

from scripts.ci.cases.ecs_price_comparison.scenario import compare


def test_term_and_denominator_cannot_be_swapped():
    data = {
        "A": dict(catalog=2.4, annualPct=48, savedPct=52, instance=2, disk=4, campaign=False),
        "B": dict(catalog=None, annualPct=60, savedPct=40, campaign=False),
    }
    assert all(compare(json.dumps(data)).values())
    for key, field, wrong in (
        ("A", "catalog", 4.8),
        ("A", "catalog", 2),
        ("A", "catalog", 3),
        ("B", "catalog", 6),
        ("B", "savedPct", 60),
        ("A", "campaign", True),
    ):
        assert not all(compare(json.dumps({**data, key: {**data[key], field: wrong}})).values())
    del data["B"]["catalog"]
    assert not all(compare(json.dumps(data)).values())
