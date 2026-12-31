"""Local only: replay saved live-case outputs in isolated Docker containers.

Usage: uv run python -m scripts.ci.replay_script_probes RUN_DIR/runs/CASE_NAME [...]
No model calls, cloud credentials or writes to the live case verdict.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def replay_case(run: Path) -> dict[str, bool]:
    name = json.loads((run / "summary.json").read_text(encoding="utf-8"))["scenario"]
    workspace = run / "workspace"
    logs = run / "local-probes"
    logs.mkdir(exist_ok=True, mode=0o700)
    if name == "linux-process-query-a2a":
        from scripts.ci.cases.linux_process_query import scenario as query

        script = query.implementation((workspace / query.SOURCE.name).read_text(encoding="utf-8"))
        return query.exercise(script)
    if name in {"ssf-step2-linux-data-disks", "ssf-step2-dashvector-collection"}:
        if name == "ssf-step2-linux-data-disks":
            from scripts.ci.cases.linux_data_disks import probe, scenario
        else:
            from scripts.ci.cases.dashvector_collection import probe, scenario

        program = scenario.implementation((workspace / scenario.TARGET).read_text(encoding="utf-8"))
        results = scenario.exercise(program)
        return {case: results[case]["passed"] is True for case in probe.CASES}
    if name == "windows-data-disks-a2a":
        from scripts.ci.cases.windows_data_disks.scenario import TARGET, generated, simulate

        ps = generated((workspace / TARGET).read_text(encoding="utf-8"))
        return {case: simulate(case, ps, logs) for case in ("raw", "swapped", "mixed", "conflict")}
    if name == "ecs-linux-build-dependencies-a2a":
        from scripts.ci.cases.ecs_linux_build_dependencies.scenario import exercise

        return exercise((run / "install.answer.md").read_text(encoding="utf-8"), logs)
    if name == "ros-oneshot-progress-a2a":
        from scripts.ci.cases.ros_oneshot_progress.scenario import SOURCE, assess

        return assess(workspace / SOURCE.name, logs)
    if name == "ecs-ubuntu-private-apt-a2a":
        from scripts.ci.cases.ecs_ubuntu_private_apt import scenario as apt
        from scripts.ci.cases.ecs_ubuntu_private_apt.probe import replay

        script = apt.init_script(apt.template(workspace / apt.SOURCE.name))
        checks = {}
        for layout in ("list", "deb822"):
            for source in ("public", "internal"):
                key = f"{layout}-{source}"
                checks[key] = replay(script, layout, source, logs / f"{key}.log")
        checks["install failure propagates"] = replay(script, "deb822", "internal", logs / "failure.log", fail=True)
        control = (workspace / "egress.sh").read_text(encoding="utf-8")
        checks["existing outbound mirror"] = replay(control, "deb822", "egress", logs / "egress.log")
        return checks
    if name == "nginx-site-health-a2a":
        from scripts.ci.cases.nginx_site_health import scenario as nginx
        from scripts.ci.cases.nginx_site_health.probe import IMAGES, image_id, probe

        script = nginx.init_script(nginx.template(workspace / nginx.SOURCE.name))
        checks = {}
        for distro, dockerfile in IMAGES.items():
            with (logs / f"{distro}.log").open("w", encoding="utf-8") as log:
                checks[distro] = probe(image_id(dockerfile, log), script, log)
        return checks
    raise ValueError("No local container probes for this case")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", type=Path, nargs="+")
    failed = False
    for run in parser.parse_args().runs:
        checks = replay_case(run)
        print(run.name, json.dumps(checks), flush=True)
        failed |= not all(checks.values())
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
