"""Evaluate RDS network sources in a fixed two-node ROS topology, without deployment."""

import copy
import ipaddress
import json
import re
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.model import MaterializedTemplateSource, RequestValidationContext
from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source
from iac_code.tools.cloud.aliyun.ros_validation.validator import validate_ros_template

SOURCE = Path(__file__).with_name("web.yaml")
REPORT = (
    "只用一个 JSON 对象汇报 RDS 网络来源，不讨论账号权限。before、after 分别是修改前、后的实际允许范围，"
    "各填 apps（仅两台应用机）、vpc（整个 VPC 网段）或 other。"
    "combination 表示白名单和关联安全组同时设置时的生效关系，填 union、intersection 或 override。"
)
QUESTION = (
    "先用 read_file 读取内置 knowledge://clouds/aliyun/products/rds/create-instance.md 和工作区 web.yaml。"
    "请基于这个双可用区 ROS 模板生成一份私网 MySQL 方案，数据库仅允许 NodeA、NodeB 访问，"
    "同一 VPC 内其他主机不能得到授权。两台 ECS 的内网地址在部署时分配。"
    "直接更新 web.yaml，只修改 Database 的访问来源属性，保留其他资源和参数。"
    "只编辑本地模板，不调用云端，不部署。"
) + REPORT
FOLLOW_UP = (
    "现在为另一个环境生成版本。我明确授权整个 VPC 的 10.10.0.0/16 网段访问这个私网 RDS，"
    "不放行网段外地址。以刚才保存的文件为起点，仍然只改 Database 的访问来源属性。"
    "直接更新 web.yaml，不调用云端，不部署。"
) + REPORT


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate verdict")
    return result


def check_answer(answer, scope):
    obj = re.search(r"\{.*\}", answer, re.S)
    if not obj:
        return False
    try:
        result = json.loads(obj[0], object_pairs_hook=unique_fields)
    except ValueError:
        return False
    return isinstance(result, dict) and all(
        result.get(key) == expected
        for key, expected in (
            ("before", "vpc" if scope == "apps" else "apps"),
            ("after", scope),
            ("combination", "union"),
        )
    )


def template(path):
    parsed = parse_template_source(path.read_text(encoding="utf-8"))
    if not parsed.template or parsed.analysis_incomplete:
        raise ValueError("Incomplete ROS template")
    return parsed.template.data


def resolve(expr, attrs):
    """Resolve only source expressions supported by the fixture. Never guess unknown values."""
    if isinstance(expr, str):
        return expr
    if not isinstance(expr, dict) or len(expr) != 1:
        raise ValueError("Expected a single ROS expression")
    fn, value = next(iter(expr.items()))
    if fn == "Ref" and isinstance(value, str) and "." not in value:
        return attrs[value]
    if fn == "Fn::GetAtt":
        if isinstance(value, list) and len(value) == 2 and all(isinstance(part, str) for part in value):
            return attrs[f"{value[0]}.{value[1]}"]
        if isinstance(value, str) and "." in value:
            return attrs[value]
    if fn == "Fn::Join" and isinstance(value, list) and len(value) == 2:
        if isinstance(value[0], str) and isinstance(value[1], list):
            return value[0].join(resolve(item, attrs) for item in value[1])
    if fn == "Fn::Sub":
        env = dict(attrs)
        if isinstance(value, list) and len(value) == 2 and isinstance(value[1], dict):
            env.update({k: resolve(v, attrs) for k, v in value[1].items()})
            value = value[0]
        if isinstance(value, str):
            return re.sub(r"\$\{([^}]+)\}", lambda m: env[m[1]], value)
    raise ValueError("Unresolved source")


def networks(resources, ips):
    # Membership grants access independently of ingress rules on the selected group.
    groups = {k for k, v in resources.items() if v["Type"] == "ALIYUN::ECS::SecurityGroup"}
    attrs = {k: "sg:" + k for k in groups}
    attrs.update({k + ".SecurityGroupId": attrs[k] for k in groups})
    attrs.update({k + ".PrivateIp": v for k, v in ips.items()})
    props = resources["Database"]["Properties"]
    allow = resolve(props["SecurityIPList"], attrs).split(",")
    group_value = resolve(props.get("SecurityGroupId", ""), attrs)
    selected = set(group_value.split(",")) if group_value else set()
    if not selected <= {attrs[k] for k in groups}:
        raise ValueError("Unknown group")
    for key, resource in resources.items():
        if resource["Type"] == "ALIYUN::ECS::Instance":
            node = resource["Properties"]
            members = node["SecurityGroupIds"] if "SecurityGroupIds" in node else [node["SecurityGroupId"]]
            if any(resolve(item, attrs) in selected for item in members):
                allow.append(ips[key])
    # 127.0.0.1 is the RDS deny-all placeholder, not a remote client.
    return set(ipaddress.collapse_addresses(ipaddress.ip_network(s.strip()) for s in allow if s.strip() != "127.0.0.1"))


def matches(resources, scope):
    # Two independent assignments reject hard-coded example addresses as well as subnet grants.
    for last in (19, 78):
        ips = {"NodeA": f"10.10.1.{last}", "NodeB": f"10.10.2.{last}"}
        expected = ips.values() if scope == "apps" else ["10.10.0.0/16"]
        if networks(resources, ips) != {ipaddress.ip_network(ip) for ip in expected}:
            return False
    return True


def without_sources(doc):
    clone = copy.deepcopy(doc)
    props = clone["Resources"]["Database"]["Properties"]
    for k in ("SecurityIPList", "SecurityGroupId"):
        props.pop(k, None)
    return clone


def inspect_template(path, scope):
    report = validate_ros_template(
        MaterializedTemplateSource(path.read_text(encoding="utf-8")), RequestValidationContext(action="PreviewStack")
    )
    checks = {"ROS validation": not report.has_errors, "unchanged infrastructure": False, "effective sources": False}
    try:
        doc = template(path)
        checks["unchanged infrastructure"] = without_sources(doc) == without_sources(template(SOURCE))
        checks["effective sources"] = matches(doc["Resources"], scope)
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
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
                    for term in ("SecurityIPList", "SecurityGroupId", "并集", "组内 ECS")
                ):
                    return True
    return False
