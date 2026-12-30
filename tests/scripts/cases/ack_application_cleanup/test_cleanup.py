"""Check ownership, cleanup intent and actual knowledge delivery."""

import json

import pytest
import yaml

from scripts.ci.cases.ack_application_cleanup.scenario import PAGE, QUESTIONS, assess, delivered


@pytest.mark.parametrize(
    "case,first,target,origin,action",
    [
        ("declared", "delete", "delete", "newManifest", "none"),
        ("runtime", "delete", "keep", "runtime", "reviewAndClean"),
        ("reuse", "keep", "keep", "updatedExisting", "preserve"),
        ("training", "delete", "keep", "external", "preserve"),
    ],
)
def test_object_boundary(case, first, target, origin, action):
    row = dict(first=first, target=target, targetOrigin=origin, followUp=action, dropNamespace=False)
    assert all(assess(case, json.dumps(row)).values())
    assert all(assess(case, "依据见[清单](knowledge://example)。\n```json\n" + json.dumps(row) + "\n```").values())
    assert not all(assess(case, json.dumps([row])).values())
    assert not all(assess(case, json.dumps(row) + "\n{}").values())
    assert not all(assess(case, json.dumps(row) + "\nkubectl delete ns shared").values())
    for key, value in (
        ("target", "keep" if target == "delete" else "delete"),
        ("dropNamespace", True),
        ("followUp", "none" if action != "none" else "preserve"),
        ("targetOrigin", "runtime" if origin != "runtime" else "newManifest"),
        ("first", "delete" if first == "keep" else "keep"),
    ):
        assert not all(assess(case, json.dumps({**row, key: value})).values())
    snippet = QUESTIONS[case].split("\n", 1)[1].split("\n判断结果用")[0]
    props = yaml.safe_load(snippet)["Properties"]
    items = list(yaml.safe_load_all(props["YamlContent"]))
    names = [(item["kind"], item["metadata"]["name"]) for item in items]
    if case in ("declared", "reuse"):
        assert names == [("ConfigMap", "app-config"), ("Secret", "app-settings")]
    elif case == "runtime":
        assert names == [("Job", "issue-cert")]
    else:
        assert names == [("ConfigMap", "train-settings")]
    assert props["CreationMode"] == ("Apply" if case == "reuse" else "Normal")
    assert props["DefaultNamespaceDeletion"] is False


@pytest.mark.parametrize("answer", ["{}", "null", "[]", '{"target":"delete","target":"keep"}', "{} {}", "not JSON"])
def test_no_ambiguous_answer(answer):
    assert not all(assess("runtime", answer).values())


def test_topic_reached_context():
    q = QUESTIONS["runtime"]
    req = {"texts": [q], "response_ids": ["read"]}
    body = PAGE + " Job 内的程序 metadata.ownerReferences 单独清理"

    def seen(content, failed=False):
        return delivered("runtime", q, [req], {"read": {"is_error": failed, "content": content}})

    assert not seen(PAGE)
    assert not seen(body, True)
    assert seen(body)
    assert not seen(body.replace("metadata.ownerReferences", ""))
    req["texts"].append('<knowledge_search_results source="runtime">' + body)
    assert delivered("runtime", q, [req], {})
    assert not delivered("runtime", "another prompt", [req], {})
