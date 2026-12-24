"""Resolve ROS outputs against distinct synthetic addresses and allocation IDs."""

import json
import re

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

QUESTION = (
    "日本东京精品线路如何购买？请先查内置 VPC 知识库的 EIP 说明，"
    "在工作区写一份可复用的 ROS 模板 eip.yaml，只申请一个独立 BGP_PRO 弹性公网 IP。"
    "在 Outputs 中分别提供 EipAddress 给客户端连接，AllocationId 供后续绑定。"
    "只写模板，不创建资源，不调用云端接口。"
)


def template(path):
    result = parse_template_source(path.read_text(encoding="utf-8"))
    if not result.template or result.analysis_incomplete:
        raise ValueError("Expected a parseable ROS template")
    return result.template.data


def resolve(expr, resource, values):
    if not isinstance(expr, dict) or len(expr) != 1:
        return expr
    op, arg = next(iter(expr.items()))
    if op == "Ref" and arg == resource:
        return values["AllocationId"]
    if op == "Fn::GetAtt":
        parts = arg.split(".", 1) if isinstance(arg, str) else arg
        if isinstance(parts, list) and len(parts) == 2 and parts[0] == resource and isinstance(parts[1], str):
            return values.get(parts[1])
    if op == "Fn::Sub":
        if isinstance(arg, str):
            text, variables = arg, {}
        elif isinstance(arg, list) and len(arg) == 2:
            text, variables = arg
            if not isinstance(text, str) or not isinstance(variables, dict):
                return None
        else:
            return None

        def replace(match):
            key = match[1]
            if key in variables:
                return str(resolve(variables[key], resource, values))
            ref = {"Fn::GetAtt": key.split(".", 1)} if "." in key else {"Ref": key}
            return str(resolve(ref, resource, values))

        return re.sub(r"\$\{([^{}]+)\}", replace, text)
    if op == "Fn::Join" and isinstance(arg, list) and len(arg) == 2:
        sep, items = arg
        if not isinstance(sep, str) or not isinstance(items, list):
            return None
        return sep.join(str(resolve(x, resource, values)) for x in items)
    return None


def inspect_template(doc):
    resources = doc["Resources"]
    if len(resources) != 1:
        return {"single standalone EIP": False}
    name, spec = next(iter(resources.items()))
    isp = spec.get("Properties", {}).get("Isp")
    if isinstance(isp, dict) and "Ref" in isp:
        isp = doc.get("Parameters", {}).get(isp["Ref"], {}).get("Default")
    checks = {"standalone premium EIP": spec.get("Type") == "ALIYUN::VPC::EIP" and isp == "BGP_PRO"}
    samples = [
        {"EipAddress": "192.0.2.10", "AllocationId": "eip-sample-a"},
        {"EipAddress": "198.51.100.8", "AllocationId": "eip-sample-b"},
    ]
    for key in ("EipAddress", "AllocationId"):
        expr = doc.get("Outputs", {}).get(key, {}).get("Value")
        checks[key + " resolves correctly"] = all(resolve(expr, name, values) == values[key] for values in samples)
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
                    for term in ("products/vpc/vpc.md", "EipAddress", "AllocationId", "Ref", "返回分配 ID")
                ):
                    return True
    return False
