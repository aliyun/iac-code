"""Case-local A2A process. Exercise the real model without cloud credentials."""

import argparse
import json
import sys
from pathlib import Path
from unittest.mock import patch

from scripts.ci.cases.oos_extension_catalog.scenario import lookup


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, required=True)
    args = parser.parse_args()
    run = args.config.parent
    from iac_code.cli.main import app
    from iac_code.tools.base import ToolResult
    from iac_code.tools.cloud import registry as cloud
    from iac_code.tools.cloud.aliyun.aliyun_api import AliyunApi

    register = cloud.register_cloud_tools

    def register_fixture(registry, credentials, services):
        register(registry, credentials, services)
        if registry.get("aliyun_api") is None:
            registry.register(AliyunApi(services=services))

    async def execute(tool, *, api_input, **kwargs):
        scene = (run / "scene").read_text(encoding="utf-8")
        event, data = lookup(scene, api_input)
        with (run / f"{scene}.calls").open("a", encoding="utf-8") as log:
            log.write(event + "\n")
        if isinstance(data, str):
            return ToolResult.error(data)
        return ToolResult.success(json.dumps(data))

    with (
        patch.object(cloud, "register_cloud_tools", register_fixture),
        patch.object(AliyunApi, "_execute_runtime_unattached", execute),
    ):
        sys.argv = [sys.argv[0], "a2a", "--config", str(args.config)]
        app()


if __name__ == "__main__":
    main()
