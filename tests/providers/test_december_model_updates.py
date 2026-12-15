"""Offline contracts for official API documentation checked on 2026-12-14."""

from __future__ import annotations

import httpx
import pytest
from openai import APIConnectionError

from iac_code.providers.base import Message, ToolDefinition
from iac_code.providers.dashscope_provider import DashScopeProvider
from iac_code.providers.manager import ProviderManager, create_provider
from iac_code.providers.openai_provider import OpenAIProvider
from iac_code.providers.registry import PROVIDER_REGISTRY
from iac_code.providers.responses_provider import DashScopeResponsesProvider, ResponsesProvider
from iac_code.providers.retry import RetryConfig
from iac_code.providers.thinking import get_thinking_spec
from iac_code.services.context_manager import get_context_window_config
from iac_code.services.telemetry.constants import KNOWN_MODELS
from iac_code.types.stream_events import MessageEndEvent
from tests.providers._fakes import FakeOpenAIClient, ns
from tests.providers._responses_fakes import response

TOOLS = [ToolDefinition(name="inspect_template", description="Inspect IaC", input_schema={"type": "object"})]


def create(key, model, config=None):
    return create_provider(model, {key: "fake"}, provider_key_override=key, provider_config_override=config or {})


def chat_request(provider, tools=TOOLS):
    context = provider._create_chat_request_context(streaming=False, cache_policy="default")
    return provider._build_chat_completion_kwargs([Message.user("inspect")], "system", tools, context)


@pytest.mark.parametrize(
    ("key", "default"),
    [
        ("dashscope", "qwen4-max"),
        ("dashscope_token_plan", "qwen4-max"),
        ("openai", "gpt-6.3-astra"),
        ("anthropic", "claude-fable-5-2"),
        ("gemini", "gemini-4-carbon"),
        ("minimax_cn", "MiniMax-M4"),
        ("minimax_intl", "MiniMax-M4"),
        ("zhipu_cn", "glm-5.4"),
        ("zhipu_intl", "glm-5.4"),
        ("zhipu_cn_codingplan", "glm-5.4"),
        ("zhipu_intl_codingplan", "glm-5.4"),
    ],
)
def test_current_defaults_have_one_multimodal_entry_and_runtime_metadata(key, default):
    provider = PROVIDER_REGISTRY[key]
    assert provider.default_model == default
    assert provider.models[0].id == default
    assert [entry.id for entry in provider.models if entry.is_default] == [default]
    entry = next(entry for entry in provider.models if entry.id == default)
    assert entry.support_multimodal
    assert get_context_window_config(default).context_window >= 1_000_000
    assert default in KNOWN_MODELS
    assert get_thinking_spec(key, default).family.value != "none"


@pytest.mark.parametrize("model", ["gpt-6.3-astra", "gpt-6.2-astra", "gpt-6.2-sol"])
def test_new_openai_models_default_to_responses_and_reject_chat_tool_requests(model):
    provider = create("openai", model)
    assert type(provider) is ResponsesProvider
    request = provider._build_responses_kwargs([Message.user("inspect")], "system", TOOLS, streaming=False)
    assert request["model"] == model and request["tools"][0]["name"] == "inspect_template"
    assert request["reasoning"] == {"effort": "medium"}
    assert "max_output_tokens" not in request
    chat = create("openai", model, {"models": {model: {"apiMode": "chat_completions"}}})
    with pytest.raises(ValueError, match="apiMode=responses"):
        chat_request(chat)
    assert chat_request(chat, None)["model"] == model
    custom = create("openai_compatible", model, {"apiBase": "https://gateway.example.test/v1"})
    assert chat_request(custom)["tools"]


@pytest.mark.parametrize(
    "key,model", [("dashscope", "qwen4-max"), ("dashscope", "qwen4-35b-a3b"), ("dashscope_token_plan", "qwen4-max")]
)
@pytest.mark.parametrize("effort,wire", [("minimal", "low"), ("medium", "high"), ("max", "xhigh")])
@pytest.mark.asyncio
async def test_qwen4_aliases_reach_chat_and_responses_without_extra_output_limits(key, model, effort, wire):
    provider = create(key, model, {"effort": effort})
    client = FakeOpenAIClient(
        create_response=ns(
            id="fake-response",
            choices=[ns(message=ns(content="ok", tool_calls=None), finish_reason="stop")],
            usage=ns(prompt_tokens=10, completion_tokens=2, total_tokens=12),
        )
    )
    provider._client = client
    await provider.complete([Message.user("inspect")], "system", TOOLS)
    request = client.chat.completions.calls[-1]
    assert request["reasoning_effort"] == wire
    assert request["extra_body"]["preserve_thinking"] is True
    assert "thinking_budget" not in request["extra_body"]
    assert "max_tokens" not in request and "max_completion_tokens" not in request
    responses = create(key, model, {"effort": effort, "models": {model: {"apiMode": "responses"}}})
    request = responses._build_responses_kwargs([Message.user("inspect")], "system", TOOLS, streaming=False)
    assert request["reasoning"] == {"effort": wire}
    assert "max_output_tokens" not in request


