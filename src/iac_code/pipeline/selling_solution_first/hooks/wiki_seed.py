"""Bounded retrieval input for materializing a selected solution."""

from __future__ import annotations

import re
from typing import Any

from iac_code.pipeline.engine.step_spec import WikiSeed
from iac_code.services.permissions.audit import sanitize_prompt_text

_KEYWORD_GUIDANCE = (
    "For a selected solution, prioritize the business goal and functions to implement, including "
    "software deployment and integration implied by resource roles. Include relevant products and "
    "explicit technical constraints. Keep requested identifiers, but give recommended sizes and SKUs "
    "lower priority. Do not invent an application for an infrastructure-only request."
)

_SENSITIVE = re.compile(
    r"password|passphrase|pwd|secret|token|access.?key|api.?key|private.?key|credential|密码|密钥|令牌", re.I
)


def build_wiki_seed(upstream: dict[str, Any]) -> WikiSeed:
    """Search from the authoritative Step 1 choice resolved by on_enter."""
    text = selected_solution_seed(upstream.get("solution_selection"))
    return WikiSeed(text, source="selected_solution", keyword_guidance=_KEYWORD_GUIDANCE)


def _text(value: Any) -> str:
    if not isinstance(value, (str, int, float)):
        return ""
    return " ".join(str(value).split())


def _items(value: Any) -> list:
    return value if isinstance(value, list) else [value]


def _constraint(item: dict) -> str:
    target = " ".join(_text(item.get(key)) for key in ("target", "property")).strip()
    if not target or _SENSITIVE.search(target):
        return ""
    values = ", ".join(filter(None, map(_text, _items(item.get("value")))))
    return f"{target} {_text(item.get('operator'))} {values}{_text(item.get('unit'))}".strip()


def selected_solution_seed(selection: Any) -> str:
    """Use the resolved choice only. Never serialize the other options or raw user input."""
    if not isinstance(selection, dict) or selection.get("selection_valid") is False:
        return ""
    choice = selection.get("selected_candidate")
    if not isinstance(choice, dict) or not choice:
        return ""
    intent = selection.get("intent") or choice.get("intent")
    if not isinstance(intent, dict):
        intent = {}

    lines: list[str] = []

    def add(label: str, values: Any, limit: int) -> None:
        parts = dict.fromkeys(filter(None, map(_text, _items(values))))
        if parts:
            text = sanitize_prompt_text("; ".join(parts), max_chars=limit)
            lines.append(f"{label}: {text}")

    add("Business goal", intent.get("business_type"), 90)
    add("Core requirements", intent.get("core_requirements"), 90)
    preferences = intent.get("non_functional")
    if isinstance(preferences, dict):
        preferences = [f"{k}={_text(v)}" for k, v in preferences.items() if _text(v) and not _SENSITIVE.search(k)]
    add("Deployment preferences", preferences, 110)
    constraints = choice.get("hard_constraints") or intent.get("hard_constraints")
    add("Explicit constraints", [_constraint(c) for c in _items(constraints) if isinstance(c, dict)], 140)

    # Reserve space for responsibilities even if the summary is full of recommended SKUs.
    roles = []
    for item in _items(choice.get("resource_intents") or intent.get("resource_intents")):
        if isinstance(item, dict) and (product := _text(item.get("product"))):
            action = _text(item.get("action"))
            role = _text(item.get("role"))
            roles.append(f"{action} {product} {role[:70]}".strip())
    add("Resource roles", roles, 260)
    add("Selected solution", choice.get("name"), 60)
    add("Solution summary", choice.get("summary"), 150)
    add("Topology", choice.get("topology"), 90)
    add("Products", choice.get("products"), 70)
    return "\n".join(lines)
