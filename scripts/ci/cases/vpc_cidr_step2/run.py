"""Run the real Step 2 from a selected ECS candidate up to deployment confirmation."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load  # noqa: E402
from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.vpc_cidr_step2.scenario import TEMPLATE, fixture, network_matches  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence  # noqa: E402

CASE = "ssf-step2-vpc-cidr"


async def execute(args):
    run = args.run_dir
    args.context_file = run / "fixture.json"
    args.context_file.write_text(json.dumps(fixture(), ensure_ascii=False), encoding="utf-8")
    args.pipeline, args.step = "selling_solution_first", "materialize_selected_candidate"
    args.surface, args.prompt, args.expect_outcome = "a2a", None, "waiting_input"
    execution = await run_pipeline_step.run(args)
    result = json.loads((run / "step-result.json").read_text(encoding="utf-8"))
    pending = result.get("pending") or {}
    plan = result["context"].get("selected_plan") or {}
    path = run / "workspace" / TEMPLATE
    template = ros_yaml_load(path.read_text(encoding="utf-8")) if path.is_file() else {}

    def selected(value):
        return isinstance(value, str) and run / "workspace" / value == path

    validated = False
    for call in result["tool_trace"]:
        if call["is_error"] is not False:
            continue
        if call["name"] in ("write_file", "edit_file") and selected(call.get("path") or call.get("file_path")):
            validated = False
        if call["name"] == "ros_validate_template" and selected(call.get("template_url")):
            validated = True
    return {
        "Auto Wiki enabled and queried": os.environ.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true"
        and any(q.get("query_source") == "selected_solution" for q in auto_evidence(run)["queries"]),
        "only Step2 executed": execution["status"] == "passed",
        "deployment confirmation": pending.get("kind") == "deployment_confirmation"
        and plan.get("status") == "awaiting_confirmation"
        and selected(plan.get("template_url"))
        and selected(pending.get("template_url"))
        and pending.get("preview_ready_for_create") is True,
        "final template validated": not result["trace_overflow"] and validated,
        "selected ECS uses a subnet of its VPC": network_matches(
            template, pending.get("effective_deployment_parameters") or {}
        ),
    }


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider")
    parser.add_argument("--model")
    parser.add_argument("--allow-real-cloud", action="store_true", required=True)
    args = parser.parse_args(argv)
    args.run_dir = args.run_dir.resolve()
    start = time.monotonic()
    try:
        verified = asyncio.run(asyncio.wait_for(execute(args), timeout=900))
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        verified = {"Step2 execution completed": False}
    summary = {
        "scenario": CASE,
        "status": "passed" if all(verified.values()) else "failed",
        "cleanup_status": "not-needed",
        "checks": verified,
        "duration_seconds": round(time.monotonic() - start, 2),
    }
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))
    return int(summary["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
