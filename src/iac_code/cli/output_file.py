"""Deliver a local text file as the final answer to one headless prompt."""

from __future__ import annotations

import asyncio
import os
import re
from pathlib import Path
from typing import Any

from iac_code.cli.template_validation import TemplateValidation
from iac_code.tools.base import ToolContext, ToolResult
from iac_code.tools.path_safety import is_sensitive_path
from iac_code.tools.read_file import ReadFileTool
from iac_code.types.permissions import PermissionResult, ToolPermissionContext


def _code_block(text: str, language: str) -> str:
    # A closing fence in the file (e.g. a Markdown example) must remain literal.
    longest = max((len(m[1]) for m in re.finditer(r"(?m)^ {0,3}(`{3,})[ \t]*\r?$", text)), default=2)
    fence = "`" * (longest + 1)
    newline = "" if not text or text.endswith("\n") else "\n"
    return f"{fence}{language}\n{text}{newline}{fence}"


def _file_notes(prefix: str, suffix: str, language: str) -> tuple[str, str]:
    prefix, suffix = prefix.strip("\r\n"), suffix.strip("\r\n")
    # Some models include the requested wrapper on the two inner edges.
    # Only absorb a matching pair. The renderer chooses the actual fence length.
    before, _, opening = prefix.rpartition("\n")
    closing, _, after = suffix.partition("\n")
    if opening.strip() == "```" + language and closing.strip() == "```":
        prefix, suffix = before.rstrip("\r\n"), after.lstrip("\r\n")
    return prefix, suffix


class OutputFileTool(ReadFileTool):
    """Keep the file private to the runner, out of tool results and model history."""

    def __init__(self, validation: TemplateValidation) -> None:
        self.validation = validation
        self.text: str | None = None

    @property
    def name(self) -> str:
        return "output_file"

    @property
    def description(self) -> str:
        return (
            "Finish the request by returning a complete UTF-8 workspace file directly as one Markdown code block. "
            "Use when the user requests the full file in the reply. Set language to the requested fence label. "
            "Finish all edits, validation and review first. Call alone. The file bypasses the model output limit. "
            "Put all requested accompanying text in prefix or suffix. The CLI adds the code fences. "
            "Omit both for file-only replies. "
            "Never use for secrets, summaries alone, or requests to save a file only."
        )

    @property
    def input_schema(self) -> dict[str, Any]:
        return {
            "type": "object",
            "properties": {
                "path": {"type": "string", "minLength": 1, "description": "Final file in the working directory."},
                "language": {
                    "type": "string",
                    "description": "Markdown code fence label, e.g. yaml, json, hcl, python. Omit for no label.",
                    "pattern": r"^[A-Za-z0-9_+#.-]*$",
                },
                "prefix": {
                    "type": "string",
                    "description": "Optional Markdown before the code block, e.g. a verified validation result.",
                },
                "suffix": {
                    "type": "string",
                    "description": "Optional Markdown after the code block, e.g. a requested resource list or notes.",
                },
            },
            "required": ["path"],
            "additionalProperties": False,
        }

    async def check_permissions(self, input: dict, context=None) -> PermissionResult:
        # An explicit denial of read_file must also cover direct file delivery.
        if isinstance(context, ToolPermissionContext):
            from iac_code.services.permissions.pipeline import check_tool_permission

            return await check_tool_permission(ReadFileTool(), input, context)
        return await super().check_permissions(input, context)

    async def execute(self, *, tool_input: dict[str, Any], context: ToolContext) -> ToolResult:
        # Use the same bounded, no-symlink reader as the validation receipt check.
        from iac_code.tools.cloud.aliyun.api_contract import ApiContractError, _read_body_file

        language = tool_input.get("language", "")
        if not re.fullmatch(r"[A-Za-z0-9_+#.-]*", language):
            return ToolResult.error("Use a single Markdown language label without spaces or backticks.")
        prefix, suffix = _file_notes(tool_input.get("prefix", ""), tool_input.get("suffix", ""), language)
        if any(re.search(r"(?m)^[ \t]*(?:`{3,}|~{3,})", part) for part in (prefix, suffix)):
            return ToolResult.error("Use prose, lists or tables in prefix and suffix. Omit code fences.")
        try:
            root = Path(context.cwd).resolve()
            path = Path(os.path.abspath(root / tool_input["path"]))
            if not path.is_relative_to(root) or is_sensitive_path(str(path)) or not path.is_file():
                return ToolResult.error("Choose a regular, non-sensitive file in the working directory.")
            data = await asyncio.to_thread(_read_body_file, path)
            text = data.decode("utf-8")
            if "\x00" in text:
                return ToolResult.error("output_file requires a UTF-8 text file.")
        except (ApiContractError, OSError, ValueError, RuntimeError):
            return ToolResult.error("Cannot read the complete file. Check its path, size and UTF-8 encoding.")
        if failure := self.validation.failure(output=(path, data)):
            return ToolResult.error(failure)
        block = _code_block(text, language)
        self.text = "\n\n".join(part for part in (prefix, block, suffix) if part.strip())
        return ToolResult(content="File selected as the final answer.", terminal=True)
