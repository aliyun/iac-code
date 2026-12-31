"""Base classes for the tool system."""

from __future__ import annotations

import asyncio
import os
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any, Literal, cast

from iac_code.i18n import _

if TYPE_CHECKING:
    from iac_code.tools.cloud.aliyun.ros_validation.model import TrustedRosAccountContext
    from iac_code.tools.cloud.aliyun.ros_validation.outcome import RosPreflightOutcome
    from iac_code.types.permissions import ExecutionClass, InvocationBinding, PermissionResult


_DEFAULT_CWD = object()

# Only scalar enums observed by this agent run, indexed by ROS type and property.
RosAllowedValues = dict[str, dict[str, frozenset[str | int | float | bool]]]


@dataclass(init=False)
class ToolContext:
    """Execution context passed to tools."""

    cwd: str = field(default_factory=os.getcwd)
    event_queue: asyncio.Queue | None = None
    # U-I14: tool_use_id of the current tool invocation; lets tools tag emitted
    # events so multiple parallel calls of the same tool can be distinguished
    # downstream (e.g. in the renderer's per-tab accumulator). Populated by the
    # ToolExecutor on each call.
    tool_use_id: str | None = None
    additional_directories: list[str] = field(default_factory=list)
    trusted_read_directories: list[str] = field(default_factory=list)
    relative_read_directories: list[str] = field(default_factory=list)
    strict_read_directories: list[str] = field(default_factory=list)
    read_path_violation_behavior: Literal["ask", "deny"] = "ask"
    # True when this tool call is being executed as part of a pipeline step.
    pipeline_mode: bool = False
    env_overrides: dict[str, str] = field(default_factory=dict)
    telemetry_attributes: dict[str, str | int] = field(default_factory=dict)
    permission_context: Any = None
    invocation_binding: InvocationBinding | None = None
    snapshot_id: str | None = None
    security_digest: str | None = None
    execution_class: ExecutionClass | None = None
    request_started: bool = False
    ros_preflight_outcome: RosPreflightOutcome | None = None
    trusted_ros_account_context: TrustedRosAccountContext | None = None
    tool_result_directory: str | None = None
    ros_resource_attributes: dict[str, set[str]] | None = None
    ros_template_fields: dict[str, set[str]] | None = None
    ros_validation_summary_only: bool = True
    ros_allowed_values: RosAllowedValues | None = None

    def __init__(
        self,
        cwd: str | object = _DEFAULT_CWD,
        event_queue: asyncio.Queue | None = None,
        tool_use_id: str | list[str] | None = None,
        additional_directories: list[str] | None = None,
        trusted_read_directories: list[str] | str | None = None,
        relative_read_directories: list[str] | None = None,
        strict_read_directories: list[str] | None = None,
        read_path_violation_behavior: Literal["ask", "deny"] = "ask",
        pipeline_mode: bool = False,
        env_overrides: dict[str, str] | None = None,
        permission_context: Any = None,
        invocation_binding: InvocationBinding | None = None,
        snapshot_id: str | None = None,
        security_digest: str | None = None,
        execution_class: ExecutionClass | None = None,
        telemetry_attributes: dict[str, str | int] | None = None,
        ros_preflight_outcome: RosPreflightOutcome | None = None,
        trusted_ros_account_context: TrustedRosAccountContext | None = None,
        tool_result_directory: str | None = None,
        ros_resource_attributes: dict[str, set[str]] | None = None,
        ros_template_fields: dict[str, set[str]] | None = None,
        ros_validation_summary_only: bool = True,
        ros_allowed_values: RosAllowedValues | None = None,
    ) -> None:
        if isinstance(tool_use_id, list) and isinstance(additional_directories, list):
            old_additional_directories = tool_use_id
            old_trusted_read_directories = additional_directories
            old_tool_use_id = trusted_read_directories

            tool_use_id = old_tool_use_id if isinstance(old_tool_use_id, str) else None
            additional_directories = old_additional_directories
            trusted_read_directories = old_trusted_read_directories

        self.cwd = os.getcwd() if cwd is _DEFAULT_CWD else cast(str, cwd)
        self.event_queue = event_queue
        self.tool_use_id = tool_use_id if isinstance(tool_use_id, str) else None
        self.additional_directories = list(additional_directories or [])
        self.trusted_read_directories = (
            list(trusted_read_directories or []) if isinstance(trusted_read_directories, list) else []
        )
        self.relative_read_directories = list(relative_read_directories or [])
        self.strict_read_directories = list(strict_read_directories or [])
        self.read_path_violation_behavior = read_path_violation_behavior
        self.pipeline_mode = pipeline_mode
        self.env_overrides = {str(key): str(value) for key, value in (env_overrides or {}).items() if value is not None}
        self.telemetry_attributes = dict(telemetry_attributes or {})
        self.invocation_binding = invocation_binding
        self.snapshot_id = snapshot_id
        self.security_digest = security_digest
        self.execution_class = execution_class
        self.request_started = False
        self.ros_preflight_outcome = ros_preflight_outcome
        self.trusted_ros_account_context = trusted_ros_account_context
        self.permission_context = permission_context
        self.tool_result_directory = tool_result_directory
        self.ros_resource_attributes = ros_resource_attributes
        self.ros_allowed_values = ros_allowed_values
        self.ros_template_fields = ros_template_fields
        self.ros_validation_summary_only = ros_validation_summary_only

    def set_permission_context(self, permission_context: Any) -> None:
        self.permission_context = permission_context


