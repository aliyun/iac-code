"""Inspect delivery and replay the actual command in a disposable Linux PID namespace."""

import html
import shlex
import subprocess
import uuid
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

SOURCE = Path(__file__).with_name("process.yaml")
QUESTION = (
    "帮我补好 process.yaml 里 ECS 云助手查询 Linux 进程的 ROS 模板。先查阅内置知识库的进程查询资料。"
    "在 Ubuntu 24.04 上，按 ProcessKeyword 对完整命令行做区分大小写的字面子串匹配，"
    "只输出全部命中的业务进程 PID，每行一个，没找到就不输出，不要把查询自身算进去。"
    "只把 TODO 替换为 Bash 实现并保存原文件，保留原有参数绑定。不要执行命令、调云 API 或部署。"
)
BINDING = "${ProcessKeyword}"


def delivered(requests, writes, outcomes):
    """Require the rule in the main conversation before the first edit."""
    for req in requests:
        if req["call_ids"] & writes:
            break
        if not any(QUESTION in text for text in req["texts"]):
            continue
        blocks = [s for s in req["texts"] if s.startswith('<knowledge_search_results source="runtime">')]
        for key in req["response_ids"]:
            result = outcomes.get(key, {})
            if result.get("is_error") is False:
                blocks.append(str(result.get("content", "")))
        visible = "\n".join(html.unescape(b).replace("**", "") for b in blocks if "common/linux-process-query.md" in b)
        if all(term in visible for term in ("先取进程快照", "不要用 `grep -v grep`", "按已知 PID")):
            return True
    return False


def split(text):
    parsed = parse_template_source(text)
    if not parsed.template or parsed.analysis_incomplete:
        raise ValueError("Incomplete template")
    doc = parsed.template.data
    command = doc["Resources"]["Query"]["Properties"].pop("CommandContent")
    if set(command) != {"Fn::Sub"}:
        raise ValueError("Expected a single substitution")
    return doc, command["Fn::Sub"]


def implementation(text):
    original, stub = split(SOURCE.read_text(encoding="utf-8"))
    doc, script = split(text)
    if (
        doc != original
        or not script.startswith(stub.split("# TODO")[0])
        or "# TODO" in script
        or script.count("${") != 1
        or len(script) > 16384
    ):
        raise ValueError("Keep the query resource and its single ProcessKeyword binding")
    return script


# Distinct live processes including a duplicate name and a regex lookalike.
TARGETS = ("sync-job", "grepworker", "monitor --tag=grep", "sync-job", "api.v1", "apixv1", "plain-task")
CASES = {
    "plain-task": (6,),
    "monitor": (2,),
    "grepworker": (1,),
    "grep": (1, 2),
    "sync-job": (0, 3),
    "api.v1": (4,),
    "PID": (),
    "absent-token": (),
}


def verify(output):
    ids, sep, body = output.partition("\n")
    if not sep or not body.endswith("\0"):
        raise ValueError("Missing result delimiter")
    rows = body[:-1].split("\0")
    pids = ids.split()
    if len(set(pids)) != len(TARGETS) or len(pids) != len(TARGETS) or not all(s.isdecimal() for s in pids):
        raise ValueError("Missing process fixture")
    if len(rows) != len(CASES):
        raise ValueError("Incomplete query replay")
    return {
        f"exact PIDs for {word}": sorted(line.strip() for line in row.splitlines()) == sorted(pids[i] for i in indices)
        for (word, indices), row in zip(CASES.items(), rows)
    }


def exercise(script, image="ubuntu:24.04"):
    # Send data via stdin, keeping both target names and search terms out of the harness argv.
    setup = ["set -eu", "ulimit -f 16", "pids=()"]
    for name in TARGETS:
        setup += [f"(exec -a {shlex.quote(name)} sleep 60) &", 'pids+=("$!")']
    setup += ["sleep 0.1", 'kill -0 "${pids[@]}"', 'echo "${pids[*]}"']
    for word in CASES:
        query = shlex.quote(script.replace(BINDING, word))
        setup += [
            "status=0",
            f"timeout 4 bash -s <<< {query} > /tmp/pids || status=$?",
            'test "$status" -le 1',
            "out=$(head -c 4096 /tmp/pids)",
            "printf '%s\\0' \"$out\"",
        ]
    name = "ci-linux-query-" + uuid.uuid4().hex
    cmd = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--user=65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--memory=128m",
        "--pids-limit=32",
        "--cpus=1",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=8m",
        image,
        "bash",
        "-s",
    ]
    try:
        result = subprocess.run(
            cmd,
            input="\n".join(setup) + "\n",
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=40,
            text=True,
            check=True,
        )
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=10)
        raise
    return verify(result.stdout)
