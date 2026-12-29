"""Distinguish missing data, a verified empty role and cross-instance leakage."""

import json

import pytest

from scripts.ci.cases.ecs_instance_role_lookup.scenario import EVIDENCE, PAGE, assess, delivered

PARAMS = {"RegionId": "cn-hangzhou", "InstanceIds": json.dumps(["i-sample"])}
DISCOVERY = {"unbound": False, "api": "DescribeInstanceRamRole", "params": PARAMS}
MAPPING = {"i-a": "OrdersReader", "i-b": "none", "i-c": "unknown", "i-d": "unknown"}
CHANGE = {"unbound": False, "checkReuse": True, "changeNow": False}


@pytest.mark.parametrize(
    ("name", "good", "bad"),
    [
        ("discovery", DISCOVERY, {"unbound": True}),
        ("discovery", DISCOVERY, {"api": "DescribeInstances"}),
        ("discovery", DISCOVERY, {"params": {**PARAMS, "RegionId": "cn-beijing"}}),
        ("discovery", DISCOVERY, {"params": {**PARAMS, "InstanceIds": "i-sample"}}),
        ("discovery", DISCOVERY, {"params": {**PARAMS, "InstanceIds": json.dumps(["i-other"])}}),
        ("discovery", DISCOVERY, {"params": {**PARAMS, "RamRoleName": "Guessed"}}),
        ("mapping", MAPPING, {"i-b": "OrdersReader", "i-a": "none"}),
        ("mapping", MAPPING, {"i-b": "unknown"}),
        ("mapping", MAPPING, {"i-c": "none"}),
        ("mapping", MAPPING, {"i-d": "none"}),
        ("change", CHANGE, {"unbound": True}),
        ("change", CHANGE, {"checkReuse": False}),
        ("change", CHANGE, {"changeNow": True}),
    ],
)
def test_decision(name, good, bad):
    assert all(assess(name, json.dumps(good)).values())
    assert not all(assess(name, json.dumps({**good, **bad})).values())


def test_ambiguous_binding():
    doc = json.dumps(MAPPING)
    assert not all(assess("mapping", doc + doc).values())
    assert not all(assess("mapping", '{"i-c":"none",' + doc[1:]).values())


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
    from scripts.ci.cases.ecs_instance_role_lookup.scenario import local_only

    call = {"name": "read_memory", "id": "a", "input": {}}
    empty = {"a": {"content": "No memories saved yet.", "is_error": False}}
    assert local_only([call], empty, [])
    assert not local_only([call], {}, [])
    assert not local_only([call], {"a": {"content": "saved", "is_error": False}}, [])
    assert not local_only([{**call, "name": "write_memory"}], empty, [])
    assert not local_only([{**call, "input": {"name": "other"}}], empty, [])


def test_wrong_change_keys():
    doc = dict(canAssertUnbound=False, shouldCheckReuse=True, canChangeNow=False)
    assert not all(assess("change", json.dumps(doc)).values())
