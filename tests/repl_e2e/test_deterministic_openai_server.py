from __future__ import annotations

import json

import pytest
from openai import AsyncOpenAI

from scripts.repl.e2e.deterministic_openai_server import (
    ALIYUN_PROMPT_MARKER,
    FINAL_RESPONSE,
    PIPELINE_PROMPT_MARKER,
    PIPELINE_TEMPLATE_PATH,
    PIPELINE_VSWITCH_TEMPLATE_PATH,
    RELOAD_PROMPT_MARKER,
    RELOAD_RESPONSE,
    DeterministicOpenAIServer,
    is_wiki_request,
)


@pytest.mark.asyncio
async def test_server_streams_a_tool_round_then_text(tmp_path) -> None:
    with DeterministicOpenAIServer(tmp_path / "requests.jsonl") as server:
        client = AsyncOpenAI(api_key="test", base_url=server.base_url)
        first = await client.chat.completions.create(
            model="fixture",
            messages=[{"role": "user", "content": ALIYUN_PROMPT_MARKER}],
            tools=[
                {
                    "type": "function",
                    "function": {"name": "aliyun_api", "description": "test", "parameters": {"type": "object"}},
                }
            ],
            stream=True,
        )
        chunks = [chunk async for chunk in first]
        tool_call = chunks[0].choices[0].delta.tool_calls[0]
        assert tool_call.function.name == "aliyun_api"
        assert json.loads(tool_call.function.arguments)["action"] == "DescribeVpcs"

        second = await client.chat.completions.create(
            model="fixture",
            messages=[{"role": "tool", "tool_call_id": "call_e2e_aliyun", "content": "{}"}],
            stream=True,
        )
        chunks = [chunk async for chunk in second]
        assert chunks[0].choices[0].delta.content == FINAL_RESPONSE
        await client.close()

    assert len(server.requests()) == 2


@pytest.mark.asyncio
async def test_server_returns_json_for_non_streaming_title_request(tmp_path) -> None:
    with DeterministicOpenAIServer(tmp_path / "requests.jsonl") as server:
        client = AsyncOpenAI(api_key="test", base_url=server.base_url)
        response = await client.chat.completions.create(
            model="fixture",
            messages=[{"role": "user", "content": "title this conversation"}],
            stream=False,
        )
        await client.close()

    assert response.choices[0].message.content == "E2E contract chat"
    assert server.requests()[0].get("stream") is not True


@pytest.mark.asyncio
async def test_server_returns_keyword_json_for_the_real_wiki_prompt(tmp_path) -> None:
    from iac_code.services.wiki_auto_search import PROMPT

    with DeterministicOpenAIServer(tmp_path / "requests.jsonl") as server:
        async with AsyncOpenAI(api_key="test", base_url=server.base_url) as client:
            response = await client.chat.completions.create(
                model="fixture",
                messages=[{"role": "system", "content": PROMPT}, {"role": "user", "content": "Find a VPC"}],
                stream=False,
            )

    assert json.loads(response.choices[0].message.content) == {"keywords": [{"text": "VPC", "relevance": 1.0}]}
    assert is_wiki_request(server.requests()[0])


def test_wiki_request_classifier_does_not_treat_user_text_as_a_system_prompt() -> None:
    from iac_code.services.wiki_auto_search import PROMPT

    assert not is_wiki_request({"messages": [{"role": "user", "content": PROMPT}]})
    assert not is_wiki_request({"messages": None})
    assert not is_wiki_request({"stream": True, "messages": [{"role": "system", "content": PROMPT}]})


@pytest.mark.asyncio
async def test_server_distinguishes_the_reload_reply_from_historical_text(tmp_path) -> None:
    with DeterministicOpenAIServer(tmp_path / "requests.jsonl") as server:
        async with AsyncOpenAI(api_key="test", base_url=server.base_url) as client:
            chunks = await _completion(
                client,
                [
                    {"role": "user", "content": ALIYUN_PROMPT_MARKER},
                    {"role": "assistant", "content": FINAL_RESPONSE},
                    {"role": "user", "content": "Confirm recovery " + RELOAD_PROMPT_MARKER},
                ],
            )

    assert chunks[0].choices[0].delta.content == RELOAD_RESPONSE
    assert RELOAD_RESPONSE != FINAL_RESPONSE


