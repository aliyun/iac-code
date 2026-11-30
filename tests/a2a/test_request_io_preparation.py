"""Overlap speculative I/O without caching state or changing recovery ownership."""

from __future__ import annotations

import asyncio
import json
import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest

from iac_code.a2a.backup import SessionBackupCoordinator
from iac_code.a2a.execution_control import _RecoverableInputAdmission, _RecoverableInputAdmissionStore
from iac_code.a2a.executor import IacCodeA2AExecutor
from iac_code.a2a.persistence import A2AContextSnapshot, A2APersistenceStore
from iac_code.a2a.task_store import A2ATaskStore
from iac_code.a2a.transports.dispatcher import IacCodeRequestHandler
from iac_code.services.first_token_timing import RequestTiming, use_request_timing
from iac_code.services.request_progress import notify_progress
from tests.a2a.test_first_token_timing import Clock


def handler_for(store, mode="pipeline", context_id="ctx-1"):
    handler = object.__new__(IacCodeRequestHandler)
    handler.task_store = store
    params = SimpleNamespace(message=SimpleNamespace(context_id=context_id, metadata={"iac_code": {"run_mode": mode}}))
    return handler, params


@pytest.mark.asyncio
async def test_prefetch_runs_during_synchronous_validation_and_state_remains_fresh(monkeypatch, tmp_path):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "true")
    persistence = A2APersistenceStore(tmp_path)
    handler, params = handler_for(A2ATaskStore(persistence=persistence))
    started, validated = threading.Event(), threading.Event()
    original = persistence.prefetch_context

    def prefetch(context_id):
        started.set()
        assert validated.wait(3), "prefetch and synchronous workspace validation were serialized"
        original(context_id)

    def validate(_params):
        assert started.wait(3), "prefetch did not start before blocking workspace validation"
        validated.set()

    monkeypatch.setattr(persistence, "prefetch_context", prefetch)
    monkeypatch.setattr(handler, "_validate_pipeline_message_request", validate)
    await handler._prepare_message_request(params)
    # A speculative miss must not hide state another worker created meanwhile.
    snapshot = A2AContextSnapshot(context_id="ctx-1", session_id="new-session", cwd=str(tmp_path))
    persistence.save_context(snapshot)
    assert persistence.load_context("ctx-1") == snapshot
    persistence.prefetch_context("ctx-1")
    replacement = A2AContextSnapshot(context_id="ctx-1", session_id="replacement", cwd=str(tmp_path))
    persistence.save_context(replacement)
    assert persistence.load_context("ctx-1") == replacement


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "mode,enabled,resident", [("normal", "true", False), ("pipeline", "false", False), ("pipeline", "true", True)]
)
async def test_prefetch_skips_unneeded_work(monkeypatch, tmp_path, mode, enabled, resident):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", enabled)
    persistence = A2APersistenceStore(tmp_path)
    store = A2ATaskStore(persistence=persistence)
    if resident:
        store._contexts["ctx-1"] = SimpleNamespace()
    handler, params = handler_for(store, mode)
    validate, prefetch = Mock(), Mock()
    monkeypatch.setattr(handler, "_validate_pipeline_message_request", validate)
    monkeypatch.setattr(persistence, "prefetch_context", prefetch)
    await handler._prepare_message_request(params)
    validate.assert_called_once_with(params)
    prefetch.assert_not_called()


@pytest.mark.asyncio
async def test_validation_failure_drains_prefetch_and_preserves_error(monkeypatch, tmp_path):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "true")
    persistence = A2APersistenceStore(tmp_path)
    handler, params = handler_for(A2ATaskStore(persistence=persistence))
    finished = threading.Event()

    def prefetch(_context_id):
        finished.set()

    def validate(_params):
        raise ValueError("invalid workspace")

    monkeypatch.setattr(persistence, "prefetch_context", prefetch)
    monkeypatch.setattr(handler, "_validate_pipeline_message_request", validate)
    with pytest.raises(ValueError, match="invalid workspace"):
        await handler._prepare_message_request(params)
    assert finished.is_set()


def test_prefetch_is_bounded_and_does_not_follow_raw_legacy_paths(monkeypatch, tmp_path):
    paths = []

    @contextmanager
    def open_file(path, *args):
        paths.append(path)
        yield SimpleNamespace(read=lambda size: paths.append(size))

    monkeypatch.setattr(Path, "open", open_file)
    store = A2APersistenceStore(tmp_path)
    store.prefetch_context("../outside")
    assert paths == []
    store.prefetch_context("ctx:encoded")
    assert len(paths) == 2 and paths[0].parent == tmp_path / "contexts"
    assert paths[0].name.startswith("a2aid~") and paths[1] == 65536


