"""Regression test for sidecar path migration (问题 4)."""

import asyncio
import hashlib
import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest
import yaml

from iac_code.agent.message import ImageBlock, Message, TextBlock, ToolResultBlock
from iac_code.pipeline.engine.events import PipelineEvent, PipelineEventType
from iac_code.pipeline.engine.session import PipelineSession
from iac_code.pipeline.engine.types import StepResult, StepStatus
from iac_code.services.session_metadata import SESSION_LAYOUT_VERSION_V2, SessionMetadata, write_session_metadata
from iac_code.services.session_storage import SessionStorage
from iac_code.types.stream_events import AskUserQuestionEvent
from iac_code.utils import project_paths


def _symlink_or_skip(target: Path, link: Path, *, target_is_directory: bool = False) -> None:
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"symlink creation unsupported: {exc}")


def _seed_minimal_pipeline_sidecar(session_dir: Path) -> Path:
    pipeline_dir = session_dir / "pipeline"
    pipeline_dir.mkdir(parents=True, exist_ok=True)
    (pipeline_dir / "meta.yaml").write_text("status: running\n", encoding="utf-8")
    return pipeline_dir


def _stub_session_storage(tmp_path: Path):
    """Mimic main's SessionStorage shape for session_dir / session_path."""
    storage = MagicMock()
    sessions_root = tmp_path / "projects" / "proj"
    sessions_root.mkdir(parents=True, exist_ok=True)
    storage.session_dir.side_effect = lambda cwd, sid: sessions_root / sid
    storage.v2_session_dir.side_effect = lambda cwd, sid: sessions_root / sid
    storage.session_path.side_effect = lambda cwd, sid: sessions_root / sid / "session.jsonl"
    return storage


def _build_runner(
    tmp_path: Path,
    *,
    resume_from_sidecar: bool = False,
    prerequisite_resolution: dict | None = None,
    pipeline_dir: Path | None = None,
):
    if pipeline_dir is None:
        pipeline_dir = tmp_path / "pipe"
        pipeline_dir.mkdir(exist_ok=True)
        (pipeline_dir / "pipeline.yaml").write_text(
            yaml.dump(
                {
                    "name": "t",
                    "context_dependencies": {"x": []},
                    "steps": [{"id": "s1", "conclusion_field": "x", "forward": None, "prompt": "prompts/s1.md"}],
                }
            ),
            encoding="utf-8",
        )
        prompts_dir = pipeline_dir / "prompts"
        prompts_dir.mkdir(exist_ok=True)
        (prompts_dir / "s1.md").write_text("step 1", encoding="utf-8")
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    kwargs = {
        "pipeline_dir": pipeline_dir,
        "provider_manager": MagicMock(),
        "base_tool_registry": MagicMock(),
        "session_storage": _stub_session_storage(tmp_path),
        "session_id": "sess123",
        "cwd": "/proj",
        "resume_from_sidecar": resume_from_sidecar,
    }
    if prerequisite_resolution is not None:
        kwargs["prerequisite_resolution"] = prerequisite_resolution
    return PipelineRunner(**kwargs)