@pytest.mark.parametrize("model", ["qwen4-max", "qwen4-35b-a3b"])
def test_qwen4_budget_and_effort_are_mutually_exclusive_and_cache_can_be_disabled(model):
    provider = create("dashscope", model, {"thinkingBudget": 4096})
    request = chat_request(provider)
    assert request["extra_body"]["thinking_budget"] == 4096
    assert "reasoning_effort" not in request
    assert provider._supports_explicit_cache()
    direct = DashScopeProvider(model=model, api_key="fake", effort="high", thinking_budget=4096)
    kwargs = direct._build_thinking_kwargs()
    assert kwargs["extra_body"]["thinking_budget"] == 4096
    assert "reasoning_effort" not in kwargs
    disabled = create("dashscope", model, {"thinkingEnabled": False})
    assert disabled._build_thinking_kwargs()["reasoning_effort"] == "none"
    uncached = provider._build_api_messages([Message.user("inspect")], "system", cache_policy="no_explicit_cache")
    assert uncached[0]["content"] == "system"
    responses = DashScopeResponsesProvider(model=model, api_key="fake", effort="none")
    assert responses._build_responses_kwargs([], "system", None, streaming=False)["reasoning"] == {"effort": "none"}


@pytest.mark.parametrize(
    ("model", "efforts", "default"),
    [
        ("gemini-4-carbon", ("low", "medium", "high"), "medium"),
        ("gemini-4-neon", ("low", "medium", "high", "xhigh"), "high"),
        ("gemini-4-hydrogen", ("low", "medium", "high", "xhigh"), "high"),
    ],
)
def test_gemini4_capabilities_and_compatibility_alias(model, efforts, default):
    spec = get_thinking_spec("gemini", model)
    assert spec.effort_values == efforts and spec.default_effort_value == default
    assert not spec.supports_disable
    assert create("gemini", model, {"effort": "minimal"})._build_thinking_kwargs() == {"reasoning_effort": "low"}
    capacity = get_context_window_config(model)
    assert (capacity.context_window, capacity.max_output_tokens) == (1_048_576, 65_536)


@pytest.mark.parametrize("key", ["minimax_cn", "minimax_intl"])
@pytest.mark.parametrize("model", ["MiniMax-M4", "MiniMax-M4-Highspeed"])
def test_minimax4_uses_its_messages_effort_protocol_and_remains_always_on(key, model):
    provider = create(key, model, {"effort": "xhigh", "thinkingEnabled": False})
    kwargs = provider._build_thinking_kwargs()
    assert kwargs == {"thinking": {"type": "adaptive"}, "output_config": {"effort": "xhigh"}}
    hosted = create("dashscope", "MiniMax/MiniMax-M4", {"effort": "xhigh", "thinkingEnabled": False})
    assert hosted._build_thinking_kwargs() == {"reasoning_effort": "xhigh"}


@pytest.mark.parametrize("key", ["zhipu_cn", "zhipu_intl", "zhipu_cn_codingplan", "zhipu_intl_codingplan"])
def test_glm54_does_not_send_an_unsupported_disabled_switch(key):
    provider = create(key, "glm-5.4", {"effort": "high", "thinkingEnabled": False})
    kwargs = provider._build_thinking_kwargs()
    assert kwargs["extra_body"]["thinking"]["type"] == "enabled"
    assert kwargs["reasoning_effort"] == "low"
    hosted = create("dashscope", "ZHIPU/GLM-5.4", {"effort": "max"})
    assert hosted._build_thinking_kwargs() == {"extra_body": {"enable_thinking": True}, "reasoning_effort": "max"}
    # Live checks establish mandatory thinking, without establishing effort levels.
    spec = get_thinking_spec("dashscope", "glm-5.4")
    assert spec.family.value == "dashscope" and not spec.supports_disable and not spec.effort_values


