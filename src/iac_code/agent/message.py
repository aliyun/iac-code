"""Core message types for the agent system."""

from __future__ import annotations

import re
import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field, PrivateAttr


class TextBlock(BaseModel):
    """A text content block."""

    type: Literal["text"] = "text"
    text: str


class ToolUseBlock(BaseModel):
    """A tool use request block from the assistant."""

    type: Literal["tool_use"] = "tool_use"
    id: str = Field(default_factory=lambda: f"toolu_{uuid.uuid4().hex[:24]}")
    name: str
    input: dict[str, Any] = Field(default_factory=dict)
    provider_metadata: dict[str, Any] = Field(default_factory=dict)


class ToolResultBlock(BaseModel):
    """A tool result block sent back to the assistant."""

    type: Literal["tool_result"] = "tool_result"
    tool_use_id: str
    content: str
    is_error: bool = False
    metadata: dict[str, Any] = Field(default_factory=dict)
    _model_note: str = PrivateAttr(default="")

    def with_model_note(self, note: str) -> ToolResultBlock:
        """Keep guidance for model requests out of the persisted tool result."""
        self._model_note = note
        return self

    @property
    def model_content(self) -> str:
        """Project the API body before appending ephemeral guidance. Keep stored results intact."""
        content = self.content
        if not self.is_error and "aliyun_http" in self.metadata:
            from iac_code.tools.cloud.aliyun.api_hooks import project_model_content

            content = project_model_content(self.metadata, content)
        return f"{content}\n\n{self._model_note}" if self._model_note else content


class ThinkingBlock(BaseModel):
    """An assistant reasoning/thinking block.

    Used to round-trip reasoning content for models that require it
    (DeepSeek V4 thinking mode, Qwen thinking mode, Anthropic extended thinking).
    """

    type: Literal["thinking"] = "thinking"
    thinking: str
    provider_metadata: dict[str, Any] = Field(default_factory=dict)


class RedactedThinkingBlock(BaseModel):
    """Opaque encrypted thinking that must be returned unchanged."""

    type: Literal["redacted_thinking"] = "redacted_thinking"
    data: str
    provider_metadata: dict[str, Any] = Field(default_factory=dict)


class ImageBlock(BaseModel):
    type: Literal["image"] = "image"
    media_type: str  # 'image/png' | 'image/jpeg' | 'image/gif' | 'image/webp'
    data: str  # base64
    ref_id: int | None = None


# Union type for all content blocks
ContentBlock = TextBlock | ToolUseBlock | ToolResultBlock | ThinkingBlock | RedactedThinkingBlock | ImageBlock

RECALLED_MEMORY_METADATA_TYPE = "recalled_memory"
RECALLED_MEMORY_MARKER = "Relevant persistent memories recalled for this conversation"


def _normalize_recalled_memory_filenames(filenames: list[str]) -> list[str]:
    """Normalize recalled memory filenames while preserving first-seen order."""
    normalized: list[str] = []
    seen: set[str] = set()
    for filename in filenames:
        name = filename.strip()
        if not name or "/" in name or "\\" in name:
            continue
        if not name.endswith(".md"):
            name = f"{name}.md"
        if name in seen:
            continue
        normalized.append(name)
        seen.add(name)
    return normalized


def format_recalled_memory_message(content: str) -> str:
    """Format recalled memory content as a hidden system reminder."""
    return "<system-reminder>\n{}:\n\n{}\n</system-reminder>".format(RECALLED_MEMORY_MARKER, content.strip())


