"""Run cash withdrawal after short-term use through the real A2A assistant."""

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
from scripts.ci.cases.bss_balance_withdrawal.scenario import FOLLOW_UP, QUESTION, compare  # noqa: E402
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import (  # noqa: E402
    auto_evidence,
    configure_permissions,
    final_text,
)
from scripts.ci.run_step_followup_a2a import results  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "bss-balance-withdrawal-a2a"
GUIDE = "clouds/aliyun/products/bss/balance-withdrawal.md"


def execute(args, config):
    run = args.run_dir
    configure_permissions(config)
    settings_file = config / "settings.yml"
    settings = yaml.safe_load(settings_file.read_text(encoding="utf-8"))
    for tool in ("write_file", "edit_file", "web_fetch", "web_search"):
        settings["permissions"]["allow"].remove(tool)
        settings["permissions"]["deny"].append(tool)
    settings["permissions"]["deny"].extend(["aliyun_api", "aliyun_doc_search"])
    settings_file.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding="utf-8")
    home, workspace = run / "home", run / "workspace"
    home.mkdir(mode=0o700, exist_ok=True)
    workspace.mkdir(exist_ok=True)
    port = _free_port("127.0.0.1")
    url = f"http://127.0.0.1:{port}"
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
            first = stream_message(
                server_url=url,
                cwd=str(workspace),
                prompt=QUESTION,
                name="refund",
                run_dir=run,
                timeout=180,
                redaction_env=env,
            )
            calls = tool_inputs(config)
            outcomes = results(config)
            second = stream_message(
                server_url=url,
                cwd=str(workspace),
                prompt=FOLLOW_UP,
                name="accounts",
                run_dir=run,
                context_id=first.context_id,
                task_id=first.task_id,
                timeout=180,
                redaction_env=env,
            )
        finally:
            server.terminate()
    # Require the actual reserve and release terms before any follow-up cues.
    records = capture.store.records()
    wiki = auto_evidence(config, records)
    models = {q["model"] for q in wiki["requests"] if q["kind"] == "main"}
    excerpts = []
    for call in calls:
        result = outcomes.get(call["id"], {})
        if result.get("is_error") is not False:
            continue
        content = str(result.get("content", ""))
        if call["name"] == "read_file" and str(call["input"].get("path", "")).endswith(GUIDE):
            excerpts.append(content)
        elif call["name"] == "grep":
            excerpts.extend(line for line in content.splitlines() if GUIDE in line)
    for record in records:
        attrs = record.get("attributes", {})
        messages = str(attrs.get("gen_ai.input.messages", ""))
        if (
            attrs.get("gen_ai.span.kind") == "LLM"
            and "b_hours_left" not in messages
            and GUIDE in messages
            and "Wiki keyword extraction" not in str(attrs.get("gen_ai.system_instructions", ""))
        ):
            excerpts.append(messages)
    guidance = "\n".join(excerpts)
    answer = final_text(run / "refund.events.jsonl") or first.text
    follow_up = final_text(run / "accounts.events.jsonl") or second.text
    (run / "answer.txt").write_text(answer + "\n\n" + follow_up, encoding="utf-8")
    return {
        "A2A completed": all(t.last_status_state in NORMAL_TURN_TERMINAL_STATES for t in (first, second)),
        "same conversation": bool(first.context_id) and first.context_id == second.context_id,
        "requested model answered": models == {args.model},
        "Auto Wiki enabled": env.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true" and bool(wiki["queries"]),
        "withdrawal terms delivered before first answer": all(
            phrase in guidance for phrase in ("预留 100 元", "最后一次释放起满 24 小时")
        ),
        "local consultation only": all(c["name"] in {"read_file", "glob", "grep"} for c in tool_inputs(config)),
        **compare(answer, follow_up),
    }


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        run_e2e.CASES += (
            run_e2e.Case(
                CASE,
                str(Path(__file__).resolve().relative_to(REPO)),
                ("--execute",),
                450,
                "live",
                live_runner="knowledge_wiki_normal",
                group="readonly",
            ),
        )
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
    if not config.is_relative_to(args.run_dir):
        raise ValueError("An isolated CI configuration is required")
    start = time.monotonic()
    try:
        checks = execute(args, config)
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        checks = {"A2A completed": False}
    finally:
        for filename in (".credentials.yml", ".cloud-credentials.yml", "settings.yml"):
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