def coordinator_for(tmp_path):
    service = SimpleNamespace(staging_root=tmp_path / "staging")
    coordinator = SessionBackupCoordinator(service, state_root=tmp_path / "state")
    coordinator._project_for_session = lambda *_args: "project"
    return coordinator


def test_backup_preparation_creates_only_directories_and_stable_locks(monkeypatch, tmp_path):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "true")
    coordinator = coordinator_for(tmp_path)
    coordinator.prepare_session("/workspace", "session")
    state = tmp_path / "state/session-backup-coordinator/project/session"
    assert sorted(p.name for p in state.iterdir()) == ["capture.lock", "coordinator.lock", "receipts"]
    assert list((state / "receipts").iterdir()) == []
    assert list(coordinator.pending_root.iterdir()) == []
    lock = state / "coordinator.lock"
    lock.write_text("stable lock contents", encoding="utf-8")
    identity = lock.stat().st_ino
    coordinator.prepare_session("/workspace", "session")
    assert lock.stat().st_ino == identity and lock.read_text(encoding="utf-8") == "stable lock contents"
    assert coordinator._committed_revisions == {}


@pytest.mark.skipif(os.name != "posix", reason="POSIX directory permissions")
def test_backup_permissions_skip_redundant_chmod_but_repair_changed_modes(monkeypatch, tmp_path):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "true")
    coordinator = coordinator_for(tmp_path)
    coordinator.prepare_session("/workspace", "session")
    directory = tmp_path / "state/session-backup-coordinator/project/session"
    chmod = os.chmod
    calls = []

    def recorded(path, mode, *args, **kwargs):
        calls.append(Path(path))
        return chmod(path, mode, *args, **kwargs)

    monkeypatch.setattr(os, "chmod", recorded)
    coordinator.prepare_session("/workspace", "session")
    assert calls == []
    chmod(directory, 0o755)
    coordinator.prepare_session("/workspace", "session")
    assert calls == [directory] and directory.stat().st_mode & 0o777 == 0o700


@pytest.mark.skipif(os.name != "posix", reason="POSIX symlinks")
def test_backup_preparation_rejects_symlinked_directory_and_lock(monkeypatch, tmp_path):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "true")
    coordinator = coordinator_for(tmp_path)
    coordinator.prepare_session("/workspace", "session")
    directory = tmp_path / "state/session-backup-coordinator/project/session"
    target = tmp_path / "outside"
    target.write_text("unchanged", encoding="utf-8")
    lock = directory / "coordinator.lock"
    lock.unlink()
    lock.symlink_to(target)
    with pytest.raises(OSError):
        coordinator.prepare_session("/workspace", "session")
    assert target.read_text(encoding="utf-8") == "unchanged"
    link = tmp_path / "directory-link"
    link.symlink_to(directory, target_is_directory=True)
    with pytest.raises(OSError):
        coordinator._ensure_private_directory(link)


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["normal", "pipeline"])
@pytest.mark.parametrize("enabled,fails", [(True, False), (True, True), (False, False)])
async def test_backup_preparation_overlaps_model_wait_without_progress_or_extra_logs(
    monkeypatch, tmp_path, caplog, mode, enabled, fails
):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", str(enabled))
    monkeypatch.setenv("IAC_CODE_A2A_PROGRESS_ENABLED", "false")
    executor = object.__new__(IacCodeA2AExecutor)
    executor._task_store = SimpleNamespace(
        get_context_record=AsyncMock(return_value=SimpleNamespace(cwd=str(tmp_path), session_id="s1"))
    )
    started, release = threading.Event(), threading.Event()
    calls = []

    def prepare(*args):
        calls.append(args)
        started.set()
        assert release.wait(3)
        if fails:
            raise OSError("unavailable speculative storage")

    executor._backup_coordinator = SimpleNamespace(enabled=True, prepare_session=prepare)
    events = []

    async def execute(context, queue):
        notify_progress("llm_request_started")
        notify_progress("llm_request_started")
        if enabled:
            assert await asyncio.to_thread(started.wait, 3)
        events.append("model response")
        release.set()
        events.append("effective display")

    monkeypatch.setattr(executor, "_execute_request", execute)
    context = SimpleNamespace(
        context_id="ctx", task_id="task", message=SimpleNamespace(metadata={"iac_code": {"run_mode": mode}})
    )
    await executor.execute(context, AsyncMock())
    assert len(calls) == int(enabled)
    assert events == ["model response", "effective display"]
    assert not caplog.records