def _build_feature_gated_review_pipeline(tmp_path: Path) -> Path:
    pipeline_dir = tmp_path / "feature_gated_pipe"
    pipeline_dir.mkdir(exist_ok=True)
    (pipeline_dir / "pipeline.yaml").write_text(
        yaml.dump(
            {
                "name": "t",
                "feature_flags": {"enable_reviewing": {"default": True}},
                "context_dependencies": {"x": [], "review": ["x"]},
                "steps": [
                    {"id": "s1", "conclusion_field": "x", "forward": "review", "prompt": "prompts/s1.md"},
                    {
                        "id": "review",
                        "conclusion_field": "review",
                        "forward": None,
                        "prompt": "prompts/review.md",
                        "enabled_when": "enable_reviewing",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    prompts_dir = pipeline_dir / "prompts"
    prompts_dir.mkdir(exist_ok=True)
    (prompts_dir / "s1.md").write_text("step 1", encoding="utf-8")
    (prompts_dir / "review.md").write_text("review", encoding="utf-8")
    return pipeline_dir


def _pipeline_dir(tmp_path: Path) -> Path:
    pipeline_dir = tmp_path / "pipe-real-storage"
    pipeline_dir.mkdir(exist_ok=True)
    (pipeline_dir / "pipeline.yaml").write_text(
        yaml.dump(
            {
                "name": "t",
                "context_dependencies": {"x": []},
                "steps": [{"id": "s1", "conclusion_field": "x", "forward": None, "prompt": "prompts/s1.md"}],
            }
        ),
        encoding="utf-8",
    )
    prompts_dir = pipeline_dir / "prompts"
    prompts_dir.mkdir(exist_ok=True)
    (prompts_dir / "s1.md").write_text("step 1", encoding="utf-8")
    return pipeline_dir


def test_runner_creates_v2_metadata_before_session_sidecar(tmp_path: Path) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    storage = SessionStorage(projects_dir=tmp_path / "projects")

    runner = PipelineRunner(
        pipeline_dir=_pipeline_dir(tmp_path),
        provider_manager=MagicMock(),
        base_tool_registry=MagicMock(),
        session_storage=storage,
        session_id="sess123",
        cwd="/proj",
    )

    metadata = storage.read_metadata("/proj", "sess123")
    assert metadata is not None
    assert metadata.layout_version == SESSION_LAYOUT_VERSION_V2
    assert runner.session is not None
    assert runner.session.session_dir == storage.session_dir("/proj", "sess123") / "pipeline"


def test_runner_uses_writable_legacy_sidecar_placeholder_for_legacy_file(tmp_path: Path) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    storage = SessionStorage(projects_dir=tmp_path / "projects")
    legacy_path = storage.legacy_session_path("/proj", "sess123")
    legacy_path.parent.mkdir(parents=True)
    legacy_path.write_text('{"role":"user","content":"legacy"}\n', encoding="utf-8")

    runner = PipelineRunner(
        pipeline_dir=_pipeline_dir(tmp_path),
        provider_manager=MagicMock(),
        base_tool_registry=MagicMock(),
        session_storage=storage,
        session_id="sess123",
        cwd="/proj",
    )

    placeholder_dir = storage.session_dir("/proj", "sess123")
    assert runner.session is not None
    assert runner.session.session_dir == placeholder_dir / "pipeline"
    runner._save_running_sync("s1", reason="first legacy pipeline state")
    assert legacy_path.exists()
    assert (placeholder_dir / "pipeline" / "meta.yaml").exists()
    assert not (legacy_path.parent / "sess123" / "pipeline").exists()


@pytest.mark.parametrize("sidecar_file", [None, "usage.jsonl", "permission-audit.jsonl"])
def test_runner_uses_legacy_sidecar_placeholder_for_non_pipeline_sidecar_shadow(
    tmp_path: Path,
    sidecar_file: str | None,
) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    storage = SessionStorage(projects_dir=tmp_path / "projects")
    legacy_path = storage.legacy_session_path("/proj", "sess123")
    legacy_path.parent.mkdir(parents=True)
    legacy_path.write_text('{"role":"user","content":"legacy"}\n', encoding="utf-8")
    shadow_dir = legacy_path.parent / "sess123"
    shadow_dir.mkdir()
    if sidecar_file is not None:
        (shadow_dir / sidecar_file).write_text("", encoding="utf-8")

    runner = PipelineRunner(
        pipeline_dir=_pipeline_dir(tmp_path),
        provider_manager=MagicMock(),
        base_tool_registry=MagicMock(),
        session_storage=storage,
        session_id="sess123",
        cwd="/proj",
    )

    placeholder_dir = storage._legacy_sidecar_placeholder_dir(legacy_path)
    assert runner.session is not None
    assert runner.session.session_dir == placeholder_dir / "pipeline"
    runner._save_running_sync("s1", reason="legacy pipeline state")
    assert (placeholder_dir / "pipeline" / "meta.yaml").exists()
    assert not (shadow_dir / "pipeline").exists()


def test_runner_restores_existing_sidecar_for_legacy_flat_session(tmp_path: Path) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    storage = SessionStorage(projects_dir=tmp_path / "projects")
    legacy_path = storage.legacy_session_path("/proj", "sess123")
    legacy_path.parent.mkdir(parents=True)
    legacy_path.write_text('{"role":"user","content":"legacy","cwd":"/proj"}\n', encoding="utf-8")
    pipeline_dir = _pipeline_dir(tmp_path)
    sidecar_dir = legacy_path.parent / "sess123" / "pipeline"
    sidecar_dir.mkdir(parents=True)
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s1",
                "step_ids": ["s1"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 0,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "running"},
                },
                "updated_at": 0.0,
                "reason": "seeded legacy sidecar",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(yaml.dump({}), encoding="utf-8")

    runner = PipelineRunner(
        pipeline_dir=pipeline_dir,
        provider_manager=MagicMock(),
        base_tool_registry=MagicMock(),
        session_storage=storage,
        session_id="sess123",
        cwd="/proj",
        resume_from_sidecar=True,
    )

    assert runner.session is not None
    assert runner.session.session_dir == sidecar_dir
    assert runner.sidecar_restore_result is not None
    assert runner.sidecar_restore_result.ok is True
    assert runner.state_machine.current_step.step_id == "s1"


def test_runner_restores_long_cwd_legacy_sidecar_despite_current_metadata_shadow(tmp_path: Path) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    cwd = "x" * (project_paths.MAX_SANITIZED_LENGTH + 50)
    projects_dir = tmp_path / "projects"
    current_project_dir, *_, legacy_project_dir = project_paths.project_dir_candidates(cwd, projects_dir)
    session_id = "sess123"
    write_session_metadata(
        current_project_dir / session_id,
        SessionMetadata(session_id=session_id, cwd=cwd, layout_version=SESSION_LAYOUT_VERSION_V2),
    )
    storage = SessionStorage(projects_dir=projects_dir)
    pipeline_dir = _pipeline_dir(tmp_path)
    sidecar_dir = legacy_project_dir / session_id / "pipeline"
    sidecar_dir.mkdir(parents=True)
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s1",
                "step_ids": ["s1"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 0,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "running"},
                },
                "updated_at": 0.0,
                "reason": "seeded legacy sidecar",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(yaml.dump({}), encoding="utf-8")

    runner = PipelineRunner(
        pipeline_dir=pipeline_dir,
        provider_manager=MagicMock(),
        base_tool_registry=MagicMock(),
        session_storage=storage,
        session_id=session_id,
        cwd=cwd,
        resume_from_sidecar=True,
    )

    assert runner.session is not None
    assert runner.session.session_dir == sidecar_dir
    assert runner.sidecar_restore_result is not None
    assert runner.sidecar_restore_result.ok is True
    assert runner.state_machine.current_step.step_id == "s1"
    assert not (current_project_dir / session_id / "pipeline").exists()


def test_writable_pipeline_sidecar_allows_usage_lock_file(tmp_path: Path) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    session_dir = tmp_path / "session"
    session_dir.mkdir()
    (session_dir / "usage.jsonl").write_text("", encoding="utf-8")
    (session_dir / ".usage.jsonl.lock").write_text("", encoding="utf-8")

    assert PipelineRunner._writable_pipeline_sidecar_session_dir(session_dir) == session_dir


def test_existing_pipeline_sidecar_rejects_symlinked_session_root(tmp_path: Path) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    external_session_dir = tmp_path / "external-session"
    _seed_minimal_pipeline_sidecar(external_session_dir)
    symlinked_session_dir = tmp_path / "session-link"
    _symlink_or_skip(external_session_dir, symlinked_session_dir, target_is_directory=True)

    assert PipelineRunner._existing_pipeline_sidecar_session_dir(symlinked_session_dir) is None


def test_existing_pipeline_sidecar_rejects_symlinked_pipeline_dir(tmp_path: Path) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    session_dir = tmp_path / "session"
    session_dir.mkdir()
    external_pipeline_dir = tmp_path / "external-pipeline"
    external_pipeline_dir.mkdir()
    (external_pipeline_dir / "meta.yaml").write_text("status: running\n", encoding="utf-8")
    _symlink_or_skip(external_pipeline_dir, session_dir / "pipeline", target_is_directory=True)

    assert PipelineRunner._existing_pipeline_sidecar_session_dir(session_dir) is None


def test_existing_pipeline_sidecar_rejects_symlinked_marker_file(tmp_path: Path) -> None:
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    session_dir = tmp_path / "session"
    pipeline_dir = session_dir / "pipeline"
    pipeline_dir.mkdir(parents=True)
    external_marker = tmp_path / "external-meta.yaml"
    external_marker.write_text("status: running\n", encoding="utf-8")
    _symlink_or_skip(external_marker, pipeline_dir / "meta.yaml")

    assert PipelineRunner._existing_pipeline_sidecar_session_dir(session_dir) is None


def _build_two_step_runner(tmp_path: Path, *, resume_from_sidecar: bool = False, max_rollbacks: int = 3):
    pipeline_dir = tmp_path / "pipe"
    pipeline_dir.mkdir(exist_ok=True)
    (pipeline_dir / "pipeline.yaml").write_text(
        yaml.dump(
            {
                "name": "t",
                "context_dependencies": {"x": [], "y": ["x"]},
                "max_rollbacks": max_rollbacks,
                "steps": [
                    {"id": "s1", "conclusion_field": "x", "forward": "s2", "prompt": "prompts/s1.md"},
                    {
                        "id": "s2",
                        "conclusion_field": "y",
                        "forward": None,
                        "prompt": "prompts/s2.md",
                        "rollback": [{"target": "s1", "condition": "revise"}],
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    prompts_dir = pipeline_dir / "prompts"
    prompts_dir.mkdir(exist_ok=True)
    (prompts_dir / "s1.md").write_text("step 1", encoding="utf-8")
    (prompts_dir / "s2.md").write_text("step 2", encoding="utf-8")
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    return PipelineRunner(
        pipeline_dir=pipeline_dir,
        provider_manager=MagicMock(),
        base_tool_registry=MagicMock(),
        session_storage=_stub_session_storage(tmp_path),
        session_id="sess123",
        cwd="/proj",
        resume_from_sidecar=resume_from_sidecar,
    )


def _build_attempt_sanitizer_runner(tmp_path: Path, *, resume_from_sidecar: bool = False):
    pipeline_dir = tmp_path / "pipe"
    pipeline_dir.mkdir(exist_ok=True)
    step_ids = [f"s{i}" for i in range(1, 6)]
    (pipeline_dir / "pipeline.yaml").write_text(
        yaml.dump(
            {
                "name": "t",
                "context_dependencies": {f"x{i}": [] for i in range(1, 6)},
                "steps": [
                    {
                        "id": step_id,
                        "conclusion_field": f"x{i}",
                        "forward": step_ids[i] if i < len(step_ids) else None,
                        "prompt": f"prompts/{step_id}.md",
                    }
                    for i, step_id in enumerate(step_ids, start=1)
                ],
            }
        ),
        encoding="utf-8",
    )
    prompts_dir = pipeline_dir / "prompts"
    prompts_dir.mkdir(exist_ok=True)
    for step_id in step_ids:
        (prompts_dir / f"{step_id}.md").write_text(step_id, encoding="utf-8")

    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    return PipelineRunner(
        pipeline_dir=pipeline_dir,
        provider_manager=MagicMock(),
        base_tool_registry=MagicMock(),
        session_storage=_stub_session_storage(tmp_path),
        session_id="sess123",
        cwd="/proj",
        resume_from_sidecar=resume_from_sidecar,
    )


def test_sidecar_under_session_directory(tmp_path):
    """问题 4：sidecar 应该在 <session_id>/pipeline/ 里，不再 <session_id>.pipeline/ 平级。"""
    runner = _build_runner(tmp_path)
    assert runner.session is not None
    expected = tmp_path / "projects" / "proj" / "sess123" / "pipeline"
    assert runner.session.session_dir == expected


def test_legacy_sidecar_path_not_used(tmp_path):
    """问题 4：旧的 <session_id>.pipeline/ 路径绝对不应被新代码使用。"""
    runner = _build_runner(tmp_path)
    assert runner.session is not None
    sidecar_str = str(runner.session.session_dir)
    assert ".pipeline" not in sidecar_str  # 旧后缀不能出现


def test_save_running_sync_persists_prerequisite_resolution_metadata(tmp_path):
    prerequisite_resolution = {
        "feature_flags": {"enable_reviewing": False},
        "decisions": {"infraguard": {"status": "missing"}},
        "env_overrides": {"PATH": "/tmp/tools"},
    }
    runner = _build_runner(tmp_path, prerequisite_resolution=prerequisite_resolution)

    runner._save_running_sync("s1", reason="test prerequisites")

    meta = yaml.safe_load(runner.session.meta_path.read_text(encoding="utf-8"))
    assert meta["prerequisites"] == prerequisite_resolution


def test_pipeline_session_peek_prerequisites_sync_returns_stored_dict_and_ignores_invalid(tmp_path):
    missing_session = PipelineSession(tmp_path / "missing")
    assert missing_session.peek_prerequisites_sync() == {}

    session = PipelineSession(tmp_path / "pipeline")
    session.session_dir.mkdir()
    prerequisites = {
        "feature_flags": {"enable_reviewing": False},
        "decisions": {"infraguard": {"status": "missing"}},
        "env_overrides": {},
    }
    session.meta_path.write_text(
        yaml.dump({"status": "running", "prerequisites": prerequisites}),
        encoding="utf-8",
    )
    assert session.peek_prerequisites_sync() == prerequisites

    session.meta_path.write_text(yaml.dump({"prerequisites": ["invalid"]}), encoding="utf-8")
    assert session.peek_prerequisites_sync() == {}

    session.meta_path.write_text("[not, metadata]", encoding="utf-8")
    assert session.peek_prerequisites_sync() == {}

    session.meta_path.write_text(":\n", encoding="utf-8")
    assert session.peek_prerequisites_sync() == {}


@pytest.mark.asyncio
async def test_resume_from_sidecar_kwarg_restores_state(tmp_path):
    """问题 4：PipelineRunner(resume_from_sidecar=True) 应在 __init__ 后自动 restore。"""
    # First build a runner without resume to learn its sidecar path; pre-seed
    # that location with persisted state, then build a second runner with
    # resume_from_sidecar=True and assert it picked up the persisted step.
    runner = _build_runner(tmp_path)
    sidecar_dir = runner.session.session_dir
    pipeline_dir = tmp_path / "pipe"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s1",
                "step_ids": ["s1"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 0,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "running"},
                },
                "updated_at": 0.0,
                "reason": "seeded test sidecar",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(
        yaml.dump({}),
        encoding="utf-8",
    )

    runner2 = _build_runner(tmp_path, resume_from_sidecar=True)
    assert runner2.state_machine.current_step.step_id == "s1"


def test_resume_from_sidecar_uses_stored_feature_flags_before_identity_validation(monkeypatch, tmp_path):
    import iac_code.pipeline as pipeline_module

    pipeline_dir = _build_feature_gated_review_pipeline(tmp_path)
    storage = _stub_session_storage(tmp_path)
    sidecar_dir = storage.session_dir("/proj", "sess123") / "pipeline"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    prerequisite_resolution = {
        "feature_flags": {"enable_reviewing": False},
        "decisions": {"infraguard": {"status": "missing"}},
        "env_overrides": {},
    }
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s1",
                "step_ids": ["s1"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 0,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "running"},
                },
                "updated_at": 0.0,
                "reason": "seeded with review disabled",
                "prerequisites": prerequisite_resolution,
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(yaml.dump({}), encoding="utf-8")
    monkeypatch.setattr(pipeline_module, "discover_pipelines", lambda: {"feature_review": pipeline_dir})

    runner = pipeline_module.create_pipeline(
        "feature_review",
        provider_manager=MagicMock(),
        base_tool_registry=MagicMock(),
        session_storage=storage,
        session_id="sess123",
        cwd="/proj",
        resume_from_sidecar=True,
    )

    assert [step.step_id for step in runner._loaded.steps] == ["s1"]
    assert runner._loaded.feature_flags["enable_reviewing"] is False
    assert runner.sidecar_restore_result is not None
    assert runner.sidecar_restore_result.ok is True
    assert runner.sidecar_restore_result.reason != "pipeline_identity_mismatch"


def test_direct_resume_from_sidecar_uses_stored_feature_flags_before_identity_validation(tmp_path):
    pipeline_dir = _build_feature_gated_review_pipeline(tmp_path)
    storage = _stub_session_storage(tmp_path)
    sidecar_dir = storage.session_dir("/proj", "sess123") / "pipeline"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    prerequisite_resolution = {
        "feature_flags": {"enable_reviewing": False},
        "decisions": {"infraguard": {"status": "missing"}},
        "env_overrides": {},
    }
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s1",
                "step_ids": ["s1"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 0,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "running"},
                },
                "updated_at": 0.0,
                "reason": "seeded with review disabled",
                "prerequisites": prerequisite_resolution,
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(yaml.dump({}), encoding="utf-8")

    runner = _build_runner(tmp_path, pipeline_dir=pipeline_dir, resume_from_sidecar=True)

    assert [step.step_id for step in runner._loaded.steps] == ["s1"]
    assert runner._loaded.feature_flags["enable_reviewing"] is False
    assert runner.sidecar_restore_result is not None
    assert runner.sidecar_restore_result.ok is True
    assert runner.sidecar_restore_result.reason != "pipeline_identity_mismatch"


def test_resume_from_sidecar_kwarg_exposes_failed_restore_result(tmp_path):
    runner = _build_two_step_runner(tmp_path)
    sidecar_dir = runner.session.session_dir
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s2",
                "step_ids": ["different"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": "old",
                "state_machine": {
                    "current_index": 1,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "completed", "s2": "running"},
                },
                "updated_at": 0.0,
                "reason": "seeded mismatch",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(yaml.dump({}), encoding="utf-8")

    runner2 = _build_two_step_runner(tmp_path, resume_from_sidecar=True)

    assert runner2.state_machine.current_step.step_id == "s1"
    assert runner2.sidecar_restore_result is not None
    assert runner2.sidecar_restore_result.ok is False
    assert runner2.sidecar_restore_result.reason == "pipeline_identity_mismatch"


@pytest.mark.parametrize(
    ("state_machine", "context", "reason"),
    [
        ({}, {}, "invalid_meta"),
        (
            {
                "current_index": 0,
                "rollback_count": 0,
                "interrupt_rollback_count": 0,
                "step_statuses": {"s1": "running"},
            },
            {"x": {}},
            "invalid_context",
        ),
    ],
)
def test_resume_from_sidecar_kwarg_gracefully_rejects_malformed_snapshot(tmp_path, state_machine, context, reason):
    runner = _build_runner(tmp_path)
    sidecar_dir = runner.session.session_dir
    pipeline_dir = tmp_path / "pipe"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s1",
                "step_ids": ["s1"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": state_machine,
                "updated_at": 0.0,
                "reason": "seeded malformed snapshot",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(yaml.dump(context), encoding="utf-8")

    runner2 = _build_runner(tmp_path, resume_from_sidecar=True)

    assert runner2.state_machine.current_step.step_id == "s1"
    assert runner2.sidecar_restore_result is not None
    assert runner2.sidecar_restore_result.ok is False
    assert runner2.sidecar_restore_result.reason == reason


def test_resume_from_sidecar_preserves_configured_max_rollbacks(tmp_path):
    runner = _build_two_step_runner(tmp_path, max_rollbacks=1)
    sidecar_dir = runner.session.session_dir
    pipeline_dir = tmp_path / "pipe"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s2",
                "step_ids": ["s1", "s2"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 1,
                    "rollback_count": 1,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "completed", "s2": "running"},
                },
                "updated_at": 0.0,
                "reason": "seeded rollback limit",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(
        yaml.dump(
            {
                "x": {"value": {"value": "x"}, "version": 1, "stale": False, "updated_at": 0.0, "history": []},
                "y": {"value": None, "version": 0, "stale": False, "updated_at": None, "history": []},
            }
        ),
        encoding="utf-8",
    )

    runner2 = _build_two_step_runner(tmp_path, resume_from_sidecar=True, max_rollbacks=1)

    assert runner2.sidecar_restore_result is not None
    assert runner2.sidecar_restore_result.ok is True
    with pytest.raises(ValueError, match="Max rollbacks"):
        runner2.state_machine.rollback("s1", "again")


def test_resume_from_sidecar_sanitizes_step_attempts(tmp_path):
    runner = _build_attempt_sanitizer_runner(tmp_path)
    sidecar_dir = runner.session.session_dir
    pipeline_dir = tmp_path / "pipe"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s1",
                "step_ids": ["s1", "s2", "s3", "s4", "s5"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 0,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {
                        "s1": "running",
                        "s2": "pending",
                        "s3": "pending",
                        "s4": "pending",
                        "s5": "pending",
                    },
                    "step_attempts": {
                        "s1": True,
                        "s2": "2",
                        "s3": 0,
                        "s4": -1,
                        "s5": 3,
                        "unknown": 4,
                        99: 5,
                    },
                },
                "updated_at": 0.0,
                "reason": "seeded malformed step attempts",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(yaml.dump({}), encoding="utf-8")

    runner2 = _build_attempt_sanitizer_runner(tmp_path, resume_from_sidecar=True)

    assert runner2.sidecar_restore_result is not None
    assert runner2.sidecar_restore_result.ok is True
    assert runner2._step_attempts == {"s5": 3}


def test_resume_from_sidecar_without_step_attempts_uses_empty_attempts(tmp_path):
    runner = _build_runner(tmp_path)
    sidecar_dir = runner.session.session_dir
    pipeline_dir = tmp_path / "pipe"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "running",
                "current_step": "s1",
                "step_ids": ["s1"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 0,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "running"},
                },
                "updated_at": 0.0,
                "reason": "seeded old sidecar",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(yaml.dump({}), encoding="utf-8")

    runner2 = _build_runner(tmp_path, resume_from_sidecar=True)

    assert runner2.sidecar_restore_result is not None
    assert runner2.sidecar_restore_result.ok is True
    assert runner2._step_attempts == {}


@pytest.mark.asyncio
async def test_resume_from_sidecar_preserves_step_attempts_after_parent_rollback(tmp_path):
    runner = _build_two_step_runner(tmp_path)
    seen: dict[str, int] = {"s1": 0, "s2": 0}

    async def fake_execute(step, context, session_id, user_message=None, **kwargs):
        seen[step.step_id] += 1
        conclusion = {"value": f"{step.step_id}-{seen[step.step_id]}"}
        context.set_conclusion(step.conclusion_field, conclusion)
        rollback_request = ("s1", "revise") if step.step_id == "s2" and seen["s2"] == 1 else None
        yield StepResult(
            step_id=step.step_id,
            status=StepStatus.COMPLETED,
            conclusion=conclusion,
            rollback_request=rollback_request,
        )

    runner._step_executor.execute = fake_execute

    stream = runner.run("hello")
    try:
        async for event in stream:
            if isinstance(event, PipelineEvent) and event.type == PipelineEventType.ROLLBACK_TRIGGERED:
                break
    finally:
        await stream.aclose()

    runner2 = _build_two_step_runner(tmp_path, resume_from_sidecar=True)
    runner2._observability.step_started = MagicMock()

    async def fake_resume_execute(step, context, session_id, user_message=None, **kwargs):
        conclusion = {"value": step.step_id}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner2._step_executor.execute = fake_resume_execute

    async for _event in runner2.continue_from_sidecar():
        pass

    assert [
        (call.kwargs["step_id"], call.kwargs["step_attempt"])
        for call in runner2._observability.step_started.call_args_list
    ] == [("s1", 2), ("s2", 2)]


@pytest.mark.asyncio
async def test_canceled_started_attempt_is_unsafe_and_never_reexecutes_step(tmp_path):
    runner = _build_two_step_runner(tmp_path)
    initial_calls: list[str] = []

    async def execute_until_cancel(step, context, session_id, user_message=None, **_kwargs):
        initial_calls.append(step.step_id)
        if step.step_id == "s1":
            conclusion = {"value": "already-created"}
            context.set_conclusion(step.conclusion_field, conclusion)
            yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)
            return
        await asyncio.Event().wait()
        yield

    runner._step_executor.execute = execute_until_cancel
    stream = runner.run("create infrastructure")
    async for event in stream:
        if isinstance(event, PipelineEvent) and event.type == PipelineEventType.STEP_STARTED and event.step_id == "s2":
            runner.mark_execution_terminated("canceled by control plane")
            break

    assert runner.state_machine.current_step_index == 1
    restored = _build_two_step_runner(tmp_path, resume_from_sidecar=True)
    restore_result = restored.restore_canceled_checkpoint_sync()
    assert restore_result.ok is True
    assert restore_result.status == "canceled"
    assert restored.state_machine.current_step_index == 1
    await stream.aclose()
    resumed_calls: list[str] = []

    async def resume_current_step(step, context, session_id, user_message=None, **_kwargs):
        resumed_calls.append(step.step_id)
        conclusion = {"value": "continued"}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    restored._step_executor.execute = resume_current_step
    safety = restored.canceled_checkpoint_safety()

    assert initial_calls == ["s1"]
    assert safety.safe is False
    assert safety.reason == "active_attempt_outcome_unverified"
    assert resumed_calls == []
    assert restored.context.get_conclusion("x") == {"value": "already-created"}


@pytest.mark.asyncio
async def test_canceled_step_boundary_continues_without_repeating_completed_step(tmp_path):
    runner = _build_two_step_runner(tmp_path)

    async def complete_steps(step, context, session_id, user_message=None, **_kwargs):
        conclusion = {"value": f"completed-{step.step_id}"}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner._step_executor.execute = complete_steps
    stream = runner.run("create infrastructure")
    async for event in stream:
        if isinstance(event, PipelineEvent) and event.type == PipelineEventType.STEP_COMPLETED:
            runner.mark_execution_terminated("canceled at step boundary")
            break

    restored = _build_two_step_runner(tmp_path, resume_from_sidecar=True)
    restore_result = restored.restore_canceled_checkpoint_sync()
    await stream.aclose()
    assert restore_result.ok is True
    assert restored.canceled_checkpoint_safety().safe is True

    resumed_calls: list[str] = []

    async def resume_next(step, context, session_id, user_message=None, **_kwargs):
        resumed_calls.append(step.step_id)
        conclusion = {"value": "continued"}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    restored._step_executor.execute = resume_next
    async for _event in restored.continue_from_sidecar():
        pass

    assert resumed_calls == ["s2"]
    assert restored.context.get_conclusion("x") == {"value": "completed-s1"}


@pytest.mark.asyncio
async def test_continue_from_sidecar_reuses_persisted_current_step_user_input(tmp_path):
    runner = _build_two_step_runner(tmp_path)
    runner._set_current_step_user_input("选择一个已有vpc，创建一个vswitch")
    await runner._save_running("s1", reason="step started")

    runner2 = _build_two_step_runner(tmp_path, resume_from_sidecar=True)
    seen_user_messages: list[str | None] = []

    async def fake_execute(step, context, session_id, user_message=None, **_kwargs):
        seen_user_messages.append(user_message)
        conclusion = {"value": step.step_id}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner2._step_executor.execute = fake_execute

    async for _event in runner2.continue_from_sidecar():
        if seen_user_messages:
            break

    assert seen_user_messages == ["选择一个已有vpc，创建一个vswitch"]


@pytest.mark.asyncio
@pytest.mark.parametrize("input_in_transcript", [False, True])
async def test_restored_text_input_is_not_lost_between_sidecar_and_transcript_writes(
    tmp_path,
    monkeypatch,
    input_in_transcript,
):
    monkeypatch.setenv("IAC_CODE_TELEMETRY_E2E_USER_ID", "iac_user_e2e_" + "0" * 32)
    runner = _build_two_step_runner(tmp_path)
    choice = "Use the existing VPC and create one VSwitch."
    attempt = runner._ensure_parent_attempt("s1")
    assert runner._transcript_storage is not None
    history = [Message(role="assistant", content="Which resources should be used?")]
    if input_in_transcript:
        history.append(Message(role="user", content=choice))
    for message in history:
        runner._transcript_storage.append(str(tmp_path), attempt["transcript_id"], message)
    runner._set_current_step_user_input(choice)
    await runner._save_running("s1", reason="user input received")

    restored = _build_two_step_runner(tmp_path, resume_from_sidecar=True)
    captured = {}

    async def execute(step, context, session_id, user_message=None, **kwargs):
        captured["user_message"] = user_message
        captured["resume_messages"] = kwargs["resume_messages"]
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion={"value": "done"})

    restored._step_executor.execute = execute
    stream = restored.continue_from_sidecar()
    try:
        async for _event in stream:
            if captured:
                break
    finally:
        await stream.aclose()

    assert captured["user_message"] == (None if input_in_transcript else choice)
    assert [(message.role, message.content) for message in captured["resume_messages"]] == [
        (message.role, message.content) for message in history
    ]


@pytest.mark.asyncio
async def test_continue_from_sidecar_reuses_persisted_current_step_image_input(tmp_path):
    from iac_code.pipeline.engine.user_input import PipelineUserInput

    image_input = PipelineUserInput(
        content=[
            TextBlock(text="参考这张图"),
            ImageBlock(media_type="image/png", data="aW1hZ2U="),
        ],
        display_text="参考这张图",
        has_images=True,
    )
    runner = _build_two_step_runner(tmp_path)
    runner._set_current_step_user_input(image_input)
    await runner._save_running("s1", reason="step started")

    runner2 = _build_two_step_runner(tmp_path, resume_from_sidecar=True)
    seen_user_messages = []

    async def fake_execute(step, context, session_id, user_message=None, **_kwargs):
        seen_user_messages.append(user_message)
        conclusion = {"value": step.step_id}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner2._step_executor.execute = fake_execute

    async for _event in runner2.continue_from_sidecar():
        if seen_user_messages:
            break

    assert seen_user_messages == [image_input.content]


@pytest.mark.asyncio
async def test_hard_interrupt_rollback_context_survives_sidecar_restore(tmp_path):
    from iac_code.pipeline.engine.interrupt import InterruptVerdict

    runner = _build_two_step_runner(tmp_path)
    runner.state_machine.advance()

    applied = runner.apply_hard_interrupt(
        InterruptVerdict(
            action="hard_interrupt",
            reason="用户切换需求",
            rollback_target="s1",
            rollback_context="用户反馈：改为选择一个已有vpc，创建一个安全组",
        )
    )

    assert applied is True

    runner2 = _build_two_step_runner(tmp_path, resume_from_sidecar=True)
    seen_user_messages: list[str | None] = []

    async def fake_execute(step, context, session_id, user_message=None, **_kwargs):
        seen_user_messages.append(user_message)
        conclusion = {"value": step.step_id}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner2._step_executor.execute = fake_execute

    async for _event in runner2.continue_from_sidecar():
        if seen_user_messages:
            break

    assert seen_user_messages == ["用户反馈：改为选择一个已有vpc，创建一个安全组"]


@pytest.mark.asyncio
async def test_resume_from_waiting_input_sidecar_preserves_step_attempt_for_user_input_received(tmp_path):
    runner = _build_two_step_runner(tmp_path)
    runner._step_attempts = {"s1": 2, "s2": 1}

    await runner._save_waiting_input("s1")

    runner2 = _build_two_step_runner(tmp_path, resume_from_sidecar=True)
    runner2._observability.user_input_received = MagicMock()
    runner2._observability.selection_made = MagicMock()

    async def fake_continue(user_input=None, **kwargs):
        assert kwargs == {"resume_waiting_step": True}
        if False:
            yield

    runner2._continue_from_current = fake_continue

    async for _event in runner2.resume("choice"):
        pass

    runner2._observability.user_input_received.assert_called_once_with(
        step_id="s1",
        step_index=1,
        step_attempt=2,
        total_steps=2,
        ui_mode=None,
        user_input="choice",
        wait_duration_ms=None,
    )


@pytest.mark.asyncio
async def test_resume_candidate_selection_emits_selected_option_details(tmp_path):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    runner._waiting_input_options_by_step["s1"] = [
        {"name": "方案A", "candidate_index": 0},
        {"name": "方案B", "candidate_index": 1},
    ]

    async def fake_continue(user_input=None, **kwargs):
        assert kwargs == {"resume_waiting_step": True}
        if False:
            yield

    runner._continue_from_current = fake_continue

    events = [event async for event in runner.resume("方案B")]

    received = next(event for event in events if isinstance(event, PipelineEvent))
    assert received.type == PipelineEventType.USER_INPUT_RECEIVED
    assert received.data == {
        "user_input_length": 3,
        "kind": "candidate_selection",
        "selected_index": 1,
        "selected_value": "方案B",
        "selected_option": {"name": "方案B", "candidate_index": 1},
    }


@pytest.mark.asyncio
async def test_resume_candidate_selection_routes_natural_language_to_current_llm_step(tmp_path):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    options = [
        {"name": "方案A", "candidate_index": 0},
        {"name": "方案B", "candidate_index": 1},
    ]
    runner._waiting_input_options_by_step["s1"] = options
    runner.context.set_conclusion("x", {"user_prompt": "请选择方案", "options": options})
    seen_user_messages = []

    async def fake_execute(step, context, session_id, user_message=None, **_kwargs):
        seen_user_messages.append(user_message)
        conclusion = {"selected_candidate_name": "方案A", "selected_candidate_index": 0}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner._step_executor.execute = fake_execute

    events = [event async for event in runner.resume("你随便选一个方案。")]

    assert seen_user_messages == ["你随便选一个方案。"]
    assert not any(
        isinstance(event, PipelineEvent) and event.type == PipelineEventType.USER_INPUT_REQUIRED for event in events
    )
    received = next(
        event
        for event in events
        if isinstance(event, PipelineEvent) and event.type == PipelineEventType.USER_INPUT_RECEIVED
    )
    assert "selected_index" not in received.data


@pytest.mark.asyncio
async def test_resume_candidate_selection_preserves_image_content_for_current_llm_step(tmp_path):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    options = [{"name": "方案A", "candidate_index": 0}]
    runner._waiting_input_options_by_step["s1"] = options
    runner.context.set_conclusion("x", {"user_prompt": "请选择方案", "options": options})
    image_input = [
        TextBlock(text="请读取图片中的文字，并将图片中的文字作为本轮用户输入执行。"),
        ImageBlock(media_type="image/png", data="aGVsbG8="),
    ]
    seen_user_messages = []

    async def fake_execute(step, context, session_id, user_message=None, **_kwargs):
        seen_user_messages.append(user_message)
        conclusion = {"selected_candidate_name": "方案A", "selected_candidate_index": 0}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner._step_executor.execute = fake_execute

    events = [event async for event in runner.resume(image_input)]

    assert seen_user_messages == [image_input]
    received = next(
        event
        for event in events
        if isinstance(event, PipelineEvent) and event.type == PipelineEventType.USER_INPUT_RECEIVED
    )
    assert received.data["has_images"] is True
    assert "selected_index" not in received.data


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "user_input",
    [
        '{"selected_candidate_index": 9}',
        '{"selected_candidate_index": "1"}',
        '{"selected_evaluated_candidate_index": 9}',
        '{"selected_candidate_index":',
    ],
)
async def test_resume_candidate_selection_rejects_invalid_structured_input_without_consuming_wait_state(
    tmp_path,
    user_input,
):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    options = [
        {"name": "方案A", "candidate_index": 0},
        {"name": "方案B", "candidate_index": 1},
    ]
    started_at = 123.0
    runner._waiting_input_options_by_step["s1"] = options
    runner._waiting_input_started_at["s1"] = started_at
    runner.context.set_conclusion("x", {"user_prompt": "请选择方案", "options": options})
    runner._observability.candidate_selection_rejected = MagicMock()
    runner._observability.user_input_received = MagicMock()
    runner._set_current_step_user_input = MagicMock()

    async def fail_continue(**_kwargs):
        raise AssertionError("invalid selection must not continue the pipeline")
        yield

    runner._continue_from_current = fail_continue

    events = [event async for event in runner.resume(user_input)]

    required = next(event for event in events if isinstance(event, PipelineEvent))
    assert required.type == PipelineEventType.USER_INPUT_REQUIRED
    assert required.data == {
        "step_id": "s1",
        "prompt": "请选择方案",
        "options": options,
        "validation_error": "invalid_candidate_selection",
    }
    assert runner._waiting_input_options_by_step["s1"] == options
    assert runner._waiting_input_started_at["s1"] == started_at
    assert "user_input" not in runner.context.get_conclusion("x")
    runner._set_current_step_user_input.assert_not_called()
    runner._observability.user_input_received.assert_not_called()
    runner._observability.candidate_selection_rejected.assert_called_once_with(
        step_id="s1",
        step_attempt=1,
        option_count=2,
    )


@pytest.mark.asyncio
async def test_resume_deployment_confirmation_keeps_waiting_on_illegal_parameters(tmp_path):
    runner = _build_runner(tmp_path)
    step = runner.state_machine.current_step
    step.ui_mode = "deployment_confirmation"
    step.config = {"deterministic_structured_confirmation": True, "confirmation_accepts_parameter_overrides": True}
    step.validate_structured_confirmation = MagicMock(
        return_value="参数 ZoneId 的取值不在模板 AllowedValues 允许范围内"
    )
    options = [{"action": "confirm", "name": "确认部署"}, {"action": "cancel", "name": "取消"}]
    started_at = 123.0
    runner._waiting_input_options_by_step["s1"] = options
    runner._waiting_input_started_at["s1"] = started_at
    runner.context.set_conclusion(
        "x", {"status": "awaiting_confirmation", "user_prompt": "请选择下一步操作", "options": options}
    )
    runner._observability.user_input_received = MagicMock()
    runner._set_current_step_user_input = MagicMock()

    async def fail_continue(**_kwargs):
        raise AssertionError("illegal parameters must not continue the pipeline")
        yield

    runner._continue_from_current = fail_continue
    user_input = json.dumps({"action": "confirm", "parameter_overrides": {"ZoneId": "cn-beijing-a"}})

    events = [event async for event in runner.resume(user_input)]

    required = next(event for event in events if isinstance(event, PipelineEvent))
    assert required.type == PipelineEventType.USER_INPUT_REQUIRED
    assert required.data == {
        "step_id": "s1",
        "prompt": "请选择下一步操作",
        "options": options,
        "validation_error": "invalid_deployment_parameters",
        "validation_message": "参数 ZoneId 的取值不在模板 AllowedValues 允许范围内",
    }
    assert runner._waiting_input_options_by_step["s1"] == options
    assert runner._waiting_input_started_at["s1"] == started_at
    assert "user_input" not in runner.context.get_conclusion("x")
    runner._set_current_step_user_input.assert_not_called()
    runner._observability.user_input_received.assert_not_called()
    hook_kwargs = step.validate_structured_confirmation.call_args.kwargs
    assert hook_kwargs["user_message"] == user_input
    assert hook_kwargs["cwd"] == "/proj"
    assert hook_kwargs["conclusion"]["status"] == "awaiting_confirmation"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("config", "hook_result", "hook_called"),
    [
        ({"confirmation_accepts_parameter_overrides": True}, None, True),
        ({}, "参数 ZoneId 的取值不在模板 AllowedValues 允许范围内", False),
    ],
)
async def test_resume_deployment_confirmation_continues_without_a_blocking_pre_check(
    tmp_path,
    config,
    hook_result,
    hook_called,
):
    runner = _build_runner(tmp_path)
    step = runner.state_machine.current_step
    step.ui_mode = "deployment_confirmation"
    step.config = config
    step.validate_structured_confirmation = MagicMock(return_value=hook_result)
    runner._waiting_input_options_by_step["s1"] = [{"action": "confirm", "name": "确认部署"}]
    runner.context.set_conclusion("x", {"status": "awaiting_confirmation", "user_prompt": "请选择下一步操作"})
    continued = False

    async def fake_continue(**_kwargs):
        nonlocal continued
        continued = True
        if False:
            yield

    runner._continue_from_current = fake_continue

    events = [event async for event in runner.resume('{"action":"confirm"}')]

    assert continued is True
    assert step.validate_structured_confirmation.called is hook_called
    assert not [
        event
        for event in events
        if isinstance(event, PipelineEvent) and event.type == PipelineEventType.USER_INPUT_REQUIRED
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize("accepts_overrides", [True, False])
async def test_resume_deployment_confirmation_changed_overrides_skip_the_model_only_when_enabled(
    tmp_path,
    accepts_overrides,
):
    """Changed parameters resolve deterministically only for a step that opted in.

    With the capability flag on, a one-shot confirm carrying different parameters is finalized in
    Python and handed to the continuation as ``resolved_step_result`` — no model turn. With the flag
    off (the shared default, i.e. old ``selling``), the same input must fall back to the step LLM.
    """

    runner = _build_runner(tmp_path)
    step = runner.state_machine.current_step
    step.ui_mode = "deployment_confirmation"
    step.config = {"deterministic_structured_confirmation": True}
    if accepts_overrides:
        step.config["confirmation_accepts_parameter_overrides"] = True
    step.validate_structured_confirmation = MagicMock(return_value=None)
    runner._waiting_input_options_by_step["s1"] = [{"action": "confirm", "name": "确认部署"}]
    runner.context.set_conclusion(
        "x",
        {
            "status": "awaiting_confirmation",
            "user_prompt": "请选择下一步操作",
            "parameter_overrides": {"DBInstanceStorage": 120},
        },
    )
    finalized = StepResult(step_id="s1", status=StepStatus.COMPLETED, conclusion={"status": "confirmed"})
    finalize = MagicMock(return_value=finalized)
    runner._step_executor.finalize_completion_input_from_transcript = finalize
    continue_kwargs: dict = {}

    async def fake_continue(**kwargs):
        continue_kwargs.update(kwargs)
        if False:
            yield

    runner._continue_from_current = fake_continue
    user_input = json.dumps({"action": "confirm", "parameter_overrides": {"ZoneId": "cn-hangzhou-k"}})

    events = [event async for event in runner.resume(user_input)]

    assert not [
        event
        for event in events
        if isinstance(event, PipelineEvent) and event.type == PipelineEventType.USER_INPUT_REQUIRED
    ]
    assert "resolved_step_result" in continue_kwargs
    if accepts_overrides:
        assert continue_kwargs["resolved_step_result"] is finalized
        assert finalize.call_count == 1
        assert finalize.call_args.kwargs["tool_input"] == {"conclusion": {"status": "confirmed"}}
        assert finalize.call_args.kwargs["user_message"] == user_input
    else:
        assert continue_kwargs["resolved_step_result"] is None
        finalize.assert_not_called()


@pytest.mark.asyncio
async def test_resume_candidate_selection_extracts_index_from_structured_json(tmp_path):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    runner._waiting_input_options_by_step["s1"] = [
        {"name": "方案A", "candidate_index": 0},
        {"name": "方案B", "candidate_index": 1},
    ]

    async def fake_continue(user_input=None, **kwargs):
        assert kwargs == {"resume_waiting_step": True}
        if False:
            yield

    runner._continue_from_current = fake_continue
    user_input = json.dumps(
        {
            "selected_candidate_index": 1,
            "parameter_overrides": {"InstanceType": "ecs.g7.large"},
        },
        ensure_ascii=False,
    )

    events = [event async for event in runner.resume(user_input)]

    received = next(event for event in events if isinstance(event, PipelineEvent))
    assert received.type == PipelineEventType.USER_INPUT_RECEIVED
    assert received.data["selected_index"] == 1
    assert received.data["selected_option"] == {"name": "方案B", "candidate_index": 1}


@pytest.mark.asyncio
async def test_resume_candidate_selection_extracts_index_from_numbered_choice(tmp_path):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    runner._waiting_input_options_by_step["s1"] = [
        {"name": "方案A", "candidate_index": 0},
        {"name": "方案B", "candidate_index": 1},
    ]

    async def fake_continue(user_input=None, **kwargs):
        assert kwargs == {"resume_waiting_step": True}
        if False:
            yield

    runner._continue_from_current = fake_continue

    events = [event async for event in runner.resume("我选择方案1")]

    received = next(event for event in events if isinstance(event, PipelineEvent))
    assert received.type == PipelineEventType.USER_INPUT_RECEIVED
    assert received.data["selected_index"] == 1
    assert received.data["selected_option"] == {"name": "方案B", "candidate_index": 1}


@pytest.mark.asyncio
async def test_resume_candidate_selection_prefers_evaluated_index_over_display_index(tmp_path):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    runner._waiting_input_options_by_step["s1"] = [
        {"name": "方案A", "candidate_index": 1},
        {"name": "方案B", "candidate_index": 2},
    ]

    async def fake_continue(user_input=None, **kwargs):
        assert kwargs == {"resume_waiting_step": True}
        if False:
            yield

    runner._continue_from_current = fake_continue
    user_input = json.dumps(
        {
            "selected_candidate_index": 0,
            "selected_evaluated_candidate_index": 2,
        },
        ensure_ascii=False,
    )

    events = [event async for event in runner.resume(user_input)]

    received = next(event for event in events if isinstance(event, PipelineEvent))
    assert received.type == PipelineEventType.USER_INPUT_RECEIVED
    assert received.data["selected_index"] == 1
    assert received.data["selected_option"] == {"name": "方案B", "candidate_index": 2}


@pytest.mark.asyncio
async def test_resume_candidate_selection_keeps_display_index_semantics(tmp_path):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    runner._waiting_input_options_by_step["s1"] = [
        {"name": "方案A", "candidate_index": 1},
        {"name": "方案B", "candidate_index": 2},
    ]

    async def fake_continue(user_input=None, **kwargs):
        if False:
            yield

    runner._continue_from_current = fake_continue

    events = [event async for event in runner.resume('{"selected_candidate_index": 0}')]

    received = next(event for event in events if isinstance(event, PipelineEvent))
    assert received.data["selected_index"] == 0
    assert received.data["selected_option"] == {"name": "方案A", "candidate_index": 1}


@pytest.mark.asyncio
async def test_resume_candidate_selection_uses_restored_context_options(tmp_path):
    runner = _build_runner(tmp_path)
    runner.state_machine.current_step.ui_mode = "candidate_selection"
    runner.context.set_conclusion(
        "x",
        {
            "options": [
                {"name": "方案A", "candidate_index": 0},
                {"name": "方案B", "candidate_index": 1},
            ]
        },
    )

    async def fake_continue(user_input=None, **kwargs):
        assert kwargs == {"resume_waiting_step": True}
        if False:
            yield

    runner._continue_from_current = fake_continue

    events = [event async for event in runner.resume("方案B")]

    received = next(event for event in events if isinstance(event, PipelineEvent))
    assert received.type == PipelineEventType.USER_INPUT_RECEIVED
    assert received.data == {
        "user_input_length": 3,
        "kind": "candidate_selection",
        "selected_index": 1,
        "selected_value": "方案B",
        "selected_option": {"name": "方案B", "candidate_index": 1},
    }


@pytest.mark.asyncio
async def test_resume_candidate_selection_llm_result_continues_to_deploying(tmp_path):
    pipeline_dir = tmp_path / "candidate-selection-pipe"
    pipeline_dir.mkdir()
    (pipeline_dir / "pipeline.yaml").write_text(
        yaml.dump(
            {
                "name": "t",
                "context_dependencies": {"selected_plan": [], "deployment": ["selected_plan"]},
                "steps": [
                    {
                        "id": "confirm_and_select",
                        "conclusion_field": "selected_plan",
                        "forward": "deploying",
                        "prompt": "prompts/confirm_and_select.md",
                        "auto_advance": False,
                        "ui_mode": "candidate_selection",
                    },
                    {
                        "id": "deploying",
                        "conclusion_field": "deployment",
                        "forward": None,
                        "prompt": "prompts/deploying.md",
                    },
                ],
            }
        ),
        encoding="utf-8",
    )
    prompts_dir = pipeline_dir / "prompts"
    prompts_dir.mkdir()
    (prompts_dir / "confirm_and_select.md").write_text("select", encoding="utf-8")
    (prompts_dir / "deploying.md").write_text("deploy", encoding="utf-8")
    runner = _build_runner(tmp_path, pipeline_dir=pipeline_dir)
    options = [
        {"name": "方案A", "candidate_index": 0},
        {"name": "方案B", "candidate_index": 1},
    ]
    runner._waiting_input_options_by_step["confirm_and_select"] = options
    runner.context.set_conclusion(
        "selected_plan",
        {"user_prompt": "请选择方案", "options": options},
    )
    calls = []
    resume_candidate_selection_flags = []

    async def fake_execute(
        step,
        context,
        session_id,
        user_message=None,
        resume_candidate_selection=False,
        **_kwargs,
    ):
        calls.append((step.step_id, user_message))
        resume_candidate_selection_flags.append((step.step_id, resume_candidate_selection))
        if step.step_id == "confirm_and_select":
            conclusion = {
                "selected_candidate_name": "方案A",
                "selected_candidate_index": 0,
            }
        else:
            assert context.get_conclusion("selected_plan")["selected_candidate_name"] == "方案A"
            conclusion = {"status": "deployed"}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner._step_executor.execute = fake_execute

    events = [event async for event in runner.resume("选一个最简单的方案")]

    assert calls == [
        ("confirm_and_select", "选一个最简单的方案"),
        ("deploying", None),
    ]
    assert resume_candidate_selection_flags == [
        ("confirm_and_select", True),
        ("deploying", False),
    ]
    assert any(
        isinstance(event, PipelineEvent) and event.type == PipelineEventType.PIPELINE_COMPLETED for event in events
    )


@pytest.mark.asyncio
async def test_resume_ask_user_question_injects_tool_result_and_guard_state(tmp_path):
    runner = _build_runner(tmp_path)
    runner._step_attempts = {"s1": 1}
    runner._observability.step_started = MagicMock()
    history = [
        Message(role="user", content="我有个项目想上线"),
        Message(
            role="assistant",
            content=[
                {
                    "type": "tool_use",
                    "id": "ask-1",
                    "name": "ask_user_question",
                    "input": {"question": "请选择部署目标"},
                }
            ],
        ),
        Message(
            role="user",
            content=[
                ToolResultBlock(
                    tool_use_id="ask-1",
                    content="Session interrupted before tool execution completed.",
                    is_error=True,
                )
            ],
        ),
    ]
    runner._session_storage.load.return_value = history
    captured = {}

    async def fake_execute(
        step,
        context,
        session_id,
        user_message=None,
        resume_messages=None,
        precompleted_tools=None,
        **kwargs,
    ):
        captured["user_message"] = user_message
        captured["resume_messages"] = resume_messages
        captured["precompleted_tools"] = precompleted_tools
        conclusion = {"ok": True}
        context.set_conclusion(step.conclusion_field, conclusion)
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion=conclusion)

    runner._step_executor.execute = fake_execute

    events = [
        event
        async for event in runner.resume_ask_user_question(
            {"selected_id": "nginx", "selected_label": "Nginx 网站", "free_text": ""},
            tool_use_id="ask-1",
        )
    ]

    # 无 supplemental 分支把 tool result 追加到 resume_messages（而不是当成新 prompt），
    # 这样恢复后的 guard state 能重建带原始 question 的 ask_user_question record。
    assert captured["user_message"] is None
    resumed = captured["resume_messages"]
    # The synthetic interruption result is replaced, not retained alongside
    # the real answer for the same tool_use_id.
    assert resumed[:-1] == history[:-1]
    tail_blocks = resumed[-1].content
    assert isinstance(tail_blocks, list)
    assert len(tail_blocks) == 1
    assert isinstance(tail_blocks[0], ToolResultBlock)
    assert tail_blocks[0].tool_use_id == "ask-1"
    assert json.loads(tail_blocks[0].content) == {
        "selected_id": "nginx",
        "selected_label": "Nginx 网站",
        "free_text": "",
    }
    assert captured["precompleted_tools"] == {
        "ask_user_question": {"selected_id": "nginx", "selected_label": "Nginx 网站", "free_text": ""}
    }
    assert not any(
        isinstance(event, PipelineEvent) and event.type == PipelineEventType.STEP_STARTED for event in events
    )
    runner._observability.step_started.assert_not_called()
    assert runner._step_attempts == {"s1": 1}


