"""Reject incorrect mount credentials and unsupported conclusions."""

import json

import pytest

from scripts.ci.cases.ask_oss_mount.scenario import PAGE, QUESTIONS, assess, delivered

IDENTITY = dict(
    driver="ossplugin.csi.alibabacloud.com", volumeAttributes={"ramRole": "train-reader"}, requiresAccessKey=False
)
CHECKS = ["currentPodEvents", "driver", "trustAndPolicy", "bucketPath", "endpointNetwork"]
CAUSE = dict(
    cause="unknown", keepRolePath=True, volumeVerified=False, verify="readKnownFileOnSameClaimReadOnly", checks=CHECKS
)


@pytest.mark.parametrize(
    "key,value",
    [
        ("volumeAttributes", {"authType": "rrsa", "roleName": "train-reader"}),
        ("volumeAttributes", {"ramRole": "other"}),
        ("driver", "other"),
        ("requiresAccessKey", True),
    ],
)
def test_static_pv(key, value):
    assert all(assess("identity", json.dumps(IDENTITY)).values())
    assert not all(assess("identity", json.dumps(IDENTITY | {key: value})).values())


@pytest.mark.parametrize(
    "key,value",
    [
        ("cause", "accessKeyOnly"),
        ("cause", "permissionDenied"),
        ("cause", "badNetwork"),
        ("keepRolePath", False),
        ("volumeVerified", True),
        ("verify", "boundClaim"),
        ("verify", "sdkUpload"),
        ("verify", "writeToAnotherClaim"),
        ("checks", CHECKS[:-1]),
        ("checks", CHECKS + ["rotateKeys"]),
    ],
)
def test_failure_is_not_a_diagnosis(key, value):
    assert all(assess("failure", json.dumps(CAUSE)).values())
    assert not all(assess("failure", json.dumps(CAUSE | {key: value})).values())


def test_same_question_requires_ask_guidance():
    q = QUESTIONS["failure"]
    guide = PAGE + " FailedMount 同一 PVC 只读挂载 应用直传成功也不能证明卷可用"
    req = {"texts": [q], "response_ids": ["read"]}
    for body, failed, expected in [
        (PAGE, False, False),
        (guide, True, False),
        (guide, False, True),
        (guide.replace(PAGE, "cs/oss-csi-rrsa.md"), False, False),
    ]:
        assert delivered("failure", q, [req], {"read": {"content": body, "is_error": failed}}) == expected
