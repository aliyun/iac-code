from __future__ import annotations

import asyncio
import gc
from contextlib import AsyncExitStack
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from iac_code.a2a import memory_gc
from iac_code.a2a.transports.dispatcher import A2ARuntimeComponents

GiB = 1024**3


@pytest.fixture
def policy_host(monkeypatch):
    # Never alter the pytest process's real global GC state or read host memory.
    state = {"enabled": True, "rss": 300 * 1024**2, "time": 100.0, "collections": 0}
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "1")
    monkeypatch.setattr(memory_gc.sys, "platform", "linux")
    monkeypatch.setattr(memory_gc, "_policy", None)
    monkeypatch.setattr(memory_gc, "_current_rss_bytes", lambda: state["rss"])
    monkeypatch.setattr(memory_gc, "_container_memory_limit_bytes", lambda: 4 * GiB)
    monkeypatch.setattr(memory_gc, "_monotonic", lambda: state["time"])
    monkeypatch.setattr(gc, "isenabled", lambda: state["enabled"])
    monkeypatch.setattr(gc, "enable", lambda: state.update(enabled=True))
    monkeypatch.setattr(gc, "disable", lambda: state.update(enabled=False))

    def collect():
        state["collections"] += 1
        return 17

    monkeypatch.setattr(gc, "collect", collect)
    yield state
    if memory_gc._policy is not None:
        memory_gc._policy.restore()
        if memory_gc._policy.task is not None:
            memory_gc._policy.task.cancel()


@pytest.mark.asyncio
@pytest.mark.parametrize("value", ["0", "false", "off", "disabled"])
async def test_disabled_performance_mode_leaves_gc_and_memory_reading_unchanged(policy_host, monkeypatch, value):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", value)
    read = Mock(side_effect=AssertionError("disabled mode must not sample memory"))
    monkeypatch.setattr(memory_gc, "_current_rss_bytes", read)
    assert memory_gc.prepare_memory_gc(AsyncMock(return_value=False)) is None
    assert policy_host["enabled"] is True
    read.assert_not_called()


@pytest.mark.parametrize("platform", ["win32", "darwin"])
def test_unsupported_platform_preserves_gc(policy_host, monkeypatch, platform):
    monkeypatch.setattr(memory_gc.sys, "platform", platform)
    assert memory_gc.prepare_memory_gc(AsyncMock(return_value=False)) is None
    assert policy_host["enabled"] is True


@pytest.mark.parametrize("error", [OSError(), ValueError(), IndexError()])
def test_unreadable_initial_rss_does_not_disable_gc(policy_host, monkeypatch, error):
    monkeypatch.setattr(memory_gc, "_current_rss_bytes", Mock(side_effect=error))
    assert memory_gc.prepare_memory_gc(AsyncMock(return_value=False)) is None
    assert policy_host["enabled"] is True


@pytest.mark.asyncio
async def test_threshold_uses_current_rss_and_cooldown(policy_host, caplog):
    registration = memory_gc.prepare_memory_gc(AsyncMock(return_value=False))
    policy = memory_gc._policy
    assert policy is not None and registration is not None
    assert policy.threshold_bytes == 2 * GiB
    try:
        await policy.check()
        assert policy_host["collections"] == 0
        policy_host["rss"] = 2 * GiB
        with caplog.at_level("INFO", logger=memory_gc.__name__):
            await policy.check()
        assert policy_host["collections"] == 1
        assert "collected=17" in caplog.text
        assert policy_host["enabled"] is False
        policy_host["time"] += 29
        await policy.check()
        assert policy_host["collections"] == 1
        policy_host["time"] += 1
        await policy.check()
        assert policy_host["collections"] == 2
        policy_host["rss"] = 300 * 1024**2
        policy_host["time"] += 100
        await policy.check()
        assert policy_host["collections"] == 2
    finally:
        await registration.aclose()
    assert policy_host["enabled"] is True


@pytest.mark.asyncio
async def test_busy_work_defers_normal_collection_but_not_critical_memory(policy_host):
    busy = AsyncMock(return_value=True)
    registration = memory_gc.prepare_memory_gc(busy)
    policy = memory_gc._policy
    assert policy is not None and registration is not None
    try:
        policy_host["rss"] = 2 * GiB
        await policy.check()
        assert policy_host["collections"] == 0
        busy.return_value = False
        with memory_gc.active_request_scope():
            await policy.check()
            assert policy_host["collections"] == 0
            policy_host["rss"] = policy.critical_bytes
            await policy.check()
        assert policy_host["collections"] == 1
    finally:
        await registration.aclose()


@pytest.mark.asyncio
async def test_new_request_while_awaiting_idle_probe_prevents_collection(policy_host):
    entered = asyncio.Event()
    release = asyncio.Event()

    async def probe():
        entered.set()
        await release.wait()
        return False

    registration = memory_gc.prepare_memory_gc(probe)
    policy = memory_gc._policy
    assert policy is not None and registration is not None
    try:
        policy_host["rss"] = 2 * GiB
        checking = asyncio.create_task(policy.check())
        await entered.wait()
        with memory_gc.active_request_scope():
            release.set()
            await checking
        assert policy_host["collections"] == 0
    finally:
        await registration.aclose()