@pytest.mark.asyncio
async def test_restored_question_answer_does_not_reappend_accounted_purchase_after_cancellation(tmp_path):
    runner = _build_runner(tmp_path)
    runner._step_attempts = {"s1": 1}
    purchase = "我要购买按量付费的tdx，可信计算服务器"
    cancel = "取消这次购买，结束当前方案流程，接下来只进行普通聊天。"
    history = [
        Message(role="user", content=purchase, token_count=20),
        Message(
            role="assistant",
            content=[
                {
                    "type": "tool_use",
                    "id": "ask-1",
                    "name": "ask_user_question",
                    "input": {"question": "请选择部署地域"},
                }
            ],
        ),
    ]
    runner._session_storage.load.return_value = history
    runner._restore_current_step_user_input_from_snapshot({"current_step_user_input": purchase})
    captured = {}

    async def execute(step, context, session_id, user_message=None, resume_messages=None, **kwargs):
        captured.update(user_message=user_message, resume_messages=resume_messages)
        context.set_conclusion(step.conclusion_field, {"cancelled": True})
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion={"cancelled": True})

    runner._step_executor.execute = execute
    async for _event in runner.resume_ask_user_question(
        {"selected_id": "", "selected_label": "", "free_text": cancel},
        tool_use_id="ask-1",
    ):
        pass

    assert captured["user_message"] is None
    resumed = captured["resume_messages"]
    assert sum(message.content == purchase for message in resumed) == 1
    assert resumed[0].token_count == 20
    assert isinstance(resumed[-1].content[0], ToolResultBlock)
    assert json.loads(resumed[-1].content[0].content)["free_text"] == cancel


