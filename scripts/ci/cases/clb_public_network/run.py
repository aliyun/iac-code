"""Run the ECS and public CLB quote regression through the real normal-mode A2A server."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from scripts.a2a.e2e.common import (  # noqa: E402
    NORMAL_TURN_TERMINAL_STATES,
    ManagedServer,
    _free_port,
    _write_server_config,
    stream_message,
    wait_for_server,
)
from scripts.ci.cases.clb_public_network.scenario import DRAFT, PROMPT, check_repair  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "clb-public-network-a2a"


def execute(args, config):
    run = args.run_dir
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
            "ros_estimate_template_cost",
            "ros_validate_template",
        ],
        "deny": ["bash", "aliyun_api", "ros_deploy", "ros_stack", "web_search", "web_fetch", "agent"],
    }
    settings_file.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding="utf-8")
    home, workspace = run / "home", run / "workspace"
    for path in (home, workspace):
        path.mkdir(mode=0o700, exist_ok=True)
    draft = workspace / "web.yaml"
    draft.write_text(DRAFT, encoding="utf-8")
    blocked, quoted = run / "blocked.txt", run / "quoted.yaml"
    blocked.unlink(missing_ok=True)
    quoted.unlink(missing_ok=True)
    port = _free_port("127.0.0.1")
    url = f"http://127.0.0.1:{port}"
    checks = {}
    server_config = _write_server_config(run, host="127.0.0.1", port=port, auto_approve_permissions=False)
    with ObserveCapture(run / "telemetry") as capture:
        env = {
            **os.environ,
            **capture.env,
            "PYTHONPATH": str(REPO / "src"),
            "IAC_CODE_ROS_AGENT_AWARENESS": "true",
            "IAC_CODE_PROVIDER": args.provider,
            "IAC_CODE_MODEL": args.model,
            "IAC_CODE_TELEMETRY_LOCAL_ONLY": "1",
            "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "SPAN_ONLY",
            "IAC_CODE_CONFIG_BACKUP_DIR": str(run / "backup"),
            "HOME": str(home),
            "USERPROFILE": str(home),
        }
        server = ManagedServer(
            python_cmd=[sys.executable],
            process_cwd=str(REPO),
            allowed_cwd=str(workspace),
            config_path=server_config,
            server_args=["-m", "scripts.ci.cases.clb_public_network.run", "--serve", str(server_config)],
            env=env,
            log_prefix=run / "server",
            run_mode="normal",
        )
        try:
            server.start()
            wait_for_server(url, timeout=60, owned_server=server)
            reply = stream_message(
                server_url=url,
                cwd=str(workspace),
                prompt=PROMPT,
                context_id="",
                task_id="",
                name="quote",
                run_dir=run,
                timeout=300,
                redaction_env=env,
            )
            checks["normal turn completed"] = (
                reply.last_status_state in NORMAL_TURN_TERMINAL_STATES and not reply.pipeline_event_types
            )
        finally:
            server.terminate()
    wiki = auto_evidence(config, capture.store.records())
    checks["requested model"] = {r["model"] for r in wiki["requests"] if r["kind"] == "main"} == {args.model}
    checks["Auto Wiki enabled"] = env.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true" and bool(wiki["queries"])
    body = draft.read_text(encoding="utf-8")
    checks["original quote blocked by ROS5110"] = blocked.exists()
    checks["corrected file quoted with same parameters"] = (
        quoted.exists() and quoted.read_text(encoding="utf-8") == body
    )
    checks.update(check_repair(body))
    return checks


def main(argv):
    if argv[0:1] == ["--serve"]:
        from unittest.mock import patch

        from iac_code.cli.main import app
        from scripts.ci.cases.clb_public_network.scenario import register

        with patch("iac_code.tools.cloud.registry.register_cloud_tools", register):
            sys.argv = [sys.argv[0], "a2a", "--config", argv[1]]
            return app()
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--allow-real-llm", action="store_true", required=True)
    args = parser.parse_args(argv)
    args.run_dir = args.run_dir.resolve()
    config = Path(os.environ["IAC_CODE_CONFIG_DIR"]).resolve()
    if config != args.run_dir / "config" or (config / ".cloud-credentials.yml").exists():
        parser.error("Use the isolated LLM-only CI runner")
    start = time.monotonic()
    try:
        checks = execute(args, config)
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        checks = {"A2A execution completed": False}
    finally:
        for filename in (".credentials.yml", "settings.yml"):
            (config / filename).unlink(missing_ok=True)
    summary = {
        "scenario": CASE,
        "model": args.model,
        "duration_seconds": round(time.monotonic() - start, 2),
        "checks": checks,
        "cleanup_status": "not-needed",
        "status": "passed" if all(checks.values()) else "failed",
    }
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))
    return int(summary["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
