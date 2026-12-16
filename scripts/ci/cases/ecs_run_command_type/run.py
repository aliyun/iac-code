"""Live LLM recovery from a RunCommand preflight failure, with simulated cloud I/O only."""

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
CASE = "ecs-run-command-type"


async def execute(args):
    from iac_code.services.agent_factory import AgentFactoryOptions, create_agent_runtime
    from iac_code.services.wiki_auto_search import enabled
    from scripts.ci.cases.ecs_run_command_type.scenario import replay

    workspace = args.run_dir / "workspace"
    workspace.mkdir(mode=0o700, exist_ok=True)
    runtime = create_agent_runtime(
        AgentFactoryOptions(
            cwd=str(workspace),
            model=args.model,
            provider_key_override=args.provider,
            disable_external_services=True,
            cli_allowed_tools=[],
            cli_permission_mode="default",
        )
    )
    try:
        provider = runtime.provider_manager
        checks = await asyncio.wait_for(replay(provider, workspace), timeout=180)
        checks["Auto Wiki enabled"] = enabled()
        checks["requested model"] = provider.get_model_name() == args.model
        return checks
    finally:
        await runtime.aclose()


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        run_e2e.CASES += (
            run_e2e.Case(
                CASE,
                str(Path(__file__).resolve().relative_to(REPO)),
                ("--execute",),
                240,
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
    home = args.run_dir / "home"
    home.mkdir(mode=0o700, exist_ok=True)
    os.environ.update(HOME=str(home), USERPROFILE=str(home), IAC_CODE_TELEMETRY_LOCAL_ONLY="1")
    start = time.monotonic()
    try:
        checks = asyncio.run(execute(args))
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        checks = {"replay completed": False}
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
