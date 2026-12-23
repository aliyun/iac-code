"""Track actual ROS validation calls made during one headless prompt."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

from iac_code.i18n import _
from iac_code.types.stream_events import StreamEvent, ToolResultEvent, ToolUseEndEvent


def _local_path(source: Path | str) -> Path:
    # Normalize relative paths without following symlinks during the final file check.
    return Path(os.path.abspath(os.path.expanduser(source)))


class TemplateValidation:
    """Use the last validation of the requested file, or the last ROS validation by default."""

    def __init__(self, required: Path | None = None) -> None:
        self._required = _local_path(required) if required else None
        self._pending: dict[str, Path | None] = {}
        self._last: tuple[Path | None, ToolResultEvent] | None = None

    def handle(self, event: StreamEvent) -> None:
        if isinstance(event, ToolUseEndEvent):
            if event.name == "ros_validate_template":
                source = event.input.get("template_url")
            elif (
                event.name == "aliyun_api"
                and str(event.input.get("product")).casefold() == "ros"
                and str(event.input.get("action")).casefold() == "validatetemplate"
            ):
                params = event.input.get("params")
                source = params.get("TemplateURL") if isinstance(params, dict) else None
            else:
                return
            path = None
            if isinstance(source, str) and source and "://" not in source:
                try:
                    path = _local_path(source)
                except (OSError, RuntimeError, ValueError):
                    pass
            self._pending[event.tool_use_id] = path
        elif isinstance(event, ToolResultEvent) and (
            event.tool_name == "ros_validate_template" or event.tool_use_id in self._pending
        ):
            path = self._pending.pop(event.tool_use_id, None)
            # An unregistered tool never ran. Keep any prior validation result
            # and let strict mode continue to require an actual remote receipt.
            if event.is_error and (event.metadata or {}).get("tool_not_found") is True:
                return
            if self._required is None or path == self._required:
                self._last = path, event

    def failure(self, *, output: tuple[Path, bytes] | None = None) -> str | None:
        """Check the exact output snapshot, or re-read the final file at process exit."""
        if output is not None and self._required is not None and output[0] != self._required:
            return "output_file must use the file specified by --require-validated-template."
        missing = _("The required ROS template has no successful remote ValidateTemplate result.")
        if self._last is None:
            return missing if self._required else None
        path, event = self._last
        if event.is_error:
            return _("ROS template validation failed. Check the tool result and validate the repaired template again.")

        receipt = (event.metadata or {}).get("ros_remote_validation")
        if not isinstance(receipt, dict) or not receipt.get("sha256") or path is None:
            return missing if self._required else None
        status = receipt.get("http_status")
        if not isinstance(status, int) or not 200 <= status < 300:
            return missing
        from iac_code.tools.cloud.aliyun.api_contract import ApiContractError, _read_body_file

        # The file can change after the tool succeeds, including through a shell or an external editor.
        changed = _("The ROS template is missing or has changed since validation. Validate the final file again.")
        try:
            if output is not None and output[0] == path:
                data = output[1]
            else:
                if not path.is_file():
                    return changed
                data = _read_body_file(path)
        except (ApiContractError, OSError, ValueError):
            return changed
        if hashlib.sha256(data).hexdigest() != receipt["sha256"]:
            return changed
        if self._required:
            from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

            parsed = parse_template_source(data.decode("utf-8")).template
            body = parsed.data if parsed else None
            resources = body.get("Resources") if isinstance(body, dict) else None
            if not isinstance(resources, dict) or not resources:
                return _("The required ROS template must contain a non-empty Resources section.")
        return None
