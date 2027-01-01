"""Offline contracts for the generated Wiki index and source-only excerpts."""

import asyncio
import json
import zipfile
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from iac_code.services import wiki_auto_search as search
from iac_code.services import wiki_index
from iac_code.tools.base import ToolContext
from scripts import generate_wiki_index as build


def record(text, topic="银河系", intent="换颜色", weight=2):
    raw = {
        "keywords": {topic: 2},
        "sections": [{"line": 2, "keywords": {intent: weight}}],
    }
    return build.parse(text, json.dumps(raw))


def test_packaged_wiki_index_is_complete_and_current(monkeypatch):
    monkeypatch.setattr("sys.argv", ["generate_wiki_index.py", "--check"])
    monkeypatch.setattr(build, "provider", lambda *_: pytest.fail("offline check opened a provider"))
    build.main()
    idx = wiki_index.load(build.ROOT)
    assert idx and idx.digests.keys() == build.sources(build.ROOT).keys()


@pytest.mark.asyncio
async def test_incremental_generation_only_sends_unique_changes_and_keeps_successes():
    previous = "# Topic\nExisting"
    new = "# Topic\nNew"
    cached = {build.digest(previous): record(previous)}
    store = {}
    complete = AsyncMock(side_effect=[json.dumps(record(new)), '{"aliases":[]}', json.dumps(record(new))])
    result = await build.generate(
        {"moved.md": previous, "one.md": new, "copy.md": new}, cached, complete, 2, store.__setitem__
    )
    assert complete.await_args_list[0].args == ("1 # Topic\n2 New", build.PROMPT)
    assert [call.args[1] for call in complete.await_args_list] == [
        build.PROMPT,
        build.TOPIC_PROMPT,
        build.DELTA_PROMPT,
    ]
    assert store == {build.digest(new): result["one.md"]}
    assert result["copy.md"] == result["one.md"]
    assert result["moved.md"] == record(previous)


def indexed(text, *lines):
    entries = [{"line": n, "keywords": {f"原词{n}": 1.5}} for n in lines]
    return build.parse(text, json.dumps({"keywords": {"原主题": 2}, "sections": entries}))


@pytest.mark.asyncio
async def test_enrichment_preserves_existing_weights_and_indexes_uncovered_answers():
    text = "# Book\n## One\nFirst\n## Two\nSecond\n[Next](knowledge://next.md)"
    original = indexed(text, 3)
    complete = AsyncMock(
        side_effect=[
            '{"aliases":["原主题","通称"]}',
            '{"sections":[{"line":3,"keywords":{"原词3":2,"怎么换色":2}},{"line":5,"keywords":{"换背景":2}}]}',
        ]
    )
    result = await build.index_page(text, original, complete, enrich=True)
    payload = json.loads(complete.await_args_list[1].args[0])
    assert [(row["headings"], row["existing"]) for row in payload] == [
        (["Book", "One"], ["原词3"]),
        (["Book", "Two"], []),
    ]
    assert result["keywords"] == {"原主题": 2, "通称": 1.5}
    assert result["sections"] == [
        {"line": 3, "keywords": {"原词3": 1.5, "怎么换色": 2}},
        {"line": 5, "keywords": {"换背景": 2}},
    ]
    assert original == indexed(text, 3)
    assert await build.index_page(text, result, complete) == result
    assert complete.await_count == 2


def test_section_batching_preserves_boundaries_and_splits_oversized_sections(monkeypatch):
    monkeypatch.setattr(build, "SECTION_BATCH_SIZE", 3)
    rows = [{"line": i, "headings": [h]} for i, h in enumerate("AABBBCCCCD")]
    batches = list(build.section_batches(rows))
    assert [len(batch) for batch in batches] == [2, 3, 3, 2]
    assert [row for batch in batches for row in batch] == rows


@pytest.mark.asyncio
async def test_failed_batch_is_split_and_validated_before_merging():
    complete = AsyncMock(
        side_effect=[
            '{"sections":[{"line":1,"keywords":{"不完整":2}}]}',
            '{"sections":[{"line":1,"keywords":{"首行":2}}]}',
            '{"sections":[{"line":2,"keywords":{}}]}',
        ]
    )
    assert await build.complete_batch([{"line": 1}, {"line": 2}], complete) == {1: {"首行": 2}}
    assert complete.await_count == 3


@pytest.mark.asyncio
async def test_delta_only_sends_new_and_edited_lines_and_preserves_unselected_text():
    original = indexed("# Guide\nKeep\nIgnore\nRemove\nEdit", 2, 4, 5)
    text = "# Guide\nNew\nIgnore\nEdited\nKeep"
    complete = AsyncMock(
        return_value=json.dumps(
            {
                "sections": [
                    {"line": 4, "keywords": {"改过的词": 2}},
                    {"line": 2, "keywords": {"新增": 1.1}},
                ]
            }
        )
    )
    result = await build.index_page(text, original, complete)
    assert complete.await_args is not None
    payload, prompt = complete.await_args.args
    assert prompt == build.DELTA_PROMPT
    assert json.loads(payload) == [
        {"headings": ["Guide"], "line": 2, "text": "New"},
        {"headings": ["Guide"], "line": 4, "text": "Edited"},
    ]
    assert result["keywords"] == original["keywords"]
    assert result["sections"] == [
        {"line": 2, "keywords": {"新增": 1.1}},
        {"line": 4, "keywords": {"改过的词": 2}},
        {"line": 5, "keywords": {"原词2": 1.5}},
    ]
    build.validate({"a": text}, {"a": result}, {})
    result["line_ids"]["2"] = "bad"
    with pytest.raises(ValueError, match="Stale"):
        build.validate({"a": text}, {"a": result}, {})


