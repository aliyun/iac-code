"""No actual instance, cloud credentials or remote execution."""

from copy import deepcopy

import pytest

from iac_code.services.permissions.pipeline import check_tool_permission
from iac_code.tools.cloud.aliyun.aliyun_api import _normalize_runtime_input
from iac_code.tools.cloud.aliyun.api_contract import ApiContractError
from iac_code.tools.cloud.aliyun.api_hooks import normalize_parameters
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
@pytest.mark.asyncio
async def test_invalid_request_never_reaches_permission_prompt(pipeline):
    stages, calls = [], []
    tool, services = fixture(stages, calls)
    payload = request()
    context = _bound_context(payload, pipeline_mode=pipeline)
    for _ in range(2):
        with pytest.raises(ApiContractError, match="^invalid_parameter_enum:Type$"):
            _normalize_runtime_input(payload)
        result = await check_tool_permission(tool, payload, context)
        assert result.behavior == "deny" and "Type" in result.message
        assert result.snapshot_id is None and result.security_digest is None
        assert payload == request()
    assert stages == ["local_input", "local_input"]
    assert not services.contract_resolver.calls and not calls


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


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "key,changed",
    [
        ("Type", "RunShell"),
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