@pytest.mark.asyncio
@pytest.mark.parametrize("with_image", [False, True])
async def test_question_answers_remain_in_transcript_across_rounds_and_restart(tmp_path, with_image):
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    pipeline_dir = _pipeline_dir(tmp_path)
    storage = SessionStorage(projects_dir=tmp_path / "projects")

    def build_runner(*, restore=False):
        return PipelineRunner(
            pipeline_dir=pipeline_dir,
            provider_manager=MagicMock(),
            base_tool_registry=MagicMock(),
            session_storage=storage,
            session_id="question-history",
            cwd=str(tmp_path),
            resume_from_sidecar=restore,
        )

    runner = build_runner()
    attempt = runner._ensure_parent_attempt("s1")
    transcript_id = attempt["transcript_id"]
    transcript = runner._transcript_storage
    first_question = Message(
        role="assistant",
        content=[
            {
                "type": "tool_use",
                "id": "ask-source",
                "name": "ask_user_question",
                "input": {"question": "What is the access source?"},
            }
        ],
    )
    transcript.save(str(tmp_path), transcript_id, [Message(role="user", content="Prepare a template"), first_question])
    await runner.persist_pending_ask_user_question(
        AskUserQuestionEvent(
            tool_use_id="ask-source",
            question="What is the access source?",
            options=[],
        )
    )

    async def ask_next(step, context, session_id, **kwargs):
        transcript.append(
            str(tmp_path),
            transcript_id,
            Message(
                role="assistant",
                content=[
                    {
                        "type": "tool_use",
                        "id": "ask-endpoint",
                        "name": "ask_user_question",
                        "input": {"question": "What is the internal endpoint?"},
                    }
                ],
            ),
        )
        yield AskUserQuestionEvent(tool_use_id="ask-endpoint", question="What is the internal endpoint?", options=[])

    runner._step_executor.execute = ask_next
    supplemental = [TextBlock(text="Source network"), ImageBlock(media_type="image/png", data="aW1hZ2U=")]
    stream = runner.resume_ask_user_question(
        {"free_text": "192.168.40.0/24"},
        tool_use_id="ask-source",
        supplemental_input=supplemental if with_image else None,
    )
    try:
        async for event in stream:
            if isinstance(event, AskUserQuestionEvent):
                await runner.persist_pending_ask_user_question(event)
                break
    finally:
        await stream.aclose()

    # A new runner must load both real answers from disk, not from a retained
    # AgentLoop or a cumulative prompt supplied by the caller.
    restored = build_runner(restore=True)
    captured = []

    async def finish(step, context, session_id, resume_messages=None, **kwargs):
        captured.extend(resume_messages or [])
        yield StepResult(step_id=step.step_id, status=StepStatus.COMPLETED, conclusion={"ok": True})

    restored._step_executor.execute = finish
    async for _event in restored.resume_ask_user_question(
        {"free_text": "http://model.internal.example/v1"},
        tool_use_id="ask-endpoint",
    ):
        pass

    for messages in [captured, transcript.load(str(tmp_path), transcript_id)]:
        answers = [
            block
            for message in messages
            for block in (message.content if isinstance(message.content, list) else [])
            if isinstance(block, ToolResultBlock) and block.tool_use_id in {"ask-source", "ask-endpoint"}
        ]
        assert len(answers) == 2
        assert all(not answer.is_error for answer in answers)
        assert {answer.tool_use_id: json.loads(answer.content)["free_text"] for answer in answers} == {
            "ask-source": "192.168.40.0/24",
            "ask-endpoint": "http://model.internal.example/v1",
        }


