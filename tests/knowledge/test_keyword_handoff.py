import asyncio
import json
from types import SimpleNamespace

import httpx
import pytest

from iac_code.agent.message import Message
from iac_code.services import wiki_auto_search as wiki
from iac_code.services.wiki_keyword_handoff import (
    HISTORY_EXTRACTOR_VERSION,
    QUERY_EXTRACTOR_VERSION,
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
        "extractorVersion": HISTORY_EXTRACTOR_VERSION if changes.get("historyAware") else QUERY_EXTRACTOR_VERSION,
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
    assert work.model_request_skipped and work.model_request_task is None
    assert work.model_request_adapter is None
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
async def test_stopped_upstream_winner_drains_only_its_losing_inference(monkeypatch):
    from iac_code.services.wiki_keyword_handoff import retain_background

    started, exiting, release = asyncio.Event(), asyncio.Event(), asyncio.Event()

    async def extract(*args):
        started.set()
        try:
            await asyncio.Event().wait()
        finally:
            exiting.set()
            await release.wait()

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    work = wiki.WikiWork({})
    foreign = asyncio.create_task(asyncio.Event().wait())
    retain_background(foreign, lambda *_args: None)
    draining = None
    try:
        value = metadata()
        with keyword_handoff_scope(value, "ctx"):
            prepare = asyncio.create_task(
                wiki._prepare_keywords(object(), "创建 nginx 网站", [], work, lambda *_args: None)
            )
            await started.wait()
            assert offer_keywords(push(value, keywords=[]))
            assert isinstance(await prepare, HandedKeywords)
        draining = asyncio.create_task(work.drain_model_request())
        await exiting.wait()
        assert not draining.done() and not foreign.done()
        release.set()
        await draining
        assert work.model_request_task.done() and not foreign.done()
    finally:
        release.set()
        foreign.cancel()
        if draining is not None:
            await asyncio.gather(draining, return_exceptions=True)
        await asyncio.gather(foreign, return_exceptions=True)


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
        {"keywords": ["x"] * 25},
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
async def test_changed_input_history_or_guidance_cannot_consume_upstream_keywords(monkeypatch):
    calls = []

    async def extract(manager, query, recent, work):
        calls.append((query, recent))
        return "local"

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    with keyword_handoff_scope(metadata(keywords=[]), "ctx"):
        work = wiki.WikiWork({})
        assert await wiki._prepare_keywords(None, "changed", [], work, None) == "local"
        assert await wiki._prepare_keywords(None, "创建 nginx 网站", ["已有需求"], work, None) == "local"
        guided = wiki.WikiWork({}, keyword_guidance="Prioritize application deployment.")
        assert await wiki._prepare_keywords(None, "创建 nginx 网站", [], guided, None) == "local"
        assert not current_handoff().used
    assert len(calls) == 3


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


@pytest.mark.asyncio
@pytest.mark.parametrize("protobuf", [False, True])
@pytest.mark.parametrize("terms", [[], [{"text": "nginx", "relevance": 1.0}]])
async def test_followup_inline_requires_matching_authoritative_history(monkeypatch, protobuf, terms):
    query, recent = "改成按量付费", ["创建 nginx 网站", "用于个人测试"]

    async def forbidden(*args):
        pytest.fail("matching upstream followup must not start local inference")

    monkeypatch.setattr(wiki, "_extract_keywords", forbidden)
    value = metadata(query, historyAware=True, contextFingerprint=input_fingerprint(query, recent), keywords=terms)
    if protobuf:
        from google.protobuf.json_format import ParseDict
        from google.protobuf.struct_pb2 import Struct

        value = ParseDict(value, Struct())
    with keyword_handoff_scope(value, "ctx"):
        result = await wiki._prepare_keywords(object(), query, recent, wiki.WikiWork({}), lambda *args: None)
    assert isinstance(result, HandedKeywords) and result.source == "upstream_inline"
    assert result.weights == ({"nginx": 1.0} if terms else {})


@pytest.mark.asyncio
@pytest.mark.parametrize("mismatch", ["missing_context", "history", "query", "legacy"])
async def test_followup_inconsistent_or_legacy_preparation_uses_local_context(monkeypatch, mismatch):
    query, recent = "改成按量付费", ["创建 nginx 网站"]
    local = wiki._KeywordResult(SimpleNamespace(text='{"keywords":[]}'), {})
    calls = []

    async def extract(manager, actual_query, actual_recent, work):
        calls.append((actual_query, actual_recent))
        return local

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    fields = {"historyAware": True, "contextFingerprint": input_fingerprint(query, recent), "keywords": []}
    if mismatch == "missing_context":
        fields.pop("contextFingerprint")
    elif mismatch == "history":
        fields["contextFingerprint"] = input_fingerprint(query, ["其他会话"])
    elif mismatch == "query":
        fields["inputFingerprint"] = input_fingerprint("other input", [])
    else:
        fields.pop("historyAware")
    with keyword_handoff_scope(metadata(query, **fields), "ctx"):
        assert await wiki._prepare_keywords(object(), query, recent, wiki.WikiWork({}), lambda *args: None) is local
    assert calls == [(query, recent)]


@pytest.mark.asyncio
async def test_followup_pending_history_does_not_block_dispatch_or_accept_mismatched_push(monkeypatch):
    query, recent = "改成按量付费", ["nginx 网站"]
    started, release = asyncio.Event(), asyncio.Event()
    usage = []

    async def extract(*args):
        started.set()
        await release.wait()
        return wiki._KeywordResult(SimpleNamespace(text='{"keywords":[]}', usage=7, usage_attribution="actual"), {})

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    value = metadata(query, historyAware=True)
    with keyword_handoff_scope(value, "ctx"):
        task = asyncio.create_task(
            wiki._prepare_keywords(object(), query, recent, wiki.WikiWork({}), lambda *args: usage.append(args))
        )
        try:
            await asyncio.wait_for(started.wait(), 1)
            assert not offer_keywords(push(value, contextFingerprint=input_fingerprint(query, []), keywords=[]))
            assert not task.done()
            assert offer_keywords(push(value, contextFingerprint=input_fingerprint(query, recent), keywords=["nginx"]))
            result = await asyncio.wait_for(task, 1)
            assert isinstance(result, HandedKeywords) and result.source == "upstream_push"
            assert not release.is_set()
        finally:
            release.set()
            for _ in range(10):
                await asyncio.sleep(0)
    assert usage == [(7, "actual")]


@pytest.mark.asyncio
async def test_followup_local_winner_rejects_late_history_result(monkeypatch):
    query, recent = "改成按量付费", ["nginx 网站"]
    local = wiki._KeywordResult(SimpleNamespace(text='{"keywords":[]}'), {})

    async def extract(*args):
        return local

    monkeypatch.setattr(wiki, "_extract_keywords", extract)
    value = metadata(query, historyAware=True)
    with keyword_handoff_scope(value, "ctx"):
        assert await wiki._prepare_keywords(object(), query, recent, wiki.WikiWork({}), lambda *args: None) is local
        assert not offer_keywords(push(value, contextFingerprint=input_fingerprint(query, recent), keywords=[]))


@pytest.mark.asyncio
@pytest.mark.parametrize("flag,version", [(True, 4), (False, 5)])
async def test_history_handoff_cannot_be_mistaken_for_legacy_query_only_result(flag, version):
    with keyword_handoff_scope(metadata(historyAware=flag, extractorVersion=version, keywords=[]), "ctx"):
        assert current_handoff() is None


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["normal", "pipeline"])
async def test_followup_handoff_is_adopted_by_real_agent_loop_history(tmp_path, monkeypatch, mode):
    from iac_code.agent.agent_loop import AgentLoop
    from iac_code.providers.manager import ProviderManager
    from iac_code.tools.base import ToolRegistry
    from iac_code.types.stream_events import MessageEndEvent, MessageStartEvent, TextDeltaEvent, Usage

    calls = []

    class Provider:
        _PROVIDER_KEY = "anthropic"
        _logical_provider_key = "anthropic"

        async def complete(self, *args, **kwargs):
            calls.append(kwargs)
            pytest.fail("the normal/pipeline followup must reuse matching ROS keywords")

        async def stream(self, *args, **kwargs):
            yield MessageStartEvent(message_id="main")
            await asyncio.sleep(0)
            yield TextDeltaEvent(text="fixture answer")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", "true")
    monkeypatch.setenv("IAC_CODE_AUTO_MEMORY", "false")
    monkeypatch.setattr(wiki, "get_iac_code_application_root", lambda: tmp_path)
    monkeypatch.setattr("iac_code.providers.manager.create_provider", lambda *args, **kwargs: Provider())
    monkeypatch.setattr("iac_code.providers.manager._MODEL_REFUSAL_FALLBACK_MAP", {})
    previous = ["first input " * 60, "创建 nginx 网站"]
    manager = ProviderManager(model="claude-sonnet-4-6", credentials={"anthropic": "fake"}, ignore_llm_source=True)
    loop = AgentLoop(
        provider_manager=manager,
        system_prompt="Answer briefly",
        tool_registry=ToolRegistry(),
        cwd=str(tmp_path),
        session_id="fixture-session",
        pipeline_mode=mode == "pipeline",
        wiki_search_context={"enabled": True, "scope_id": "fixture-step"},
        resume_messages=[Message(role="user", content=text) for text in previous],
    )
    query = "改成按量付费"
    value = metadata(
        query,
        historyAware=True,
        contextFingerprint=input_fingerprint(query, [text[:400] for text in previous]),
        keywords=[],
    )
    with keyword_handoff_scope(value, "ctx"):
        events = [event async for event in loop.run_streaming(query)]
        if loop._wiki_work is not None and loop._wiki_work.task is not None:
            await loop._wiki_work.task
    assert any(getattr(event, "text", None) == "fixture answer" for event in events)
    assert calls == []
    assert loop._wiki_work.snapshot["keyword_source"] == "upstream_inline"


