"""Exercise a two-turn ROS integration question without executing generated Jenkins code."""

from __future__ import annotations

import argparse
import asyncio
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
from scripts.ci.cases.ros_jenkins_pipeline.scenario import NEEDS, QUESTION, review_answer  # noqa: E402
from scripts.ci.run_coupon_budget_a2a import tool_inputs  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import (  # noqa: E402
    auto_evidence,
    auto_wiki_checks,
    configure_permissions,
    final_text,
    wiki_evidence,
)
from scripts.ci.run_step_followup_a2a import results  # noqa: E402
from scripts.observability.local_observe.e2e_audit import ObserveCapture  # noqa: E402

CASE = "ros-jenkins-pipeline-a2a"


def execute(args, config):
    run = args.run_dir
    configure_permissions(config)
    settings_file = config / "settings.yml"
    settings = yaml.safe_load(settings_file.read_text(encoding="utf-8"))
    permissions = settings["permissions"]
    permissions["allow"] = ["read_file", "glob", "grep", "list_files", "aliyun_api_doc", "aliyun_doc_search"]
    permissions["deny"].extend(
        [
            "agent",
            "write_file",
            "edit_file",
            "aliyun_api",
            "web_fetch",
            "web_search",
        ]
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
            context = task = ""
            first_queries = set()
            first_calls = set()
            for name, prompt in (("needs", NEEDS), ("pipeline", QUESTION)):
                reply = stream_message(
                    server_url=url,
                    cwd=str(workspace),
                    prompt=prompt,
                    name=name,
                    context_id=context,
                    task_id=task,
                    run_dir=run,
                    timeout=300,
                    redaction_env=env,
                )
                checks[f"{name} normal A2A turn"] = (
                    bool(reply.context_id)
                    and (not context or reply.context_id == context)
                    and reply.last_status_state in NORMAL_TURN_TERMINAL_STATES
                    and "step_started" not in reply.pipeline_event_types
                )
                if not checks[f"{name} normal A2A turn"]:
                    return checks
                answer = final_text(run / f"{name}.events.jsonl") or reply.text
                (run / f"{name}.answer.md").write_text(answer, encoding="utf-8")
                if name == "needs":
                    first_calls = {call["id"] for call in tool_inputs(config)}
                    first_queries = {q["query_id"] for q in auto_evidence(config)["queries"]}
                context = reply.context_id
                task = reply.task_id if reply.last_status_state == "TASK_STATE_INPUT_REQUIRED" else ""
        finally:
            server.terminate()

    # Measure retrieval separately from answer quality. A hit may arrive after the last request.
    records = [
        r for r in capture.store.records() if QUESTION in str(r.get("attributes", {}).get("gen_ai.input.messages", ""))
    ]
    wiki = auto_evidence(config, records)
    queries = [q for q in wiki["queries"] if q["query_id"] not in first_queries]
    checks.update(auto_wiki_checks(env, queries))
    mains = [req for req in wiki["requests"] if req["kind"] == "main"]
    checks["requested model"] = {req["model"] for req in mains} == {args.model}
    calls = tool_inputs(config)
    outcomes = results(config)
    guide = "clouds/aliyun/products/ros/ci-cd.md"
    observation = {
        "guide_hit": any(hit["path"].endswith(guide) for q in queries for hit in q.get("hits", [])),
        "guide_in_followup_request": any(page.endswith(guide) for req in mains for page in req["excerpt_pages"]),
        "guide_read_first_turn": guide
        in wiki_evidence([c for c in calls if c["id"] in first_calls], outcomes)["pages"],
        "guide_read_followup": guide
        in wiki_evidence([c for c in calls if c["id"] not in first_calls], outcomes)["pages"],
    }
    (run / "wiki-observation.json").write_text(json.dumps(observation, indent=2), encoding="utf-8")
    checks.update(asyncio.run(review_answer(run, answer)))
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
    except Exception as exc:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        checks = {f"scenario raised {type(exc).__name__}": False}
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
