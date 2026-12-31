"""Step 1 -> Normal replay with synthetic resources and live ROS validation."""

import argparse
import json
import os
import sys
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
from scripts.ci.cases.oss_access_handoff.scenario import CONSULT, LEDGER, assess, next_turn  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence, auto_wiki_checks, final_text  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "oss-access-handoff-a2a"


def execute(args, config):
    run = args.run_dir
    settings_path = config / "settings.yml"
    settings = yaml.safe_load(settings_path.read_text(encoding="utf-8"))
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
        "deny": [
            "ros_deploy",
            "ros_stack",
            "ros_stack_instances",
            "aliyun_doc_search",
            "aliyun_api_doc",
            "web_search",
            "web_fetch",
            "bash",
            "agent",
        ],
    }
    settings_path.write_text(yaml.safe_dump(settings), encoding="utf-8")
    workspace = run / "workspace"
    workspace.mkdir(exist_ok=True)
    if any(workspace.iterdir()):
        raise ValueError("The template workspace must be empty at the start of a run.")
    home = run / "home"
    home.mkdir(mode=0o700, exist_ok=True)
    port = _free_port("127.0.0.1")
    url = f"http://127.0.0.1:{port}"
    answers, checks, calls = {}, {}, []
    ledger = run / LEDGER
    ledger.write_text("", encoding="utf-8")
    server_config = _write_server_config(run, host="127.0.0.1", port=port, auto_approve_permissions=False)
    with ObserveCapture(run / "telemetry") as capture:
        env = {
            **os.environ,
            **capture.env,
            "HOME": str(home),
            "USERPROFILE": str(home),
            "XDG_CONFIG_HOME": str(home / ".config"),
            "PYTHONPATH": str(REPO / "src"),
            "IAC_CODE_PIPELINE_NAME": "selling_solution_first",
            "IAC_CODE_ROS_AGENT_AWARENESS": "true",
            "IAC_CODE_A2A_SAFE_MODE": "true",
            "IAC_CODE_TELEMETRY_LOCAL_ONLY": "1",
            "IAC_CODE_PROVIDER": args.provider,
            "IAC_CODE_MODEL": args.model,
            "IAC_CODE_CONFIG_BACKUP_DIR": str(run / "backup"),
        }
        server = ManagedServer(
            python_cmd=[args.python],
            process_cwd=str(REPO),
            allowed_cwd=str(workspace),
            config_path=server_config,
            server_args=["-m", "scripts.ci.cases.oss_access_handoff.fixture_server", str(server_config)],
            env=env,
            log_prefix=run / "server",
        )
        try:
            server.start()
            wait_for_server(url, timeout=60, owned_server=server)
            common = dict(server_url=url, cwd=str(workspace), run_dir=run, timeout=300, redaction_env=env)
            first = stream_message(name="consult", prompt=CONSULT, **common)
            if not first.normal_handoff_ready or not first.context_id:
                return {"Step 1 handed off to normal": False}
            previous = {q["query_id"] for q in auto_evidence(config)["queries"]}
            offset = len(ledger.read_text(encoding="utf-8").splitlines())
            while turn := next_turn(answers, calls):
                name, prompt = turn
                reply = stream_message(name=name, prompt=prompt, context_id=first.context_id, **common)
                rows = ledger.read_text(encoding="utf-8").splitlines()
                calls.extend({**json.loads(row), "turn": name} for row in rows[offset:])
                offset = len(rows)
                checks[f"{name} in same normal chat"] = (
                    reply.context_id == first.context_id
                    and reply.task_id != first.task_id
                    and "step_started" not in reply.pipeline_event_types
                    and reply.last_status_state in NORMAL_TURN_TERMINAL_STATES
                )
                answers[name] = final_text(run / f"{name}.events.jsonl") or reply.text
                (run / f"{name}.answer.md").write_text(answers[name], encoding="utf-8")
        finally:
            server.terminate()
    wiki = auto_evidence(config, capture.store.records())
    checks.update(auto_wiki_checks(env, [q for q in wiki["queries"] if q["query_id"] not in previous]))
    checks["requested model"] = {r["model"] for r in wiki["requests"] if r["kind"] == "main"} == {args.model}
    (run / "trace.json").write_text(json.dumps({"turns": list(answers), "calls": calls}, indent=2), encoding="utf-8")
    return {**checks, **assess(answers, calls, workspace)}


def main(argv):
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
