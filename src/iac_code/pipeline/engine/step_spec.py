"""StepSpec — lightweight data-driven step definition."""

from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from iac_code.pipeline.engine.context import PipelineContext


@dataclass
class IncludeExcludeConfig:
    """Shared config for include/exclude semantics (tools, base_prompt_sections)."""

    include: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class A2AArtifactSpec:
    """A file artifact extracted from a completed step conclusion."""

    path: str
    content: str | None = None
    media_type: str = "auto"
    role: str = "final"
    supersedes_path: str | None = None
    content_from_file: str | None = None
    when_conclusion_field_equals: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class StepSurfaceOverride:
    """Per-surface overrides for selected step fields."""

    prompt_file: str | None = None
    inject_tools: list[str] | None = None
    conclusion_schema: dict[str, Any] | None = None


@dataclass
class HandoffContextConfig:
    """Context fields to include when handing off from pipeline to normal chat."""

    include: list[str] = field(default_factory=list)


@dataclass
class OnCompletePolicy:
    """Pipeline-level action policy evaluated when the finite pipeline completes."""

    action: str
    apply_on: list[str] = field(default_factory=lambda: ["completed"])
    handoff_context: HandoffContextConfig = field(default_factory=HandoffContextConfig)


@dataclass(frozen=True)
class WikiSeed:
    """Initial search text and optional trusted keyword guidance supplied by a step."""

    text: str
    source: str = "step_seed"
    keyword_guidance: str = ""


@dataclass
class StepSpec:
    """Data-driven step definition. Loaded from pipeline.yaml."""

    step_id: str
    conclusion_field: str
    forward: str | None
    prompt_file: str
    skill: str | None = None
    step_type: str = "normal"
    sub_pipeline_name: str | None = None
    tools: IncludeExcludeConfig | None = None
    auto_advance: bool = True
    complete_step_terminal: bool = True
    max_agent_turns: int = 50
    context_fields: list[str] = field(default_factory=list)
    enabled_when: str | None = None
    hooks_file: str | None = None
    on_enter: Callable[[PipelineContext], None] | None = None
    on_exit: Callable[[PipelineContext, dict], None] | None = None
    completion_enricher: Callable[..., dict[str, Any]] | None = None
    #: Optional visible reply after successful completion; the step decides whether a reply is missing.
    completion_reply_builder: Callable[..., str | None] | None = None
    #: Per-step skill/prompt replacements; never added to base prompt sections.
    prompt_context_builder: Callable[[], dict[str, Any]] | None = None
    #: Receives only current, non-stale upstream values. An empty seed skips the search.
    wiki_seed_builder: Callable[[dict[str, Any]], WikiSeed] | None = None
    on_resource_observed: Callable[..., object] | None = None
    on_rollback_cleanup_required: Callable[..., object] | None = None
    #: Optional pre-check for structured waiting-input payloads. Returning a message keeps the step waiting.
    validate_structured_confirmation: Callable[..., str | None] | None = None
    base_prompt_sections: IncludeExcludeConfig | None = None
    inject_tools: list[str] = field(default_factory=list)
    ui_mode: str | None = None
    conclusion_schema: dict | None = None
    completion_input_schema: dict | None = None
    max_conclusion_retries: int = 2
    interrupt_judge_failure: str = "continue"
    completion_guards: list[dict] = field(default_factory=list)
    description: str = ""
    exit_condition: dict | None = None
    a2a_artifacts: list[A2AArtifactSpec] = field(default_factory=list)
    surface_overrides: dict[str, StepSurfaceOverride] = field(default_factory=dict)
    config: dict[str, Any] = field(default_factory=dict)

    def prompt_file_for_surface(self, surface: str | None) -> str:
        override = self.surface_overrides.get(surface or "")
        if override is not None and override.prompt_file is not None:
            return override.prompt_file
        return self.prompt_file

    def inject_tools_for_surface(self, surface: str | None) -> list[str]:
        override = self.surface_overrides.get(surface or "")
        if override is not None and override.inject_tools is not None:
            return list(override.inject_tools)
        return list(self.inject_tools)

    def conclusion_schema_for_surface(self, surface: str | None) -> dict[str, Any] | None:
        override = self.surface_overrides.get(surface or "")
        if override is not None and override.conclusion_schema is not None:
            return override.conclusion_schema
        return self.conclusion_schema