@pytest.mark.asyncio
async def test_resume_ask_user_question_rejects_pending_input_tool_use_id_mismatch(tmp_path):
    runner = _build_runner(tmp_path)
    runner._session_storage.load.return_value = []
    runner._step_executor.execute = MagicMock()

    with pytest.raises(ValueError, match="tool_use_id"):
        events = runner.resume_ask_user_question(
            {"selected_id": "nginx", "selected_label": "Nginx 网站", "free_text": ""},
            tool_use_id="ask-stale",
            pending_input={"toolUseId": "ask-current", "kind": "ask_user_question"},
        )
        async for _event in events:
            pass

    runner._step_executor.execute.assert_not_called()


@pytest.mark.asyncio
async def test_resume_ask_user_question_rejects_transcript_tool_use_id_mismatch(tmp_path):
    runner = _build_runner(tmp_path)
    runner._session_storage.load.return_value = [
        Message(
            role="assistant",
            content=[
                {
                    "type": "tool_use",
                    "id": "ask-current",
                    "name": "ask_user_question",
                    "input": {"question": "请选择部署目标"},
                }
            ],
        )
    ]
    runner._step_executor.execute = MagicMock()

    with pytest.raises(ValueError, match="tool_use_id"):
        events = runner.resume_ask_user_question(
            {"selected_id": "nginx", "selected_label": "Nginx 网站", "free_text": ""},
            tool_use_id="ask-stale",
        )
        async for _event in events:
            pass

    runner._step_executor.execute.assert_not_called()


