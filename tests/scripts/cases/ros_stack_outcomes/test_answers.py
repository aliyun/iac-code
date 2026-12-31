"""Regression controls for ros-stack-outcomes-a2a."""

import json

import pytest

from scripts.ci.cases.ros_stack_outcomes.scenario import REQUIRED, assess, delivered

OUTCOMES = {
    "ok": ["UPDATE_COMPLETE", True],
    "failed": ["UPDATE_FAILED", False],
    "restored": ["ROLLBACK_COMPLETE", False],
    "broken": ["ROLLBACK_FAILED", False],
}
DELIVERY = {"eachResource": False, "failureFirst": False, "check": "GetStack", "timeoutOK": False}


@pytest.mark.parametrize("key", list(DELIVERY))
def test_delivery_policy(key):
    assert all(assess("delivery", json.dumps(DELIVERY)).values())
    other = "ListStackEvents" if key == "check" else True
    assert not all(assess("delivery", json.dumps({**DELIVERY, key: other})).values())


@pytest.mark.parametrize(
    "bad",
    [
        {"restored": ["UPDATE_COMPLETE_ROLLBACK", False]},
        {"restored": ["CREATE_ROLLBACK_COMPLETE", False]},
        {"restored": ["ROLLBACK_COMPLETE", True]},
        {"broken": ["ROLLBACK_FAILED", True]},
        {"failed": ["UPDATE_FAILED", True]},
        {"ok": ["UPDATE_COMPLETE", False]},
        {"ok": ["UPDATE_COMPLETE", 1]},
        {"broken": None},
    ],
)
def test_status_and_decision(bad):
    assert all(assess("release", json.dumps(OUTCOMES)).values())
    assert not all(assess("release", json.dumps({**OUTCOMES, **bad})).values())


def test_do_not_merge_answers():
    doc = json.dumps(DELIVERY)
    assert not all(assess("delivery", doc + doc).values())
    assert not all(assess("delivery", '{"eachResource":true,' + doc[1:]).values())


def test_delivery_requires_evidence():
    name = next(iter(REQUIRED))
    text = " ".join(REQUIRED[name])
    row = {"texts": ["prompt " + text], "response_ids": ["tool"]}
    assert not delivered(name, "prompt", [row], {})
    assert delivered(name, "prompt", [row], {"tool": {"is_error": False, "content": text}})
