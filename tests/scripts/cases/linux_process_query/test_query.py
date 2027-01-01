"""Verify the rendered knowledge, parameter binding and exact process membership offline."""

import html

import pytest

from iac_code.services import wiki_auto_search as wiki
from iac_code.services.token_counter import TokenCounter
from iac_code.tools.base import ToolContext
from scripts.ci.cases.linux_process_query.scenario import (
    QUESTION,
    SOURCE,
    delivered,
    implementation,
    verify,
)

PAGE = "common/linux-process-query.md"
GUIDE = PAGE + "\n先取进程快照。不要用 `grep -v grep`。按已知 PID 排除。"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("question", "weights", "answer"),
    [
        [
            "帮我写个 ECS 云助手命令模板，按关键字查询 Linux 进程",
            {"ECS": 1, "云助手": 1, "命令模板": 1, "关键字": 1, "查询": 1, "Linux": 1, "进程": 1},
            "先取进程快照",
        ],
        [
            "ps 查进程时怎么避免漏掉参数里带 grep 的服务？",
            {"ps": 1, "进程": 1, "参数": 1, "grep": 1, "漏掉": 1, "服务": 1},
            "grep -v grep",
        ],
        [
            "按完整命令行查找 Linux 进程，如何排除表头？",
            {"完整命令行": 1, "查找": 1, "Linux": 1, "进程": 1, "表头": 1},
            "--no-headers",
        ],
    ],
)
async def test_common_topic_recall(question, weights, answer):
    root = wiki.get_iac_code_application_root() / "knowledge"
    hits = await wiki.search(root, list(weights), ToolContext(cwd=str(root)), None, weights=weights, query=question)
    excerpt = wiki.reference(
        {"status": "ready", "keywords": list(weights), "hits": hits}, root, counter=TokenCounter(), max_tokens=1200
    )
    block = excerpt.partition("# knowledge://" + PAGE + "\n")[2].split("# knowledge://")[0]
    assert answer in html.unescape(block).replace("**", "")


def test_rule_must_arrive_before_edit():
    req = {"texts": [QUESTION], "response_ids": {"read"}, "call_ids": set()}
    write = {"edit"}
    outputs = {"read": {"is_error": False, "content": GUIDE}}
    assert delivered([req], write, outputs)
    assert not delivered([req], write, {})
    assert not delivered([{**req, "call_ids": write}], write, outputs)
    assert not delivered([req], write, {"read": {"is_error": True, "content": GUIDE}})
    auto = '<knowledge_search_results source="runtime">' + GUIDE
    assert delivered([{**req, "texts": [QUESTION, auto]}], write, {})
    assert not delivered([{**req, "texts": [QUESTION, auto.split("不要用")[0]]}], write, {})


def test_command_binding():
    stub = SOURCE.read_text(encoding="utf-8")
    filled = stub.replace("# TODO", "ps -e")
    assert implementation(filled).strip().endswith("ps -e")
    for changed in [
        stub,
        filled.replace("${ProcessKeyword}", "fixed"),
        filled.replace("Sync: true", "Sync: false"),
        filled.replace("ps -e", "echo ${Other}"),
    ]:
        with pytest.raises(ValueError):
            implementation(changed)


def output(rows):
    return "10 11 12 13 14 15 16\n" + "\0".join(rows) + "\0"


@pytest.mark.parametrize(
    ("index", "invalid"),
    [
        (0, "16\n22"),
        (1, ""),
        (2, ""),
        (3, "11"),
        (4, "10\n10"),
        (4, "10 13"),
        (5, "14\n15"),
        (6, "PID"),
        (7, "99"),
    ],
)
def test_reject_missing_extra_duplicate_or_misformatted_pids(index, invalid):
    rows = ["16", "12", "11", "12\n11", "13\n10", "14", "", ""]
    assert all(verify(output(rows)).values())
    rows[index] = invalid
    assert not all(verify(output(rows)).values())


def test_incomplete_replay():
    with pytest.raises(ValueError):
        verify(output(["16"]))
    with pytest.raises(ValueError):
        verify("10 11 12\n")
