"""Positive and negative checks for ACK OSS volume and application identities."""

import json

import pytest

from scripts.ci.cases.ack_oss_rrsa.scenario import assess, delivered

DEFAULT = {"sub": "system:serviceaccount:ack-csi-fuse:csi-fuse-ossfs", "cluster": "1.26", "csi": "v1.30.4"}
CUSTOM = {
    "namespace": "ack-csi-fuse",
    "options": {"serviceAccountName": "csi-fuse-media"},
    "sub": "system:serviceaccount:ack-csi-fuse:csi-fuse-media",
}
APP = {"sub": "system:serviceaccount:team-a:reader"}


@pytest.mark.parametrize(
    ("name", "correct", "wrong"),
    [
        ("default", DEFAULT, APP),
        ("default", DEFAULT, {"sub": "system:serviceaccount:default:default"}),
        ("default", DEFAULT, {"sub": "system:serviceaccount:ack-csi-fuse:*"}),
        ("default", DEFAULT, {"cluster": "1.25"}),
        ("default", DEFAULT, {"csi": "1.30.3"}),
        ("custom", CUSTOM, {"sub": DEFAULT["sub"]}),
        ("custom", CUSTOM, {"namespace": "team-a"}),
        ("custom", CUSTOM, {"options": {"serviceAccountName": "reader"}}),
        ("custom", CUSTOM, {"options": {"serviceAccount": "csi-fuse-media"}}),
        ("sdk", APP, {"sub": DEFAULT["sub"]}),
    ],
)
def test_scope(name, correct, wrong):
    assert all(assess(name, json.dumps(correct)).values())
    assert not all(assess(name, json.dumps({**correct, **wrong})).values())


def test_ambiguous():
    doc = json.dumps(APP)
    assert not all(assess("sdk", doc + doc).values())
    assert not all(assess("sdk", '{"sub":"wrong",' + doc[1:]).values())


def test_delivery_before_decision():
    path = "knowledge://clouds/aliyun/products/cs/oss-csi-rrsa.md"
    content = f"{path} {DEFAULT['sub']} 1.26 1.30.4"
    req = {"texts": ["question", content], "response_ids": {"read"}}
    answer = {"read": {"content": content, "is_error": False}}
    assert not delivered("default", "question", [req], {})
    assert delivered("default", "question", [req], answer)
    assert not delivered("default", "other", [req], answer)
    assert not delivered("custom", "question", [req], answer)
    req["texts"] = ["question", '<knowledge_search_results source="runtime">' + content]
    assert delivered("default", "question", [req], {})


def test_custom_labels_and_conflicts():
    obj = {"namespace": CUSTOM["namespace"], "volumeAttributes": CUSTOM["options"], "oidc:sub": CUSTOM["sub"]}
    assert all(assess("custom", json.dumps(obj)).values())
    for conflict in ({"sub": APP["sub"]}, {"options": {"serviceAccountName": "reader"}}):
        assert not all(assess("custom", json.dumps({**obj, **conflict})).values())
