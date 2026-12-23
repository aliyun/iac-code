"""Replay fixed keyword extractions against the full, installed Wiki without an LLM."""

import html
import json
import re
import shutil
from pathlib import Path

import pytest

from iac_code.services import wiki_auto_search as wiki
from iac_code.services.token_counter import TokenCounter
from iac_code.tools.base import ToolContext

CASES = json.loads(Path(__file__).with_name("wiki_recall.json").read_text(encoding="utf-8"))


async def _render(root, case):
    context = ToolContext(cwd=str(root))
    keys = list(case["weights"])
    hits = await wiki.search(root, keys, context, None, weights=case["weights"], query=case["question"])
    return wiki.reference(
        {"status": "ready", "keywords": keys, "hits": hits}, root, counter=TokenCounter(), max_tokens=1200
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("case", CASES.values(), ids=CASES.keys())
async def test_answer_reaches_model_context(case):
    root = wiki.get_iac_code_application_root() / "knowledge"
    block = await _render(root, case)

    # A page title, unrendered hit or a 'remaining lines' pointer is not an answer.
    target = "clouds/aliyun/products/" + case["page"]
    page = ""
    visible = []
    for line in block.splitlines():
        if line.startswith("# knowledge://"):
            page = line.removeprefix("# knowledge://")
        elif page == target and (match := re.match(r"^- (\d+): (.*)", line)):
            visible.append((int(match[1]), html.unescape(match[2]).replace("**", "")))
    assert any(case["answer"] in text for _, text in visible), (case["question"], visible)

    # Literal grep may hide an accidentally removed semantic anchor.
    if case.get("require_anchor"):
        index = wiki.wiki_index.load(root)
        assert index is not None
        anchors = {n for entries in index.postings.values() for path, n, _ in entries if path == target}
        assert any(n in anchors and case["answer"] in text for n, text in visible), case["question"]


@pytest.mark.asyncio
async def test_packaged_search_preserves_every_rendered_excerpt(tmp_path, monkeypatch):
    package = wiki.get_iac_code_application_root()
    for name in ("knowledge", "wiki_index"):
        shutil.copytree(package / name, tmp_path / name)
    root = tmp_path / "knowledge"
    monkeypatch.setattr("iac_code.tools.path_safety.get_iac_code_application_root", lambda: tmp_path)
    expected = {name: await _render(root, case) for name, case in CASES.items()}
    wiki.wiki_index.build_bundle(tmp_path)
    assert wiki.wiki_index.packaged_index(root) is not None
    for name, case in CASES.items():
        assert await _render(root, case) == expected[name], name
