"""Keep the billing intent explicit when quoting a new Tair instance."""

from typing import Any

from iac_code.i18n import _
from iac_code.tools.base import ToolResult
from iac_code.tools.cloud.aliyun.api_hooks import before_call, parameter_normalizer


@parameter_normalizer("r-kvstore", "DescribePrice")
def normalize_node_type(product: str, action: str, params: dict[str, Any]) -> None:
    if params.get("NodeType") == "double":
        params["NodeType"] = "MASTER_SLAVE"


@before_call("r-kvstore", "DescribePrice")
def check_billing_period(product: str, action: str, params: dict[str, Any]) -> ToolResult | None:
    # Batch quotes can carry billing options in each Instances entry.
    if params.get("OrderType") != "BUY" or "Instances" in params:
        return None
    if "Period" in params and not params.get("ChargeType"):
        return ToolResult.error(
            _(
                "R-kvstore DescribePrice defaults to PostPaid. For a subscription, set ChargeType=PrePaid "
                "and keep Period. For pay-as-you-go, omit Period."
            )
        )
    return None