@pytest.mark.asyncio
async def test_pending_ask_user_question_survives_sidecar_restore(tmp_path):
    runner = _build_two_step_runner(tmp_path)
    pending = AskUserQuestionEvent(
        tool_use_id="ask-1",
        question="请选择部署目标",
        options=[{"id": "nginx", "label": "Nginx 网站"}],
        allow_free_text=True,
        free_text_prompt="也可以直接描述你的目标",
    )

    await runner.persist_pending_ask_user_question(pending)

    restored = _build_two_step_runner(tmp_path, resume_from_sidecar=True)

    assert restored.sidecar_status == "waiting_input"
    assert restored.pending_ask_user_question() == {
        "kind": "ask_user_question",
        "toolUseId": "ask-1",
        "question": "请选择部署目标",
        "options": [{"id": "nginx", "label": "Nginx 网站"}],
        "allowFreeText": True,
        "freeTextPrompt": "也可以直接描述你的目标",
    }


@pytest.mark.asyncio
async def test_pending_ask_user_question_answer_is_durable_until_resume_stream_starts(tmp_path):
    runner = _build_two_step_runner(tmp_path)
    pending = AskUserQuestionEvent(
        tool_use_id="ask-1",
        question="请选择部署目标",
        options=[{"id": "nginx", "label": "Nginx 网站"}],
    )
    answer = {"selected_id": "nginx", "selected_label": "Nginx 网站", "free_text": ""}

    await runner.persist_pending_ask_user_question(pending)
    await runner.persist_pending_ask_user_question_answer("ask-1", answer)

    restored = _build_two_step_runner(tmp_path, resume_from_sidecar=True)

    assert restored.pending_ask_user_question()["answer"] == answer


