"""Offline contracts for the endpoint capability review on 2026-12-14."""

import pytest

from iac_code.providers.base import Message, ToolDefinition
from iac_code.providers.manager import ProviderManager, create_provider
from iac_code.providers.registry import PROVIDER_REGISTRY
from iac_code.providers.thinking import get_thinking_spec, resolve_thinking_active
from iac_code.services.context_manager import get_context_window_config

TOOLS = [ToolDefinition("inspect", "Inspect template", {"type": "object"})]
QWEN_EFFORT_MODELS = [
    ("dashscope", model)
    for model in (
        "qwen3.8-max",
        "qwen3.8-max-0902",
        "qwen3.8-max-prime",
        "qwen3.8-flash",
        "qwen3.8-2.4t-a95b",
        "qwen3.8-27b",
        "qwen3.6-flash",
    )
] + [("dashscope_token_plan", model) for model in ("qwen3.8-max", "qwen3.8-flash", "qwen3.6-flash")]


def provider(key, model, config=None):
    return create_provider(model, {key: "fake"}, provider_key_override=key, provider_config_override=config or {})


def chat_request(p):
    context = p._create_chat_request_context(streaming=False)
    return p._build_chat_completion_kwargs([Message.user("inspect")], "system", TOOLS, context)


def responses_request(key, model, config):
    p = provider(key, model, {**config, "models": {model: {"apiMode": "responses"}}})
    return p._build_responses_kwargs([Message.user("inspect")], "system", TOOLS, streaming=False)


@pytest.mark.parametrize("key,model", QWEN_EFFORT_MODELS)
@pytest.mark.parametrize("effort,wire", [("minimal", "low"), ("high", "xhigh"), ("max", "xhigh")])
def test_qwen_efforts_have_canonical_ui_values_and_supported_wire_aliases(key, model, effort, wire):
    spec = get_thinking_spec(key, model)
    assert spec.effort_values == ("low", "medium", "xhigh")
    assert spec.default_effort_value == "xhigh"
    assert spec.supports_thinking_budget
    assert chat_request(provider(key, model, {"effort": effort}))["reasoning_effort"] == wire
    assert responses_request(key, model, {"effort": effort})["reasoning"] == {"effort": wire}


@pytest.mark.parametrize("key,model", QWEN_EFFORT_MODELS)
def test_qwen_budget_remains_mutually_exclusive_with_effort(key, model):
    request = chat_request(provider(key, model, {"thinkingBudget": 4096}))
    assert request["extra_body"]["thinking_budget"] == 4096
    assert "reasoning_effort" not in request
    assert responses_request(key, model, {"thinkingEnabled": False})["reasoning"] == {"effort": "none"}


@pytest.mark.parametrize("key", ["dashscope", "dashscope_token_plan"])
@pytest.mark.parametrize(
    "model,effort,chat_wire,responses_wire",
    [
        ("deepseek-v4-pro", "low", "high", "high"),
        ("deepseek-v4-pro", "xhigh", "max", "max"),
        ("deepseek-v4-pro-0813", "low", "low", "low"),
        ("deepseek-v4-pro-0813", "xhigh", "high", "max"),
        ("deepseek-v4-flash-0731", "xhigh", "high", "max"),
        ("deepseek-v4.1-flash", "minimal", "low", "low"),
        ("deepseek-v4.1-flash", "ultra", "max", "high"),
    ],
)
def test_dashscope_deepseek_efforts_follow_each_protocol(key, model, effort, chat_wire, responses_wire):
    request = chat_request(provider(key, model, {"effort": effort}))
    assert request["reasoning_effort"] == chat_wire
    assert "thinking_budget" not in request.get("extra_body", {})
    assert responses_request(key, model, {"effort": effort})["reasoning"] == {"effort": responses_wire}
    spec = get_thinking_spec(key, model)
    assert spec.effort_values == (("high", "max") if model == "deepseek-v4-pro" else ("low", "high", "max"))
    assert spec.default_effort_value == "high"


@pytest.mark.parametrize("effort", ["low", "high", "max"])
def test_hosted_kimi_k3_supports_its_chat_efforts_without_thinking_budget(effort):
    p = provider("dashscope", "kimi-k3", {"effort": effort, "thinkingBudget": 4096})
    request = chat_request(p)
    assert request["reasoning_effort"] == effort
    assert request["extra_body"] == {"enable_thinking": True, "preserve_thinking": True}
    assert get_thinking_spec("dashscope", "kimi-k3").supports_disable


def test_hosted_kimi_k3_disable_does_not_change_original_vendor_always_on_model():
    request = chat_request(provider("dashscope", "kimi-k3", {"thinkingEnabled": False}))
    assert request["extra_body"] == {"enable_thinking": False}
    assert "reasoning_effort" not in request
    assert not get_thinking_spec("dashscope", "kimi/kimi-k3").supports_disable


@pytest.mark.parametrize("key", ["dashscope", "dashscope_token_plan"])
def test_hosted_kimi_code_keeps_mandatory_thinking_without_a_fixed_small_budget(key):
    spec = get_thinking_spec(key, "kimi-k2.7-code")
    assert not spec.supports_disable
    assert spec.default_thinking_budget is None
    request = chat_request(provider(key, "kimi-k2.7-code"))
    assert request["extra_body"] == {"enable_thinking": True, "preserve_thinking": True}
    request = chat_request(provider(key, "kimi-k2.7-code", {"thinkingEnabled": False}))
    assert request["extra_body"] == {"preserve_thinking": True}
    assert resolve_thinking_active(key, "kimi-k2.7-code", False)
    request = chat_request(provider(key, "kimi-k2.7-code", {"thinkingBudget": 4096}))
    assert request["extra_body"]["thinking_budget"] == 4096


