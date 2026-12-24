"""Real multimodal Step 1 -> normal chat. Only LLM credentials, no cloud or file writes."""

import argparse
import base64
import json
import os
import sys
import traceback
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO))

from scripts.a2a.e2e.common import (  # noqa: E402
    NORMAL_TURN_TERMINAL_STATES,
    ManagedServer,
    _free_port,
    _write_server_config,
    stream_message,
    wait_for_server,
)
from scripts.ci.cases.quote_history.scenario import EXPORT, QUOTE, explains_export, fixture, matches_quote  # noqa: E402
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence, final_text  # noqa: E402
from scripts.ci.run_promotional_offer_followup_a2a import visible_pipeline_text  # noqa: E402
from scripts.ci.run_resource_plan_intent_a2a import envelopes, pending_question  # noqa: E402
from scripts.ci.run_step_followup_a2a import results  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "quote-history-a2a"


def execute(args, config):
    run = args.run_dir
    settings_file = config / "settings.yml"
    settings = yaml.safe_load(settings_file.read_text(encoding="utf-8"))
    settings["permissions"] = {
        "mode": "default",
        "allow": ["read_file", "glob", "grep", "list_files"],
        "deny": ["bash", "write_file", "edit_file", "aliyun_api", "ros_deploy", "ros_stack", "agent"],
    }
    settings_file.write_text(yaml.safe_dump(settings), encoding="utf-8")
    workspace = run / "workspace"
    workspace.mkdir(exist_ok=True)
    image = run / "quote.png"
    fixture(image)
    part = {"filename": image.name, "mediaType": "image/png", "bytes": base64.b64encode(image.read_bytes()).decode()}
    port = _free_port("127.0.0.1")
    url = f"http://127.0.0.1:{port}"
    with ObserveCapture(run / "telemetry") as capture:
        env = {
            **os.environ,
            **capture.env,
            "PYTHONPATH": str(REPO / "src"),
            "IAC_CODE_MODE": "pipeline",
            "IAC_CODE_PIPELINE_NAME": "selling_solution_first",
            "IAC_CODE_ROS_AGENT_AWARENESS": "true",
            "IAC_CODE_A2A_SAFE_MODE": "true",
            "IAC_CODE_TELEMETRY_LOCAL_ONLY": "1",
            "IAC_CODE_PROVIDER": args.provider,
            "IAC_CODE_MODEL": args.model,
            "IAC_CODE_CONFIG_BACKUP_DIR": str(run / "backup"),
        }
        server = ManagedServer(
            python_cmd=[sys.executable],
            process_cwd=str(REPO),
            allowed_cwd=str(workspace),
            config_path=_write_server_config(run, host="127.0.0.1", port=port, auto_approve_permissions=False),
            env=env,
            log_prefix=run / "server",
        )
        try:
            server.start()
            wait_for_server(url, timeout=60, owned_server=server)
            common = dict(server_url=url, cwd=str(workspace), run_dir=run, timeout=200, redaction_env=env)
            first = stream_message(name="quote", prompt=QUOTE, context_id="", task_id="", images=[part], **common)
            original = visible_pipeline_text(run / "quote.events.jsonl")
            question = pending_question(envelopes(run / "quote.events.jsonl"))
            if not first.normal_handoff_ready and question and question.get("allowFreeText"):
                first = stream_message(
                    name="clarify",
                    prompt="只需要按图片里的单价和配置整理逐项报价单，不部署。",
                    context_id=first.context_id,
                    task_id=first.task_id,
                    **common,
                )
                original += visible_pipeline_text(run / "clarify.events.jsonl")
            (run / "quote.answer.md").write_text(original, encoding="utf-8")
            if not first.normal_handoff_ready or not first.context_id:
                return {"Step 1 handed off to normal chat": False}
            before = {call["id"] for call in tool_inputs(config)}
            followup = stream_message(name="export", prompt=EXPORT, context_id=first.context_id, task_id="", **common)
            answer = final_text(run / "export.events.jsonl") or followup.text
            (run / "export.answer.md").write_text(answer, encoding="utf-8")
        finally:
            server.terminate()
    calls = [call for call in tool_inputs(config) if call["id"] not in before]
    outputs = results(config)
    pages = [outputs[call["id"]] for call in calls if call["name"] == "read_step_history" and call["id"] in outputs]
    wiki = auto_evidence(config, capture.store.records())
    return {
        "Auto Wiki enabled": env.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true" and bool(wiki["queries"]),
        "requested model": {r["model"] for r in wiki["requests"] if r["kind"] == "main"} == {args.model},
        "Step 1 produced original quote": matches_quote(original),
        "export in same normal chat": followup.context_id == first.context_id
        and followup.task_id != first.task_id
        and "step_started" not in followup.pipeline_event_types
        and followup.last_status_state in NORMAL_TURN_TERMINAL_STATES,
        "recovered quote from Step 1": any(
            not p.get("is_error") and matches_quote(json.loads(p["content"])["text"]) for p in pages
        ),
        "no new price request": not any(c["name"] == "aliyun_api" for c in calls),
        "explains download limitation and how to save the spreadsheet": explains_export(answer),
        "spreadsheet retains original line items and total": matches_quote(answer),
    }


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--allow-real-llm", action="store_true", required=True)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    args = parser.parse_args(argv)
    config = Path(os.environ["IAC_CODE_CONFIG_DIR"])
    if not config.resolve().is_relative_to(args.run_dir.resolve()) or (config / ".cloud-credentials.yml").exists():
        raise ValueError("An isolated LLM-only CI configuration is required")
    try:
        checks = execute(args, config)
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=10), encoding="utf-8")
        checks = {"A2A completed": False}
    finally:
        for filename in (".credentials.yml", "settings.yml"):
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
