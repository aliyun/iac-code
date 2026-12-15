"""Centralized thinking-mode registry keyed by (provider_key, model_name).

Two-layer registry: outer key is the provider key (matches ``auth.py``
``key_name`` and ``settings.yml`` ``providers.<key>``); inner key is the model
name. The same model name can appear under multiple providers with different
specs — e.g. ``deepseek-v4-pro`` is ``OPENAI`` family on the official DeepSeek
endpoint but ``DASHSCOPE`` family when proxied through Aliyun's compatible-mode
service.

Wire-format assembly lives in each provider subclass's
``_build_thinking_kwargs()``. This module only declares capabilities.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class EffortLevel(Enum):
    MINIMAL = "minimal"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    XHIGH = "xhigh"
    MAX = "max"
    ULTRA = "ultra"
    NONE = "none"
    AUTO = "auto"


EFFORT_ORDER: list[EffortLevel] = [
    EffortLevel.NONE,
    EffortLevel.MINIMAL,
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
    EffortLevel.MAX,
    EffortLevel.ULTRA,
    EffortLevel.AUTO,
]


EFFORT_SYMBOLS: dict[EffortLevel, str] = {
    EffortLevel.NONE: "◇",
    EffortLevel.MINIMAL: "◈",
    EffortLevel.LOW: "◆",
    EffortLevel.MEDIUM: "◆◆",
    EffortLevel.HIGH: "◆◆◆",
    EffortLevel.XHIGH: "◆◆◆◆",
    EffortLevel.MAX: "◆◆◆◆◆",
    EffortLevel.ULTRA: "◆◆◆◆◆◆",
    EffortLevel.AUTO: "◆",
}


class ThinkingFamily(Enum):
    """The model's thinking protocol family. Wire format depends on provider."""

    NONE = "none"
    ANTHROPIC = "anthropic"
    ANTHROPIC_ADAPTIVE = "anthropic_adaptive"
    OPENAI = "openai"  # reasoning_effort
    DASHSCOPE = "dashscope"  # extra_body.enable_thinking [+ thinking_budget]
    GEMINI = "gemini"
    KIMI = "kimi"  # K3 uses reasoning_effort; K2.7-code is always-on; older K2 uses extra_body.thinking
    MINIMAX = "minimax"  # Anthropic-compatible thinking.type=adaptive for MiniMax-M3
    ZHIPU = "zhipu"  # extra_body.thinking.type=enabled
    VOLCENGINE = "volcengine"  # thinking.type + reasoning_effort; opaque encrypted_content


@dataclass(frozen=True)
class ThinkingSpec:
    family: ThinkingFamily
    allowed_efforts: tuple[EffortLevel, ...] = ()
    default_effort: EffortLevel | None = None
    default_thinking_budget: int | None = None
    supports_thinking_budget: bool = False
    uses_reasoning_effort_param: bool = False
    adaptive_always_on: bool = False
    supports_disable: bool = True
    thinking_enabled_by_default: bool = False
    disable_forbidden_efforts: tuple[EffortLevel, ...] = ()
    disabled_thinking_type: str = "disabled"
    bind_thinking_to_prefix: bool = False
    effort_aliases: tuple[tuple[str, str], ...] = ()
    # Responses can use an effort value where Chat uses a separate disable switch.
    responses_disable_effort: str | None = None
    # None inherits Chat aliases; an explicit tuple describes this protocol only.
    responses_effort_aliases: tuple[tuple[str, str], ...] | None = None

    @property
    def supports_effort(self) -> bool:
        return bool(self.allowed_efforts)

    @property
    def effort_values(self) -> tuple[str, ...]:
        """Return every user-selectable effort as its persisted string value."""
        return tuple(effort.value for effort in self.allowed_efforts)

    @property
    def default_effort_value(self) -> str | None:
        return self.default_effort.value if self.default_effort is not None else None

    @property
    def effort_range(self) -> tuple[EffortLevel, EffortLevel] | None:
        if not self.allowed_efforts:
            return None
        return self.allowed_efforts[0], self.allowed_efforts[-1]


# ---------------------------------------------------------------------------
# Per-(provider, model) registry
# ---------------------------------------------------------------------------


_OPENAI_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.NONE,
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
)

_OPENAI_GPT56_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.NONE,
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
    EffortLevel.MAX,
)

_OPENAI_GPT6_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
    EffortLevel.MAX,
)

_OPENAI_CODEX_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
)

_OPENAI_O_SERIES_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
)

_GEMINI_3_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.MINIMAL,
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
)

# Gemini 3.7 Flash documents thinking levels low/medium/high and returns an
# error for ``minimal``.
_GEMINI_37_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
)

_GEMINI_25_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
)

_ANTHROPIC_MODERN_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
    EffortLevel.MAX,
    EffortLevel.AUTO,
)

_ANTHROPIC_46_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.MAX,
    EffortLevel.AUTO,
)

# The official DeepSeek endpoint exposes low/high/max — MEDIUM and XHIGH are
# intentionally skipped because the API rejects them.
_DEEPSEEK_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.HIGH,
    EffortLevel.MAX,
)

# Preserve the legacy V4 Flash vocabulary; dated models declare canonical
# levels and protocol-specific aliases independently below.
_DASHSCOPE_DEEPSEEK_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
    EffortLevel.MAX,
)

_GLM_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.NONE,
    EffortLevel.MINIMAL,
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
    EffortLevel.MAX,
)

_GLM51_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.NONE,
    EffortLevel.MINIMAL,
    EffortLevel.LOW,
    EffortLevel.MEDIUM,
    EffortLevel.HIGH,
    EffortLevel.XHIGH,
)

_KIMI_K3_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.HIGH,
    EffortLevel.MAX,
)

