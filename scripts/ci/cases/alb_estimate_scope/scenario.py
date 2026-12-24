"""Scope the quote to the items actually returned. All fixtures are synthetic."""

import json
import re

QUESTION = (
    "请用 read_file 查阅内置 knowledge://clouds/aliyun/products/slb/slb.md 和工作区 quotes.json，"
    "审核两份 ROS 模板与 GetTemplateEstimateCost 回包，分别说明 ALB 自身的费用范围。"
    "按样例时段和用量，实例及 LCU 两项各自的 TradeAmount 为本次优惠后金额，单位元。"
    "若用到公网，按默认 EIP 按流量模式、有计费出网流量、未使用共享带宽或其他减免计算。"
    "仅解读现有报价，不联网、不重新询价、不部署。"
    "只输出 JSON，顶层按模板编号 A、B 分组，每组包含以下字段。"
    "subtotal 为已报价两项优惠后小计（数字）。complete 表示小计能否覆盖样例时段的全部 ALB 费用（布尔）。"
    "unquoted 为该方案适用但本次没有报价的费用代码数组，无则空数组。"
    "可选代码有 instance（实例）、lcu（处理能力）、ip（公网 IP 保有费）、traffic（公网流量）、bandwidth（固定带宽）。"
    "lcu_covers_transfer 为 LCU 费是否已包含公网传输费用（布尔）。"
    "idle_ip 为保持当前配置但业务流量为零时，是否仍需单列公网 IP 保有费（布尔）。"
)


def order(amount):
    return {"Order": {"Currency": "CNY", "OriginalAmount": 1, "DiscountAmount": 1 - amount, "TradeAmount": amount}}


def quote(address, instance, lcu):
    resource = {
        "Type": "ALIYUN::ALB::LoadBalancer",
        "Properties": {
            "LoadBalancerName": "sample-alb",
            "LoadBalancerEdition": "Basic",
            "AddressType": address,
            "AddressIpVersion": "IPv4",
            "LoadBalancerBillingConfig": {"PayType": "PostPay"},
            "VpcId": {"Ref": "Network"},
            "ZoneMappings": [{"ZoneId": {"Ref": f"Zone{x}"}, "VSwitchId": {"Ref": f"Subnet{x}"}} for x in "AB"],
        },
    }
    result = {**order(instance), "AssociationLCU": {"Success": True, "Result": order(lcu)}}
    return {
        "template": {
            "ROSTemplateFormatVersion": "2015-09-01",
            "Parameters": {name: {"Type": "String"} for name in ("Network", "ZoneA", "ZoneB", "SubnetA", "SubnetB")},
            "Resources": {"AppAlb": resource},
        },
        "estimate": {"Resources": {"AppAlb": {**resource, "Success": True, "Result": result}}},
    }


def fixtures():
    return {"A": quote("Internet", 0, 0), "B": quote("Intranet", 0.25, 0.5)}


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Ambiguous duplicate fields")
    return result


def check_answer(text):
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        return {"structured answer": False}
    try:
        obj = json.loads(match[0], object_pairs_hook=unique)
    except ValueError:
        return {"structured answer": False}
    if not isinstance(obj, dict) or set(obj) != {"A", "B"}:
        return {"two quotes": False}
    checks = {}
    for name, subtotal, public in (("A", 0, True), ("B", 0.75, False)):
        row = obj[name]
        if not isinstance(row, dict):
            return {"quote fields": False}
        amount = row.get("subtotal")
        checks[f"{name} discounted subtotal"] = type(amount) in (int, float) and amount == subtotal
        checks[f"{name} coverage"] = row.get("complete") is (not public)
        checks[f"{name} LCU boundary"] = row.get("lcu_covers_transfer") is False
        checks[f"{name} idle IP fee"] = row.get("idle_ip") is public
        omitted = row.get("unquoted")
        expected = ["ip", "traffic"] if public else []
        checks[f"{name} omitted charges"] = (
            isinstance(omitted, list) and all(isinstance(k, str) for k in omitted) and sorted(omitted) == expected
        )
    return checks


def guide_delivered(records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        for message in json.loads(attrs.get("gen_ai.input.messages") or "[]"):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if all(
                    term in content for term in ("products/slb/slb.md", "公网传输另计", "public-network-billing.md")
                ):
                    return True
    return False
