"""Check inline security group rules in the actual ROS template written by A2A."""

import copy
import json
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

SOURCE = Path(__file__).with_name("web.yaml")
QUESTION = (
    "请帮我完成杭州双可用区高可用 Web 服务的 ROS 模板。工作区 web.yaml 是网络和计算部分，"
    "公网 ALB 的 HTTP 80 监听把请求转给两台 ECS。请先读内置 VPC 知识库的安全组设计，"
    "然后在文件里只补齐 Front 和 Back 的内联入站规则。Front 只允许公网 IPv4 访问 TCP 80，"
    "Back 只允许来自 Front 安全组的 TCP 80。保留其余配置和参数，不部署，不调用云端服务。"
)


def template(path):
    result = parse_template_source(path.read_text(encoding="utf-8"))
    if not result.template or result.analysis_incomplete:
        raise ValueError("Expected a parseable ROS template")
    return result.template.data


def allowed(rule, source):
    return (
        isinstance(rule, dict)
        and str(rule.get("IpProtocol")).lower() == "tcp"
        and rule.get("PortRange") == "80/80"
        and rule.get("Policy", "accept") == "accept"
        and rule.get("NicType", "intranet") == "intranet"
        and all(rule.get(k) == v for k, v in source.items())
        and rule.keys() <= {"IpProtocol", "PortRange", "Policy", "NicType", "Description", "Priority", *source}
    )


def inspect_template(actual):
    # Compare parsed resources so harmless YAML reformatting and long-form references work.
    rest = copy.deepcopy(actual)
    checks = {}
    for group, source in (("Front", {"SourceCidrIp": "0.0.0.0/0"}), ("Back", {"SourceGroupId": {"Ref": "Front"}})):
        props = rest["Resources"][group]["Properties"]
        ingress = props.get("SecurityGroupIngress")
        checks[group + " VPC ingress"] = (
            props.get("VpcId") == {"Ref": "Network"}
            and isinstance(ingress, list)
            and len(ingress) == 1
            and allowed(ingress[0], source)
        )
        props["SecurityGroupIngress"] = []
    checks["original public ALB, zones, HTTP listener and backends preserved"] = rest == template(SOURCE)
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
                if all(term in content for term in ("products/vpc/vpc.md", "NicType", "intranet")):
                    return True
    return False