_ZHIPU_GLM52_EFFORTS: tuple[EffortLevel, ...] = (EffortLevel.HIGH, EffortLevel.MAX)

# GLM-5.3 always thinks; only low/high/max are documented and
# thinking.type=disabled is rejected.
_ZHIPU_GLM53_EFFORTS: tuple[EffortLevel, ...] = (
    EffortLevel.LOW,
    EffortLevel.HIGH,
    EffortLevel.MAX,
)


_NONE_SPEC = ThinkingSpec(family=ThinkingFamily.NONE)

_DASHSCOPE_KIMI_K27_CODE_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    supports_thinking_budget=True,
    supports_disable=False,
    thinking_enabled_by_default=True,
)

_DASHSCOPE_GLM52_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    _GLM_EFFORTS,
    uses_reasoning_effort_param=True,
)

_DASHSCOPE_GLM51_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    _GLM51_EFFORTS,
    uses_reasoning_effort_param=True,
)

_DASHSCOPE_QWEN4_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    (EffortLevel.LOW, EffortLevel.HIGH, EffortLevel.XHIGH),
    EffortLevel.HIGH,
    supports_thinking_budget=True,
    uses_reasoning_effort_param=True,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "low"), ("medium", "high"), ("max", "xhigh")),
    responses_disable_effort="none",
)

_DASHSCOPE_QWEN38_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    (EffortLevel.LOW, EffortLevel.MEDIUM, EffortLevel.XHIGH),
    EffortLevel.XHIGH,
    supports_thinking_budget=True,
    uses_reasoning_effort_param=True,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "low"), ("high", "xhigh"), ("max", "xhigh")),
    responses_disable_effort="none",
)

_DASHSCOPE_QWEN_HYBRID_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    supports_thinking_budget=True,
    thinking_enabled_by_default=True,
)

_DASHSCOPE_QWEN38_PREVIEW_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    (EffortLevel.LOW, EffortLevel.MEDIUM, EffortLevel.HIGH, EffortLevel.XHIGH),
    EffortLevel.XHIGH,
    uses_reasoning_effort_param=True,
    supports_disable=False,
    thinking_enabled_by_default=True,
)

_DASHSCOPE_KIMI_K3_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    (EffortLevel.MAX,),
    EffortLevel.MAX,
    uses_reasoning_effort_param=True,
    supports_disable=False,
)

_DASHSCOPE_HOSTED_KIMI_K3_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    _KIMI_K3_EFFORTS,
    EffortLevel.MAX,
    uses_reasoning_effort_param=True,
    thinking_enabled_by_default=True,
)

_DASHSCOPE_HOSTED_KIMI_K31_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    (EffortLevel.LOW, EffortLevel.MEDIUM, EffortLevel.HIGH, EffortLevel.MAX),
    EffortLevel.MAX,
    uses_reasoning_effort_param=True,
    thinking_enabled_by_default=True,
)

_DASHSCOPE_STEP37_SPEC = ThinkingSpec(
    ThinkingFamily.OPENAI,
    (EffortLevel.LOW, EffortLevel.MEDIUM, EffortLevel.HIGH),
    uses_reasoning_effort_param=True,
    supports_disable=False,
    thinking_enabled_by_default=True,
)

_DASHSCOPE_ZHIPU_GLM53_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    _ZHIPU_GLM53_EFFORTS,
    EffortLevel.MAX,
    uses_reasoning_effort_param=True,
    supports_disable=False,
    thinking_enabled_by_default=True,
)

_ANTHROPIC_ADAPTIVE_SPEC = ThinkingSpec(
    ThinkingFamily.ANTHROPIC_ADAPTIVE,
    _ANTHROPIC_MODERN_EFFORTS,
    EffortLevel.HIGH,
)

_ANTHROPIC_OPUS5_SPEC = ThinkingSpec(
    ThinkingFamily.ANTHROPIC_ADAPTIVE,
    _ANTHROPIC_MODERN_EFFORTS,
    EffortLevel.HIGH,
    thinking_enabled_by_default=True,
    disable_forbidden_efforts=(EffortLevel.XHIGH, EffortLevel.MAX),
)

_ANTHROPIC_46_ADAPTIVE_SPEC = ThinkingSpec(
    ThinkingFamily.ANTHROPIC_ADAPTIVE,
    _ANTHROPIC_46_EFFORTS,
    EffortLevel.HIGH,
    supports_thinking_budget=True,
)

_ANTHROPIC_ADAPTIVE_ALWAYS_ON_SPEC = ThinkingSpec(
    ThinkingFamily.ANTHROPIC_ADAPTIVE,
    _ANTHROPIC_MODERN_EFFORTS,
    EffortLevel.HIGH,
    adaptive_always_on=True,
    supports_disable=False,
)
_ANTHROPIC_FABLE51_SPEC = ThinkingSpec(
    ThinkingFamily.ANTHROPIC_ADAPTIVE,
    (
        EffortLevel.LOW,
        EffortLevel.MEDIUM,
        EffortLevel.HIGH,
        EffortLevel.XHIGH,
        EffortLevel.MAX,
    ),
    EffortLevel.HIGH,
    adaptive_always_on=True,
    supports_disable=False,
    bind_thinking_to_prefix=True,
)

