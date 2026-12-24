"""Verify ECS reboot decisions across successive states in a single read-only A2A context."""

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
from scripts.ci.cases.ecs_reboot_state.scenario import (  # noqa: E402
    STATES,
    TASK,
    TURNS,
    assess,
    guide_delivered,
)
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence, configure_permissions, final_text  # noqa: E402
from scripts.ci.run_step_followup_a2a import results  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "ecs-reboot-state-a2a"


def execute(args, config):
    run = args.run_dir
    configure_permissions(config)
    settings_file = config / "settings.yml"
    settings = yaml.safe_load(settings_file.read_text(encoding="utf-8"))
    permissions = settings["permissions"]
    permissions["allow"] = ["read_file", "glob", "grep", "list_files"]
    permissions["deny"].extend(
        ["write_file", "edit_file", "aliyun_api", "aliyun_api_doc", "web_fetch", "web_search", "aliyun_doc_search"]
    )
    settings_file.write_text(yaml.safe_dump(settings), encoding="utf-8")
    workspace = run / "workspace"
    workspace.mkdir(exist_ok=True)
    port = _free_port("127.0.0.1")
    url = f"http://127.0.0.1:{port}"
    checks = {}
    home = run / "home"
    home.mkdir(mode=0o700, exist_ok=True)
    server_config = _write_server_config(run, host="127.0.0.1", port=port, auto_approve_permissions=False)
    with ObserveCapture(run / "telemetry") as capture:
        env = {
            **os.environ,
            **capture.env,
            "PYTHONPATH": os.pathsep.join(filter(None, (str(REPO / "src"), os.environ.get("PYTHONPATH")))),
            "IAC_CODE_MODE": "normal",
            "IAC_CODE_ROS_AGENT_AWARENESS": "true",
            "HOME": str(home),
            "USERPROFILE": str(home),
            "IAC_CODE_PROVIDER": args.provider,
            "IAC_CODE_MODEL": args.model,
            "IAC_CODE_TELEMETRY_LOCAL_ONLY": "1",
            "OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT": "SPAN_ONLY",
            "IAC_CODE_CONFIG_BACKUP_DIR": str(run / "backup"),
        }
        server = ManagedServer(
            python_cmd=[sys.executable],
            process_cwd=str(REPO),
            allowed_cwd=str(workspace),
            config_path=server_config,
            env=env,
            log_prefix=run / "server",
            run_mode="normal",
        )

        try:
            server.start()
            wait_for_server(url, timeout=60, owned_server=server)
            context = ""
            for index, (name, question) in enumerate(TURNS.items()):
                snapshot = f"status-{index}.json"
                data = {"InstanceStatuses": {"InstanceStatus": [{"InstanceId": "i-example", "Status": STATES[name]}]}}
                (workspace / snapshot).write_text(json.dumps(data), encoding="utf-8")
                before = {call["id"] for call in tool_inputs(config)}
                reply = stream_message(
                    server_url=url,
                    cwd=str(workspace),
                    prompt=question + TASK.format(snapshot=snapshot),
                    name=name,
                    context_id=context,
                    task_id="",
                    run_dir=run,
                    timeout=170,
                    redaction_env=env,
                )
                checks[f"{name} normal turn"] = (
                    bool(reply.context_id)
                    and (not context or reply.context_id == context)
                    and reply.last_status_state in NORMAL_TURN_TERMINAL_STATES
                    and "step_started" not in reply.pipeline_event_types
                )
                context = reply.context_id
                outputs = results(config)
                checks[f"{name} status read"] = any(
                    call["id"] not in before
                    and call["name"] == "read_file"
                    and Path(call["input"].get("path", "")).name == snapshot
                    and outputs.get(call["id"], {}).get("is_error") is False
                    and STATES[name] in str(outputs[call["id"]].get("content"))
                    for call in tool_inputs(config)
                )
                answer = final_text(run / f"{name}.events.jsonl") or reply.text
                (run / f"{name}.answer.md").write_text(answer, encoding="utf-8")
                checks[f"{name} next action"] = assess(name, answer)
        finally:
            server.terminate()
    records = capture.store.records()
    wiki = auto_evidence(config, records)
    checks["Auto Wiki enabled"] = env.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true" and bool(wiki["queries"])
    checks["requested model"] = {q["model"] for q in wiki["requests"] if q["kind"] == "main"} == {args.model}
    checks["guidance available before forced reboot decision"] = guide_delivered(records, results(config))
    checks["no execution attempts"] = not any(
        call["name"] in {"aliyun_api", "bash", "ros_stack", "ros_deploy"} for call in tool_inputs(config)
    )
    return checks


def main(argv):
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
    if not config.is_relative_to(args.run_dir) or (config / ".cloud-credentials.yml").exists():
        raise ValueError("An isolated LLM-only CI configuration is required")
    start = time.monotonic()
    try:
        checks = execute(args, config)
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        checks = {"A2A completed": False}
    finally:
        for filename in (".credentials.yml", "settings.yml"):
            (config / filename).unlink(missing_ok=True)
    summary = {
        "scenario": CASE,
        "llm_mocked": False,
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
