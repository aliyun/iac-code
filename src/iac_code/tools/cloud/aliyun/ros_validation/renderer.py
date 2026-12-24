"""Stable human and machine rendering for ROS validation reports."""

from __future__ import annotations

from iac_code.i18n import _
from iac_code.tools.cloud.aliyun.ros_validation.model import Diagnostic, Severity, ValidationReport, display_path

_EXAMPLE_LIMIT = 3


def _severity_label(value: str) -> str:
    if value == "ERROR":
        return _("ERROR")
    if value == "WARNING":
        return _("WARNING")
    return _("LIMITATION")


def _render_items(diagnostics: tuple[Diagnostic, ...], *, summary_only: bool) -> list[list[Diagnostic]]:
    """Keep every actionable finding. Group limitations at their first occurrence in full mode."""
    limitations: dict[str, list[Diagnostic]] = {}
    result: list[list[Diagnostic]] = []
    for item in diagnostics:
        if item.severity != Severity.LIMITATION:
            result.append([item])
        elif not summary_only:
            if item.code not in limitations:
                limitations[item.code] = []
                result.append(limitations[item.code])
            limitations[item.code].append(item)
    return result


def render_validation_report(
    report: ValidationReport, *, blocking: bool | None = None, include_counts: bool = True, summary_only: bool = True
) -> str:
    if blocking is None:
        blocking = report.has_errors or report.analysis_incomplete
    rendered_items = _render_items(report.diagnostics, summary_only=summary_only)
    if not rendered_items and not blocking:
        return ""
    lines: list[str] = []
    if include_counts:
        title = _("ROS local validation failed") if blocking else _("ROS local validation completed")
        if summary_only:
            lines.append(_("{}: {} errors, {} warnings.").format(title, report.error_count, report.warning_count))
        else:
            lines.append(
                _("{}: {} errors, {} warnings, {} limitations.").format(
                    title, report.error_count, report.warning_count, report.limitation_count
                )
            )
    if report.analysis_incomplete:
        lines.append(_("Analysis did not complete; this call was blocked to avoid missed errors."))
    for index, items in enumerate(rendered_items, 1):
        item = items[0]
        if len(items) > 1:
            examples = items[:_EXAMPLE_LIMIT]
            lines.append(
                "{}. [{} {}] {}".format(
                    index,
                    _severity_label(item.severity.value),
                    item.code,
                    _("{} occurrences; showing {} examples.").format(len(items), len(examples)),
                )
            )
            for example in examples:
                lines.append(_("   example path: {} — {}").format(display_path(example.path), example.summary))
            if len(items) > len(examples):
                lines.append(
                    _("   {} additional occurrences are available in structured diagnostics.").format(
                        len(items) - len(examples)
                    )
                )
            continue
        if item.source_span is not None:
            prefix = _("generated JSON ") if item.source_span.synthetic else ""
            location = _("{}line {}:{}").format(prefix, item.source_span.line, item.source_span.column)
        else:
            location = _("no source location")
        lines.append(
            "{}. [{} {}] {} — {}".format(index, _severity_label(item.severity.value), item.code, location, item.summary)
        )
        lines.append(_("   path: {}").format(display_path(item.path)))
        for related in item.related_locations:
            if related.source_span is not None:
                prefix = _("generated JSON ") if related.source_span.synthetic else ""
                related_location = _("{}line {}:{}").format(
                    prefix,
                    related.source_span.line,
                    related.source_span.column,
                )
            else:
                related_location = _("no source location")
            lines.append(
                _("   Related location ({}): {}, path: {}").format(
                    related.label,
                    related_location,
                    display_path(related.path),
                )
            )
        if item.suggestion:
            lines.append(_("   Suggestion: {}").format(item.suggestion))
            if summary_only and item.severity == Severity.WARNING:
                continue
        if item.detail and item.detail != item.summary:
            lines.append("   {}".format(item.detail))
        if item.expected:
            lines.append(_("   expected: {}").format(item.expected))
        if item.actual:
            lines.append(_("   actual: {}").format(item.actual))
    return "\n".join(lines)
