"""Best-effort, request-local handoff of Wiki keywords from a trusted caller."""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

METADATA_KEY = "wikiKeywordPreparation"
_CURRENT: ContextVar[KeywordHandoff | None] = ContextVar("wiki_keyword_handoff", default=None)
_PENDING: dict[tuple[str, str], KeywordHandoff] = {}
_BACKGROUND: set[asyncio.Task] = set()


def input_fingerprint(query: str, recent: list[str]) -> str:
    value = {"input": query, "recent_user_inputs": recent[-2:]}
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def _identity(value: Any) -> tuple[str, str] | None:
    from iac_code.services.wiki_auto_search import EXTRACTOR_VERSION

    if (
        isinstance(value, dict)
        and value.get("extractorVersion") == EXTRACTOR_VERSION
        and isinstance(value.get("id"), str)
        and re.fullmatch(r"[a-f0-9]{32}", value["id"])
        and isinstance(value.get("inputFingerprint"), str)
        and re.fullmatch(r"[a-f0-9]{64}", value["inputFingerprint"])
    ):
        return value["id"], value["inputFingerprint"]
    return None


@dataclass
class HandedKeywords:
    weights: dict[str, float]
    source: str


class KeywordHandoff:
    def __init__(self, value: dict[str, Any], context_id: str):
        identity = _identity(value)
        if identity is None:
            raise ValueError("invalid Wiki preparation identity")
        self.identity = identity
        self.context_id = context_id
        self.result: asyncio.Future[Any] = asyncio.get_running_loop().create_future()
        self.local: asyncio.Task | None = None
        self.used = False
        self.closed = False
        self.offer(value, source="upstream_inline")

    def matches(self, query: str, recent: list[str]) -> bool:
        return self.identity[1] == input_fingerprint(query, recent)

    def offer(self, value: Any, *, source: str = "upstream_push") -> bool:
        if self.local is not None and self.local.done() and not self.result.done():
            self.result.set_result(self.local)
        if self.closed or self.used or self.result.done() or _identity(value) != self.identity:
            return False
        if not isinstance(value, dict) or "keywords" not in value:
            return False
        from iac_code.services.wiki_auto_search import _group_keywords

        try:
            weights = _group_keywords(value["keywords"])
        except (TypeError, ValueError):
            return False
        self.result.set_result(HandedKeywords(weights, source))
        return True

    def ready(self, query: str, recent: list[str]) -> bool:
        return not self.used and self.matches(query, recent) and self.result.done()

    def bind_local(self, local: asyncio.Task) -> None:
        self.local = local

        def finish(completed):
            if not self.result.done():
                self.result.set_result(completed)

        local.add_done_callback(finish)
        if local.done():
            finish(local)

    async def race(self, local: asyncio.Task, query: str, recent: list[str]):
        if self.used or not self.matches(query, recent):
            return await local
        self.bind_local(local)
        result = await asyncio.shield(self.result)
        self.used = True
        return result.result() if isinstance(result, asyncio.Task) else result


def retain_background(task: asyncio.Task, record_usage) -> None:
    """Consume the losing inference and its actual usage without delaying delivery."""
    _BACKGROUND.add(task)

    def done(completed):
        _BACKGROUND.discard(completed)
        try:
            result = completed.result()
            record_usage(result.response.usage, result.response.usage_attribution)
        except (asyncio.CancelledError, Exception):
            pass

    task.add_done_callback(done)


def current_handoff() -> KeywordHandoff | None:
    return _CURRENT.get()


@contextmanager
def keyword_handoff_scope(metadata: Any, context_id: str, *, allowed: bool = True):
    if metadata is not None and hasattr(metadata, "DESCRIPTOR"):
        from google.protobuf.json_format import MessageToDict

        metadata = MessageToDict(metadata, preserving_proto_field_name=False)
    iac = metadata.get("iac_code", {}) if isinstance(metadata, dict) else {}
    value = iac.get(METADATA_KEY) if isinstance(iac, dict) else None
    slot = (
        KeywordHandoff(value, context_id)
        if allowed and isinstance(value, dict) and _identity(value) is not None
        else None
    )
    key = (context_id, slot.identity[0]) if slot is not None else None
    # A duplicate attempt never replaces a live request's slot.
    if key is not None and key in _PENDING:
        slot = None
    token = _CURRENT.set(slot)
    if slot is not None and key is not None:
        _PENDING[key] = slot
    try:
        yield
    finally:
        _CURRENT.reset(token)
        if slot is not None and key is not None:
            slot.closed = True
            if _PENDING.get(key) is slot:
                _PENDING.pop(key, None)


def offer_keywords(payload: Any) -> bool:
    if not isinstance(payload, dict) or not isinstance(payload.get("contextId"), str):
        return False
    identity = _identity(payload)
    if identity is None:
        return False
    slot = _PENDING.get((payload["contextId"], identity[0]))
    return slot.offer(payload) if slot is not None else False
