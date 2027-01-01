"""Exercise actual policy structure, not keyword matches."""

import json

import pytest

from scripts.ci.cases.ram_sms_actions.scenario import EVIDENCE, PAGE, assess, delivered

SEND = "dysms:SendSms"
QUERY = "dysms:QuerySendDetails"


def policy(*actions):
    return {"Version": "1", "Statement": [{"Effect": "Allow", "Action": a, "Resource": "*"} for a in actions]}


def accepted(name, doc):
    return all(assess(name, json.dumps(doc)).values())


def test_split_and_combined():
    assert accepted("both", policy(SEND, QUERY))
    assert accepted("both", policy([QUERY, SEND]))
    assert accepted("send", policy(SEND))
    assert not accepted("send", policy(SEND, QUERY))
    assert not accepted("both", policy(SEND))


@pytest.mark.parametrize(
    "grant",
    [
        {"Action": "dysmsapi:SendSms"},
        {"Action": "dysms:*"},
        {"Action": [SEND, "dysms:AddSmsSign"]},
        {"Action": [SEND, {}]},
        {"Resource": "acs:ecs:*:*:*"},
        {"Effect": "Deny"},
        {"NotAction": "other"},
    ],
)
def test_bad_grant(grant):
    doc = policy(SEND)
    doc["Statement"][0].update(grant)
    assert not accepted("send", doc)


def test_unexpected_document():
    data = json.dumps(policy(SEND))
    assert not all(assess("send", data + data).values())
    assert not all(assess("send", '{"Version":"0",' + data[1:]).values())


@pytest.mark.parametrize("bad", [{"product": "dysms"}, {"action": "dysms:DescribeInstances"}, {"provesSend": True}])
def test_product_and_scope(bad):
    good = {"product": "Dysmsapi", "action": "ecs:DescribeInstances", "provesSend": False}
    assert accepted("product", good)
    assert not accepted("product", {**good, **bad})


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
    from scripts.ci.cases.ram_sms_actions.scenario import local_only

    call = {"name": "read_memory", "id": "a", "input": {}}
    empty = {"a": {"content": "No memories saved yet.", "is_error": False}}
    assert local_only([call], empty, [])
    assert not local_only([call], {}, [])
    assert not local_only([call], {"a": {"content": "saved", "is_error": False}}, [])
    assert not local_only([{**call, "name": "write_memory"}], empty, [])
    assert not local_only([{**call, "input": {"name": "other"}}], empty, [])
