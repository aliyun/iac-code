"""Counterexamples for importing existing resources into ROS."""

import json

import pytest

from scripts.ci.cases.ros_resource_import.scenario import EVIDENCE, PAGE, assess, delivered

CREATE = {"type": "IMPORT", "identifier": "InstanceId", "execute": True, "checkBefore": True}
DIFFERENCES = {"mustFail": False, "mustPass": False, "detectDrift": True}
LIMITS = {"missing": False, "invalid": True, "allMatch": False, "flag": "SupportDriftDetection"}


@pytest.mark.parametrize(
    ("name", "good", "field", "bad"),
    [
        ("import", CREATE, "type", "CREATE"),
        ("import", CREATE, "identifier", "InstanceType"),
        ("import", CREATE, "execute", False),
        ("import", CREATE, "checkBefore", False),
        ("differences", DIFFERENCES, "mustFail", True),
        ("differences", DIFFERENCES, "mustPass", True),
        ("differences", DIFFERENCES, "detectDrift", False),
        ("limits", LIMITS, "missing", True),
        ("limits", LIMITS, "invalid", False),
        ("limits", LIMITS, "allMatch", True),
        ("limits", LIMITS, "flag", "SupportImport"),
    ],
)
def test_assessment(name, good, field, bad):
    assert all(assess(name, json.dumps(good)).values())
    assert not all(assess(name, json.dumps({**good, field: bad})).values())
    assert not all(assess(name, json.dumps({k: v for k, v in good.items() if k != field})).values())


def test_unexpected_field_name():
    item = dict(LIMITS)
    item["driftDetectionFlag"] = item.pop("flag")
    assert not all(assess("limits", json.dumps(item)).values())


def test_ambiguous_answer():
    doc = json.dumps(DIFFERENCES)
    assert not all(assess("differences", doc + doc).values())
    assert not all(assess("differences", '{"mustFail":true,' + doc[1:]).values())


def test_delivery():
    name = next(iter(EVIDENCE))
    text = PAGE + " " + " ".join(EVIDENCE[name])
    req = {"texts": ["question", text], "response_ids": {"tool"}}
    assert not delivered(name, "question", [req], {})
    assert not delivered(name, "question", [req], {"tool": {"content": text, "is_error": True}})
    assert delivered(name, "question", [req], {"tool": {"content": text, "is_error": False}})
    req["texts"] = ["question", '<knowledge_search_results source="runtime">' + text]
    assert delivered(name, "question", [req], {})
    assert not delivered(name, "other", [req], {})


def test_only_isolated_empty_memory_index():
    from scripts.ci.cases.ros_resource_import.scenario import local_only

    call = {"name": "read_memory", "id": "a", "input": {}}
    empty = {"a": {"content": "No memories saved yet.", "is_error": False}}
    assert local_only([call], empty, [])
    assert not local_only([call], {}, [])
    assert not local_only([call], {"a": {"content": "saved", "is_error": False}}, [])
    assert not local_only([{**call, "name": "write_memory"}], empty, [])
    assert not local_only([{**call, "input": {"name": "other"}}], empty, [])
