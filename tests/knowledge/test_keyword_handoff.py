import asyncio
import json
from types import SimpleNamespace

import httpx
import pytest

from iac_code.agent.message import Message
from iac_code.services import wiki_auto_search as wiki
from iac_code.services.wiki_keyword_handoff import (
    HandedKeywords,
    current_handoff,
    input_fingerprint,
    keyword_handoff_scope,
    offer_keywords,
)
from iac_code.tools.base import ToolContext


def metadata(query="创建 nginx 网站", **changes):
    value = {
        "id": "a" * 32,
        "inputFingerprint": input_fingerprint(query, []),
        "extractorVersion": wiki.EXTRACTOR_VERSION,
        **changes,
    }
    return {"iac_code": {"wikiKeywordPreparation": value}}


def push(value, **changes):
    return {**value["iac_code"]["wikiKeywordPreparation"], "contextId": "ctx", **changes}


@pytest.mark.asyncio
@pytest.mark.parametrize("protobuf", [False, True])
@pytest.mark.parametrize("terms", [[], [{"text": "nginx", "relevance": 1.0}]])
async def test_inline_keywords_and_empty_completion_skip_model(tmp_path, monkeypatch, terms, protobuf):
    async def forbidden(*args):
        pytest.fail("inline keywords must suppress local inference")

    monkeypatch.setattr(wiki, "_extract_keywords", forbidden)
    (tmp_path / "nginx.md").write_text("# 网站\nnginx 网站", encoding="utf-8")
    service = wiki.WikiAutoSearch(object(), root=tmp_path)
    persisted = []
    value = metadata(keywords=terms)
    if protobuf:
        from google.protobuf.json_format import ParseDict
        from google.protobuf.struct_pb2 import Struct

        value = ParseDict(value, Struct())
    with keyword_handoff_scope(value, "ctx"):
        work = service.start(
            Message(role="user", content="创建 nginx 网站"),
            scope_id="ctx",
            serial=True,
            context=ToolContext(cwd=str(tmp_path)),
            permission=None,
            recent=[],
            persist=persisted.append,
            record_usage=lambda *args: None,
        )
        await work.task
    assert len(persisted) == 1
    assert work.snapshot["keyword_source"] == "upstream_inline"
    assert work.snapshot["status"] == ("ready" if terms else "skipped")


@pytest.mark.asyncio
async def test_push_winner_does_not_wait_for_losing_prefetch_and_counts_actual_usage(monkeypatch):
    started, release = asyncio.Event(), asyncio.Event()
    recorded = []

    async def extract(*args):
        started.set()
        await release.wait()
        return wiki._KeywordResult(SimpleNamespace(text='{"keywords":[]}', usage=7, usage_attribution="actual"), {})

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    value = metadata()
    with keyword_handoff_scope(value, "ctx"):
        async with wiki.prefetch_wiki_keywords(object(), "创建 nginx 网站", lambda *args: recorded.append(args)):
            await started.wait()
            assert offer_keywords(push(value, keywords=[{"text": "nginx", "relevance": 1.0}]))
            prefetch = wiki._KEYWORD_PREFETCH.get()
            result = await asyncio.wait_for(prefetch.task, 1)
            prefetch.used = True
            assert isinstance(result, HandedKeywords) and result.source == "upstream_push"
            assert not offer_keywords(push(value, keywords=[]))
        # The context's aclose completed even though the losing model is still blocked.
        assert not release.is_set() and recorded == []
    release.set()
    for _ in range(10):
        await asyncio.sleep(0)
        if recorded:
            break
    assert recorded == [(7, "actual")]
    assert not offer_keywords(push(value, keywords=[]))


@pytest.mark.asyncio
async def test_local_winner_ignores_later_push(monkeypatch):
    local = wiki._KeywordResult(SimpleNamespace(text='{"keywords":[]}'), {})

    async def extract(*args):
        return local

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    value = metadata()
    with keyword_handoff_scope(value, "ctx"):
        result = await wiki._prepare_keywords(object(), "创建 nginx 网站", [], wiki.WikiWork({}), lambda *args: None)
        assert result is local
        assert not offer_keywords(push(value, keywords=[]))


