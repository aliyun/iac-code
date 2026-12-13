"""Runner/Agent precedence, evidence integrity and the real review AgentLoop."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from iac_code.tools.base import ToolContext
from scripts.ci.cases.cdn_oss_step2 import review
from scripts.ci.cases.cdn_oss_step2.run import mount_route


def verdict(status="passed", severity=None):
    return {
        "criteria": [
            {
                "id": name,
                "status": status,
                "severity": severity or ("none" if status == "passed" else "P1"),
                "reason": "Evidence inspected.",
                "evidence": [{"start_line": 1, "end_line": 1}],
            }
            for name in review.CRITERIA
        ]
    }


def input_files(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "template.yml").write_text("ROSTemplateFormatVersion: '2015-09-01'\nResources: {}\n", encoding="utf-8")
    fixture = {
        "prompt": "Implement the selected plan with an OSS mount.",
        "context": {
            "solution_selection": {"candidates": [{"output_path": "template.yml", "name": "selected"}]},
        },
    }
    checks = dict.fromkeys(review.HARD_CHECKS, True)
    checks["CMS upload adapter is configured on the selected application"] = False
    return workspace, fixture, checks


@pytest.mark.asyncio
async def test_reader_cannot_access_configuration_or_arbitrary_host_files():
    reader = review.ReadArtifact({"template.yml": "line one\nline two\n"})
    for path in ("../.credentials.yml", "/etc/passwd", "knowledge://secret", "template.yml/../secret"):
        result = await reader.execute(tool_input={"path": path}, context=ToolContext())
        assert result.is_error
    result = await reader.execute(tool_input={"path": "template.yml"}, context=ToolContext())
    assert result.content == "template.yml: 2 lines; showing 1-2\n1: line one\n2: line two"


@pytest.mark.asyncio
async def test_submission_requires_complete_reads_and_extracts_exact_evidence():
    reader = review.ReadArtifact({"template.yml": "ROSTemplateFormatVersion\nResources:\n", "requirements.json": "{}"})
    submit = review.SubmitReview(reader)
    assert (await submit.execute(tool_input=verdict(), context=ToolContext())).is_error
    for path in reader.artifacts:
        await reader.execute(tool_input={"path": path}, context=ToolContext())
    bad = verdict()
    bad["criteria"][0]["evidence"] = [{"start_line": 1, "end_line": 9999}]
    assert (await submit.execute(tool_input=bad, context=ToolContext())).is_error
    assert submit.verdict is None
    assert not (await submit.execute(tool_input=verdict("unverified"), context=ToolContext())).is_error
    assert submit.verdict["status"] == "unverified"
    assert submit.verdict["criteria"][0]["evidence"][0]["excerpt"] == "ROSTemplateFormatVersion"


@pytest.mark.asyncio
async def test_runner_verified_execution_record_does_not_need_a_second_complete_read():
    reader = review.ReadArtifact(
        {
            "template.yml": "template evidence",
            "requirements.json": "requirements",
            "execution.json": "long trace",
        }
    )
    submit = review.SubmitReview(reader)
    await reader.execute(tool_input={"path": "template.yml"}, context=ToolContext())
    assert (await submit.execute(tool_input=verdict(), context=ToolContext())).is_error
    await reader.execute(tool_input={"path": "requirements.json"}, context=ToolContext())
    assert not (await submit.execute(tool_input=verdict(), context=ToolContext())).is_error
    assert "execution.json" not in reader.read_lines


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "findings,expected,blocking,advisories",
    [
        ([("failed", "P0")], "failed", 1, 0),
        ([("failed", "P1")], "failed", 1, 0),
        ([("failed", "P2")], "passed", 0, 1),
        ([("unverified", "P2")], "passed", 0, 1),
        ([("unverified", "P1"), ("failed", "P2")], "unverified", 1, 1),
        ([("failed", "P1"), ("failed", "P2")], "failed", 1, 1),
        ([("failed", "P2")] * len(review.CRITERIA), "passed", 0, len(review.CRITERIA)),
    ],
)
async def test_only_p0_p1_findings_block_acceptance(findings, expected, blocking, advisories):
    reader = review.ReadArtifact({"template.yml": "actual template evidence"})
    await reader.execute(tool_input={"path": "template.yml"}, context=ToolContext())
    submission = verdict()
    for row, (status, severity) in zip(submission["criteria"], findings):
        row.update(status=status, severity=severity)
    submit = review.SubmitReview(reader)
    result = await submit.execute(tool_input=submission, context=ToolContext())
    assert not result.is_error
    assert submit.verdict["status"] == expected
    assert submit.verdict["blocking_count"] == blocking
    assert submit.verdict["advisory_count"] == advisories
    assert all(row["evidence"][0]["excerpt"] == "actual template evidence" for row in submit.verdict["criteria"])


@pytest.mark.asyncio
@pytest.mark.parametrize("status,severity", [("failed", None), ("unverified", "none"), ("passed", "P2")])
async def test_invalid_or_missing_severity_cannot_silently_pass(status, severity):
    reader = review.ReadArtifact({"template.yml": "evidence"})
    await reader.execute(tool_input={"path": "template.yml"}, context=ToolContext())
    submission = verdict()
    submission["criteria"][0].update(status=status, severity=severity)
    submit = review.SubmitReview(reader)
    assert (await submit.execute(tool_input=submission, context=ToolContext())).is_error
    assert submit.verdict is None


@pytest.mark.asyncio
async def test_runner_success_does_not_spend_an_agent_call(tmp_path, monkeypatch):
    workspace, fixture, checks = input_files(tmp_path)
    checks = dict.fromkeys(checks, True)

    async def forbidden(*args, **kwargs):
        pytest.fail("Agent must not run when the runner passes")

    monkeypatch.setattr(review, "agent_review", forbidden)
    result = await review.review_result({}, workspace, fixture, checks, tmp_path / "review")
    assert result["method"] == "runner" and result["status"] == "passed"
    assert result["agent_review"]["status"] == "not_run"


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["passed", "failed", "unverified", "unavailable"])
async def test_agent_fallback_preserves_runner_result_without_contradicting_final_checks(tmp_path, monkeypatch, status):
    workspace, fixture, checks = input_files(tmp_path)
    original = (workspace / "template.yml").read_bytes()

    async def judge(artifacts, directory, **kwargs):
        assert "runner" not in artifacts and "ROSTemplateFormatVersion" in artifacts["template.yml"]
        return {"status": status, "criteria": verdict(status if status != "unavailable" else "unverified")["criteria"]}

    monkeypatch.setattr(review, "agent_review", judge)
    result = await review.review_result({}, workspace, fixture, checks, tmp_path / "review")
    assert result["method"] == "agent"
    assert result["status"] == ("passed" if status == "passed" else "failed")
    assert all(result["checks"].values()) is (status == "passed")
    assert result["runner_review"]["checks"] == checks
    assert result["runner_review"]["status"] == "failed"
    assert (workspace / "template.yml").read_bytes() == original
    assert Path(result["review_directory"]).joinpath("agent-review.json").is_file()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "hard_check",
    [
        "no deployment requested",
        "template validated after its last mutation",
        "missing evidence",
    ],
)
async def test_agent_cannot_override_hard_execution_facts(tmp_path, monkeypatch, hard_check):
    workspace, fixture, checks = input_files(tmp_path)
    if hard_check == "missing evidence":
        checks = {"business check": True}
        hard_check = "required execution evidence is complete"
    else:
        checks[hard_check] = False

    async def forbidden(*args, **kwargs):
        pytest.fail("Known execution failure does not need a business review")

    monkeypatch.setattr(review, "agent_review", forbidden)
    result = await review.review_result({}, workspace, fixture, checks, tmp_path / "review")
    assert result["status"] == "failed" and result["checks"][hard_check] is False


@pytest.mark.parametrize(
    "body",
    [
        'echo "ossfs#bucket:/media /uploads fuse _netdev 0 0" >> /etc/fstab\nmountpoint -q /uploads || mount /uploads',
        "cat > /tmp/mount.sh <<'SH'\nossfs bucket:/media /uploads\nSH\nbash /tmp/mount.sh",
    ],
)
def test_unrecognized_mount_styles_are_not_called_a_plugin_route(tmp_path, body):
    import yaml

    path = tmp_path / "template.yml"
    path.write_text(
        yaml.safe_dump(
            {
                "Resources": {
                    "Init": {
                        "Type": "ALIYUN::SWAS::RunCommand",
                        "Properties": {"CommandContent": body},
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    assert mount_route(path) != "plugin"


@pytest.mark.asyncio
async def test_mount_driver_does_not_correct_an_unknown_mount_form(tmp_path, monkeypatch):
    import yaml

    from scripts.ci.cases.cdn_oss_step2 import run

    fixture = run.regression_fixture()
    path = tmp_path / "workspace" / fixture["context"]["solution_selection"]["candidates"][0]["output_path"]
    path.parent.mkdir(parents=True)
    path.write_text(
        yaml.safe_dump(
            {
                "Resources": {
                    "Init": {
                        "Type": "ALIYUN::SWAS::RunCommand",
                        "Properties": {
                            "CommandContent": 'echo "ossfs#bucket /uploads fuse _netdev 0 0" >> /etc/fstab\n'
                            "mountpoint -q /uploads || mount /uploads"
                        },
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    calls = []
    original = {"outcome": "waiting_input", "context": {"selected_plan": {"status": "awaiting_confirmation"}}}

    async def execute(*args, **kwargs):
        calls.append(kwargs)
        return original

    monkeypatch.setattr(run.run_pipeline_step, "execute_one_step", execute)
    result = await run.execute_mount_step(None, "step2", "prompt", question_answers=[], run_dir=tmp_path)
    assert result is original and len(calls) == 1
    assert not (tmp_path / "before-mount-guidance").exists()


def test_review_artifacts_redact_noecho_values(tmp_path):
    workspace, fixture, _ = input_files(tmp_path)
    (workspace / "template.yml").write_text(
        "Parameters:\n  Password:\n    Type: String\n    NoEcho: true\nResources: {}\n",
        encoding="utf-8",
    )
    result = {"context": {"selected_plan": {"effective_deployment_parameters": {"Password": "fake-hidden-value"}}}}
    artifacts = review.artifacts_for(result, workspace, fixture)
    assert "fake-hidden-value" not in artifacts["execution.json"]
    assert "<redacted>" in artifacts["execution.json"]


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["structured", "p2", "p1", "text-only", "timeout"])
async def test_review_uses_real_agent_loop_and_only_read_submit_tools(tmp_path, monkeypatch, mode):
    import asyncio

    from iac_code.providers.manager import ProviderManager
    from iac_code.types.stream_events import (
        MessageEndEvent,
        TextDeltaEvent,
        ToolUseEndEvent,
        ToolUseStartEvent,
        Usage,
    )

    config = tmp_path / "config"
    config.mkdir()
    generation_settings = (
        "activeProvider: openai\nproviders:\n  openai:\n    model: offline\n    effort: low\n"
        "    models:\n      offline:\n        effort: low\n"
    )
    (config / "settings.yml").write_text(generation_settings, encoding="utf-8")
    (config / ".credentials.yml").write_text("openai: fake-offline-key\n", encoding="utf-8")
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config))
    monkeypatch.setenv("IAC_CODE_TELEMETRY_LOCAL_ONLY", "1")
    monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", "false")
    calls = []

    async def stream(_manager, messages, system, tools=None, **kwargs):
        assert _manager._provider._effort == "high"
        calls.append(system)
        names = {tool.name for tool in tools}
        assert names == {"read_file", "submit_review"}
        if mode == "timeout":
            await asyncio.sleep(10)
        if mode == "text-only":
            yield TextDeltaEvent(text="All checks passed.")
            yield MessageEndEvent(stop_reason="end_turn", usage=Usage())
            return
        requests = [("read_file", {"path": path}) for path in ("template.yml", "requirements.json")]
        if len(calls) > 1:
            submission = verdict()
            if mode in {"p1", "p2"}:
                submission["criteria"][0].update(status="failed", severity=mode.upper())
            requests = [("submit_review", submission)]
        for i, (name, args) in enumerate(requests):
            yield ToolUseStartEvent(tool_use_id=str(i), name=name)
            yield ToolUseEndEvent(tool_use_id=str(i), name=name, input=args)
        yield MessageEndEvent(stop_reason="tool_use", usage=Usage())

    monkeypatch.setattr(ProviderManager, "stream", stream)
    result = await review.agent_review(
        {"template.yml": "ROSTemplateFormatVersion", "requirements.json": "{}"},
        tmp_path,
        provider="openai",
        model="offline",
        timeout=0.05 if mode == "timeout" else 10,
    )
    expected = "failed" if mode == "p1" else "passed" if mode in {"structured", "p2"} else "unavailable"
    assert result["status"] == expected, result
    if mode in {"structured", "p1", "p2"}:
        assert len(calls) == 2
        assert result["advisory_count"] == (1 if mode == "p2" else 0)
        assert result["blocking_count"] == (1 if mode == "p1" else 0)
    else:
        assert result["error_type"] == ("TimeoutError" if mode == "timeout" else "NoStructuredVerdict")
    assert result["model"] == "offline"
    assert result["effort"] == "high"
    assert (
        yaml.safe_load((config / "settings.yml").read_text(encoding="utf-8"))["providers"]
        == yaml.safe_load(generation_settings)["providers"]
    )


def test_public_summary_exposes_review_method_but_not_reviewer_text():
    from scripts.ci.run_e2e import _public_live_summary

    public = _public_live_summary(
        {
            "scenario": "materialize-boundary/cdn-topology",
            "status": "passed",
            "checks": {"review": True},
            "review_method": "agent",
            "runner_review_status": "failed",
            "agent_review_status": "passed",
            "agent_advisory_count": 2,
            "agent_blocking_count": 0,
            "agent_review": {"response": "private artifact excerpt"},
            "review_directory": "/private/path",
        }
    )
    assert public["review_method"] == "agent" and public["runner_review_status"] == "failed"
    assert public["agent_advisory_count"] == 2 and public["agent_blocking_count"] == 0
    assert "private artifact excerpt" not in json.dumps(public)
    assert "/private/path" not in json.dumps(public)


@pytest.mark.parametrize("value", [True, -1, 9, "private artifact", 1.2])
def test_public_review_counts_accept_only_bounded_integers(value):
    from scripts.ci.run_e2e import _public_live_summary

    public = _public_live_summary(
        {
            "scenario": "materialize-boundary/cdn-topology",
            "status": "passed",
            "agent_advisory_count": value,
            "agent_blocking_count": value,
        }
    )
    assert "agent_advisory_count" not in public and "agent_blocking_count" not in public