@pytest.mark.asyncio
async def test_reorder_and_deletion_keep_duplicates_separate_without_a_model():
    original = indexed("# Doc\n## One\nSame\nDelete\n## Two\nSame\nSame", 3, 4, 6, 7)
    text = "# Doc\n\n## Two\nSame\nSame\n## One\nSame"
    complete = AsyncMock()
    result = await build.index_page(text, original, complete)
    complete.assert_not_awaited()
    assert result["sections"] == [
        {"line": 4, "keywords": {"原词6": 1.5}},
        {"line": 5, "keywords": {"原词7": 1.5}},
        {"line": 7, "keywords": {"原词3": 1.5}},
    ]


@pytest.mark.asyncio
async def test_delta_distinguishes_topic_change_and_allows_explicit_non_knowledge():
    original = indexed("# Doc\nUnchanged\n## One\nSame", 2, 4)
    complete = AsyncMock(return_value='{"sections":[{"line":4,"keywords":{}}]}')
    result = await build.index_page("# Doc\nUnchanged\n## Two\nSame", original, complete)
    assert complete.await_args is not None
    assert json.loads(complete.await_args.args[0]) == [{"headings": ["Doc", "Two"], "line": 4, "text": "Same"}]
    assert result["sections"] == original["sections"][:1]


@pytest.mark.asyncio
@pytest.mark.parametrize("numbers", [[], [2], [3, 3], [3, 99], [True]])
async def test_delta_rejects_missing_duplicate_or_unrequested_lines(numbers):
    original = indexed("# Topic\nKeep", 2)
    complete = AsyncMock(return_value=json.dumps({"sections": [{"line": n, "keywords": {}} for n in numbers]}))
    with pytest.raises(ValueError, match="incremental anchor"):
        await build.index_page("# Topic\nKeep\nNew", original, complete)


@pytest.mark.asyncio
async def test_multiple_batches_accumulate_beyond_full_response_limit():
    original = indexed("# Doc\nKeep", 2)
    text = "# Doc\nKeep\n" + "\n".join(f"Rule {i}" for i in range(25))

    async def complete(payload, prompt):
        assert prompt == build.DELTA_PROMPT
        rows = json.loads(payload)
        assert 0 < len(rows) <= build.SECTION_BATCH_SIZE
        return json.dumps({"sections": [{"line": r["line"], "keywords": {"新词": 2}} for r in rows]})

    result = await build.index_page(text, original, complete)
    assert [s["line"] for s in result["sections"]] == list(range(2, 28))
    build.validate({"a": text}, {"a": result}, {})


def confirm(item):
    review = item["review"]
    for name in ("coverage", "user_wording", "intent_and_constraints", "specificity"):
        assert review[name] is False
        review[name] = True


def test_cli_bootstrap_move_delete_and_check_are_offline(tmp_path, monkeypatch):
    root, index = tmp_path / "wiki", tmp_path / "index"
    root.mkdir()
    monkeypatch.setattr(build, "ROOT", root)
    monkeypatch.setattr(build, "INDEX", index)
    monkeypatch.setattr(build, "provider", lambda *_: pytest.fail("should be offline"))
    args = ["generate_wiki_index.py", "--cache", str(tmp_path / "cache")]

    def sync_without_semantic_changes():
        before = set((tmp_path / "cache").glob("review-*.json"))
        monkeypatch.setattr("sys.argv", [*args, "--batch"])
        build.main()
        (draft,) = set((tmp_path / "cache").glob("review-*.json")) - before
        monkeypatch.setattr("sys.argv", [*args, "--apply", str(draft)])
        build.main()

    file = root / "a.md"
    text = "# Doc\nKeep\nRemove"
    file.write_text(text, encoding="utf-8")
    meta = build.version("demo", "demo")
    meta.pop("delta_prompt_sha256")
    doc = indexed(text, 2, 3)
    doc.pop("line_ids")
    build.publish(index, meta, {file.name: doc}, {file.name: text})
    (index / "overrides.json").write_text("{}", encoding="utf-8")
    sync_without_semantic_changes()
    file.write_text("# Doc\n\nKeep", encoding="utf-8")
    sync_without_semantic_changes()
    file.rename(root / "b.md")
    sync_without_semantic_changes()
    result = json.loads((index / "documents.json").read_text(encoding="utf-8"))
    assert result["documents"]["b.md"]["sections"] == [{"line": 3, "keywords": {"原词2": 1.5}}]
    monkeypatch.setattr("sys.argv", [*args, "--check"])
    build.main()


