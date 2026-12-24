"""R-kvstore DescribePrice adapters run before binding and before transport."""

import pytest

from iac_code.tools.cloud.aliyun.aliyun_api import _normalize_runtime_input
from iac_code.tools.cloud.aliyun.api_hooks import normalize_invocation_input, run_hooks


def test_double_maps_to_dual_replica_without_losing_subscription():
    params = {"OrderType": "BUY", "NodeType": "double", "ChargeType": "PrePaid", "Period": 1, "Quantity": 2}
    call = {"product": "R-kvstore", "action": "DescribePrice", "params": params}
    prepared = normalize_invocation_input(call)
    assert prepared["params"] == {**params, "NodeType": "MASTER_SLAVE"}
    assert params["NodeType"] == "double"
    assert _normalize_runtime_input(prepared)["params"] == prepared["params"]
    assert run_hooks("r-kvstore", "DescribePrice", prepared["params"]) is None


@pytest.mark.parametrize("months", [1, 12])
def test_months_without_billing_mode_cannot_silently_quote_pay_as_you_go(months):
    params = {"OrderType": "BUY", "Period": months}
    result = run_hooks("r-kvstore", "DescribePrice", params)
    assert result and result.is_error
    assert all(field in result.content for field in ("ChargeType=PrePaid", "PostPaid", "Period"))
    assert "ChargeType" not in params


@pytest.mark.parametrize(
    ("product", "action", "params"),
    [
        ("r-kvstore", "DescribePrice", {"OrderType": "BUY", "NodeType": "STAND_ALONE"}),
        ("r-kvstore", "DescribePrice", {"OrderType": "BUY", "ChargeType": "PostPaid"}),
        ("r-kvstore", "DescribePrice", {"OrderType": "RENEW", "Period": 1}),
        ("r-kvstore", "DescribePrice", {"OrderType": "UPGRADE", "Period": 1}),
        ("r-kvstore", "DescribePrice", {"OrderType": "BUY", "Period": 1, "Instances": '[{"ChargeType":"PrePaid"}]'}),
        ("r-kvstore", "CreateInstance", {"NodeType": "double", "Period": 1}),
        ("ecs", "DescribePrice", {"OrderType": "BUY", "NodeType": "double", "Period": 1}),
    ],
)
def test_other_requests_are_unchanged(product, action, params):
    call = {"product": product, "action": action, "params": params}
    assert normalize_invocation_input(call) == call
    assert run_hooks(product, action, params) is None
