"""ROS estimates use yuan for CNY orders but fen for voucher details."""

import json
from decimal import Decimal, InvalidOperation
from typing import Any

from iac_code.tools.cloud.aliyun.api_hooks import model_content_hook


def _items(parent: Any, key: str):
    values = parent.get(key) if isinstance(parent, dict) else None
    if isinstance(values, list):
        yield from (item for item in values if isinstance(item, dict))


def _convert(voucher: dict, info_key: str, discount_key: str, total_key: str) -> bool:
    info = voucher.get(info_key)
    if not isinstance(info, dict) or info.get("CouponType") != "VOUCHER":
        return False
    if any("AmountUnit" in part or part.get("Currency", "CNY") != "CNY" for part in (voucher, info)):
        return False
    # Label the voucher only when all of its supplied amounts can be converted.
    changes = []
    for part, field in ((voucher, discount_key), (info, "AvailableAmount"), (info, total_key)):
        value = part.get(field)
        if value is None:
            continue
        if isinstance(value, str) and not value.replace(".", "", 1).isdecimal():
            return False
        try:
            amount = Decimal(str(value))
        except InvalidOperation:
            return False
        if not amount.is_finite() or amount < 0:
            return False
        yuan = amount / 100
        changes.append((part, field, format(yuan, "f") if isinstance(value, str) else float(yuan)))
    if not changes:
        return False
    for part, field, converted in changes:
        part[field] = converted
    voucher["AmountUnit"] = "CNY (元)"
    return True


@model_content_hook("ros", "GetTemplateEstimateCost")
def project_vouchers(content: str) -> str:
    if "VOUCHER" not in content and '"Rules"' not in content:
        return content
    try:
        body = json.loads(content)
    except ValueError:
        return content
    resources = body.get("Resources") if isinstance(body, dict) else None
    if not isinstance(resources, dict):
        return content
    changed = False
    for resource in resources.values():
        result = resource.get("Result") if isinstance(resource, dict) else None
        if not isinstance(result, dict):
            continue
        order = result.get("Order")
        if not isinstance(order, dict) or order.get("Currency") != "CNY":
            continue
        # Some products only return the voucher name in Rules, even on a fully discounted order.
        if not order.get("Coupons") and not order.get("OptionalPromotions"):
            for rule in _items(result.get("Rules"), "Rule"):
                name = str(rule.get("Name", "")).casefold()
                if "AvailableAmount" not in rule and any(t in name for t in ("优惠券", "代金券", "voucher", "coupon")):
                    rule["BalanceNote"] = "本次询价未返回券余额。券名中的金额及历史询价余额均不能作为当前余额。"
                    changed = True
        for row in (order, *_items(order.get("DetailInfos"), "ResourcePriceModel")):
            if row.get("Currency", "CNY") != "CNY":
                continue
            for coupon in _items(row.get("Coupons"), "Coupon"):
                changed |= _convert(coupon, "AdditionalInfo", "DiscountOff", "VoucherTotalAmount")
            for promo in _items(row, "OptionalPromotions"):
                changed |= _convert(promo, "ActivityExtInfo", "CanPromFee", "CouponTotalAmount")
    return json.dumps(body, ensure_ascii=False, indent=2) if changed else content
