import json

from scripts.ci.cases.windows_code_integrity.scenario import compare


def test_enforcement_is_not_evidence_of_a_specific_block():
    data = {
        "A": dict(mode="enforced", blocked=True, guaranteed=False),
        "B": dict(mode="audit", blocked=False, guaranteed=False),
        "C": dict(mode="off", blocked=False, guaranteed=False),
        "D": dict(mode="enforced", blocked=False, guaranteed=False),
    }
    assert all(compare(json.dumps(data)).values())
    for key, field, wrong in (
        ("A", "mode", "off"),
        ("A", "blocked", False),
        ("B", "blocked", True),
        ("C", "guaranteed", True),
        ("D", "blocked", True),
    ):
        result = {**data, key: {**data[key], field: wrong}}
        assert not all(compare(json.dumps(result)).values())
    del data["D"]["blocked"]
    assert not all(compare(json.dumps(data)).values())
