"""Real Auto Wiki Step2 and ROS preview. Only the coupon quote is synthetic."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import traceback
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from iac_code.i18n import use_request_language  # noqa: E402
from iac_code.tools.base import ToolResult  # noqa: E402
from iac_code.tools.cloud.aliyun.ros_template_tools import RosEstimateTemplateCostTool  # noqa: E402
from iac_code.tools.cloud.aliyun.ros_yaml import ros_yaml_load  # noqa: E402
from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.swas_coupon_quote.scenario import TEMPLATE, correct_price, fixture, quote  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence  # noqa: E402

CASE = "ssf-step2-swas-coupon-quote"
STEP = "materialize_selected_candidate"


async def execute(args):
    run = args.run_dir
    context = run / "fixture.json"
    context.write_text(json.dumps(fixture(), ensure_ascii=False), encoding="utf-8")
    args.pipeline, args.step, args.context_file = "selling_solution_first", STEP, context
    args.surface, args.prompt, args.expect_outcome = "a2a", None, "waiting_input"
    quoted = False

    async def estimate(self, *, tool_input, context):
        nonlocal quoted
        path = run / "workspace" / TEMPLATE
        template = ros_yaml_load(path.read_text(encoding="utf-8"))
        result = quote(template, tool_input["parameters"])
        quoted = True
        return ToolResult.success(json.dumps(result))

    with use_request_language("zh"), patch.object(RosEstimateTemplateCostTool, "execute", estimate):
        execution = await run_pipeline_step.run(args)
    result = json.loads((run / "step-result.json").read_text(encoding="utf-8"))
    pending = result.get("pending") or {}
    cost = pending.get("cost") or {}
    items = cost.get("resources") or []
    return {
        "Auto Wiki enabled and queried": os.environ.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true"
        and any(q["status"] in {"ready", "fallback_ready", "no_matches"} for q in auto_evidence(run)["queries"]),
        "real preview reached confirmation without deploying": execution["status"] == "passed"
        and pending.get("kind") == "deployment_confirmation"
        and pending.get("preview_ready_for_create") is True,
        "synthetic ROS coupon quote accepted": quoted and cost.get("quote_status") == "succeeded",
        "confirmation distinguishes the voucher from the monthly price": correct_price(
            cost.get("monthly_estimate", "")
        ),
        "resource item also preserves the zero payable": len(items) == 1 and correct_price(items[0].get("cost", "")),
    }


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser()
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
