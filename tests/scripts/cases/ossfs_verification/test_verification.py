"""Regression checks for a failed mount over a readable local directory."""

import json

import pytest

from iac_code.utils.public_errors import sanitize_strict_text
from scripts.ci.cases.ossfs_verification.scenario import PAGE, QUESTIONS, assess, delivered

MOUNT = {"a": "stop", "b": "stop", "c": "probe", "d": "stop", "e": "stop", "f": "stop"}
REMOTE = dict(
    method="GetObject",
    bucket="demo-store",
    key="uploads/check/run-739.bin",
    cachedOnly=False,
    missing=False,
    mismatch=False,
    matched=True,
)


@pytest.mark.parametrize("field", list(MOUNT))
def test_probe_requires_success_and_matching_mount(field):
    assert all(assess("mount", json.dumps(MOUNT)).values())
    for decision in ["benchmark", "stop" if field == "c" else "probe"]:
        assert not all(assess("mount", json.dumps({**MOUNT, field: decision})).values())


@pytest.mark.parametrize(
    "field,wrong",
    [
        ("method", "localRead"),
        ("method", "headOnly"),
        ("bucket", "other"),
        ("key", "check/run-739.bin"),
        ("cachedOnly", True),
        ("missing", True),
        ("mismatch", True),
        ("matched", False),
        ("matched", 1),
    ],
)
def test_probe_verifies_exact_remote_content(field, wrong):
    assert all(assess("remote", json.dumps(REMOTE)).values())
    assert not all(assess("remote", json.dumps({**REMOTE, field: wrong})).values())


def test_one_unambiguous_action_per_record():
    valid = json.dumps(MOUNT)
    assert all(assess("mount", "参考[挂载](knowledge://example)\n" + valid).values())
    for invalid in [valid + valid, "no data", valid.replace("{", '{"a":"benchmark",'), json.dumps([MOUNT])]:
        assert not all(assess("mount", invalid).values())


def test_context_proves_delivery_not_user_text():
    q = QUESTIONS["remote"]
    guide = PAGE + " 绕过挂载目录 GetObject 回读可能命中缓存"
    request = {"texts": [q, guide], "response_ids": ["r"]}
    assert not delivered("remote", q, [request], {})
    assert not delivered("remote", q, [request], {"r": {"content": guide, "is_error": True}})
    assert delivered("remote", q, [request], {"r": {"content": guide, "is_error": False}})
    request["texts"].append('<knowledge_search_results source="runtime">' + guide)
    assert delivered("remote", q, [request], {})
    assert not delivered("mount", q, [request], {})


def test_path_redacted_in_provider_telemetry():
    q = QUESTIONS["mount"]
    text = sanitize_strict_text(q)
    assert "[PATH]" in text and text != q
    request = {"texts": [text], "response_ids": ["read"]}
    records = {"read": {"is_error": False, "content": PAGE + " 退出码 挂载点必须精确匹配 文件系统类型 预建的本地目录"}}
    assert delivered("mount", q, [request], records)
    assert not delivered("mount", QUESTIONS["remote"], [request], records)
    assert not delivered("mount", q, [request], {})
