"""Common pages have no product prefix. Check the actual first model excerpt in both layouts."""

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


async def render(root, case):
    weights = case["weights"]
    hits = await wiki.search(
        root, list(weights), ToolContext(cwd=str(root)), None, weights=weights, query=case["question"]
    )
    return wiki.reference(
        {"status": "ready", "keywords": list(weights), "hits": hits}, root, counter=TokenCounter(), max_tokens=1200
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("case", CASES.values(), ids=CASES.keys())
async def test_visible_anchored_answer(case):
    root = wiki.get_iac_code_application_root() / "knowledge"
    index = wiki.wiki_index.load(root)
    assert index is not None
    anchors = {n for entries in index.postings.values() for path, n, _ in entries if path == case["page"]}
    block = await render(root, case)
    page = ""
    for line in block.splitlines():
        if line.startswith("# knowledge://"):
            page = line.removeprefix("# knowledge://")
        elif page == case["page"] and (m := re.match(r"^- (\d+): (.*)", line)):
            if int(m[1]) in anchors and case["answer"] in html.unescape(m[2]).replace("**", ""):
                return
    pytest.fail(f"No indexed answer in model context for {case['question']}")


@pytest.fixture(scope="module")
def packaged(tmp_path_factory):
    package = wiki.get_iac_code_application_root()
    staged = tmp_path_factory.mktemp("wordpress-wiki")
    for name in ("knowledge", "wiki_index"):
        shutil.copytree(package / name, staged / name)
    wiki.wiki_index.build_bundle(staged)
    return staged / "knowledge"


@pytest.mark.asyncio
@pytest.mark.parametrize("case", CASES.values(), ids=CASES.keys())
async def test_packaged_excerpt(case, packaged, monkeypatch):
    monkeypatch.setattr("iac_code.tools.path_safety.get_iac_code_application_root", lambda: packaged.parent)
    with monkeypatch.context() as source:
        source.setattr(wiki.wiki_index, "bundle_path", lambda root: None)
        assert wiki.wiki_index.load(packaged) is not None
        expected = await render(packaged, case)
    assert wiki.wiki_index.packaged_index(packaged) is not None
    assert await render(packaged, case) == expected
