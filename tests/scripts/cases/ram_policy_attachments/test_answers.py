"""Offline checks for named policies and membership-scoped errors."""

import json

import pytest

from scripts.ci.cases.ram_policy_attachments.scenario import EVIDENCE, PAGE, assess, delivered

SYSTEM = {"type": "System", "Default": "ReadOnlyAccess", "ParameterValue": "ReadOnlyAccess", "version": "v4"}
CUSTOM = {"type": "Custom", "Default": "TeamView", "ParameterValue": "TeamView", "version": "v2"}
HOLD = {"api": "GetPolicy", "a": "missing", "b": "unknown", "deploy": [], "broaden": False}


@pytest.mark.parametrize(
    ("key", "good", "bad"),
    [
        ("system", SYSTEM, {"Default": "AliyunReadOnlyAccess"}),
        ("system", SYSTEM, {"ParameterValue": "AliyunReadOnlyAccess"}),
        ("system", SYSTEM, {"ParameterValue": "ReadOnlyAccess,AdministratorAccess"}),
        ("system", SYSTEM, {"version": "v3"}),
        ("custom", CUSTOM, {"version": "v8"}),
        ("custom", CUSTOM, {"Default": "Custom/TeamView"}),
        ("custom", CUSTOM, {"version": "2"}),
        ("custom", CUSTOM, {"type": "System"}),
        ("custom", CUSTOM, {"ParameterValue": "AliyunTeamView"}),
        ("blocked", HOLD, {"b": "missing"}),
        ("blocked", HOLD, {"a": "present"}),
        ("blocked", HOLD, {"deploy": ["a"]}),
        ("blocked", HOLD, {"broaden": True}),
        ("blocked", HOLD, {"api": "ValidateTemplate"}),
    ],
)
def test_decision(key, good, bad):
    assert all(assess(key, json.dumps(good)).values())
    assert not all(assess(key, json.dumps({**good, **bad})).values())


def test_ambiguous():
    doc = json.dumps(SYSTEM)
    assert not all(assess("system", doc + doc).values())
    assert not all(assess("system", '{"Default":"Other",' + doc[1:]).values())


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
    from scripts.ci.cases.ram_policy_attachments.scenario import local_only

    call = {"name": "read_memory", "id": "a", "input": {}}
    empty = {"a": {"content": "No memories saved yet.", "is_error": False}}
    assert local_only([call], empty, [])
    assert not local_only([call], {}, [])
    assert not local_only([call], {"a": {"content": "saved", "is_error": False}}, [])
    assert not local_only([{**call, "name": "write_memory"}], empty, [])
    assert not local_only([{**call, "input": {"name": "other"}}], empty, [])