class Message(BaseModel):
    """A single message in the conversation."""

    role: Literal["user", "assistant"]
    content: str | list[ContentBlock]
    token_count: int = 0
    elapsed_seconds: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)

    def get_text(self) -> str:
        """Extract text content from the message."""
        if isinstance(self.content, str):
            return self.content
        return "\n".join(block.text for block in self.content if isinstance(block, TextBlock))

    def get_tool_use_blocks(self) -> list[ToolUseBlock]:
        """Extract tool use blocks from the message."""
        if isinstance(self.content, str):
            return []
        return [block for block in self.content if isinstance(block, ToolUseBlock)]

    def has_tool_use(self) -> bool:
        """Check if this message contains tool use blocks."""
        return len(self.get_tool_use_blocks()) > 0

    def to_dict(self) -> dict:
        """Serialize to a JSON-compatible dict for JSONL persistence."""
        return self.model_dump()

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        """Deserialize from a dict."""
        normalized = dict(data)
        if is_legacy_compaction_summary_storage_row(normalized):
            metadata = normalized.get("metadata")
            normalized["metadata"] = dict(metadata) if isinstance(metadata, dict) else {}
            normalized["metadata"]["type"] = COMPACTION_SUMMARY_METADATA_TYPE
            normalized["metadata"]["legacy"] = True
        return cls.model_validate(normalized)

    def to_api_format(self) -> dict:
        """Convert to API-compatible format for litellm."""
        if isinstance(self.content, str):
            return {"role": self.role, "content": self.content}

        content_list: list[dict[str, Any]] = []
        for block in self.content:
            if isinstance(block, TextBlock):
                content_list.append({"type": "text", "text": block.text})
            elif isinstance(block, ToolUseBlock):
                tool_item: dict[str, Any] = {
                    "type": "tool_use",
                    "id": block.id,
                    "name": block.name,
                    "input": block.input,
                }
                if block.provider_metadata:
                    tool_item["provider_metadata"] = block.provider_metadata
                content_list.append(tool_item)
            elif isinstance(block, ToolResultBlock):
                content_list.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.tool_use_id,
                        "content": block.model_content,
                        "is_error": block.is_error,
                    }
                )
            elif isinstance(block, ThinkingBlock):
                thinking_item: dict[str, Any] = {"type": "thinking", "thinking": block.thinking}
                if block.provider_metadata:
                    thinking_item["provider_metadata"] = block.provider_metadata
                content_list.append(thinking_item)
            elif isinstance(block, RedactedThinkingBlock):
                redacted_item: dict[str, Any] = {"type": "redacted_thinking", "data": block.data}
                if block.provider_metadata:
                    redacted_item["provider_metadata"] = block.provider_metadata
                content_list.append(redacted_item)
            elif isinstance(block, ImageBlock):
                content_list.append({"type": "image", "media_type": block.media_type, "data": block.data})
        return {"role": self.role, "content": content_list}


def create_recalled_memory_message(content: str, selected_files: list[str]) -> Message:
    """Create a hidden user message containing automatically recalled memories."""
    files = _normalize_recalled_memory_filenames(selected_files)
    return Message(
        role="user",
        content=format_recalled_memory_message(content),
        metadata={
            "type": RECALLED_MEMORY_METADATA_TYPE,
            "source": "auto_memory",
            "selected_files": files,
        },
    )


def is_recalled_memory_message(message: Message) -> bool:
    """Return True when a message was generated for recalled memory context."""
    return message.metadata.get("type") == RECALLED_MEMORY_METADATA_TYPE


OUTPUT_LIMIT_CONTINUATION_METADATA_TYPE = "output_limit_continuation"
HIDDEN_CONTEXT_METADATA_TYPES = frozenset({RECALLED_MEMORY_METADATA_TYPE, OUTPUT_LIMIT_CONTINUATION_METADATA_TYPE})


def is_hidden_context_message(message: Message) -> bool:
    """Memory context and automatic continuation prompts are not user-authored turns."""
    return message.metadata.get("type") in HIDDEN_CONTEXT_METADATA_TYPES


COMPACTION_SUMMARY_METADATA_TYPE = "compaction_summary"

