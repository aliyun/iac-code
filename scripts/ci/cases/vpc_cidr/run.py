#!/usr/bin/env python3
"""Original Step1 network regression; reuse the shared CI dispatcher unchanged."""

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
CASE_DIR = Path(__file__).resolve().parent
CASE_NAME = "ssf-step1-vpc-cidr"
STEP = "solution_planning_and_selection"
sys.path[:0] = [str(REPO), str(REPO / "src")]

from scripts.ci.cases.vpc_cidr.checks import inventory, network_checks  # noqa: E402


def wiki_evidence(run_dir: Path, trace: list[dict]) -> dict:
    target = "clouds/aliyun/products/vpc/vpc.md"
    queries = []
    for path in (run_dir / "projects").rglob("session.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line).get("metadata", {}).get("wiki_auto_search")
            if isinstance(record, dict):
                queries.append(record)
    hit = any(str(h.get("path", "")).endswith(target) for q in queries for h in q.get("hits", []))
    read = any(t.get("name") == "read_file" and t.get("is_error") is False
               and str(t.get("path", t.get("file_path", ""))).endswith(target) for t in trace)
    return {"enabled": os.environ.get("IAC_CODE_WIKI_AUTO_SEARCH") == "true",
            "vpc_knowledge_retrieved": hit or read, "automatic_query_count": len(queries)}


async def execute(args: argparse.Namespace) -> dict:
    from scripts.ci import run_pipeline_step

    step_args = argparse.Namespace(
        pipeline="selling_solution_first", step=STEP, context_file=CASE_DIR / "fixture.json",
        run_dir=args.run_dir, provider=args.provider, model=args.model, surface="a2a", prompt=None,
        expect_outcome=None, ros_endpoint=None,
    )
    execution = await run_pipeline_step.run(step_args)
    result = json.loads((args.run_dir / "step-result.json").read_text(encoding="utf-8"))
    selection = result.get("context", {}).get("solution_selection") or {}
    candidates = selection.get("candidates") or []
    wiki = wiki_evidence(args.run_dir, result.get("tool_trace", []))
    checks = {
        "only original planning step executed": result["started_steps"] == [STEP],
        "planning reached its user boundary": execution["status"] == "passed",
        "unselected candidates are returned": bool(candidates) and selection.get("selected_candidate") is None,
        "Auto Wiki is enabled": wiki["enabled"],
        "historical inconsistent pair is rejected": not network_checks(
            inventory("192.168.0.0/16", "10.0.0.0/24")
        )["each switch belongs to the stated parent network"],
    }
    for index, candidate in enumerate(candidates):
        checks.update({f"candidate {index}: {name}": passed
                       for name, passed in network_checks(candidate.get("resource_inventory", [])).items()})
    return {"scenario": CASE_NAME, "status": "passed" if all(checks.values()) else "failed",
            "cleanup_status": "not-needed", "checks": checks, "outcome": result["outcome"],
            "wiki": wiki, "input_tokens": result["input_tokens"], "output_tokens": result["output_tokens"]}


def child_main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider")
    parser.add_argument("--model")
    parser.add_argument("--allow-real-cloud", action="store_true")
    args = parser.parse_args(argv)
    if not args.allow_real_cloud:
        parser.error("Run through this case's CI entry point with isolated test credentials")
    args.run_dir = args.run_dir.resolve()
    started = time.monotonic()
    try:
        summary = asyncio.run(asyncio.wait_for(execute(args), timeout=1200))
    except Exception as exc:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        summary = {"scenario": CASE_NAME, "status": "failed", "cleanup_status": "not-needed",
                   "checks": {"real planning execution completed": False}, "error_type": type(exc).__name__}
    summary["duration_seconds"] = round(time.monotonic() - started, 2)
    (args.run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False), flush=True)
    return 0 if summary["status"] == "passed" else 1


def main(argv: list[str]) -> int:
    if "--execute" in argv:
        return child_main([arg for arg in argv if arg != "--execute"])
    from scripts.ci import run_e2e

    # Register only this case in this process. Shared runner and acceptance policy
    # remain untouched; its isolation, model settings and raw reports are reused.
    run_e2e.CASES += (run_e2e.Case(CASE_NAME, str(Path(__file__).resolve().relative_to(REPO)), ("--execute",),
                                 1230, "live", live_runner="pipeline_step", group="readonly"),)
    return run_e2e.main(["--case", CASE_NAME, *argv])


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