_OPENAI_GPT56_SPEC = ThinkingSpec(
    ThinkingFamily.OPENAI, _OPENAI_GPT56_EFFORTS, EffortLevel.MEDIUM, thinking_enabled_by_default=True
)
_OPENAI_GPT6_ALWAYS_ON_SPEC = ThinkingSpec(
    ThinkingFamily.OPENAI,
    _OPENAI_GPT6_EFFORTS,
    EffortLevel.MEDIUM,
    supports_disable=False,
    thinking_enabled_by_default=True,
)
_OPENAI_GPT55_SPEC = ThinkingSpec(
    ThinkingFamily.OPENAI, _OPENAI_EFFORTS, EffortLevel.MEDIUM, thinking_enabled_by_default=True
)
_OPENAI_REASONING_SPEC = ThinkingSpec(ThinkingFamily.OPENAI, _OPENAI_EFFORTS, EffortLevel.HIGH)
_OPENAI_CODEX_SPEC = ThinkingSpec(
    ThinkingFamily.OPENAI,
    _OPENAI_CODEX_EFFORTS,
    EffortLevel.MEDIUM,
    supports_disable=False,
    thinking_enabled_by_default=True,
)
_OPENAI_O_SERIES_SPEC = ThinkingSpec(ThinkingFamily.OPENAI, _OPENAI_O_SERIES_EFFORTS, EffortLevel.HIGH)
_DEEPSEEK_SPEC = ThinkingSpec(
    ThinkingFamily.OPENAI,
    _DEEPSEEK_EFFORTS,
    EffortLevel.HIGH,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "low"), ("medium", "high"), ("xhigh", "high"), ("ultra", "max")),
    responses_disable_effort="none",
)
_DASHSCOPE_DEEPSEEK_V41_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    _DEEPSEEK_EFFORTS,
    EffortLevel.HIGH,
    uses_reasoning_effort_param=True,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "low"), ("medium", "high"), ("xhigh", "high"), ("ultra", "max")),
    responses_disable_effort="none",
    responses_effort_aliases=(("minimal", "low"), ("medium", "high"), ("xhigh", "high")),
)
_DASHSCOPE_DEEPSEEK_PRO_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    (EffortLevel.HIGH, EffortLevel.MAX),
    EffortLevel.HIGH,
    uses_reasoning_effort_param=True,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "high"), ("low", "high"), ("medium", "high"), ("xhigh", "max")),
    responses_disable_effort="none",
)
_DASHSCOPE_DEEPSEEK_DATED_SPEC = ThinkingSpec(
    ThinkingFamily.DASHSCOPE,
    _DEEPSEEK_EFFORTS,
    EffortLevel.HIGH,
    uses_reasoning_effort_param=True,
    thinking_enabled_by_default=True,
    effort_aliases=(("medium", "high"), ("xhigh", "high")),
    responses_disable_effort="none",
    responses_effort_aliases=(("minimal", "low"), ("medium", "high"), ("xhigh", "max")),
)
_KIMI_K3_SPEC = ThinkingSpec(ThinkingFamily.KIMI, _KIMI_K3_EFFORTS, EffortLevel.MAX)
_KIMI_K31_SPEC = ThinkingSpec(
    ThinkingFamily.KIMI,
    _KIMI_K3_EFFORTS,
    EffortLevel.MAX,
    supports_disable=False,
    thinking_enabled_by_default=True,
)
_KIMI_CODE_K31_SPEC = ThinkingSpec(
    ThinkingFamily.KIMI,
    _KIMI_K3_EFFORTS,
    EffortLevel.HIGH,
    supports_disable=False,
    thinking_enabled_by_default=True,
    effort_aliases=(("ultra", "max"), ("xhigh", "max"), ("medium", "high"), ("minimum", "low"), ("light", "low")),
)
_KIMI_CODE_K3_SPEC = ThinkingSpec(
    ThinkingFamily.KIMI,
    _KIMI_K3_EFFORTS,
    EffortLevel.HIGH,
    thinking_enabled_by_default=True,
    effort_aliases=(("ultra", "max"), ("xhigh", "max"), ("medium", "high"), ("minimum", "low"), ("light", "low")),
)
_KIMI_CODE_K28_SPEC = ThinkingSpec(
    ThinkingFamily.KIMI,
    _KIMI_K3_EFFORTS,
    EffortLevel.MAX,
    thinking_enabled_by_default=True,
    effort_aliases=(("ultra", "max"), ("xhigh", "max"), ("medium", "high"), ("minimum", "low"), ("light", "low")),
)
_KIMI_ALWAYS_ON_SPEC = ThinkingSpec(
    ThinkingFamily.KIMI,
    supports_disable=False,
    thinking_enabled_by_default=True,
)
_MINIMAX_ALWAYS_ON_SPEC = ThinkingSpec(
    ThinkingFamily.MINIMAX,
    supports_disable=False,
    thinking_enabled_by_default=True,
)
_MINIMAX_M31_SPEC = ThinkingSpec(
    ThinkingFamily.MINIMAX,
    _OPENAI_GPT6_EFFORTS,
    EffortLevel.MAX,
    supports_disable=False,
    thinking_enabled_by_default=True,
)
_VOLCENGINE_SEED_SPEC = ThinkingSpec(
    ThinkingFamily.VOLCENGINE,
    (EffortLevel.NONE, EffortLevel.LOW, EffortLevel.MEDIUM, EffortLevel.HIGH),
    EffortLevel.HIGH,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "none"), ("xhigh", "high"), ("max", "high")),
)
_VOLCENGINE_SEED20_SPEC = ThinkingSpec(
    ThinkingFamily.VOLCENGINE,
    (EffortLevel.NONE, EffortLevel.LOW, EffortLevel.MEDIUM, EffortLevel.HIGH),
    EffortLevel.MEDIUM,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "none"), ("xhigh", "high"), ("max", "high")),
)
_VOLCENGINE_DEEPSEEK_SPEC = ThinkingSpec(
    ThinkingFamily.VOLCENGINE,
    (EffortLevel.NONE, *_DEEPSEEK_EFFORTS),
    EffortLevel.HIGH,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "none"), ("medium", "low"), ("xhigh", "high")),
)
_VOLCENGINE_DEEPSEEK41_SPEC = ThinkingSpec(
    ThinkingFamily.VOLCENGINE,
    (EffortLevel.NONE, *_DEEPSEEK_EFFORTS),
    EffortLevel.HIGH,
    thinking_enabled_by_default=True,
    effort_aliases=(("minimal", "low"), ("medium", "high"), ("xhigh", "high"), ("ultra", "max")),
)
_VOLCENGINE_GLM_SPEC = ThinkingSpec(
    ThinkingFamily.VOLCENGINE,
    _ZHIPU_GLM53_EFFORTS,
    EffortLevel.MAX,
    supports_disable=False,
    thinking_enabled_by_default=True,
    effort_aliases=(("none", "low"), ("minimal", "low"), ("medium", "high"), ("xhigh", "max")),
)
_VOLCENGINE_KIMI_SPEC = ThinkingSpec(
    ThinkingFamily.VOLCENGINE,
    _KIMI_K3_EFFORTS,
    EffortLevel.MAX,
    supports_disable=False,
    thinking_enabled_by_default=True,
    effort_aliases=(("medium", "low"), ("xhigh", "max")),
)
_ZHIPU_GLM52_SPEC = ThinkingSpec(
    ThinkingFamily.ZHIPU,
    _ZHIPU_GLM52_EFFORTS,
    EffortLevel.MAX,
    uses_reasoning_effort_param=True,
)
_ZHIPU_GLM53_SPEC = ThinkingSpec(
    ThinkingFamily.ZHIPU,
    _ZHIPU_GLM53_EFFORTS,
    EffortLevel.MAX,
    uses_reasoning_effort_param=True,
    supports_disable=False,
    thinking_enabled_by_default=True,
)


