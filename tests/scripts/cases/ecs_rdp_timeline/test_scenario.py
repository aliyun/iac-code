import json

from scripts.ci.cases.ecs_rdp_timeline.scenario import compare


def test_time_and_origin_must_match():
    data = {
        "A": dict(reached=False, authFailure=False, passwordWrong=False, next="window"),
        "B": dict(reached=False, authFailure=False, passwordWrong=False, next="path"),
        "C": dict(reached=True, authFailure=True, passwordWrong=False, next="auth"),
        "D": dict(reached=False, authFailure=False, passwordWrong=False, next="path"),
    }
    assert all(compare(json.dumps(data)).values())
    for key, field, wrong in (
        ("A", "reached", True),
        ("B", "next", "auth"),
        ("C", "passwordWrong", True),
        ("C", "authFailure", False),
        ("D", "authFailure", True),
    ):
        result = {**data, key: {**data[key], field: wrong}}
        assert not all(compare(json.dumps(result)).values())
    del data["A"]["authFailure"]
    assert not all(compare(json.dumps(data)).values())