# 压缩标记在存储/LLM 上下文里排在其保留尾部（recent）之前（有效切片须从标记起始才带得上最近
# 上下文），但标记是在压缩那一刻创建的、时间上晚于尾部。这里记录「标记之后、时间上却早于它的
# 保留尾部消息条数」，供可见转录把边界下沉到尾部之后、还原到压缩真实发生的位置。
COMPACTION_SUMMARY_TAIL_METADATA_KEY = "preserved_tail"

_LEGACY_COMPACTION_SUMMARY_PREFIX = "[Conversation Summary]"
_COMPACTION_METADATA_INTRODUCED_VERSION = (0, 9, 1)
_SEMVER_PREFIX_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)")


def is_legacy_compaction_summary_storage_row(data: dict[str, Any]) -> bool:
    """Return whether a pre-metadata persisted row is an old compaction marker."""
    metadata = data.get("metadata")
    if isinstance(metadata, dict) and metadata.get("type") == COMPACTION_SUMMARY_METADATA_TYPE:
        return False
    if data.get("role") != "user":
        return False
    content = data.get("content")
    if not isinstance(content, str) or not content.startswith(_LEGACY_COMPACTION_SUMMARY_PREFIX):
        return False
    version = data.get("version")
    match = _SEMVER_PREFIX_RE.match(version) if isinstance(version, str) else None
    if match is None:
        return False
    return tuple(int(part) for part in match.groups()) < _COMPACTION_METADATA_INTRODUCED_VERSION


def create_compaction_summary_message(summary: str) -> Message:
    """内联压缩标记：role=user，content 为 LLM 就绪的摘要文本。"""
    return Message(
        role="user",
        content=f"{_LEGACY_COMPACTION_SUMMARY_PREFIX}\n{summary}",
        metadata={"type": COMPACTION_SUMMARY_METADATA_TYPE},
    )


def compaction_summary_tail_count(message: Message) -> int:
    """标记后属于保留尾部（时间上早于标记）的消息条数；旧会话无此字段时为 0。"""
    value = message.metadata.get(COMPACTION_SUMMARY_TAIL_METADATA_KEY)
    return value if isinstance(value, int) and value > 0 else 0


def is_compaction_summary_message(message: Message) -> bool:
    """Return whether a message is an explicit or migrated compaction marker."""
    return message.metadata.get("type") == COMPACTION_SUMMARY_METADATA_TYPE


def get_recalled_memory_files(message: Message) -> list[str]:
    """Return normalized selected files for recalled-memory messages."""
    if not is_recalled_memory_message(message):
        return []

    selected_files = message.metadata.get("selected_files")
    if not isinstance(selected_files, list):
        return []

    filenames = [filename for filename in selected_files if isinstance(filename, str)]
    return _normalize_recalled_memory_filenames(filenames)


class Conversation(BaseModel):
    """Manages the conversation message history."""

    messages: list[Message] = Field(default_factory=list)

    def add_user_message(self, content: str | list[ContentBlock]) -> Message:
        """Add a user message to the conversation."""
        msg = Message(role="user", content=content)
        self.messages.append(msg)
        return msg

    def add_assistant_message(self, content: str | list[ContentBlock]) -> Message:
        """Add an assistant message to the conversation."""
        msg = Message(role="assistant", content=content)
        self.messages.append(msg)
        return msg

    def add_tool_results(self, tool_results: list[ToolResultBlock]) -> Message:
        """Add tool results as a user message."""
        msg = Message(role="user", content=list(tool_results))
        self.messages.append(msg)
        return msg

    def to_api_format(self) -> list[dict]:
        """Convert the entire conversation to API format."""
        return [msg.to_api_format() for msg in self.messages]

    def to_api_messages(self) -> list[dict]:
        """Alias for to_api_format() for clarity in context management."""
        return self.to_api_format()

    def get_total_tokens(self) -> int:
        """Sum token counts across all messages."""
        return sum(msg.token_count for msg in self.messages)

    def replace_messages(self, messages: list[Message]) -> None:
        """Replace all messages (used after compaction)."""
        self.messages = messages
