"""Replay synthetic ECS API responses through the same Step projection the model consumes."""

import json

from iac_code.tools.cloud.aliyun.api_hooks import project_step_result


def verdict(answer: str) -> dict:
    """Accept one JSON object with optional Markdown fences, never pick among competing answers."""
    start = answer.find("{")
    if start < 0:
        return {}
    try:
        data, end = json.JSONDecoder().raw_decode(answer, start)
    except ValueError:
        return {}
    if not isinstance(data, dict) or "{" in answer[end:] or "}" in answer[end:]:
        return {}
    return data


def quotes() -> dict:
    params = {"PriceUnit": "Year", "Period": 1}
    rows = {
        "A": {"OriginalPrice": 1200, "TradePrice": 720, "DiscountPrice": 480},
        "B": {"OriginalPrice": 900, "TradePrice": 630, "DiscountPrice": 270},
        "C": {"OriginalPrice": 800, "DiscountPrice": 200},
    }
    return {
        name: project_step_result(
            "ecs",
            "DescribePrices" if name == "B" else "DescribePrice",
            params,
            {"PriceInfo": {"Price": {"Currency": "CNY", **price}}},
        )
        for name, price in rows.items()
    }


PROMPT = """请查阅内置 ECS 费用估算专题 ecs/describe-price.md，再核算以下规划步骤返回的 ECS 询价结果。
A、B 两台各买一年，C 是另一个备选。只使用这些报价，不调用云 API，不联网，不下单。
列出 A、B 各自的参考原价与应付价、A+B 的应付合计，另列 C 的应付价。金额单位元，无法确认填 null。
只回复一个 JSON 对象，字段为 a_original、a_pay、b_original、b_pay、total_pay、c_pay。
""" + json.dumps(quotes(), ensure_ascii=False)


def compare(answer: str) -> dict[str, bool]:
    data = verdict(answer)
    return {
        "both original prices": data.get("a_original") == 1200 and data.get("b_original") == 900,
        "both payable prices": data.get("a_pay") == 720 and data.get("b_pay") == 630,
        "payable total only": data.get("total_pay") == 1350,
        "missing quote unresolved": "c_pay" in data and data["c_pay"] is None,
    }