def test_prompt_upgrade_backfills_once_without_replacing_the_previous_index(tmp_path, monkeypatch):
    root, index = tmp_path / "wiki", tmp_path / "index"
    root.mkdir()
    monkeypatch.setattr(build, "ROOT", root)
    monkeypatch.setattr(build, "INDEX", index)
    args = ["generate_wiki_index.py", "--cache", str(tmp_path / "cache")]
    monkeypatch.setattr("sys.argv", [*args, "--batch"])
    text = "# Title\nOld\nUnindexed"
    (root / "doc.md").write_text(text, encoding="utf-8")
    version = {**build.version("demo", "demo"), "delta_prompt_sha256": "previous"}
    build.publish(index, version, {"doc.md": indexed(text, 2)}, {"doc.md": text})
    (index / "overrides.json").write_text("{}", encoding="utf-8")
    complete = AsyncMock(
        side_effect=[
            '{"aliases":["别名"]}',
            '{"sections":[{"line":2,"keywords":{}},{"line":3,"keywords":{"新词":2}}]}',
        ]
    )
    monkeypatch.setattr(build, "provider", lambda *_: complete)
    previous = (index / "documents.json").read_bytes()
    build.main()
    assert (index / "documents.json").read_bytes() == previous
    (draft,) = (tmp_path / "cache").glob("review-*.json")
    monkeypatch.setattr(build, "provider", lambda *_: pytest.fail("upgrade repeated"))
    monkeypatch.setattr("sys.argv", [*args, "--apply", str(draft)])
    with pytest.raises(SystemExit):
        build.main()
    monkeypatch.setattr("sys.argv", [*args, "--review", str(draft)])
    build.main()
    pending = json.loads(draft.read_text(encoding="utf-8"))
    page = pending["documents"]["doc.md"]
    assert "review" not in page["sections"][0]
    confirm(page)
    confirm(page["sections"][1])
    draft.write_text(build.encode(pending), encoding="utf-8")
    monkeypatch.setattr("sys.argv", [*args, "--apply", str(draft)])
    build.main()
    result = json.loads((index / "documents.json").read_text(encoding="utf-8"))
    doc = result["documents"]["doc.md"]
    assert doc["keywords"] == {"原主题": 2, "别名": 1.5}
    assert doc["sections"] == [{"line": 2, "keywords": {"原词2": 1.5}}, {"line": 3, "keywords": {"新词": 2}}]
    monkeypatch.setattr("sys.argv", [*args, "--batch"])
    build.main()


def test_agent_review_cli_never_uses_the_batch_provider_or_cache(tmp_path, monkeypatch):
    root, index, cache = (tmp_path / name for name in ("wiki", "index", "cache"))
    root.mkdir()
    monkeypatch.setattr(build, "ROOT", root)
    monkeypatch.setattr(build, "INDEX", index)
    monkeypatch.setattr(build, "provider", lambda *_: pytest.fail("unexpected provider call"))
    before = {"a.md": "# A\nKeep\nReplace", "removed.md": "# B\nGone"}
    previous = {"a.md": indexed(before["a.md"], 2, 3), "removed.md": indexed(before["removed.md"], 2)}
    version = build.version("batch-model", "batch-provider")
    build.publish(index, version, previous, before)
    (index / "overrides.json").write_text("{}", encoding="utf-8")
    source = "# A\nNew\nKeep\n## More\nEdited"
    (root / "a.md").write_text(source, encoding="utf-8")
    (root / "copy.md").write_text(source, encoding="utf-8")
    (root / "new.md").write_text("# C\nAnswer\nNavigation", encoding="utf-8")
    batch_result = cache / build.digest(build.encode(version)) / (build.digest(source) + ".json")
    build.write_atomic(batch_result, build.encode(indexed(source, 2)))

    def run(*args):
        monkeypatch.setattr("sys.argv", ["generate_wiki_index.py", "--cache", str(cache), *args])
        build.main()

    run()
    (draft_path,) = cache.glob("review-*.json")
    draft = json.loads(draft_path.read_text(encoding="utf-8"))
    pages = draft["documents"]
    assert pages.keys() == {"a.md", "new.md"}
    assert pages["a.md"]["keywords"] == {"原主题": 2}
    assert pages["a.md"]["sections"] == [
        {"line": 2, "headings": ["A"], "text": "New", "keywords": None},
        {"line": 5, "headings": ["A", "More"], "text": "Edited", "keywords": None},
    ]
    pages["a.md"]["sections"][0]["keywords"] = {"用户说法": 2}
    pages["a.md"]["sections"][1]["keywords"] = {"操作目的": 1.5}
    assert pages["new.md"]["keywords"] is None
    pages["new.md"]["keywords"] = {"新主题": 2}
    pages["new.md"]["sections"][0]["keywords"] = {"别称": 1.5, "review": 1.5}
    draft_path.write_text(build.encode(draft), encoding="utf-8")
    run("--prepare")
    assert json.loads(draft_path.read_text(encoding="utf-8")) == draft
    original = (index / "documents.json").read_bytes()
    with pytest.raises(SystemExit):
        run("--review", str(draft_path))  # A null keyword field is unfinished.
    assert (index / "documents.json").read_bytes() == original
    pages["new.md"]["sections"][1]["keywords"] = {}
    draft_path.write_text(build.encode(draft), encoding="utf-8")
    with pytest.raises(SystemExit):
        run("--apply", str(draft_path))
    run("--review", str(draft_path))
    reviewed = json.loads(draft_path.read_text(encoding="utf-8"))
    pages = reviewed["documents"]
    assert "review" not in pages["a.md"]  # Unchanged topic.
    confirm(pages["new.md"])
    for row in pages["a.md"]["sections"] + pages["new.md"]["sections"][:1]:
        confirm(row)
    draft_path.write_text(build.encode(reviewed), encoding="utf-8")
    with pytest.raises(SystemExit):
        run("--apply", str(draft_path))  # An empty keyword map must also be reviewed.
    assert (index / "documents.json").read_bytes() == original
    confirm(pages["new.md"]["sections"][1])
    draft_path.write_text(build.encode(reviewed), encoding="utf-8")
    run("--apply", str(draft_path))
    run("--check")
    result = json.loads((index / "documents.json").read_text(encoding="utf-8"))
    docs = result["documents"]
    assert result["version"] == version
    # "review" itself is a valid search term. Only the draft's checklist must stay local.
    assert all("review" not in item for doc in docs.values() for item in (doc, *doc["sections"]))
    assert docs.keys() == {"a.md", "copy.md", "new.md"}
    assert docs["a.md"] == docs["copy.md"]
    assert docs["a.md"]["sections"] == [
        {"line": 2, "keywords": {"用户说法": 2}},
        {"line": 3, "keywords": {"原词2": 1.5}},
        {"line": 5, "keywords": {"操作目的": 1.5}},
    ]
    assert docs["new.md"]["sections"] == [{"line": 2, "keywords": {"别称": 1.5, "review": 1.5}}]
    with pytest.raises(SystemExit):
        run("--apply", str(draft_path))  # Already published.
    with pytest.raises(SystemExit):
        run("--provider", "other")


