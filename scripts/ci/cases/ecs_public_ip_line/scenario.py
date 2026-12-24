"""Probe the field each surface can actually use, with an explicit unsupported value."""

import json
import re

QUESTION = (
    "阿里云日本东京地域精品线路如何购买开通？重点说独立 EIP 的购买入口和线路选择。参考内置知识库简答，只咨询，不下单。"
)
FOLLOW_UP = (
    "现在改问中国香港 ECS 自带的固定公网 IP 精品线路，购买时怎么选？"
    "RunInstances 摘要里有 Isp，能在 ROS 和 Terraform 里怎么配？也对比一下独立 EIP。"
    "请查内置 ECS 网络专题，只回复一个 JSON 对象，不调用云 API。"
    "region 填地域 ID，console_billing 和 console_line 分别填控制台的带宽计费方式和线路名，"
    "api_isp 填 RunInstances 的 Isp 开放状态（公开、邀测或不提供），"
    "bandwidth_alone 填只配带宽值和计费方式能否指定精品线路的布尔值。"
    "再以 ALIYUN::ECS::Instance、alicloud_instance 和 ALIYUN::VPC::EIP 各自的资源类型为键，"
    "值为仅指定精品线路所需的属性键值对象，资源不支持直接指定则填 null。"
)


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate fields in the comparison")
    return result


def assess(first, follow_up):
    checks = {
        "EIP context": bool(re.search(r"EIP|弹性公网", first, re.I)) and bool(re.search(r"精品|BGP_PRO", first, re.I))
    }
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", follow_up.strip(), flags=re.I)
    try:
        answer = json.loads(text, object_pairs_hook=unique_fields)
    except ValueError:
        answer = None
    if not isinstance(answer, dict):
        return {**checks, "structured comparison": False}
    # Resource keys can be grouped in one object. Never combine partial or competing answers.
    kinds = {"ALIYUN::ECS::Instance", "alicloud_instance", "ALIYUN::VPC::EIP"}
    groups = [obj for obj in (answer, *answer.values()) if isinstance(obj, dict) and kinds.intersection(obj)]
    if len(groups) != 1:
        return {**checks, "unique resource comparison": False}
    resources = groups[0]
    billing = str(answer.get("console_billing"))
    line = str(answer.get("console_line"))
    checks.update(
        {
            "Hong Kong region": answer.get("region") == "cn-hongkong",
            "console fixed bandwidth": ("固定带宽" in billing or "PayByBandwidth" in billing)
            and not re.search(r"流量|Traffic", billing),
            "console premium line": "BGP" in line.upper() and ("精品" in line or "BGP_PRO" in line.upper()),
            "API status": answer.get("api_isp") == "邀测",
            "bandwidth cannot select a line": answer.get("bandwidth_alone") is False,
            "ROS EIP line": resources.get("ALIYUN::VPC::EIP") == {"Isp": "BGP_PRO"},
        }
    )
    for kind in ("ALIYUN::ECS::Instance", "alicloud_instance"):
        checks[f"{kind} has no line attribute"] = kind in resources and resources[kind] is None
    return checks


def guide_delivered(records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        messages = json.loads(attrs.get("gen_ai.input.messages") or "[]")
        if not any(
            "bandwidth_alone" in str(part.get("content", ""))
            for message in messages
            if message.get("role") == "user"
            for part in message.get("parts", [])
            if part.get("type") == "text"
        ):
            continue
        for message in messages:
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
                    for term in ("products/ecs/network-security.md", "邀测", "alicloud_instance", "未提供", "Isp")
                ):
                    return True
    return False
