"""Verify both CAS service tiers in independent solution-first A2A plans."""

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
    ManagedServer,
    _free_port,
    _write_server_config,
    stream_message,
    wait_for_server,
)
from scripts.ci.cases.cas_server_deployment.scenario import TIERS, assess, guide_delivered, prompt  # noqa: E402
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence, auto_wiki_checks, configure_permissions  # noqa: E402
from scripts.ci.run_plan_cost_refresh_a2a import envelopes  # noqa: E402
from scripts.ci.run_step_followup_a2a import results  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "cas-server-deployment-a2a"


def execute(args, config):
    checks = {}
    configure_permissions(config)
    for name, tier in TIERS.items():
        case = args.run_dir / name
        case.mkdir()
        checks.update({f"{name} {k}": v for k, v in plan(args, config, case, tier).items()})
    for key in ("Auto Wiki enabled", "Auto Wiki searched"):
        checks[key] = all(checks[f"{name} {key}"] for name in TIERS)
    return checks


def plan(args, config, run, tier):
    before = {call["id"] for call in tool_inputs(config)}
    previous_queries = {q["query_id"] for q in auto_evidence(config, [])["queries"]}
    settings_file = config / "settings.yml"
    settings = yaml.safe_load(settings_file.read_text(encoding="utf-8"))
    permissions = settings["permissions"]
    permissions["allow"] = ["read_file", "glob", "grep", "list_files"]
    permissions["deny"].extend(
        ["write_file", "edit_file", "web_fetch", "web_search", "aliyun_api", "aliyun_doc_search"]
    )
    settings_file.write_text(yaml.safe_dump(settings), encoding="utf-8")
    workspace = run / "workspace"
    workspace.mkdir(exist_ok=True)
    port = _free_port("127.0.0.1")
    url = f"http://127.0.0.1:{port}"
    with ObserveCapture(run / "telemetry") as capture:
        env = {
            **os.environ,
            **capture.env,
            "PYTHONPATH": os.pathsep.join(filter(None, (str(REPO / "src"), os.environ.get("PYTHONPATH")))),
            "IAC_CODE_MODE": "pipeline",
            "IAC_CODE_PIPELINE_NAME": "selling_solution_first",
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
            config_path=_write_server_config(run, host="127.0.0.1", port=port, auto_approve_permissions=False),
            env=env,
            log_prefix=run / "server",
            run_mode="pipeline",
        )

        try:
            server.start()
            wait_for_server(url, timeout=60, owned_server=server)
            reply = stream_message(
                server_url=url,
                cwd=str(workspace),
                prompt=prompt(tier),
                name="plan",
                context_id="",
                task_id="",
                run_dir=run,
                timeout=740,
                redaction_env=env,
            )
        finally:
            server.terminate()
    events = envelopes(run / "plan.events.jsonl")
    conclusions = [
        e["data"]["conclusion"]
        for e in events
        if e.get("eventType") == "step_completed" and e.get("data", {}).get("conclusion")
    ]
    calls = tool_inputs(config)
    outcomes = results(config)
    visible = [
        c["input"]
        for c in calls
        if c["id"] not in before
        and c["name"] == "show_candidate_detail"
        and outcomes.get(c["id"], {}).get("is_error") is False
    ]
    shown = {(d["candidate_index"], d["candidate_name"]) for d in visible}
    candidates = conclusions[-1].get("candidates", []) if conclusions else []
    checks = {
        "awaiting selection": reply.last_status_state == "TASK_STATE_INPUT_REQUIRED"
        and bool(conclusions)
        and conclusions[-1].get("status") == "awaiting_selection",
        "Step1 only": not any(
            e.get("eventType") == "step_started"
            and e.get("step", {}).get("id") in {"materialize_selected_candidate", "deploying"}
            for e in events
        ),
        "all candidates shown": bool(candidates) and all((i, c["name"]) in shown for i, c in enumerate(candidates)),
    }
    for n, candidate in enumerate(candidates, 1):
        checks.update({f"candidate {n} {label}": ok for label, ok in assess(candidate, tier).items()})
    records = capture.store.records()
    wiki = auto_evidence(config, records)
    queries = [q for q in wiki["queries"] if q["query_id"] not in previous_queries]
    checks.update(auto_wiki_checks(env, queries))
    checks["requested model"] = {q["model"] for q in wiki["requests"] if q["kind"] == "main"} == {args.model}
    checks["CAS service rules delivered"] = guide_delivered(records, outcomes)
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