@pytest.mark.parametrize("model", ["glm-5.3", "ZHIPU/GLM-5.4", "kimi/kimi-k3.1-pro"])
def test_always_on_dashscope_responses_never_sends_none(model):
    expected = "max" if model.startswith("kimi/") else "low"
    assert responses_request("dashscope", model, {"thinkingEnabled": False})["reasoning"] == {"effort": expected}


@pytest.mark.parametrize("enabled", [None, True, False])
def test_bare_glm54_only_exposes_the_live_verified_always_on_switch(enabled):
    spec = get_thinking_spec("dashscope", "glm-5.4")
    assert not spec.supports_disable
    assert not spec.effort_values and not spec.supports_thinking_budget
    assert resolve_thinking_active("dashscope", "glm-5.4", enabled)
    request = chat_request(
        provider("dashscope", "glm-5.4", {"thinkingEnabled": enabled, "thinkingBudget": 4096, "effort": "max"})
    )
    assert "reasoning_effort" not in request
    assert request.get("extra_body", {}) == ({} if enabled is False else {"enable_thinking": True})
    assert "reasoning" not in responses_request("dashscope", "glm-5.4", {"thinkingEnabled": False})
    assert get_thinking_spec("dashscope_token_plan", "glm-5.4").family.value == "none"


@pytest.mark.parametrize(
    "key,model",
    [
        ("openai", "gpt-6-astra"),
        ("openai", "gpt-5.3-codex"),
        ("gemini", "gemini-3.8-flash"),
        ("gemini", "gemini-3.1-pro-preview"),
    ],
)
@pytest.mark.parametrize("enabled", [None, False])
def test_always_on_models_report_active_thinking_without_an_explicit_instruction(key, model, enabled):
    assert not get_thinking_spec(key, model).supports_disable
    assert resolve_thinking_active(key, model, enabled)


@pytest.mark.parametrize(
    "model", ["gpt-5.5", "gpt-5.6", "gpt-5.6-sol", "gpt-5.6-terra", "gpt-5.6-luna", "gpt-6-sol", "gpt-6-luna"]
)
def test_openai_documented_medium_default_reports_thinking_on(model):
    assert resolve_thinking_active("openai", model, None)
    assert not resolve_thinking_active("openai", model, False)


@pytest.mark.parametrize(
    "key,model", [("minimax_cn", "MiniMax-M3"), ("minimax_intl", "MiniMax-M3"), ("dashscope", "MiniMax/MiniMax-M3")]
)
def test_minimax_default_state_matches_the_adapters_explicit_adaptive_request(key, model):
    p = provider(key, model)
    kwargs = p._build_thinking_kwargs()
    thinking = kwargs.get("thinking", kwargs.get("extra_body", {}).get("thinking"))
    assert thinking == {"type": "adaptive"}
    assert resolve_thinking_active(key, model, None)
    assert not resolve_thinking_active(key, model, False)


@pytest.mark.parametrize("model", ["gemini-3.1-pro-preview", "gemini-3.1-pro-preview-customtools"])
def test_gemini_pro_only_exposes_supported_native_levels(model):
    assert get_thinking_spec("gemini", model).effort_values == ("low", "medium", "high")


@pytest.mark.parametrize(
    "retired,replacement,default",
    [("gemini-2.5-pro", "gemini-3.8-flash", "medium"), ("gemini-2.5-flash", "gemini-3.5-flash-lite", "minimal")],
)
def test_retired_gemini_routes_use_replacement_controls_and_fallback(retired, replacement, default):
    assert retired not in PROVIDER_REGISTRY["gemini"].model_ids
    assert not get_thinking_spec("gemini", retired).supports_disable
    request = chat_request(provider("gemini", retired, {"thinkingEnabled": False}))
    assert "reasoning_effort" not in request
    request = chat_request(provider("gemini", retired, {"thinkingEnabled": True}))
    assert request["reasoning_effort"] == default
    manager = object.__new__(ProviderManager)
    manager._provider_config_override = {}
    assert manager._get_fallback_model(retired, "gemini") == replacement


@pytest.mark.parametrize(
    "model,window,output",
    [
        ("qwen3.8-max", 1_000_000, 131_072),
        ("qwen3.8-max-0902", 1_000_000, 131_072),
        ("qwen3.8-max-prime", 1_000_000, 131_072),
        ("qwen3.8-flash", 1_000_000, 131_072),
        ("qwen3.6-flash", 1_000_000, 65_536),
        ("glm-5-turbo", 200_000, 128_000),
        ("glm-4.7", 200_000, 128_000),
        ("glm-4.7-flash", 200_000, 128_000),
        ("glm-4.7-flashx", 200_000, 128_000),
        ("glm-4.6", 200_000, 128_000),
        ("glm-4.5", 128_000, 96_000),
        ("glm-4.5-air", 128_000, 96_000),
        ("glm-4.5-x", 128_000, 96_000),
        ("glm-4.5-airx", 128_000, 96_000),
        ("glm-4.5-flash", 128_000, 96_000),
    ],
)
def test_older_catalog_entries_use_documented_capacities(model, window, output):
    config = get_context_window_config(model)
    assert (config.context_window, config.max_output_tokens) == (window, output)