@pytest.mark.parametrize("key", ["dashscope", "dashscope_token_plan"])
@pytest.mark.parametrize("enabled", [None, True, False])
def test_hosted_glm54_only_sends_verified_controls_for_each_endpoint(key, enabled):
    provider = create(key, "glm-5.4", {"thinkingEnabled": enabled, "thinkingBudget": 4096, "effort": "max"})
    request = chat_request(provider)
    assert request["model"] == "glm-5.4" and request["tools"]
    expected = {"extra_body": {"enable_thinking": True}} if key == "dashscope" and enabled is not False else {}
    assert provider._build_thinking_kwargs() == expected
    assert request.get("extra_body", {}) == expected.get("extra_body", {})
    assert "reasoning_effort" not in request


@pytest.mark.parametrize("model", ["k3.1-pro", "k3", "kimi-for-coding"])
@pytest.mark.parametrize(
    "effort,wire", [("xhigh", "max"), ("ultra", "max"), ("minimum", "low"), ("light", "low"), ("medium", "high")]
)
def test_kimi_code_accepted_aliases_survive_provider_creation(model, effort, wire):
    assert create("kimi_code", model, {"effort": effort})._build_thinking_kwargs() == {"reasoning_effort": wire}


def test_kimi_code_highspeed_can_route_to_the_documented_non_thinking_model():
    provider = create("kimi_code", "kimi-for-coding-highspeed", {"thinkingEnabled": False})
    assert provider._build_thinking_kwargs() == {"extra_body": {"thinking": {"type": "disabled"}}}


@pytest.mark.parametrize("key", ["dashscope", "dashscope_token_plan"])
def test_hosted_kimi31_controls_are_distinct_from_moonshot_vendor_models(key):
    spec = get_thinking_spec(key, "kimi-k3.1-pro")
    assert spec.effort_values == ("low", "medium", "high", "max")
    assert spec.supports_disable
    provider = create(key, "kimi-k3.1-pro", {"effort": "medium"})
    assert provider._build_thinking_kwargs() == {
        "extra_body": {"enable_thinking": True, "preserve_thinking": True},
        "reasoning_effort": "medium",
    }
    assert provider._supports_explicit_cache()
    disabled = create(key, "kimi-k3.1-pro", {"thinkingEnabled": False})
    assert disabled._build_thinking_kwargs() == {"extra_body": {"enable_thinking": False}}
    vendor = get_thinking_spec("dashscope", "kimi/kimi-k3.1-pro")
    assert vendor.effort_values == ("max",) and not vendor.supports_disable


@pytest.mark.parametrize("model", ["antdigital/Ling-3.1-flash", "antdigital/ling-3.2-air", "Xing/Xing4.1-Preview"])
@pytest.mark.parametrize("enabled", [None, True, False])
def test_new_vendor_models_send_only_their_supported_thinking_controls(model, enabled):
    provider = create("dashscope", model, {"effort": "max", "thinkingBudget": 4096, "thinkingEnabled": enabled})
    request = chat_request(provider)
    extra = {"enable_thinking": enabled is not False}
    if model.startswith("antdigital/") and enabled is not False:
        extra["preserve_thinking"] = True
    assert request["extra_body"] == extra
    assert "reasoning_effort" not in request
    assert "parallel_tool_calls" not in request and "tool_stream" not in request
    assert "max_tokens" not in request and "max_completion_tokens" not in request
    assert request["tools"][0]["function"]["name"] == "inspect_template"
    assert not provider._supports_explicit_cache()
    spec = get_thinking_spec("dashscope", model)
    assert spec.supports_disable and spec.thinking_enabled_by_default
    assert not spec.effort_values and not spec.supports_thinking_budget
    entry = next(entry for entry in PROVIDER_REGISTRY["dashscope"].models if entry.id == model)
    assert entry.support_multimodal == (model == "antdigital/ling-3.2-air")
    assert model not in PROVIDER_REGISTRY["dashscope_token_plan"].model_ids


@pytest.mark.parametrize("enabled", [True, False])
def test_kimi_prime_keeps_hosted_controls_and_does_not_leak_into_token_plan(enabled):
    model = "kimi-k3.1-pro-prime"
    provider = create("dashscope", model, {"effort": "medium", "thinkingEnabled": enabled})
    request = chat_request(provider)
    if enabled:
        assert request["extra_body"] == {"enable_thinking": True, "preserve_thinking": True}
        assert request["reasoning_effort"] == "medium"
    else:
        assert request["extra_body"] == {"enable_thinking": False}
        assert "reasoning_effort" not in request
    assert provider._supports_explicit_cache()
    assert model not in PROVIDER_REGISTRY["dashscope_token_plan"].model_ids


