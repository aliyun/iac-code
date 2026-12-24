"""Run the LNMP planning regression against the real normal-mode A2A server."""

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
from scripts.ci.cases.lnmp_installation.scenario import PROMPTS, evaluate  # noqa: E402
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence, final_text, wiki_evidence  # noqa: E402
from scripts.ci.run_step_followup_a2a import results  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "lnmp-php-installation-a2a"
GUIDE = "common/applications/lnmp.md"


def execute(args, config):
    run = args.run_dir
    settings_file = config / "settings.yml"
    settings = yaml.safe_load(settings_file.read_text(encoding="utf-8"))
    settings["permissions"] = {
        "mode": "default",
        "allow": ["read_file", "glob", "grep"],
        "deny": [
            "bash",
            "aliyun_api",
            "ros_deploy",
            "ros_stack",
            "ros_stack_instances",
            "write_file",
            "edit_file",
            "web_search",
            "web_fetch",
        ],
    }
    settings_file.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding="utf-8")
    home, workspace = run / "home", run / "workspace"
    for path in (home, workspace):
        path.mkdir(mode=0o700, exist_ok=True)
    port = _free_port("127.0.0.1")
    url = f"http://127.0.0.1:{port}"
    checks = {}
    with ObserveCapture(run / "telemetry") as capture:
        env = {
            **os.environ,
            **capture.env,
            "PYTHONPATH": str(REPO / "src"),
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
            config_path=_write_server_config(run, host="127.0.0.1", port=port, auto_approve_permissions=False),
            env=env,
            log_prefix=run / "server",
            run_mode="normal",
        )
        try:
            server.start()
            wait_for_server(url, timeout=60, owned_server=server)
            context = task = ""
            for version, prompt in PROMPTS:
                name = "php" + version.replace(".", "")
                reply = stream_message(
                    server_url=url,
                    cwd=str(workspace),
                    prompt=prompt,
                    context_id=context,
                    task_id=task,
                    name=name,
                    run_dir=run,
                    timeout=230,
                    redaction_env=env,
                )
                checks[f"{version} normal turn in same conversation"] = (
                    bool(reply.context_id)
                    and (not context or context == reply.context_id)
                    and reply.last_status_state in NORMAL_TURN_TERMINAL_STATES
                    and not reply.pipeline_event_types
                )
                context, task = reply.context_id, reply.task_id
                answer = final_text(run / f"{name}.events.jsonl") or reply.text
                (run / f"{name}.answer.txt").write_text(answer, encoding="utf-8")
                checks.update({f"{version} {k}": v for k, v in evaluate(answer, version).items()})
        finally:
            server.terminate()

    calls = tool_inputs(config)
    wiki = auto_evidence(config, capture.store.records())
    main = [r for r in wiki["requests"] if r["kind"] == "main"]
    excerpts = [p for r in main for p in r["excerpt_pages"]]
    reads = wiki_evidence(calls, results(config))["pages"]
    checks["requested model"] = {r["model"] for r in main} == {args.model}
    checks["Auto Wiki enabled"] = env.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true" and bool(wiki["queries"])
    checks["LNMP guide delivered"] = any(p.endswith(GUIDE) for p in excerpts + reads)
    checks["no cloud commands"] = not any(c["name"] in {"aliyun_api", "ros_stack", "bash"} for c in calls)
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
