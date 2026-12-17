import json

from scripts.ci.cases.ecs_price_projection.scenario import compare


def test_each_decision_is_required():
    expected = dict(a_original=1200, a_pay=720, b_original=900, b_pay=630, total_pay=1350, c_pay=None)
    assert all(compare(json.dumps(expected)).values())
    for key, wrong in (
        ("a_original", 480),
        ("a_pay", 1200),
        ("b_original", 270),
        ("b_pay", 900),
        ("total_pay", 2100),
        ("total_pay", 750),
        ("c_pay", 800),
        ("c_pay", 600),
        ("c_pay", 0),
    ):
        assert not all(compare(json.dumps({**expected, key: wrong})).values())
    for key in expected:
        assert not all(compare(json.dumps({k: v for k, v in expected.items() if k != key})).values())