def test_pending_deployment_confirmation_is_rebuilt_from_durable_conclusion(tmp_path):
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner

    runner = MagicMock()
    runner.state_machine.current_step.step_id = "materialize_selected_candidate"
    runner.state_machine.current_step.ui_mode = "deployment_confirmation"
    runner.state_machine.current_step.conclusion_field = "selected_plan"
    runner.context.get_conclusion.return_value = {
        "status": "awaiting_confirmation",
        "user_prompt": "请选择下一步操作",
        "options": [
            {"action": "confirm", "name": "确认部署"},
            {"action": "cancel", "name": "取消"},
        ],
        "template_url": "templates/selected.yml",
        "effective_deployment_parameters": {"VpcName": "demo"},
        "parameter_overrides": {},
        "preview_ready_for_create": True,
        "selected_candidate_result": {
            "solution_summary": "创建一个测试 VPC",
            "cost": {"monthly_estimate": "¥0/月", "resources": []},
        },
    }

    pending = PipelineRunner.pending_deployment_confirmation(runner)

    assert pending == {
        "kind": "deployment_confirmation",
        "step_id": "materialize_selected_candidate",
        "prompt": "请选择下一步操作",
        "options": [
            {"action": "confirm", "name": "确认部署"},
            {"action": "cancel", "name": "取消"},
        ],
        "solution_summary": "创建一个测试 VPC",
        "template_url": "templates/selected.yml",
        "cost": {"monthly_estimate": "¥0/月", "resources": []},
        "effective_deployment_parameters": {"VpcName": "demo"},
        "parameter_overrides": {},
        "preview_ready_for_create": True,
    }