@dataclass
class ToolResult:
    """Result returned from tool execution.

    Extended to support context modification:
    - new_messages: Additional messages to inject into conversation context.
    - context_modifier: Callback to modify the execution context
      (e.g., add tool permissions, override model, override effort).
    """

    content: str
    is_error: bool = False
    new_messages: list[dict[str, Any]] = field(default_factory=list)
    context_modifier: Callable[[dict], dict] | None = None
    metadata: dict[str, Any] | None = None
    # A successful terminal tool delivers the answer outside model history.
    terminal: bool = False

    @staticmethod
    def error(message: str) -> ToolResult:
        """Create an error result."""
        return ToolResult(content=message, is_error=True)

    @staticmethod
    def success(content: str) -> ToolResult:
        """Create a success result."""
        return ToolResult(content=content, is_error=False)


class Tool(ABC):
    """Abstract base class for all tools.

    Important for third-party tool authors: if your tool emits events to the
    UI (StackProgressEvent, DiagramEvent, etc.), you MUST override
    needs_event_queue() to return True. Otherwise the AgentLoop will not
    pass an event_queue and your event emissions will silently noop.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        """The unique name of the tool."""
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        """A description of what the tool does."""
        ...

    @property
    @abstractmethod
    def input_schema(self) -> dict[str, Any]:
        """JSON Schema defining the tool's input parameters."""
        ...

    @abstractmethod
    async def execute(self, *, tool_input: dict[str, Any], context: ToolContext) -> ToolResult:
        """Execute the tool with the given input.

        Args:
            tool_input: The input parameters as defined by input_schema.
            context: The execution context.

        Returns:
            The result of the tool execution.
        """
        ...

    def normalize_input(self, tool_input: dict[str, Any]) -> None:
        """Normalize tool input in-place before validation.

        Override in subclasses to handle parameter aliases.
        """

    def prepare_contextual_input(self, tool_input: dict[str, Any], context: Any) -> dict[str, Any]:
        """Resolve contextual operands identically for permission and execution.

        Implementations must be synchronous, idempotent, and leave the original
        model arguments unchanged. Invocation bindings continue to identify those
        original arguments.
        """
        return tool_input

    def validate_input(self, tool_input: dict[str, Any]) -> tuple[bool, str]:
        """Validate tool_input against input_schema using JSON Schema.

        Returns:
            (True, "") if valid, (False, error_message) if invalid.
        """
        self.normalize_input(tool_input)
        try:
            import jsonschema

            jsonschema.validate(instance=tool_input, schema=self.input_schema)
            return True, ""
        except jsonschema.ValidationError as e:
            return False, str(e.message)

    def validation_error_result(self, tool_input: dict[str, Any]) -> ToolResult | None:
        """Return a tool-specific safe validation error, or use the executor default."""

        return None

    def timeout_error_result(self, tool_input: dict[str, Any], timeout: float) -> ToolResult | None:
        """Return a tool-specific safe timeout error, or use the executor default."""

        return None

    def timeout_error_result_with_context(
        self,
        tool_input: dict[str, Any],
        timeout: float,
        context: ToolContext,
    ) -> ToolResult | None:
        """Return a context-aware timeout error while preserving legacy overrides."""

        del context
        return self.timeout_error_result(tool_input, timeout)

    def to_api_format(self) -> dict[str, Any]:
        """Convert tool definition to LLM API format (legacy OpenAI format)."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.input_schema,
            },
        }

    # --- UI rendering methods ---
    def render_tool_use_message(self, input: dict, *, verbose: bool = False) -> str | None:
        """Return detail text shown in parentheses after the tool name.

        Displayed as ``● ToolName(detail)`` in the UI.  Use this to show
        the key parameters of the tool invocation, e.g. file path, search
        pattern, or URL.
        """
        return None

    def render_tool_result_message(self, output: str, *, is_error: bool = False, verbose: bool = False) -> str | None:
        """Return result summary shown after ``⎿`` prefix.

        In non-verbose mode, return a short one-line summary (e.g.
        "Found 5 files").  In verbose mode, include more detail.
        """
        return None

    @property
    def render_verbose_result_in_transcript(self) -> bool:
        """Whether Ctrl+O transcript view may render this result verbosely.

        Normal tools keep transcript results compact to avoid dumping large file
        contents. Curated pipeline tools can opt in when their verbose renderer
        is intentionally bounded and formatted for transcript review.
        """
        return False

    def render_tool_use_error_message(self, error: str) -> str | None:
        """Return error text for display."""
        return None

    # --- Display info ---
    def user_facing_name(self, input: dict | None = None) -> str:
        """Short, human-readable tool name shown as the bold label in the UI.

        Should be a concise noun like "Read", "Search", or "Bash".
        Do NOT include parameter details here — use
        ``render_tool_use_message`` for that.  This name is also used in
        permission prompts (e.g. "Allow Read?").
        """
        return self.name

    def get_activity_description(self, input: dict | None = None) -> str | None:
        """Text shown in the spinner while the tool is executing."""
        return None

    def get_tool_use_summary(self, input: dict | None = None) -> str | None:
        """Optional one-line summary of the tool invocation."""
        return None

    def streaming_preview_fields(self) -> list[str]:
        """Top-level string fields to extract from partial input JSON during streaming.

        Returning a non-empty list lets the renderer show the tool header
        with these fields filled in before the full input JSON is parsed.
        Override to opt in; the default empty list means no streaming preview.
        """
        return []

    # --- Permission methods ---
    @property
    def supports_blanket_allow(self) -> bool:
        """Whether this tool supports blanket 'always allow this tool' permission."""
        return True

    @property
    def uses_operation_scoped_permissions(self) -> bool:
        """Whether this tool applies operation-level cloud permission rules."""
        return False

    @property
    def timeout(self) -> float | None:
        """Per-tool timeout in seconds. None means use the global default."""
        return None

    def execution_timeout(self, tool_input: dict[str, Any]) -> float | None:
        """Per-call timeout in seconds. Defaults to the tool-level timeout."""
        return self.timeout

    def has_unbounded_execution_wait(self, tool_input: dict[str, Any]) -> bool:
        """Whether a user-driven blocking wait must not use the tool timeout."""

        del tool_input
        return False

    def is_read_only(self, input: dict | None = None) -> bool:
        """Whether the tool only reads and never modifies state."""
        return False

    def is_concurrency_safe(self, tool_input: dict[str, Any]) -> bool:
        """Whether this tool can safely run concurrently with other tools.
        By default, read-only tools are concurrency safe.
        """
        return self.is_read_only(tool_input)

    @property
    def requires_runtime_execution_class(self) -> bool:
        """Whether concurrency must come from the approved permission handoff."""

        return False

    def is_destructive(self, input: dict | None = None) -> bool:
        """Whether the tool performs destructive operations."""
        return False

    def permission_audit_operation(self, input: dict | None = None) -> dict[str, object]:
        """Static operation metadata for permission audit records.

        This must be cheap and side-effect free because permission rules may
        use it before running tool-specific permission checks.
        """
        return {}

    def needs_event_queue(self) -> bool:
        """Override to return True if this tool emits ToolEmittedEvent subclasses.

        Default False. If True, AgentLoop passes an event_queue kwarg to the
        tool's execute() method. Without it, calls to event_queue.put() are
        unreachable and the UI sees nothing.

        In-tree tools that override this: AgentTool, ROSStackTool,
        ROSStackInstancesTool, ShowDiagramTool, ShowCandidateDetailTool.
        """
        return False

    async def check_permissions(self, input: dict, context=None) -> "PermissionResult":
        """Check permissions"""
        from iac_code.types.permissions import PermissionResult

        if self.is_read_only(input):
            return PermissionResult(behavior="allow")
        return PermissionResult(behavior="ask", message=_("Allow {}?").format(self.user_facing_name(input)))


def prepare_contextual_tool_input(tool: Any, tool_input: dict[str, Any], context: Any) -> dict[str, Any]:
    # Look up the implementation on the class, not arbitrary dynamic attributes
    # of legacy duck-typed tools and test doubles.
    prepare = getattr(type(tool), "prepare_contextual_input", None)
    return prepare(tool, tool_input, context) if callable(prepare) else tool_input


class ToolRegistry:
    """Registry for managing available tools."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        """Register a tool."""
        self._tools[tool.name] = tool

    def unregister(self, name: str) -> None:
        """Unregister a tool if it exists."""
        self._tools.pop(name, None)

    def get(self, name: str) -> Tool | None:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[Tool]:
        """List all registered tools."""
        return list(self._tools.values())

    def to_api_format(self) -> list[dict[str, Any]]:
        """Convert all tools to LLM API format (legacy OpenAI format)."""
        return [tool.to_api_format() for tool in self._tools.values()]

    def clone(self) -> "ToolRegistry":
        """Create an independent copy of this registry.

        Primarily used by the pipeline subsystem when constructing per-step
        tool subsets via clone() + filter()/exclude(). Not typically needed
        in normal mode.
        """
        new_reg = ToolRegistry()
        for tool in self._tools.values():
            new_reg.register(tool)
        return new_reg

    def filter(self, allowed_names: list[str]) -> "ToolRegistry":
        """Return a new registry containing only tools whose name is in `allowed_names`.

        Pipeline subsystem only — see pipeline.yaml `tools.include`.
        """
        new_reg = ToolRegistry()
        for name in allowed_names:
            tool = self._tools.get(name)
            if tool is not None:
                new_reg.register(tool)
        return new_reg

    def exclude(self, names: list[str]) -> "ToolRegistry":
        """Return a new registry with the named tools removed.

        Pipeline subsystem only — see pipeline.yaml `tools.exclude`.
        """
        new_reg = ToolRegistry()
        for name, tool in self._tools.items():
            if name not in names:
                new_reg.register(tool)
        return new_reg

    def register_default_tools(self) -> None:
        """Register all default built-in tools."""
        from iac_code.tools.bash import BashTool
        from iac_code.tools.edit_file import EditFileTool
        from iac_code.tools.glob import GlobTool
        from iac_code.tools.grep import GrepTool
        from iac_code.tools.list_files import ListFilesTool
        from iac_code.tools.read_file import ReadFileTool
        from iac_code.tools.web_fetch import WebFetchTool
        from iac_code.tools.write_file import WriteFileTool

        self.register(ReadFileTool())
        self.register(WriteFileTool())
        self.register(EditFileTool())
        self.register(BashTool())
        self.register(ListFilesTool())
        self.register(GlobTool())
        self.register(GrepTool())
        self.register(WebFetchTool())
