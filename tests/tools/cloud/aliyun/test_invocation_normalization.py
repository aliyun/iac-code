"""Pure API adapters must agree with approval, execution, and restart recovery."""

from copy import deepcopy

import pytest

from iac_code.agent.agent_loop import AgentLoop
from iac_code.services.permission_wait import (
    PermissionWaitPolicy,
    build_permission_checkpoint,
    permission_execution_identity,
)
from iac_code.tools.base import ToolRegistry
from iac_code.tools.cloud.aliyun import api_hooks
from iac_code.tools.cloud.aliyun.api_contract import ApiContractError
from iac_code.tools.cloud.aliyun.contract_store import canonical_input_sha256
from iac_code.types.permissions import ToolPermissionContext
from iac_code.types.stream_events import (
    MessageEndEvent,
    MessageStartEvent,
    PermissionRequestEvent,
    PermissionWaitOutcome,
    PermissionWaitSuspended,
    ToolResultEvent,
    ToolUseEndEvent,
    ToolUseStartEvent,
    Usage,
)
from tests.tools.cloud.aliyun.test_aliyun_api_permissions import _canonical_contract, _execution_runtime


class _Provider:
    def __init__(self, payload=None):
        self.payload = payload

    def get_model_name(self):
        return "offline"

    async def stream(self, messages, system, tools=None):
        yield MessageStartEvent(message_id="one")
        if self.payload is not None:
            yield ToolUseStartEvent(tool_use_id="call", name="aliyun_api")
            yield ToolUseEndEvent(tool_use_id="call", name="aliyun_api", input=deepcopy(self.payload))
        yield MessageEndEvent(stop_reason="tool_use" if self.payload else "end_turn", usage=Usage())


@pytest.fixture
def generic_api(monkeypatch):
    api_hooks._ensure_loaded()
    monkeypatch.setattr(api_hooks, "_action_aliases", dict(api_hooks._action_aliases))
    monkeypatch.setattr(api_hooks, "_parameter_normalizers", dict(api_hooks._parameter_normalizers))
    api_hooks.register_action_alias("Example", "AddThing", "CreateThing")

    @api_hooks.parameter_normalizer("Example", "CreateThing")
    def normalize(product, action, params):
        if params.get("Mode") == "short":
            params["Mode"] = "expanded"
        if params.get("conflict"):
            raise ApiContractError("conflicting_parameter_alias", parameter="Mode")

    tool, runtime = _execution_runtime(
        _canonical_contract(product="Example", action="CreateThing", operation_type="write")
    )
    payload = {"product": "Example", "action": "AddThing", "region_id": "cn-hangzhou", "params": {"Mode": "short"}}
    registry = ToolRegistry()
    registry.register(tool)
    return tool, runtime, payload, registry


@pytest.mark.asyncio
@pytest.mark.parametrize("approved", [True, False])
async def test_another_products_adapters_reach_the_card_and_execution(generic_api, tmp_path, approved):
    tool, runtime, payload, registry = generic_api
    original = deepcopy(payload)
    prepared = tool.prepare_invocation_input(payload)
    assert prepared == {**payload, "action": "CreateThing", "params": {"Mode": "expanded"}}
    assert tool.prepare_invocation_input(prepared) == prepared
    loop = AgentLoop(
        provider_manager=_Provider(payload),
        cwd=str(tmp_path),
        system_prompt="system",
        tool_registry=registry,
        max_turns=1,
        permission_context=ToolPermissionContext(cwd=str(tmp_path)),
    )
    cards, results = [], []
    async for event in loop.run_streaming("go"):
        if isinstance(event, PermissionRequestEvent):
            cards.append(event)
            assert event.tool_input == prepared
            assert event.permission_result.invocation_binding.canonical_input_sha256 == canonical_input_sha256(prepared)
            assert not runtime.request_builder.inputs and not runtime.transport_router.requests
            event.response_future.set_result(approved)
        elif isinstance(event, ToolResultEvent):
            results.append(event)
    assert len(cards) == len(results) == 1 and results[0].is_error is not approved
    assert len(runtime.request_builder.inputs) == len(runtime.transport_router.requests) == int(approved)
    if approved:
        assert runtime.request_builder.inputs[0]["params"] == prepared["params"]
    assert payload == original


@pytest.mark.asyncio
async def test_rejected_adapter_is_reported_without_partial_changes_or_approval(generic_api, tmp_path):
    tool, runtime, payload, registry = generic_api
    payload["params"]["conflict"] = True
    original = deepcopy(payload)
    assert tool.prepare_invocation_input(payload) == original
    loop = AgentLoop(
        provider_manager=_Provider(payload),
        cwd=str(tmp_path),
        system_prompt="system",
        tool_registry=registry,
        max_turns=1,
        permission_context=ToolPermissionContext(cwd=str(tmp_path)),
    )
    events = [event async for event in loop.run_streaming("go")]
    assert not any(isinstance(event, PermissionRequestEvent) for event in events)
    results = [event for event in events if isinstance(event, ToolResultEvent)]
    assert len(results) == 1 and results[0].is_error and "conflicting values for parameter Mode" in results[0].result
    assert not runtime.contract_resolver.calls and not runtime.transport_router.requests
    assert payload == original


@pytest.mark.asyncio
async def test_aliases_survive_permission_restart_without_changing_original_payload(generic_api, tmp_path):
    tool, runtime, payload, registry = generic_api
    loop = AgentLoop(
        provider_manager=_Provider(payload),
        cwd=str(tmp_path),
        system_prompt="system",
        tool_registry=registry,
        max_turns=1,
        permission_context=ToolPermissionContext(cwd=str(tmp_path)),
    )
    card = None
    with pytest.raises(PermissionWaitSuspended):
        async for event in loop.run_streaming("go"):
            if isinstance(event, PermissionRequestEvent):
                card = event
                event.response_future.set_result(PermissionWaitOutcome.SUSPEND)
    assert card is not None and not runtime.transport_router.requests
    principal_ref, region = permission_execution_identity(
        tool_name=card.tool_name, tool_input=card.tool_input, permission_audit=card.permission_result.audit
    )
    checkpoint = build_permission_checkpoint(
        session_id="session",
        task_id=None,
        context_id="context",
        input_id="input",
        tool_use_id=card.tool_use_id,
        tool_name=card.tool_name,
        tool_input=card.tool_input,
        permission_class="normal",
        continuation_frame=card.continuation_frame,
        policy=PermissionWaitPolicy(),
        principal_ref=principal_ref,
        region=region,
    )
    checkpoint["decision"] = {"status": "claimed", "value": "allow_once", "claimId": "claim"}
    resumed = AgentLoop(
        provider_manager=_Provider(),
        cwd=str(tmp_path),
        system_prompt="system",
        tool_registry=registry,
        max_turns=1,
        permission_context=ToolPermissionContext(cwd=str(tmp_path)),
        resume_messages=list(loop.context_manager.get_messages()),
    )
    events = [event async for event in resumed.resume_permission_boundary(checkpoint)]
    assert not any(isinstance(event, PermissionRequestEvent) for event in events)
    assert any(isinstance(event, ToolResultEvent) and not event.is_error for event in events)
    assert len(runtime.transport_router.requests) == 1
    assert runtime.request_builder.inputs[0]["params"] == tool.prepare_invocation_input(payload)["params"]
    assert payload["action"] == "AddThing" and payload["params"]["Mode"] == "short"