def test_recovery_lock_wait_and_state_read_are_separate_and_summary_only(monkeypatch, tmp_path, caplog):
    from iac_code.a2a import execution_control as module

    caplog.set_level(20, logger="iac_code.services.first_token_timing")
    clock = Clock()
    timing = RequestTiming("recovery-probe", clock_ns=clock)
    store = _RecoverableInputAdmissionStore(tmp_path)
    original = module.cross_process_file_lock

    @contextmanager
    def delayed_lock(path):
        clock.advance(37)
        with original(path):
            yield

    load = store._load_document

    def delayed_read(path):
        clock.advance(13)
        return load(path)

    monkeypatch.setattr(module, "cross_process_file_lock", delayed_lock)
    monkeypatch.setattr(store, "_load_document", delayed_read)
    with use_request_timing(timing):
        result = store.reserve_result(
            _RecoverableInputAdmission(
                token="recovery-test", context_id="ctx", task_id="task", owner="owner", expires_at=time.time() + 60
            )
        )
    assert result.admitted
    assert timing.phase_totals_ms["recovery_file_lock_wait"] == 37
    assert timing.phase_totals_ms["recovery_state_read"] >= 26
    assert caplog.records == []
    assert str(tmp_path) not in json.dumps(timing.timeline)


@pytest.mark.asyncio
async def test_cancelled_request_waits_for_its_preparation_thread(monkeypatch, tmp_path):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "true")
    monkeypatch.setenv("IAC_CODE_A2A_PROGRESS_ENABLED", "false")
    executor = object.__new__(IacCodeA2AExecutor)
    executor._task_store = SimpleNamespace(
        get_context_record=AsyncMock(return_value=SimpleNamespace(cwd=str(tmp_path), session_id="s1"))
    )
    started, release, finished = threading.Event(), threading.Event(), threading.Event()

    def prepare(*args):
        started.set()
        assert release.wait(3)
        finished.set()

    executor._backup_coordinator = SimpleNamespace(enabled=True, prepare_session=prepare)

    async def execute(*args):
        notify_progress("llm_request_started")
        await asyncio.Event().wait()

    monkeypatch.setattr(executor, "_execute_request", execute)
    request = asyncio.create_task(
        executor.execute(SimpleNamespace(context_id="ctx", task_id="task", message=None), AsyncMock())
    )
    try:
        assert await asyncio.to_thread(started.wait, 3)
        request.cancel()
        await asyncio.sleep(0)
        assert not request.done()
    finally:
        release.set()
    with pytest.raises(asyncio.CancelledError):
        await request
    assert finished.is_set()


@pytest.mark.asyncio
async def test_prepared_backup_still_requires_exact_durable_capture_and_receipt(monkeypatch, tmp_path):
    from tests.a2a.test_backup_registration_cancel import _RegistrationCancellationFixture

    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "true")
    fixture = _RegistrationCancellationFixture(monkeypatch, tmp_path)
    fixture.history.write_text("prepared-boundary\n", encoding="utf-8")
    fixture.coordinator.prepare_session("/repo", "s1")
    assert fixture.worker.scan_snapshots() == []
    handoff = await fixture.register("exec-prepared")
    assert handoff.staged_committed and handoff.snapshot_generation == 1
    snapshots = fixture.worker.scan_snapshots()
    assert len(snapshots) == 1
    fixture.worker.publish_snapshot(snapshots[0])
    assert (fixture.backup_root / "projects" / fixture.session_dir.parent.name / "s1" / "session.jsonl").read_text(
        encoding="utf-8"
    ) == ("prepared-boundary\n")


@pytest.mark.asyncio
@pytest.mark.parametrize("submission_fails", [False, True])
async def test_optional_prefetch_failure_keeps_original_validation(monkeypatch, tmp_path, submission_fails):
    monkeypatch.setenv("IAC_CODE_A2A_EXTREME_PERFORMANCE", "true")
    persistence = A2APersistenceStore(tmp_path)
    handler, params = handler_for(A2ATaskStore(persistence=persistence))
    validate = Mock()
    monkeypatch.setattr(handler, "_validate_pipeline_message_request", validate)
    if submission_fails:
        monkeypatch.setattr(asyncio.get_running_loop(), "run_in_executor", Mock(side_effect=RuntimeError("closing")))
    else:
        monkeypatch.setattr(persistence, "prefetch_context", Mock(side_effect=OSError("unavailable")))
    await handler._prepare_message_request(params)
    validate.assert_called_once_with(params)