@pytest.mark.asyncio
@pytest.mark.parametrize("version,limit", [(4, 8), (5, 8), (6, 24), (7, 24)])
@pytest.mark.parametrize("inline", [False, True])
async def test_versioned_limits_and_history_proofs(version, limit, inline):
    query = "改成按量付费"
    history = version in (5, 7)
    recent = ["创建 nginx 网站"] if history else []
    fields = {"extractorVersion": version}
    if history:
        fields["historyAware"] = True
    response = {"keywords": [f"term{i}" for i in range(limit)]}
    if history:
        response["contextFingerprint"] = input_fingerprint(query, recent)
    value = metadata(query, **fields, **(response if inline else {}))
    with keyword_handoff_scope(value, "ctx"):
        slot = current_handoff()
        assert slot.matches(query, recent)
        if not inline:
            assert not offer_keywords(push(value, **{**response, "keywords": response["keywords"] + ["extra"]}))
            assert not offer_keywords(push(value, **response, extractorVersion=version + (2 if version < 6 else -2)))
            if history:
                assert not offer_keywords(push(value, keywords=[]))
                assert not offer_keywords(
                    push(value, keywords=[], contextFingerprint=input_fingerprint(query, ["wrong"]))
                )
            assert offer_keywords(push(value, **response))
        assert slot.ready(query, recent)
        assert list(slot.result.result().weights) == response["keywords"]


@pytest.mark.asyncio
@pytest.mark.parametrize("version,history", [(6, True), (7, False), (8, False), ([], True), (6, "true")])
async def test_unknown_or_mismatched_handoff_keeps_local_extraction(version, history):
    with keyword_handoff_scope(metadata(extractorVersion=version, historyAware=history, keywords=[]), "ctx"):
        assert current_handoff() is None
