"""Unambiguous payable prices for model-facing pipeline Steps."""

from decimal import Decimal, InvalidOperation
from typing import Any

from iac_code.tools.cloud.aliyun.api_hooks import step_result_projector


def _valid_amount(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)) or "_" in str(value):
        return False
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        return False
    return amount.is_finite() and amount >= 0


@step_result_projector("ecs", "DescribePrice")
def project_ecs_price(params: dict[str, Any], body: Any) -> Any:
    if not isinstance(body, dict):
        return body
    price_info = body.get("PriceInfo")
    if not isinstance(price_info, dict) or not isinstance(price_info.get("Price"), dict):
        return body
    price = price_info["Price"]
    detail_infos = price.get("DetailInfos")
    details = detail_infos.get("DetailInfo", []) if isinstance(detail_infos, dict) else []
    trade = price.get("TradePrice")
    original = price.get("OriginalPrice")
    result = {
        "Currency": price.get("Currency"),
        "PriceUnit": params.get("PriceUnit", "Hour"),
        "Period": params.get("Period", 1),
        "TradePrice": trade if _valid_amount(trade) else None,
        "DetailInfos": {
            "DetailInfo": [
                {"Resource": item.get("Resource"), "TradePrice": item.get("TradePrice")}
                for item in (details if isinstance(details, list) else [])
                if isinstance(item, dict)
            ]
        },
    }
    if result["TradePrice"] is not None and _valid_amount(original):
        result["OriginalPrice"] = original
        result["PriceNote"] = "OriginalPrice 为参考原价，仅 TradePrice 计入应付合计。"
    return result
