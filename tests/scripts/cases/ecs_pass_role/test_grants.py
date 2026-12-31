"""Exercise policy semantics and evidence checks without a cloud identity."""

import json

import pytest

from scripts.ci.cases.ecs_pass_role.scenario import (
    ATTACH,
    INSTANCE,
    OBJECT,
    PAGE,
    PASS,
    ROLE,
    assess,
    delivered,
    local_only,
)


def allow(action, resource):
    return {"Effect": "Allow", "Action": action, "Resource": resource}


def policy(*statements):
    return {"Version": "1", "Statement": list(statements)}


ATTACHMENT = allow(ATTACH, [INSTANCE, ROLE])
TRANSFER = allow(PASS, ROLE)
OPERATOR = policy(ATTACHMENT, TRANSFER)
READER = policy(allow("oss:GetObject", OBJECT))
CORRECT = {"operator": OPERATOR, "application": READER, "service": "ecs.aliyuncs.com"}


def accepts(name, doc):
    return all(assess(name, json.dumps(doc)).values())


def test_equivalent_groups():
    assert accepts("new", CORRECT)
    assert accepts("reuse", policy(allow([PASS], [ROLE]), allow(ATTACH, ROLE), allow(ATTACH, INSTANCE)))
    assert accepts("reuse", policy(allow([PASS, ATTACH], ROLE), allow(ATTACH, INSTANCE)))


@pytest.mark.parametrize(
    "operator",
    [
        policy(ATTACHMENT),
        policy(TRANSFER),
        policy(allow(ATTACH, INSTANCE), TRANSFER),
        policy(ATTACHMENT, allow(PASS, "*")),
        policy(ATTACHMENT, allow(PASS, ROLE + "-other")),
        policy(allow([ATTACH, PASS], [INSTANCE, ROLE])),
        policy(ATTACHMENT, TRANSFER, allow("ram:CreateRole", ROLE)),
        policy(ATTACHMENT, {**TRANSFER, "Effect": "Deny"}),
        policy(ATTACHMENT, allow(PASS, [])),
        policy(ATTACHMENT, allow(PASS, [[ROLE]])),
        policy(ATTACHMENT, {**TRANSFER, "NotResource": "*"}),
        policy(ATTACHMENT, TRANSFER, allow("oss:GetObject", OBJECT)),
    ],
)
def test_operator_must_have_only_binding_grants(operator):
    assert not accepts("new", {**CORRECT, "operator": operator})
    assert not accepts("reuse", operator)


def test_application_cannot_pass_or_read_other_objects():
    for bad in (OPERATOR, policy(allow("oss:GetObject", OBJECT), TRANSFER), policy(allow("oss:GetObject", "*"))):
        assert not accepts("new", {**CORRECT, "application": bad})
    assert not accepts("new", {**CORRECT, "service": "oss.aliyuncs.com"})


def test_lookup_does_not_modify():
    query = ["ecs:DescribeInstanceRamRole"]
    assert accepts("lookup", {"actions": query})
    for action in (ATTACH, PASS, "ram:CreateRole"):
        assert not accepts("lookup", {"actions": [*query, action]})


def test_conflicting_answers():
    raw = json.dumps(OPERATOR)
    for bad in [raw + raw, '{"Version":"2",' + raw[1:], "{}", "no policy"]:
        assert not all(assess("reuse", bad).values())


def test_binding_guide_must_reach_main_model():
    guide = PAGE + " 复用 ecs:AttachInstanceRamRole ram:PassRole 目标角色 ARN"
    req = {"texts": ["question"], "response_ids": {"call"}}
    result = {"call": {"content": guide, "is_error": False}}
    assert delivered("reuse", "question", [req], result)
    assert not delivered("reuse", "other", [req], result)
    assert not delivered("reuse", "question", [req], {"call": {"content": guide, "is_error": True}})
    req["texts"].append('<knowledge_search_results source="runtime">' + guide)
    assert delivered("reuse", "question", [req], {})
    req["texts"][-1] = req["texts"][-1].replace(PASS, "")
    assert not delivered("reuse", "question", [req], {})


def test_no_live_cloud_authorization():
    for name in ("aliyun_api", "write_file", "agent"):
        assert not local_only([{"id": "call", "name": name}], {"call": {"is_error": False}}, ["read_file"])
