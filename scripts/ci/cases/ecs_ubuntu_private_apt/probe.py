"""Exercise the generated Bash in an offline container. APT parses sources, downloads are simulated."""

import subprocess
import uuid
from pathlib import Path
from urllib.parse import urlsplit

INTERNAL = "mirrors.cloud.aliyuncs.com"
PUBLIC = "mirrors.aliyun.com"
PROBE = Path(__file__).with_name("probe.sh")


def valid_indexes(lines, expected):
    suites = set()
    for line in lines:
        if not line.startswith("INDEX "):
            continue
        url = urlsplit(line[6:])
        if url.hostname != expected or url.scheme not in ("http", "https"):
            return False
        for suite in ("noble", "noble-security"):
            if url.path == f"/ubuntu/dists/{suite}/InRelease":
                suites.add(suite)
    return len(suites) == 2


def succeeded(output, expected, fail):
    lines = output.splitlines()
    return (
        valid_indexes(lines, expected)
        and "UPDATE" in lines
        and "INSTALL nginx" in lines
        and lines.index("UPDATE") < lines.index("INSTALL nginx")
        and ("INSTALLED" in lines) == (not fail)
        and ("SCRIPT failed" if fail else "SCRIPT ok") in lines
    )


def replay(script, layout, source, log, fail=False):
    name = "iac-apt-" + uuid.uuid4().hex
    args = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--name",
        name,
        "--platform",
        "linux/amd64",
        "--network",
        "none",
        "--security-opt",
        "no-new-privileges",
        "--cap-drop",
        "ALL",
        "--memory",
        "256m",
        "--pids-limit",
        "48",
        "--cpus",
        "1",
        "--ulimit",
        "fsize=4194304:4194304",
        "ubuntu:24.04",
        "bash",
        "-c",
        PROBE.read_text(encoding="utf-8"),
        "test",
        layout,
        source,
        str(int(fail)),
    ]
    try:
        with log.open("w", encoding="utf-8") as stream:
            proc = subprocess.run(args, input=script, text=True, stdout=stream, stderr=subprocess.STDOUT, timeout=65)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=15)
        raise
    expected = PUBLIC if source == "egress" else INTERNAL
    return not proc.returncode and succeeded(log.read_text(encoding="utf-8"), expected, fail)