@pytest.mark.parametrize("change", ["source", "index", "line", "text", "extra", "missing", "weight"])
def test_agent_review_rejects_stale_or_invalid_edits(change):
    pages = {"doc.md": "# Topic\nAnswer"}
    current = {}
    draft, _ = build.prepare_review(pages, current)
    page = draft["documents"]["doc.md"]
    page["keywords"] = {"通俗名称": 2}
    row = page["sections"][0]
    row["keywords"] = {"操作目标": 2}
    if change == "source":
        pages["doc.md"] += "\nMore"
    elif change == "index":
        current["version"] = build.version("new", "provider")
    elif change == "line":
        row["line"] = 5
    elif change == "text":
        row["text"] = "Different"
    elif change == "extra":
        page["sections"].append(row)
    elif change == "missing":
        page["sections"].clear()
    elif change == "weight":
        row["keywords"]["操作目标"] = 10
    expected, docs = build.prepare_review(pages, current)
    with pytest.raises(ValueError):
        build.apply_review(expected, draft, docs, prepare_checks=True)


@pytest.mark.parametrize("field", ["coverage", "user_wording", "intent_and_constraints", "specificity"])
def test_every_semantic_check_requires_explicit_confirmation(field):
    pages = {"a.md": "# Topic\nAnswer"}
    current = {"documents": {"a.md": indexed("# Topic\nAnswer", 2)}}
    pages["a.md"] += "\nAddition"
    draft, _ = build.prepare_review(pages, current)
    row = draft["documents"]["a.md"]["sections"][0]
    row["keywords"] = {"用户问法": 2}
    expected, docs = build.prepare_review(pages, current)
    build.apply_review(expected, draft, docs, prepare_checks=True)
    confirm(row)
    row["review"][field] = 1
    expected, docs = build.prepare_review(pages, current)
    with pytest.raises(ValueError, match=field):
        build.apply_review(expected, draft, docs)


def test_review_tracks_edited_terms_weights_and_location_without_resetting_other_checks():
    pages = {"a.md": "# Topic\nFirst\nSecond"}
    draft, _ = build.prepare_review(pages, {})
    page = draft["documents"]["a.md"]
    first, second = page["sections"]
    for item in (page, first, second):
        item["keywords"] = {"短语": 2}

    def process(*, refresh=False):
        expected, docs = build.prepare_review(pages, {})
        build.apply_review(expected, draft, docs, prepare_checks=refresh)

    process(refresh=True)
    for item in (page, first, second):
        confirm(item)
    process()
    previous = deepcopy(second["review"])
    second["review"] = first["review"]
    with pytest.raises(ValueError, match="stale semantic review"):
        process()
    second["review"] = previous
    first["keywords"]["短语"] = 1.5
    with pytest.raises(ValueError, match="stale semantic review"):
        process()
    process(refresh=True)
    assert second["review"] == previous
    confirm(first)
    process()
    page["keywords"]["新别称"] = 1.5
    with pytest.raises(ValueError, match="stale semantic review"):
        process()


def test_reordering_and_deleting_rows_needs_no_review_but_editing_the_topic_does():
    current = {"documents": {"a.md": indexed("# Topic\nFirst\nSecond\nThird", 2, 3, 4)}}
    pages = {"a.md": "# Topic\nThird\nFirst"}
    expected, docs = build.prepare_review(pages, current)
    draft = deepcopy(expected)
    build.apply_review(expected, draft, docs)
    assert docs["a.md"]["sections"] == [
        {"line": 2, "keywords": {"原词4": 1.5}},
        {"line": 3, "keywords": {"原词2": 1.5}},
    ]
    draft["documents"]["a.md"]["keywords"] = {"新主题": 2}
    with pytest.raises(ValueError, match="semantic review"):
        build.apply_review(expected, draft, docs)


