"""Process-local, memory-triggered cyclic GC for Linux A2A performance mode."""

from __future__ import annotations

import asyncio
import gc
import logging
import os
import sys
import time
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager, suppress
from pathlib import Path

from iac_code.a2a.pipeline_performance import a2a_extreme_performance_enabled

logger = logging.getLogger(__name__)
_monotonic = time.monotonic
_THRESHOLD_BYTES = 2 * 1024**3
_CHECK_INTERVAL_SECONDS = 10.0
_COOLDOWN_SECONDS = 30.0
_policy: _MemoryGCPolicy | None = None


def _current_rss_bytes() -> int:
    if sys.platform != "linux":
        raise OSError("Current RSS monitoring requires Linux")
    # ru_maxrss is a historical peak: it cannot tell when memory falls again.
    resident_pages = int(Path("/proc/self/statm").read_text(encoding="ascii").split()[1])
    rss = resident_pages * os.sysconf("SC_PAGE_SIZE")
    if rss <= 0:
        raise ValueError("Invalid current process RSS")
    return rss


def _container_memory_limit_bytes() -> int | None:
    for path in ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory/memory.limit_in_bytes"):
        try:
            limit = int(Path(path).read_text(encoding="ascii").strip())
        except (OSError, ValueError):
            continue
        if 0 < limit < 2**60:
            return limit
    return None


class _MemoryGCPolicy:
    def __init__(self, limit: int | None) -> None:
        # Leave headroom if an embedding container is smaller than the usual 4GiB.
        self.threshold_bytes = min(_THRESHOLD_BYTES, limit * 2 // 3) if limit else _THRESHOLD_BYTES
        self.critical_bytes = limit * 85 // 100 if limit else _THRESHOLD_BYTES * 3 // 2
        self.owners: dict[object, Callable[[], Awaitable[bool]]] = {}
        self.active_requests = 0
        self.task: asyncio.Task[None] | None = None
        self.last_collection = float("-inf")
        self.previous_enabled = gc.isenabled()
        self.restored = False
        gc.disable()

    def start(self) -> None:
        if self.task is None and not self.restored:
            self.task = asyncio.create_task(self._monitor(), name="a2a-memory-gc")

    def restore(self) -> None:
        if not self.restored:
            self.restored = True
            if self.previous_enabled:
                gc.enable()
            else:
                gc.disable()

    async def _monitor(self) -> None:
        try:
            while True:
                # Relative sleeps do not replay missed ticks after sandbox resume.
                await asyncio.sleep(_CHECK_INTERVAL_SECONDS)
                await self.check()
        except Exception:
            logger.warning("A2A memory GC monitoring failed; restoring the original GC setting", exc_info=True)
        finally:
            self.restore()

    async def check(self) -> None:
        if self.restored:
            return
        rss = _current_rss_bytes()
        now = _monotonic()
        if rss < self.threshold_bytes or now - self.last_collection < _COOLDOWN_SECONDS:
            return
        if rss < self.critical_bytes:
            if self.restored or self.active_requests:
                return
            for probe in tuple(self.owners.values()):
                if await probe():
                    return
            # A request may have arrived while a task-store probe was awaiting.
            if self.restored or self.active_requests:
                return
        # Keep this on the event-loop thread: checking for idle and collecting
        # must not have an await between them. Moving GC to a thread still holds
        # the GIL and would allow a new request to race into the collection.
        started = _monotonic()
        collected = gc.collect()
        self.last_collection = _monotonic()
        after = _current_rss_bytes()
        logger.info(
            "A2A memory GC completed: rss_before_bytes=%s rss_after_bytes=%s collected=%s duration_ms=%.3f",
            rss,
            after,
            collected,
            (self.last_collection - started) * 1000,
        )


class MemoryGCRegistration:
    def __init__(self, policy: _MemoryGCPolicy, token: object) -> None:
        self._policy = policy
        self._token = token

    def start(self) -> None:
        self._policy.start()

    async def aclose(self) -> None:
        global _policy
        policy = self._policy
        if self._token not in policy.owners:
            return
        del policy.owners[self._token]
        if policy.owners:
            return
        # Restore before yielding so a new runtime cannot inherit our disabled
        # setting, or have its new policy overwritten by this monitor's finally.
        policy.restore()
        if _policy is policy:
            _policy = None
        if policy.task is not None:
            policy.task.cancel()
            with suppress(asyncio.CancelledError):
                await policy.task


def prepare_memory_gc(has_active_work: Callable[[], Awaitable[bool]]) -> MemoryGCRegistration | None:
    """Suspend automatic cyclic GC before warmup; monitor only once startup succeeds."""
    global _policy
    if not a2a_extreme_performance_enabled() or sys.platform != "linux":
        return None
    if _policy is None:
        try:
            _current_rss_bytes()
        except (OSError, ValueError, IndexError):
            return None
        _policy = _MemoryGCPolicy(_container_memory_limit_bytes())
    token = object()
    _policy.owners[token] = has_active_work
    return MemoryGCRegistration(_policy, token)


@contextmanager
def active_request_scope() -> Iterator[None]:
    """Protect HTTP admission as well as already-running executor tasks."""
    policy = _policy
    if policy is not None:
        policy.active_requests += 1
    try:
        yield
    finally:
        if policy is not None:
            policy.active_requests -= 1
