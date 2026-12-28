import hashlib
import json
from types import SimpleNamespace

import pytest

from iac_code.agent.agent_loop import AgentLoop
from iac_code.agent.message import Message, TextBlock
from iac_code.services import wiki_auto_search as wiki
from iac_code.services.session_storage import SessionStorage
from iac_code.services.wiki_auto_search import wiki_user_query
from iac_code.services.wiki_keyword_handoff import input_fingerprint, keyword_handoff_scope
from iac_code.tools.base import ToolContext, ToolRegistry
from iac_code.types.stream_events import MessageEndEvent, TextDeltaEvent, Usage


def console_query(query, version=1, context_version=1, *, page=None):
    context = {"source": "ros-agent-v2", "attached": page is not None, "page": page}
    return "\n".join(
        [
            f"<<<ROS_CONSOLE_CONTEXT_V{context_version}>>>",
            json.dumps(context, ensure_ascii=False),
            f"<<<END_ROS_CONSOLE_CONTEXT_V{context_version}>>>",
            f"<<<USER_QUERY_V{version}>>>",
            json.dumps({"query": query}, ensure_ascii=False),
            f"<<<END_USER_QUERY_V{version}>>>",
        ]
    )


@pytest.mark.parametrize("version,context_version", [(1, 1), (2, 1), (2, 2), (17, 3)])
def test_only_complete_console_envelopes_supply_the_wiki_query(version, context_version):
    text = '  第一行\n"quoted" <<<END_USER_QUERY_V1>>>  '
    wrapped = console_query(text, version, context_version)
    assert wiki_user_query(wrapped) == text
    assert wiki_user_query(wrapped.replace("\n", "\r\n")) == text
    assert wiki_user_query(console_query(wrapped)) == wrapped


def test_ordinary_or_ambiguous_input_is_preserved():
    wrapped = console_query("hello")
    for raw in (
        "hello",
        '{"query":"hello"}',
        "explain\n" + wrapped,
        wrapped + "\nextra",
        wrapped[wrapped.index("<<<USER_QUERY_") :],
        wrapped.replace("END_USER_QUERY_V1", "END_USER_QUERY_V2"),
        wrapped.replace("END_ROS_CONSOLE_CONTEXT_V1", "END_ROS_CONSOLE_CONTEXT_V2"),
        wrapped.replace("QUERY_V1", "QUERY_VX"),
        wrapped.replace('"page": null', "malformed"),
        wrapped[:-3],
        wrapped.replace('"hello"', "null"),
        wrapped.replace('"hello"', '""'),
        wrapped.replace('"hello"', '["hello"]'),
        wrapped.replace('"hello"', r'"\ud800"'),
        wrapped.replace('"hello"', '"hello","query":"duplicate"'),
        wrapped.replace('"hello"', '"hello","extra":1'),
    ):
        assert wiki_user_query(raw) == raw


class Provider:
    def __init__(self):
        self.extractions = []
        self.requests = []

    def get_model_name(self):
        return "fixture"

    def for_side_call(self, policy):
        return self

    async def complete(self, messages, **kwargs):
        self.extractions.append(json.loads(messages[0].content))
        return SimpleNamespace(text='{"keywords":[]}', usage=Usage(), usage_attribution=None)

    async def stream(self, messages, **kwargs):
        self.requests.append(messages)
        yield TextDeltaEvent(text="answer")
        yield MessageEndEvent(stop_reason="end_turn", usage=Usage())


@pytest.mark.asyncio
@pytest.mark.parametrize("pipeline", [False, True])
async def test_wiki_projects_before_truncating_without_changing_agent_or_storage(tmp_path, monkeypatch, pipeline):
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", "true")
    root = tmp_path / "knowledge"
    root.mkdir()
    storage = SessionStorage()
    provider = Provider()
    first = console_query("创建 nginx 网站", page={"title": "example" * 100})
    follow = console_query("改成按量付费", 2)
    history = []
    for query, mode in ((first, "serial"), (follow, "async")):
        loop = AgentLoop(
            provider_manager=provider,
            system_prompt="test",
            tool_registry=ToolRegistry(),
            cwd=str(tmp_path),
            session_id="wiki-console",
            session_storage=storage,
            resume_messages=history,
            pipeline_mode=pipeline,
            wiki_search_context={"enabled": True, "scope_id": "step", "seed": query} if pipeline else None,
        )
        loop._wiki_search.root = root
        await loop.run(query)
        await loop._wiki_work.task
        assert loop._wiki_work.snapshot["dispatch_mode"] == mode
        assert query in str(provider.requests[-1][-1].content)
        history = storage.load(str(tmp_path), "wiki-console")
        assert [m.content for m in history if m.role == "user"][-1] == query
    assert provider.extractions == [
        {"input": "创建 nginx 网站", "recent_user_inputs": []},
        {"input": "改成按量付费", "recent_user_inputs": ["创建 nginx 网站"]},
    ]