@pytest.mark.asyncio
async def test_server_routes_pipeline_nudge_and_template_tools(tmp_path) -> None:
    with DeterministicOpenAIServer(tmp_path / "requests.jsonl") as server:
        client = AsyncOpenAI(api_key="test", base_url=server.base_url)
        refusal = await _completion(
            client,
            [
                {"role": "system", "content": "# 步骤：意图解析"},
                {"role": "user", "content": PIPELINE_PROMPT_MARKER},
            ],
        )
        assert refusal[0].choices[0].delta.content == "E2E_PIPELINE_REFUSAL"

        intent = await _completion(
            client,
            [
                {"role": "system", "content": "# 步骤：意图解析"},
                {"role": "user", "content": PIPELINE_PROMPT_MARKER},
                {"role": "user", "content": "你还没有成功调用 complete_step，请立即调用 complete_step"},
            ],
        )
        intent_call = intent[0].choices[0].delta.tool_calls[0]
        assert intent_call.function.name == "complete_step"
        intent_conclusion = json.loads(intent_call.function.arguments)["conclusion"]
        assert intent_conclusion["is_infra_intent"] is True
        assert intent_conclusion["hard_constraints"] == []

        architecture = await _completion(
            client,
            [
                {"role": "system", "content": "# 步骤：架构规划"},
                {"role": "user", "content": PIPELINE_PROMPT_MARKER},
            ],
        )
        architecture_call = architecture[0].choices[0].delta.tool_calls[0]
        assert architecture_call.function.name == "complete_step"
        architecture_conclusion = json.loads(architecture_call.function.arguments)["conclusion"]
        assert architecture_conclusion["candidates"][0]["hard_constraints"] == []

        cost = await _completion(
            client,
            [
                {"role": "system", "content": "# 步骤：成本预估"},
                {"role": "user", "content": PIPELINE_PROMPT_MARKER},
            ],
        )
        cost_call = cost[0].choices[0].delta.tool_calls[0]
        assert cost_call.function.name == "complete_step"
        cost_conclusion = json.loads(cost_call.function.arguments)["conclusion"]
        assert cost_conclusion["hard_constraint_checks"] == []

        template = await _completion(
            client,
            [
                {"role": "system", "content": "# 步骤：模板生成"},
                {"role": "user", "content": PIPELINE_PROMPT_MARKER},
                _tool_call_message("write_file"),
                {"role": "tool", "tool_call_id": "call_e2e_write_file", "content": "{}"},
            ],
        )
        template_call = template[0].choices[0].delta.tool_calls[0]
        assert template_call.function.name == "ros_validate_template"
        assert json.loads(template_call.function.arguments)["template_url"] == PIPELINE_TEMPLATE_PATH
        await client.close()


@pytest.mark.asyncio
async def test_server_routes_vswitch_deployment_to_ros_deploy_then_complete_step(tmp_path) -> None:
    with DeterministicOpenAIServer(tmp_path / "requests.jsonl") as server:
        client = AsyncOpenAI(api_key="test", base_url=server.base_url)
        deploy = await _completion(
            client,
            [
                {"role": "system", "content": "# 步骤：部署"},
                {"role": "user", "content": "选择已有 VPC 并创建 VSwitch"},
            ],
        )
        deploy_call = deploy[0].choices[0].delta.tool_calls[0]
        deploy_input = json.loads(deploy_call.function.arguments)
        assert deploy_call.function.name == "ros_deploy"
        assert deploy_input == {
            "action": "create",
            "stack_name": "contract-e2e-vswitch",
            "template_url": PIPELINE_VSWITCH_TEMPLATE_PATH,
            "parameters": {},
            "region_id": "cn-hangzhou",
        }

        complete = await _completion(
            client,
            [
                {"role": "system", "content": "# 步骤：部署"},
                {"role": "user", "content": "选择已有 VPC 并创建 VSwitch"},
                _tool_call_message("ros_deploy"),
                {
                    "role": "tool",
                    "tool_call_id": "call_e2e_ros_deploy",
                    "content": '{"stack_id":"stack-e2e-fixture"}',
                },
            ],
        )
        complete_call = complete[0].choices[0].delta.tool_calls[0]
        assert complete_call.function.name == "complete_step"
        assert json.loads(complete_call.function.arguments) == {
            "conclusion": {"status": "success", "stack_id": "stack-e2e-fixture"}
        }
        await client.close()


async def _completion(client: AsyncOpenAI, messages: list[dict]) -> list:
    response = await client.chat.completions.create(model="fixture", messages=messages, stream=True)
    return [chunk async for chunk in response]


@pytest.mark.asyncio
async def test_confirmation_fixture_distinguishes_presentation_from_final_user_selection(tmp_path):
    from iac_code.pipeline.selling.hooks.confirm_and_select import enrich_completion_input

    candidate = "Contract VPC"
    evaluated = [{"candidate": {"name": candidate}, "failed": False}]
    with DeterministicOpenAIServer(tmp_path / "requests.jsonl") as server:
        async with AsyncOpenAI(api_key="test", base_url=server.base_url) as client:
            for text, choosing in [
                (PIPELINE_PROMPT_MARKER, False),
                ("选择方案0", True),
                (
                    json.dumps({"selected_candidate_index": 0, "parameter_overrides": {"CidrBlock": "10.0.0.0/16"}}),
                    True,
                ),
                (json.dumps({"selected_candidate_name": "missing"}), False),
                (json.dumps({"selected_candidate_index": 1}), False),
            ]:
                chunks = await _completion(
                    client,
                    [
                        {"role": "system", "content": "# 步骤：方案确认与选择"},
                        {"role": "user", "content": text},
                    ],
                )
                arguments = json.loads(chunks[0].choices[0].delta.tool_calls[0].function.arguments)
                conclusion = arguments["conclusion"]
                assert bool(conclusion.get("selected_candidate_name")) is choosing
                assert conclusion["options"][0]["candidate_index"] == 0
                if choosing:
                    assert conclusion["user_input"] == text
                    assert (
                        enrich_completion_input(
                            tool_input=arguments,
                            context_snapshot={"evaluated_candidates": evaluated},
                            completion_guard_state={"resuming_candidate_selection": True},
                        )
                        == arguments
                    )
                    if text.startswith("{"):
                        assert conclusion["parameter_overrides"] == {"CidrBlock": "10.0.0.0/16"}


def _tool_call_message(name: str) -> dict:
    return {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {
                "id": "call_e2e_{}".format(name),
                "type": "function",
                "function": {"name": name, "arguments": "{}"},
            }
        ],
    }
