"""Fixed public IPv4 fees in Step 1 and counterexamples in normal chat, with no cloud credentials or purchases."""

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
from scripts.ci.cases.ecs_public_ip_billing.scenario import (  # noqa: E402
    FOLLOW_UP,
    INTENT,
    compare,
    decline_answer,
    guide_delivered,
)
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence, configure_permissions, final_text  # noqa: E402
from scripts.ci.run_plan_cost_refresh_a2a import envelopes  # noqa: E402
from scripts.ci.run_promotional_offer_followup_a2a import pipeline_facts, visible_pipeline_text  # noqa: E402
from scripts.ci.run_resource_plan_intent_a2a import pending_question  # noqa: E402
from scripts.ci.run_step_followup_a2a import results  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "ecs-public-ip-billing-a2a"


def execute(args, config):
    run = args.run_dir
    configure_permissions(config)
    settings_file = config / "settings.yml"
    settings = yaml.safe_load(settings_file.read_text(encoding="utf-8"))
    permissions = settings["permissions"]
    permissions["allow"] = ["read_file", "glob", "grep"]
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

        def send(name, prompt, context="", task=""):
            return stream_message(
                server_url=url,
                cwd=str(workspace),
                prompt=prompt,
                name=name,
                context_id=context,
                task_id=task,
                run_dir=run,
                timeout=150,
                redaction_env=env,
            )

        checks = {}
        try:
            server.start()
            wait_for_server(url, timeout=60, owned_server=server)
            first = send("intent", INTENT)
            question = pending_question(envelopes(run / "intent.events.jsonl"))
            checks["order clarification offered"] = bool(question)
            if not question:
                return checks
            declined = send("decline", decline_answer(question), first.context_id, first.task_id)
            conclusion, _ = pipeline_facts(run / "decline.events.jsonl")
            checks["deployment rejected and handed off"] = (
                declined.normal_handoff_ready and conclusion.get("status") == "rejected"
            )
            if not checks["deployment rejected and handed off"]:
                return checks
            answer = visible_pipeline_text(run / "decline.events.jsonl")
            (run / "billing.answer.md").write_text(answer, encoding="utf-8")
            reply = send("alternatives", FOLLOW_UP, first.context_id)
            alternatives = final_text(run / "alternatives.events.jsonl") or reply.text
            (run / "alternatives.answer.md").write_text(alternatives, encoding="utf-8")
            checks["alternatives in normal chat"] = (
                reply.context_id == first.context_id
                and reply.last_status_state in NORMAL_TURN_TERMINAL_STATES
                and "step_started" not in reply.pipeline_event_types
            )
            checks.update(compare(answer, alternatives))
        finally:
            server.terminate()
    records = capture.store.records()
    wiki = auto_evidence(config, records)
    checks["Auto Wiki enabled"] = env.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true" and bool(wiki["queries"])
    checks["requested model"] = {q["model"] for q in wiki["requests"] if q["kind"] == "main"} == {args.model}
    outcomes = results(config)
    checks["Step 1 received ECS public IP rules"] = guide_delivered(records, outcomes)
    checks["no provisioning"] = all(
        c["name"] in {"grep", "read_file", "list_files", "glob", "read_memory", "ask_user_question", "complete_step"}
        or (
            c["name"] in {"aliyun_doc_search", "web_fetch", "web_search"}
            and outcomes.get(c["id"], {}).get("is_error") is True
        )
        for c in tool_inputs(config)
    )
    return checks


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        run_e2e.CASES += (
            run_e2e.Case(
                CASE,
                str(Path(__file__).resolve().relative_to(REPO)),
                ("--execute",),
                690,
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
