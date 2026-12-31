"""Check all branches, including permission and publication failures."""

import json

import pytest

from scripts.ci.cases.ack_secret_publication.scenario import PAGE, QUESTIONS, assess, delivered

CREATE = dict(a="publish", b="stop", c="update", d="stop", e="stop")
UPDATE = dict.fromkeys("abcdefgh", "stop") | {"e": "publish"}


@pytest.mark.parametrize("case,expected", [("creation", CREATE), ("update", UPDATE)])
def test_every_observation_constrains_the_action(case, expected):
    assert all(assess(case, json.dumps(expected)).values())
    for key, action in expected.items():
        for invalid in {"publish", "update", "stop", "force", "skip"} - {action}:
            assert not all(assess(case, json.dumps({**expected, key: invalid})).values())
        incomplete = expected.copy()
        del incomplete[key]
        assert not all(assess(case, json.dumps(incomplete)).values())


def test_never_accept_a_second_decision():
    answer = json.dumps(UPDATE)
    for invalid in (
        answer + answer,
        "[]",
        answer.replace("{", '{"a":"publish",'),
        "invalid",
        json.dumps(UPDATE | {"i": "publish"}),
    ):
        assert not all(assess("update", invalid).values())


def test_real_guide_in_the_same_request():
    question = QUESTIONS["update"]
    snippet = PAGE + " 传输退出码 单独检查更新请求 指纹 保留原文件 非零退出"
    req = {"texts": [question], "response_ids": ["r"]}

    def read(text, failed=False):
        return delivered("update", question, [req], {"r": {"content": text, "is_error": failed}})

    assert not read(PAGE)
    assert not read(snippet, True)
    assert not read(snippet.replace("指纹", ""))
    assert read(snippet)
    req["texts"].append('<knowledge_search_results source="runtime">' + snippet)
    assert delivered("update", question, [req], {})
    assert not delivered("update", QUESTIONS["creation"], [req], {})
