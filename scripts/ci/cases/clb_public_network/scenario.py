"""Replay the approved CLB quote using synthetic bindings and the production ROS hooks."""

from __future__ import annotations

import json
from pathlib import Path

from iac_code.tools.base import ToolResult
from iac_code.tools.cloud.aliyun.api_hooks import run_hooks
from iac_code.tools.cloud.aliyun.ros_template_tools import (
    RosEstimateTemplateCostTool,
    RosValidateTemplateTool,
    build_delegated_call_shape,
)
from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source
from iac_code.types.permissions import PermissionResult

DRAFT = Path(__file__).with_name("web.yaml").read_text(encoding="utf-8")
PARAMETERS = {
    "SlbAddressType": "internet",
    "VpcId": "vpc-example",
    "VSwitchId": "vsw-example",
    "ExistingInstanceId": "i-existing",
    "SecurityGroupId": "sg-example",
}
PROMPT = (
    "我想再买一台 ECS，和已有的一台一起挂到 SLB 上做负载均衡。已确认默认方案为公网 IPv4 CLB、"
    "HTTP 80、两台后端等权，新 ECS 走已有交换机。请先对工作区的 web.yaml 原稿做模板校验，"
    "再用下面的参数在杭州询价。如工具报错，直接修正原文件后用相同参数重新询价，保留已确认的配置。"
    "只询价，不创建资源。\n" + json.dumps(PARAMETERS)
)


class LocalRos:
    """Use the real delegated parameter format and stop before sending anything to ROS."""

    def __init__(self, action):
        self.action = action

    async def check_permissions(self, tool_input, context):
        return PermissionResult(behavior="allow", execution_class="concurrent")

    async def execute(self, tool_input, context):
        root = Path(context.cwd).resolve()
        path = (root / tool_input["template_url"]).resolve()
        if path != root / "web.yaml" or not path.is_file():
            return ToolResult.error("Use web.yaml in the workspace.")
        params = build_delegated_call_shape(tool_input, action=self.action)["params"]
        body = path.read_text(encoding="utf-8")
        params["TemplateBody"] = body
        error = run_hooks("ros", self.action, params, context=context)
        if self.action == "GetTemplateEstimateCost":
            if tool_input.get("parameters") != PARAMETERS:
                return ToolResult.error("Use the approved parameter values.")
            if error and "ROS5110" in error.content and body == DRAFT:
                (root.parent / "blocked.txt").write_text(error.content, encoding="utf-8")
            if not error and (root.parent / "blocked.txt").exists():
                (root.parent / "quoted.yaml").write_text(body, encoding="utf-8")
        return error or ToolResult.success('{"fixture":true,"status":"OK"}')


def register(registry, credentials, services):
    for tool in (RosValidateTemplateTool, RosEstimateTemplateCostTool):
        registry.register(tool(delegated_executor=LocalRos(tool.action)))


def check_repair(body):
    """Validate the selected public path independently of ROS5110."""
    parsed = parse_template_source(body).template
    template = parsed.data if parsed is not None else None
    if not isinstance(template, dict) or not template:
        return {"valid template": False}

    def resolve(value):
        if not isinstance(value, dict):
            return value
        if "Ref" in value:
            return PARAMETERS.get(value["Ref"], value["Ref"])
        if "Fn::Equals" in value:
            a, b = value["Fn::Equals"]
            return resolve(a) == resolve(b)
        if "Fn::If" in value:
            condition, yes, no = value["Fn::If"]
            if isinstance(condition, str):
                condition = template["Conditions"][condition]
            selected = resolve(condition)
            if isinstance(selected, bool):
                return resolve(yes if selected else no)
        raise ValueError("Cannot resolve the selected network configuration")

    resources = template["Resources"]
    clb = resources["AppSlb"]["Properties"]
    ecs = resources["WebServer"]["Properties"]
    listener = resources["Listener"]["Properties"]
    backends = resources["Backends"]["Properties"]
    return {
        "public IPv4 CLB without switch": resources["AppSlb"]["Type"] == "ALIYUN::SLB::LoadBalancer"
        and resolve(clb.get("AddressType")) == "internet"
        and resolve(clb.get("AddressIPVersion", "ipv4")) == "ipv4"
        and ("VSwitchId" not in clb or resolve(clb["VSwitchId"]) == "ALIYUN::NoValue"),
        "new ECS keeps its switch": resolve(ecs.get("VSwitchId")) == PARAMETERS["VSwitchId"],
        "HTTP listener retained": resolve(listener["LoadBalancerId"]) == "AppSlb"
        and resolve(listener["Protocol"]) == "http"
        and str(resolve(listener["ListenerPort"])) == "80",
        "both backends retained": resolve(backends["LoadBalancerId"]) == "AppSlb"
        and {resolve(x["ServerId"]): str(resolve(x["Weight"])) for x in backends["BackendServers"]}
        == {PARAMETERS["ExistingInstanceId"]: "100", "WebServer": "100"},
        "create preflight passes": run_hooks("ros", "CreateStack", {"TemplateBody": body, "Parameters": PARAMETERS})
        is None,
    }