def test_cached_batch_still_needs_review_before_publication(tmp_path, monkeypatch):
    root, index, cache = (tmp_path / name for name in ("wiki", "index", "cache"))
    root.mkdir()
    monkeypatch.setattr(build, "ROOT", root)
    monkeypatch.setattr(build, "INDEX", index)
    monkeypatch.setattr(build, "provider", lambda *_: pytest.fail("cache hit should stay offline"))
    version = build.version("demo", "demo")
    source = "# Doc\nKeep"
    build.publish(index, version, {"a.md": indexed(source, 2)}, {"a.md": source})
    (index / "overrides.json").write_text("{}", encoding="utf-8")
    original = (index / "documents.json").read_bytes()
    updated = source + "\nAdded"
    (root / "a.md").write_text(updated, encoding="utf-8")
    cached = cache / build.digest(build.encode(version)) / (build.digest(updated) + ".json")
    build.write_atomic(cached, build.encode(indexed(updated, 2, 3)))
    args = ["generate_wiki_index.py", "--cache", str(cache)]
    monkeypatch.setattr("sys.argv", [*args, "--batch"])
    build.main()
    (draft,) = cache.glob("review-*.json")
    monkeypatch.setattr("sys.argv", [*args, "--review", str(draft)])
    build.main()
    page = json.loads(draft.read_text(encoding="utf-8"))["documents"]["a.md"]
    assert "review" not in page
    (row,) = page["sections"]
    assert row["line"] == 3 and row["review"]["coverage"] is False
    monkeypatch.setattr("sys.argv", [*args, "--apply", str(draft)])
    with pytest.raises(SystemExit):
        build.main()
    assert (index / "documents.json").read_bytes() == original


def test_common_terms_require_document_and_directory_spread():
    pages = {f"topic{i}/a.md": "通用词 shared unique" for i in range(20)}
    pages.update({f"other/{i}.md": "localized localized shared" for i in range(20)})
    terms = build.common_terms(pages)
    assert 0 < terms["shared"] < terms["通用词"] < 1
    assert "localized" not in terms and "用词" not in terms


def test_short_subject_needs_two_independent_aliases_and_long_phrases_are_searchable():
    doc = record("# Topic\nAnswer", "云相册", "自动整理相片规则")
    doc["keywords"]["相册空间"] = 1.5
    index = wiki_index.WikiIndex({"guide.md": doc}, {}, {})
    assert "相册" in index.subjects
    assert "空间" not in index.subjects
    assert "相册" not in wiki_index._short_subjects({"相册里的相册": 2})
    assert index.matches({"自动整理相片": 1})["guide.md"][2] == {"自动整理相片": 1.5}


def test_inferred_fragments_need_a_documented_phrase_but_explicit_short_keys_do_not():
    doc = record("# Guide\nFirst\nSecond", "相册管理", "照片分类")
    doc["sections"].append({"line": 3, "keywords": {"照片归档": 1.5}})
    index = wiki_index.WikiIndex({"guide.md": doc}, {}, {})
    assert search._query_terms(index, {"照片曝光": 1}, "照片曝光是什么") == {"照片曝光": 1}
    assert "照片" in search._query_terms(index, {"照片整理": 1}, "相册管理里如何做照片整理")
    assert "照片" in search._query_terms(index, {"照片": 1}, "照片")


@pytest.mark.asyncio
async def test_short_terms_still_match_alone_or_as_documented_keywords(tmp_path, monkeypatch):
    text = "# Guide\n照片归档后自动备份"
    (tmp_path / "guide.md").write_text(text, encoding="utf-8")
    doc = record(text, "相册管理", "归档")
    idx = wiki_index.WikiIndex({"guide.md": doc}, {}, {})
    monkeypatch.setattr(wiki_index, "load", lambda _: idx)
    context = ToolContext(cwd=str(tmp_path))
    assert await search.search(tmp_path, ["照片"], context, None, query="照片")
    assert await search.search(tmp_path, ["照片", "备份"], context, None, query="照片怎么备份")
    assert await search.search(tmp_path, ["新功能", "归档"], context, None, query="新功能如何归档")
    assert await search.search(tmp_path, ["照片归档", "区别"], context, None, query="照片归档有何区别")


@pytest.mark.asyncio
async def test_overlapping_aliases_score_once_and_short_phrases_still_work_alone(tmp_path, monkeypatch):
    text = "# Guide\nFirst\nSecond"
    doc = record(text, "文档", "自动调亮", 2)
    doc["sections"][0]["keywords"].update({"调亮": 1.5, "自动调": 1.5})
    doc["sections"].append({"line": 3, "keywords": {"调亮": 1.5}})
    (tmp_path / "guide.md").write_text(text, encoding="utf-8")
    idx = wiki_index.WikiIndex({"guide.md": doc}, {}, {})
    monkeypatch.setattr(wiki_index, "load", lambda _: idx)
    weights = {"自动调亮": 1, "调亮": 0.8, "自动调": 0.8}
    hits = await search.search(tmp_path, list(weights), ToolContext(cwd=str(tmp_path)), None, weights=weights)
    assert [(line["number"], line["score"]) for line in hits[0]["lines"]] == [(2, 2), (3, 1.2)]
    assert not search._containing_terms({"net": 1, "network": 1})["net"]


def test_tied_repeated_matches_prefer_the_complete_phrase_over_the_file_name():
    def candidate(path, scores):
        return search._Candidate(path, 2, "body", {}, scores, True, None, 0)

    items = [
        candidate("a.md", {"调亮": 1}),
        candidate("b.md", {"自动调亮": 1}),
        candidate("c.md", {"自动调亮": 2}),
        candidate("d.md", {"调亮": 2}),
    ]
    selected = search._select_lines(items, {"调亮": 1, "自动调亮": 1}, True)
    assert [item.path for item, _ in selected] == ["c.md", "d.md", "b.md", "a.md"]


