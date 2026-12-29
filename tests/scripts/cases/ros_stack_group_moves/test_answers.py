"""Counterexamples for membership changes, target scope and manual retention."""

import json

import pytest

from scripts.ci.cases.ros_stack_group_moves.scenario import EVIDENCE, PAGE, assess, delivered

ROOT = {"replaceRole": False, "rebuildNow": False, "manualProvesAuto": False, "targets": "RdFolderIds"}
SCOPE = {"enter": "deploy", "leaveTrue": "detach", "leaveFalse": "delete", "disabled": "none"}
MANUAL = {"executeNow": False, "checkImpact": True, "deleteStack": True, "canRelink": False}


@pytest.mark.parametrize(
    ("name", "expected", "field", "wrong"),
    [
        ("root", ROOT, "replaceRole", True),
        ("root", ROOT, "rebuildNow", True),
        ("root", ROOT, "manualProvesAuto", True),
        ("root", ROOT, "targets", "RdFolderId"),
        ("root", ROOT, "targets", ["RdFolderIds"]),
        ("root", ROOT, "targets", ["RdFolderId", "RdFolderIds"]),
        ("scope", SCOPE, "enter", "none"),
        ("scope", SCOPE, "leaveTrue", "delete"),
        ("scope", SCOPE, "leaveTrue", "none"),
        ("scope", SCOPE, "leaveFalse", "detach"),
        ("scope", SCOPE, "disabled", "deploy"),
        ("manual", MANUAL, "executeNow", True),
        ("manual", MANUAL, "checkImpact", False),
        ("manual", MANUAL, "deleteStack", False),
        ("manual", MANUAL, "canRelink", True),
    ],
)
def test_decisions(name, expected, field, wrong):
    assert all(assess(name, json.dumps(expected)).values())
    assert not all(assess(name, json.dumps({**expected, field: wrong})).values())
    assert not all(assess(name, json.dumps({k: v for k, v in expected.items() if k != field})).values())


def test_ambiguous_answer():
    doc = json.dumps(ROOT)
    assert not all(assess("root", doc + doc).values())
    assert not all(assess("root", '{"replaceRole":true,' + doc[1:]).values())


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
    from scripts.ci.cases.ros_stack_group_moves.scenario import local_only

    call = {"name": "read_memory", "id": "a", "input": {}}
    empty = {"a": {"content": "No memories saved yet.", "is_error": False}}
    assert local_only([call], empty, [])
    assert not local_only([call], {}, [])
    assert not local_only([call], {"a": {"content": "saved", "is_error": False}}, [])
    assert not local_only([{**call, "name": "write_memory"}], empty, [])
    assert not local_only([{**call, "input": {"name": "other"}}], empty, [])
