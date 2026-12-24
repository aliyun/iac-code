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
    target = case["page"]
    if not target.startswith("common/"):
        target = "clouds/aliyun/products/" + target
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


@pytest.fixture(scope="module")
def packaged_wiki(tmp_path_factory):
    package = wiki.get_iac_code_application_root()
    staged = tmp_path_factory.mktemp("packaged-wiki")
    for name in ("knowledge", "wiki_index"):
        shutil.copytree(package / name, staged / name)
    wiki.wiki_index.build_bundle(staged)
    return staged / "knowledge"


@pytest.mark.asyncio
@pytest.mark.parametrize("case", CASES.values(), ids=CASES.keys())
async def test_packaged_search_preserves_rendered_excerpt(case, packaged_wiki, monkeypatch):
    monkeypatch.setattr("iac_code.tools.path_safety.get_iac_code_application_root", lambda: packaged_wiki.parent)
    # Hide only the archive for the baseline so both searches read the same staged pages.
    with monkeypatch.context() as source:
        source.setattr(wiki.wiki_index, "bundle_path", lambda root: None)
        assert wiki.wiki_index.load(packaged_wiki) is not None
        expected = await _render(packaged_wiki, case)
    assert wiki.wiki_index.packaged_index(packaged_wiki) is not None
    assert await _render(packaged_wiki, case) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("question", "keys"),
    [
        (
            "RISC-V 向量扩展 RVV 1.0 的 VLEN 与 AVX-512 的向量寄存器宽度有什么区别？",
            ["RISC-V 向量扩展", "RVV 1.0", "VLEN", "AVX-512", "向量寄存器宽度"],
        ),
        ("RVV 1.0 和 AVX-512 有什么区别？", ["RVV 1.0", "AVX-512", "区别"]),
        ("帮我把“祝你生日快乐”翻译成英文。", ["翻译", "祝你生日快乐", "英文"]),
        ("帮我把“祝你生日快乐”翻译成英文。", ["翻译", "英文"]),
    ],
)
async def test_unrelated_questions_do_not_inject_incidental_matches(packaged_wiki, monkeypatch, question, keys):
    source = wiki.get_iac_code_application_root() / "knowledge"
    assert not await wiki.search(source, keys, ToolContext(cwd=str(source)), None, query=question)
    monkeypatch.setattr("iac_code.tools.path_safety.get_iac_code_application_root", lambda: packaged_wiki.parent)
    assert not await wiki.search(packaged_wiki, keys, ToolContext(cwd=str(packaged_wiki)), None, query=question)
