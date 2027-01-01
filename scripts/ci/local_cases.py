"""Load case-local registrations without importing or executing their runners."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def load_case_specs(repo: Path) -> list[dict[str, Any]]:
    specs = []
    names = set()
    for path in sorted((repo / "scripts/ci/cases").glob("*/case.json")):
        spec = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(spec, dict) or set(spec) - {"multimodal"} != {"name", "timeout", "live_runner"}:
            raise ValueError(f"Invalid local E2E registration: {path}")
        name, timeout, runner = spec["name"], spec["timeout"], spec["live_runner"]
        script = path.with_name("run.py")
        if (
            not isinstance(name, str)
            or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,99}", name)
            or name in names
            or type(timeout) is not int
            or not isinstance(spec.get("multimodal", False), bool)
            or not 60 <= timeout <= 7200
            or runner not in {"knowledge_wiki_normal", "knowledge_wiki", "pipeline_step"}
            or not script.is_file()
            or not script.resolve().is_relative_to(repo.resolve())
        ):
            raise ValueError(f"Invalid local E2E registration: {path}")
        names.add(name)
        specs.append(
            {
                **spec,
                "script": script.relative_to(repo).as_posix(),
                "args": ("--execute",),
                "suite": "live",
                "group": "readonly",
            }
        )
    return specs
