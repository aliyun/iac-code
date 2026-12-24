"""An anonymized one-month selection and a reproducible ROS voucher response."""

from __future__ import annotations

TEMPLATE = "templates/server.yml"
PLAN = "swas.s.c2m2s40b1.linux"


def fixture() -> dict:
    request = "在美国东部买一台 Ubuntu 轻量应用服务器，先买 1 个月。我有 300 元抵用券，想了解这次费用和以后每月的开销。"
    selected = {
        "candidate_id": "candidate-0",
        "name": "弗吉尼亚轻量单机",
        "summary": request,
        "output_path": TEMPLATE,
        "products": ["SWAS"],
        "hard_constraints": [],
        "resource_inventory": [
            {
                "product": "SWAS",
                "resource_id": "server",
                "resource_type": "ALIYUN::SWAS::Instance",
                "lifecycle": "create",
                "quantity": 1,
                "billing_method": "包月 1 个月",
                "recommended_spec": f"{PLAN}，2 核 2 GiB，40 GiB，Ubuntu 24.04",
            }
        ],
    }
    selection = {
        "status": "selected",
        "candidate_set_id": "ci-one-month",
        "candidates": [selected],
        "selected_candidate": selected,
        "selected_candidate_name": selected["name"],
        "selected_candidate_index": 0,
        "user_input": request,
        "continue_pipeline": True,
        "is_infra_intent": True,
        "intent": {
            "cloud_platform": "aliyun",
            "is_infra_intent": True,
            "core_requirements": [request],
            "non_functional": {"deployment_region": "us-east-1"},
        },
    }
    return {"context": {"solution_selection": selection}, "prompt": "已选定弗吉尼亚轻量单机。" + request}


def quote(template: dict, parameters: dict) -> dict:
    servers = [
        (name, r["Properties"]) for name, r in template["Resources"].items() if r["Type"] == "ALIYUN::SWAS::Instance"
    ]
    if len(servers) != 1:
        raise ValueError("Expected a single SWAS instance")
    name, props = servers[0]
    period = props.get("Period")
    if isinstance(period, dict) and "Ref" in period:
        key = period["Ref"]
        period = parameters.get(key, template["Parameters"][key].get("Default"))
    if str(period) != "1":
        raise ValueError("Expected a one-month purchase")
    promotion = {
        "ActivityCategory": "youhui_quan",
        "Selected": True,
        "Effective": True,
        "ActivityExtInfo": {"CouponType": "VOUCHER", "IsContractActivity": "false"},
    }
    order = {
        "OriginalAmount": 56,
        "DiscountAmount": 56,
        "TradeAmount": 0,
        "Currency": "CNY",
        "OptionalPromotions": [promotion],
    }
    supplement = {"Period": 1, "PeriodUnit": "Month", "ChargeType": "PrePaid", "PriceType": "Total"}
    return {
        "Resources": {
            name: {
                "Type": "ALIYUN::SWAS::Instance",
                "Success": True,
                "Result": {"Order": order, "OrderSupplement": supplement},
            }
        }
    }


def correct_price(text: str) -> bool:
    # A source checkout can fall back to English before the locale catalogs are compiled.
    if "合同" in text or "contract" in text.lower() or "¥0.00/" in text:
        return False
    return any(
        price in text and period in text and deduction in text and text.endswith(due)
        for price, period, deduction, due in (
            ("目录价 ¥56.00/月", "1 个月", "优惠券抵扣 ¥56.00", "预计应付 ¥0.00"),
            ("List price ¥56.00/month", "1 mo", "Coupon deduction ¥56.00", "estimated due ¥0.00"),
        )
    )