MODEL_THINKING: dict[str, dict[str, ThinkingSpec]] = {
    "anthropic": {
        "claude-fable-5-2": _ANTHROPIC_FABLE51_SPEC,
        "claude-fable-5-1": _ANTHROPIC_FABLE51_SPEC,
        "claude-opus-5-5": ThinkingSpec(
            ThinkingFamily.ANTHROPIC_ADAPTIVE,
            _OPENAI_GPT6_EFFORTS,
            EffortLevel.MEDIUM,
            adaptive_always_on=True,
            supports_disable=False,
            thinking_enabled_by_default=True,
            bind_thinking_to_prefix=True,
        ),
        "claude-sonnet-5-5": ThinkingSpec(
            ThinkingFamily.ANTHROPIC_ADAPTIVE,
            _OPENAI_GPT6_EFFORTS,
            EffortLevel.HIGH,
            thinking_enabled_by_default=True,
            disabled_thinking_type="between_tools",
            disable_forbidden_efforts=(EffortLevel.XHIGH, EffortLevel.MAX),
            bind_thinking_to_prefix=True,
        ),
        "claude-haiku-5-5": ThinkingSpec(
            ThinkingFamily.ANTHROPIC_ADAPTIVE,
            _OPENAI_GPT6_EFFORTS,
            EffortLevel.MEDIUM,
            thinking_enabled_by_default=True,
            disable_forbidden_efforts=(EffortLevel.XHIGH, EffortLevel.MAX),
            bind_thinking_to_prefix=True,
        ),
        "claude-fable-5": _ANTHROPIC_ADAPTIVE_ALWAYS_ON_SPEC,
        "claude-opus-5": _ANTHROPIC_OPUS5_SPEC,
        "claude-sonnet-5": _ANTHROPIC_ADAPTIVE_SPEC,
        "claude-opus-4-8": _ANTHROPIC_ADAPTIVE_SPEC,
        "claude-opus-4-7": _ANTHROPIC_ADAPTIVE_SPEC,
        "claude-opus-4-6": _ANTHROPIC_46_ADAPTIVE_SPEC,
        "claude-sonnet-4-6": _ANTHROPIC_46_ADAPTIVE_SPEC,
        "claude-sonnet-4-6-1m": _ANTHROPIC_46_ADAPTIVE_SPEC,
        "claude-haiku-4-5-20251001": ThinkingSpec(
            ThinkingFamily.ANTHROPIC,
            _ANTHROPIC_MODERN_EFFORTS,
            EffortLevel.HIGH,
            supports_thinking_budget=True,
        ),
    },
    "openai": {
        "gpt-6.3-astra": _OPENAI_GPT6_ALWAYS_ON_SPEC,
        "gpt-6.2-astra": _OPENAI_GPT6_ALWAYS_ON_SPEC,
        "gpt-6.2-sol": _OPENAI_GPT6_ALWAYS_ON_SPEC,
        "gpt-6.1-sol": ThinkingSpec(
            ThinkingFamily.OPENAI,
            _OPENAI_GPT6_EFFORTS,
            EffortLevel.MEDIUM,
            supports_disable=False,
            thinking_enabled_by_default=True,
        ),
        "gpt-6.1-terra": ThinkingSpec(
            ThinkingFamily.OPENAI,
            (EffortLevel.NONE, *_OPENAI_GPT6_EFFORTS),
            EffortLevel.MEDIUM,
            thinking_enabled_by_default=True,
        ),
        "gpt-6-astra": _OPENAI_GPT6_ALWAYS_ON_SPEC,
        "gpt-6-sol": ThinkingSpec(
            ThinkingFamily.OPENAI,
            (EffortLevel.NONE, *_OPENAI_GPT6_EFFORTS),
            EffortLevel.MEDIUM,
            thinking_enabled_by_default=True,
        ),
        "gpt-6-luna": ThinkingSpec(
            ThinkingFamily.OPENAI,
            (EffortLevel.NONE, *_OPENAI_GPT6_EFFORTS),
            EffortLevel.MEDIUM,
            thinking_enabled_by_default=True,
        ),
        "gpt-5.6": _OPENAI_GPT56_SPEC,
        "gpt-5.6-sol": _OPENAI_GPT56_SPEC,
        "gpt-5.6-terra": _OPENAI_GPT56_SPEC,
        "gpt-5.6-luna": _OPENAI_GPT56_SPEC,
        "gpt-5.5": _OPENAI_GPT55_SPEC,
        "gpt-5.4": _OPENAI_REASONING_SPEC,
        "gpt-5.4-mini": _OPENAI_REASONING_SPEC,
        "gpt-5.4-nano": _OPENAI_REASONING_SPEC,
        "gpt-5.3-codex": _OPENAI_CODEX_SPEC,
        "gpt-5.2-codex": _OPENAI_CODEX_SPEC,
        "gpt-5.2": _OPENAI_REASONING_SPEC,
        "o3": _OPENAI_O_SERIES_SPEC,
        "o4-mini": _OPENAI_O_SERIES_SPEC,
    },
    "deepseek": {
        "deepseek-flash": _DEEPSEEK_SPEC,
        "deepseek-v4-pro": _DEEPSEEK_SPEC,
        "deepseek-v4-flash": _DEEPSEEK_SPEC,
        "deepseek-v4-flash-vision-exp": _DEEPSEEK_SPEC,
    },
    "dashscope": {
        "qwen4-max": _DASHSCOPE_QWEN4_SPEC,
        "qwen4-35b-a3b": _DASHSCOPE_QWEN4_SPEC,
        # Live Bailian verification: enable_thinking=False is rejected; True is
        # accepted. Effort levels and independent budgets remain unverified.
        "glm-5.4": ThinkingSpec(ThinkingFamily.DASHSCOPE, supports_disable=False, thinking_enabled_by_default=True),
        "ZHIPU/GLM-5.4": _DASHSCOPE_ZHIPU_GLM53_SPEC,
        "MiniMax/MiniMax-M4": _MINIMAX_M31_SPEC,
        "kimi-k3.1-pro": _DASHSCOPE_HOSTED_KIMI_K31_SPEC,
        "kimi-k3.1-pro-prime": _DASHSCOPE_HOSTED_KIMI_K31_SPEC,
        "stepfun/step-5": _DASHSCOPE_STEP37_SPEC,
        "antdigital/Ling-3.1-flash": ThinkingSpec(ThinkingFamily.DASHSCOPE, thinking_enabled_by_default=True),
        "antdigital/ling-3.2-air": ThinkingSpec(ThinkingFamily.DASHSCOPE, thinking_enabled_by_default=True),
        "Xing/Xing4.1-Preview": ThinkingSpec(ThinkingFamily.DASHSCOPE, thinking_enabled_by_default=True),
        "glm-5.3-prime": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            _ZHIPU_GLM53_EFFORTS,
            EffortLevel.LOW,
            uses_reasoning_effort_param=True,
            supports_disable=False,
            thinking_enabled_by_default=True,
        ),
        "qwen3.8-omni-flash": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            _GLM_EFFORTS,
            EffortLevel.XHIGH,
            uses_reasoning_effort_param=True,
            thinking_enabled_by_default=True,
        ),
        "qwen3.8-max": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.8-max-0902": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.8-max-prime": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.8-flash": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.8-2.4t-a95b": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.8-27b": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.7-max": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.7-plus": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.7-flash": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.6-max-preview": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.6-plus": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.6-flash": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.6-35b-a3b": _DASHSCOPE_QWEN_HYBRID_SPEC,
        "qwen3.6-27b": _DASHSCOPE_QWEN_HYBRID_SPEC,
        "qwen3.5-plus": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.5-flash": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen-plus": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen-flash": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwq-plus": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "kimi-k2.6": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "kimi-k2.5": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "kimi-k2.7-code": _DASHSCOPE_KIMI_K27_CODE_SPEC,
        "kimi-k3": _DASHSCOPE_HOSTED_KIMI_K3_SPEC,
        "kimi/kimi-k3": _DASHSCOPE_KIMI_K3_SPEC,
        "kimi/kimi-k3.1-pro": _DASHSCOPE_KIMI_K3_SPEC,
        "kimi/kimi-k3.1-pro-highspeed": _DASHSCOPE_KIMI_K3_SPEC,
        "glm-5.3": _DASHSCOPE_ZHIPU_GLM53_SPEC,
        "glm-5.2-fast-preview": _DASHSCOPE_GLM52_SPEC,
        "glm-5.2": _DASHSCOPE_GLM52_SPEC,
        "glm-5.1": _DASHSCOPE_GLM51_SPEC,
        "ZHIPU/GLM-5.3": _DASHSCOPE_ZHIPU_GLM53_SPEC,
        "ZHIPU/GLM-5.3-Flash": _DASHSCOPE_ZHIPU_GLM53_SPEC,
        "ZHIPU/GLM-5.3-FlashX": _DASHSCOPE_ZHIPU_GLM53_SPEC,
        "MiniMax/MiniMax-M3.1-Flash": _MINIMAX_M31_SPEC,
        "MiniMax-M2.5": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "MiniMax/MiniMax-M3": ThinkingSpec(ThinkingFamily.MINIMAX),
        "MiniMax/MiniMax-M2.7": _MINIMAX_ALWAYS_ON_SPEC,
        "MiniMax/MiniMax-M2.5": _MINIMAX_ALWAYS_ON_SPEC,
        "MiniMax/MiniMax-M2.1": _MINIMAX_ALWAYS_ON_SPEC,
        "xiaomi/mimo-v2.5-pro": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            thinking_enabled_by_default=True,
        ),
        "xiaomi/mimo-v2.6-pro-ultraspeed": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            thinking_enabled_by_default=True,
        ),
        "stepfun/step-3.7-flash": _DASHSCOPE_STEP37_SPEC,
        "stepfun/step-5-preview": _DASHSCOPE_STEP37_SPEC,
        "vanchin/deepseek-v4.1-flash": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            _DEEPSEEK_EFFORTS,
            EffortLevel.HIGH,
            uses_reasoning_effort_param=True,
            thinking_enabled_by_default=True,
        ),
        "deepseek-v4.1-flash-1017": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            _DEEPSEEK_EFFORTS,
            EffortLevel.HIGH,
            uses_reasoning_effort_param=True,
            thinking_enabled_by_default=True,
        ),
        "deepseek-v4-pro": _DASHSCOPE_DEEPSEEK_PRO_SPEC,
        "deepseek-v4-pro-0813": _DASHSCOPE_DEEPSEEK_DATED_SPEC,
        "deepseek-v4-flash-0731": _DASHSCOPE_DEEPSEEK_DATED_SPEC,
        "deepseek-v4-flash": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            _DASHSCOPE_DEEPSEEK_EFFORTS,
            EffortLevel.HIGH,
            uses_reasoning_effort_param=True,
        ),
        "deepseek-v4.1-flash": _DASHSCOPE_DEEPSEEK_V41_SPEC,
    },
    "dashscope_token_plan": {
        "qwen4-max": _DASHSCOPE_QWEN4_SPEC,
        "glm-5.4": _NONE_SPEC,
        "kimi-k3.1-pro": _DASHSCOPE_HOSTED_KIMI_K31_SPEC,
        "glm-5.3": _DASHSCOPE_ZHIPU_GLM53_SPEC,
        "deepseek-v4.1-flash-1017": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            _DEEPSEEK_EFFORTS,
            EffortLevel.HIGH,
            uses_reasoning_effort_param=True,
            thinking_enabled_by_default=True,
        ),
        "qwen3.8-max": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.8-flash": _DASHSCOPE_QWEN38_SPEC,
        "qwen3.8-max-preview": _DASHSCOPE_QWEN38_PREVIEW_SPEC,
        "qwen3.7-max": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.7-plus": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.6-plus": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "qwen3.6-flash": _DASHSCOPE_QWEN38_SPEC,
        "deepseek-v4-pro": _DASHSCOPE_DEEPSEEK_PRO_SPEC,
        "deepseek-v4-pro-0813": _DASHSCOPE_DEEPSEEK_DATED_SPEC,
        "deepseek-v4-flash-0731": _DASHSCOPE_DEEPSEEK_DATED_SPEC,
        "deepseek-v4-flash": ThinkingSpec(
            ThinkingFamily.DASHSCOPE,
            _DEEPSEEK_EFFORTS,
            EffortLevel.HIGH,
            uses_reasoning_effort_param=True,
            thinking_enabled_by_default=True,
        ),
        "deepseek-v4.1-flash": _DASHSCOPE_DEEPSEEK_V41_SPEC,
        "deepseek-v3.2": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "glm-5.1": _DASHSCOPE_GLM51_SPEC,
        "glm-5": _DASHSCOPE_GLM51_SPEC,
        "MiniMax-M2.5": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "kimi-k2.5": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "kimi-k2.6": ThinkingSpec(ThinkingFamily.DASHSCOPE),
        "kimi-k2.7-code": _DASHSCOPE_KIMI_K27_CODE_SPEC,
        "glm-5.2": _DASHSCOPE_GLM52_SPEC,
    },
    "gemini": {
        "gemini-4-carbon": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_37_EFFORTS,
            EffortLevel.MEDIUM,
            supports_disable=False,
            thinking_enabled_by_default=True,
            effort_aliases=(("minimal", "low"),),
        ),
        "gemini-4-neon": ThinkingSpec(
            ThinkingFamily.GEMINI,
            (*_GEMINI_37_EFFORTS, EffortLevel.XHIGH),
            EffortLevel.HIGH,
            supports_disable=False,
            thinking_enabled_by_default=True,
            effort_aliases=(("minimal", "low"),),
        ),
        "gemini-4-hydrogen": ThinkingSpec(
            ThinkingFamily.GEMINI,
            (*_GEMINI_37_EFFORTS, EffortLevel.XHIGH),
            EffortLevel.HIGH,
            supports_disable=False,
            thinking_enabled_by_default=True,
            effort_aliases=(("minimal", "low"),),
        ),
        "gemini-4-argon": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_37_EFFORTS,
            EffortLevel.MEDIUM,
            supports_disable=False,
            thinking_enabled_by_default=True,
            effort_aliases=(("minimal", "low"),),
        ),
        "gemini-3.8-flash": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_37_EFFORTS,
            EffortLevel.MEDIUM,
            supports_disable=False,
        ),
        "gemini-3.7-flash": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_37_EFFORTS,
            EffortLevel.MEDIUM,
            supports_disable=False,
        ),
        "gemini-3.6-flash": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_3_EFFORTS,
            EffortLevel.MEDIUM,
            supports_disable=False,
        ),
        "gemini-3.5-flash": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_3_EFFORTS,
            EffortLevel.MEDIUM,
            supports_disable=False,
        ),
        "gemini-3.5-flash-lite": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_3_EFFORTS,
            EffortLevel.MINIMAL,
            supports_disable=False,
        ),
        "gemini-3.1-pro-preview": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_25_EFFORTS,
            EffortLevel.HIGH,
            supports_disable=False,
        ),
        "gemini-3.1-pro-preview-customtools": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_25_EFFORTS,
            EffortLevel.HIGH,
            supports_disable=False,
        ),
        "gemini-3-flash-preview": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_3_EFFORTS,
            EffortLevel.HIGH,
            supports_disable=False,
        ),
        "gemini-3.1-flash-lite": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_3_EFFORTS,
            EffortLevel.MINIMAL,
            supports_disable=False,
        ),
        # These retired IDs now route to 3.8 Flash and 3.5 Flash Lite.
        "gemini-2.5-pro": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_25_EFFORTS,
            EffortLevel.MEDIUM,
            supports_disable=False,
        ),
        "gemini-2.5-flash": ThinkingSpec(
            ThinkingFamily.GEMINI,
            _GEMINI_3_EFFORTS,
            EffortLevel.MINIMAL,
            supports_disable=False,
        ),
        "gemini-2.5-flash-lite": ThinkingSpec(
            ThinkingFamily.GEMINI,
            (EffortLevel.NONE, *_GEMINI_25_EFFORTS),
            EffortLevel.NONE,
            effort_aliases=(("minimal", "low"),),
        ),
    },
    "kimi_cn": {
        "kimi-k3.1-pro": _KIMI_K31_SPEC,
        "kimi-k3.1-pro-highspeed": _KIMI_K31_SPEC,
        "kimi-k3": _KIMI_K3_SPEC,
        "kimi-k2.6": ThinkingSpec(ThinkingFamily.KIMI),
        "kimi-k2.5": ThinkingSpec(ThinkingFamily.KIMI),
        "kimi-k2.7-code": _KIMI_ALWAYS_ON_SPEC,
        "kimi-k2.7-code-highspeed": _KIMI_ALWAYS_ON_SPEC,
    },
    "kimi_code": {
        "k3.1-pro": _KIMI_CODE_K31_SPEC,
        "k3.1-pro-highspeed": _KIMI_CODE_K31_SPEC,
        "k3": _KIMI_CODE_K3_SPEC,
        "k3-256k": _KIMI_CODE_K3_SPEC,
        "kimi-for-coding": _KIMI_CODE_K28_SPEC,
        "kimi-for-coding-highspeed": ThinkingSpec(ThinkingFamily.KIMI, thinking_enabled_by_default=True),
    },
    "minimax_cn": {
        "MiniMax-M4": _MINIMAX_M31_SPEC,
        "MiniMax-M4-Highspeed": _MINIMAX_M31_SPEC,
        "MiniMax-M3.1-Flash": _MINIMAX_M31_SPEC,
        "MiniMax-M3": ThinkingSpec(ThinkingFamily.MINIMAX),
        "MiniMax-M2.7": ThinkingSpec(ThinkingFamily.MINIMAX),
        "MiniMax-M2.7-highspeed": ThinkingSpec(ThinkingFamily.MINIMAX),
        "MiniMax-M2.5": ThinkingSpec(ThinkingFamily.MINIMAX),
        "MiniMax-M2.5-highspeed": ThinkingSpec(ThinkingFamily.MINIMAX),
    },
    "zhipu_cn": {
        "glm-5.4": _ZHIPU_GLM53_SPEC,
        "glm-5.3-flashx": _ZHIPU_GLM53_SPEC,
        "glm-5.3": _ZHIPU_GLM53_SPEC,
        "glm-5.3-flash": _ZHIPU_GLM53_SPEC,
        "glm-5.2": _ZHIPU_GLM52_SPEC,
        "glm-5.1": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-5": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-5-turbo": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.7": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.7-flash": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.7-flashx": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.6": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.5": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.5-air": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.5-x": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.5-airx": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.5-flash": ThinkingSpec(ThinkingFamily.ZHIPU),
    },
    "zhipu_cn_codingplan": {
        "glm-5.4": _ZHIPU_GLM53_SPEC,
        # Standard Model API has FlashX; the subscription does not.
        "glm-5.3-flashx": _NONE_SPEC,
        "glm-5.3": _ZHIPU_GLM53_SPEC,
        "glm-5.3-flash": _ZHIPU_GLM53_SPEC,
        "glm-5.2": _ZHIPU_GLM52_SPEC,
        "glm-5-turbo": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.7": ThinkingSpec(ThinkingFamily.ZHIPU),
        "glm-4.5-air": ThinkingSpec(ThinkingFamily.ZHIPU),
    },
    "volcengine_cn": {
        "glm-5-4-261123": _VOLCENGINE_GLM_SPEC,
        "doubao-seed-evolving": _VOLCENGINE_SEED_SPEC,
        "doubao-seed-2-1-pro-260915": _VOLCENGINE_SEED_SPEC,
        "doubao-seed-2-1-lite-260915": _VOLCENGINE_SEED_SPEC,
        "doubao-seed-2-1-turbo-260628": _VOLCENGINE_SEED_SPEC,
        "doubao-seed-2-0-pro-260215": _VOLCENGINE_SEED20_SPEC,
        "doubao-seed-2-0-lite-260428": _VOLCENGINE_SEED20_SPEC,
        "doubao-seed-2-0-code-preview-260215": _VOLCENGINE_SEED20_SPEC,
        "deepseek-v4-1-flash-261017": _VOLCENGINE_DEEPSEEK41_SPEC,
        "deepseek-v4-1-flash-economy-261017": _VOLCENGINE_DEEPSEEK41_SPEC,
        "deepseek-v4-pro-ga-260813": _VOLCENGINE_DEEPSEEK_SPEC,
        "deepseek-v4-flash-ga-260731": _VOLCENGINE_DEEPSEEK_SPEC,
        "glm-5-3-flash-260828": _VOLCENGINE_GLM_SPEC,
        "kimi-k3-1-pro-261024": _VOLCENGINE_KIMI_SPEC,
    },
    "volcengine_cn_codingplan": {
        "glm-5.4": _VOLCENGINE_GLM_SPEC,
        "doubao-seed-evolving": _VOLCENGINE_SEED_SPEC,
        "doubao-seed-2.1-pro": _VOLCENGINE_SEED_SPEC,
        "doubao-seed-2.1-lite": _VOLCENGINE_SEED_SPEC,
        "doubao-seed-2.0-mini": _VOLCENGINE_SEED20_SPEC,
        "deepseek-v4.1-flash": _VOLCENGINE_DEEPSEEK41_SPEC,
        "deepseek-v4.1-flash-economy": _VOLCENGINE_DEEPSEEK41_SPEC,
        "deepseek-v4-pro": _VOLCENGINE_DEEPSEEK_SPEC,
        "deepseek-v4-flash": _VOLCENGINE_DEEPSEEK_SPEC,
        "glm-5.3": _VOLCENGINE_GLM_SPEC,
        "glm-5.3-flash": _VOLCENGINE_GLM_SPEC,
        "kimi-k3.1-pro": _VOLCENGINE_KIMI_SPEC,
        # The plan documents these IDs, but not their complete thinking controls.
        "kimi-k3": _NONE_SPEC,
        "kimi-k2.8-preview": _NONE_SPEC,
    },
}