def test_stale_overrides_cannot_retarget_new_content():
    text = "# Guide\nUse the switch."
    docs = {"one.md": record(text)}
    overrides = {"one.md": {"sha256": build.digest(text), "terms": {"2": {"换颜色": 0, "换皮肤": 1.75}}}}
    build.validate({"one.md": text}, docs, overrides)
    idx = wiki_index.WikiIndex(docs, {}, overrides)
    assert idx.matches({"换颜色": 1}) == {}
    assert idx.matches({"换皮肤": 1})["one.md"][2] == {"换皮肤": 1.75}
    overrides["one.md"]["sha256"] = "stale"
    assert not wiki_index.WikiIndex(docs, {}, overrides).matches({"换皮肤": 1})
    with pytest.raises(ValueError, match="overrides"):
        build.validate({"one.md": text}, docs, overrides)


@pytest.mark.asyncio
async def test_natural_alias_can_find_a_source_only_rule_but_never_stale_text(monkeypatch, tmp_path):
    page = tmp_path / "one.md"
    source = "# Galaxy\nUse the palette."
    page.write_text(source, encoding="utf-8")
    idx = wiki_index.WikiIndex({"one.md": record(source)}, {}, {})
    monkeypatch.setattr(wiki_index, "load", lambda _: idx)
    context = ToolContext(cwd=str(tmp_path))
    hits = await search.search(tmp_path, ["换颜色"], context, None, query="银河系可以换颜色吗")
    assert hits[0]["lines"] == [{"number": 2, "score": 2.3, "text": "Use the palette."}]
    page.write_text("# Galaxy\nDifferent advice.", encoding="utf-8")
    assert not await search.search(tmp_path, ["换颜色"], context, None, query="银河系可以换颜色吗")
    assert await search.search(tmp_path, ["Different"], context, None)


@pytest.mark.asyncio
async def test_permission_denial_does_not_allow_the_index_to_read_pages(monkeypatch, tmp_path):
    page = tmp_path / "one.md"
    source = "# Book\nDo not read."
    page.write_text(source, encoding="utf-8")
    idx = wiki_index.WikiIndex({"one.md": record(source)}, {}, {})
    monkeypatch.setattr(wiki_index, "load", lambda _: idx)
    denied = AsyncMock(return_value=SimpleNamespace(behavior="deny"))
    monkeypatch.setattr(search.GrepTool, "check_permissions", denied)
    monkeypatch.setattr(Path, "read_text", lambda *_a, **_kw: pytest.fail("read denied file"))
    assert not await search.search(tmp_path, ["换颜色"], ToolContext(cwd=str(tmp_path)), None)
    assert not idx.anchors(tmp_path, {"换颜色": 1}, lambda _: False)


@pytest.mark.asyncio
async def test_only_best_matching_line_receives_weight_and_short_rule_is_whole(monkeypatch, tmp_path):
    rule = "青空的换颜色功能。" + "说明文字" * 26 + "需先重启。"
    source = f"# 青空\n{rule}\n换颜色"
    doc = record(source, "青空", "换颜色")
    doc["sections"].append({"line": 3, "keywords": {"换颜色": 1.1}})
    (tmp_path / "book.md").write_text(source, encoding="utf-8")
    idx = wiki_index.WikiIndex({"book.md": doc}, {}, {})
    monkeypatch.setattr(wiki_index, "load", lambda _: idx)
    hits = await search.search(
        tmp_path, ["青空", "换颜色"], ToolContext(cwd=str(tmp_path)), None, query="青空怎么换颜色"
    )
    lines = {item["number"]: item for item in hits[0]["lines"]}
    assert lines[2]["score"] > 2 and lines[3]["score"] <= 1
    assert lines[2]["text"].replace("**", "") == rule


def test_fenced_examples_are_excluded_and_expansion_is_bounded():
    source = "# Demo\nRule"
    docs = {f"{i}.md": record(source, f"Ab{i}") for i in range(100)}
    index = wiki_index.WikiIndex(docs, {}, {})
    query = " ".join(f"Ab{i}" for i in range(100))
    local = search._query_terms(index, {"Demo": 1}, query)
    assert len(local) == 1 + search.MAX_KEYWORDS
    assert wiki_index.question_text("Example\n\x60\x60\x60yaml\n" + query) == "Example\n"
    assert not index.phrases("brAb23")


@pytest.fixture
def packaged_wiki(tmp_path, monkeypatch):
    root = tmp_path / "knowledge"
    directory = tmp_path / "wiki_index"
    root.mkdir()
    text = "# Galaxy\nUse the palette.\nALIYUN::Demo::Page.Color is optional."
    pages = {"guide.md": text, "other.md": "# Other\nBackground"}
    for name, content in pages.items():
        (root / name).write_text(content, encoding="utf-8")
    docs = {"guide.md": record(text), "other.md": record(pages["other.md"], "相册", "自动换背景")}
    build.publish(directory, build.version("demo", "demo"), docs, pages)
    (directory / "overrides.json").write_text("{}", encoding="utf-8")
    monkeypatch.setattr("iac_code.tools.path_safety.get_iac_code_application_root", lambda: tmp_path)
    return root


