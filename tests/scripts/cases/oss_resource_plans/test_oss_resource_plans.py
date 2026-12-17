import json

from scripts.ci.cases.oss_resource_plans.scenario import compare


def test_each_decision_is_required():
    expected = dict(
        storageSpec="500",
        trafficSpec="0.48828125",
        reset="monthly",
        mixed=1400,
        locked=False,
        upfront=1300,
        known=400,
        complete=None,
    )
    assert all(compare(json.dumps(expected)).values())
    for key, wrong in (
        ("trafficSpec", "500"),
        ("reset", "full_term"),
        ("locked", True),
        ("mixed", 1300),
        ("upfront", 1400),
        ("complete", 400),
        ("complete", 1300),
    ):
        assert not all(compare(json.dumps({**expected, key: wrong})).values())
    for key in expected:
        assert not all(compare(json.dumps({k: v for k, v in expected.items() if k != key})).values())
