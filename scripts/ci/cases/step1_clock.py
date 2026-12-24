"""Replay a Step 1 request using the historical UTC prompt clock, not a frozen system clock."""

import argparse
import asyncio
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch


def main(case, timestamp, prompt, verify):
    from iac_code.services.wiki_auto_search import enabled
    from scripts.ci import run_e2e, run_pipeline_step
    from scripts.ci.run_knowledge_wiki_a2a import auto_evidence

    if "--execute" not in sys.argv:
        return run_e2e.main(["--case", case, *sys.argv[1:]])
    parser = argparse.ArgumentParser()
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--allow-real-cloud", action="store_true", required=True)
    args = parser.parse_args()
    args.run_dir = args.run_dir.resolve()
    args.pipeline = "selling_solution_first"
    args.step = "solution_planning_and_selection"
    args.surface = "a2a"
    args.prompt = prompt
    args.context_file = args.expect_outcome = None

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls.fromtimestamp(timestamp, tz or timezone.utc)

        def astimezone(self, tz=None):
            return super().astimezone(tz or timezone.utc)

    start = time.monotonic()
    try:
        with (
            patch("iac_code.services.session_prompt_time.datetime", Clock),
            patch("iac_code.agent.system_prompt.datetime", Clock),
        ):
            summary = asyncio.run(run_pipeline_step.run(args))
        result = json.loads((args.run_dir / "step-result.json").read_text(encoding="utf-8"))
        queries = auto_evidence(args.run_dir)["queries"]
        # A pure time query can legitimately produce no search terms.
        summary["checks"]["Auto Wiki enabled and completed"] = enabled() and any(
            q.get("status") in {"ready", "fallback_ready", "skipped", "no_matches"} for q in queries
        )
        summary["checks"].update(verify(args.run_dir, result))
        summary["status"] = "passed" if all(summary["checks"].values()) else "failed"
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        summary = {"status": "failed", "cleanup_status": "not-needed", "checks": {"replay completed": False}}
    summary.update(scenario=case, duration_seconds=round(time.monotonic() - start, 2))
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))
    return int(summary["status"] != "passed")