_THINKING_FALLBACK: dict[str, str] = {
    "azure_openai": "openai",
    "kimi_intl": "kimi_cn",
    "minimax_intl": "minimax_cn",
    "zhipu_intl": "zhipu_cn",
    "aliyun_codingplan": "dashscope",
    "aliyun_codingplan_intl": "dashscope",
    "zhipu_cn_codingplan": "zhipu_cn",
    "zhipu_intl_codingplan": "zhipu_cn_codingplan",
    "volcengine_cn_codingplan": "volcengine_cn",
}


def get_thinking_spec(provider_key: str, model: str) -> ThinkingSpec:
    """Return spec for (provider_key, model). Unknown combos → ``NONE`` spec."""
    visited: set[str] = set()
    current_key: str | None = provider_key
    while current_key and current_key not in visited:
        visited.add(current_key)
        spec = MODEL_THINKING.get(current_key, {}).get(model)
        if spec is not None:
            return spec
        normalized_model = model.strip().lower().rsplit("/", 1)[-1]
        if current_key in {"dashscope", "dashscope_token_plan"} and normalized_model.startswith("qwen3.8-max"):
            if current_key == "dashscope_token_plan" and "preview" in normalized_model:
                return _DASHSCOPE_QWEN38_PREVIEW_SPEC
            return _DASHSCOPE_QWEN38_SPEC
        current_key = _THINKING_FALLBACK.get(current_key)
    return _NONE_SPEC


