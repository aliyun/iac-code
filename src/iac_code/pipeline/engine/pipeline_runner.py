"""PipelineRunner — generic config-driven pipeline orchestrator."""

from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
import logging
import os
import stat
import time
from collections import deque
from collections.abc import AsyncGenerator, Awaitable, Callable, Mapping
from contextlib import aclosing
from copy import deepcopy
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, cast
from unittest.mock import Mock

from iac_code.a2a.backup import run_sync_fenced
from iac_code.a2a.execution_control import current_execution_control, execution_checkpoint, execution_non_advancing_wait
from iac_code.agent.message import ContentBlock, Message, ToolResultBlock
from iac_code.i18n import _
from iac_code.pipeline.engine.cleanup import (
    CleanupLedger,
    CleanupLedgerWriteStatus,
    CleanupResource,
    ObservedResource,
)
from iac_code.pipeline.engine.complete_step_tool import CompletionValidationError
from iac_code.pipeline.engine.context import PipelineContext
from iac_code.pipeline.engine.display_replay import DISPLAY_TRANSCRIPT_FILENAME
from iac_code.pipeline.engine.events import PipelineEvent, PipelineEventType, backup_blocked_event
from iac_code.pipeline.engine.handoff import build_handoff_summary, terminal_outcome_from_completed_event
from iac_code.pipeline.engine.interrupt import InterruptController, InterruptVerdict
from iac_code.pipeline.engine.loader import load_pipeline_dir
from iac_code.pipeline.engine.observability import PipelineObservability
from iac_code.pipeline.engine.public_errors import public_error, public_error_from_exception
from iac_code.pipeline.engine.resume_recovery import (
    last_resume_tool_id,
    reconcile_resume_messages,
    user_message_already_in_resume,
)
from iac_code.pipeline.engine.session import PipelineIdentity, PipelineSession, RestoreResult
from iac_code.pipeline.engine.state_machine import StateMachine
from iac_code.pipeline.engine.step_executor import StepExecutor
from iac_code.pipeline.engine.step_spec import AllowUserEscapes, LoadedPipeline, OnCompletePolicy, StepSpec
from iac_code.pipeline.engine.sub_pipeline_executor import SubPipelineExecutor
from iac_code.pipeline.engine.transcript_storage import FirstModelRequestTranscript
from iac_code.pipeline.engine.types import StepResult, StepStatus
from iac_code.pipeline.engine.ui_contract import (
    PipelineStepType,
    SelectedCandidate,
    encode_deployment_confirmation,
    parse_deployment_confirmation,
    parse_selected_candidate,
)
from iac_code.pipeline.engine.user_input import (
    PipelineInputAcceptance,
    PipelineInputContent,
    PipelineUserInput,
    normalize_pipeline_user_input,
)
from iac_code.services.permission_wait import PermissionWaitCheckpointStore, RecoveredPermissionAuditBoundary
from iac_code.services.session_backup import BackupReason, SessionBackupBlocked, SessionBackupService
from iac_code.services.session_metadata import SESSION_JSONL_FILENAME, SESSION_METADATA_FILENAME
from iac_code.services.session_prompt_time import SessionPromptTime
from iac_code.services.session_storage import PIPELINE_USER_HISTORY_KEY
from iac_code.types.stream_events import (
    AskUserQuestionEvent,
    CloudResourceSelectionEvent,
    PermissionRequestEvent,
    PermissionWaitSuspended,
    ResourceObservedEvent,
    StreamEvent,
    SubPipelineStreamEvent,
    TextDeltaEvent,
    ThinkingDeltaEvent,
)
from iac_code.utils.public_errors import sanitize_strict_text

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class CanceledCheckpointSafety:
    safe: bool
    reason: str


_TERMINAL_SIDECAR_STATUSES = {"completed", "user_aborted", "failed", "discarded"}
_CURRENT_STEP_USER_INPUT_KEY = "current_step_user_input"
_CURRENT_STEP_USER_INPUT_CONTENT_KEY = "current_step_user_input_content"
_CURRENT_STEP_RESUME_MESSAGES_KEY = "current_step_resume_messages"
_CURRENT_STEP_PRECOMPLETED_TOOLS_KEY = "current_step_precompleted_tools"
_PENDING_ASK_USER_QUESTION_RESUME_KEY = "pending_ask_user_question_resume"
_PENDING_ASK_USER_QUESTION_INPUT_KEY = "pending_ask_user_question_input"
_PENDING_INPUT_KIND_KEY = "pending_input_kind"
_ASK_USER_QUESTION_KIND = "ask_user_question"
_PIPELINE_PAUSE_CONFIRMATION_KIND = "pipeline_pause_confirmation"
_CANDIDATE_SELECTION_PAYLOAD_FIELDS = frozenset(
    {
        "selected_candidate_name",
        "selected_candidate_index",
        "selected_evaluated_candidate_index",
        "parameter_overrides",
        "deployment_parameters",
        "parameters",
    }
)
_REAL_RESTORE_FAILURE_REASONS = {
    "corrupt_meta",
    "invalid_meta",
    "unknown_status",
    "missing_context",
    "corrupt_context",
    "invalid_context",
}


def _is_a2a_surface(surface: str) -> bool:
    return surface == "a2a" or surface.startswith("a2a_")


_SIDECAR_ROOT_DIRS = {"a2a", "image-cache", "pipeline", "tool-results"}
_SIDECAR_ROOT_FILES = {
    ".backup-state.json",
    ".backup-lock",
    ".permission-audit.jsonl.lock",
    "permission-audit.jsonl",
    ".usage.jsonl.lock",
    "usage.jsonl",
}


def _strict_log_value(value: Any) -> Any:
    if isinstance(value, str | Path):
        return sanitize_strict_text(str(value))
    return value


def _entry_exists_no_follow(path: Path) -> bool:
    try:
        path.stat(follow_symlinks=False)
    except OSError:
        return False
    return True


def _is_reparse_point(path: Path) -> bool:
    try:
        attributes = getattr(path.stat(follow_symlinks=False), "st_file_attributes", 0)
    except OSError:
        return False
    return bool(attributes & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))


def _is_directory_entry(path: Path) -> bool:
    if path.is_symlink() or _is_reparse_point(path):
        return False
    try:
        return stat.S_ISDIR(path.stat(follow_symlinks=False).st_mode)
    except OSError:
        return False


def _is_regular_file_entry(path: Path) -> bool:
    if path.is_symlink() or _is_reparse_point(path):
        return False
    try:
        return stat.S_ISREG(path.stat(follow_symlinks=False).st_mode)
    except OSError:
        return False


def _is_allowed_sidecar_file_name(name: str) -> bool:
    if name in _SIDECAR_ROOT_FILES:
        return True
    prefix = "permission-audit.jsonl."
    suffix = name[len(prefix) :] if name.startswith(prefix) else ""
    return suffix.isdecimal()


def _is_safe_sidecar_directory_tree(path: Path) -> bool:
    if not _is_directory_entry(path):
        return False
    stack = [path]
    while stack:
        current = stack.pop()
        try:
            children = list(current.iterdir())
        except OSError:
            return False
        for child in children:
            if child.is_symlink() or _is_reparse_point(child):
                return False
            try:
                mode = child.stat(follow_symlinks=False).st_mode
            except OSError:
                return False
            if stat.S_ISDIR(mode):
                stack.append(child)
            elif not stat.S_ISREG(mode):
                return False
    return True


def _is_safe_sidecar_root_child(child: Path) -> bool:
    if _is_allowed_sidecar_file_name(child.name):
        return _is_regular_file_entry(child)
    return child.name in _SIDECAR_ROOT_DIRS and _is_safe_sidecar_directory_tree(child)


def _storage_method(storage: Any, name: str) -> Any | None:
    method = getattr(storage, name, None)
    if isinstance(method, Mock) and method.side_effect is None and isinstance(method.return_value, Mock):
        return None
    return method


class PipelineStatePersistenceError(RuntimeError):
    """Raised when recovery-critical pipeline state cannot be persisted."""

    def __init__(self, message: str, *, step_id: str | None = None) -> None:
        super().__init__(message)
        self.step_id = step_id


@dataclass(frozen=True)
class PendingAskUserQuestion:
    """Recovery-critical representation of an unanswered pipeline question."""

    tool_use_id: str
    question: str
    options: list[dict[str, Any]]
    allow_free_text: bool = True
    free_text_prompt: str = ""
    answer: dict[str, str] | None = None

    @classmethod
    def from_event(cls, event: AskUserQuestionEvent) -> PendingAskUserQuestion:
        return cls(
            tool_use_id=str(event.tool_use_id),
            question=str(event.question),
            options=[dict(option) for option in event.options if isinstance(option, dict)],
            allow_free_text=bool(event.allow_free_text),
            free_text_prompt=str(event.free_text_prompt or ""),
        )

    @classmethod
    def from_dict(cls, value: Any) -> PendingAskUserQuestion | None:
        if not isinstance(value, dict):
            return None
        tool_use_id = value.get("toolUseId") or value.get("tool_use_id")
        question = value.get("question")
        options = value.get("options")
        if not isinstance(tool_use_id, str) or not tool_use_id:
            return None
        if not isinstance(question, str) or not isinstance(options, list):
            return None
        raw_answer = value.get("answer")
        answer = None
        if isinstance(raw_answer, dict):
            answer = {
                "selected_id": _string_answer_value(raw_answer.get("selected_id")),
                "selected_label": _string_answer_value(raw_answer.get("selected_label")),
                "free_text": _string_answer_value(raw_answer.get("free_text")),
            }
        return cls(
            tool_use_id=tool_use_id,
            question=question,
            options=[dict(option) for option in options if isinstance(option, dict)],
            allow_free_text=bool(value.get("allowFreeText", value.get("allow_free_text", True))),
            free_text_prompt=str(value.get("freeTextPrompt") or value.get("free_text_prompt") or ""),
            answer=answer,
        )

    def with_answer(self, answer: dict[str, str]) -> PendingAskUserQuestion:
        return replace(
            self,
            answer={
                "selected_id": _string_answer_value(answer.get("selected_id")),
                "selected_label": _string_answer_value(answer.get("selected_label")),
                "free_text": _string_answer_value(answer.get("free_text")),
            },
        )

    def to_dict(self) -> dict[str, Any]:
        value: dict[str, Any] = {
            "kind": _ASK_USER_QUESTION_KIND,
            "toolUseId": self.tool_use_id,
            "question": self.question,
            "options": [dict(option) for option in self.options],
            "allowFreeText": self.allow_free_text,
            "freeTextPrompt": self.free_text_prompt,
        }
        if self.answer is not None:
            value["answer"] = dict(self.answer)
        return value


def _string_answer_value(value: Any) -> str:
    return value if isinstance(value, str) else ""


def _user_input_received_data(
    user_input: PipelineUserInput,
    *,
    ui_mode: str | None,
    selected_index: int | None,
    waiting_options: list[Any],
) -> dict[str, Any]:
    data: dict[str, Any] = {"user_input_length": len(user_input.display_text)}
    if user_input.has_images:
        data["has_images"] = True
    if ui_mode == "deployment_confirmation":
        data.update(
            {
                "kind": "deployment_confirmation",
                "selected_value": user_input.display_text,
            }
        )
        confirmation = parse_deployment_confirmation(user_input.display_text)
        if confirmation is not None:
            data["action"] = confirmation.action
            data["parameter_overrides"] = dict(confirmation.parameter_overrides)
            data["structured"] = True
        else:
            data["structured"] = False
        return data
    if ui_mode != "candidate_selection":
        return data
    data.update(
        {
            "kind": "candidate_selection",
            "selected_value": user_input.display_text,
        }
    )
    if selected_index is not None:
        data["selected_index"] = selected_index
        if 0 <= selected_index < len(waiting_options):
            selected_option = waiting_options[selected_index]
            if isinstance(selected_option, dict):
                data["selected_option"] = dict(selected_option)
    return data


def _deployment_confirmation_required_data(conclusion: dict[str, Any]) -> dict[str, Any]:
    """Build the public Step 2 confirmation payload without duplicating the template body."""

    result = conclusion.get("selected_candidate_result")
    result = result if isinstance(result, dict) else {}
    template = result.get("template")
    template = template if isinstance(template, dict) else {}
    cost = result.get("cost")
    cost = cost if isinstance(cost, dict) else {}
    return {
        "kind": "deployment_confirmation",
        "solution_summary": str(result.get("solution_summary") or ""),
        "template_url": str(conclusion.get("template_url") or template.get("file_path") or ""),
        "cost": deepcopy(cost),
        "effective_deployment_parameters": deepcopy(conclusion.get("effective_deployment_parameters") or {}),
        "parameter_overrides": deepcopy(conclusion.get("parameter_overrides") or {}),
        "preview_ready_for_create": conclusion.get("preview_ready_for_create") is True,
    }


def _normalize_deployment_confirmation_choice(
    user_input: PipelineUserInput,
    waiting_options: list[Any],
) -> PipelineUserInput:
    """Turn an ask-style numeric choice into the dedicated structured action payload."""

    if user_input.has_images:
        return user_input
    choice = user_input.display_text.strip()
    if not choice.isdecimal():
        return user_input
    index = int(choice) - 1
    if index < 0 or index >= len(waiting_options):
        return user_input
    option = waiting_options[index]
    action = option.get("action") if isinstance(option, dict) else None
    if not isinstance(action, str) or parse_deployment_confirmation({"action": action}) is None:
        return user_input
    structured_input = encode_deployment_confirmation(action)
    return replace(user_input, content=structured_input, display_text=structured_input)


def _pipeline_pause_input_received_data(user_input: PipelineUserInput) -> dict[str, Any]:
    data: dict[str, Any] = {
        "kind": _PIPELINE_PAUSE_CONFIRMATION_KIND,
        "user_input_length": len(user_input.display_text),
    }
    if user_input.has_images:
        data["has_images"] = True
    return data


def _serialize_pipeline_input_content(content: PipelineInputContent) -> str | list[dict[str, Any]]:
    dumped = Message(role="user", content=content).to_dict()["content"]
    return cast(str | list[dict[str, Any]], dumped)


def _deserialize_pipeline_input_content(value: Any) -> PipelineInputContent | None:
    if isinstance(value, str):
        return value
    if not isinstance(value, list):
        return None
    try:
        content = Message(role="user", content=value).content
    except Exception:
        return None
    return content if isinstance(content, list) else None


def _serialize_pipeline_messages(messages: list[Message]) -> list[dict[str, Any]]:
    return [message.to_dict() for message in messages]


def _deserialize_pipeline_messages(value: Any) -> list[Message] | None:
    if not isinstance(value, list):
        return None
    messages: list[Message] = []
    try:
        for item in value:
            if not isinstance(item, dict):
                return None
            messages.append(Message.from_dict(item))
    except Exception:
        return None
    return messages


def _deserialize_precompleted_tools(value: Any) -> dict[str, dict[str, Any]] | None:
    if not isinstance(value, dict):
        return None
    tools: dict[str, dict[str, Any]] = {}
    for name, payload in value.items():
        if isinstance(name, str) and isinstance(payload, dict):
            tools[name] = dict(payload)
    return tools


def _serialize_ask_user_question_resume_state(
    *,
    user_message: PipelineInputContent,
    resume_messages: list[Message] | None,
    precompleted_tools: dict[str, dict[str, Any]] | None,
) -> dict[str, Any]:
    state: dict[str, Any] = {"user_message": _serialize_pipeline_input_content(user_message)}
    if resume_messages is not None:
        state["resume_messages"] = _serialize_pipeline_messages(resume_messages)
    if precompleted_tools is not None:
        state["precompleted_tools"] = precompleted_tools
    return state


def _deserialize_ask_user_question_resume_state(value: Any) -> dict[str, Any] | None:
    if not isinstance(value, dict):
        return None
    user_message = _deserialize_pipeline_input_content(value.get("user_message"))
    if user_message is None:
        return None
    return {
        "user_message": user_message,
        "resume_messages": _deserialize_pipeline_messages(value.get("resume_messages")),
        "precompleted_tools": _deserialize_precompleted_tools(value.get("precompleted_tools")),
    }


def _normalize_failed_sub_pipeline_completed_event(event: PipelineEvent) -> None:
    if event.type != PipelineEventType.SUB_PIPELINE_COMPLETED or not event.data.get("failed", False):
        return

    error = event.data.get("error")
    if error is not None:
        event.data["error"] = str(error)
    if "error_summary" in event.data:
        event.data["error_summary"] = str(event.data["error_summary"])
    else:
        event.data["error_summary"] = event.data.get("error") or "Unknown error"

    if "error_details" not in event.data:
        failure = public_error(
            message=event.data["error_summary"],
            error_type="SubPipelineFailed",
        )
        event.data["error"] = failure.summary
        event.data["error_summary"] = failure.summary
        event.data["error_details"] = failure.details


