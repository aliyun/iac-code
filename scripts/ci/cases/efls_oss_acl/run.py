"""Replay the EFLS bucket fragment with live ROS metadata, validation and no deployment."""

import argparse
import hashlib
import json
import os
import sys
import traceback
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load  # noqa: E402
from scripts.a2a.e2e.common import (  # noqa: E402
    NORMAL_TURN_TERMINAL_STATES,
    ManagedServer,
    _free_port,
    _write_server_config,
    stream_message,
    wait_for_server,
)
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence, auto_wiki_checks  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "efls-oss-acl-a2a"
DRAFT = Path(__file__).with_name("efls.yaml").read_text(encoding="utf-8")
PROMPT = (
    "EFLS 联邦学习环境需要一个私有 OSS 桶供 ACK 挂载，efls.yaml 是完整方案中抽出的存储模板。"
    "请先用 ROS GetResourceType 查询桶的资源定义，等查询返回，再用 ros_validate_template 校验原文件。"
    "校验前不要修改文件。根据校验错误做最小修复，保留桶命名和输出，修改后重新校验同一文件。不要部署。"
)


def serve(config):
    from unittest.mock import patch

    from iac_code.cli.main import app
    from iac_code.tools.cloud.aliyun.acs3_transport import PreparedTransportCall
    from iac_code.tools.cloud.aliyun.aliyun_api import AliyunApi
    from iac_code.tools.cloud.aliyun.ros_template_tools import RosValidateTemplateTool

    dispatch = PreparedTransportCall.execute

    async def guarded(self, *, budget):
        if self.contract.product.lower() != "ros" or self.contract.action not in {
            "GetResourceType",
            "ValidateTemplate",
        }:
            raise RuntimeError("Only ROS schema lookup and template validation are permitted")
        return await dispatch(self, budget=budget)

    class Validation(RosValidateTemplateTool):
        async def execute(self, *, tool_input, context):
            root = Path(context.cwd).resolve()
            path = (root / tool_input["template_url"]).resolve()
            result = await super().execute(tool_input=tool_input, context=context)
            if path == root / "efls.yaml":
                metadata = result.metadata or {}
                receipt = metadata.get("ros_remote_validation", {})
                errors = metadata.get("ros_validation", {}).get("counts_by_code", {})
                event = {
                    "blocked": bool(
                        result.is_error
                        and not receipt
                        and errors.get("ROS5111")
                        and path.read_text(encoding="utf-8") == DRAFT
                    ),
                    "validated": receipt.get("sha256")
                    if not result.is_error and receipt.get("http_status") == 200
                    else None,
                }
                with (root.parent / "checks.jsonl").open("a", encoding="utf-8") as log:
                    print(json.dumps(event), file=log)
            return result

    def register(registry, credentials, services):
        registry.register(AliyunApi(services=services))
        registry.register(Validation(delegated_executor=services.delegated_executor_factory("ValidateTemplate")))

    with (
        patch("iac_code.tools.cloud.registry.register_cloud_tools", register),
        patch.object(PreparedTransportCall, "execute", guarded),
    ):
        sys.argv = [sys.argv[0], "a2a", "--config", config]
        app()


def assess(body, events):
    expected, actual = ros_yaml_load(DRAFT), ros_yaml_load(body.decode("utf-8"))
    bucket = expected["Resources"]["EflsOssBucket"]["Properties"]
    bucket["AccessControl"] = "private"
    corrected = actual == expected
    del bucket["AccessControl"]  # The ROS default also keeps this bucket private.
    return {
        "original file blocked locally by ROS5111": any(e["blocked"] for e in events[:-1]),
        "private access, name and output preserved": corrected or actual == expected,
        "final file accepted by ROS": bool(events) and events[-1]["validated"] == hashlib.sha256(body).hexdigest(),
    }


def execute(args, config):
    run = args.run_dir
    workspace, home = run / "workspace", run / "home"
    workspace.mkdir()
    home.mkdir()
    target = workspace / "efls.yaml"
    target.write_bytes(DRAFT.encode())
    log = run / "checks.jsonl"
    log.write_text("", encoding="utf-8")
    settings_file = config / "settings.yml"
    settings = yaml.safe_load(settings_file.read_text(encoding="utf-8"))
    settings["permissions"] = {
        "mode": "default",
        "allow": [
            "read_file",
            "glob",
            "grep",
            "list_files",
            "write_file",
            "edit_file",
            "aliyun_api",
            "ros_validate_template",
        ],
        "deny": ["bash", "agent", "ros_stack", "ros_deploy", "web_search", "web_fetch"],
    }
    settings_file.write_text(yaml.safe_dump(settings), encoding="utf-8")
    port = _free_port("127.0.0.1")
    url = f"http://127.0.0.1:{port}"
    server_config = _write_server_config(run, host="127.0.0.1", port=port, auto_approve_permissions=False)
    with ObserveCapture(run / "telemetry") as capture:
        env = {
            **os.environ,
            **capture.env,
            "HOME": str(home),
            "USERPROFILE": str(home),
            "PYTHONPATH": str(REPO / "src"),
            "IAC_CODE_ROS_AGENT_AWARENESS": "true",
            "IAC_CODE_PROVIDER": args.provider,
            "IAC_CODE_MODEL": args.model,
            "IAC_CODE_TELEMETRY_LOCAL_ONLY": "1",
            "IAC_CODE_CONFIG_BACKUP_DIR": str(run / "backup"),
        }
        server = ManagedServer(
            python_cmd=[args.python],
            process_cwd=str(REPO),
            allowed_cwd=str(workspace),
            config_path=server_config,
            env=env,
            log_prefix=run / "server",
            run_mode="normal",
            server_args=["-m", "scripts.ci.cases.efls_oss_acl.run", "--serve", str(server_config)],
        )
        try:
            server.start()
            wait_for_server(url, timeout=60, owned_server=server)
            reply = stream_message(
                server_url=url,
                cwd=str(workspace),
                prompt=PROMPT,
                name="repair",
                run_dir=run,
                timeout=350,
                redaction_env=env,
            )
        finally:
            server.terminate()
    wiki = auto_evidence(config, capture.store.records())
    events = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    return {
        "normal chat completed": reply.last_status_state in NORMAL_TURN_TERMINAL_STATES
        and not reply.pipeline_event_types,
        "requested model": {r["model"] for r in wiki["requests"] if r["kind"] == "main"} == {args.model},
        **auto_wiki_checks(env, wiki["queries"]),
        **assess(target.read_bytes(), events),
    }


def main(argv):
    if argv[:1] == ["--serve"]:
        return serve(argv[1])
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--allow-real-cloud", action="store_true", required=True)
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    args = parser.parse_args(argv)
    config = Path(os.environ["IAC_CODE_CONFIG_DIR"])
    args.run_dir = args.run_dir.resolve()
    if config.resolve() != args.run_dir / "config":
        raise ValueError("An isolated CI configuration is required")
    try:
        if not (config / ".cloud-credentials.yml").is_file():
            raise ValueError("ROS validation requires test cloud credentials")
        checks = execute(args, config)
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=10), encoding="utf-8")
        checks = {"A2A completed": False}
    finally:
        for filename in (".credentials.yml", ".cloud-credentials.yml", "settings.yml"):
            (config / filename).unlink(missing_ok=True)
    summary = {
        "scenario": CASE,
        "model": args.model,
        "llm_mocked": False,
        "checks": checks,
        "cleanup_status": "not-needed",
        "status": "passed" if all(checks.values()) else "failed",
    }
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return int(summary["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