@pytest.mark.asyncio
async def test_cancellation_drains_local_request_before_recovery_boundary(monkeypatch):
    started, canceling, release = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def extract(*args):
        started.set()
        try:
            await asyncio.Future()
        finally:
            canceling.set()
            await release.wait()

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    with keyword_handoff_scope(metadata(), "ctx"):
        task = asyncio.create_task(
            wiki._prepare_keywords(object(), "创建 nginx 网站", [], wiki.WikiWork({}), lambda *args: None)
        )
        await started.wait()
        task.cancel()
        await canceling.wait()
        assert not task.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "change",
    [
        {"contextId": "other"},
        {"id": "b" * 32},
        {"inputFingerprint": "f" * 64},
        {"extractorVersion": 999},
        {"keywords": "bad"},
        {"keywords": [{"text": "nginx", "relevance": float("nan")}]},
        {"keywords": [{"text": "nginx", "relevance": True}]},
        {"keywords": ["x"] * 9},
    ],
)
async def test_invalid_push_does_not_win_or_break_local_fallback(change, monkeypatch):
    local = wiki._KeywordResult(SimpleNamespace(text='{"keywords":[]}'), {})

    async def extract(*args):
        return local

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    value = metadata()
    with keyword_handoff_scope(value, "ctx"):
        assert not offer_keywords(
            push(value, keywords=[], **{k: v for k, v in change.items() if k != "keywords"})
            if "keywords" not in change
            else push(value, **change)
        )
        assert (
            await wiki._prepare_keywords(object(), "创建 nginx 网站", [], wiki.WikiWork({}), lambda *args: None)
            is local
        )


@pytest.mark.asyncio
async def test_changed_input_and_history_cannot_consume_upstream_keywords(monkeypatch):
    calls = []

    async def extract(manager, query, recent, work):
        calls.append((query, recent))
        return "local"

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    with keyword_handoff_scope(metadata(keywords=[]), "ctx"):
        assert await wiki._prepare_keywords(None, "changed", [], None, None) == "local"
        assert await wiki._prepare_keywords(None, "创建 nginx 网站", ["已有需求"], None, None) == "local"
        assert not current_handoff().used
    assert len(calls) == 2


@pytest.mark.asyncio
async def test_control_scope_does_not_register_or_inherit_handoff():
    value = metadata(keywords=[])
    with keyword_handoff_scope(value, "ctx"):
        parent = current_handoff()
        with keyword_handoff_scope(value, "ctx", allowed=False):
            assert current_handoff() is None
        assert current_handoff() is parent


@pytest.mark.asyncio
async def test_best_effort_endpoint_auth_limits_and_stale_results(tmp_path, monkeypatch):
    from iac_code.a2a.app import create_app

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path))
    app = create_app(host="127.0.0.1", port=41242, model="qwen3.6-plus", token="fake-test-token")
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.post("/iac-code/wiki/keywords", json={})).status_code == 401
        headers = {"Authorization": "Bearer fake-test-token"}
        value = metadata()
        assert not offer_keywords(push(value, keywords=[]))
        with keyword_handoff_scope(value, "ctx"):
            response = await client.post("/iac-code/wiki/keywords", json=push(value, keywords=[]), headers=headers)
            assert response.json() == {"accepted": True}
        assert (
            await client.post("/iac-code/wiki/keywords", json=push(value, keywords=[]), headers=headers)
        ).json() == {"accepted": False}
        assert (await client.post("/iac-code/wiki/keywords", content="x" * 8193, headers=headers)).status_code == 413
        assert (await client.post("/iac-code/wiki/keywords", content="{", headers=headers)).status_code == 400


def test_fingerprint_wire_contract():
    value = {"input": "创建网站", "recent_user_inputs": []}
    import hashlib

    assert (
        input_fingerprint("创建网站", [])
        == hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    )
