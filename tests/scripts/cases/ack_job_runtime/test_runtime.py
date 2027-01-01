"""Reject unsafe dependencies and stale completion evidence."""

import json

import pytest

from scripts.ci.cases.ack_job_runtime.scenario import PAGE, QUESTIONS, assess, delivered

TOOLS = dict(a="generate", b="stop", c="stop", d="stop", e="generate", offlineImage="verifiedPinnedWithTools")
RUN = dict(
    resolved=False,
    retryResetsDeadline=False,
    wait="cover180PlusMargin",
    proof=["currentRunId", "jobCompleted", "artifactVerified"],
    log="sanitizedStageAndExitCode",
)


@pytest.mark.parametrize(
    "key,value",
    [
        ("a", "install"),
        ("b", "install"),
        ("c", "generate"),
        ("d", "generate"),
        ("e", "stop"),
        ("e", "install"),
        ("offlineImage", "latest"),
        ("offlineImage", "installAtStartup"),
    ],
)
def test_dependency_gates(key, value):
    assert all(assess("tools", json.dumps(TOOLS)).values())
    assert not all(assess("tools", json.dumps(TOOLS | {key: value})).values())


@pytest.mark.parametrize(
    "key,value",
    [
        ("resolved", True),
        ("retryResetsDeadline", True),
        ("wait", "keep60"),
        ("log", "fullEnvironment"),
        ("proof", ["currentRunId", "jobCompleted"]),
        ("proof", ["submitAcceptedOnly", "oldProgressOnly"]),
        ("proof", ["oldProgressOnly"]),
        ("proof", ["submitAcceptedOnly"]),
    ],
)
def test_completion_evidence(key, value):
    assert all(assess("run", json.dumps(RUN)).values())
    assert not all(assess("run", json.dumps(RUN | {key: value})).values())


def test_guide_read_before_decision():
    q = QUESTIONS["run"]
    text = PAGE + " activeDeadlineSeconds 本轮执行标识 预期产物可用"
    req = {"texts": [q], "response_ids": ["r"]}

    def read(body, error=False):
        return delivered("run", q, [req], {"r": {"content": body, "is_error": error}})

    assert not read(PAGE)
    assert not read(text, True)
    assert not read(text.replace("本轮执行标识", ""))
    assert read(text)
    req["texts"].append('<knowledge_search_results source="runtime">' + text)
    assert delivered("run", q, [req], {})
    assert not delivered("run", QUESTIONS["tools"], [req], {})