@dataclass
class SubPipelineSpec:
    """Definition of a reusable sub-pipeline block."""

    name: str
    steps: list[StepSpec]
    max_rollbacks: int
    iterate_over: str
    context_fields_from_parent: list[str] = field(default_factory=list)


@dataclass
class AllowUserEscapes:
    """Pipeline-level toggles for user escape triggers ($/!/slash).

    Each field defaults to False; pipeline.yaml can opt-in per trigger.
    """

    skill: bool = False
    command: bool = False
    shell: bool = False


@dataclass
class LoadedPipeline:
    """Fully resolved pipeline ready for execution."""

    name: str
    steps: list[StepSpec]
    context_dependencies: dict[str, list[str]]
    max_rollbacks: int
    skills: dict[str, str]
    feature_flags: dict[str, bool] = field(default_factory=dict)
    sub_pipelines: dict[str, SubPipelineSpec] = field(default_factory=dict)
    base_prompt_sections: IncludeExcludeConfig = field(default_factory=IncludeExcludeConfig)
    pipeline_tools: dict[str, type] = field(default_factory=dict)
    allow_user_escapes: AllowUserEscapes = field(default_factory=AllowUserEscapes)
    on_complete: OnCompletePolicy | None = None
    skill_roots: dict[str, str] = field(default_factory=dict)
    emit_stack_events: bool = False
    prerequisites: dict[str, Any] = field(default_factory=dict)
    prerequisite_resolution: dict[str, Any] = field(default_factory=dict)


def _resolve_dotted(value: object, path: str) -> object:
    """Resolve a dot-separated path against a nested dict/list structure."""
    for part in path.split("."):
        if isinstance(value, dict):
            value = value.get(part)  # ty: ignore[invalid-argument-type]
        elif isinstance(value, list) and part.isdigit():
            idx = int(part)
            value = value[idx] if 0 <= idx < len(value) else None
        else:
            return None
        if value is None:
            return None
    return value


def render_prompt(
    template: str,
    ctx: PipelineContext,
    context_fields: list[str],
    *,
    extra_context: dict[str, Any] | None = None,
) -> str:
    """Render a prompt template by replacing {field_name} placeholders with context JSON.

    Supports dot-notation: {field.sub_key} resolves into the conclusion dict.
    Uses plain string replacement so that other curly braces in the template
    (e.g. JSON examples) are preserved verbatim.
    """
    result = template
    for field_name in context_fields:
        value = ctx.get_conclusion(field_name)
        result = _render_prompt_value(result, field_name, value, empty_object_when_missing=True)

    for field_name, value in (extra_context or {}).items():
        result = _render_prompt_value(result, field_name, value, empty_object_when_missing=False)
    return result


def _render_prompt_value(
    template: str,
    field_name: str,
    value: object,
    *,
    empty_object_when_missing: bool,
) -> str:
    if empty_object_when_missing and not value:
        replacement = "{}"
    elif value is None:
        replacement = ""
    elif isinstance(value, str):
        replacement = value
    else:
        replacement = json.dumps(value, ensure_ascii=False, indent=2)

    result = template.replace("{" + field_name + "}", replacement)

    for key in _collect_dotted_refs(result, field_name):
        sub_value = _resolve_dotted(value, key) if isinstance(value, dict) else None
        if sub_value is None:
            sub_replacement = ""
        elif isinstance(sub_value, str):
            sub_replacement = sub_value
        else:
            sub_replacement = json.dumps(sub_value, ensure_ascii=False, indent=2)
        result = result.replace("{" + field_name + "." + key + "}", sub_replacement)
    return result


def _collect_dotted_refs(template: str, prefix: str) -> list[str]:
    """Find all {prefix.xxx.yyy} references in template, return the xxx.yyy parts."""
    import re

    pattern = re.escape(prefix) + r"\.([a-zA-Z0-9_.]+)"
    refs: list[str] = []
    for m in re.finditer(r"\{" + pattern + r"\}", template):
        refs.append(m.group(1))
    return refs
