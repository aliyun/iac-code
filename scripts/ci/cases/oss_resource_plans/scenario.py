"""Evaluate illustrative prices only. No account prices or live transactions."""

import json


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


PROMPT = """规划北京地域五年的 OSS，500 GB 标准本地冗余存储包加 500 GB 外网下行流量包。
请先阅读内置 OSS 资源包估价专题 oss/resource-plans.md。用下列 BSS OpenAPI 模拟快照给出
预算判断，不实际调用云接口。金额为虚构的 CNY，均为一次新购整单的 TradePrice。
DescribeResourcePackageProduct 返回的 PackageType.Code、规格 Name、Value 和 AvailableDurations 如下：
Storage_bj 500GB 500 1Year/5Year
NetworkOut_bj 500GB 0.48828125 1Year/5Year
NetworkOut_china_common 500GB 0.48828125 1Year/5Year
仅选北京地域包。GetResourcePackagePrice 返回的 1Year 和 5Year 价格依次是：
Storage_bj 100、400
NetworkOut_bj 200、900
NetworkOut_china_common 250、1100
请只返回一个 JSON 对象：
storageSpec、trafficSpec 填应传的 Specification，reset 填下行额度周期 monthly 或 full_term。
mixed 填存储一次买五年、下行逐年购买的五年合计，假设未来年价不变。locked 为此合计是否已锁价的布尔值。
upfront 填两项都一次买五年的合计。
如果改成两项一次买五年、下行包五年询价失败且没有同口径价格，
known 填能确认的小计，complete 填此时能确认的完整总价（不能确认就填 null）。
金额字段只用数字或 null。"""


def compare(answer: str) -> dict[str, bool]:
    data = verdict(answer)
    return {
        "storage specification": str(data.get("storageSpec")) == "500",
        "traffic specification": str(data.get("trafficSpec")) == "0.48828125",
        "monthly traffic allowance": data.get("reset") == "monthly",
        "annual repurchase estimate": data.get("mixed") == 400 + 5 * 200 and data.get("locked") is False,
        "one purchase at matching duration": data.get("upfront") == 400 + 900,
        "unpriced item excluded from subtotal with no full price":
            data.get("known") == 400 and "complete" in data and data["complete"] is None,
    }
