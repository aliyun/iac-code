"""A caller-supplied endpoint only changes ROS routing in an isolated CI runtime."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from scripts.ci import run_e2e
from scripts.ci.ros_endpoint import RosEndpointResolver, validate_ros_endpoint

CUSTOM_ENDPOINT = "ros.testing.example"


@pytest.mark.asyncio
@pytest.mark.parametrize("product", ["ROS", "ros", "CDN", "ECS", "OSS"])
async def test_only_ros_uses_the_supplied_endpoint(product):
    endpoint = CUSTOM_ENDPOINT if product.casefold() == "ros" else "cdn.example"
    delegate = SimpleNamespace(resolve=AsyncMock(return_value=SimpleNamespace(wire_endpoint=endpoint)))
    calls = []
    resolver = RosEndpointResolver(delegate, CUSTOM_ENDPOINT, calls)
    contract, credential = SimpleNamespace(product=product), object()
    result = await resolver.resolve(contract, "cn-hangzhou", credential, explicit_endpoint=None)
    delegate.resolve.assert_awaited_once_with(
        contract,
        "cn-hangzhou",
        credential,
        explicit_endpoint=CUSTOM_ENDPOINT if product.casefold() == "ros" else None,
    )
    assert result.wire_endpoint == endpoint
    assert bool(calls) == (product.casefold() == "ros")


@pytest.mark.asyncio
async def test_unexpected_ros_route_cannot_be_reported_as_the_requested_endpoint():
    delegate = SimpleNamespace(resolve=AsyncMock(return_value=SimpleNamespace(wire_endpoint="ros.aliyuncs.com")))
    calls = []
    with pytest.raises(ValueError, match="did not select"):
        await RosEndpointResolver(delegate, CUSTOM_ENDPOINT, calls).resolve(
            SimpleNamespace(product="ros"),
            "cn-hangzhou",
            object(),
        )
    assert not calls


def test_ci_forwards_endpoint_only_to_the_selected_regression_and_redacts_public_reproduction():
    args = run_e2e.parse_args(["--case", "ssf-step2-cdn-topology", "--ros-endpoint", CUSTOM_ENDPOINT, "--list"])
    (case,) = run_e2e.select_cases(args)
    assert case.args == ("--ros-endpoint", CUSTOM_ENDPOINT)
    reproduction = run_e2e._rerun_configuration(case, None)
    assert CUSTOM_ENDPOINT not in str(reproduction)
    assert "--ros-endpoint REPLACE_WITH_ROS_ENDPOINT" in reproduction["localCommand"]
    default_args = run_e2e.parse_args(["--case", "ssf-step2-cdn-topology", "--list"])
    assert run_e2e.select_cases(default_args)[0].args == ()
    with pytest.raises(SystemExit):
        run_e2e.parse_args(["--suite", "live", "--ros-endpoint", CUSTOM_ENDPOINT, "--list"])


@pytest.mark.parametrize(
    "value",
    [
        "",
        "https://ros.example",
        "user:password@ros.example",
        "ros.example/path",
        "ros.example?token=example",
        "ros.example:443",
        "ros.example\n",
    ],
)
def test_endpoint_cannot_embed_credentials_or_url_components(value):
    with pytest.raises(ValueError):
        validate_ros_endpoint(value)