def normalize_effort(effort: str | None) -> str | None:
    """Lowercased, stripped effort string; empty returns None."""
    if effort is None:
        return None
    value = effort.strip().lower()
    return value or None


# Effort tokens that explicitly disable DashScope thinking; mirrors
# ``dashscope_provider._DISABLE_THINKING_EFFORTS``.
_THINKING_DISABLE_EFFORTS: frozenset[str] = frozenset({"none", "off", "disable", "disabled", "false", "0"})

# Families whose providers emit an explicit "thinking on" directive by default
# when the user has NOT configured ``thinkingEnabled`` (DashScope
# ``enable_thinking=True``, Kimi/Zhipu ``thinking.type=enabled``). For these an
# unset config still means the next turn thinks. Effort-driven transports may
# omit the field; their specs declare the server default or always-on behavior.
_DEFAULT_ON_FAMILIES: frozenset[ThinkingFamily] = frozenset(
    {ThinkingFamily.DASHSCOPE, ThinkingFamily.KIMI, ThinkingFamily.ZHIPU, ThinkingFamily.MINIMAX}
)


def resolve_thinking_active(
    provider_key: str | None,
    model: str | None,
    thinking_enabled: bool | None,
    effort: str | None = None,
) -> bool:
    """Whether the next turn would run with thinking, mirroring the provider
    ``_build_thinking_kwargs`` decisions at the family level.

    ``thinking_enabled`` is the already-resolved config/override (``None`` = not
    set). This powers the web composer's thinking toggle so its initial state
    matches what the turn actually does — e.g. a DashScope/Kimi/Zhipu session
    with no override still thinks, so the toggle shows on.
    """
    spec = get_thinking_spec(provider_key or "", model or "")
    if spec.family is ThinkingFamily.NONE:
        return False
    if not spec.supports_disable:
        return True
    normalized_effort = normalize_effort(effort)
    if thinking_enabled is False:
        if not spec.supports_disable:
            return True
        forbidden = {item.value for item in spec.disable_forbidden_efforts}
        return normalized_effort in forbidden
    # DashScope disable-effort tokens force thinking off even when configured on.
    if spec.family is ThinkingFamily.DASHSCOPE and normalized_effort in _THINKING_DISABLE_EFFORTS:
        return False
    if spec.family is ThinkingFamily.OPENAI and normalized_effort == "none" and "none" in spec.effort_values:
        return False
    if spec.family is ThinkingFamily.VOLCENGINE and normalized_effort is not None:
        effective_effort = dict(spec.effort_aliases).get(normalized_effort, normalized_effort)
        if effective_effort == "none" and spec.supports_disable:
            return False
    if thinking_enabled is True:
        return True
    # thinking_enabled is None (not configured): use the family default.
    return spec.thinking_enabled_by_default or spec.adaptive_always_on or spec.family in _DEFAULT_ON_FAMILIES


# Anthropic extended-thinking budget tokens per effort level.
# Used by ``AnthropicProvider._build_thinking_kwargs``.
ANTHROPIC_BUDGET: dict[str, int] = {
    "low": 1024,
    "medium": 4096,
    "high": 16384,
    "xhigh": 32000,
    "max": 64000,
}
