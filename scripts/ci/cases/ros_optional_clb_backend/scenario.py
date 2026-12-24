"""Observe actual Fn::If reachability in the project's ROS validator."""

import copy
import json
from collections import Counter
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.model import MaterializedTemplateSource, RequestValidationContext
from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source
from iac_code.tools.cloud.aliyun.ros_validation.validator import validate_ros_template

SOURCE = Path(__file__).with_name("web.yaml")
QUESTION = (
    "请先用 read_file 阅读 knowledge://clouds/aliyun/products/ros/ros-template.md 和 web.yaml，"
    "再补全这份 ROS 模板的 Conditions 和 Attach 的 BackendServers。CLB 始终挂载新建的 WebServer，"
    "可选参数 ExistingId 非空时还要挂载对应的已有 ECS。每个后端权重 100，使用 ServerId 和 Weight。"
    "定义 HasExisting 表示该参数非空，用 Fn::If 根据它切换两份完整的后端列表。"
    "保持其他参数与资源不变，直接保存 web.yaml，不调用云端，不部署。"
)


def parse(text):
    parsed = parse_template_source(text)
    if not parsed.template or parsed.analysis_incomplete:
        raise ValueError("Invalid ROS template")
    return parsed.template.data


def validate(doc, existing):
    return validate_ros_template(
        MaterializedTemplateSource(json.dumps(doc)),
        RequestValidationContext(action="PreviewStack"),
        parameter_bindings={"ExistingId": existing},
    )


def attachment(doc):
    return doc["Resources"]["Attach"]["Properties"]


def selected_members(doc, existing):
    if validate(doc, existing).has_errors:
        raise ValueError("Invalid template")
    expr = attachment(doc)["BackendServers"]
    if not isinstance(expr, dict) or set(expr) != {"Fn::If"}:
        raise ValueError("Missing conditional list")
    args = expr["Fn::If"]
    if args[0] != "HasExisting":
        raise ValueError("Expected HasExisting")
    # An unresolved Ref is reported only in a reachable arm. Probe copies, never the model's file.
    selected = []
    for index in (1, 2):
        probe = copy.deepcopy(doc)
        attachment(probe)["BackendServers"]["Fn::If"][index] = [
            {"ServerId": {"Ref": "MissingBranchProbe"}, "Weight": 100}
        ]
        if any(d.code == "ROS4001" for d in validate(probe, existing).diagnostics):
            selected.append(index)
    if len(selected) != 1:
        raise ValueError("Indeterminate branch")
    members = []
    for server in args[selected[0]]:
        if server.get("Type", "ecs") != "ecs":
            raise ValueError("Not an ECS backend")
        ref = server["ServerId"]
        if ref == {"Ref": "WebServer"} or ref == {"Fn::GetAtt": ["WebServer", "InstanceId"]}:
            node = "new-node"
        elif ref == {"Ref": "ExistingId"}:
            node = existing
        else:
            raise ValueError("Unknown backend")
        members.append((node, str(server["Weight"])))
    return Counter(members)


def check_template(path):
    doc = parse(path.read_text(encoding="utf-8"))
    rest = copy.deepcopy(doc)
    rest["Conditions"] = {}
    attachment(rest)["BackendServers"] = []
    checks = {"unchanged infrastructure": rest == parse(SOURCE.read_text(encoding="utf-8"))}
    for existing in ("", "i-synthetic-a", "i-synthetic-b"):
        expected = [("new-node", "100")]
        if existing:
            expected.append((existing, "100"))
        name = existing or "empty"
        try:
            checks[name] = selected_members(doc, existing) == Counter(expected)
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            checks[name] = False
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
                if all(term in content for term in ("products/ros/ros-template.md", "Fn::Not", "条件名列表", "Fn::If")):
                    return True
    return False