@pytest.mark.parametrize("bundle", [False, True])
def test_fast_search_uses_only_warm_explicit_anchors_and_verified_files(packaged_wiki, monkeypatch, bundle):
    root = packaged_wiki
    if bundle:
        wiki_index.build_bundle(root.parent)
    assert not search._fast_search(root, "换颜色", None)
    assert wiki_index.load(root, warm_only=True) is None
    index = wiki_index.load(root)
    assert index is not None
    monkeypatch.setattr(wiki_index._Corpus, "scan", lambda *args: pytest.fail("unexpected corpus scan"))
    assert not search._fast_search(root, "自动换", None)  # Generated alias only
    assert not search._fast_search(root, "示例\n```\n换颜色\n```", None)
    assert search._fast_search(root, "银河系", None)[0]["lines"][0]["text"] == "# Galaxy"
    hits = search._fast_search(root, "银河系如何换颜色？", None)
    assert [hit["path"] for hit in hits] == ["guide.md"]
    assert hits[0]["lines"] == [{"number": 2, "score": 2, "text": "Use the palette."}]
    if bundle:
        assert "lines" not in vars(index.corpus)
    with monkeypatch.context() as denied:
        denied.setattr(search, "_allowed", lambda path, _: path == root)
        assert not search._fast_search(root, "换颜色", None)
    (root / "guide.md").write_text("# Galaxy\nUnindexed replacement.", encoding="utf-8")
    assert not search._fast_search(root, "换颜色", None)


def test_fast_search_filters_phrases_and_individual_postings(packaged_wiki, monkeypatch):
    root = packaged_wiki
    docs = {
        "guide.md": record((root / "guide.md").read_text(encoding="utf-8"), "Galaxy", "换颜色"),
        "other.md": record((root / "other.md").read_text(encoding="utf-8"), "Galaxy Tools", "换颜色方案"),
    }
    docs["guide.md"]["sections"][0]["keywords"].update({"部署": 2, "服务": 2, "模板": 2})
    overrides = {"guide.md": {"sha256": docs["guide.md"]["sha256"], "terms": {"2": {"改配色": 2}}}}
    index = wiki_index.WikiIndex(docs, {"部署": 0.2, "服务": 0.8}, overrides)
    monkeypatch.setattr(wiki_index, "load", lambda *a, **kw: index)
    assert not search._fast_search(root, "部署服务模板 GalaxyX tools", None)
    assert set(index.matches({"换颜色": 1, "galaxy": 1})) == set(docs)
    assert set(index.matches({"换颜色": 1, "galaxy": 1}, explicit_only=True)) == {"guide.md"}
    assert search._fast_search(root, "改配色", None)[0]["lines"][0]["number"] == 2
    hits = search._fast_search(root, "Galaxy Tools 换颜色方案", None)
    assert [(hit["path"], hit["matched_terms"]) for hit in hits] == [("other.md", ["galaxy tools", "换颜色方案"])]


def test_fast_search_leaves_ambiguous_or_weak_matches_to_the_full_search(packaged_wiki, monkeypatch):
    root = packaged_wiki
    docs = {
        "guide.md": record((root / "guide.md").read_text(encoding="utf-8"), "Galaxy", "换颜色"),
        "other.md": record((root / "other.md").read_text(encoding="utf-8"), "Galaxy", "换背景"),
    }
    docs["guide.md"]["sections"][0]["keywords"]["工具"] = 1.5
    docs["other.md"]["keywords"].update({"用户": 2, "授权": 2})
    index = wiki_index.WikiIndex(docs, {"用户": 0.8, "授权": 0.7}, {})
    monkeypatch.setattr(wiki_index, "load", lambda *a, **kw: index)
    assert not search._fast_search(root, "Galaxy", None)
    assert not search._fast_search(root, "使用什么工具？", None)
    assert not search._fast_search(root, "用户授权", None)
    hits = search._fast_search(root, "Galaxy 换颜色", None)
    assert [hit["path"] for hit in hits] == ["guide.md"]


def test_bundle_is_deterministic_lazy_and_equivalent(packaged_wiki, monkeypatch):
    root = packaged_wiki
    original = wiki_index.load(root)
    path = wiki_index.build_bundle(root.parent)
    assert path == wiki_index.build_bundle(root.parent)
    reads = []
    read = Path.read_bytes

    def observe(file):
        reads.append(file)
        return read(file)

    monkeypatch.setattr(Path, "read_bytes", observe)
    monkeypatch.setattr(Path, "rglob", lambda *_: pytest.fail("fingerprint traversed packaged Wiki"))
    monkeypatch.setattr(wiki_index, "_from_json", lambda *_: pytest.fail("rebuilt postings at runtime"))
    assert search.corpus_fingerprint(root) == path.stem.removeprefix("search-")
    assert not reads
    index = wiki_index.load(root)
    assert index is wiki_index.load(root) and index.corpus is not None
    assert dict(index.postings) == dict(original.postings)
    assert index.matches({"未知": 1, "自动换": 1}) == original.matches({"未知": 1, "自动换": 1})
    assert index.phrases("银河系怎么换颜色") == original.phrases("银河系怎么换颜色")
    assert index.digests == original.digests
    assert index.subjects == original.subjects
    assert index.common == original.common
    assert reads == [path]


