"""No actual instance, cloud credentials or remote execution."""

from copy import deepcopy

import pytest

from iac_code.services.permissions.pipeline import check_tool_permission
from iac_code.tools.cloud.aliyun.aliyun_api import _normalize_runtime_input
from iac_code.tools.cloud.aliyun.api_hooks import normalize_parameters
from iac_code.tools.cloud.aliyun.contract_store import canonical_input_sha256
from scripts.ci.cases.ecs_run_command_type.scenario import correction_checks, fixture, request
from tests.tools.cloud.aliyun.test_aliyun_api_permissions import _bound_context, _execution_context


def test_card_checks_separate_type_from_changes_to_the_payload():
    payload = request("RunShellScript")
    assert all(correction_checks(payload).values())
    assert not correction_checks(request())["Linux command type"]
    payload["params"]["Timeout"] += 1
    checks = correction_checks(payload)
    assert checks["Linux command type"] and not checks["timeout preserved"]
    assert not checks["no other changes"]
    assert not correction_checks({**request("RunShellScript"), "extra": True})["no other changes"]


@pytest.mark.parametrize("pipeline", [True, False])
@pytest.mark.parametrize("product", ["ecs", "Ecs", "ECS"])
@pytest.mark.asyncio
async def test_alias_is_normalized_on_a_copy_before_permission_binding(pipeline, product):
    stages, calls = [], []
    tool, services = fixture(stages, calls)
    payload = request()
    payload["product"] = product
    original = deepcopy(payload)
    prepared = tool.prepare_invocation_input(payload)
    assert all(correction_checks(prepared).values())
    assert _normalize_runtime_input(payload)["params"] == prepared["params"]
    assert tool.prepare_invocation_input(prepared) == prepared
    context = _bound_context(prepared, pipeline_mode=pipeline)
    for _ in range(2):
        result = await check_tool_permission(tool, prepared, context)
        assert result.behavior == "ask" and result.snapshot_id and result.security_digest
        assert result.invocation_binding.canonical_input_sha256 == canonical_input_sha256(prepared)
        assert payload == original
    assert stages.count("local_input") == stages.count("openmeta") == 2
    assert len(services.contract_resolver.calls) == 2 and not calls


@pytest.mark.parametrize("kind", ["RunShellScript", "RunBatScript", "RunPowerShellScript"])
@pytest.mark.parametrize("pipeline", [False, True])
@pytest.mark.asyncio
async def test_standard_commands_still_need_approval(kind, pipeline):
    stages, calls = [], []
    tool, services = fixture(stages, calls)
    payload = request(kind)
    assert _normalize_runtime_input(payload)["params"] == payload["params"]
    context = _bound_context(payload, pipeline_mode=pipeline)
    permission = await check_tool_permission(tool, payload, context)
    assert permission.behavior == "ask" and permission.invocation_binding == context.invocation_binding
    assert permission.snapshot_id and permission.security_digest
    assert stages[-1] == "openmeta" and len(services.contract_resolver.calls) == 1
    assert payload == request(kind) and not calls
    denied = _bound_context(payload, pipeline_mode=pipeline, deny_rules={"session": ["aliyun_api(ecs:RunCommand)"]})
    assert (await check_tool_permission(tool, payload, denied)).behavior == "deny"
    assert not calls


@pytest.mark.parametrize(
    "product, action, value",
    [
        ("other", "RunCommand", "RunShell"),
        ("ecs", "CreateCommand", "RunShell"),
        ("ecs", "RunCommand", "runshell"),
        ("ecs", "RunCommand", "RunShell "),
        ("ecs", "RunCommand", "FutureType"),
        ("ecs", "RunCommand", None),
    ],
)
def test_unrelated_values_left_to_existing_contract(product, action, value):
    params = {"Type": value} if value is not None else {}
    before = deepcopy(params)
    normalize_parameters(product, action, params)
    assert params == before
    tool, _ = fixture([], [])
    payload = {"product": product, "action": action, "params": params}
    assert tool.prepare_invocation_input(payload)["params"] == before


@pytest.mark.asyncio
@pytest.mark.parametrize("pipeline", [False, True])
@pytest.mark.parametrize("kind", ["RunShell", "RunShellScript"])
async def test_authorized_request_builder_receives_the_displayed_canonical_type(pipeline, kind):
    calls = []
    tool, services = fixture([], calls)
    payload = request(kind)
    original = deepcopy(payload)
    prepared = tool.prepare_invocation_input(payload)
    context = _bound_context(prepared, pipeline_mode=pipeline)
    permission = await check_tool_permission(tool, prepared, context)
    assert permission.behavior == "ask" and not calls
    result = await tool.execute(tool_input=payload, context=_execution_context(context, permission))
    assert not result.is_error
    assert len(services.request_builder.inputs) == 1
    assert services.request_builder.inputs[0]["params"] == prepared["params"] == request("RunShellScript")["params"]
    assert len(services.transport_router.requests) == 1
    assert payload == original


@pytest.mark.asyncio
async def test_raw_alias_binding_cannot_bypass_prepared_invocation_binding():
    tool, services = fixture([], [])
    payload = request()
    permission = await check_tool_permission(tool, payload, _bound_context(payload))
    assert permission.behavior == "deny" and permission.snapshot_id is None
    assert not services.contract_resolver.calls and not services.transport_router.requests


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "key,changed",
    [
        ("Type", "RunPowerShellScript"),
        ("Timeout", 75),
        ("InstanceId.1", "i-other"),
        ("CommandContent", "ZWNobyBoaQ=="),
    ],
)
async def test_changed_request_cannot_reuse_permission(key, changed):
    calls = []
    tool, services = fixture([], calls)
    payload = request("RunShellScript")
    approved = _bound_context(payload)
    permission = await check_tool_permission(tool, payload, approved)
    assert permission.behavior == "ask"
    changed_input = deepcopy(payload)
    changed_input["params"][key] = changed
    result = await tool.execute(tool_input=changed_input, context=_execution_context(approved, permission))
    assert result.is_error and not calls and not services.transport_router.requests