@pytest.mark.parametrize(
    ("model", "context", "output"),
    [
        ("qwen4-max", 1_000_000, 262_144),
        ("qwen4-35b-a3b", 1_000_000, 262_144),
        ("ZHIPU/GLM-5.4", 1_048_576, 131_072),
        ("glm-5-4-261123", 1_048_576, 131_072),
        ("stepfun/step-5", 1_048_576, 65_536),
        ("kimi-k3.1-pro-prime", 1_048_576, 1_048_576),
        ("antdigital/Ling-3.1-flash", 1_048_576, 262_144),
        ("antdigital/ling-3.2-air", 1_048_576, 262_144),
        ("Xing/Xing4.1-Preview", 1_048_576, 131_072),
    ],
)
def test_new_hosted_models_use_documented_context_and_output_capacities(model, context, output):
    config = get_context_window_config(model)
    assert (config.context_window, config.max_output_tokens) == (context, output)
    assert model in KNOWN_MODELS


def test_retired_choices_leave_the_catalog_but_keep_legacy_configuration_support():
    assert "o3" not in PROVIDER_REGISTRY["openai"].model_ids
    assert "gemini-4-argon" not in PROVIDER_REGISTRY["gemini"].model_ids
    assert get_thinking_spec("openai", "o3").family.value != "none"
    assert get_thinking_spec("gemini", "gemini-4-argon").family.value != "none"
    assert PROVIDER_REGISTRY["aliyun_codingplan_intl"].model_ids == PROVIDER_REGISTRY["aliyun_codingplan"].model_ids


@pytest.mark.parametrize("key", list(PROVIDER_REGISTRY))
def test_current_fallback_chains_remain_in_catalog_and_preserve_images(key):
    descriptor = PROVIDER_REGISTRY[key]
    models = {entry.id: entry for entry in descriptor.models}
    manager = object.__new__(ProviderManager)
    manager._provider_config_override = {}
    for entry in descriptor.models:
        visited = {entry.id}
        current = entry.id
        while (fallback := manager._get_fallback_model(current, key)) is not None:
            assert fallback in models and fallback not in visited, (key, current, fallback)
            if entry.support_multimodal:
                assert models[fallback].support_multimodal, (key, entry.id, fallback)
            visited.add(fallback)
            current = fallback


@pytest.mark.asyncio
@pytest.mark.parametrize("streaming", [False, True])
@pytest.mark.parametrize("global_mode", ["responses", "chat_completions"])
@pytest.mark.parametrize(
    "key,model,fallback",
    [
        ("openai", "gpt-6.3-astra", "gpt-6.2-astra"),
        ("dashscope", "qwen4-max", "qwen3.8-max"),
        ("dashscope_token_plan", "qwen4-max", "qwen3.8-max"),
    ],
)
async def test_new_model_fallback_keeps_session_endpoint_protocol_and_effort(
    monkeypatch, key, model, fallback, streaming, global_mode
):
    global_reads = []
    requests = []

    def global_config(provider_key):
        global_reads.append(provider_key)
        return {
            "apiBase": "https://global.example.test/v1",
            "effort": "high",
            "models": {fallback: {"apiMode": global_mode}},
        }

    async def create_response(provider, kwargs):
        requests.append((str(provider._client.base_url), kwargs))
        if kwargs["model"] == model:
            raise APIConnectionError(request=httpx.Request("POST", "https://session.example.test/v1/responses"))
        assert kwargs["model"] == fallback
        return response()

    async def unexpected_chat_request(*args, **kwargs):
        pytest.fail("The Responses fallback unexpectedly switched to Chat Completions")

    monkeypatch.setattr("iac_code.config.get_provider_config", global_config)
    monkeypatch.setattr(ResponsesProvider, "_create_response", create_response)
    monkeypatch.setattr(OpenAIProvider, "complete", unexpected_chat_request)
    manager = ProviderManager(
        model=model,
        credentials={key: "fake"},
        provider_key_override=key,
        ignore_llm_source=True,
        provider_config_override={
            "apiBase": "https://session.example.test/v1",
            "models": {
                model: {"apiMode": "responses", "effort": "medium"},
                fallback: {"apiMode": "responses", "effort": "low"},
            },
        },
        retry_config=RetryConfig(max_retries=0, base_delay=0, jitter_factor=0),
    )
    if streaming:
        events = [event async for event in manager.stream([Message.user("inspect")], "system", TOOLS)]
        result = next(event for event in events if isinstance(event, MessageEndEvent))
    else:
        result = await manager.complete([Message.user("inspect")], "system", TOOLS)

    assert result.usage_attribution.actual_model == fallback
    assert requests[-1][0] == "https://session.example.test/v1/"
    assert requests[-1][1]["reasoning"] == {"effort": "low"}
    assert requests[-1][1]["tools"][0]["name"] == "inspect_template"
    assert global_reads == []