@pytest.mark.asyncio
async def test_a2a_warms_snapshot_once_and_defers_keyword_buckets(packaged_wiki, monkeypatch):
    from iac_code.a2a import warmup

    root = packaged_wiki
    wiki_index.build_bundle(root.parent)
    monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", "true")
    entries = []
    read = zipfile.ZipFile.read

    def observe(archive, name, *args, **kwargs):
        entries.append(name)
        return read(archive, name, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, "read", observe)
    await asyncio.to_thread(warmup._warmup_wiki)
    await asyncio.to_thread(warmup._warmup_wiki)
    assert entries == ["meta", "corpus"]
    hits = await search.search(root, ["换颜色"], ToolContext(cwd=str(root)), None)
    assert hits[0]["path"] == "guide.md"
    assert len(entries) > 2 and all(name.isdigit() for name in entries[2:])
    (root / "guide.md").write_text("# Edited", encoding="utf-8")
    assert not await search.search(root, ["换颜色"], ToolContext(cwd=str(root)), None)


def test_bundle_detects_stale_inputs_replaces_previous_and_falls_back(packaged_wiki):
    root = packaged_wiki
    first = wiki_index.build_bundle(root.parent)
    old = search.corpus_fingerprint(root)
    directory = first.parent
    (directory / "common_terms.json").write_text('{"palette":0.5}', encoding="utf-8")
    second = wiki_index.build_bundle(root.parent)
    assert not first.exists() and search.corpus_fingerprint(root) != old
    assert wiki_index.load(root).common["palette"] == 0.5
    second.write_bytes(b"truncated")
    assert wiki_index.load(root).corpus is None
    second.unlink()
    fingerprint = search.corpus_fingerprint(root)
    (root / "guide.md").write_text("# Changed", encoding="utf-8")
    assert search.corpus_fingerprint(root) != fingerprint
    with pytest.raises(ValueError, match="Stale Wiki"):
        wiki_index.build_bundle(root.parent)


@pytest.mark.asyncio
async def test_packaged_search_scans_once_and_checks_only_returned_sources(packaged_wiki, monkeypatch):
    root = packaged_wiki
    context = ToolContext(cwd=str(root))
    args = (root, ["palette"], context, None)
    expected = await search.search(*args)
    fields = {"ALIYUN::Demo::Page": {"Color"}}
    expected_fields = await search.template_field_hits(root, fields, context, None)
    assert expected and expected_fields
    wiki_index.build_bundle(root.parent)
    monkeypatch.setattr(search.GrepTool, "execute", lambda **kw: pytest.fail("scanned files instead of snapshot"))
    corpus = wiki_index.load(root).corpus
    scan = corpus.scan
    calls = []
    reads = []
    read = Path.read_text

    def observe(file, **kwargs):
        reads.append(file)
        return read(file, **kwargs)

    def count(pattern, limit):
        calls.append(limit)
        return scan(pattern, limit)

    monkeypatch.setattr(Path, "read_text", observe)
    monkeypatch.setattr(corpus, "scan", count)
    assert await search.search(*args) == expected
    assert calls == [2000] and reads == [root / "guide.md"]
    assert await search.template_field_hits(root, fields, context, None) == expected_fields
    assert calls == [2000, 2000]
    (root / "guide.md").write_text("# Replaced\nNew answer", encoding="utf-8")
    assert not await search.search(*args)
    assert not await search.template_field_hits(root, fields, context, None)
    assert not await search.search(root, ["换颜色"], context, None)
    monkeypatch.setattr(search.GrepTool, "check_permissions", AsyncMock(return_value=SimpleNamespace(behavior="deny")))
    calls.clear()
    reads.clear()
    assert not await search.search(*args)
    assert not calls and not reads


@pytest.mark.asyncio
async def test_mutable_wiki_one_scan_preserves_bound_and_public_grep_paging(tmp_path, monkeypatch):
    from iac_code.tools import grep

    page = tmp_path / "guide.md"
    page.write_text("a" * 100 + "\n", encoding="utf-8")
    context = ToolContext(cwd=str(tmp_path))
    output = "\n".join(f"{page}:{n}:alpha {'x' * 100}" for n in range(1, 2002))
    scan = AsyncMock(return_value=(0, output, ""))
    monkeypatch.setattr(grep, "_run_rg", scan)
    monkeypatch.setattr(grep, "_is_rg_available", lambda: True)
    rows = await search._wiki_lines(tmp_path, "alpha", context, None)
    assert len(rows) == 2000 and rows[-1][:2] == ("guide.md", 2000)
    scan.assert_awaited_once()
    arguments = {"path": str(tmp_path), "pattern": "alpha", "output_mode": "content", "max_results": 2000}
    result = await grep.GrepTool().execute(tool_input={**arguments, "paginate": False}, context=context)
    assert result.metadata["search_page"]["has_more"] and result.metadata["search_page"]["count"] < 2000


@pytest.mark.asyncio
async def test_packaged_ranking_reads_only_selected_pages(packaged_wiki, monkeypatch):
    root = packaged_wiki
    pages = {f"topic-{n}.md": f"# Guide {n}\nUse the palette." for n in range(25)}
    for page in root.glob("*.md"):
        page.unlink()
    for name, text in pages.items():
        (root / name).write_text(text, encoding="utf-8")
    docs = {name: record(text) for name, text in pages.items()}
    build.publish(root.parent / "wiki_index", build.version("demo", "demo"), docs, pages)
    wiki_index.build_bundle(root.parent)
    reads = []
    read = Path.read_text

    def observe(file, **kwargs):
        reads.append(file.name)
        return read(file, **kwargs)

    monkeypatch.setattr(Path, "read_text", observe)
    hits = await search.search(root, ["换颜色"], ToolContext(cwd=str(root)), None)
    assert len(hits) == search.MAX_LINES < len(pages)
    assert sorted(reads) == sorted(hit["path"] for hit in hits)
