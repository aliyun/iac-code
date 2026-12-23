"""Current-invocation propagation of an already generated ROS report."""

from __future__ import annotations

from dataclasses import dataclass

from iac_code.i18n import _
from iac_code.tools.base import ToolResult
from iac_code.tools.cloud.aliyun.ros_validation.model import ValidationReport
from iac_code.tools.cloud.aliyun.ros_validation.renderer import render_validation_report


def with_validation_review(tool_name: str, content: str, result: ToolResult) -> str:
    """Guide the next model turn after result storage, preserving the API response and validation status."""
    if tool_name not in {"ros_validate_template", "aliyun_api"} or result.is_error:
        return content
    metadata = result.metadata or {}
    receipt = metadata.get("ros_remote_validation")
    status = receipt.get("http_status") if isinstance(receipt, dict) else None
    if not isinstance(status, int) or not 200 <= status < 300:
        return content

    # Use trusted diagnostic codes even when the full result has been moved to a file.
    report = metadata.get("ros_validation")
    counts = report.get("counts_by_code") if isinstance(report, dict) else None
    review = (
        "For validation-only requests, report findings without editing. When generating or updating a template, "
        "check actual counts, placement, references and access in every branch against the user's requirements. "
        "Split resources and update dependents if needed unless explicitly prohibited."
    )
    if isinstance(counts, dict) and counts.get("ROS5107"):
        review += (
            " Resolve ROS5107 in every branch. Only an explicit request for that resource permits unrestricted "
            "access. Examples do not grant permission. Derive permitted CIDRs from the intended clients, e.g. "
            "read CidrBlock from DATASOURCE::VPC::VSwitch at deployment, or require a CIDR input without a default."
        )
    if isinstance(report, dict) and isinstance(counts, dict) and counts.get("ROS5109"):
        review += (
            " Resolve ROS5109 using the intended clients' existing groups. Ingress rules do not transfer "
            "membership. Correct the service allowlist unless the selected group is intentional. "
            "Do not add clients to another group just to clear the warning."
        )
        # A full API response can be externalized. Keep the actionable finding next to the reminder.
        if "ROS5109" not in content:
            findings = [d for d in report.get("diagnostics", []) if isinstance(d, dict) and d.get("code") == "ROS5109"]
            for item in findings[:3]:
                review += "\n" + " ".join(str(item.get(k) or "") for k in ("path", "summary", "suggestion"))
    return content + "\n\n" + review + " Fix every correctable mismatch and revalidate after edits."


@dataclass(frozen=True)
class RosPreflightOutcome:
    report: ValidationReport
    blocking_result: ToolResult | None
    template_analyzed: bool = False
    summary_only: bool = True

    # Compatibility for callers/tests that previously consumed ToolResult
    # directly from check_template().
    @property
    def is_error(self) -> bool:
        return self.blocking_result is not None

    @property
    def content(self) -> str:
        if self.blocking_result is not None:
            return self.blocking_result.content
        return render_validation_report(self.report, blocking=False, summary_only=self.summary_only)


def outcome_from_report(
    report: ValidationReport, *, template_analyzed: bool = False, summary_only: bool = True
) -> RosPreflightOutcome:
    blocking = report.has_errors or report.analysis_incomplete
    result = (
        ToolResult(
            content=render_validation_report(report, blocking=True, summary_only=summary_only),
            is_error=True,
            metadata={"ros_validation": report.to_dict()},
        )
        if blocking
        else None
    )
    return RosPreflightOutcome(report, result, template_analyzed=template_analyzed, summary_only=summary_only)


def _merge_report_payload(existing: dict, current: dict) -> dict:
    existing_diagnostics = existing.get("diagnostics")
    current_diagnostics = current.get("diagnostics")
    if not isinstance(existing_diagnostics, list) or not isinstance(current_diagnostics, list):
        merged = dict(existing)
        merged.update(current)
        return merged

    diagnostics: list[dict] = []
    diagnostic_ids: set[str] = set()
    for item in [*existing_diagnostics, *current_diagnostics]:
        if not isinstance(item, dict):
            continue
        identifier = item.get("diagnostic_id")
        if isinstance(identifier, str):
            if identifier in diagnostic_ids:
                continue
            diagnostic_ids.add(identifier)
        diagnostics.append(dict(item))

    counts_by_code: dict[str, int] = {}
    for item in diagnostics:
        code = item.get("code")
        if isinstance(code, str):
            counts_by_code[code] = counts_by_code.get(code, 0) + 1

    merged = dict(existing)
    merged.update(current)
    merged.update(
        {
            "diagnostics": diagnostics,
            "error_count": sum(item.get("severity") == "ERROR" for item in diagnostics),
            "warning_count": sum(item.get("severity") == "WARNING" for item in diagnostics),
            "limitation_count": sum(item.get("severity") == "LIMITATION" for item in diagnostics),
            "counts_by_code": counts_by_code,
            "analysis_incomplete": bool(existing.get("analysis_incomplete"))
            or bool(current.get("analysis_incomplete")),
        }
    )
    return merged


def attach_ros_validation(result: ToolResult, outcome: RosPreflightOutcome | None) -> ToolResult:
    if outcome is None or not outcome.report.diagnostics:
        return result
    report_dict = outcome.report.to_dict()
    existing_metadata = dict(result.metadata or {})
    existing = existing_metadata.get("ros_validation")
    if isinstance(existing, dict):
        existing_ids = {item.get("diagnostic_id") for item in existing.get("diagnostics", []) if isinstance(item, dict)}
        if all(item.diagnostic_id in existing_ids for item in outcome.report.diagnostics):
            return result
        report_dict = _merge_report_payload(existing, report_dict)
    existing_metadata["ros_validation"] = report_dict
    # After a failed call, "0 errors" from the local check can be mistaken for a remote pass.
    rendered = render_validation_report(
        outcome.report, blocking=False, include_counts=not result.is_error, summary_only=outcome.summary_only
    )
    content = result.content
    if rendered and rendered not in content:
        content += _("\n\n---\nROS local preflight diagnostics:\n") + rendered
    return ToolResult(
        content=content,
        is_error=result.is_error,
        new_messages=list(result.new_messages),
        context_modifier=result.context_modifier,
        metadata=existing_metadata,
    )