@pytest.mark.asyncio
@pytest.mark.parametrize("fails", [False, True])
async def test_http_admission_is_protected_until_response_or_error(policy_host, fails):
    from iac_code.a2a.request_timing import FirstTokenTimingMiddleware

    registration = memory_gc.prepare_memory_gc(AsyncMock(return_value=False))
    policy = memory_gc._policy
    assert policy is not None and registration is not None
    policy_host["rss"] = 2 * GiB

    async def app(scope, receive, send):
        assert policy.active_requests == 1
        await policy.check()
        assert policy_host["collections"] == 0
        if fails:
            raise RuntimeError("admission failed")
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b""})

    try:
        call = FirstTokenTimingMiddleware(app)(
            {"type": "http", "path": "/", "method": "POST"}, AsyncMock(), AsyncMock()
        )
        if fails:
            with pytest.raises(RuntimeError, match="admission failed"):
                await call
        else:
            await call
        assert policy.active_requests == 0
        await policy.check()
        assert policy_host["collections"] == 1
    finally:
        await registration.aclose()


@pytest.mark.asyncio
async def test_shared_process_policy_protects_all_owners_and_restores_after_last_close(policy_host):
    first = memory_gc.prepare_memory_gc(AsyncMock(return_value=False))
    second_probe = AsyncMock(return_value=True)
    second = memory_gc.prepare_memory_gc(second_probe)
    policy = memory_gc._policy
    assert policy is not None and first is not None and second is not None
    first.start()
    second.start()
    task = policy.task
    assert task is not None
    try:
        assert second._policy.task is task
        policy_host["rss"] = 2 * GiB
        await policy.check()
        assert policy_host["collections"] == 0
        await first.aclose()
        assert policy_host["enabled"] is False
        assert not task.done()
    finally:
        await second.aclose()
    assert task.done()
    assert policy_host["enabled"] is True
    assert memory_gc._policy is None


@pytest.mark.asyncio
async def test_close_before_monitor_runs_and_initially_disabled_gc_are_preserved(policy_host):
    policy_host["enabled"] = False
    registration = memory_gc.prepare_memory_gc(AsyncMock(return_value=False))
    assert registration is not None
    registration.start()
    await registration.aclose()
    await registration.aclose()
    assert policy_host["enabled"] is False
    assert memory_gc._policy is None


@pytest.mark.asyncio
async def test_monitor_waits_ten_seconds_and_restores_gc_on_memory_sampling_failure(policy_host, monkeypatch):
    registration = memory_gc.prepare_memory_gc(AsyncMock(return_value=False))
    policy = memory_gc._policy
    assert policy is not None and registration is not None
    intervals = []

    async def sleep(interval):
        intervals.append(interval)

    monkeypatch.setattr(memory_gc.asyncio, "sleep", sleep)
    monkeypatch.setattr(memory_gc, "_current_rss_bytes", Mock(side_effect=OSError("proc disappeared")))
    registration.start()
    try:
        await policy.task
        assert intervals == [10.0]
        assert policy_host["enabled"] is True
    finally:
        await registration.aclose()


@pytest.mark.asyncio
async def test_smaller_container_keeps_headroom(policy_host, monkeypatch):
    monkeypatch.setattr(memory_gc, "_container_memory_limit_bytes", lambda: GiB)
    registration = memory_gc.prepare_memory_gc(AsyncMock(return_value=False))
    policy = memory_gc._policy
    assert policy is not None and registration is not None
    try:
        assert 0 < policy.threshold_bytes < policy.critical_bytes < GiB
    finally:
        await registration.aclose()


def test_rss_reader_uses_resident_pages_instead_of_peak(monkeypatch):
    monkeypatch.setattr(memory_gc.sys, "platform", "linux")
    monkeypatch.setattr(memory_gc.Path, "read_text", lambda *a, **k: "99999 1234 10 0 0 0 0")
    monkeypatch.setattr(memory_gc.os, "sysconf", lambda key: 4096, raising=False)
    assert memory_gc._current_rss_bytes() == 1234 * 4096


@pytest.mark.parametrize("text,expected", [("4294967296", 4 * GiB), ("max", None), (str(2**63), None)])
def test_container_limit_handles_unlimited_values(monkeypatch, text, expected):
    monkeypatch.setattr(memory_gc.Path, "read_text", lambda *a, **k: text)
    assert memory_gc._container_memory_limit_bytes() == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [RuntimeError("startup failed"), asyncio.CancelledError()])
async def test_startup_failure_or_cancellation_restores_gc(policy_host, monkeypatch, failure):
    from iac_code.a2a import warmup

    monkeypatch.setattr(warmup, "warmup_runtime", Mock(side_effect=failure))
    components = A2ARuntimeComponents(
        handler=None,
        task_store=SimpleNamespace(has_active_work=AsyncMock(return_value=False)),
        card=None,
        app=None,
        _exit_stack=AsyncExitStack(),
    )
    with pytest.raises(type(failure)):
        await components.start_background_services()
    assert policy_host["enabled"] is True
    assert components.memory_gc is None
    assert memory_gc._policy is None


@pytest.mark.asyncio
async def test_runtime_close_restores_gc_even_when_another_cleanup_fails(policy_host, monkeypatch):
    from iac_code.a2a import warmup

    monkeypatch.setattr(warmup, "warmup_runtime", lambda: None)
    store = SimpleNamespace(
        has_active_work=AsyncMock(return_value=False),
        stop_cleanup_loop=AsyncMock(side_effect=RuntimeError("cleanup failed")),
    )
    components = A2ARuntimeComponents(handler=None, task_store=store, card=None, app=None, _exit_stack=AsyncExitStack())
    await components.start_background_services()
    assert policy_host["enabled"] is False
    with pytest.raises(RuntimeError, match="cleanup failed"):
        await components.aclose()
    assert policy_host["enabled"] is True
    assert memory_gc._policy is None
