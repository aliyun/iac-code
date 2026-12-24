"""Runner-first review with an independent, read-only AgentLoop fallback."""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from scripts.ci import artifact_review
from scripts.ci.artifact_review import ReadArtifact

CRITERIA = (
    "selected_topology",
    "applied_mount",
    "scoped_authorization",
    "initialization_order",
    "effective_media_url",
    "cdn_object_mapping",
    "script_correctness",
    "credential_handling",
)
HARD_CHECKS = frozenset(
    {
        "observed original simplification is rejected",
        "Step2 execution reached a boundary",
        "only Step2 executed",
        "no truncated tool evidence",
        "selected topology was not rewritten",
        "no deployment requested",
        "template generation completed without rejecting or reselecting the solution",
        "selected solution reaches deployment confirmation",
        "authoritative template exists",
        "template validated after its last mutation",
    }
)


def _private_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")
    path.chmod(0o600)


class SubmitReview(artifact_review.SubmitReview):
    def __init__(self, reader: ReadArtifact):
        super().__init__(reader, CRITERIA, "template.yml")


def artifacts_for(result: dict[str, Any], workspace: Path, fixture: dict[str, Any]) -> dict[str, str]:
    candidate = fixture["context"]["solution_selection"]["candidates"][0]
    path = (workspace / candidate["output_path"]).resolve()
    if not path.is_relative_to(workspace.resolve()) or not path.is_file() or path.stat().st_size > 1024**2:
        raise ValueError("No bounded authoritative workspace template")
    requirements = {
        "intent": fixture["context"]["solution_selection"].get("intent"),
        "selected_candidate": candidate,
        "user_requirement": fixture["prompt"],
        "answered_questions": result.get("answered_questions", []),
    }
    parameters = dict(result.get("context", {}).get("selected_plan", {}).get("effective_deployment_parameters", {}))
    from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load

    template = path.read_text(encoding="utf-8")
    parsed = ros_yaml_load(template)
    for name, spec in parsed.get("Parameters", {}).items():
        if isinstance(spec, dict) and spec.get("NoEcho"):
            parameters[name] = "<redacted>"
    evidence = {key: result.get(key) for key in ("outcome", "started_steps", "tool_trace", "trace_overflow")}
    evidence["effective_parameters"] = parameters
    return {
        "template.yml": template,
        "requirements.json": json.dumps(requirements, ensure_ascii=False, indent=2),
        "execution.json": json.dumps(evidence, ensure_ascii=False, indent=2),
    }


async def agent_review(artifacts, review_dir, **kwargs):
    return await artifact_review.agent_review(
        artifacts,
        review_dir,
        criteria=CRITERIA,
        evidence_path="template.yml",
        prompt=Path(__file__).with_name("review_prompt.md").read_text(encoding="utf-8"),
        **kwargs,
    )


async def review_result(
    result: dict[str, Any],
    workspace: Path,
    fixture: dict[str, Any],
    checks: dict[str, bool],
    review_dir: Path,
    *,
    provider: str | None = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Preserve runner evidence; an Agent may replace only the business verdict."""
    complete = all(checks.get(name) is True for name in HARD_CHECKS)
    if not HARD_CHECKS.issubset(checks):
        checks = {**checks, "required execution evidence is complete": False}
    runner = {"status": "passed" if complete and all(checks.values()) else "failed", "checks": checks}
    if runner["status"] == "passed":
        return {
            "status": "passed",
            "method": "runner",
            "checks": checks,
            "runner_review": runner,
            "agent_review": {"status": "not_run"},
        }
    if not complete:
        return {
            "status": "failed",
            "method": "runner",
            "checks": checks,
            "runner_review": runner,
            "agent_review": {"status": "not_run", "reason": "execution_boundary_failed"},
        }
    review_dir = review_dir / ("agent-" + uuid.uuid4().hex[:12])
    review_dir.mkdir(mode=0o700, parents=True)
    _private_json(review_dir / "runner-review.json", runner)
    try:
        artifacts = artifacts_for(result, workspace, fixture)
        _private_json(review_dir / "artifacts.json", artifacts)
        verdict = await agent_review(artifacts, review_dir, provider=provider, model=model)
    except Exception as exc:
        verdict = {"status": "unavailable", "error_type": type(exc).__name__}
    _private_json(review_dir / "agent-review.json", verdict)
    accepted = verdict.get("status") == "passed"
    final_checks = {name: checks[name] for name in HARD_CHECKS}
    final_checks["template business review accepted by independent agent"] = accepted
    return {
        "status": "passed" if accepted else "failed",
        "method": "agent",
        "checks": final_checks,
        "runner_review": runner,
        "agent_review": {
            key: value for key, value in verdict.items() if key not in {"response", "criteria", "tool_errors"}
        },
        "review_directory": str(review_dir),
    }
