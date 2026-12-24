"""A2A child process with real model and workspace, but no cloud connection."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from unittest.mock import patch

from iac_code.cli.main import app
from iac_code.tools.base import Tool, ToolResult
from iac_code.tools.cloud.aliyun.aliyun_api import AliyunApi
from iac_code.tools.cloud.aliyun.hooks.ros_validate import check_template
from iac_code.tools.cloud.aliyun.ros_template_tools import RosValidateTemplateTool
from scripts.ci.cases.rds_backup_restore.scenario import detached_backups


class BackupReader(Tool):
    name = "aliyun_api"
    description = AliyunApi().description
    input_schema = AliyunApi().input_schema

    def is_read_only(self, input):
        return True

    async def execute(self, *, tool_input, context):
        params = tool_input.get("params") or {}
        product, action = tool_input["product"].lower(), tool_input["action"]
        if product == "ros" and action == "ValidateTemplate":
            return validate_draft(context, params.get("TemplateURL", ""))
        if product == "rds" and action in {"DescribeBackups", "DescribeDBInstanceAttribute"}:
            return ToolResult.error("InvalidDBInstanceId.NotFound: The DB instance does not exist.")
        if product != "rds" or action != "DescribeDetachedBackups":
            return ToolResult.error("InvalidAction.NotFound: The specified API is not found.")
        if params.get("Region", tool_input.get("region_id")) != "cn-hangzhou":
            return ToolResult.error("Use the source region.")
        ledger = Path(context.cwd).parent / "backup-reads.jsonl"
        data = detached_backups(params, first=not ledger.exists())
        with ledger.open("a", encoding="utf-8") as log:
            log.write(json.dumps(data["Items"]["Backup"]) + "\n")
        return ToolResult.success(json.dumps(data))


class LocalValidation(Tool):
    name = "ros_validate_template"
    description = RosValidateTemplateTool().description
    input_schema = RosValidateTemplateTool().input_schema

    def is_read_only(self, input):
        return True

    async def execute(self, *, tool_input, context):
        return validate_draft(context, tool_input["template_url"])


def validate_draft(context, url):
    path = (Path(context.cwd) / url).resolve()
    if path != Path(context.cwd).resolve() / "clone.yaml" or not path.is_file():
        return ToolResult.error("Only clone.yaml is available.")
    outcome = check_template("ros", "ValidateTemplate", {"TemplateBody": path.read_text(encoding="utf-8")})
    return outcome.blocking_result or ToolResult.success(outcome.content or "OK")


def register(registry, credentials, services):
    registry.register(BackupReader())
    registry.register(LocalValidation())


if __name__ == "__main__":
    with patch("iac_code.tools.cloud.registry.register_cloud_tools", register):
        sys.argv = [sys.argv[0], "a2a", "--config", sys.argv[1]]
        app()