def test_resume_from_sidecar_accepts_list_valued_context_fields(tmp_path):
    runner = _build_two_step_runner(tmp_path)
    sidecar_dir = runner.session.session_dir
    pipeline_dir = tmp_path / "pipe"
    sidecar_dir.mkdir(parents=True, exist_ok=True)
    evaluated_candidates = [
        {
            "candidate": {"name": "轻量应用服务器方案"},
            "template": {"path": "templates/1.yml"},
            "failed": False,
        }
    ]
    (sidecar_dir / "meta.yaml").write_text(
        yaml.dump(
            {
                "pipeline_name": "t",
                "status": "waiting_input",
                "current_step": "s2",
                "step_ids": ["s1", "s2"],
                "sub_pipeline_step_ids": {},
                "pipeline_fingerprint": hashlib.sha256((pipeline_dir / "pipeline.yaml").read_bytes()).hexdigest(),
                "state_machine": {
                    "current_index": 1,
                    "rollback_count": 0,
                    "interrupt_rollback_count": 0,
                    "step_statuses": {"s1": "completed", "s2": "running"},
                },
                "updated_at": 0.0,
                "reason": "waiting for user input",
            }
        ),
        encoding="utf-8",
    )
    (sidecar_dir / "context.yaml").write_text(
        yaml.dump(
            {
                "x": {
                    "value": evaluated_candidates,
                    "version": 1,
                    "stale": False,
                    "updated_at": 0.0,
                    "history": [],
                },
                "y": {"value": None, "version": 0, "stale": False, "updated_at": None, "history": []},
            },
            allow_unicode=True,
        ),
        encoding="utf-8",
    )

    runner2 = _build_two_step_runner(tmp_path, resume_from_sidecar=True)

    assert runner2.sidecar_restore_result is not None
    assert runner2.sidecar_restore_result.ok is True
    assert runner2.state_machine.current_step.step_id == "s2"
    assert runner2.context.get_conclusion("x") == evaluated_candidates
