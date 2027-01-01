"""Regression controls for ros-stack-notifications-a2a."""

import json

import pytest

from scripts.ci.cases.ros_stack_notifications.scenario import REQUIRED, assess, delivered

REQUEST = {
    "CreateStack": True,
    "CreateChangeSet": True,
    "UpdateStack": False,
    "DeleteStack": False,
    "GetStack": False,
    "sdk": "notification_urls",
}
EVENT = {
    "UpdateStack": True,
    "DeleteStack": True,
    "query": "GetStack",
    "lookup": "StackId",
    "field": "NotificationURLs",
}


@pytest.mark.parametrize("key", REQUEST)
def test_bindings(key):
    assert all(assess("request", json.dumps(REQUEST)).values())
    assert not all(assess("request", json.dumps({**REQUEST, key: not REQUEST[key]})).values())


@pytest.mark.parametrize("key", EVENT)
def test_existing_stack(key):
    assert all(assess("existing", json.dumps(EVENT)).values())
    assert not all(assess("existing", json.dumps({**EVENT, key: False})).values())


def test_invalid_result():
    assert not all(assess("request", "{}").values())
    assert not all(assess("existing", "yes").values())


def test_delivery_requires_evidence():
    name = next(iter(REQUIRED))
    text = " ".join(REQUIRED[name])
    row = {"texts": ["prompt " + text], "response_ids": ["tool"]}
    assert not delivered(name, "prompt", [row], {})
    assert delivered(name, "prompt", [row], {"tool": {"is_error": False, "content": text}})
