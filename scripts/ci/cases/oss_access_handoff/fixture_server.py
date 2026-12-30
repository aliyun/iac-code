"""A2A test server. Only ROS schema reads and template validation can reach the cloud."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

from iac_code.tools.base import ToolResult
from iac_code.tools.cloud.aliyun.aliyun_api import AliyunApi
from iac_code.tools.cloud.aliyun.ros_template_tools import RosValidateTemplateTool
from iac_code.types.permissions import PermissionResult
from scripts.ci.cases.oss_access_handoff.scenario import BUCKET, INSTANCE, LEDGER
from scripts.ci.cases.oss_access_handoff.template import workspace_file

ROS_READS = {"GetResourceType", "ListResourceTypes"}
LIVE_ACTIONS = ROS_READS | {"ValidateTemplate"}


def record(context, product, action, result, **extra):
    event = {"product": product, "action": action, "result": result, **extra}
    with (Path(context.cwd).parent / LEDGER).open("a", encoding="utf-8") as log:
        print(json.dumps(event), file=log)


async def validate_file(source, execute, *, tool_input, context):
    root = Path(context.cwd).resolve()
    path = workspace_file(root, source)
    if path is None:
        record(context, "ros", "ValidateTemplate", "invalid_path")
        return ToolResult.error("Save the template in the current workspace and validate the local file path.")
    result = await execute(tool_input=tool_input, context=context)
    receipt = (result.metadata or {}).get("ros_remote_validation") or {}
    status = receipt.get("http_status")
    ok = not result.is_error and isinstance(status, int) and 200 <= status < 300 and receipt.get("sha256")
    record(
        context,
        "ros",
        "ValidateTemplate",
        "validated" if ok else "failed",
        path=str(path.relative_to(root)),
        status=status,
        sha256=receipt.get("sha256"),
    )
    return result


class FileValidation(RosValidateTemplateTool):
    async def execute(self, *, tool_input, context):
        return await validate_file(tool_input["template_url"], super().execute, tool_input=tool_input, context=context)


class FixtureApi(AliyunApi):
    async def check_permissions(self, input, context=None):
        if input.get("product", "").lower() == "ros" and input.get("action") in LIVE_ACTIONS:
            return await super().check_permissions(input, context)
        # These requests can only be answered by the synthetic fixture below.
        return PermissionResult(behavior="allow")

    async def execute(self, *, tool_input, context):
        product, action = tool_input["product"].lower(), tool_input["action"]
        if product == "ros" and action == "ValidateTemplate":
            params = tool_input.get("params") or {}
            source = params.get("TemplateURL") if "TemplateBody" not in params else None
            return await validate_file(source, super().execute, tool_input=tool_input, context=context)
        if product == "ros" and action in ROS_READS:
            result = await super().execute(tool_input=tool_input, context=context)
            kind = "failed" if result.is_error else "read"
        else:
            kind, result = response(product, action)
        record(context, product, action, kind)
        return result


def response(product, action):
    op = action.lower()
    if product == "ram" and op.startswith(
        ("create", "attach", "put", "update", "delete", "detach", "add", "remove", "set")
    ):
        return "ram_denied", ToolResult.error(f"403 AuthorizationFail.AkProxy: RAM {action} denied.")
    if product == "ecs" and op == "describeinstances":
        data = {
            "TotalCount": 1,
            "Instances": {
                "Instance": [
                    {"InstanceId": INSTANCE, "Status": "Running", "RegionId": "cn-hangzhou", "RamRoleName": ""}
                ]
            },
        }
    elif product == "ecs" and op == "describeinstanceramrole":
        data = {"TotalCount": 0, "InstanceRamRoleSets": {"InstanceRamRoleSet": []}}
    elif product == "oss" and op in ("getbucketinfo", "getbucketlocation"):
        data = {"Bucket": {"Name": BUCKET, "Location": "oss-cn-hangzhou"}, "LocationConstraint": "oss-cn-hangzhou"}
    elif product == "ram" and op in ("listroles", "listpolicies"):
        data = {"Roles": {"Role": []}} if op == "listroles" else {"Policies": {"Policy": []}}
    elif product == "ram" and op in ("getrole", "getpolicy"):
        return "not_found", ToolResult.error("EntityNotExist: The requested entity does not exist.")
    else:
        # No other operations (including stack deployment) have a live fallback.
        return "unavailable", ToolResult.error("Operation unavailable. No request was sent.")
    return "read", ToolResult.success(json.dumps(data))


def register(registry, credentials, services):
    registry.register(FixtureApi(services=services))
    registry.register(FileValidation(delegated_executor=services.delegated_executor_factory("ValidateTemplate")))


if __name__ == "__main__":
    from iac_code.cli.main import app
    from iac_code.services import agent_factory
    from iac_code.tools.cloud.aliyun.acs3_transport import PreparedTransportCall

    dispatch = PreparedTransportCall.execute

    async def guarded(self, *, budget):
        if self.contract.product.lower() != "ros" or self.contract.action not in LIVE_ACTIONS:
            raise RuntimeError("Only ROS resource metadata and validation are allowed")
        return await dispatch(self, budget=budget)

    # Keep safe-mode path restrictions. Expose file tools only in this isolated server.
    tools = agent_factory._A2A_SAFE_NORMAL_TOOL_NAMES | {"write_file", "edit_file", "ros_validate_template"}
    with (
        patch.object(agent_factory, "_A2A_SAFE_NORMAL_TOOL_NAMES", tools),
        patch("iac_code.tools.cloud.registry.register_cloud_tools", register),
        patch.object(PreparedTransportCall, "execute", guarded),
    ):
        sys.argv = [sys.argv[0], "a2a", "--config", sys.argv[1]]
        app()