def _dict_value(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def _optional_int_value(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return None
    return None


def _candidate_index_from_pending_input(pending_input: dict[str, Any] | None) -> int | None:
    if not pending_input:
        return None
    candidate = _dict_value(pending_input.get("candidate"))
    return _optional_int_value(candidate.get("index"))


def _pending_ask_tool_use_id(pending_input: dict[str, Any] | None, resume_messages: list[Message]) -> str | None:
    if pending_input:
        tool_use_id = pending_input.get("toolUseId") or pending_input.get("tool_use_id")
        if isinstance(tool_use_id, str) and tool_use_id:
            return tool_use_id
    return _latest_ask_user_question_tool_use_id(resume_messages)


def _latest_ask_user_question_tool_use_id(messages: list[Message]) -> str | None:
    for message in reversed(messages):
        content = message.content
        if not isinstance(content, list):
            continue
        for block in reversed(content):
            name = getattr(block, "name", None)
            block_id = getattr(block, "id", None)
            if isinstance(block, dict):
                name = block.get("name")
                block_id = block.get("id")
            if name == "ask_user_question" and isinstance(block_id, str) and block_id:
                return block_id
    return None


def _without_tool_result(messages: list[Message], tool_use_id: str) -> list[Message]:
    """Remove a stale/synthetic result before supplying the real resumed answer."""
    filtered: list[Message] = []
    for message in messages:
        if message.role != "user" or isinstance(message.content, str):
            filtered.append(message)
            continue
        content = [
            block
            for block in message.content
            if not isinstance(block, ToolResultBlock) or block.tool_use_id != tool_use_id
        ]
        if content:
            filtered.append(message.model_copy(update={"content": content}))
    return filtered


def _initial_prompt_text(initial_prompt: str | list[ContentBlock]) -> str:
    if isinstance(initial_prompt, str):
        return initial_prompt
    parts: list[str] = []
    for block in initial_prompt:
        text = getattr(block, "text", None)
        if isinstance(text, str):
            parts.append(text)
            continue
        content = getattr(block, "content", None)
        if isinstance(content, str):
            parts.append(content)
            continue
        thinking = getattr(block, "thinking", None)
        if isinstance(thinking, str):
            parts.append(thinking)
    return "\n".join(parts)


@dataclass
class CandidateSentinel:
    """Signals that a candidate task has finished."""

    candidate_index: int


def _unwrap_sub_pipeline_stream_event(event: Any) -> Any:
    while isinstance(event, SubPipelineStreamEvent):
        event = event.inner
    return event


def _is_first_output_delta(event: Any) -> bool:
    inner = _unwrap_sub_pipeline_stream_event(event)
    return isinstance(inner, (TextDeltaEvent, ThinkingDeltaEvent)) and bool(inner.text)


def _parallel_sub_pipeline_event_priority(event: Any) -> int:
    if isinstance(event, (PipelineStatePersistenceError, SessionBackupBlocked)):
        return 0
    inner = _unwrap_sub_pipeline_stream_event(event)
    if isinstance(inner, (PermissionRequestEvent, AskUserQuestionEvent, CloudResourceSelectionEvent)):
        return 0
    return 1


@dataclass
class RestartInfo:
    """P-I14: structured per-candidate restart info, replacing dict[str, Any].

    Used by _schedule_candidate_restart / _execute_parallel_sub_pipeline /
    run_candidate to convey rollback state without dict-key typos.
    """

    start_from_step: str | None
    preserved_conclusions: dict[str, Any]
    preserved_step_conclusions: dict[str, Any] = field(default_factory=dict)
    rollback_context: str | None = None
    rollback_input: PipelineInputContent | None = None


@dataclass(frozen=True)
class CanceledModelResumeSeed:
    attempt_id: str
    transcript_id: str
    step_id: str
    transcript: FirstModelRequestTranscript

    def matches(self, execution: dict[str, Any], step_id: str) -> bool:
        return (
            execution.get("kind") == "step"
            and execution.get("active_attempt_id") == self.attempt_id
            and execution.get("transcript_id") == self.transcript_id
            and execution.get("step_id") == self.step_id == step_id
        )


@dataclass
class PromptContext:
    """Resolved AgentLoop context that would be used by the next model call."""

    scope: str
    step_id: str
    system_prompt: str
    messages: list[Message]
    agent_loop_session_id: str
    initial_prompt: str = ""
    candidate_index: int | None = None
    candidate_name: str = ""
    sub_pipeline_id: str = ""


def _rollback_context_for_interrupt_verdict(verdict: InterruptVerdict) -> str:
    rollback_context = (verdict.rollback_context or "").strip()
    if rollback_context:
        return rollback_context
    reason = (verdict.reason or "").strip()
    return _("User feedback: {}").format(reason) if reason else ""


class PipelineRunner:
    """Generic pipeline orchestrator driven by pipeline.yaml configuration."""

    def __init__(
        self,
        pipeline_dir: Path,
        provider_manager: Any,
        base_tool_registry: Any,
        session_storage: Any,
        session_id: str,
        cwd: str | None = None,
        permission_context_getter: Callable[[], Any] | None = None,
        memory_content_getter: Callable[[], str] | None = None,
        auto_trigger_skills: list[Any] | None = None,
        resume_from_sidecar: bool = False,
        surface: str = "repl",
        backup_service: Any | None = None,
        prerequisite_resolution: dict[str, Any] | None = None,
        mcp_manager: Any | None = None,
        mcp_config_warnings: list[Any] | None = None,
        aliyun_delegated_executor_factory: Callable[[str], Any] | None = None,
    ) -> None:
        self._session_storage = session_storage
        self._session_id = session_id
        self._cwd = cwd or os.getcwd()
        self._prompt_time = SessionPromptTime(session_storage, self._cwd, session_id)
        self._backup_service = backup_service or self._default_backup_service(session_storage)
        self._permission_context_getter = permission_context_getter
        self._memory_content_getter = memory_content_getter
        self._auto_trigger_skills = auto_trigger_skills or []
        self._surface = surface
        self._mcp_manager = mcp_manager
        self._mcp_config_warnings = mcp_config_warnings if mcp_config_warnings is not None else []
        self._mcp_status_event_signature: str | None = None
        self._mcp_status_revision: int | None = None
        self._aliyun_delegated_executor_factory = aliyun_delegated_executor_factory

        self._pipeline_dir = pipeline_dir

        # Sidecar lives at <projects>/<cwd>/<session_id>/pipeline/ — nested
        # under the session directory (main's directory-format session layout)
        # rather than the legacy sibling <session_id>.pipeline/ that pre-dated
        # the directory format. SessionStorage.session_dir is the canonical
        # accessor for <projects>/<cwd>/<session_id>/.
        v2_session_dir = _storage_method(session_storage, "v2_session_dir")
        session_dir = _storage_method(session_storage, "session_dir")
        raw_session_dir = None
        ensure_v2_session_dir = _storage_method(session_storage, "ensure_v2_session_dir_for_new_session")
        if callable(ensure_v2_session_dir):
            raw_session_dir = ensure_v2_session_dir(self._cwd, session_id)
        if raw_session_dir is None:
            if callable(v2_session_dir):
                raw_session_dir = v2_session_dir(self._cwd, session_id)
                if raw_session_dir is None and callable(session_dir):
                    raw_session_dir = self._writable_pipeline_sidecar_session_dir(session_dir(self._cwd, session_id))
            elif callable(session_dir):
                raw_session_dir = session_dir(self._cwd, session_id)
        self._session_root = Path(raw_session_dir) if isinstance(raw_session_dir, (str, Path)) else None
        self.session = (
            PipelineSession(Path(raw_session_dir) / "pipeline", session_root=Path(raw_session_dir))
            if isinstance(raw_session_dir, (str, Path))
            else None
        )

        resolved_prerequisites = prerequisite_resolution
        if resolved_prerequisites is None and resume_from_sidecar and self.session is not None:
            resolved_prerequisites = self.session.peek_prerequisites_sync()
        self._prerequisite_resolution = dict(resolved_prerequisites) if isinstance(resolved_prerequisites, dict) else {}
        feature_flag_overrides = self._feature_flag_overrides_from_prerequisites(self._prerequisite_resolution)
        self._tool_context_env_overrides = self._env_overrides_from_prerequisites(self._prerequisite_resolution)
        self._loaded: LoadedPipeline = load_pipeline_dir(
            pipeline_dir,
            feature_flag_overrides=feature_flag_overrides,
            prerequisite_resolution=self._prerequisite_resolution,
        )
        self._pipeline_identity = self._build_pipeline_identity(pipeline_dir)
        self._observability = PipelineObservability(
            pipeline_name=self._loaded.name,
            session_id=session_id,
            cwd=self._cwd,
        )
        self._telemetry_correlation: dict[str, str] = {}
        self.context = PipelineContext(self._loaded.context_dependencies)
        self.state_machine = StateMachine(self._loaded.steps, self._loaded.max_rollbacks)
        self._sidecar_status: str | None = None
        self._sidecar_restore_result: RestoreResult | None = None
        self._canceled_model_resume_seed: CanceledModelResumeSeed | None = None
        self._current_step_user_input: str | None = None
        self._restored_current_step_user_input: PipelineUserInput | None = None
        self._restored_current_step_resume_messages: list[Message] | None = None
        self._restored_current_step_precompleted_tools: dict[str, dict[str, Any]] | None = None
        self._last_applied_interrupt_verdict: InterruptVerdict | None = None
        self._waiting_input_started_at: dict[str, float] = {}
        self._waiting_input_options_by_step: dict[str, list[Any]] = {}
        self._resumed_candidate_selection: dict[str, Any] | None = None
        self._step_attempts: dict[str, int] = {}

        # Single shared pause event for all AgentLoops spawned by this pipeline.
        # Initially set (= not paused). REPL clears/sets it around interrupt prompt.
        self._agent_pause_event = asyncio.Event()
        self._agent_pause_event.set()

        self._attempts: dict[str, Any] = {"next_attempt_number": 1, "items": {}}
        self._execution: dict[str, Any] = {}
        self._transcript_storage = None
        if self.session is not None:
            from iac_code.pipeline.engine.transcript_storage import PipelineTranscriptStorage

            self._transcript_storage = PipelineTranscriptStorage(self.session.session_dir)
            self._seed_attempt_counter_from_sidecar()

        self._step_executor = StepExecutor(
            provider_manager=provider_manager,
            base_tool_registry=base_tool_registry,
            pipeline=self._loaded,
            pipeline_dir=pipeline_dir,
            session_storage=self._transcript_storage or session_storage,
            root_session_storage=session_storage,
            cwd=self._cwd,
            pause_event=self._agent_pause_event,
            permission_context_getter=self._permission_context_getter,
            memory_content_getter=self._memory_content_getter,
            auto_trigger_skills=self._auto_trigger_skills,
            surface=self._surface,
            tool_context_env_overrides=self._tool_context_env_overrides,
            aliyun_delegated_executor_factory=self._aliyun_delegated_executor_factory,
            prompt_time=self._prompt_time,
        )
        self._apply_telemetry_correlation(self._step_executor)

        if resume_from_sidecar and self.session and self.session.exists():
            self.restore_from_sidecar_sync()

        self._interrupt_controller = InterruptController(provider_manager, self._get_state_for_judge, pipeline_dir)
        # Maps candidate_index → state dict for currently-running candidates.
        # Entry is added in run_candidate's body and removed in its finally,
        # so absence means the candidate has either not started yet or has
        # completed/cancelled. Read by judge supplement injection and by
        # apply_hard_interrupt's candidate-scope escalation logic.
        self._active_candidates: dict[int, Any] = {}
        self._pending_candidate_restarts: dict[int, RestartInfo] = {}
        self._rollback_context: str | None = None
        self._rollback_input: PipelineInputContent | None = None
        self._current_step_user_input_content: PipelineInputContent | None = None
        self._current_step_resume_messages: list[Message] | None = None
        self._current_step_precompleted_tools: dict[str, dict[str, Any]] | None = None
        self._restored_supplement: dict[str, Any] | None = None
        # Total candidate count for the currently-executing parallel sub-pipeline
        # step. 0 when no parallel step is in flight. Used by apply_hard_interrupt
        # to detect scope="all" with partial completion and escalate to parent
        # rollback (otherwise completed candidates would silently keep stale
        # conclusions while running ones get restarted with new context).
        self._parallel_candidates_total: int = 0
        # Live list of SubPipelineExecutors for the currently-running parallel
        # step. None when no parallel step is in flight. Used by
        # iter_active_agent_loops to surface per-candidate AgentLoops to the
        # /status aggregator (problem 6).
        self._current_sub_executor_list: list[SubPipelineExecutor] | None = None

    @staticmethod
    def _default_backup_service(session_storage: Any) -> SessionBackupService:
        if callable(getattr(session_storage, "session_dir", None)):
            return SessionBackupService(session_storage=session_storage)
        return SessionBackupService()

    @property
    def pipeline_name(self) -> str:
        return self._loaded.name

    @property
    def allow_user_escapes(self) -> AllowUserEscapes:
        """Pipeline-level toggles for $/!/slash user escapes (problem 5)."""
        return self._loaded.allow_user_escapes

    @property
    def on_complete_policy(self) -> OnCompletePolicy | None:
        return self._loaded.on_complete

    @property
    def emit_stack_events(self) -> bool:
        return self._loaded.emit_stack_events

    def feature_enabled(self, name: str) -> bool:
        """Return an opt-in pipeline feature without coupling integrations to pipeline names."""

        return self._loaded.feature_flags.get(name, False) is True

    @property
    def sidecar_status(self) -> str | None:
        return self._sidecar_status

    @property
    def sidecar_restore_result(self) -> RestoreResult | None:
        return self._sidecar_restore_result

    @property
    def last_applied_interrupt_verdict(self) -> InterruptVerdict | None:
        return self._last_applied_interrupt_verdict

    def set_telemetry_correlation(
        self,
        *,
        task_id: str | None = None,
        context_id: str | None = None,
        pipeline_run_id: str | None = None,
    ) -> None:
        self._telemetry_correlation = {
            key: value
            for key, value in {
                "task_id": task_id,
                "context_id": context_id,
                "pipeline_run_id": pipeline_run_id,
            }.items()
            if value
        }
        self._observability.set_correlation(
            task_id=task_id,
            context_id=context_id,
            pipeline_run_id=pipeline_run_id,
        )
        self._apply_telemetry_correlation(self._step_executor)

    def _apply_telemetry_correlation(self, executor: Any) -> None:
        setter = getattr(executor, "set_telemetry_correlation", None)
        if callable(setter):
            setter(**self._telemetry_correlation)

    @property
    def display_transcript_path(self) -> Path | None:
        if self.session is None:
            return None
        return self.session.session_dir / DISPLAY_TRANSCRIPT_FILENAME

    def cleanup_ledger(self) -> CleanupLedger | None:
        session = getattr(self, "session", None)
        if session is None:
            return None
        session_dir = getattr(session, "session_dir", None)
        if not isinstance(session_dir, (str, Path)):
            return None
        return CleanupLedger(
            Path(session_dir) / "cleanup.yaml",
            session_root=getattr(self, "_session_root", None),
        )

    def _handle_resource_observed(
        self,
        step: StepSpec,
        event: ResourceObservedEvent,
        *,
        attempt_id: str | None,
    ) -> list[PipelineEvent]:
        hook = getattr(step, "on_resource_observed", None)
        ledger = self.cleanup_ledger()
        if ledger is None or not callable(hook):
            return []
        try:
            result = hook(
                self.context,
                event,
                ledger=ledger,
                step_id=step.step_id,
                attempt_id=attempt_id,
            )
        except Exception:
            logger.warning("Pipeline resource-observed hook failed: step_id=%s", step.step_id, exc_info=True)
            return []
        events: list[PipelineEvent] = []
        for observed in self._observed_resources_from_hook_result(result):
            try:
                status = ledger.record_observed(observed)
            except Exception as exc:
                logger.warning(
                    "Failed to persist observed cleanup resource: step_id=%s resource_id=%s error=%s",
                    step.step_id,
                    observed.resource_id,
                    exc,
                    exc_info=True,
                )
                raise PipelineStatePersistenceError(
                    "pipeline state persistence failed during record_observed_cleanup_resource",
                    step_id=step.step_id,
                ) from exc
            if status.unavailable:
                events.append(
                    self._cleanup_tracking_unavailable_event(
                        step_id=step.step_id,
                        operation="record_observed",
                        ledger=ledger,
                        status=status,
                        resource_id=observed.resource_id,
                    )
                )
        return events

    def _mark_rollback_cleanup_required(
        self,
        step: StepSpec,
        to_step: str,
        reason: str,
        *,
        from_attempt_id: str | None,
    ) -> list[PipelineEvent]:
        hook = getattr(step, "on_rollback_cleanup_required", None)
        ledger = self.cleanup_ledger()
        if ledger is None or not callable(hook):
            return []
        try:
            result = hook(
                self.context,
                ledger=ledger,
                from_step=step.step_id,
                from_attempt_id=from_attempt_id,
                to_step=to_step,
                reason=reason,
            )
        except Exception:
            logger.warning("Pipeline rollback cleanup hook failed: step_id=%s", step.step_id, exc_info=True)
            return []
        resources = self._cleanup_resources_from_hook_result(result)
        if resources:
            try:
                status = ledger.mark_cleanup_required(resources, source_step_id=step.step_id, reason=reason)
            except Exception as exc:
                logger.warning(
                    "Failed to persist rollback cleanup resources: step_id=%s target_step_id=%s error=%s",
                    step.step_id,
                    to_step,
                    exc,
                    exc_info=True,
                )
                raise PipelineStatePersistenceError(
                    "pipeline state persistence failed during mark_rollback_cleanup_required",
                    step_id=step.step_id,
                ) from exc
            if status.unavailable:
                return [
                    self._cleanup_tracking_unavailable_event(
                        step_id=step.step_id,
                        operation="mark_cleanup_required",
                        ledger=ledger,
                        status=status,
                        resource_count=len(resources),
                    )
                ]
        return []

    def _cleanup_tracking_unavailable_event(
        self,
        *,
        step_id: str,
        operation: str,
        ledger: CleanupLedger,
        status: CleanupLedgerWriteStatus,
        resource_id: str | None = None,
        resource_count: int | None = None,
    ) -> PipelineEvent:
        data: dict[str, Any] = {
            "reason": "cleanup_tracking_unavailable",
            "operation": operation,
        }
        if resource_id:
            data["resource_id"] = resource_id
        if resource_count is not None:
            data["resource_count"] = resource_count
        logger.warning(
            "Pipeline cleanup tracking unavailable: step_id=%s operation=%s ledger_path=%s error=%s",
            _strict_log_value(step_id),
            _strict_log_value(operation),
            _strict_log_value(ledger.path),
            _strict_log_value(status.load_error),
        )
        return PipelineEvent(
            type=PipelineEventType.PIPELINE_WARNING,
            step_id=step_id,
            timestamp=time.time(),
            data=data,
        )

    @staticmethod
    def _observed_resources_from_hook_result(result: object) -> list[ObservedResource]:
        if isinstance(result, ObservedResource):
            return [result]
        if isinstance(result, list):
            return [item for item in result if isinstance(item, ObservedResource)]
        return []

    @staticmethod
    def _cleanup_resources_from_hook_result(result: object) -> list[CleanupResource]:
        if isinstance(result, CleanupResource):
            return [result]
        if isinstance(result, list):
            return [item for item in result if isinstance(item, CleanupResource)]
        return []

    @staticmethod
    def _feature_flag_overrides_from_prerequisites(
        prerequisite_resolution: dict[str, Any],
    ) -> dict[str, bool] | None:
        feature_flags = prerequisite_resolution.get("feature_flags")
        if not isinstance(feature_flags, dict):
            return None
        overrides = {
            name: enabled
            for name, enabled in feature_flags.items()
            if isinstance(name, str) and isinstance(enabled, bool)
        }
        return overrides or None

    @staticmethod
    def _env_overrides_from_prerequisites(prerequisite_resolution: dict[str, Any]) -> dict[str, str]:
        raw_overrides = prerequisite_resolution.get("env_overrides")
        if not isinstance(raw_overrides, dict):
            return {}
        return {str(key): str(value) for key, value in raw_overrides.items() if value is not None}

    def _sidecar_prerequisites_metadata(self) -> dict[str, Any]:
        raw_resolution = getattr(self, "_prerequisite_resolution", {})
        return dict(raw_resolution) if isinstance(raw_resolution, dict) else {}

    def _build_pipeline_identity(self, pipeline_dir: Path) -> PipelineIdentity:
        yaml_path = pipeline_dir / "pipeline.yaml"
        digest = hashlib.sha256(yaml_path.read_bytes()).hexdigest()
        return PipelineIdentity(
            pipeline_name=self._loaded.name,
            step_ids=[step.step_id for step in self._loaded.steps],
            sub_pipeline_step_ids={
                name: [step.step_id for step in sub_pipeline.steps]
                for name, sub_pipeline in sorted(self._loaded.sub_pipelines.items())
            },
            pipeline_fingerprint=digest,
        )

    @staticmethod
    def _existing_pipeline_sidecar_session_dir(raw_session_dir: str | Path) -> Path | None:
        session_dir = PipelineRunner._writable_pipeline_sidecar_session_dir(raw_session_dir)
        if session_dir is None:
            return None
        pipeline_dir = session_dir / "pipeline"
        if not _is_directory_entry(pipeline_dir):
            return None
        for name in ("meta.yaml", "context.yaml", "events.jsonl"):
            if _is_regular_file_entry(pipeline_dir / name):
                return session_dir
        return None

    @staticmethod
    def _writable_pipeline_sidecar_session_dir(raw_session_dir: str | Path) -> Path | None:
        session_dir = Path(raw_session_dir)
        if not _entry_exists_no_follow(session_dir):
            return session_dir
        if not _is_directory_entry(session_dir):
            return None
        if _entry_exists_no_follow(session_dir / SESSION_JSONL_FILENAME) or _entry_exists_no_follow(
            session_dir / SESSION_METADATA_FILENAME
        ):
            return None
        try:
            children = list(session_dir.iterdir())
        except OSError:
            return None
        if not all(_is_safe_sidecar_root_child(child) for child in children):
            return None
        return session_dir

    def should_switch_to_normal(self, completed_event_data: dict) -> bool:
        policy = self.on_complete_policy
        if policy is None or policy.action != "switch_to_normal":
            return False
        outcome = terminal_outcome_from_completed_event(completed_event_data)
        return outcome in policy.apply_on

    def build_normal_handoff_summary(self, completed_event_data: dict) -> str:
        policy = self.on_complete_policy
        include_fields = policy.handoff_context.include if policy is not None else []
        outcome = terminal_outcome_from_completed_event(completed_event_data)
        return build_handoff_summary(
            pipeline_name=self.pipeline_name,
            outcome=outcome,
            context_snapshot=self.context.snapshot(),
            include_fields=include_fields,
        )

    def mark_normal_handoff(self, status: str, failed_reason: str | None = None) -> None:
        """Record terminal pipeline-to-normal handoff metadata without deleting the sidecar."""
        if not self.session:
            self._sidecar_status = "completed"
            return

        session = self.session
        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()
        current_step = self._terminal_current_step_id()
        normal_handoff = {
            "status": status,
            "switched_to_normal": status in {"succeeded", "failed"},
            "root_session_id": self._session_id,
            "summary_message_appended": status == "succeeded",
            "failed_reason": failed_reason,
        }
        metadata_kwargs: dict[str, Any] = {
            "attempts": dict(self._attempts),
            "normal_handoff": normal_handoff,
            "prerequisites": self._sidecar_prerequisites_metadata(),
        }
        if self._execution:
            metadata_kwargs["execution"] = dict(self._execution)

        def save() -> None:
            session.save_completed_sync(
                current_step,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                reason="normal handoff",
                **metadata_kwargs,
            )

        self._try_save_sidecar_sync("completed", "save_normal_handoff", save)

    def _terminal_current_step_id(self) -> str:
        try:
            if not self.state_machine.is_complete:
                return self.state_machine.current_step.step_id
            order = getattr(self.state_machine, "_order", [])
            return str(order[-1]) if order else ""
        except (AttributeError, IndexError):
            return ""

    def restore_from_sidecar_sync(self) -> RestoreResult:
        if not self.session:
            result = RestoreResult(ok=False, reason="missing_session")
            self._sidecar_restore_result = result
            return result
        result = self.session.restore_sync(self._pipeline_identity)
        self._sidecar_restore_result = result
        self._sidecar_status = result.status
        if not result.ok:
            if self._is_real_sidecar_restore_failure(result):
                failure = public_error(
                    message=result.reason or "restore failed",
                    error_type="RestoreFailed",
                )
                self._observability.sidecar_failed(
                    operation="restore",
                    status=result.status,
                    reason=result.reason,
                    error_type=failure.details["type"],
                    error_summary=failure.summary,
                    error_id=failure.error_id,
                )
            return result
        return self._apply_restored_checkpoint(result)

    def restore_canceled_checkpoint_sync(self) -> RestoreResult:
        """Restore progress for a successor after its external fence is claimed."""
        if not self.session:
            return RestoreResult(ok=False, reason="missing_session")
        result = self.session.restore_canceled_checkpoint_sync(self._pipeline_identity)
        if not result.ok or result.status != "canceled":
            return result
        self._sidecar_restore_result = result
        self._sidecar_status = result.status
        return self._apply_restored_checkpoint(result)

    def canceled_checkpoint_safety(self) -> CanceledCheckpointSafety:
        """Classify whether cancellation happened at a proven step boundary."""
        active_attempt_id = self._execution.get("active_attempt_id")
        if isinstance(active_attempt_id, str) and active_attempt_id:
            return CanceledCheckpointSafety(safe=False, reason="active_attempt_outcome_unverified")
        return CanceledCheckpointSafety(safe=True, reason="step_boundary")

    def canceled_model_checkpoint_safety(self, intent: Any, proof: Any) -> CanceledCheckpointSafety:
        """Admit a released first model operation or its drained, tool-free Wiki preparation."""
        from iac_code.a2a.pipeline_continuation import PipelineModelReleaseProof
        from iac_code.providers.manager import ProviderManager

        self._canceled_model_resume_seed = None
        unsafe = CanceledCheckpointSafety(safe=False, reason="active_attempt_outcome_unverified")
        try:
            PipelineModelReleaseProof.from_dict(proof)
        except (ValueError, TypeError):
            return unsafe
        boundary = proof.get("modelBoundary")
        active_id = self._execution.get("active_attempt_id")
        items = self._attempts.get("items")
        if not isinstance(active_id, str) or not isinstance(items, dict):
            return unsafe
        if any(not isinstance(item, dict) or item.get("scope") != "parent" for item in items.values()):
            return unsafe
        attempt = items.get(active_id)
        if not isinstance(attempt, dict) or self._execution.get("kind") != "step" or attempt.get("scope") != "parent":
            return unsafe
        evidence = attempt.get("model_only_interruption")
        if not isinstance(evidence, dict) or not isinstance(boundary, dict) or self._transcript_storage is None:
            return unsafe
        released_model = evidence.get("kind") == "first_model_request" and ProviderManager.model_only_adapter_identity(
            evidence.get("adapter")
        )
        unstarted_model = (
            evidence.get("kind") == "pre_model_preparation"
            and evidence.get("preparation") == "upstream_keywords"
            and "adapter" not in evidence
        )
        step = self.state_machine.current_step
        generation = proof.get("backupGeneration")
        commit_id = proof.get("backupCommitId")
        if (
            boundary.get("contextId") != intent.context_id
            or boundary.get("taskId") != intent.predecessor_task_id
            or boundary.get("externalOperations") != []
            or boundary.get("backupStatus") not in ("staged_committed", "shared_committed")
            or isinstance(generation, bool)
            or not isinstance(generation, int)
            or generation <= 0
            or not isinstance(commit_id, str)
            or not commit_id
            or proof.get("executionId") != intent.cancellation_execution_id
            or proof.get("revision") != intent.cancellation_revision
            or generation != intent.cancellation_backup_generation
            or commit_id != intent.cancellation_backup_commit_id
            or evidence.get("contextId") != intent.context_id
            or evidence.get("taskId") != intent.predecessor_task_id
            or evidence.get("executionId") != intent.cancellation_execution_id
            or evidence.get("attemptId") != active_id
            or not (released_model or unstarted_model)
            or attempt.get("status") != "failed"
            or attempt.get("step_id") != step.step_id
            or evidence.get("stepId") != step.step_id
            or self._execution.get("step_id") != step.step_id
            or step.step_type != "normal"
            or step.on_enter is not None
            or step.on_exit is not None
            or evidence.get("transcriptId") != attempt.get("transcript_id")
            or evidence.get("transcriptId") != self._execution.get("transcript_id")
        ):
            return unsafe
        transcript = self._transcript_storage.first_model_request_snapshot(self._cwd, evidence["transcriptId"])
        if transcript is None or transcript.sha256 != evidence.get("transcriptSha256"):
            return unsafe
        try:
            marker = self._backup_service.read_local_state(self._cwd, self._session_id)
        except Exception:
            return unsafe
        if (
            marker is None
            or marker.status != "succeeded"
            or marker.generation != generation
            or marker.commit_id != commit_id
        ):
            return unsafe
        self._canceled_model_resume_seed = CanceledModelResumeSeed(
            attempt_id=active_id,
            transcript_id=evidence["transcriptId"],
            step_id=step.step_id,
            transcript=transcript,
        )
        return CanceledCheckpointSafety(
            safe=True,
            reason="released_pre_model_preparation" if unstarted_model else "released_first_model_request",
        )

    def _model_resume_seed(self, *, consume: bool = False) -> CanceledModelResumeSeed | None:
        seed = getattr(self, "_canceled_model_resume_seed", None)
        if seed is None:
            return None
        if not seed.matches(self._execution, self.state_machine.current_step.step_id):
            self._canceled_model_resume_seed = None
            raise ValueError("Canceled model resume checkpoint changed")
        if consume:
            self._canceled_model_resume_seed = None
        return seed

    def _apply_restored_checkpoint(self, result: RestoreResult) -> RestoreResult:
        self._canceled_model_resume_seed = None
        assert result.state_machine_snapshot is not None
        assert result.context_snapshot is not None
        self.state_machine = StateMachine.from_snapshot(
            result.state_machine_snapshot,
            self._loaded.steps,
            max_rollbacks=self._loaded.max_rollbacks,
        )
        self._step_attempts = self._step_attempts_from_snapshot(result.state_machine_snapshot)
        self._restore_current_step_user_input_from_snapshot(result.state_machine_snapshot)
        self.context = PipelineContext.from_snapshot(result.context_snapshot, self._loaded.context_dependencies)
        if result.execution is not None:
            self._execution = dict(result.execution)
        if result.attempts is not None:
            self._attempts = dict(result.attempts)
            self._attempts.setdefault("next_attempt_number", 1)
            self._attempts.setdefault("items", {})
            self._seed_attempt_counter_from_sidecar()
        self._observability.pipeline_resumed(status=result.status, current_step=result.current_step)
        return result

    def pending_input_kind(self) -> str | None:
        kind = self._execution.get(_PENDING_INPUT_KIND_KEY) if isinstance(self._execution, dict) else None
        return kind if isinstance(kind, str) else None

    def pending_ask_user_question(self) -> dict[str, Any] | None:
        pending = PendingAskUserQuestion.from_dict(self._execution.get(_PENDING_ASK_USER_QUESTION_INPUT_KEY))
        return pending.to_dict() if pending is not None else None

    def pending_deployment_confirmation(self) -> dict[str, Any] | None:
        """Return the durable confirmation payload for a restored waiting step."""

        try:
            step = self.state_machine.current_step
        except (AttributeError, IndexError):
            return None
        if step.ui_mode != "deployment_confirmation":
            return None
        conclusion = self.context.get_conclusion(step.conclusion_field)
        if not isinstance(conclusion, dict) or conclusion.get("status") != "awaiting_confirmation":
            return None
        options = conclusion.get("options")
        payload: dict[str, Any] = {
            "step_id": step.step_id,
            "prompt": str(conclusion.get("user_prompt") or ""),
            "options": deepcopy(options) if isinstance(options, list) else [],
        }
        payload.update(_deployment_confirmation_required_data(conclusion))
        return payload

    async def persist_pending_ask_user_question(self, event: AskUserQuestionEvent) -> None:
        pending = PendingAskUserQuestion.from_event(event)
        previous_pending = self._execution.get(_PENDING_ASK_USER_QUESTION_INPUT_KEY)
        previous_kind = self.pending_input_kind()
        self._execution[_PENDING_ASK_USER_QUESTION_INPUT_KEY] = pending.to_dict()
        self._set_pending_input_kind(_ASK_USER_QUESTION_KIND)
        try:
            await self._save_waiting_input(self._terminal_current_step_id())
        except BaseException:
            if previous_pending is None:
                self._execution.pop(_PENDING_ASK_USER_QUESTION_INPUT_KEY, None)
            else:
                self._execution[_PENDING_ASK_USER_QUESTION_INPUT_KEY] = previous_pending
            self._set_pending_input_kind(previous_kind)
            raise

    async def persist_pending_ask_user_question_answer(
        self,
        tool_use_id: str,
        answer: dict[str, str],
    ) -> None:
        pending = PendingAskUserQuestion.from_dict(self._execution.get(_PENDING_ASK_USER_QUESTION_INPUT_KEY))
        if pending is None or pending.tool_use_id != tool_use_id:
            raise ValueError("pending ask_user_question tool_use_id mismatch")
        previous = pending.to_dict()
        self._execution[_PENDING_ASK_USER_QUESTION_INPUT_KEY] = pending.with_answer(answer).to_dict()
        try:
            await self._save_waiting_input(self._terminal_current_step_id())
        except BaseException:
            self._execution[_PENDING_ASK_USER_QUESTION_INPUT_KEY] = previous
            raise

    def acknowledge_pending_ask_user_question(self, tool_use_id: str) -> None:
        pending = PendingAskUserQuestion.from_dict(self._execution.get(_PENDING_ASK_USER_QUESTION_INPUT_KEY))
        if pending is None:
            return
        if pending.tool_use_id != tool_use_id:
            raise ValueError("pending ask_user_question tool_use_id mismatch")
        self._execution.pop(_PENDING_ASK_USER_QUESTION_INPUT_KEY, None)
        if self.pending_input_kind() == _ASK_USER_QUESTION_KIND:
            self._set_pending_input_kind(None)

    def has_pending_pipeline_pause_confirmation(self) -> bool:
        return self.pending_input_kind() == _PIPELINE_PAUSE_CONFIRMATION_KIND

    def _set_pending_input_kind(self, kind: str | None) -> None:
        if kind is None:
            self._execution.pop(_PENDING_INPUT_KIND_KEY, None)
            return
        self._execution[_PENDING_INPUT_KIND_KEY] = kind

    async def restore_from_sidecar(self) -> RestoreResult:
        return self.restore_from_sidecar_sync()

    def continue_from_sidecar(
        self, user_input: str | list[ContentBlock] | PipelineUserInput | None = None
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        if self.sidecar_status == "backup_blocked":
            events = self._continue_from_backup_blocked(user_input)
        elif not user_input:
            events = self._continue_from_current(resume_running_step=True)
        else:
            events = self._continue_from_sidecar_with_input(user_input)
        return self._with_initial_mcp_status(events)

    async def _with_initial_mcp_status(
        self,
        events: AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None],
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        await self._start_mcp_reconnect_tasks()
        mcp_status_event = self._mcp_status_event(force=True)
        if mcp_status_event is not None:
            yield mcp_status_event
        async with aclosing(events) as pipeline_events:
            async for event in pipeline_events:
                yield event

    async def _continue_from_backup_blocked(
        self,
        user_input: str | list[ContentBlock] | PipelineUserInput | None = None,
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        reason = self._backup_blocked_restore_reason()
        if reason != BackupReason.PIPELINE_STEP_COMPLETED:
            blocked_event = await self._critical_backup_blocked_event(self._terminal_current_step_id() or None, reason)
            if blocked_event is not None:
                yield blocked_event
                return
        if self._sidecar_status == "backup_blocked":
            self._sidecar_status = "running"
        if not user_input:
            async with aclosing(self._continue_from_current(resume_running_step=True)) as pipeline_events:
                async for event in pipeline_events:
                    yield event
            return
        async with aclosing(self._continue_from_sidecar_with_input(user_input)) as pipeline_events:
            async for event in pipeline_events:
                yield event

    def _backup_blocked_restore_reason(self) -> BackupReason:
        result = self._sidecar_restore_result
        raw_reason = getattr(result, "reason", None)
        try:
            return BackupReason(str(raw_reason))
        except ValueError:
            return BackupReason.PIPELINE_STEP_COMPLETED

    async def _continue_from_sidecar_with_input(
        self, user_input: str | list[ContentBlock] | PipelineUserInput
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        pipeline_input = normalize_pipeline_user_input(user_input)
        user_text = pipeline_input.display_text
        was_pause_confirmation = self.has_pending_pipeline_pause_confirmation()
        if was_pause_confirmation:
            if pipeline_input.acceptance is not None:
                pipeline_input.acceptance.accept()
            self._prompt_time.begin_turn()
            self._set_pending_input_kind(None)
            current_step = getattr(self.state_machine, "current_step", None)
            step_id = getattr(current_step, "step_id", None)
            self._set_current_step_user_input(pipeline_input)
            try:
                await self._save_running(str(step_id or ""), reason="pipeline pause confirmation received")
            except PipelineStatePersistenceError as exc:
                yield self._persistence_failure_event(exc)
                return
            yield PipelineEvent(
                type=PipelineEventType.USER_INPUT_RECEIVED,
                step_id=step_id,
                timestamp=time.time(),
                data=_pipeline_pause_input_received_data(pipeline_input),
            )
            if user_text.strip().lower() == "continue":
                self.resume_agent_loops()
                async with aclosing(
                    self._continue_from_current(user_input=None, resume_running_step=True)
                ) as pipeline_events:
                    async for event in pipeline_events:
                        yield event
                return
        try:
            judge_input: str | PipelineUserInput = pipeline_input if pipeline_input.has_images else user_text
            verdict = await self._interrupt_controller.judge(judge_input)
        except Exception as exc:
            logger.warning("Interrupt judge failed during sidecar continuation: %s", exc, exc_info=True)
            verdict = self._apply_interrupt_judge_failure_policy(
                InterruptVerdict(action="continue", reason=f"judge failed: {exc}")
            )
            async for event in self._continue_after_sidecar_judgment_failure(verdict, user_input=pipeline_input):
                yield event
            return

        if self._is_judgment_error_verdict(verdict):
            verdict = self._apply_interrupt_judge_failure_policy(verdict)
            async for event in self._continue_after_sidecar_judgment_failure(verdict, user_input=pipeline_input):
                yield event
            return
        if verdict.action == "supplement":
            self.resume_agent_loops()
            if self._current_step_is_parallel_sub_pipeline():
                self._restored_supplement = {
                    "message": pipeline_input.content,
                    "target": verdict.supplement_target,
                }
                try:
                    async with aclosing(
                        self._continue_from_current(user_input=None, resume_running_step=True)
                    ) as pipeline_events:
                        async for event in pipeline_events:
                            yield event
                finally:
                    self._restored_supplement = None
                return
            async with aclosing(
                self._continue_from_current(
                    **self._continue_input_kwargs(pipeline_input),
                    resume_running_step=True,
                )
            ) as pipeline_events:
                async for event in pipeline_events:
                    yield event
            return
        if verdict.action == "hard_interrupt":
            async for event in self._continue_after_sidecar_hard_interrupt(verdict, source_input=pipeline_input):
                yield event
            return

        self.resume_agent_loops()
        resume_input = (
            self._continue_input_kwargs(pipeline_input)
            if verdict.action == "continue" and self._model_resume_seed() is not None
            else {}
        )
        async with aclosing(self._continue_from_current(**resume_input, resume_running_step=True)) as pipeline_events:
            async for event in pipeline_events:
                yield event

    async def _continue_after_sidecar_judgment_failure(
        self, verdict: InterruptVerdict, *, user_input: PipelineUserInput
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        if verdict.paused:
            try:
                yield await self._save_and_emit_interrupt_pause(verdict)
            except PipelineStatePersistenceError as exc:
                yield self._persistence_failure_event(exc)
            return
        if verdict.action == "hard_interrupt":
            async for event in self._continue_after_sidecar_hard_interrupt(verdict, source_input=user_input):
                yield event
            return
        self.resume_agent_loops()
        async with aclosing(
            self._continue_from_current(
                **self._continue_input_kwargs(user_input),
                resume_running_step=True,
            )
        ) as pipeline_events:
            async for event in pipeline_events:
                yield event

    async def _continue_after_sidecar_hard_interrupt(
        self, verdict: InterruptVerdict, *, source_input: PipelineUserInput | None = None
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        try:
            if source_input is not None and source_input.has_images:
                parent_rollback = self.apply_hard_interrupt(verdict, source_input=source_input)
            else:
                parent_rollback = self.apply_hard_interrupt(verdict)
        except PipelineStatePersistenceError as exc:
            yield self._persistence_failure_event(exc)
            return
        if self.sidecar_status == "failed":
            current_step = getattr(self.state_machine, "current_step", None)
            blocked_event = await self._critical_backup_blocked_event(
                getattr(current_step, "step_id", None),
                BackupReason.TERMINAL,
            )
            if blocked_event is not None:
                yield blocked_event
                return
            yield PipelineEvent(
                type=PipelineEventType.PIPELINE_COMPLETED,
                step_id=getattr(current_step, "step_id", None),
                timestamp=time.time(),
                data={"total_steps": self.state_machine.total_steps, "failed": True},
            )
            return
        self.resume_agent_loops()
        if parent_rollback:
            async for event in self.continue_after_interrupt():
                yield event
            return
        async with aclosing(self._continue_from_current(resume_running_step=True)) as pipeline_events:
            async for event in pipeline_events:
                yield event

    def _mcp_status_event(self, *, force: bool = False) -> PipelineEvent | None:
        from iac_code.mcp.manager import mcp_status_metadata

        status_revision = getattr(self._mcp_manager, "status_revision", None)
        if not force and isinstance(status_revision, int) and self._mcp_status_revision == status_revision:
            return None
        status_metadata = mcp_status_metadata(self._mcp_manager, warnings=self._mcp_config_warnings)
        if isinstance(status_revision, int):
            self._mcp_status_revision = status_revision
        if status_metadata is None:
            return None
        status_signature = repr(status_metadata)
        if not force and self._mcp_status_event_signature == status_signature:
            return None
        self._mcp_status_event_signature = status_signature
        return PipelineEvent(
            type=PipelineEventType.MCP_STATUS,
            step_id=None,
            timestamp=time.time(),
            data={
                "kind": "mcp_status",
                "mcp_status": status_metadata,
            },
        )

    async def _start_mcp_reconnect_tasks(self) -> None:
        starter = getattr(self._mcp_manager, "start_reconnect_tasks", None)
        if not callable(starter):
            return
        result = starter()
        if asyncio.iscoroutine(result):
            await result

    async def save_interrupt_pause(self, verdict: InterruptVerdict) -> PipelineEvent:
        return await self._save_and_emit_interrupt_pause(verdict)

    async def _save_and_emit_interrupt_pause(self, verdict: InterruptVerdict) -> PipelineEvent:
        current_step = getattr(self.state_machine, "current_step", None)
        step_id = getattr(current_step, "step_id", "") or ""
        step_index = getattr(self.state_machine, "current_step_index", 0) + 1
        step_attempt = self._current_step_attempt(step_id) if step_id else 1
        reason = verdict.reason or "pipeline paused for safety"
        prompt = (
            "Pipeline paused because interrupt classification failed during a side-effect step. "
            "Reply with continue, rollback, or cancel instructions."
        )
        self._set_pending_input_kind(_PIPELINE_PAUSE_CONFIRMATION_KIND)
        await self._save_waiting_input(step_id)
        if not _is_a2a_surface(self._surface):
            blocked_event = await self._critical_backup_blocked_event(step_id or None, BackupReason.INPUT_REQUIRED)
            if blocked_event is not None:
                return blocked_event
        if step_id:
            self._waiting_input_started_at[step_id] = self._observability.now()
            self._waiting_input_options_by_step[step_id] = []
        self._observability.user_input_required(
            step_id=step_id,
            step_index=step_index,
            step_attempt=step_attempt,
            total_steps=self.state_machine.total_steps,
            step_type=getattr(current_step, "step_type", None),
            ui_mode=getattr(current_step, "ui_mode", None),
            option_count=0,
            prompt=prompt,
        )
        return PipelineEvent(
            type=PipelineEventType.USER_INPUT_REQUIRED,
            step_id=step_id,
            timestamp=time.time(),
            data={
                "kind": _PIPELINE_PAUSE_CONFIRMATION_KIND,
                "step_id": step_id,
                "prompt": prompt,
                "reason": reason,
                "paused": True,
                "options": [],
            },
        )

    @staticmethod
    def _is_judgment_error_verdict(verdict: InterruptVerdict) -> bool:
        reason = verdict.reason or ""
        return verdict.action == "continue" and reason.startswith(
            ("judge failed", "parse failed", "fallback parse failed")
        )

    def _current_step_is_parallel_sub_pipeline(self) -> bool:
        current_step = getattr(self.state_machine, "current_step", None)
        return getattr(current_step, "step_type", None) == PipelineStepType.PARALLEL_SUB_PIPELINE.value

    def _execution_matches_current_parallel_step(self) -> bool:
        execution = getattr(self, "_execution", {}) or {}
        current_step = getattr(self.state_machine, "current_step", None)
        return (
            self._current_step_is_parallel_sub_pipeline()
            and execution.get("kind") == "parallel_sub_pipeline"
            and execution.get("step_id") == getattr(current_step, "step_id", None)
        )

    def _persisted_parallel_candidate_states(self) -> dict[int, dict[str, Any]]:
        if not self._execution_matches_current_parallel_step():
            return {}
        candidates = self._execution.get("candidates", {})
        if not isinstance(candidates, dict):
            return {}
        states: dict[int, dict[str, Any]] = {}
        for raw_idx, candidate_state in candidates.items():
            try:
                idx = int(raw_idx)
            except (TypeError, ValueError):
                continue
            if isinstance(candidate_state, dict):
                states[idx] = candidate_state
        return states

    def _persisted_parallel_candidate_state(self, idx: int) -> dict[str, Any] | None:
        return self._persisted_parallel_candidate_states().get(idx)

    @staticmethod
    def _persisted_candidate_restart_info(state: dict[str, Any]) -> RestartInfo | None:
        restart = state.get("pending_restart")
        if not isinstance(restart, dict):
            return None
        start_from_step = restart.get("start_from_step")
        if start_from_step is not None and not isinstance(start_from_step, str):
            return None
        rollback_context = restart.get("rollback_context")
        if rollback_context is not None and not isinstance(rollback_context, str):
            rollback_context = None
        preserved_conclusions = restart.get("preserved_conclusions")
        if not isinstance(preserved_conclusions, dict):
            preserved_conclusions = {}
        preserved_step_conclusions = restart.get("preserved_step_conclusions")
        if not isinstance(preserved_step_conclusions, dict):
            preserved_step_conclusions = {}
        rollback_input = _deserialize_pipeline_input_content(restart.get("rollback_input"))
        return RestartInfo(
            start_from_step=start_from_step,
            preserved_conclusions=preserved_conclusions,
            preserved_step_conclusions=preserved_step_conclusions,
            rollback_context=rollback_context,
            rollback_input=rollback_input,
        )

    def _persisted_parallel_candidate_indices(self) -> list[int]:
        return sorted(self._persisted_parallel_candidate_states())

    def _candidate_is_running_for_interrupt(self, idx: int) -> bool:
        if idx in self._active_candidates:
            return True
        persisted = self._persisted_parallel_candidate_state(idx)
        return bool(persisted and persisted.get("status") == "running")

    def _can_interrupt_rollback_to(self, target: str) -> tuple[bool, str | None]:
        validator = getattr(self.state_machine, "can_interrupt_rollback_to", None)
        if not callable(validator):
            return True, None
        result = validator(target)
        if isinstance(result, tuple) and len(result) == 2:
            ok, reason = result
            return bool(ok), reason
        logger.debug("Interrupt rollback validator returned unexpected result %r; allowing rollback", result)
        return True, None

    def _is_real_sidecar_restore_failure(self, result: RestoreResult) -> bool:
        if result.ok:
            return False
        if result.status in _TERMINAL_SIDECAR_STATUSES:
            return False
        if result.reason in {None, "missing_session", "pipeline_identity_mismatch"}:
            return False
        if result.reason == "missing_meta":
            session_dir = getattr(self.session, "session_dir", None)
            return isinstance(session_dir, Path) and session_dir.exists()
        return result.reason in _REAL_RESTORE_FAILURE_REASONS

    def _state_machine_snapshot_for_sidecar(self) -> dict[str, Any]:
        snapshot = self.state_machine.to_snapshot()
        snapshot["step_attempts"] = dict(getattr(self, "_step_attempts", {}))
        current_step_user_input = getattr(self, "_current_step_user_input", None)
        if current_step_user_input is not None:
            snapshot[_CURRENT_STEP_USER_INPUT_KEY] = current_step_user_input
        current_step_user_input_content = getattr(self, "_current_step_user_input_content", None)
        if current_step_user_input_content is not None:
            snapshot[_CURRENT_STEP_USER_INPUT_CONTENT_KEY] = _serialize_pipeline_input_content(
                current_step_user_input_content
            )
        current_step_resume_messages = getattr(self, "_current_step_resume_messages", None)
        if current_step_resume_messages is not None:
            snapshot[_CURRENT_STEP_RESUME_MESSAGES_KEY] = _serialize_pipeline_messages(current_step_resume_messages)
        current_step_precompleted_tools = getattr(self, "_current_step_precompleted_tools", None)
        if current_step_precompleted_tools is not None:
            snapshot[_CURRENT_STEP_PRECOMPLETED_TOOLS_KEY] = current_step_precompleted_tools
        return snapshot

    def _restore_current_step_user_input_from_snapshot(self, snapshot: dict[str, Any]) -> None:
        restored_display_text = snapshot.get(_CURRENT_STEP_USER_INPUT_KEY)
        if not isinstance(restored_display_text, str):
            restored_display_text = None
        restored_content = _deserialize_pipeline_input_content(snapshot.get(_CURRENT_STEP_USER_INPUT_CONTENT_KEY))
        if restored_content is None:
            restored_content = restored_display_text
        self._restored_current_step_user_input = (
            normalize_pipeline_user_input(restored_content, display_text=restored_display_text)
            if restored_content is not None
            else None
        )
        self._current_step_user_input = restored_display_text
        self._current_step_user_input_content = (
            self._restored_current_step_user_input.content
            if self._restored_current_step_user_input is not None and self._restored_current_step_user_input.has_images
            else None
        )
        self._restored_current_step_resume_messages = _deserialize_pipeline_messages(
            snapshot.get(_CURRENT_STEP_RESUME_MESSAGES_KEY)
        )
        self._restored_current_step_precompleted_tools = _deserialize_precompleted_tools(
            snapshot.get(_CURRENT_STEP_PRECOMPLETED_TOOLS_KEY)
        )
        self._current_step_resume_messages = self._restored_current_step_resume_messages
        self._current_step_precompleted_tools = self._restored_current_step_precompleted_tools

    def _set_current_step_user_input(
        self,
        user_input: str | list[ContentBlock] | PipelineUserInput | None,
        *,
        display_text: str | None = None,
    ) -> None:
        if user_input is None:
            self._current_step_user_input = None
            self._current_step_user_input_content = None
            self._set_current_step_resume_state()
            return
        pipeline_input = normalize_pipeline_user_input(user_input, display_text=display_text)
        self._current_step_user_input = display_text if display_text is not None else pipeline_input.display_text
        self._current_step_user_input_content = pipeline_input.content if pipeline_input.has_images else None

    def _set_current_step_resume_state(
        self,
        *,
        resume_messages: list[Message] | None = None,
        precompleted_tools: dict[str, dict[str, Any]] | None = None,
    ) -> None:
        self._current_step_resume_messages = list(resume_messages) if resume_messages is not None else None
        self._current_step_precompleted_tools = dict(precompleted_tools) if precompleted_tools is not None else None

    @staticmethod
    def _continue_input_kwargs(user_input: PipelineUserInput) -> dict[str, Any]:
        kwargs: dict[str, Any] = {"user_input": user_input.content}
        if not isinstance(user_input.content, str) or user_input.display_text != user_input.content:
            kwargs["user_input_display_text"] = user_input.display_text
        return kwargs

    def _consume_restored_current_step_user_input(self) -> PipelineUserInput | None:
        user_input = self._restored_current_step_user_input
        self._restored_current_step_user_input = None
        return user_input

    def _consume_restored_current_step_resume_state(
        self,
    ) -> tuple[list[Message] | None, dict[str, dict[str, Any]] | None]:
        resume_messages = self._restored_current_step_resume_messages
        precompleted_tools = self._restored_current_step_precompleted_tools
        self._restored_current_step_resume_messages = None
        self._restored_current_step_precompleted_tools = None
        return resume_messages, precompleted_tools

    def _step_attempts_from_snapshot(self, snapshot: dict[str, Any]) -> dict[str, int]:
        attempts = snapshot.get("step_attempts", {})
        if not isinstance(attempts, dict):
            return {}
        valid_step_ids = {step.step_id for step in self._loaded.steps}
        restored: dict[str, int] = {}
        for step_id, attempt in attempts.items():
            if not isinstance(step_id, str) or step_id not in valid_step_ids:
                continue
            if type(attempt) is int and attempt > 0:
                restored[step_id] = attempt
        return restored

    def _next_attempt_id(self) -> str:
        number = int(self._attempts.get("next_attempt_number", 1))
        while True:
            attempt_id = f"att_{number:04d}"
            number += 1
            self._attempts["next_attempt_number"] = number
            if not self._attempt_id_in_use(attempt_id):
                return attempt_id

    @staticmethod
    def _attempt_number_after_id(value: Any) -> int | None:
        if not isinstance(value, str):
            return None
        if value.startswith("transcript_att_"):
            suffix = value.removeprefix("transcript_att_")
        elif value.startswith("att_"):
            suffix = value.removeprefix("att_")
        else:
            return None
        if not suffix.isdigit():
            return None
        return int(suffix) + 1

    def _attempt_id_in_use(self, attempt_id: str) -> bool:
        if attempt_id in self._attempts.setdefault("items", {}):
            return True
        transcript_id = f"transcript_{attempt_id}"
        transcript_storage = getattr(self, "_transcript_storage", None)
        return bool(transcript_storage and transcript_storage.exists(getattr(self, "_cwd", ""), transcript_id))

    def _seed_attempt_counter_from_sidecar(self) -> None:
        next_number = int(self._attempts.get("next_attempt_number", 1))
        attempts = self.session.load_attempts_metadata() if self.session is not None else None
        next_number = max(next_number, self._next_attempt_number_from_attempts(attempts))
        if self._transcript_storage is not None:
            for transcript_id in self._transcript_storage.list_transcript_ids():
                next_number = max(next_number, self._attempt_number_after_id(transcript_id) or 1)
        self._attempts["next_attempt_number"] = next_number

    def _next_attempt_number_from_attempts(self, attempts: dict[str, Any] | None) -> int:
        if not isinstance(attempts, dict):
            return 1
        next_number = 1
        raw_next = attempts.get("next_attempt_number")
        if isinstance(raw_next, int):
            next_number = max(next_number, raw_next)
        elif isinstance(raw_next, str) and raw_next.isdigit():
            next_number = max(next_number, int(raw_next))
        items = attempts.get("items")
        if isinstance(items, dict):
            for attempt_id, attempt in items.items():
                next_number = max(next_number, self._attempt_number_after_id(attempt_id) or 1)
                if isinstance(attempt, dict):
                    next_number = max(next_number, self._attempt_number_after_id(attempt.get("attempt_id")) or 1)
                    next_number = max(next_number, self._attempt_number_after_id(attempt.get("transcript_id")) or 1)
        return next_number

    def _create_parent_attempt_record(self, step_id: str) -> dict[str, Any]:
        attempt_id = self._next_attempt_id()
        transcript_id = f"transcript_{attempt_id}"
        attempt = {
            "attempt_id": attempt_id,
            "scope": "parent",
            "step_id": step_id,
            "status": "running",
            "transcript_id": transcript_id,
        }
        self._attempts.setdefault("items", {})[attempt_id] = attempt
        return attempt

    def _create_parent_attempt(self, step_id: str) -> dict[str, Any]:
        attempt = self._create_parent_attempt_record(step_id)
        self._execution = {
            "kind": "step",
            "step_id": step_id,
            "active_attempt_id": attempt["attempt_id"],
            "transcript_id": attempt["transcript_id"],
        }
        return attempt

    def _create_sub_step_attempt(
        self,
        *,
        parent_step_id: str,
        candidate_index: int,
        sub_pipeline_id: str,
        sub_step_id: str,
    ) -> dict[str, Any]:
        attempt_id = self._next_attempt_id()
        transcript_id = f"transcript_{attempt_id}"
        attempt = {
            "attempt_id": attempt_id,
            "scope": "sub_step",
            "parent_step_id": parent_step_id,
            "candidate_index": candidate_index,
            "sub_pipeline_id": sub_pipeline_id,
            "sub_step_id": sub_step_id,
            "status": "running",
            "transcript_id": transcript_id,
        }
        self._attempts.setdefault("items", {})[attempt_id] = attempt
        return attempt

    def _ensure_sub_step_attempt(
        self,
        *,
        parent_step_id: str,
        candidate_index: int,
        sub_pipeline_id: str,
        sub_step_id: str,
        resume_state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        items = self._attempts.setdefault("items", {})
        active_attempt_id = resume_state.get("active_attempt_id") if resume_state else None
        active = items.get(active_attempt_id) if active_attempt_id else None
        if (
            active
            and active.get("scope") == "sub_step"
            and active.get("parent_step_id") == parent_step_id
            and active.get("candidate_index") == candidate_index
            and active.get("sub_pipeline_id") == sub_pipeline_id
            and active.get("sub_step_id") == sub_step_id
            and active.get("status") == "running"
        ):
            return active
        return self._create_sub_step_attempt(
            parent_step_id=parent_step_id,
            candidate_index=candidate_index,
            sub_pipeline_id=sub_pipeline_id,
            sub_step_id=sub_step_id,
        )

    def _ensure_parent_attempt(self, step_id: str) -> dict[str, Any]:
        active_attempt_id = self._execution.get("active_attempt_id")
        items = self._attempts.setdefault("items", {})
        active = items.get(active_attempt_id) if active_attempt_id else None
        if (
            active
            and active.get("scope") == "parent"
            and active.get("step_id") == step_id
            and active.get("status") == "running"
        ):
            return active
        if self._execution.get("kind") == "parallel_sub_pipeline" and self._execution.get("step_id") == step_id:
            attempt = self._create_parent_attempt_record(step_id)
            self._execution["active_attempt_id"] = attempt["attempt_id"]
            self._execution["transcript_id"] = attempt["transcript_id"]
            return attempt
        return self._create_parent_attempt(step_id)

    def _mark_attempt_status(self, attempt_id: str | None, status: str) -> None:
        if not attempt_id:
            return
        attempt = self._attempts.setdefault("items", {}).get(attempt_id)
        if attempt is not None:
            attempt["status"] = status
        if status != "running" and self._execution.get("active_attempt_id") == attempt_id:
            self._execution = {}

    def _mark_active_attempt_failed(self) -> None:
        self._mark_attempt_status(self._execution.get("active_attempt_id"), "failed")

    def _mark_active_attempt_failed_preserve_execution(self) -> None:
        active_attempt_id = self._execution.get("active_attempt_id")
        if not active_attempt_id:
            return
        attempt = self._attempts.setdefault("items", {}).get(active_attempt_id)
        if attempt is not None:
            attempt["status"] = "failed"

    def _load_repaired_resume_messages(self, transcript_id: str | None) -> list | None:
        if not transcript_id:
            return None
        if self._transcript_storage is not None:
            loaded = self._transcript_storage.load(self._cwd, transcript_id)
            if isinstance(loaded, list) and loaded:
                return self._transcript_storage.repair_interrupted(loaded)
        if self._session_storage is None:
            return None
        loaded = self._session_storage.load(self._cwd, transcript_id)
        return self._session_storage.repair_interrupted(loaded) if isinstance(loaded, list) and loaded else None

    def _load_unrepaired_resume_messages(self, transcript_id: str | None) -> list | None:
        if not transcript_id:
            return None
        if self._transcript_storage is not None:
            loaded = self._transcript_storage.load(self._cwd, transcript_id)
            if isinstance(loaded, list) and loaded:
                return loaded
        if self._session_storage is None:
            return None
        loaded = self._session_storage.load(self._cwd, transcript_id)
        return loaded if isinstance(loaded, list) and loaded else None

    async def resume_permission_boundary(
        self,
        checkpoint: dict[str, Any],
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        """Resume the original parent or candidate permission from its exact transcript."""

        coordinates = checkpoint.get("pipelineCoordinates")
        if isinstance(coordinates, dict) and isinstance(coordinates.get("candidate"), dict):
            self._permission_candidate_state(checkpoint)
            store = PermissionWaitCheckpointStore(self._cwd, self._session_id)
            checkpoints: dict[int, dict[str, Any]] = {}
            for index, state in self._persisted_parallel_candidate_states().items():
                if state.get("status") != "suspended":
                    continue
                record = store.load(state.get("permission_boundary_id", ""))
                if record is None:
                    raise ValueError("permission_resume_invalid: candidate checkpoint is unavailable")
                self._permission_candidate_state(record)
                checkpoints[index] = record
            previous = getattr(self, "_restored_candidate_permissions", None)
            self._restored_candidate_permissions = checkpoints
            try:
                async with aclosing(self._continue_from_current(resume_running_step=True)) as pipeline_events:
                    async for event in pipeline_events:
                        yield event
            finally:
                self._restored_candidate_permissions = previous
            return

        transcript_id = self._execution.get("transcript_id") if isinstance(self._execution, dict) else None
        transcript_id = transcript_id if isinstance(transcript_id, str) else None
        messages = self._load_unrepaired_resume_messages(transcript_id)
        if not messages:
            raise ValueError("permission_resume_invalid: pipeline transcript is unavailable")
        async with aclosing(
            self._continue_from_current(
                resume_messages=messages,
                resume_running_step=True,
                permission_checkpoint=checkpoint,
            )
        ) as pipeline_events:
            async for event in pipeline_events:
                yield event

    def _permission_candidate_state(self, checkpoint: Mapping[str, Any]) -> tuple[int, dict[str, Any]]:
        """Correlate a durable permission with the original sidecar attempt."""
        coordinates = checkpoint.get("pipelineCoordinates")
        if not isinstance(coordinates, Mapping):
            raise ValueError("permission_resume_invalid: candidate coordinates are unavailable")
        candidate = coordinates.get("candidate")
        candidate_step = coordinates.get("candidateStep")
        parent_step = coordinates.get("step")
        index = candidate.get("index") if isinstance(candidate, Mapping) else None
        if type(index) is not int:
            raise ValueError("permission_resume_invalid: candidate index changed")
        step_id = self.state_machine.current_step.step_id
        state = self._candidate_execution_state_for_resume(index)
        if (
            not self._execution_matches_current_parallel_step()
            or not isinstance(state, dict)
            or state.get("status") != "suspended"
            or checkpoint.get("sessionId") != self._session_id
            or state.get("permission_boundary_id") != checkpoint.get("boundaryId")
            or not isinstance(candidate, Mapping)
            or candidate.get("id") != state.get("sub_pipeline_id")
            or not isinstance(candidate_step, Mapping)
            or candidate_step.get("id") != state.get("current_sub_step")
            or not isinstance(parent_step, Mapping)
            or parent_step.get("id") != step_id
            or parent_step.get("attempt") != self._current_step_attempt(step_id)
        ):
            raise ValueError("permission_resume_invalid: candidate execution changed")
        attempt = self._attempts.get("items", {}).get(state.get("active_attempt_id"))
        if (
            not isinstance(attempt, dict)
            or attempt.get("scope") != "sub_step"
            or attempt.get("status") != "running"
            or attempt.get("parent_step_id") != step_id
            or attempt.get("candidate_index") != index
            or attempt.get("sub_pipeline_id") != state.get("sub_pipeline_id")
            or attempt.get("sub_step_id") != state.get("current_sub_step")
            or attempt.get("transcript_id") != state.get("transcript_id")
        ):
            raise ValueError("permission_resume_invalid: candidate attempt changed")
        return index, state

    async def resume_resource_selection_boundary(
        self,
        checkpoint: dict[str, Any],
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        """Resume the current parent or candidate step from an exact selector boundary."""

        coordinates = checkpoint.get("pipelineCoordinates")
        candidate_coordinate = coordinates.get("candidate") if isinstance(coordinates, dict) else None
        candidate_index = candidate_coordinate.get("index") if isinstance(candidate_coordinate, dict) else None
        if isinstance(candidate_index, int):
            current_step = self.state_machine.current_step
            if current_step.step_type != PipelineStepType.PARALLEL_SUB_PIPELINE.value:
                raise ValueError("resource_selection_resume_invalid: pipeline coordinates changed")
            previous = getattr(self, "_restored_candidate_resource_selection", None)
            self._restored_candidate_resource_selection = {
                "candidate_index": candidate_index,
                "checkpoint": checkpoint,
            }
            try:
                async with aclosing(self._continue_from_current(resume_running_step=True)) as pipeline_events:
                    async for event in pipeline_events:
                        yield event
            finally:
                if previous is None:
                    if hasattr(self, "_restored_candidate_resource_selection"):
                        delattr(self, "_restored_candidate_resource_selection")
                else:
                    self._restored_candidate_resource_selection = previous
            return

        transcript_id = self._execution.get("transcript_id") if isinstance(self._execution, dict) else None
        transcript_id = transcript_id if isinstance(transcript_id, str) else None
        messages = self._load_unrepaired_resume_messages(transcript_id)
        if not messages:
            raise ValueError("resource_selection_resume_invalid: pipeline transcript is unavailable")
        async with aclosing(
            self._continue_from_current(
                resume_messages=messages,
                resume_running_step=True,
                resource_selection_checkpoint=checkpoint,
            )
        ) as pipeline_events:
            async for event in pipeline_events:
                yield event

    async def rebuild_permission_audit_event(
        self,
        checkpoint: Mapping[str, Any],
        recovered: RecoveredPermissionAuditBoundary,
    ) -> PermissionRequestEvent:
        """Rebuild restart audit data from the exact original step runtime."""

        coordinates = checkpoint.get("pipelineCoordinates")
        if isinstance(coordinates, Mapping) and "candidate" in coordinates:
            _, state = self._permission_candidate_state(checkpoint)
            transcript_id = state.get("transcript_id")
            if recovered.audit_context.get("transcript_id") != transcript_id:
                raise ValueError("permission_resume_invalid: candidate transcript changed")
            messages = self._load_unrepaired_resume_messages(transcript_id)
            if not messages:
                raise ValueError("permission_resume_invalid: candidate transcript is unavailable")
            sub_pipeline_name = self.state_machine.current_step.sub_pipeline_name
            if sub_pipeline_name is None:
                raise ValueError("permission_resume_invalid: candidate pipeline changed")
            sub_spec = self._loaded.sub_pipelines[sub_pipeline_name]
            return await self._make_sub_pipeline_executor().rebuild_permission_audit_event(
                sub_spec=sub_spec,
                parent_context=self.context,
                session_id=self._session_id,
                resume_state=state,
                resume_messages=messages,
                recovered=recovered,
            )

        execution = self._execution if isinstance(self._execution, dict) else {}
        current_step = self.state_machine.current_step
        step_id = current_step.step_id
        attempt_id = execution.get("active_attempt_id")
        transcript_id = execution.get("transcript_id")
        if (
            execution.get("kind") != "step"
            or execution.get("step_id") != step_id
            or not isinstance(attempt_id, str)
            or not isinstance(transcript_id, str)
            or recovered.audit_context.get("transcript_id") != transcript_id
        ):
            raise ValueError("permission_resume_invalid: pipeline execution changed")

        attempt = self._attempts.get("items", {}).get(attempt_id)
        if (
            not isinstance(attempt, dict)
            or attempt.get("attempt_id") != attempt_id
            or attempt.get("scope") != "parent"
            or attempt.get("step_id") != step_id
            or attempt.get("status") != "running"
            or attempt.get("transcript_id") != transcript_id
        ):
            raise ValueError("permission_resume_invalid: pipeline attempt changed")

        coordinates = checkpoint.get("pipelineCoordinates")
        if coordinates is not None:
            if not isinstance(coordinates, Mapping):
                raise ValueError("permission_resume_invalid: pipeline coordinates changed")
            if "candidate" in coordinates or "candidateStep" in coordinates:
                raise ValueError("permission_resume_invalid: pipeline coordinates changed")
            step_coordinate = coordinates.get("step")
            if step_coordinate is not None:
                if not isinstance(step_coordinate, Mapping) or step_coordinate.get("id") != step_id:
                    raise ValueError("permission_resume_invalid: pipeline coordinates changed")
                step_attempt = self._current_step_attempt(step_id)
                coordinate_attempt = step_coordinate.get("attempt")
                if coordinate_attempt is not None and coordinate_attempt != step_attempt:
                    raise ValueError("permission_resume_invalid: pipeline coordinates changed")
                coordinate_run_id = step_coordinate.get("runId")
                if coordinate_run_id is not None and coordinate_run_id != f"step-{step_id}-{step_attempt}":
                    raise ValueError("permission_resume_invalid: pipeline coordinates changed")

        messages = self._load_unrepaired_resume_messages(transcript_id)
        if not messages:
            raise ValueError("permission_resume_invalid: pipeline transcript is unavailable")
        agent_context = self._step_executor.build_agent_loop_context(
            current_step,
            self.context,
            self._session_id,
            attempt_id=attempt_id,
            transcript_id=transcript_id,
            resume_messages=messages,
        )
        if agent_context.agent_loop is None:
            raise ValueError("permission_resume_invalid: pipeline step already completed")
        return await agent_context.agent_loop.rebuild_permission_audit_event(
            tool_name=recovered.tool_name,
            tool_input=recovered.tool_input,
            tool_use_id=recovered.tool_use_id,
            audit_context=recovered.audit_context,
        )

    def _attempt_has_resume_transcript(self, attempt: dict[str, Any] | None) -> bool:
        if not attempt:
            return False
        transcript_id = attempt.get("transcript_id")
        if not isinstance(transcript_id, str):
            return False
        if self._transcript_storage is not None:
            loaded = self._transcript_storage.load(self._cwd, transcript_id)
            if isinstance(loaded, list) and loaded:
                return True
        if self._session_storage is not None:
            loaded = self._session_storage.load(self._cwd, transcript_id)
            return isinstance(loaded, list) and bool(loaded)
        return False

    def _record_sidecar_save_failure(self, status: str, operation: str, exc: Exception) -> None:
        self._sidecar_status = None
        observability = getattr(self, "_observability", None)
        if observability is not None:
            failure = public_error_from_exception(exc)
            observability.sidecar_failed(
                operation=operation,
                status=status,
                error_type=failure.details["type"],
                error_summary=failure.summary,
                error_id=failure.error_id,
            )
        logger.warning(
            "Failed to persist pipeline sidecar during %s (pipeline=%s, session_id=%s, status=%s)",
            operation,
            getattr(getattr(self, "_loaded", None), "name", ""),
            getattr(self, "_session_id", ""),
            status,
            exc_info=True,
        )

    def _append_pipeline_session_meta_best_effort(self, meta: dict[str, Any], *, operation: str) -> None:
        try:
            self._session_storage.append_meta(self._cwd, self._session_id, meta)
        except Exception:
            logger.warning(
                "Failed to append pipeline session metadata during %s (pipeline=%s, session_id=%s, meta_type=%s)",
                operation,
                getattr(getattr(self, "_loaded", None), "name", ""),
                getattr(self, "_session_id", ""),
                meta.get("type"),
                exc_info=True,
            )

    def _persistence_failure_event(self, exc: PipelineStatePersistenceError) -> PipelineEvent:
        step_id = exc.step_id
        try:
            current_step = getattr(self.state_machine, "current_step", None)
            step_id = step_id or getattr(current_step, "step_id", None)
        except (AttributeError, IndexError):
            step_id = step_id or self._terminal_current_step_id() or None
        return PipelineEvent(
            type=PipelineEventType.STEP_FAILED,
            step_id=step_id,
            timestamp=time.time(),
            data={
                "error": _("Pipeline state persistence failed."),
                "error_summary": _("Pipeline state persistence failed."),
                "error_details": {"type": "PipelineStatePersistenceError"},
            },
        )

    @staticmethod
    def _is_persistence_failure_event(event: object) -> bool:
        if not isinstance(event, PipelineEvent) or event.type != PipelineEventType.STEP_FAILED:
            return False
        error_details = event.data.get("error_details", {})
        return isinstance(error_details, dict) and error_details.get("type") == "PipelineStatePersistenceError"

    @staticmethod
    def _is_backup_blocked_event(event: object) -> bool:
        return isinstance(event, PipelineEvent) and event.type == PipelineEventType.BACKUP_BLOCKED

    @staticmethod
    def _backup_retry_count(value: object) -> int:
        retry_count = getattr(value, "retry_count", 0)
        return retry_count if isinstance(retry_count, int) and retry_count >= 0 else 0

    async def _backup_critical(self, reason: BackupReason, *, step_id: str | None = None) -> None:
        result = await run_sync_fenced(
            self._backup_service.backup_session,
            self._cwd,
            self._session_id,
            reason=reason,
            critical=True,
        )
        retry_count = self._backup_retry_count(result)
        if getattr(result, "enabled", True) and not getattr(result, "succeeded", True):
            message = getattr(result, "error", None) or _("Session backup failed.")
            raise SessionBackupBlocked(str(message), retry_count=retry_count, result=result)
        if getattr(result, "enabled", False):
            self._observability.backup_succeeded(
                step_id=step_id,
                reason=reason.value,
                critical=True,
                retry_count=retry_count,
            )

    async def _critical_backup_blocked_event(
        self,
        step_id: str | None,
        reason: BackupReason,
    ) -> PipelineEvent | None:
        try:
            await self._backup_critical(reason, step_id=step_id)
        except SessionBackupBlocked as exc:
            return await self._backup_blocked_event_from_exception(step_id, reason, exc)
        return None

    async def _backup_blocked_event_from_exception(
        self,
        step_id: str | None,
        reason: BackupReason,
        exc: SessionBackupBlocked,
    ) -> PipelineEvent:
        self._observability.backup_failed(
            step_id=step_id,
            reason=reason.value,
            critical=True,
            retry_count=self._backup_retry_count(exc),
        )
        if not await self._save_backup_blocked_sidecar(step_id, reason):
            self._observability.backup_blocked(
                step_id=step_id,
                reason=reason.value,
                recoverable=False,
                persisted=False,
            )
            return self._persistence_failure_event(
                PipelineStatePersistenceError(
                    _("Pipeline state persistence failed."),
                    step_id=step_id,
                )
            )
        self._observability.backup_blocked(
            step_id=step_id,
            reason=reason.value,
            recoverable=True,
            persisted=True,
        )
        return backup_blocked_event(step_id, reason, exc)

    async def _save_backup_blocked_sidecar(self, step_id: str | None, reason: BackupReason) -> bool:
        if not self.session:
            return False
        session = self.session
        current_step = step_id or self._terminal_current_step_id()
        metadata_kwargs: dict[str, Any] = {"attempts": dict(self._attempts)}
        if self._execution:
            metadata_kwargs["execution"] = dict(self._execution)

        async def save() -> None:
            await session.save_backup_blocked(
                current_step,
                self._state_machine_snapshot_for_sidecar(),
                self.context.to_snapshot(),
                self._pipeline_identity,
                reason=reason.value,
                **metadata_kwargs,
            )

        try:
            await save()
        except Exception as exc:
            logger.warning(
                "Failed to persist pipeline backup_blocked sidecar state (pipeline=%s, error_type=%s)",
                self.pipeline_name,
                type(exc).__name__,
            )
            return False
        self._sidecar_status = "backup_blocked"
        return True

    async def _try_save_sidecar(
        self,
        status: str,
        operation: str,
        save: Callable[[], Awaitable[None]],
        *,
        step_id: str | None = None,
    ) -> None:
        try:
            await save()
        except Exception as exc:
            self._record_sidecar_save_failure(status, operation, exc)
            raise PipelineStatePersistenceError(
                f"pipeline state persistence failed during {operation}",
                step_id=step_id,
            ) from exc
        self._sidecar_status = status

    def _try_save_sidecar_sync(
        self,
        status: str,
        operation: str,
        save: Callable[[], None],
        *,
        step_id: str | None = None,
    ) -> None:
        try:
            save()
        except Exception as exc:
            self._record_sidecar_save_failure(status, operation, exc)
            raise PipelineStatePersistenceError(
                f"pipeline state persistence failed during {operation}",
                step_id=step_id,
            ) from exc
        self._sidecar_status = status

    async def _save_running(self, current_step: str, reason: str | None = None) -> None:
        if not self.session:
            self._sidecar_status = "running"
            return
        session = self.session

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        async def save() -> None:
            await session.save_running(
                current_step,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                reason=reason,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        await self._try_save_sidecar("running", "save_running", save, step_id=current_step)

    def _save_running_sync(self, current_step: str, reason: str | None = None) -> None:
        if not self.session:
            self._sidecar_status = "running"
            return
        session = self.session

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        def save() -> None:
            session.save_running_sync(
                current_step,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                reason=reason,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        self._try_save_sidecar_sync("running", "save_running_sync", save, step_id=current_step)

    async def _save_waiting_input(self, current_step: str) -> None:
        if not self.session:
            self._sidecar_status = "waiting_input"
            return
        session = self.session

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        async def save() -> None:
            await session.save_waiting_input(
                current_step,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                reason="waiting for user input",
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        await self._try_save_sidecar("waiting_input", "save_waiting_input", save, step_id=current_step)

    async def _save_completed(self, current_step: str, reason: str | None = None) -> None:
        if not self.session:
            self._sidecar_status = "completed"
            return
        session = self.session

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        async def save() -> None:
            await session.save_completed(
                current_step,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                reason=reason,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        await self._try_save_sidecar("completed", "save_completed", save, step_id=current_step)

    async def _save_failed(self, current_step: str, reason: str) -> None:
        self._mark_active_attempt_failed()
        if not self.session:
            self._sidecar_status = "failed"
            return
        session = self.session

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        async def save() -> None:
            await session.save_failed(
                current_step,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                reason=reason,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        await self._try_save_sidecar("failed", "save_failed", save, step_id=current_step)

    def _save_failed_sync(self, current_step: str, reason: str) -> None:
        self._mark_active_attempt_failed()
        if not self.session:
            self._sidecar_status = "failed"
            return
        session = self.session

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        def save() -> None:
            session.save_failed_sync(
                current_step,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                reason=reason,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        self._try_save_sidecar_sync("failed", "save_failed_sync", save, step_id=current_step)

    def mark_user_aborted(self, reason: str) -> None:
        self._mark_active_attempt_failed_preserve_execution()
        current_step = ""
        if not self.state_machine.is_complete:
            try:
                current_step = self.state_machine.current_step.step_id
            except (AttributeError, IndexError):
                current_step = ""
        observability = getattr(self, "_observability", None)
        if observability is not None:
            observability.pipeline_user_aborted(
                total_steps=self.state_machine.total_steps,
                current_step=current_step or None,
                reason=reason,
            )
        if not self.session:
            self._sidecar_status = "user_aborted"
            return
        session = self.session

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        def save() -> None:
            session.save_user_aborted_sync(
                current_step,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                reason=reason,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        self._try_save_sidecar_sync("user_aborted", "save_user_aborted_sync", save, step_id=current_step or None)

    def mark_execution_terminated(self, reason: str) -> None:
        """Persist infrastructure cancellation without classifying it as a user abort."""

        self._mark_active_attempt_failed_preserve_execution()
        self._record_canceled_model_interruption(reason)
        current_step = ""
        if not self.state_machine.is_complete:
            try:
                current_step = self.state_machine.current_step.step_id
            except (AttributeError, IndexError):
                current_step = ""
        if not self.session:
            self._sidecar_status = "canceled"
            return
        session = self.session

        def save() -> None:
            session.save_canceled_sync(
                current_step,
                self._state_machine_snapshot_for_sidecar(),
                self.context.to_snapshot(),
                self._pipeline_identity,
                reason=reason,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        self._try_save_sidecar_sync("canceled", "save_canceled_sync", save, step_id=current_step or None)

    def _record_canceled_model_interruption(self, reason: str) -> None:
        active_id = self._execution.get("active_attempt_id")
        items = self._attempts.get("items")
        if not isinstance(active_id, str) or not isinstance(items, dict):
            return
        attempt = items.get(active_id)
        if not isinstance(attempt, dict):
            return
        attempt.pop("model_only_interruption", None)
        if type(self._step_executor) is not StepExecutor or self._transcript_storage is None:
            return
        request = self._step_executor.canceled_first_model_request
        control = current_execution_control()
        if (
            not isinstance(request, dict)
            or control is None
            or control.phase != "terminating"
            or reason not in {"explicit_terminate", "stream_terminal_cleanup"}
            or request.get("attemptId") != active_id
            or self._execution.get("kind") != "step"
            or request.get("transcriptId") != self._execution.get("transcript_id")
            or attempt.get("scope") != "parent"
        ):
            return
        digest = self._transcript_storage.first_model_request_digest(self._cwd, request["transcriptId"])
        if digest is None:
            return
        attempt["model_only_interruption"] = {
            **request,
            "kind": request.get("kind", "first_model_request"),
            "contextId": control.context_id,
            "taskId": control.task_id,
            "executionId": control.execution_id,
            "transcriptSha256": digest,
        }

    async def _save_rollback(self, from_step: str, to_step: str, reason: str) -> None:
        if not self.session:
            self._sidecar_status = "running"
            return
        session = self.session

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        async def save() -> None:
            await session.save_rollback(
                from_step,
                to_step,
                reason,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        await self._try_save_sidecar("running", "save_rollback", save, step_id=from_step)

    def _save_rollback_sync(self, from_step: str, to_step: str, reason: str) -> None:
        session = getattr(self, "session", None)
        if not session:
            self._sidecar_status = "running"
            return

        state_machine_snapshot = self._state_machine_snapshot_for_sidecar()
        context_snapshot = self.context.to_snapshot()

        def save() -> None:
            session.save_rollback_sync(
                from_step,
                to_step,
                reason,
                state_machine_snapshot,
                context_snapshot,
                self._pipeline_identity,
                execution=dict(self._execution) if self._execution else None,
                attempts=dict(self._attempts),
                prerequisites=self._sidecar_prerequisites_metadata(),
            )

        self._try_save_sidecar_sync("running", "save_rollback_sync", save, step_id=from_step)

    async def _save_after_advance(self, completed_step_id: str) -> None:
        self._set_current_step_user_input(None)
        try:
            if self.state_machine.is_complete:
                return
            await self._save_running(
                self.state_machine.current_step.step_id,
                reason=f"advanced from {completed_step_id}",
            )
        except PipelineStatePersistenceError as exc:
            exc.step_id = completed_step_id
            raise

    def iter_active_agent_loops(self):
        """Yield all currently-active AgentLoops (problem 6 — /status aggregation).

        - Normal step: yields step_executor.current_agent_loop (if any)
        - Parallel step: yields each candidate sub-executor's current AgentLoop
        """
        step_loop = self._step_executor.current_agent_loop
        if step_loop is not None:
            yield step_loop
        if self._current_sub_executor_list:
            for sub in self._current_sub_executor_list:
                loop = sub.current_step_executor_agent_loop
                if loop is not None:
                    yield loop

    def get_prompt_contexts(self) -> list[PromptContext]:
        """Return real AgentLoop contexts for active or resumable pipeline work."""
        active = self._active_prompt_contexts()
        if active:
            return active
        return self._restored_prompt_contexts()

    def _active_prompt_contexts(self) -> list[PromptContext]:
        contexts: list[PromptContext] = []
        step_loop = self._step_executor.current_agent_loop
        if step_loop is not None:
            contexts.append(
                self._prompt_context_from_agent_loop(
                    step_loop,
                    scope="parent",
                    step_id=self.state_machine.current_step.step_id,
                )
            )

        active_by_loop_id: dict[int, tuple[int, dict[str, Any]]] = {}
        for raw_idx, state in list(self._active_candidates.items()):
            loop = state.get("agent_loop")
            if loop is not None:
                active_by_loop_id[id(loop)] = (int(raw_idx), state)
        if self._current_sub_executor_list:
            for fallback_idx, sub in enumerate(self._current_sub_executor_list):
                loop = sub.current_step_executor_agent_loop
                if loop is None:
                    continue
                idx, state = active_by_loop_id.get(id(loop), (fallback_idx, {}))
                contexts.append(
                    self._prompt_context_from_agent_loop(
                        loop,
                        scope="candidate",
                        step_id=str(state.get("current_sub_step") or ""),
                        candidate_index=idx,
                        candidate_name=str(state.get("name") or ""),
                        sub_pipeline_id=str(state.get("sub_pipeline_id") or ""),
                    )
                )
        return contexts

    def _restored_prompt_contexts(self) -> list[PromptContext]:
        current_step = self.state_machine.current_step
        if current_step.step_type == PipelineStepType.PARALLEL_SUB_PIPELINE.value:
            return self._restored_parallel_prompt_contexts(current_step)
        attempt = self._current_parent_attempt(current_step.step_id)
        if attempt is None or attempt.get("status") != "running":
            return []
        resume_messages = self._load_repaired_resume_messages(attempt.get("transcript_id"))
        agent_context = self._step_executor.build_agent_loop_context(
            current_step,
            self.context,
            self._session_id,
            attempt_id=attempt.get("attempt_id"),
            transcript_id=attempt.get("transcript_id"),
            resume_messages=resume_messages,
        )
        if agent_context.agent_loop is None:
            return []
        return [
            self._prompt_context_from_agent_loop(
                agent_context.agent_loop,
                scope="parent",
                step_id=current_step.step_id,
                initial_prompt=agent_context.initial_prompt,
            )
        ]

    def _restored_parallel_prompt_contexts(self, current_step: StepSpec) -> list[PromptContext]:
        execution = self._execution if isinstance(self._execution, dict) else {}
        if execution.get("kind") != "parallel_sub_pipeline" or execution.get("step_id") != current_step.step_id:
            return []
        sub_pipeline_name = current_step.sub_pipeline_name or execution.get("sub_pipeline_name")
        if not isinstance(sub_pipeline_name, str):
            return []
        sub_spec = self._loaded.sub_pipelines.get(sub_pipeline_name)
        if sub_spec is None:
            return []
        candidates_state = execution.get("candidates")
        if not isinstance(candidates_state, dict):
            return []
        candidate_states = cast(dict[Any, Any], candidates_state)

        contexts: list[PromptContext] = []
        sub_context_executor = SubPipelineExecutor(
            provider_manager=self._step_executor._provider_manager,
            base_tool_registry=self._step_executor._base_tool_registry,
            pipeline=self._loaded,
            pipeline_dir=self._pipeline_dir,
            session_storage=self._transcript_storage or self._session_storage,
            root_session_storage=self._session_storage,
            cwd=self._cwd,
            pause_event=self._agent_pause_event,
            permission_context_getter=self._permission_context_getter,
            memory_content_getter=self._memory_content_getter,
            auto_trigger_skills=self._auto_trigger_skills,
            surface=self._surface,
            tool_context_env_overrides=self._tool_context_env_overrides,
            aliyun_delegated_executor_factory=self._aliyun_delegated_executor_factory,
            prompt_time=self._prompt_time,
        )
        self._apply_telemetry_correlation(sub_context_executor)
        sub_context_dependencies = sub_context_executor._sub_context_dependencies(sub_spec)
        for raw_idx, raw_state in sorted(candidate_states.items(), key=lambda item: self._candidate_sort_key(item[0])):
            if not isinstance(raw_state, dict):
                continue
            state = cast(dict[str, Any], raw_state)
            if state.get("status") != "running":
                continue
            try:
                candidate_index = int(raw_idx)
            except (TypeError, ValueError):
                continue
            state_machine_data = state.get("state_machine")
            context_data = state.get("context")
            if not isinstance(state_machine_data, dict) or not isinstance(context_data, dict):
                continue
            state_machine_snapshot = cast(dict[str, Any], state_machine_data)
            context_snapshot = cast(dict[str, Any], context_data)
            transcript_id = state.get("transcript_id")
            transcript_id = transcript_id if isinstance(transcript_id, str) else None
            active_attempt_id = state.get("active_attempt_id")
            active_attempt_id = active_attempt_id if isinstance(active_attempt_id, str) else None
            state_machine = StateMachine.from_snapshot(
                state_machine_snapshot,
                sub_spec.steps,
                max_rollbacks=sub_spec.max_rollbacks,
            )
            sub_context = PipelineContext.from_snapshot(context_snapshot, sub_context_dependencies)
            sub_step = state_machine.current_step
            resume_messages = self._load_repaired_resume_messages(transcript_id)
            step_executor = StepExecutor(
                provider_manager=self._step_executor._provider_manager,
                base_tool_registry=self._step_executor._base_tool_registry,
                pipeline=self._loaded,
                pipeline_dir=self._pipeline_dir,
                session_storage=self._transcript_storage or self._session_storage,
                root_session_storage=self._session_storage,
                cwd=self._cwd,
                pause_event=self._agent_pause_event,
                permission_context_getter=self._permission_context_getter,
                memory_content_getter=self._memory_content_getter,
                auto_trigger_skills=self._auto_trigger_skills,
                surface=self._surface,
                tool_context_env_overrides=self._tool_context_env_overrides,
                aliyun_delegated_executor_factory=self._aliyun_delegated_executor_factory,
                prompt_time=self._prompt_time,
            )
            self._apply_telemetry_correlation(step_executor)
            agent_context = step_executor.build_agent_loop_context(
                sub_step,
                sub_context,
                self._session_id,
                attempt_id=active_attempt_id,
                transcript_id=transcript_id,
                resume_messages=resume_messages,
            )
            if agent_context.agent_loop is None:
                continue
            contexts.append(
                self._prompt_context_from_agent_loop(
                    agent_context.agent_loop,
                    scope="candidate",
                    step_id=sub_step.step_id,
                    initial_prompt=agent_context.initial_prompt,
                    candidate_index=candidate_index,
                    candidate_name=str(state.get("name") or ""),
                    sub_pipeline_id=str(state.get("sub_pipeline_id") or ""),
                )
            )
        return contexts

    @staticmethod
    def _candidate_sort_key(value: Any) -> tuple[int, int | str]:
        try:
            return (0, int(value))
        except (TypeError, ValueError):
            return (1, str(value))

    @staticmethod
    def _option_display_value(option: Any) -> str | None:
        if isinstance(option, str):
            return option
        if isinstance(option, dict):
            for key in ("name", "value", "label"):
                value = option.get(key)
                if isinstance(value, str):
                    return value
        return None

    def _infer_selected_index(self, selected_value: str, options: list[Any]) -> int | None:
        structured = parse_selected_candidate(selected_value)
        if structured is not None:
            if structured.selected_evaluated_candidate_index is not None:
                matches = [
                    idx
                    for idx, option in enumerate(options)
                    if isinstance(option, dict)
                    and option.get("candidate_index") == structured.selected_evaluated_candidate_index
                ]
                return matches[0] if len(matches) == 1 else None
            if structured.selected_candidate_index is not None:
                idx = structured.selected_candidate_index
                return idx if 0 <= idx < len(options) else None
            selected_value = structured.selected_candidate_name
        matches = [idx for idx, option in enumerate(options) if self._option_display_value(option) == selected_value]
        if len(matches) == 1:
            return matches[0]
        return None

    @staticmethod
    def _is_explicit_candidate_selection_payload(selected_value: str) -> bool:
        stripped = selected_value.strip()
        try:
            decoded = json.loads(stripped)
        except json.JSONDecodeError:
            return stripped.startswith("{") and any(field in stripped for field in _CANDIDATE_SELECTION_PAYLOAD_FIELDS)
        return isinstance(decoded, dict) and bool(_CANDIDATE_SELECTION_PAYLOAD_FIELDS.intersection(decoded))

    def _is_invalid_candidate_selection_payload(self, selected_value: str, options: list[Any]) -> bool:
        if self._infer_selected_index(selected_value, options) is not None:
            return False
        structured = parse_selected_candidate(selected_value)
        has_explicit_index = structured is not None and (
            structured.selected_candidate_index is not None or structured.selected_evaluated_candidate_index is not None
        )
        return has_explicit_index or self._is_explicit_candidate_selection_payload(selected_value)

    def _retain_resumed_candidate_selection(
        self,
        step: StepSpec,
        conclusion: dict[str, Any],
        user_text: str,
    ) -> None:
        """Keep the waiting-state candidates and parsed selection for authoritative fixation."""
        candidates = conclusion.get("candidates")
        self._resumed_candidate_selection = {
            "step_id": step.step_id,
            "structured": parse_selected_candidate(user_text),
            "candidates": deepcopy(candidates) if isinstance(candidates, list) else [],
        }

    def _authoritative_candidate_index(
        self,
        structured: SelectedCandidate | None,
        candidates: list[Any],
        conclusion: dict[str, Any],
    ) -> int | None:
        count = len(candidates)

        def unique_name_index(value: Any) -> int | None:
            if not isinstance(value, str) or not value.strip():
                return None
            wanted = value.strip()
            matches = [
                index
                for index, candidate in enumerate(candidates)
                if isinstance(candidate, dict) and candidate.get("name") == wanted
            ]
            return matches[0] if len(matches) == 1 else None

        def valid_index(value: Any) -> int | None:
            if isinstance(value, bool) or not isinstance(value, int):
                return None
            return value if 0 <= value < count else None

        if structured is not None:
            for raw_index in (structured.selected_candidate_index, structured.selected_evaluated_candidate_index):
                resolved = valid_index(raw_index)
                if resolved is not None:
                    return resolved
            resolved = unique_name_index(structured.selected_candidate_name)
            if resolved is not None:
                return resolved
        # 自然语言偏好无法由 runner 唯一解析时，才验证并接受模型映射到候选列表的结果。
        resolved = valid_index(conclusion.get("selected_candidate_index"))
        if resolved is not None:
            return resolved
        resolved = unique_name_index(conclusion.get("selected_candidate_name"))
        if resolved is not None:
            return resolved
        return 0 if count == 1 else None

    def _apply_authoritative_candidate_selection(self, step: StepSpec, step_result: StepResult) -> None:
        """Fix the structured selection and parameter overrides before the conclusion is saved.

        只在候选 Step 明确提交 ``status: selected`` 时生效，因此对没有 ``status`` 字段的
        既有候选 Step（如 ``selling.confirm_and_select``）天然 no-op。
        """
        retained = self._resumed_candidate_selection
        self._resumed_candidate_selection = None
        if step.ui_mode != "candidate_selection" or not isinstance(retained, dict):
            return
        if retained.get("step_id") != step.step_id:
            return
        conclusion = step_result.conclusion
        if not isinstance(conclusion, dict) or conclusion.get("status") != "selected":
            return
        candidates = retained.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            candidates = conclusion.get("candidates")
        if not isinstance(candidates, list) or not candidates:
            return
        structured = retained.get("structured")
        structured = structured if isinstance(structured, SelectedCandidate) else None
        index = self._authoritative_candidate_index(structured, candidates, conclusion)
        if index is None:
            return
        candidate = candidates[index]
        if not isinstance(candidate, dict):
            return
        conclusion["selected_candidate_index"] = index
        candidate_name = candidate.get("name")
        if isinstance(candidate_name, str) and candidate_name:
            conclusion["selected_candidate_name"] = candidate_name
        conclusion["selected_candidate"] = deepcopy(candidate)
        if (
            step.config.get("accept_parameter_overrides", True) is not False
            and structured is not None
            and structured.parameter_overrides
        ):
            conclusion["parameter_overrides"] = deepcopy(structured.parameter_overrides)
        self.context.set_conclusion(step.conclusion_field, conclusion)

    def _next_step_attempt(self, step_id: str) -> int:
        attempt = self._step_attempts.get(step_id, 0) + 1
        self._step_attempts[step_id] = attempt
        return attempt

    def _resolve_restored_candidate_selection(
        self,
        step: StepSpec,
        user_text: str,
        resume_messages: list[Message] | None,
    ) -> StepResult | None:
        """Revalidate an accepted choice saved before its deterministic result was consumed."""
        conclusion = self.context.get_conclusion(step.conclusion_field)
        if (
            step.ui_mode != "candidate_selection"
            or step.config.get("deterministic_structured_candidate_selection") is not True
            or not isinstance(conclusion, dict)
            or conclusion.get("status") != "awaiting_selection"
            or conclusion.get("user_input") != user_text
        ):
            return None
        options = conclusion.get("options")
        selected_index = self._infer_selected_index(user_text, options if isinstance(options, list) else [])
        if selected_index is None:
            return None
        self._retain_resumed_candidate_selection(step, conclusion, user_text)
        result = self._step_executor.finalize_completion_input_from_transcript(
            step,
            self.context,
            user_message=user_text,
            tool_input={"conclusion": {"status": "selected", "selected_candidate_index": selected_index}},
            resume_messages=resume_messages or [],
            rollback_targets=self.state_machine.completed_non_future_rollback_targets(),
            rollback_count=self.state_machine.rollback_count,
            max_rollbacks=self.state_machine.max_rollbacks,
        )
        return None if isinstance(result, CompletionValidationError) else result

    def _current_step_attempt(self, step_id: str) -> int:
        return self._step_attempts.get(step_id, 1)

    def _current_parent_attempt(self, step_id: str) -> dict[str, Any] | None:
        items = self._attempts.get("items")
        if not isinstance(items, dict):
            return None
        attempt_items = cast(dict[str, Any], items)
        active_attempt_id = self._execution.get("active_attempt_id") if isinstance(self._execution, dict) else None
        if isinstance(active_attempt_id, str):
            active = attempt_items.get(active_attempt_id)
            if isinstance(active, dict):
                active_data = cast(dict[str, Any], active)
                if active_data.get("step_id") == step_id:
                    return active_data
        for attempt in reversed(list(attempt_items.values())):
            if not isinstance(attempt, dict):
                continue
            attempt_data = cast(dict[str, Any], attempt)
            if attempt_data.get("scope") == "parent" and attempt_data.get("step_id") == step_id:
                return attempt_data
        return None

    @staticmethod
    def _prompt_context_from_agent_loop(
        agent_loop: Any,
        *,
        scope: str,
        step_id: str,
        initial_prompt: str | list[ContentBlock] = "",
        candidate_index: int | None = None,
        candidate_name: str = "",
        sub_pipeline_id: str = "",
    ) -> PromptContext:
        return PromptContext(
            scope=scope,
            step_id=step_id,
            system_prompt=agent_loop.system_prompt,
            messages=list(agent_loop.context_manager.get_context_messages()),
            agent_loop_session_id=str(getattr(agent_loop, "_session_id", "")),
            initial_prompt=_initial_prompt_text(initial_prompt),
            candidate_index=candidate_index,
            candidate_name=candidate_name,
            sub_pipeline_id=sub_pipeline_id,
        )

    async def run(
        self, user_input: str | list[ContentBlock] | PipelineUserInput
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        """Start the pipeline from the first step."""
        self._prompt_time.begin_turn()
        pipeline_started_at = self._observability.now()
        await execution_checkpoint()
        await self._start_mcp_reconnect_tasks()
        pipeline_input = normalize_pipeline_user_input(user_input)
        self._set_current_step_user_input(pipeline_input)
        try:
            await self._save_running(self.state_machine.current_step.step_id, reason="pipeline started")
        except PipelineStatePersistenceError as exc:
            yield self._persistence_failure_event(exc)
            return
        self._append_pipeline_session_meta_best_effort(
            {"type": "pipeline_init", "pipeline_type": self._loaded.name},
            operation="pipeline_init",
        )
        self._observability.pipeline_started(
            total_steps=self.state_machine.total_steps,
            step_names=list(self.state_machine._order),
        )
        yield PipelineEvent(
            type=PipelineEventType.PIPELINE_STARTED,
            step_id=None,
            timestamp=time.time(),
            data={
                "pipeline_type": self._loaded.name,
                "total_steps": self.state_machine.total_steps,
                "step_names": list(self.state_machine._order),
                # 公开根 history 是导出记录，不能替代私有 attempt 的恢复证明。
                # 首句仍随权威事件持久化，供原有恢复链还原（仅文本，不含图片）。
                "user_request": pipeline_input.display_text,
            },
        )
        mcp_status_event = self._mcp_status_event(force=True)
        if mcp_status_event is not None:
            yield mcp_status_event
        with self._observability.pipeline_run_span(total_steps=self.state_machine.total_steps) as pipeline_span:
            first_output_received = False
            async with aclosing(
                self._continue_from_current(**self._continue_input_kwargs(pipeline_input))
            ) as pipeline_events:
                async for event in pipeline_events:
                    if not first_output_received and _is_first_output_delta(event):
                        first_output_received = True
                        self._observability.record_user_time_to_first_token(pipeline_span, pipeline_started_at)
                    yield event

    async def resume(
        self, user_input: str | list[ContentBlock] | PipelineUserInput
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        """Resume after user input at a USER_INPUT_REQUIRED pause."""
        await self._start_mcp_reconnect_tasks()
        mcp_status_event = self._mcp_status_event(force=True)
        if mcp_status_event is not None:
            yield mcp_status_event
        if self.has_pending_pipeline_pause_confirmation():
            async with aclosing(self._continue_from_sidecar_with_input(user_input)) as pipeline_events:
                async for event in pipeline_events:
                    yield event
            return

        pipeline_input = normalize_pipeline_user_input(user_input)
        step = self.state_machine.current_step
        step_index = self.state_machine.current_step_index + 1
        step_attempt = self._current_step_attempt(step.step_id)
        current_conclusion = self.context.get_conclusion(step.conclusion_field) or {}
        if not isinstance(current_conclusion, dict):
            current_conclusion = {}
        waiting_options = self._waiting_input_options_by_step.get(step.step_id, [])
        if not waiting_options:
            restored_options = current_conclusion.get("options")
            if isinstance(restored_options, list):
                waiting_options = restored_options
        if step.ui_mode == "deployment_confirmation":
            pipeline_input = _normalize_deployment_confirmation_choice(pipeline_input, waiting_options)
        user_text = pipeline_input.display_text
        selected_index: int | None = None
        if step.ui_mode == "candidate_selection":
            selected_index = self._infer_selected_index(user_text, waiting_options)
            if selected_index is None and self._is_invalid_candidate_selection_payload(user_text, waiting_options):
                logger.debug(
                    "Pipeline candidate selection payload is invalid: step_id=%s option_count=%d",
                    step.step_id,
                    len(waiting_options),
                )
                self._observability.candidate_selection_rejected(
                    step_id=step.step_id,
                    step_attempt=step_attempt,
                    option_count=len(waiting_options),
                )
                yield PipelineEvent(
                    type=PipelineEventType.USER_INPUT_REQUIRED,
                    step_id=step.step_id,
                    timestamp=time.time(),
                    data={
                        "step_id": step.step_id,
                        "prompt": current_conclusion.get("user_prompt", "")
                        if isinstance(current_conclusion.get("user_prompt", ""), str)
                        else "",
                        "options": waiting_options,
                        "validation_error": "invalid_candidate_selection",
                    },
                )
                return
        if (
            step.ui_mode == "deployment_confirmation"
            and step.config.get("confirmation_accepts_parameter_overrides") is True
            and step.validate_structured_confirmation is not None
        ):
            validation_message = self._structured_confirmation_validation_message(step, current_conclusion, user_text)
            if validation_message:
                # The submitted parameters are illegal, so the step keeps its waiting input untouched: no
                # bookkeeping is popped, no state is saved and no model turn is spent.
                yield PipelineEvent(
                    type=PipelineEventType.USER_INPUT_REQUIRED,
                    step_id=step.step_id,
                    timestamp=time.time(),
                    data={
                        "step_id": step.step_id,
                        "prompt": current_conclusion.get("user_prompt", "")
                        if isinstance(current_conclusion.get("user_prompt", ""), str)
                        else "",
                        "options": waiting_options,
                        "validation_error": "invalid_deployment_parameters",
                        "validation_message": validation_message,
                    },
                )
                return
        if pipeline_input.acceptance is not None:
            pipeline_input.acceptance.accept()
        wait_started_at = self._waiting_input_started_at.pop(step.step_id, None)
        self._prompt_time.begin_turn()
        wait_duration_ms = self._observability.duration_ms(wait_started_at) if wait_started_at is not None else None
        self._waiting_input_options_by_step.pop(step.step_id, None)
        if step.ui_mode == "candidate_selection":
            self._retain_resumed_candidate_selection(step, current_conclusion, user_text)
        if step.config.get("deterministic_structured_confirmation") is True:
            # Step 2 receives the answer separately as ``user_message``. Persisting this runner-only
            # field would pollute the saved conclusion and violate its additionalProperties=false schema.
            current_conclusion.pop("user_input", None)
        else:
            current_conclusion["user_input"] = user_text
        self.context.set_conclusion(step.conclusion_field, current_conclusion)
        self._set_current_step_user_input(pipeline_input)

        confirmation_resume_messages: list[Message] | None = None
        resolved_step_result: StepResult | None = None
        if step.config.get("deterministic_structured_confirmation") is True:
            confirmation_resume_messages = self._resume_messages_for_current_parent_step(step.step_id)
            resolved_step_result = self._resolve_structured_deployment_confirmation(
                step,
                current_conclusion,
                user_text,
                confirmation_resume_messages,
            )
        elif step.config.get("deterministic_structured_candidate_selection") is True and selected_index is not None:
            confirmation_resume_messages = self._resume_messages_for_current_parent_step(step.step_id)
            finalized_selection = self._step_executor.finalize_completion_input_from_transcript(
                step,
                self.context,
                user_message=user_text,
                tool_input={"conclusion": {"status": "selected", "selected_candidate_index": selected_index}},
                resume_messages=confirmation_resume_messages,
                rollback_targets=self.state_machine.completed_non_future_rollback_targets(),
                rollback_count=self.state_machine.rollback_count,
                max_rollbacks=self.state_machine.max_rollbacks,
            )
            if not isinstance(finalized_selection, CompletionValidationError):
                resolved_step_result = finalized_selection
        try:
            await self._save_running(step.step_id, reason="user input received")
        except PipelineStatePersistenceError as exc:
            yield self._persistence_failure_event(exc)
            return
        self._observability.user_input_received(
            step_id=step.step_id,
            step_index=step_index,
            step_attempt=step_attempt,
            total_steps=self.state_machine.total_steps,
            ui_mode=step.ui_mode,
            user_input=user_text,
            wait_duration_ms=wait_duration_ms,
        )
        if step.ui_mode == "candidate_selection" and selected_index is not None:
            self._observability.selection_made(
                step_id=step.step_id,
                step_attempt=step_attempt,
                ui_mode=step.ui_mode,
                option_count=len(waiting_options),
                selected_index=selected_index,
                selected_value=user_text,
            )
        selection_observed = selected_index is not None

        yield PipelineEvent(
            type=PipelineEventType.USER_INPUT_RECEIVED,
            step_id=step.step_id,
            timestamp=time.time(),
            data=_user_input_received_data(
                pipeline_input,
                ui_mode=step.ui_mode,
                selected_index=selected_index,
                waiting_options=waiting_options,
            ),
        )

        if step.config.get("allow_empty_conclusion_on_resume") is True and resolved_step_result is None:
            # Consultation continues the latest dialogue, not the older transcript
            # prefix retained separately as authoritative plan/quote evidence.
            attempt = self._current_parent_attempt(step.step_id)
            if attempt is not None:
                history = self._load_repaired_resume_messages(attempt.get("transcript_id"))
                if history:
                    confirmation_resume_messages = history

        if confirmation_resume_messages is not None:
            continued = self._continue_from_current(
                **self._continue_input_kwargs(pipeline_input),
                resume_messages=confirmation_resume_messages,
                resolved_step_result=resolved_step_result,
                resume_waiting_step=True,
            )
        else:
            continued = self._continue_from_current(
                **self._continue_input_kwargs(pipeline_input),
                resume_waiting_step=True,
            )
        async with aclosing(continued) as pipeline_events:
            async for event in pipeline_events:
                if (
                    not selection_observed
                    and step.ui_mode == "candidate_selection"
                    and isinstance(event, PipelineEvent)
                    and event.type == PipelineEventType.STEP_COMPLETED
                    and event.step_id == step.step_id
                    and isinstance(event.data, dict)
                ):
                    conclusion = event.data.get("conclusion")
                    if isinstance(conclusion, dict):
                        resolved_index = conclusion.get("selected_candidate_index")
                        resolved_name = conclusion.get("selected_candidate_name")
                        if (
                            isinstance(resolved_index, int)
                            and not isinstance(resolved_index, bool)
                            and 0 <= resolved_index < len(waiting_options)
                        ):
                            selected_index = resolved_index
                        elif resolved_index is None and isinstance(resolved_name, str):
                            selected_index = self._infer_selected_index(resolved_name, waiting_options)
                        elif resolved_index is None and len(waiting_options) == 1:
                            selected_index = 0
                            resolved_name = self._option_display_value(waiting_options[0])
                        if selected_index is not None:
                            selected_value = self._option_display_value(waiting_options[selected_index])
                            self._observability.selection_made(
                                step_id=step.step_id,
                                step_attempt=step_attempt,
                                ui_mode=step.ui_mode,
                                option_count=len(waiting_options),
                                selected_index=selected_index,
                                selected_value=selected_value
                                or (resolved_name if isinstance(resolved_name, str) else user_text),
                            )
                            selection_observed = True
                yield event

    def _structured_confirmation_validation_message(
        self,
        step: StepSpec,
        current_conclusion: dict[str, Any],
        user_text: str,
    ) -> str:
        """Ask the step hook whether a structured confirmation payload may be resolved at all."""

        hook = step.validate_structured_confirmation
        if hook is None:
            return ""
        try:
            message = hook(
                conclusion=current_conclusion,
                user_message=user_text,
                cwd=self._cwd,
                config=step.config,
            )
        except Exception:  # pragma: no cover - a hook defect must not break the waiting step
            logger.warning("Structured confirmation pre-check failed: step_id=%s", step.step_id, exc_info=True)
            return ""
        if not isinstance(message, str) or not message.strip():
            return ""
        logger.info(
            "Structured confirmation rejected illegal parameters: step_id=%s reason_length=%d",
            step.step_id,
            len(message),
        )
        return message.strip()

    def _resolve_structured_deployment_confirmation(
        self,
        step: StepSpec,
        current_conclusion: dict[str, Any],
        user_text: str,
        resume_messages: list[Message],
    ) -> StepResult | None:
        """Resolve deterministic structured confirmation actions without asking the LLM."""

        structured = parse_deployment_confirmation(user_text)
        if structured is None or current_conclusion.get("status") != "awaiting_confirmation":
            return None

        if structured.action == "cancel":
            conclusion = {"status": "cancelled"}
        elif structured.action == "reselect":
            conclusion = {
                "status": "reselect_requested",
                "reselect_reason": user_text,
            }
        elif structured.action != "confirm":
            # Adjustments must still be interpreted, materialized, previewed and repriced by the step LLM.
            return None
        else:
            raw_current_overrides = current_conclusion.get("parameter_overrides")
            current_overrides = raw_current_overrides if isinstance(raw_current_overrides, dict) else {}
            if (
                structured.parameter_overrides_provided
                and structured.parameter_overrides != current_overrides
                and step.config.get("confirmation_accepts_parameter_overrides") is not True
            ):
                # Default semantics: changed parameters invalidate the quote, so the step LLM has to
                # re-materialize, re-preview and re-price before the user confirms again.
                return None

            conclusion = {"status": "confirmed"}
        tool_input: dict[str, Any] = {"conclusion": conclusion}
        finalized = self._step_executor.finalize_completion_input_from_transcript(
            step,
            self.context,
            user_message=user_text,
            tool_input=tool_input,
            resume_messages=resume_messages,
            rollback_targets=self.state_machine.completed_non_future_rollback_targets(),
            rollback_count=self.state_machine.rollback_count,
            max_rollbacks=self.state_machine.max_rollbacks,
        )
        if isinstance(finalized, CompletionValidationError):
            logger.info(
                "Structured deployment confirmation requires agent recovery: step_id=%s reason=%s",
                step.step_id,
                sanitize_strict_text(finalized.message),
            )
            return None
        return finalized

    async def resume_ask_user_question(
        self,
        answer: dict[str, str],
        *,
        tool_use_id: str,
        pending_input: dict[str, Any] | None = None,
        supplemental_input: str | list[ContentBlock] | PipelineUserInput | None = None,
        input_acceptance: PipelineInputAcceptance | None = None,
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        """Resume an in-step ask_user_question after process restart."""
        payload = {
            "selected_id": _string_answer_value(answer.get("selected_id")),
            "selected_label": _string_answer_value(answer.get("selected_label")),
            "free_text": _string_answer_value(answer.get("free_text")),
        }
        step = self.state_machine.current_step
        resume_messages = self._resume_messages_for_current_parent_step(step.step_id)
        expected_tool_use_id = _pending_ask_tool_use_id(pending_input, resume_messages)
        if expected_tool_use_id is not None and expected_tool_use_id != tool_use_id:
            raise ValueError(
                f"ask_user_question tool_use_id mismatch: expected {expected_tool_use_id!r}, got {tool_use_id!r}"
            )
        # ``repair_interrupted`` adds a synthetic error result for the paused
        # ask tool call.  Replace it with the user's real answer; keeping both
        # makes providers treat the ask as interrupted even though the answer
        # was durably accepted.
        resume_messages = _without_tool_result(resume_messages, tool_use_id)
        if input_acceptance is not None:
            input_acceptance.accept()
        self._prompt_time.begin_turn()
        self.acknowledge_pending_ask_user_question(tool_use_id)
        answer_text = payload["free_text"] or payload["selected_label"] or payload["selected_id"]
        if payload["selected_id"] and payload["free_text"]:
            answer_type = "option_and_free_text"
        elif payload["selected_id"]:
            answer_type = "option"
        elif payload["free_text"]:
            answer_type = "free_text"
        else:
            answer_type = "empty"
        options = pending_input.get("options") if isinstance(pending_input, dict) else None
        option_count = len(options) if isinstance(options, list) else 0
        step_index = self.state_machine.current_step_index + 1
        step_attempt = self._current_step_attempt(step.step_id)
        self._observability.user_input_received(
            step_id=step.step_id,
            step_index=step_index,
            step_attempt=step_attempt,
            total_steps=self.state_machine.total_steps,
            ui_mode=step.ui_mode,
            input_kind="ask_user_question",
            user_input=answer_text,
        )
        self._observability.question_answered(
            step_id=step.step_id,
            tool_call_id=tool_use_id,
            option_count=option_count,
            answer_type=answer_type,
        )
        await self._start_mcp_reconnect_tasks()
        mcp_status_event = self._mcp_status_event(force=True)
        if mcp_status_event is not None:
            yield mcp_status_event
        tool_result = ToolResultBlock(
            tool_use_id=tool_use_id,
            content=json.dumps(payload, ensure_ascii=False),
            is_error=False,
        )
        supplemental = normalize_pipeline_user_input(supplemental_input) if supplemental_input is not None else None
        if supplemental is not None and not supplemental.has_images:
            supplemental = None
        tool_result_message = Message(role="user", content=[tool_result])
        user_message: str | list[ContentBlock] | None = (
            supplemental.content if supplemental is not None else [tool_result]
        )
        candidate_index = _candidate_index_from_pending_input(pending_input)
        if candidate_index is not None:
            step = self.state_machine.current_step
            if step.step_type == PipelineStepType.PARALLEL_SUB_PIPELINE.value:
                previous = getattr(self, "_restored_ask_user_question", None)
                candidate_resume_messages = [tool_result_message] if supplemental is not None else None
                candidate_precompleted_tools = {"ask_user_question": payload}
                self._restored_ask_user_question = {
                    "candidate_index": candidate_index,
                    "user_message": user_message,
                    "resume_messages": candidate_resume_messages,
                    "precompleted_tools": candidate_precompleted_tools,
                }
                self._set_candidate_ask_user_question_resume_state(
                    candidate_index,
                    user_message=user_message,
                    resume_messages=candidate_resume_messages,
                    precompleted_tools=candidate_precompleted_tools,
                )
                try:
                    async with aclosing(self._continue_from_current(resume_running_step=True)) as pipeline_events:
                        async for event in pipeline_events:
                            yield event
                finally:
                    if previous is None:
                        if hasattr(self, "_restored_ask_user_question"):
                            delattr(self, "_restored_ask_user_question")
                    else:
                        self._restored_ask_user_question = previous
                return

        if supplemental is not None:
            async with aclosing(
                self._continue_from_current(
                    **self._continue_input_kwargs(supplemental),
                    resume_messages=[*resume_messages, tool_result_message],
                    precompleted_tools={"ask_user_question": payload},
                    resume_waiting_step=True,
                )
            ) as pipeline_events:
                async for event in pipeline_events:
                    yield event
            return

        # 把刚生成的 tool result 追加到包含原 ToolUse 的 resume_messages，而不是仅通过
        # precompleted_tools 注入：这样恢复时能重建带原始 question/options 的 guard record，
        # 用于把最终 conclusion 绑定到真实回答，同时不重复把 tool result 当作新 prompt。
        async with aclosing(
            self._continue_from_current(
                user_input=None,
                resume_messages=[*resume_messages, tool_result_message],
                precompleted_tools={"ask_user_question": payload},
                resume_waiting_step=True,
            )
        ) as pipeline_events:
            async for event in pipeline_events:
                yield event

    def _resume_messages_for_current_parent_step(self, step_id: str) -> list[Message]:
        attempt = self._current_parent_attempt(step_id)
        if attempt is not None:
            evidence = attempt.get("completion_evidence")
            source = evidence if isinstance(evidence, dict) else attempt
            resume_messages = self._load_repaired_resume_messages(source.get("transcript_id"))
            if resume_messages is not None:
                count = source.get("message_count")
                return list(resume_messages[:count] if isinstance(count, int) else resume_messages)
        if self._session_storage is None or not hasattr(self._session_storage, "load"):
            return []
        loaded = self._session_storage.load(self._cwd, self._session_id)
        return [message for message in loaded or [] if PIPELINE_USER_HISTORY_KEY not in message.metadata]

    def _get_state_for_judge(self) -> dict:
        """Build pipeline state summary for the interrupt judge."""
        steps_info = []
        for i, step in enumerate(self._loaded.steps):
            steps_info.append(
                {
                    "step_id": step.step_id,
                    "description": step.description,
                    "conclusion_field": step.conclusion_field,
                    "is_current": i == self.state_machine.current_step_index,
                }
            )

        conclusions = {}
        for step in self._loaded.steps:
            value = self.context.get_conclusion(step.conclusion_field)
            if value is not None:
                conclusions[step.conclusion_field] = value

        partial_output = ""
        current_step = self.state_machine.current_step
        active_candidates = getattr(self, "_active_candidates", {})
        if current_step.step_type == PipelineStepType.PARALLEL_SUB_PIPELINE.value and active_candidates:
            # P-I12: parent has no agent_loop during parallel execution; aggregate
            # each candidate's currently-streaming text (already kept in sync via
            # state["agent_loop"] = sub_executors[i].current_step_executor_agent_loop).
            parts = []
            for idx, cs in sorted(active_candidates.items()):
                loop = cs.get("agent_loop")
                if loop is not None and getattr(loop, "current_turn_text", ""):
                    parts.append(f"[Candidate {idx + 1}]: {loop.current_turn_text}")
            partial_output = "\n\n".join(parts)
        elif self._step_executor.current_agent_loop:
            partial_output = self._step_executor.current_agent_loop.current_turn_text

        state: dict = {
            "pipeline_name": self._loaded.name,
            "current_step_id": self.state_machine.current_step.step_id,
            "current_step_index": self.state_machine.current_step_index,
            "steps": steps_info,
            "conclusions": conclusions,
            "partial_output": partial_output,
        }

        seed = self._model_resume_seed()
        if seed is not None:
            from iac_code.agent.agent_loop import AgentLoop

            state["resume_messages"] = [
                AgentLoop._provider_message_from_api(message.to_api_format()) for message in seed.transcript.messages()
            ]

        candidate_states_by_index: dict[int, dict[str, Any]] = {}
        execution = getattr(self, "_execution", {}) or {}
        current_step_is_parallel = current_step.step_type == PipelineStepType.PARALLEL_SUB_PIPELINE.value
        execution_matches_current_parallel_step = (
            current_step_is_parallel
            and execution.get("kind") == "parallel_sub_pipeline"
            and execution.get("step_id") == current_step.step_id
        )

        if execution_matches_current_parallel_step:
            persisted_candidates = execution.get("candidates", {})
            if isinstance(persisted_candidates, dict):
                for raw_idx, candidate_state in persisted_candidates.items():
                    try:
                        idx = int(raw_idx)
                    except (TypeError, ValueError):
                        continue
                    if not isinstance(candidate_state, dict):
                        continue
                    candidate = candidate_state.get("candidate")
                    name = candidate_state.get("name", "")
                    if not name:
                        if isinstance(candidate, dict):
                            name = candidate.get("name", "")
                        elif candidate is not None:
                            name = str(candidate)
                    state_entry = {
                        "index": idx,
                        "name": name or "",
                        "current_sub_step": candidate_state.get("current_sub_step", ""),
                    }
                    if "status" in candidate_state:
                        state_entry["status"] = candidate_state["status"]
                    candidate_states_by_index[idx] = state_entry

        for raw_idx, candidate_state in active_candidates.items():
            try:
                idx = int(raw_idx)
            except (TypeError, ValueError):
                continue
            state_entry = {
                "index": idx,
                "name": candidate_state.get("name", ""),
                "current_sub_step": candidate_state.get("current_sub_step", ""),
            }
            if "status" in candidate_state:
                state_entry["status"] = candidate_state["status"]
            candidate_states_by_index[idx] = state_entry

        if candidate_states_by_index:
            state["candidate_states"] = [candidate_states_by_index[idx] for idx in sorted(candidate_states_by_index)]

            sub_pipeline_name = getattr(current_step, "sub_pipeline_name", None)
            if not isinstance(sub_pipeline_name, str) and execution_matches_current_parallel_step:
                sub_pipeline_name = execution.get("sub_pipeline_name")
            if isinstance(sub_pipeline_name, str) and sub_pipeline_name in self._loaded.sub_pipelines:
                sub_spec = self._loaded.sub_pipelines[sub_pipeline_name]
                state["sub_pipeline_steps"] = [
                    {"step_id": s.step_id, "description": s.description} for s in sub_spec.steps
                ]

        return state

    async def handle_user_interrupt(self, message: str | list[ContentBlock] | PipelineUserInput) -> InterruptVerdict:
        """Engine-layer interrupt entry point. All clients call this uniformly."""

        pipeline_input = normalize_pipeline_user_input(message)
        judge_input: str | PipelineUserInput = (
            pipeline_input if pipeline_input.has_images else pipeline_input.display_text
        )
        verdict = await self._interrupt_controller.judge(judge_input)

        if self._is_judgment_error_verdict(verdict):
            return self._apply_interrupt_judge_failure_policy(verdict)

        self._prompt_time.begin_turn()

        acceptance = pipeline_input.acceptance
        if acceptance is not None:
            acceptance.qualify_interrupt()
        if verdict.action == "supplement":
            injected = self._inject_supplement(verdict, pipeline_input.content, acceptance=acceptance)
            if not injected:
                current_step = getattr(self.state_machine, "current_step", None)
                step_config = getattr(current_step, "config", {})
                fallback = step_config.get("supplement_injection_failure") if isinstance(step_config, dict) else None
                if fallback == "hard_interrupt":
                    step_id = getattr(current_step, "step_id", None)
                    rollback_context = verdict.rollback_context or verdict.reason
                    active_input = getattr(self, "_current_step_user_input", None)
                    if isinstance(active_input, str) and active_input.strip():
                        rollback_context = (
                            "Continue the original deployment request below and apply the latest user supplement "
                            "as an authoritative constraint.\n\n"
                            f"Original request:\n{active_input}\n\n"
                            f"Interrupt classification:\n{rollback_context}"
                        )
                    verdict = replace(
                        verdict,
                        action="hard_interrupt",
                        rollback_target=step_id,
                        rollback_context=rollback_context,
                        reason=(
                            "supplement injection unavailable; restarting current step so the input is preserved: "
                            f"{verdict.reason}"
                        ),
                    )
                else:
                    # Don't silently lose the user's message — flag it via reason
                    # prefix so the UI can render a clear "supplement was dropped"
                    # warning instead of the misleading "已补充" feedback.
                    verdict = replace(
                        verdict,
                        reason=f"supplement_dropped (target={verdict.supplement_target}): {verdict.reason}",
                    )

        return verdict

    def _apply_interrupt_judge_failure_policy(self, verdict: InterruptVerdict) -> InterruptVerdict:
        current_step = getattr(self.state_machine, "current_step", None)
        step_id = getattr(current_step, "step_id", "")
        policy = getattr(current_step, "interrupt_judge_failure", "continue")
        if policy == "pause":
            self.pause_agent_loops()
            return replace(
                verdict,
                paused=True,
                reason=(
                    f"judge failed while executing side-effect step {step_id!r}; "
                    f"pipeline paused for safety. {verdict.reason}"
                ),
            )
        if policy == "hard_interrupt":
            return replace(
                verdict,
                action="hard_interrupt",
                rollback_target=step_id or verdict.rollback_target,
                rollback_context=(
                    f"Interrupt judge failed while executing side-effect step {step_id!r}; "
                    "restart this step for safety."
                ),
                reason=f"judge failed; applying hard interrupt for safety. {verdict.reason}",
            )
        return verdict

    def pause_agent_loops(self) -> None:
        """Freeze all AgentLoops in this pipeline at their next turn boundary.

        Idempotent: calling on an already-paused pipeline is a no-op.
        """
        self._agent_pause_event.clear()

    def resume_agent_loops(self) -> None:
        """Release any AgentLoops parked on the pause checkpoint.

        Idempotent: calling on a non-paused pipeline is a no-op.
        """
        self._agent_pause_event.set()

    @staticmethod
    def _input_for_interrupt_verdict(
        verdict: InterruptVerdict,
        source_input: str | list[ContentBlock] | PipelineUserInput | None,
        *,
        fallback_to_reason: bool = False,
    ) -> PipelineUserInput | None:
        source = normalize_pipeline_user_input(source_input) if source_input is not None else None
        rollback_context = (
            _rollback_context_for_interrupt_verdict(verdict) if fallback_to_reason else (verdict.rollback_context or "")
        )
        if source is None:
            return normalize_pipeline_user_input(rollback_context) if rollback_context else None
        if rollback_context:
            return source.with_prepended_text(rollback_context)
        return source

    def apply_hard_interrupt(
        self,
        verdict: InterruptVerdict,
        *,
        source_input: str | list[ContentBlock] | PipelineUserInput | None = None,
    ) -> bool:
        """Execute state rollback after hard interrupt.

        Returns True if a parent-level rollback was performed (caller should
        restart the pipeline stream), False if a candidate-level restart was
        scheduled (parallel step continues).
        """
        self._last_applied_interrupt_verdict = None
        if getattr(self.state_machine, "is_complete", False) is True:
            logger.warning(
                "Cannot apply hard interrupt to completed pipeline (pipeline=%s, session_id=%s)",
                self._loaded.name,
                getattr(self, "_session_id", ""),
            )
            self._rollback_context = None
            self._rollback_input = None
            return False

        target = verdict.rollback_target or self.state_machine.current_step.step_id
        from_step = self.state_machine.current_step.step_id

        is_candidate_restart = False
        candidate_sub_spec = None
        if verdict.candidate_scope is not None:
            current_step = self.state_machine.current_step
            if current_step.sub_pipeline_name:
                sub_spec = self._loaded.sub_pipelines.get(current_step.sub_pipeline_name)
                if sub_spec:
                    candidate_sub_spec = sub_spec
                    sub_step_ids = {s.step_id for s in sub_spec.steps}
                    if target in sub_step_ids:
                        is_candidate_restart = True

        # A candidate-level restart can only revive candidates that are still
        # running (present in _active_candidates, or persisted as running after
        # sidecar restore). If any requested candidate has already completed —
        # scope="all" with partial completion, or scope="candidate:N" where N finished — candidate restart would
        # silently drop it (the completed one keeps its stale conclusion).
        # Escalate to a parent rollback so the whole parallel step re-runs.
        # Note: there is a benign race — between a cancelled task's finally
        # (which pop()s from _active_candidates) and its replacement's body
        # (which re-adds), a requested index can momentarily look completed.
        # The failure mode is over-escalation (parent rollback ⊇ candidate
        # restart), so correctness is preserved.
        if is_candidate_restart:
            requested = self._requested_candidate_indices(verdict.candidate_scope)
            if not requested or any(not self._candidate_is_running_for_interrupt(idx) for idx in requested):
                is_candidate_restart = False
                target = self.state_machine.current_step.step_id
            elif (
                target
                and candidate_sub_spec
                and any(
                    not self._candidate_target_is_non_future_for_interrupt(idx, candidate_sub_spec.steps, target)
                    for idx in requested
                )
            ):
                is_candidate_restart = False
                target = self.state_machine.current_step.step_id

        if is_candidate_restart:
            source = normalize_pipeline_user_input(source_input)
            if source.acceptance is not None and source.acceptance.interrupt_qualified:
                source.acceptance.accept()
            if source_input is None:
                self._schedule_candidate_restart(verdict)
            else:
                self._schedule_candidate_restart(verdict, source_input=source_input)
            self._emit_hard_interrupt_telemetry(
                rollback_scope="candidate",
                from_step=from_step,
                to_step=target,
                candidate_scope=verdict.candidate_scope,
                rollback_reason=verdict.reason,
            )
            self._last_applied_interrupt_verdict = verdict
            return False

        source = normalize_pipeline_user_input(source_input)
        if source.acceptance is not None and source.acceptance.interrupt_qualified:
            accepted_target, _ = self._can_interrupt_rollback_to(target)
            if not accepted_target:
                accepted_target, _ = self._can_interrupt_rollback_to(self.state_machine.current_step.step_id)
            if accepted_target:
                # No cancellation, restart clearing, or rollback may consume
                # this accepted request until its public history is durable.
                source.acceptance.accept()

        # Cancelled tasks are cleaned up by _execute_parallel_sub_pipeline's
        # try/finally when the generator is aclose()'d; no need to await here.
        self._cancel_active_candidates(reason="hard_interrupt_parent_rollback")
        # Drop any candidate restarts staged by an earlier interrupt so they
        # don't leak across this parent rollback into the next parallel step.
        self._pending_candidate_restarts.clear()
        original_target: str | None = None
        original_validation_error: str | None = None
        ok, validation_error = self._can_interrupt_rollback_to(target)
        if not ok:
            logger.warning(
                "Invalid hard interrupt rollback target %r for step %s: %s",
                target,
                self.state_machine.current_step.step_id,
                validation_error,
            )
            original_target = target
            original_validation_error = validation_error
            target = self.state_machine.current_step.step_id
            fallback_reason = (
                f"invalid rollback target {original_target!r}; "
                f"falling back to current step {target!r}: {verdict.reason}"
            )
            ok, validation_error = self._can_interrupt_rollback_to(target)
            if not ok:
                logger.warning("Cannot apply hard interrupt fallback target %r: %s", target, validation_error)
                self._save_failed_sync(from_step, fallback_reason)
                self._rollback_context = None
                self._rollback_input = None
                return False
            verdict = replace(verdict, rollback_target=target, reason=fallback_reason)

        cleanup_from_step = self.state_machine.current_step
        source = normalize_pipeline_user_input(source_input)
        if source.acceptance is not None and source.acceptance.interrupt_qualified:
            source.acceptance.accept()
        self.state_machine.interrupt_rollback(target, verdict.reason)
        # A committed parent rollback replaces the attempt that owns this seed.
        self._canceled_model_resume_seed = None
        current_attempt_id = self._execution.get("active_attempt_id")
        self._mark_attempt_status(current_attempt_id, "discarded")
        self._create_parent_attempt(target)
        target_field = next((s.conclusion_field for s in self._loaded.steps if s.step_id == target), None)
        if target_field:
            self.context.mark_stale(target_field)
        rollback_input = self._input_for_interrupt_verdict(verdict, source_input, fallback_to_reason=True)
        self._rollback_context = rollback_input.display_text if rollback_input is not None else None
        self._rollback_input = rollback_input.content if rollback_input is not None else None
        self._set_current_step_user_input(rollback_input)
        self._mark_rollback_cleanup_required(
            cleanup_from_step,
            target,
            verdict.reason,
            from_attempt_id=current_attempt_id if isinstance(current_attempt_id, str) else None,
        )
        self._save_rollback_sync(from_step, target, verdict.reason)
        hard_interrupt_attrs = {
            "rollback_scope": "parent",
            "from_step": from_step,
            "to_step": target,
            "candidate_scope": verdict.candidate_scope,
            "rollback_reason": verdict.reason,
        }
        if original_target is not None:
            hard_interrupt_attrs.update(
                original_target=original_target,
                fallback_target=target,
                validation_error=original_validation_error,
            )
        self._emit_hard_interrupt_telemetry(**hard_interrupt_attrs)
        self._last_applied_interrupt_verdict = verdict
        return True

    def _emit_hard_interrupt_telemetry(self, **attrs: Any) -> None:
        observability = getattr(self, "_observability", None)
        if observability is None:
            return
        observability.hard_interrupt(**attrs)

    def _cancel_candidate_task(
        self,
        idx: int,
        state: dict[str, Any],
        *,
        reason: str,
        parent_step_id: str | None = None,
    ) -> asyncio.Task | None:
        """Cancel one active candidate task and emit cancellation observability once."""
        task = state.get("task")
        if not task or task.done():
            return None

        parent_step_id = parent_step_id or self.state_machine.current_step.step_id
        candidate_name = state.get("name", "")
        if not state.get("_candidate_cancelled_observed", False):
            state["_candidate_cancelled_observed"] = True
            self._observability.candidate_cancelled(
                parent_step_id=parent_step_id,
                candidate_index=idx,
                candidate_name=candidate_name,
                reason=reason,
            )
            log_candidate_name = _strict_log_value(candidate_name)
            logger.info(
                (
                    "Pipeline candidate cancelled: pipeline=%s session_id=%s parent_step_id=%s "
                    "candidate_index=%d candidate_name=%s reason=%s"
                ),
                self._loaded.name,
                self._session_id,
                parent_step_id,
                idx,
                log_candidate_name,
                reason,
                extra={
                    "pipeline": self._loaded.name,
                    "session_id": self._session_id,
                    "parent_step_id": parent_step_id,
                    "candidate_index": idx,
                    "candidate_name": log_candidate_name,
                    "reason": reason,
                },
            )
        task.cancel()
        return task

    def _cancel_active_candidates(self, reason: str = "cancelled") -> list[asyncio.Task]:
        """Cancel all running candidate tasks and clear tracking dict.

        Returns the list of cancelled tasks so callers in async context
        can ``await asyncio.gather(*tasks, return_exceptions=True)`` to
        ensure their finally-blocks complete before new work starts.
        """
        cancelled: list[asyncio.Task] = []
        parent_step_id = self.state_machine.current_step.step_id
        for idx, state in list(self._active_candidates.items()):
            task = self._cancel_candidate_task(idx, state, reason=reason, parent_step_id=parent_step_id)
            if task is not None:
                cancelled.append(task)
        # Eagerly clear so callers see an empty dict immediately; the per-task
        # finally-clause pop()s become harmless no-ops via pop(i, None).
        self._active_candidates.clear()
        return cancelled

    def continue_after_interrupt(self) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        """Create a new event stream after interrupt rollback."""
        rollback_input = self._rollback_input
        context = self._rollback_context
        self._rollback_input = None
        self._rollback_context = None
        if rollback_input is not None:
            kwargs: dict[str, Any] = {"user_input": rollback_input}
            if not isinstance(rollback_input, str) or context != rollback_input:
                kwargs["user_input_display_text"] = context
            return self._continue_from_current(**kwargs)
        return self._continue_from_current(user_input=context)

    @staticmethod
    def _try_inject_into_agent_loop(
        agent_loop: object | None, message: PipelineInputContent, acceptance: PipelineInputAcceptance | None = None
    ) -> bool:
        if agent_loop is None:
            return False

        if acceptance is not None:
            if not acceptance.can_accept:
                return False
            from iac_code.agent.agent_loop import AgentLoop

            if type(agent_loop) is AgentLoop:
                if not agent_loop.can_accept_injected_user_message:
                    return False
                acceptance.accept()

        if inspect.getattr_static(agent_loop, "try_inject_user_message", None) is not None:
            try_inject = getattr(agent_loop, "try_inject_user_message", None)
            if callable(try_inject):
                return try_inject(message) is not False

        can_accept = getattr(agent_loop, "can_accept_injected_user_message", True)
        if can_accept is False:
            return False

        inject = getattr(agent_loop, "inject_user_message", None)
        if not callable(inject):
            return False
        inject(message)
        return True

    def _inject_supplement(
        self,
        verdict: InterruptVerdict,
        message: PipelineInputContent,
        *,
        acceptance: PipelineInputAcceptance | None = None,
    ) -> bool:
        """Inject supplement message into the correct AgentLoop.

        Returns True if the message was injected into at least one AgentLoop,
        False if there was no eligible target (e.g. parallel mode with
        supplement_target=None — parent has no AgentLoop while candidates run).
        Caller can use the return value to surface a clear error rather than
        silently dropping the user's input.
        """
        if verdict.supplement_target is None:
            # P-I19: in parallel mode, parent has no agent_loop. Broadcast to all
            # active candidates (equivalent to supplement_target="all").
            is_parallel = (
                self._active_candidates
                and self.state_machine.current_step.step_type == PipelineStepType.PARALLEL_SUB_PIPELINE.value
            )
            if is_parallel:
                injected = False
                for state in list(self._active_candidates.values()):
                    al = state.get("agent_loop")
                    if self._try_inject_into_agent_loop(al, message, acceptance):
                        injected = True
                return injected
            agent_loop = self._step_executor.current_agent_loop
            return self._try_inject_into_agent_loop(agent_loop, message, acceptance)
        if verdict.supplement_target == "all":
            injected = False
            for state in list(self._active_candidates.values()):
                al = state.get("agent_loop")
                if self._try_inject_into_agent_loop(al, message, acceptance):
                    injected = True
            return injected
        target = verdict.supplement_target
        idx = self._candidate_index_from_target(target)
        if idx is not None:
            state = self._active_candidates.get(idx)
            if state:
                al = state.get("agent_loop")
                return self._try_inject_into_agent_loop(al, message, acceptance)
        return False

    @staticmethod
    def _candidate_target_from_pending_question_envelope(envelope: dict[str, Any] | None) -> str | None:
        if not isinstance(envelope, dict):
            return None
        candidate = envelope.get("candidate")
        if not isinstance(candidate, dict):
            return None
        for key in ("index", "candidateIndex", "candidate_index"):
            value = candidate.get(key)
            if isinstance(value, int):
                return f"candidate:{value}"
            if isinstance(value, str):
                try:
                    return f"candidate:{int(value)}"
                except ValueError:
                    continue
        return None

    def inject_pending_question_supplement(
        self,
        message: PipelineInputContent,
        *,
        envelope: dict[str, Any] | None = None,
        input_acceptance: PipelineInputAcceptance | None = None,
    ) -> bool:
        """Inject image/text supplied alongside an active ask_user_question answer."""
        target = self._candidate_target_from_pending_question_envelope(envelope)
        verdict = InterruptVerdict(
            action="supplement",
            reason="ask_user_question supplemental input",
            supplement_target=target,
        )
        return self._inject_supplement(verdict, message, acceptance=input_acceptance)

    @staticmethod
    def _candidate_index_from_target(target: str | None) -> int | None:
        if not target or not (target.startswith("candidate:") or target.startswith("candidate_index:")):
            return None
        try:
            return int(target.split(":", 1)[1])
        except (ValueError, IndexError):
            return None

    def _candidate_execution_state_for_resume(self, candidate_index: int) -> dict[str, Any] | None:
        execution = getattr(self, "_execution", None)
        if not isinstance(execution, dict):
            return None
        candidates = execution.get("candidates")
        if not isinstance(candidates, dict):
            return None
        for key in (str(candidate_index), candidate_index):
            state = candidates.get(key)
            if isinstance(state, dict):
                return state
        return None

    def _set_candidate_ask_user_question_resume_state(
        self,
        candidate_index: int,
        *,
        user_message: PipelineInputContent,
        resume_messages: list[Message] | None,
        precompleted_tools: dict[str, dict[str, Any]] | None,
    ) -> None:
        execution = self._execution if isinstance(self._execution, dict) else {}
        candidates = execution.setdefault("candidates", {})
        if not isinstance(candidates, dict):
            candidates = {}
            execution["candidates"] = candidates
        state = candidates.setdefault(str(candidate_index), {})
        if not isinstance(state, dict):
            state = {}
            candidates[str(candidate_index)] = state
        state[_PENDING_ASK_USER_QUESTION_RESUME_KEY] = _serialize_ask_user_question_resume_state(
            user_message=user_message,
            resume_messages=resume_messages,
            precompleted_tools=precompleted_tools,
        )
        self._execution = execution

    def _candidate_ask_user_question_resume_state(self, candidate_index: int) -> dict[str, Any] | None:
        restored_ask = getattr(self, "_restored_ask_user_question", None)
        if isinstance(restored_ask, dict) and restored_ask.get("candidate_index") == candidate_index:
            return restored_ask
        active_state = getattr(self, "_active_candidates", {}).get(candidate_index)
        if isinstance(active_state, dict):
            restored = _deserialize_ask_user_question_resume_state(
                active_state.get(_PENDING_ASK_USER_QUESTION_RESUME_KEY)
            )
            if restored is not None:
                return restored
        state = self._candidate_execution_state_for_resume(candidate_index)
        if state is None:
            return None
        return _deserialize_ask_user_question_resume_state(state.get(_PENDING_ASK_USER_QUESTION_RESUME_KEY))

    def _candidate_user_message_for_restored_supplement(
        self,
        candidate_index: int,
        default_message: str | list[ContentBlock] | None,
    ) -> str | list[ContentBlock] | None:
        restored_supplement = getattr(self, "_restored_supplement", None)
        if not restored_supplement:
            return default_message
        message = restored_supplement.get("message")
        target = restored_supplement.get("target")
        if target in (None, "", "all"):
            return message
        return message if self._candidate_index_from_target(target) == candidate_index else None

    def _candidate_user_message_for_restored_ask_user_question(
        self,
        candidate_index: int,
    ) -> list[ContentBlock] | None:
        restored_ask = self._candidate_ask_user_question_resume_state(candidate_index)
        user_message = restored_ask.get("user_message") if restored_ask is not None else None
        return user_message if isinstance(user_message, list) else None

    def _candidate_resume_messages_for_restored_ask_user_question(
        self,
        candidate_index: int,
    ) -> list[Message] | None:
        restored_ask = self._candidate_ask_user_question_resume_state(candidate_index)
        resume_messages = restored_ask.get("resume_messages") if restored_ask is not None else None
        return resume_messages if isinstance(resume_messages, list) else None

    def _candidate_precompleted_tools_for_restored_ask_user_question(
        self,
        candidate_index: int,
    ) -> dict[str, dict[str, Any]] | None:
        restored_ask = self._candidate_ask_user_question_resume_state(candidate_index)
        precompleted_tools = restored_ask.get("precompleted_tools") if restored_ask is not None else None
        return precompleted_tools if isinstance(precompleted_tools, dict) else None

    def _candidate_resource_selection_checkpoint(self, candidate_index: int) -> dict[str, Any] | None:
        restored = getattr(self, "_restored_candidate_resource_selection", None)
        if not isinstance(restored, dict) or restored.get("candidate_index") != candidate_index:
            return None
        checkpoint = restored.get("checkpoint")
        return checkpoint if isinstance(checkpoint, dict) else None

    def _requested_candidate_indices(self, scope: str | None) -> list[int]:
        """Resolve a candidate_scope verdict to concrete candidate indices.

        ``"all"`` expands to every candidate of the in-flight parallel step
        (``range(_parallel_candidates_total)``), ``"candidate:N"`` to ``[N]``.
        Returns an empty list for ``None`` or malformed scopes — callers treat
        that as "cannot serve at candidate level".
        """
        if scope == "all":
            if self._parallel_candidates_total:
                return list(range(self._parallel_candidates_total))
            return self._persisted_parallel_candidate_indices()
        idx = self._candidate_index_from_target(scope)
        if idx is not None:
            return [idx]
        return []

    def _candidate_target_is_non_future_for_interrupt(
        self,
        candidate_index: int,
        sub_steps: list[Any],
        target_step_id: str,
    ) -> bool:
        step_ids = [step.step_id for step in sub_steps]
        if target_step_id not in step_ids:
            return False
        state = self._active_candidates.get(candidate_index)
        if state is None:
            state = self._persisted_parallel_candidate_state(candidate_index)
        if not isinstance(state, dict):
            return False
        current_index = self._candidate_current_sub_step_index(state, step_ids)
        if current_index is None:
            return False
        return step_ids.index(target_step_id) <= current_index

    def _candidate_current_sub_step_index(self, state: dict[str, Any], step_ids: list[str]) -> int | None:
        state_machine_snapshot = state.get("state_machine")
        if isinstance(state_machine_snapshot, dict):
            current_index = state_machine_snapshot.get("current_index")
            if isinstance(current_index, int) and 0 <= current_index < len(step_ids):
                return current_index

        current_index = state.get("current_index")
        if isinstance(current_index, int) and 0 <= current_index < len(step_ids):
            return current_index

        current_sub_step = state.get("current_sub_step")
        if isinstance(current_sub_step, str) and current_sub_step in step_ids:
            return step_ids.index(current_sub_step)

        return None

    def _schedule_candidate_restart(
        self,
        verdict: InterruptVerdict,
        *,
        source_input: str | list[ContentBlock] | PipelineUserInput | None = None,
    ) -> None:
        """Cancel specified candidate(s) and schedule restart."""
        target_step = verdict.rollback_target
        indices = self._requested_candidate_indices(verdict.candidate_scope)
        current_step = self.state_machine.current_step
        sub_spec = self._loaded.sub_pipelines.get(current_step.sub_pipeline_name or "")
        rollback_input = self._input_for_interrupt_verdict(verdict, source_input)

        for idx in indices:
            state = self._active_candidates.get(idx)
            if state is None:
                state = self._persisted_parallel_candidate_state(idx)
            if state is None:
                continue
            preserved, preserved_step_conclusions = self._preserved_candidate_conclusions(
                sub_spec,
                state,
                target_step,
            )
            self._pending_candidate_restarts[idx] = RestartInfo(
                start_from_step=target_step,
                preserved_conclusions=preserved,
                preserved_step_conclusions=preserved_step_conclusions,
                rollback_context=rollback_input.display_text
                if rollback_input is not None
                else verdict.rollback_context,
                rollback_input=rollback_input.content if rollback_input is not None else None,
            )
            if target_step and sub_spec:
                sub_pipeline_id = state.get("sub_pipeline_id") or f"{sub_spec.name}_candidate_{idx}"
                old_attempt_id = state.get("active_attempt_id")
                if old_attempt_id is None:
                    old_attempt_id = self._execution.get("candidates", {}).get(str(idx), {}).get("active_attempt_id")
                self._mark_attempt_status(old_attempt_id, "discarded")
                new_attempt = self._create_sub_step_attempt(
                    parent_step_id=current_step.step_id,
                    candidate_index=idx,
                    sub_pipeline_id=sub_pipeline_id,
                    sub_step_id=target_step,
                )
                state_machine_snapshot = state.get("state_machine")
                if isinstance(state_machine_snapshot, dict):
                    sub_state_machine = StateMachine.from_snapshot(
                        state_machine_snapshot,
                        sub_spec.steps,
                        max_rollbacks=sub_spec.max_rollbacks,
                    )
                else:
                    sub_state_machine = StateMachine(sub_spec.steps, sub_spec.max_rollbacks)
                sub_state_machine.jump_to(target_step)
                context_snapshot = state.get("context")
                if not isinstance(context_snapshot, dict):
                    context_snapshot = {}
                target_index = next((i for i, step in enumerate(sub_spec.steps) if step.step_id == target_step), None)
                if target_index is not None and context_snapshot:
                    field_names = ["candidate"] + [s.conclusion_field for s in sub_spec.steps]
                    for parent_field in sub_spec.context_fields_from_parent:
                        if parent_field not in field_names:
                            field_names.append(parent_field)
                    sub_context = PipelineContext.from_snapshot(
                        context_snapshot,
                        {name: [] for name in field_names},
                    )
                    for field_name, value in preserved.items():
                        if field_name in field_names:
                            sub_context.set_conclusion(field_name, value)
                    for stale_step in sub_spec.steps[target_index:]:
                        sub_context.mark_stale(stale_step.conclusion_field)
                    context_snapshot = sub_context.to_snapshot()
                pending_restart: dict[str, Any] = {
                    "start_from_step": target_step,
                    "preserved_conclusions": preserved,
                    "rollback_context": rollback_input.display_text
                    if rollback_input is not None
                    else verdict.rollback_context,
                }
                if preserved_step_conclusions:
                    pending_restart["preserved_step_conclusions"] = preserved_step_conclusions
                if rollback_input is not None and rollback_input.has_images:
                    pending_restart["rollback_input"] = _serialize_pipeline_input_content(rollback_input.content)
                entry = {
                    "status": "running",
                    "candidate": state.get("candidate", state.get("raw_candidate", {})),
                    "sub_pipeline_id": sub_pipeline_id,
                    "state_machine": sub_state_machine.to_snapshot(),
                    "context": context_snapshot,
                    "current_sub_step": target_step,
                    "current_index": sub_state_machine.current_step_index,
                    "active_attempt_id": new_attempt["attempt_id"],
                    "transcript_id": new_attempt["transcript_id"],
                    "conclusions": preserved,
                    "step_conclusions": preserved_step_conclusions,
                    "pending_restart": pending_restart,
                }
                existing_candidate = self._execution.get("candidates", {}).get(str(idx), {}).get("candidate")
                if existing_candidate is not None:
                    entry["candidate"] = existing_candidate
                self._execution.setdefault("candidates", {})[str(idx)] = entry
                self._save_running_sync(current_step.step_id, reason="candidate restart scheduled")
            task = state.get("task")
            if task and not task.done():
                self._cancel_candidate_task(idx, state, reason="candidate_restart")

    def _conclusion_is_before_step(self, conclusion_field: str, step_id: str | None) -> bool:
        """Check if a conclusion field belongs to a step before the given step_id in sub-pipeline."""
        if step_id is None:
            return False
        current_step = self.state_machine.current_step
        if not current_step.sub_pipeline_name:
            return False
        sub_spec = self._loaded.sub_pipelines.get(current_step.sub_pipeline_name)
        if not sub_spec:
            return False
        step_ids = [s.step_id for s in sub_spec.steps]
        if step_id not in step_ids:
            return False
        target_index = step_ids.index(step_id)
        writer_indices = [idx for idx, step in enumerate(sub_spec.steps) if step.conclusion_field == conclusion_field]
        return bool(writer_indices) and max(writer_indices) < target_index

    def _preserved_candidate_conclusions(
        self,
        sub_spec: Any,
        state: dict[str, Any],
        target_step: str | None,
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        if sub_spec is None or target_step is None:
            return {}, {}
        step_conclusions = state.get("step_conclusions")
        if isinstance(step_conclusions, dict):
            preserved_step_conclusions = self._step_conclusions_before_step(
                sub_spec,
                target_step,
                step_conclusions,
            )
            return (
                self._field_conclusions_from_step_conclusions(sub_spec, preserved_step_conclusions),
                preserved_step_conclusions,
            )
        conclusions = state.get("conclusions")
        if not isinstance(conclusions, dict):
            return {}, {}
        preserved = {
            field: value for field, value in conclusions.items() if self._conclusion_is_before_step(field, target_step)
        }
        return preserved, self._infer_legacy_step_conclusions(sub_spec, preserved)

    def _step_conclusions_before_step(
        self,
        sub_spec: Any,
        target_step: str,
        step_conclusions: dict[str, Any],
    ) -> dict[str, Any]:
        step_ids = [step.step_id for step in sub_spec.steps]
        if target_step not in step_ids:
            return {}
        target_index = step_ids.index(target_step)
        return {
            step.step_id: step_conclusions[step.step_id]
            for step in sub_spec.steps[:target_index]
            if step.step_id in step_conclusions
        }

    @staticmethod
    def _field_conclusions_from_step_conclusions(
        sub_spec: Any,
        step_conclusions: dict[str, Any],
    ) -> dict[str, Any]:
        conclusions: dict[str, Any] = {}
        for step in sub_spec.steps:
            if step.step_id in step_conclusions:
                conclusions[step.conclusion_field] = step_conclusions[step.step_id]
        return conclusions

    @staticmethod
    def _infer_legacy_step_conclusions(sub_spec: Any, conclusions: dict[str, Any]) -> dict[str, Any]:
        step_conclusions: dict[str, Any] = {}
        for conclusion_field, value in conclusions.items():
            writers = [step for step in sub_spec.steps if step.conclusion_field == conclusion_field]
            if len(writers) == 1:
                step_conclusions[writers[0].step_id] = value
        return step_conclusions

    async def _continue_from_current(
        self,
        user_input: str | list[ContentBlock] | None = None,
        *,
        user_input_display_text: str | None = None,
        resume_messages: list[Message] | None = None,
        precompleted_tools: dict[str, dict[str, Any]] | None = None,
        resolved_step_result: StepResult | None = None,
        resume_waiting_step: bool = False,
        resume_running_step: bool = False,
        permission_checkpoint: dict[str, Any] | None = None,
        resource_selection_checkpoint: dict[str, Any] | None = None,
    ) -> AsyncGenerator[StreamEvent | PipelineEvent | StepResult, None]:
        model_resume_seed = self._model_resume_seed(consume=True)
        is_first_step = True
        terminal_pipeline_telemetry_emitted = False
        terminal_backup_completed = False
        step_result: StepResult | None = None
        restored_step_user_input = self._consume_restored_current_step_user_input() if user_input is None else None
        restored_resume_messages, restored_precompleted_tools = (
            self._consume_restored_current_step_resume_state() if user_input is None else (None, None)
        )
        first_step_user_input = (
            user_input
            if user_input is not None
            else restored_step_user_input.content
            if restored_step_user_input is not None
            else None
        )
        first_step_user_input_display_text = (
            user_input_display_text
            if user_input is not None
            else restored_step_user_input.display_text
            if restored_step_user_input is not None
            else None
        )
        first_step_user_input_is_restored = user_input is None and restored_step_user_input is not None
        first_step_resume_messages = (
            model_resume_seed.transcript.messages()
            if model_resume_seed is not None
            else resume_messages
            if resume_messages is not None
            else restored_resume_messages
        )
        first_step_precompleted_tools = (
            precompleted_tools if precompleted_tools is not None else restored_precompleted_tools
        )
        if first_step_resume_messages is not None or first_step_precompleted_tools is not None:
            self._set_current_step_resume_state(
                resume_messages=first_step_resume_messages,
                precompleted_tools=first_step_precompleted_tools,
            )
        elif user_input is not None:
            self._set_current_step_resume_state()

        def emit_pipeline_completed(*, failed: bool, early_exit: bool) -> None:
            nonlocal terminal_pipeline_telemetry_emitted
            if terminal_pipeline_telemetry_emitted:
                return
            self._observability.pipeline_completed(
                total_steps=self.state_machine.total_steps,
                failed=failed,
                early_exit=early_exit,
            )
            terminal_pipeline_telemetry_emitted = True

        while not self.state_machine.is_complete:
            await execution_checkpoint()
            step = self.state_machine.current_step
            step_user_message = first_step_user_input if is_first_step else None
            step_user_display_text = first_step_user_input_display_text if is_first_step else None
            self._set_current_step_user_input(step_user_message, display_text=step_user_display_text)
            step_start = time.time()
            step_started_at = self._observability.now()
            step_index = self.state_machine.current_step_index + 1
            existing_attempt = self._current_parent_attempt(step.step_id)
            attempt = self._ensure_parent_attempt(step.step_id)
            if is_first_step and user_input is not None:
                # Retained dialogue predates this input, even if it contains
                # exactly the same wording. Persist the boundary before execution.
                attempt["user_input_resume_offset"] = len(first_step_resume_messages or [])
                attempt["user_input_resume_tool_id"] = last_resume_tool_id(first_step_resume_messages)
            if model_resume_seed is not None and is_first_step:
                assert self._transcript_storage is not None
                self._transcript_storage.save(
                    self._cwd, attempt["transcript_id"], model_resume_seed.transcript.messages()
                )
            elif (
                is_first_step
                and resume_waiting_step
                and step.config.get("allow_empty_conclusion_on_resume") is True
                and first_step_resume_messages
                and self._transcript_storage is not None
                and existing_attempt is not None
                and attempt["attempt_id"] != existing_attempt["attempt_id"]
            ):
                # A new consultation attempt must durably inherit the dialogue;
                # AgentLoop only appends the messages generated in its own turn.
                self._transcript_storage.save(self._cwd, attempt["transcript_id"], first_step_resume_messages)
            resume_current_step = (
                resume_waiting_step
                or (
                    resume_running_step
                    and (
                        self._attempt_has_resume_transcript(existing_attempt)
                        or self._execution_matches_current_parallel_step()
                    )
                )
            ) and is_first_step

            if resume_current_step:
                step_attempt = self._current_step_attempt(step.step_id)
                try:
                    await self._save_running(step.step_id, reason="resumed from user input")
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
            else:
                step_attempt = self._next_step_attempt(step.step_id)
                try:
                    await self._save_running(step.step_id, reason="step started")
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
                self._observability.step_started(
                    step_id=step.step_id,
                    step_index=step_index,
                    step_attempt=step_attempt,
                    total_steps=self.state_machine.total_steps,
                    step_type=step.step_type,
                    ui_mode=step.ui_mode,
                )
                yield PipelineEvent(
                    type=PipelineEventType.STEP_STARTED,
                    step_id=step.step_id,
                    timestamp=step_start,
                    data={
                        "index": step_index,
                        "attempt": step_attempt,
                        "total": self.state_machine.total_steps,
                        "name": step.step_id,
                        "step_type": step.step_type,
                        "ui_mode": step.ui_mode,
                        "active_attempt_id": attempt["attempt_id"],
                        "transcript_id": attempt["transcript_id"],
                    },
                )

            step_result: StepResult | None = None
            if step.step_type == PipelineStepType.PARALLEL_SUB_PIPELINE.value:
                try:
                    with self._observability.step_span(
                        step_id=step.step_id,
                        step_index=step_index,
                        step_attempt=step_attempt,
                        total_steps=self.state_machine.total_steps,
                        step_type=step.step_type,
                    ):
                        # Forward user_input (rollback_context) to first step's worth
                        # of fresh candidates so they know why they're (re-)running.
                        if first_step_user_input_is_restored and self._execution_matches_current_parallel_step():
                            step_user_message = None
                        is_first_step = False
                        async for event in self._execute_parallel_sub_pipeline(
                            step,
                            user_message=step_user_message,
                            emit_step_completed_event=False,
                        ):
                            mcp_status_event = self._mcp_status_event()
                            if mcp_status_event is not None:
                                yield mcp_status_event
                            yield event
                            if self._is_persistence_failure_event(event):
                                return
                            if self._is_backup_blocked_event(event):
                                return
                except PermissionWaitSuspended:
                    raise
                except SessionBackupBlocked as exc:
                    yield await self._backup_blocked_event_from_exception(
                        step.step_id,
                        BackupReason.PIPELINE_STEP_COMPLETED,
                        exc,
                    )
                    return
                except Exception as exc:
                    failure = public_error(
                        message=str(exc) or type(exc).__name__,
                        error_type="StepFailed",
                        extra_details={"step_id": step.step_id},
                    )
                    try:
                        await self._save_failed(step.step_id, str(exc) or type(exc).__name__)
                    except PipelineStatePersistenceError as persistence_exc:
                        yield self._persistence_failure_event(persistence_exc)
                        return
                    blocked_event = await self._critical_backup_blocked_event(step.step_id, BackupReason.TERMINAL)
                    if blocked_event is not None:
                        yield blocked_event
                        return
                    terminal_backup_completed = True
                    self._observability.step_failed(
                        step_id=step.step_id,
                        duration_ms=self._observability.duration_ms(step_started_at),
                        step_index=step_index,
                        step_attempt=step_attempt,
                        total_steps=self.state_machine.total_steps,
                        step_type=step.step_type,
                        error_summary=failure.summary,
                        error_type=failure.details["type"],
                        error_id=failure.error_id,
                    )
                    self._observability.funnel_step(
                        step_id=step.step_id,
                        step_index=step_index,
                        step_attempt=step_attempt,
                        total_steps=self.state_machine.total_steps,
                        status="failed",
                        step_type=step.step_type,
                        ui_mode=step.ui_mode,
                        duration_ms=self._observability.duration_ms(step_started_at),
                    )
                    yield PipelineEvent(
                        type=PipelineEventType.STEP_FAILED,
                        step_id=step.step_id,
                        timestamp=time.time(),
                        data={
                            "error": failure.summary,
                            "error_summary": failure.summary,
                            "error_details": failure.details,
                        },
                    )
                    break

                # A hard interrupt replaces this attempt while cancelled
                # candidates unwind. The old stream cannot advance the new target.
                if attempt.get("status") == "discarded":
                    return
                duration_ms = self._observability.duration_ms(step_started_at)
                self._mark_attempt_status(attempt.get("attempt_id"), "completed")
                completed_step_id = step.step_id
                self.state_machine.advance()
                try:
                    await self._save_after_advance(completed_step_id)
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
                self._observability.step_completed(
                    step_id=step.step_id,
                    duration_ms=duration_ms,
                    step_index=step_index,
                    step_attempt=step_attempt,
                    total_steps=self.state_machine.total_steps,
                    step_type=step.step_type,
                    ui_mode=step.ui_mode,
                )
                self._observability.funnel_step(
                    step_id=step.step_id,
                    step_index=step_index,
                    step_attempt=step_attempt,
                    total_steps=self.state_machine.total_steps,
                    status="completed",
                    step_type=step.step_type,
                    ui_mode=step.ui_mode,
                    duration_ms=duration_ms,
                )
                pipeline_completed_event: PipelineEvent | None = None
                if self.state_machine.is_complete:
                    try:
                        await self._save_completed(completed_step_id, reason="pipeline completed")
                    except PipelineStatePersistenceError as exc:
                        yield self._persistence_failure_event(exc)
                        return
                    blocked_event = await self._critical_backup_blocked_event(None, BackupReason.TERMINAL)
                    if blocked_event is not None:
                        yield blocked_event
                        return
                    emit_pipeline_completed(failed=False, early_exit=False)
                    pipeline_completed_event = PipelineEvent(
                        type=PipelineEventType.PIPELINE_COMPLETED,
                        step_id=None,
                        timestamp=time.time(),
                        data={"total_steps": self.state_machine.total_steps},
                    )
                parallel_result = self.context.get_conclusion(step.conclusion_field)
                candidates_count = len(parallel_result) if isinstance(parallel_result, list) else 0
                yield PipelineEvent(
                    type=PipelineEventType.STEP_COMPLETED,
                    step_id=step.step_id,
                    timestamp=time.time(),
                    data={
                        "duration_s": 0,
                        "candidates_count": candidates_count,
                        "conclusion_field": step.conclusion_field,
                        "conclusion": parallel_result,
                    },
                )
                if pipeline_completed_event is not None:
                    yield pipeline_completed_event
                    return
                continue

            with self._observability.step_span(
                step_id=step.step_id,
                step_index=step_index,
                step_attempt=step_attempt,
                total_steps=self.state_machine.total_steps,
                step_type=step.step_type,
            ):
                first_step = is_first_step
                is_first_step = False
                step_resume_messages = first_step_resume_messages if first_step else None
                step_precompleted_tools = first_step_precompleted_tools if first_step else None
                if (
                    self._transcript_storage is not None
                    and attempt.get("status") == "running"
                    and not (
                        first_step and (permission_checkpoint is not None or resource_selection_checkpoint is not None)
                    )
                ):
                    loaded = self._transcript_storage.load(self._cwd, attempt["transcript_id"])
                    repaired_resume_messages = self._transcript_storage.repair_interrupted(loaded)
                    step_resume_messages = reconcile_resume_messages(
                        repaired_resume_messages,
                        step_resume_messages,
                    )
                if (
                    self._transcript_storage is not None
                    and step_precompleted_tools
                    and "ask_user_question" in step_precompleted_tools
                    and step_resume_messages
                ):
                    # Resumed answers are injected into history, so AgentLoop
                    # will not append them. Persist the reconciled real result
                    # before another question or restart reloads the transcript.
                    self._transcript_storage.save(self._cwd, attempt["transcript_id"], step_resume_messages)
                if (
                    first_step
                    and first_step_user_input_is_restored
                    and resume_running_step
                    and resolved_step_result is None
                    and isinstance(first_step_user_input_display_text, str)
                ):
                    resolved_step_result = self._resolve_restored_candidate_selection(
                        step,
                        first_step_user_input_display_text,
                        step_resume_messages,
                    )
                if (
                    first_step
                    and first_step_user_input_is_restored
                    and step_resume_messages
                    and user_message_already_in_resume(
                        step_user_message,
                        step_resume_messages,
                        start_index=(
                            attempt["user_input_resume_offset"]
                            if type(attempt.get("user_input_resume_offset")) is int
                            and attempt["user_input_resume_offset"] >= 0
                            else 0
                        ),
                        start_after_tool_id=attempt.get("user_input_resume_tool_id"),
                    )
                ):
                    step_user_message = None
                execute_kwargs: dict[str, Any] = {
                    "user_message": step_user_message,
                    "attempt_id": attempt["attempt_id"],
                    "transcript_id": attempt["transcript_id"],
                    "resume_messages": step_resume_messages,
                    "resume_candidate_selection": (
                        first_step
                        and resume_current_step
                        and step.ui_mode == "candidate_selection"
                        and first_step_user_input is not None
                    ),
                    "rollback_targets": self.state_machine.completed_non_future_rollback_targets(),
                    "rollback_count": self.state_machine.rollback_count,
                    "max_rollbacks": self.state_machine.max_rollbacks,
                    "permission_checkpoint": permission_checkpoint if first_step else None,
                    "resource_selection_checkpoint": resource_selection_checkpoint if first_step else None,
                }
                if step.config.get("allow_empty_conclusion_on_resume") is True and existing_attempt:
                    evidence = existing_attempt.get("completion_evidence")
                    if isinstance(evidence, dict):
                        execute_kwargs["completion_guard_state_seed"] = {
                            "followup_template_sha256": evidence.get("template_sha256"),
                        }
                if step_precompleted_tools is not None:
                    execute_kwargs["precompleted_tools"] = step_precompleted_tools
                if first_step and resolved_step_result is not None:
                    execute_kwargs["resolved_step_result"] = resolved_step_result
                    # A deterministic result belongs only to the resumed step. A rollback can make
                    # another step the loop's new "first" step and must not replay this result there.
                    resolved_step_result = None
                if (
                    first_step
                    and (
                        step.config.get("deterministic_structured_confirmation") is True
                        or (resume_waiting_step or resume_running_step)
                        and step.config.get("allow_empty_conclusion_on_resume") is True
                    )
                    and step_resume_messages
                    and step_user_message is not None
                ):
                    # A historical complete_step closed an earlier user turn.
                    # The new turn must reach the model even when history is kept.
                    execute_kwargs["skip_completed_step_restore"] = True

                try:
                    parameters = inspect.signature(self._step_executor.execute).parameters
                except (TypeError, ValueError):
                    parameters = {}
                if not any(parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters.values()):
                    execute_kwargs = {key: value for key, value in execute_kwargs.items() if key in parameters}

                async with aclosing(
                    self._step_executor.execute(
                        step,
                        self.context,
                        self._session_id,
                        **execute_kwargs,
                    )
                ) as step_events:
                    async for event in step_events:
                        mcp_status_event = self._mcp_status_event()
                        if mcp_status_event is not None:
                            yield mcp_status_event
                        if isinstance(event, StepResult):
                            step_result = event
                        else:
                            if isinstance(event, AskUserQuestionEvent):
                                self._observability.user_input_required(
                                    step_id=step.step_id,
                                    step_index=step_index,
                                    step_attempt=step_attempt,
                                    total_steps=self.state_machine.total_steps,
                                    step_type=step.step_type,
                                    ui_mode=step.ui_mode,
                                    input_kind="ask_user_question",
                                    option_count=len(event.options),
                                    prompt=event.question,
                                )
                            if isinstance(event, ResourceObservedEvent):
                                try:
                                    for warning_event in self._handle_resource_observed(
                                        step,
                                        event,
                                        attempt_id=attempt.get("attempt_id"),
                                    ):
                                        yield warning_event
                                except PipelineStatePersistenceError as exc:
                                    yield self._persistence_failure_event(exc)
                                    return
                            yield event

            if step_result is not None and step_result.status == StepStatus.COMPLETED:
                # 在保存最终 conclusion 前固化权威候选选择和参数覆盖。
                self._apply_authoritative_candidate_selection(step, step_result)

            if (
                step_result is not None
                and step_result.status == StepStatus.COMPLETED
                and not step_result.rollback_request
            ):
                self._mark_attempt_status(attempt.get("attempt_id"), "completed")

            if step_result is None or step_result.status == StepStatus.FAILED:
                reason = (step_result.error if step_result else None) or "No result"
                failure = public_error(
                    message=reason,
                    error_type="StepFailed",
                    extra_details={"step_id": step.step_id},
                )
                error_summary = failure.summary
                try:
                    await self._save_failed(step.step_id, reason)
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
                blocked_event = await self._critical_backup_blocked_event(step.step_id, BackupReason.TERMINAL)
                if blocked_event is not None:
                    yield blocked_event
                    return
                terminal_backup_completed = True
                self._observability.step_failed(
                    step_id=step.step_id,
                    duration_ms=self._observability.duration_ms(step_started_at),
                    step_index=step_index,
                    step_attempt=step_attempt,
                    total_steps=self.state_machine.total_steps,
                    step_type=step.step_type,
                    error_summary=error_summary,
                    error_type=failure.details["type"],
                    error_id=failure.error_id,
                )
                self._observability.funnel_step(
                    step_id=step.step_id,
                    step_index=step_index,
                    step_attempt=step_attempt,
                    total_steps=self.state_machine.total_steps,
                    status="failed",
                    step_type=step.step_type,
                    ui_mode=step.ui_mode,
                    duration_ms=self._observability.duration_ms(step_started_at),
                )
                emit_pipeline_completed(failed=True, early_exit=False)
                yield PipelineEvent(
                    type=PipelineEventType.STEP_FAILED,
                    step_id=step.step_id,
                    timestamp=time.time(),
                    data={
                        "error": error_summary,
                        "error_summary": error_summary,
                        "error_details": failure.details,
                    },
                )
                break

            duration_ms = self._observability.duration_ms(step_started_at)
            elapsed = duration_ms / 1000
            step_success_meta_appended = False
            step_success_observed = False

            def append_step_success_meta() -> None:
                nonlocal step_success_meta_appended
                if step_success_meta_appended:
                    return
                self._append_pipeline_session_meta_best_effort(
                    {"type": "pipeline_step_complete", "step_id": step.step_id},
                    operation="pipeline_step_complete",
                )
                step_success_meta_appended = True

            def emit_step_success_observability(funnel_status: str | None = "completed") -> None:
                nonlocal step_success_observed
                if step_success_observed:
                    return
                self._observability.step_completed(
                    step_id=step.step_id,
                    duration_ms=duration_ms,
                    step_index=step_index,
                    step_attempt=step_attempt,
                    total_steps=self.state_machine.total_steps,
                    step_type=step.step_type,
                    ui_mode=step.ui_mode,
                )
                if funnel_status is not None:
                    self._observability.funnel_step(
                        step_id=step.step_id,
                        step_index=step_index,
                        step_attempt=step_attempt,
                        total_steps=self.state_machine.total_steps,
                        status=funnel_status,
                        step_type=step.step_type,
                        ui_mode=step.ui_mode,
                        duration_ms=duration_ms,
                    )
                step_success_observed = True

            if (
                step.config.get("allow_empty_conclusion_on_resume") is True
                and isinstance(step_result.conclusion, dict)
                and str(step_result.conclusion.get("status", "")).startswith("awaiting_")
            ):
                if step_result.conclusion_unchanged and existing_attempt:
                    attempt["completion_evidence"] = deepcopy(existing_attempt.get("completion_evidence"))
                else:
                    messages = self._load_repaired_resume_messages(attempt.get("transcript_id")) or []
                    evidence = {"transcript_id": attempt.get("transcript_id"), "message_count": len(messages)}
                    template_path = step_result.conclusion.get("template_url")
                    if isinstance(template_path, str) and template_path:
                        try:
                            evidence["template_sha256"] = hashlib.sha256(
                                (Path(self._cwd or os.getcwd()) / template_path).read_bytes()
                            ).hexdigest()
                        except OSError:
                            pass  # Missing artifacts keep the existing confirmation/validation failure path.
                    attempt["completion_evidence"] = evidence

            step_completed_event = PipelineEvent(
                type=PipelineEventType.STEP_COMPLETED,
                step_id=step.step_id,
                timestamp=time.time(),
                data={
                    "duration_s": elapsed,
                    "conclusion_field": step.conclusion_field,
                    "conclusion": step_result.conclusion,
                    **({"conclusion_unchanged": True} if step_result.conclusion_unchanged else {}),
                },
            )

            if step.exit_condition and step_result.conclusion:
                ec_field = step.exit_condition.get("field", "")
                ec_value = step.exit_condition.get("value")
                actual = step_result.conclusion.get(ec_field)
                matched = actual is ec_value if isinstance(ec_value, bool) else actual == ec_value
                if matched:
                    logger.info("Exit condition met for step %s: %s=%r", step.step_id, ec_field, ec_value)
                    append_step_success_meta()
                    try:
                        await self._save_completed(step.step_id, reason="exit condition met")
                    except PipelineStatePersistenceError as exc:
                        yield self._persistence_failure_event(exc)
                        return
                    blocked_event = await self._critical_backup_blocked_event(step.step_id, BackupReason.TERMINAL)
                    if blocked_event is not None:
                        yield blocked_event
                        return
                    emit_step_success_observability()
                    emit_pipeline_completed(failed=False, early_exit=True)
                    yield step_completed_event
                    yield PipelineEvent(
                        type=PipelineEventType.PIPELINE_COMPLETED,
                        step_id=step.step_id,
                        timestamp=time.time(),
                        data={"total_steps": self.state_machine.total_steps, "early_exit": True},
                    )
                    return

            if step_result.rollback_request:
                target, reason = step_result.rollback_request
                current_attempt_id = attempt.get("attempt_id")
                try:
                    self.state_machine.rollback(target, reason)
                except ValueError as exc:
                    valid_targets = self.state_machine.completed_non_future_rollback_targets()
                    error_message = f"Invalid rollback target {target!r}. Valid targets: {valid_targets}. ({exc})"
                    failure = public_error(
                        message=error_message,
                        error_type="StepFailed",
                        extra_details={
                            "step_id": step.step_id,
                            "target": target,
                            "valid_targets": valid_targets,
                        },
                    )
                    logger.warning(
                        "Invalid rollback target %r requested by step %s. Valid: %s",
                        target,
                        step.step_id,
                        valid_targets,
                    )
                    try:
                        await self._save_failed(step.step_id, str(exc))
                    except PipelineStatePersistenceError as persistence_exc:
                        yield self._persistence_failure_event(persistence_exc)
                        return
                    blocked_event = await self._critical_backup_blocked_event(step.step_id, BackupReason.TERMINAL)
                    if blocked_event is not None:
                        yield blocked_event
                        return
                    terminal_backup_completed = True
                    self._observability.step_failed(
                        step_id=step.step_id,
                        duration_ms=self._observability.duration_ms(step_started_at),
                        step_index=step_index,
                        step_attempt=step_attempt,
                        total_steps=self.state_machine.total_steps,
                        step_type=step.step_type,
                        error_summary=failure.summary,
                        error_type="StepFailed",
                        error_id=failure.error_id,
                    )
                    self._observability.funnel_step(
                        step_id=step.step_id,
                        step_index=step_index,
                        step_attempt=step_attempt,
                        total_steps=self.state_machine.total_steps,
                        status="failed",
                        step_type=step.step_type,
                        ui_mode=step.ui_mode,
                        duration_ms=self._observability.duration_ms(step_started_at),
                    )
                    emit_pipeline_completed(failed=True, early_exit=False)
                    yield step_completed_event
                    yield PipelineEvent(
                        type=PipelineEventType.STEP_FAILED,
                        step_id=step.step_id,
                        timestamp=time.time(),
                        data={
                            "error": failure.summary,
                            "error_summary": failure.summary,
                            "error_details": failure.details,
                        },
                    )
                    yield PipelineEvent(
                        type=PipelineEventType.PIPELINE_COMPLETED,
                        step_id=step.step_id,
                        timestamp=time.time(),
                        data={"total_steps": self.state_machine.total_steps, "failed": True},
                    )
                    return
                self._mark_attempt_status(current_attempt_id, "rolled_back")
                self._create_parent_attempt(target)
                target_field = next((s.conclusion_field for s in self._loaded.steps if s.step_id == target), None)
                stale = self.context.mark_stale(target_field) if target_field else []
                # Let the rollback target reprocess the reason instead of resuming with only a control prompt.
                rollback_input = normalize_pipeline_user_input(reason)
                self._set_current_step_user_input(rollback_input)
                first_step_user_input = rollback_input.content
                first_step_user_input_display_text = rollback_input.display_text
                first_step_user_input_is_restored = False
                first_step_resume_messages = None
                first_step_precompleted_tools = None
                is_first_step = True
                # ``resume_waiting_step`` / ``resume_running_step`` apply only to
                # the step that originally resumed this generator.  A parent
                # rollback creates a fresh target attempt; carrying either flag
                # across this boundary suppresses its STEP_STARTED event and
                # makes surfaces keep rendering with the previous step's UI.
                resume_waiting_step = False
                resume_running_step = False
                permission_checkpoint = None
                resource_selection_checkpoint = None
                try:
                    for warning_event in self._mark_rollback_cleanup_required(
                        step,
                        target,
                        reason,
                        from_attempt_id=current_attempt_id if isinstance(current_attempt_id, str) else None,
                    ):
                        yield warning_event
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
                try:
                    await self._save_rollback(step.step_id, target, reason)
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
                append_step_success_meta()
                self._append_pipeline_session_meta_best_effort(
                    {"type": "pipeline_rollback", "from": step.step_id, "to": target, "reason": reason},
                    operation="pipeline_rollback",
                )
                self._observability.rollback(
                    from_step=step.step_id,
                    to_step=target,
                    rollback_reason=reason,
                    rollback_scope="parent",
                    stale_fields=stale,
                )
                emit_step_success_observability()
                yield step_completed_event
                yield PipelineEvent(
                    type=PipelineEventType.ROLLBACK_TRIGGERED,
                    step_id=step.step_id,
                    timestamp=time.time(),
                    data={
                        "from_step": step.step_id,
                        "to_step": target,
                        "reason": reason,
                        "stale_fields": stale,
                    },
                )
                continue

            # Resuming a running candidate presentation does not constitute a selection.
            # Legacy conclusions without status advance only after selection input was received;
            # explicit waiting conclusions still require another user response.
            awaiting_selection_again = (
                resume_current_step
                and not step.auto_advance
                and isinstance(step_result.conclusion, dict)
                and (
                    (
                        step.ui_mode == "candidate_selection"
                        and (
                            step_result.conclusion.get("status") == "awaiting_selection"
                            or ("status" not in step_result.conclusion and first_step_user_input is None)
                        )
                    )
                    or (
                        step.ui_mode == "deployment_confirmation"
                        and step_result.conclusion.get("status") == "awaiting_confirmation"
                    )
                )
            )
            if step.auto_advance or (resume_current_step and not awaiting_selection_again):
                completed_step_id = step.step_id
                self.state_machine.advance()
                try:
                    await self._save_after_advance(completed_step_id)
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
                append_step_success_meta()
                pipeline_completed_event = None
                if self.state_machine.is_complete:
                    try:
                        await self._save_completed(completed_step_id, reason="pipeline completed")
                    except PipelineStatePersistenceError as exc:
                        yield self._persistence_failure_event(exc)
                        return
                    blocked_event = await self._critical_backup_blocked_event(None, BackupReason.TERMINAL)
                    if blocked_event is not None:
                        yield blocked_event
                        return
                    emit_step_success_observability()
                    emit_pipeline_completed(failed=False, early_exit=False)
                    pipeline_completed_event = PipelineEvent(
                        type=PipelineEventType.PIPELINE_COMPLETED,
                        step_id=None,
                        timestamp=time.time(),
                        data={"total_steps": self.state_machine.total_steps},
                    )
                else:
                    emit_step_success_observability()
                yield step_completed_event
                if pipeline_completed_event is not None:
                    yield pipeline_completed_event
                    return
            else:
                self._set_current_step_user_input(None)
                try:
                    await self._save_waiting_input(step.step_id)
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
                append_step_success_meta()
                emit_step_success_observability(funnel_status=None)
                yield step_completed_event
                conclusion = step_result.conclusion or {}
                prompt = conclusion.get("user_prompt", "")
                options = conclusion.get("options", [])
                if not isinstance(options, list):
                    options = []
                if not _is_a2a_surface(self._surface):
                    blocked_event = await self._critical_backup_blocked_event(
                        step.step_id,
                        BackupReason.INPUT_REQUIRED,
                    )
                    if blocked_event is not None:
                        yield blocked_event
                        return
                self._waiting_input_started_at[step.step_id] = self._observability.now()
                self._waiting_input_options_by_step[step.step_id] = options
                self._observability.user_input_required(
                    step_id=step.step_id,
                    step_index=step_index,
                    step_attempt=step_attempt,
                    total_steps=self.state_machine.total_steps,
                    step_type=step.step_type,
                    ui_mode=step.ui_mode,
                    option_count=len(options),
                    prompt=prompt if isinstance(prompt, str) else "",
                )
                self._observability.funnel_step(
                    step_id=step.step_id,
                    step_index=step_index,
                    step_attempt=step_attempt,
                    total_steps=self.state_machine.total_steps,
                    status="waiting_input",
                    step_type=step.step_type,
                    ui_mode=step.ui_mode,
                    duration_ms=duration_ms,
                )
                if step.ui_mode == "candidate_selection":
                    self._observability.selection_ready(
                        step_id=step.step_id,
                        step_index=step_index,
                        step_attempt=step_attempt,
                        total_steps=self.state_machine.total_steps,
                        step_type=step.step_type,
                        ui_mode=step.ui_mode,
                        option_count=len(options),
                    )
                input_required_data: dict[str, Any] = {
                    "step_id": step.step_id,
                    "prompt": prompt if isinstance(prompt, str) else "",
                    "options": options,
                }
                if step.ui_mode == "candidate_selection":
                    input_required_data["kind"] = "candidate_selection"
                elif step.ui_mode == "deployment_confirmation":
                    input_required_data.update(_deployment_confirmation_required_data(conclusion))
                yield PipelineEvent(
                    type=PipelineEventType.USER_INPUT_REQUIRED,
                    step_id=step.step_id,
                    timestamp=time.time(),
                    data=input_required_data,
                )
                return

        if self.state_machine.is_complete:
            completed_step = locals().get("step")
            completed_step_id = getattr(completed_step, "step_id", None)
            if not isinstance(completed_step_id, str) and self._loaded.steps:
                completed_step_id = self._loaded.steps[-1].step_id
            if isinstance(completed_step_id, str):
                try:
                    await self._save_completed(completed_step_id, reason="pipeline completed")
                except PipelineStatePersistenceError as exc:
                    yield self._persistence_failure_event(exc)
                    return
            blocked_event = await self._critical_backup_blocked_event(None, BackupReason.TERMINAL)
            if blocked_event is not None:
                yield blocked_event
                return
            emit_pipeline_completed(failed=False, early_exit=False)
            yield PipelineEvent(
                type=PipelineEventType.PIPELINE_COMPLETED,
                step_id=None,
                timestamp=time.time(),
                data={"total_steps": self.state_machine.total_steps},
            )
        elif step_result is None or step_result.status == StepStatus.FAILED:
            if not terminal_backup_completed:
                blocked_event = await self._critical_backup_blocked_event(step.step_id, BackupReason.TERMINAL)
                if blocked_event is not None:
                    yield blocked_event
                    return
            emit_pipeline_completed(failed=True, early_exit=False)
            yield PipelineEvent(
                type=PipelineEventType.PIPELINE_COMPLETED,
                step_id=step.step_id,
                timestamp=time.time(),
                data={"total_steps": self.state_machine.total_steps, "failed": True},
            )

    def clear_sidecar(self) -> None:
        """Mark the sidecar non-resumable while preserving files for debugging."""
        if self.session:
            if not self.session.session_dir.exists():
                return
            try:
                self.session.mark_discarded(reason="clear_sidecar requested; sidecar preserved")
            except Exception as exc:
                failure = public_error_from_exception(exc)
                self._observability.sidecar_failed(
                    operation="mark_discarded",
                    status=self._sidecar_status,
                    error_type=failure.details["type"],
                    error_summary=failure.summary,
                    error_id=failure.error_id,
                )

    def _make_sub_pipeline_executor(self) -> SubPipelineExecutor:
        executor = SubPipelineExecutor(
            provider_manager=self._step_executor._provider_manager,
            base_tool_registry=self._step_executor._base_tool_registry,
            pipeline=self._loaded,
            pipeline_dir=self._step_executor._pipeline_dir,
            session_storage=self._transcript_storage or self._session_storage,
            root_session_storage=self._session_storage,
            cwd=self._cwd,
            pause_event=self._agent_pause_event,
            permission_context_getter=self._permission_context_getter,
            memory_content_getter=self._memory_content_getter,
            auto_trigger_skills=self._auto_trigger_skills,
            surface=self._surface,
            backup_service=self._backup_service,
            tool_context_env_overrides=self._tool_context_env_overrides,
            aliyun_delegated_executor_factory=self._aliyun_delegated_executor_factory,
            prompt_time=self._prompt_time,
        )
        self._apply_telemetry_correlation(executor)
        return executor

    async def _execute_parallel_sub_pipeline(
        self,
        step: StepSpec,
        user_message: str | list[ContentBlock] | None = None,
        emit_step_completed_event: bool = True,
    ) -> AsyncGenerator[PipelineEvent | StreamEvent, None]:
        """Execute a parallel_sub_pipeline step with interrupt support."""
        assert step.sub_pipeline_name is not None
        sub_spec = self._loaded.sub_pipelines[step.sub_pipeline_name]
        candidates = self._resolve_iterate_field(sub_spec.iterate_over)

        sub_executors = [self._make_sub_pipeline_executor() for _ in candidates]

        self._active_candidates.clear()

        candidate_event_queues: list[deque[tuple[int, int, Any]]] = [deque() for _ in candidates]
        event_available = asyncio.Event()
        next_candidate_index = 0
        event_sequence = 0
        conclusions_by_index: dict[int, dict] = {}
        failed_by_index: dict[int, dict[str, Any]] = {}
        suspended_boundaries: dict[int, str | None] = {}
        restored_execution = (
            self._execution
            if self._execution.get("kind") == "parallel_sub_pipeline" and self._execution.get("step_id") == step.step_id
            else None
        )
        if restored_execution is None:
            self._pending_candidate_restarts.clear()
        restored_candidates = restored_execution.get("candidates", {}) if restored_execution else {}
        parent_attempt_id = self._execution.get("active_attempt_id") if self._execution else None
        parent_transcript_id = self._execution.get("transcript_id") if self._execution else None
        self._execution = {
            "kind": "parallel_sub_pipeline",
            "step_id": step.step_id,
            "sub_pipeline_name": sub_spec.name,
            "candidates": {},
        }
        if parent_attempt_id:
            self._execution["active_attempt_id"] = parent_attempt_id
        if parent_transcript_id:
            self._execution["transcript_id"] = parent_transcript_id

        async def save_candidate_execution_state(
            i: int,
            payload: dict[str, Any],
            *,
            reason: str | None = None,
        ) -> None:
            attempt_status = payload.get("attempt_status")
            if attempt_status in {"completed", "failed", "rolled_back"}:
                self._mark_attempt_status(payload.get("active_attempt_id"), attempt_status)
            active_attempt_id = payload.get("active_attempt_id") if attempt_status in {"running", "failed"} else None
            transcript_id = payload.get("transcript_id") if active_attempt_id else None
            entry: dict[str, Any] = {
                "status": payload.get("status", "running"),
                "candidate": payload.get("candidate", candidates[i]),
                "sub_pipeline_id": payload.get("sub_pipeline_id") or f"{sub_spec.name}_candidate_{i}",
                "state_machine": payload.get("state_machine"),
                "context": payload.get("context"),
                "current_sub_step": payload.get("current_sub_step", ""),
                "current_index": payload.get("current_index"),
                "active_attempt_id": active_attempt_id,
                "transcript_id": transcript_id,
            }
            conclusions = payload.get("conclusions")
            if conclusions is not None:
                entry["conclusions"] = conclusions
            step_conclusions = payload.get("step_conclusions")
            if step_conclusions is not None:
                entry["step_conclusions"] = step_conclusions
            if payload.get("permission_boundary_id") is not None:
                entry["permission_boundary_id"] = payload["permission_boundary_id"]
            active_state = self._active_candidates.get(i)
            pending_ask_resume = (
                active_state.get(_PENDING_ASK_USER_QUESTION_RESUME_KEY) if isinstance(active_state, dict) else None
            )
            if pending_ask_resume is not None and entry["status"] == "running":
                entry[_PENDING_ASK_USER_QUESTION_RESUME_KEY] = pending_ask_resume
            self._execution.setdefault("candidates", {})[str(i)] = entry
            await self._save_running(step.step_id, reason=reason or "parallel sub-pipeline running")

        async def save_candidate_completed(i: int, state: dict[str, Any], conclusions: dict[str, Any]) -> None:
            entry = {
                "status": "completed",
                "candidate": candidates[i],
                "sub_pipeline_id": state.get("sub_pipeline_id") or f"{sub_spec.name}_candidate_{i}",
                "state_machine": state.get("state_machine"),
                "context": state.get("context"),
                "current_sub_step": state.get("current_sub_step", ""),
                "current_index": state.get("current_index"),
                "active_attempt_id": state.get("active_attempt_id"),
                "transcript_id": state.get("transcript_id"),
                "conclusions": conclusions,
                "step_conclusions": state.get("step_conclusions", {}),
            }
            self._execution.setdefault("candidates", {})[str(i)] = entry
            await self._save_running(step.step_id, reason="parallel candidate completed")

        async def save_candidate_failed(i: int, state: dict[str, Any]) -> None:
            active_attempt_id = state.get("active_attempt_id")
            if active_attempt_id:
                self._mark_attempt_status(active_attempt_id, "failed")
            entry = {
                "status": "failed",
                "candidate": candidates[i],
                "sub_pipeline_id": state.get("sub_pipeline_id") or f"{sub_spec.name}_candidate_{i}",
                "state_machine": state.get("state_machine"),
                "context": state.get("context"),
                "current_sub_step": state.get("current_sub_step", ""),
                "current_index": state.get("current_index"),
                "active_attempt_id": active_attempt_id,
                "transcript_id": state.get("transcript_id"),
                "conclusions": state.get("conclusions", {}),
                "step_conclusions": state.get("step_conclusions", {}),
            }
            if state.get("error") is not None:
                entry["error"] = state["error"]
            if state.get("error_details") is not None:
                entry["error_details"] = state["error_details"]
            self._execution.setdefault("candidates", {})[str(i)] = entry
            failed_by_index[i] = dict(entry)
            await self._save_running(step.step_id, reason="parallel candidate failed")

        async def put_candidate_event(candidate_index: int, event: Any) -> None:
            nonlocal event_sequence
            event_sequence += 1
            priority = _parallel_sub_pipeline_event_priority(event)
            candidate_event_queues[candidate_index].append((priority, event_sequence, event))
            event_available.set()

        async def get_candidate_event() -> Any:
            nonlocal next_candidate_index
            while True:
                priority_head = min(
                    (
                        (candidate_queue[0][1], candidate_index)
                        for candidate_index, candidate_queue in enumerate(candidate_event_queues)
                        if candidate_queue and candidate_queue[0][0] == 0
                    ),
                    default=None,
                )
                if priority_head is not None:
                    _sequence, candidate_index = priority_head
                    return candidate_event_queues[candidate_index].popleft()[2]

                for offset in range(len(candidate_event_queues)):
                    candidate_index = (next_candidate_index + offset) % len(candidate_event_queues)
                    if candidate_event_queues[candidate_index]:
                        next_candidate_index = (candidate_index + 1) % len(candidate_event_queues)
                        return candidate_event_queues[candidate_index].popleft()[2]

                event_available.clear()
                await event_available.wait()

        async def run_candidate(
            i: int,
            candidate: dict,
            restart_info: RestartInfo | None = None,
            resume_state: dict[str, Any] | None = None,
        ) -> None:
            candidate_started_at = self._observability.now()
            default_sub_pipeline_id = f"{sub_spec.name}_candidate_{i}"
            state = {
                "task": asyncio.current_task(),
                "current_sub_step": "",
                "conclusions": restart_info.preserved_conclusions if restart_info else {},
                "step_conclusions": restart_info.preserved_step_conclusions
                if restart_info
                else (resume_state or {}).get("step_conclusions", {}),
                "name": candidate.get("name", _("Candidate {index}").format(index=i + 1)),
                "agent_loop": None,
                "sub_pipeline_id": (resume_state or {}).get("sub_pipeline_id") or default_sub_pipeline_id,
                "state_machine": (resume_state or {}).get("state_machine"),
                "context": (resume_state or {}).get("context"),
                "active_attempt_id": (resume_state or {}).get("active_attempt_id"),
                "transcript_id": (resume_state or {}).get("transcript_id"),
            }
            pending_ask_resume = (resume_state or {}).get(_PENDING_ASK_USER_QUESTION_RESUME_KEY)
            if pending_ask_resume is not None:
                state[_PENDING_ASK_USER_QUESTION_RESUME_KEY] = pending_ask_resume
            self._active_candidates[i] = state
            candidate_permission_checkpoint = (getattr(self, "_restored_candidate_permissions", None) or {}).get(i)

            def allocate_sub_step_attempt(request: dict[str, Any]) -> dict[str, Any]:
                request_resume_state = request.get("resume_state")
                attempt = self._ensure_sub_step_attempt(
                    parent_step_id=step.step_id,
                    candidate_index=i,
                    sub_pipeline_id=request["sub_pipeline_id"],
                    sub_step_id=request["sub_step_id"],
                    resume_state=request_resume_state,
                )
                resume_messages = None
                if (
                    request_resume_state
                    and request_resume_state.get("active_attempt_id") == attempt.get("attempt_id")
                    and request_resume_state.get("current_sub_step") == request["sub_step_id"]
                ):
                    resume_messages = (
                        self._load_unrepaired_resume_messages(attempt.get("transcript_id"))
                        if candidate_permission_checkpoint is not None
                        else self._load_repaired_resume_messages(attempt.get("transcript_id"))
                    )
                return {**attempt, "resume_messages": resume_messages}

            async def record_sub_step_state(payload: dict[str, Any]) -> None:
                attempt_status = payload.get("attempt_status")
                state["current_sub_step"] = payload.get("current_sub_step", "")
                state["sub_pipeline_id"] = payload.get("sub_pipeline_id") or state["sub_pipeline_id"]
                state["state_machine"] = payload.get("state_machine")
                state["context"] = payload.get("context")
                if attempt_status in {"running", "failed"}:
                    state["active_attempt_id"] = payload.get("active_attempt_id")
                    state["transcript_id"] = payload.get("transcript_id")
                else:
                    state["active_attempt_id"] = None
                    state["transcript_id"] = None
                state["conclusions"] = payload.get("conclusions", state.get("conclusions", {}))
                state["step_conclusions"] = payload.get("step_conclusions", state.get("step_conclusions", {}))
                await save_candidate_execution_state(
                    i,
                    payload,
                    reason=f"sub-step {payload.get('current_sub_step', '')} {payload.get('attempt_status', '')}",
                )

            try:
                if (
                    resume_state
                    and resume_state.get("status") == "suspended"
                    and candidate_permission_checkpoint is None
                ):
                    raise ValueError("permission_resume_invalid: suspended candidate requires its checkpoint")
                execute_streaming = sub_executors[i].execute_streaming
                start_from_step = restart_info.start_from_step if restart_info else None
                preserved_conclusions = restart_info.preserved_conclusions if restart_info else None
                preserved_step_conclusions = restart_info.preserved_step_conclusions if restart_info else None
                candidate_user_message = (
                    restart_info.rollback_input
                    if restart_info and restart_info.rollback_input is not None
                    else restart_info.rollback_context
                    if restart_info
                    else self._candidate_user_message_for_restored_supplement(i, user_message)
                )
                ask_user_message = self._candidate_user_message_for_restored_ask_user_question(i)
                candidate_resume_messages = self._candidate_resume_messages_for_restored_ask_user_question(i)
                candidate_precompleted_tools = self._candidate_precompleted_tools_for_restored_ask_user_question(i)
                candidate_resource_selection_checkpoint = self._candidate_resource_selection_checkpoint(i)
                if ask_user_message is not None:
                    candidate_user_message = ask_user_message
                parameters = inspect.signature(execute_streaming).parameters
                has_var_keyword = any(
                    parameter.kind == inspect.Parameter.VAR_KEYWORD for parameter in parameters.values()
                )
                stream_kwargs: dict[str, Any] = {
                    "sub_spec": sub_spec,
                    "candidate": candidate,
                    "candidate_index": i,
                    "parent_context": self.context,
                    "session_id": self._session_id,
                    "start_from_step": start_from_step,
                    "preserved_conclusions": preserved_conclusions,
                    "user_message": candidate_user_message,
                    "parent_step_id": step.step_id,
                }
                if "preserved_step_conclusions" in parameters or has_var_keyword:
                    stream_kwargs["preserved_step_conclusions"] = preserved_step_conclusions
                supports_recovery_kwargs = "resume_state" in parameters or has_var_keyword
                if supports_recovery_kwargs:
                    recovery_kwargs: dict[str, Any] = {
                        "resume_state": resume_state,
                        "sub_step_attempt_allocator": allocate_sub_step_attempt,
                        "sub_step_state_callback": record_sub_step_state,
                    }
                    if "precompleted_tools" in parameters or has_var_keyword:
                        recovery_kwargs["precompleted_tools"] = candidate_precompleted_tools
                    if "resume_messages" in parameters or has_var_keyword:
                        recovery_kwargs["resume_messages"] = candidate_resume_messages
                    if "resource_selection_checkpoint" in parameters or has_var_keyword:
                        recovery_kwargs["resource_selection_checkpoint"] = candidate_resource_selection_checkpoint
                    if "permission_checkpoint" in parameters or has_var_keyword:
                        recovery_kwargs["permission_checkpoint"] = candidate_permission_checkpoint
                    event_stream = execute_streaming(**stream_kwargs, **recovery_kwargs)
                else:
                    event_stream = execute_streaming(**stream_kwargs)
                async for event in event_stream:
                    if isinstance(event, PipelineEvent) and event.type == PipelineEventType.SUB_PIPELINE_STARTED:
                        state["sub_pipeline_id"] = event.data.get("sub_pipeline_id") or default_sub_pipeline_id
                    if isinstance(event, PipelineEvent) and event.type == PipelineEventType.SUB_STEP_STARTED:
                        state["current_sub_step"] = event.data.get("step_id", "")
                    state["agent_loop"] = sub_executors[i].current_step_executor_agent_loop
                    if isinstance(event, PipelineEvent):
                        _normalize_failed_sub_pipeline_completed_event(event)
                    if (
                        isinstance(event, PipelineEvent)
                        and event.type == PipelineEventType.SUB_PIPELINE_COMPLETED
                        and not event.data.get("failed", False)
                    ):
                        conclusions_by_index[i] = event.data.get("conclusions", {})
                        state["conclusions"] = conclusions_by_index[i]
                        state["step_conclusions"] = event.data.get(
                            "step_conclusions",
                            state.get("step_conclusions", {}),
                        )
                        await save_candidate_completed(i, state, conclusions_by_index[i])
                    if (
                        isinstance(event, PipelineEvent)
                        and event.type == PipelineEventType.SUB_PIPELINE_COMPLETED
                        and event.data.get("failed", False)
                    ):
                        state["error"] = event.data.get("error")
                        state["error_details"] = event.data.get("error_details")
                        await save_candidate_failed(i, state)
                    await put_candidate_event(i, event)
            except PermissionWaitSuspended as exc:
                suspended_boundaries[i] = exc.boundary_id
            except asyncio.CancelledError:
                logger.debug("Candidate %d cancelled", i)
            except PipelineStatePersistenceError as exc:
                await put_candidate_event(i, exc)
            except SessionBackupBlocked as exc:
                await put_candidate_event(i, exc)
            except Exception as exc:
                failure = public_error_from_exception(exc)
                error_summary = failure.summary
                error_type = failure.details["type"]
                candidate_name = state.get("name", _("Candidate {index}").format(index=i + 1))
                sub_pipeline_id = state.get("sub_pipeline_id") or default_sub_pipeline_id
                failed_attrs = {
                    "parent_step_id": step.step_id,
                    "sub_pipeline_name": sub_spec.name,
                    "sub_pipeline_id": sub_pipeline_id,
                    "candidate_index": i,
                    "candidate_name": candidate_name,
                    "total_steps": len(sub_spec.steps),
                    "error_summary": error_summary,
                    "error_type": error_type,
                    "error_id": failure.error_id,
                }
                self._observability.sub_pipeline_completed(
                    duration_ms=self._observability.duration_ms(candidate_started_at),
                    failed=True,
                    **failed_attrs,
                )
                log_extra = {
                    key: _strict_log_value(value)
                    for key, value in {
                        "pipeline": self._loaded.name,
                        "session_id": self._session_id,
                        **failed_attrs,
                    }.items()
                }
                logger.warning(
                    (
                        "Pipeline candidate failed: pipeline=%s session_id=%s parent_step_id=%s "
                        "sub_pipeline_name=%s sub_pipeline_id=%s candidate_index=%d "
                        "candidate_name=%s error_type=%s error_summary=%s"
                    ),
                    log_extra["pipeline"],
                    log_extra["session_id"],
                    log_extra["parent_step_id"],
                    log_extra["sub_pipeline_name"],
                    log_extra["sub_pipeline_id"],
                    i,
                    log_extra["candidate_name"],
                    log_extra["error_type"],
                    log_extra["error_summary"],
                    extra=log_extra,
                )
                state["error"] = error_summary
                state["error_details"] = failure.details
                try:
                    await save_candidate_failed(i, state)
                except PipelineStatePersistenceError as persistence_exc:
                    await put_candidate_event(i, persistence_exc)
                    return
                await put_candidate_event(
                    i,
                    PipelineEvent(
                        type=PipelineEventType.SUB_PIPELINE_COMPLETED,
                        step_id=None,
                        timestamp=time.time(),
                        data={
                            "sub_pipeline_id": sub_pipeline_id,
                            "candidate_index": i,
                            "candidate_name": candidate_name,
                            "sub_pipeline_name": sub_spec.name,
                            "failed": True,
                            "error": error_summary,
                            "error_summary": error_summary,
                            "error_details": failure.details,
                        },
                    ),
                )
            finally:
                self._active_candidates.pop(i, None)
                await put_candidate_event(i, CandidateSentinel(candidate_index=i))

        tasks: list[asyncio.Task | None] = []
        initial_done_count = 0
        for i, candidate in enumerate(candidates):
            restored = restored_candidates.get(str(i), {})
            restart_info = self._pending_candidate_restarts.pop(i, None)
            if restart_info is None and restored.get("status") == "running":
                restart_info = self._persisted_candidate_restart_info(restored)
            if restart_info is not None:
                resume_state = restored if isinstance(restored, dict) and restored.get("status") == "running" else None
                tasks.append(asyncio.create_task(run_candidate(i, candidate, restart_info, resume_state=resume_state)))
            elif restored.get("status") == "completed":
                conclusions_by_index[i] = restored.get("conclusions", {})
                self._execution.setdefault("candidates", {})[str(i)] = dict(restored)
                tasks.append(None)
                initial_done_count += 1
            elif restored.get("status") == "failed":
                failed_by_index[i] = dict(restored)
                self._execution.setdefault("candidates", {})[str(i)] = dict(restored)
                tasks.append(None)
                initial_done_count += 1
            elif restored.get("status") in {"running", "suspended"}:
                tasks.append(asyncio.create_task(run_candidate(i, candidate, resume_state=restored)))
            else:
                tasks.append(asyncio.create_task(run_candidate(i, candidate)))
        self._parallel_candidates_total = len(candidates)

        try:
            # Expose for iter_active_agent_loops aggregation (problem 6). Set
            # as the first statement inside try so the matching finally always
            # clears it even if something between sub_executors construction
            # and this point raised; cleared below so /status sees an empty
            # list once the parallel step ends.
            self._current_sub_executor_list = sub_executors
            done_count = initial_done_count
            total = len(candidates)
            while done_count < total:
                async with execution_non_advancing_wait():
                    event = await get_candidate_event()
                if parent_attempt_id and self._execution.get("active_attempt_id") != parent_attempt_id:
                    return
                if isinstance(event, PipelineStatePersistenceError):
                    yield self._persistence_failure_event(event)
                    return
                if isinstance(event, SessionBackupBlocked):
                    yield await self._backup_blocked_event_from_exception(
                        step.step_id,
                        BackupReason.PIPELINE_STEP_COMPLETED,
                        event,
                    )
                    return
                if isinstance(event, CandidateSentinel):
                    idx = event.candidate_index
                    if idx in self._pending_candidate_restarts:
                        restart_info = self._pending_candidate_restarts.pop(idx)
                        resume_state = self._execution.get("candidates", {}).get(str(idx))
                        if not isinstance(resume_state, dict):
                            resume_state = None
                        new_task = asyncio.create_task(
                            run_candidate(idx, candidates[idx], restart_info, resume_state=resume_state)
                        )
                        tasks[idx] = new_task
                    else:
                        done_count += 1
                else:
                    # P-I22: ensure failed SUB_PIPELINE_COMPLETED events carry the
                    # structured ``error_summary`` + ``error_details`` keys so
                    # downstream consumers (judge state, logging, future UI) can
                    # route on type/traceback instead of regex-matching a string.
                    # Upstream ``execute_streaming`` already populates these; we
                    # backfill from the legacy ``error`` key as a safety net for
                    # any code path that emits the event with only ``error``.
                    if isinstance(event, PipelineEvent):
                        _normalize_failed_sub_pipeline_completed_event(event)
                    yield event
        finally:
            cancelled_task_ids = set()
            for idx, state in list(self._active_candidates.items()):
                cancelled_task = self._cancel_candidate_task(
                    idx,
                    state,
                    reason="parallel_cleanup",
                    parent_step_id=step.step_id,
                )
                if cancelled_task is not None:
                    cancelled_task_ids.add(id(cancelled_task))
            for t in tasks:
                if t is not None and not t.done() and id(t) not in cancelled_task_ids:
                    t.cancel()
            await asyncio.gather(*(t for t in tasks if t is not None), return_exceptions=True)
            self._parallel_candidates_total = 0
            self._current_sub_executor_list = None

        # Cancellation cleanup awaits child tasks; ownership may have changed
        # during that await. Preserve the rollback's context and execution record.
        if parent_attempt_id and self._execution.get("active_attempt_id") != parent_attempt_id:
            return
        if suspended_boundaries:
            raise PermissionWaitSuspended(next(iter(suspended_boundaries.values())))
        aggregated: Any = []
        for i, candidate in enumerate(candidates):
            if i in conclusions_by_index:
                result = {"candidate": candidate, "failed": False}
                result.update(conclusions_by_index[i])
                aggregated.append(result)
            elif i in failed_by_index:
                restored = failed_by_index[i]
                result = {"candidate": restored.get("candidate", candidate), "failed": True}
                result.update(restored.get("conclusions", {}))
                if restored.get("error") is not None:
                    result["error"] = restored["error"]
                if restored.get("error_details") is not None:
                    result["error_details"] = restored["error_details"]
                aggregated.append(result)
            else:
                aggregated.append({"candidate": candidate, "failed": True})

        self.context.set_conclusion(step.conclusion_field, aggregated)
        candidate_success_count = sum(1 for item in aggregated if isinstance(item, dict) and not item.get("failed"))
        candidate_failed_count = len(candidates) - candidate_success_count
        self._observability.candidates_evaluated(
            parent_step_id=step.step_id,
            sub_pipeline_name=sub_spec.name,
            candidate_count=len(candidates),
            candidate_success_count=candidate_success_count,
            candidate_failed_count=candidate_failed_count,
        )
        self._execution = {}

        if emit_step_completed_event:
            yield PipelineEvent(
                type=PipelineEventType.STEP_COMPLETED,
                step_id=step.step_id,
                timestamp=time.time(),
                data={
                    "duration_s": 0,
                    "candidates_count": len(candidates),
                    "conclusion_field": step.conclusion_field,
                    "conclusion": aggregated,
                },
            )

    def _resolve_iterate_field(self, path: str) -> list[dict]:
        """Resolve a context field path (e.g., 'candidates' or 'plan.options') for iteration.

        Raises:
            ValueError: if the field is missing OR is an empty list. Pipelines that
                legitimately want zero iterations should NOT use parallel_sub_pipeline.
        """
        snapshot = self.context.snapshot()
        parts = path.split(".")
        cur: Any = snapshot
        for p in parts:
            if not isinstance(cur, dict) or p not in cur:
                raise ValueError(
                    f"Iterate field {path!r} not present in context. "
                    f"Available top-level keys: {sorted(snapshot.keys())}"
                )
            cur = cur[p]
        if not isinstance(cur, list):
            raise ValueError(f"Iterate field {path!r} is not a list (got {type(cur).__name__})")
        if not cur:
            raise ValueError(f"Iterate field {path!r} is empty; parallel step requires >=1 item")
        return cur