def start(service, message, tmp_path, **kwargs):
    return service.start(
        message,
        scope_id="ctx",
        serial=True,
        context=ToolContext(cwd=str(tmp_path)),
        permission=None,
        persist=lambda _: None,
        record_usage=lambda *args: None,
        **kwargs,
    )


@pytest.mark.asyncio
async def test_legacy_snapshot_still_uses_raw_message_identity(tmp_path):
    raw = console_query("VpcConfig")
    old = {
        "schema_version": 1,
        "scope_id": "ctx",
        "query_id": "old",
        "dispatch_mode": "serial",
        "status": "ready",
        "input_fingerprint": hashlib.sha256(raw.encode()).hexdigest(),
        "keywords": ["VpcConfig"],
        "hits": [{"path": "facts.md"}],
    }
    service = wiki.WikiAutoSearch(object(), root=tmp_path)
    message = Message(role="user", content=raw, metadata={wiki.METADATA_KEY: dict(old)})
    restored = start(service, message, tmp_path, recent=[], restoring=True)
    assert restored.task is None and restored.snapshot == old
    assert message.metadata[wiki.METADATA_KEY] == old
    message.content = console_query("VpcConfig", page={"other": True})
    assert start(service, message, tmp_path, recent=[], restoring=True).snapshot["status"] == "canceled"


@pytest.mark.asyncio
async def test_local_fallback_and_search_ignore_console_fields(tmp_path, monkeypatch):
    async def unavailable(*args):
        raise ValueError("offline")

    monkeypatch.setattr(wiki, "_extract_keywords", unavailable)
    (tmp_path / "facts.md").write_text("# VpcConfig\nVpcConfig example\n", encoding="utf-8")
    raw = console_query("VpcConfig", page={"rules": [f"Console{i}" for i in range(32)]})
    message = Message(role="user", content=[TextBlock(text=raw)])
    work = start(wiki.WikiAutoSearch(object(), root=tmp_path), message, tmp_path, recent=[])
    await work.task
    assert work.snapshot["keywords"] == ["VpcConfig"]
    assert work.snapshot["status"] == "fallback_ready"
    assert work.snapshot["input_fingerprint"] == hashlib.sha256(raw.encode()).hexdigest()


@pytest.mark.asyncio
@pytest.mark.parametrize("legacy", [True, False])
async def test_console_handoff_matches_projected_history_or_uses_local_extraction(tmp_path, legacy):
    first = console_query("创建 nginx 网站", page={"title": "x" * 500})
    raw = console_query("改成按量付费", 2)
    query = raw if legacy else "改成按量付费"
    recent = [first[:400]] if legacy else ["创建 nginx 网站"]
    value = {
        "id": "b" * 32,
        "extractorVersion": 5 if legacy else 7,
        "historyAware": True,
        "inputFingerprint": input_fingerprint(query, []),
        "contextFingerprint": input_fingerprint(query, recent),
        "keywords": [],
    }
    provider = Provider()
    with keyword_handoff_scope({"iac_code": {"wikiKeywordPreparation": value}}, "ctx"):
        work = start(
            wiki.WikiAutoSearch(provider, root=tmp_path), Message(role="user", content=raw), tmp_path, recent=[first]
        )
        await work.task
    if legacy:
        assert provider.extractions == [{"input": "改成按量付费", "recent_user_inputs": ["创建 nginx 网站"]}]
    else:
        assert not provider.extractions and work.snapshot["keyword_source"] == "upstream_inline"


@pytest.mark.asyncio
@pytest.mark.parametrize("early", [False, True])
async def test_pipeline_prefetch_uses_same_question_once(tmp_path, early):
    provider = Provider()
    raw = console_query("VpcConfig", 2)

    async def run():
        work = start(
            wiki.WikiAutoSearch(provider, root=tmp_path), Message(role="user", content=raw), tmp_path, recent=[]
        )
        await work.task

    if early:

        @wiki.keyword_preparation_scope
        async def dispatch():
            wiki.current_keyword_preparation().start_from_thread(provider, raw, lambda *args: None)
            await run()

        await dispatch()
    else:
        async with wiki.prefetch_wiki_keywords(provider, raw, lambda *args: None):
            await run()
    assert provider.extractions == [{"input": "VpcConfig", "recent_user_inputs": []}]


@pytest.mark.asyncio
async def test_different_envelopes_do_not_share_pipeline_prefetch(tmp_path):
    provider = Provider()
    first = console_query("VpcConfig", page={"id": 1})
    other = console_query("VpcConfig", page={"id": 2})
    async with wiki.prefetch_wiki_keywords(provider, first, lambda *args: None):
        work = start(
            wiki.WikiAutoSearch(provider, root=tmp_path), Message(role="user", content=other), tmp_path, recent=[]
        )
        await work.task
    assert provider.extractions == [{"input": "VpcConfig", "recent_user_inputs": []}] * 2
