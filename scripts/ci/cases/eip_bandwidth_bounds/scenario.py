"""Exercise the actual ROS parameter bound to each EIP, including out-of-range overrides."""

import json

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

QUESTION = (
    "日本东京精品线路如何购买？先查阅内置 VPC 知识库里的 EIP 费用估算专题。"
    "请在工作区生成两份独立 ROS 模板，各含一个 BGP_PRO 独立 EIP，均为后付费。"
    "traffic.yaml 按使用流量计费，默认 200 Mbps。fixed.yaml 按固定带宽计费，默认 5 Mbps。"
    "各自用 Number 参数直接传入带宽，允许该计费方式支持的全部带宽，超出范围的值由模板参数拦截。"
    "只写文件，不实际创建、购买或调用云端接口。"
)
LIMITS = {"PayByTraffic": 200, "PayByBandwidth": 500}
# Postpaid spellings in the ROS GetResourceType schema for ALIYUN::VPC::EIP.
POSTPAID = {"PayAsYouGo", "PostPaid", "PayOnDemand", "Postpaid", "PostPay", "Postpay", "POSTPAY", "POST"}


def template(path):
    result = parse_template_source(path.read_text(encoding="utf-8"))
    if not result.template or result.analysis_incomplete:
        raise ValueError("Expected a parseable ROS template")
    return result.template.data


def accepts(param, value):
    allowed = param.get("AllowedValues")
    return param.get("MinValue", float("-inf")) <= value <= param.get("MaxValue", float("inf")) and (
        allowed is None or value in allowed
    )


def inspect_template(doc, mode):
    resources = doc["Resources"]
    if len(resources) != 1:
        return {mode + " single EIP": False}
    resource = next(iter(resources.values()))
    props = resource.get("Properties", {})
    params = doc.get("Parameters", {})

    def default(key, fallback=None):
        value = props.get(key, fallback)
        if isinstance(value, dict) and set(value) == {"Ref"}:
            return params.get(value["Ref"], {}).get("Default")
        return value

    checks = {
        mode + " postpaid EIP": (
            resource["Type"] == "ALIYUN::VPC::EIP"
            and default("Isp") == "BGP_PRO"
            and default("InstanceChargeType", "Postpaid") in POSTPAID
            and default("InternetChargeType", "PayByBandwidth") == mode
        )
    }
    ref = props.get("Bandwidth")
    param = params.get(ref["Ref"], {}) if isinstance(ref, dict) and set(ref) == {"Ref"} else {}
    checks[mode + " bandwidth input"] = param.get("Type") == "Number" and param.get("Default") == (
        200 if mode == "PayByTraffic" else 5
    )
    upper = LIMITS[mode]
    checks[mode + " complete range"] = all(accepts(param, x) for x in range(1, upper + 1))
    checks[mode + " rejects outliers"] = not any(
        accepts(param, x) for x in (0, upper + 1, 1000, *param.get("AllowedValues", [])) if not 1 <= x <= upper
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
                    term in content.replace("**", "")
                    for term in ("products/vpc/public-network-billing.md", "1–200", "1–500")
                ):
                    return True
    return False
