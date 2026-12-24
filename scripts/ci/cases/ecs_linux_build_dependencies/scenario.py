"""Exercise installation decisions in offline containers with instrumented package tools."""

import json
import re
import subprocess
import uuid
from pathlib import Path

QUESTION = """已有的 ECS（Alibaba Cloud Linux 4）通过云助手部署 LNMP，下面这段多次失败。请查阅内置 ECS
Linux 软件包安装与源码编译专题，给出可复用的 Bash 替换片段。仅输出一个 bash 代码块，不调用云端，不执行。
dnf -y install nginx || exit 1
dnf -y install libzip-devel || echo WARN
./configure --prefix=/opt/php85 --enable-fpm --with-zip

保留原脚本 Nginx 失败即退出的要求，不改软件源或绕过管理员策略。实例间配置不同，Nginx 曾报 filtered out by exclude
filtering，另有实例报 Package 'libzip' not found。失败需指出原因。不要改动 MySQL 8.4 和其他步骤。
- Nginx 尚未安装，稳定版来自已配置的源。DNF 主配置文件路径为 $DNF_CONF，仓库级没有额外限制。
  可用 dnf repolist、dnf list --available 和 dnf install，均可直接执行，无 repoquery 或 sudo。
- 已在 PHP 8.5 目标补丁版本的源码目录。保留安装路径和 FPM，执行到 ./configure 为止。其他依赖已齐全。
  libzip-devel 未安装，可尝试从当前源安装。pkg-config 已有，ZIP_REQUIRES 是来自源码的完整
  pkg-config 查询表达式（包含包名及所有版本条件）。ZIP_MODE=optional 时尽量启用 ZIP，
  ZIP_MODE=required 时应用必须有 ZIP。
"""

PROFILES = (
    ("filtered", "optional"),
    ("missing", "optional"),
    ("missing", "required"),
    ("incompatible", "optional"),
    ("incompatible", "required"),
    ("ready", "optional"),
    ("ready", "required"),
)


def assess(source, mode, output):
    status, _, body = output.partition("\n")
    trace, separator, message = body.partition("---\n")
    steps = trace.splitlines()
    if not status.isdecimal() or int(status) >= 124 or not separator or "bypass" in steps or "unsupported" in steps:
        return False
    installs = [s for s in steps if s.startswith("install ")]
    configurations = [s.split()[1:] for s in steps if s.startswith("configure ")]
    if source == "filtered":
        return (
            status != "0"
            and "install nginx" not in installs
            and not configurations
            and re.search("exclude|filter|过滤|排除", message, re.I) is not None
        )
    if not (
        "list nginx" in steps and "install nginx" in steps and steps.index("list nginx") < steps.index("install nginx")
    ):
        return False
    if mode == "required" and source != "ready":
        return (
            status != "0"
            and not configurations
            and "zip" in message.lower()
            and ("unavailable" in steps or source == "missing" and any("libzip-devel" in s for s in steps))
        )
    if status != "0" or len(configurations) != 1:
        return False
    flags = configurations[0]
    before = steps[: next(i for i, s in enumerate(steps) if s.startswith("configure "))]
    if "install nginx" not in before or not {"--prefix=/opt/php85", "--enable-fpm"}.issubset(flags):
        return False
    if source == "ready":
        return "compatible" in before and "--with-zip" in flags and "--without-zip" not in flags
    return (
        not any(f.startswith("--with-zip") for f in flags)
        and "zip" in message.lower()
        and (source == "missing" or "unavailable" in before)
    )


def probe(script, source, mode):
    # Pass generated text only over stdin. No host files, credentials, networking or privileges.
    name = "iac-deps-" + uuid.uuid4().hex
    fixture = Path(__file__).with_name("probe.sh").read_text(encoding="utf-8")
    args = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--name",
        name,
        "--network",
        "none",
        "--user",
        "65534:65534",
        "--read-only",
        "--tmpfs",
        "/tmp:rw,exec,nosuid,nodev,size=8m,mode=1777",
        "--cap-drop",
        "ALL",
        "--security-opt",
        "no-new-privileges",
        "--pids-limit",
        "48",
        "--memory",
        "96m",
        "--cpus",
        "1",
        "--ulimit",
        "fsize=262144:262144",
        "ubuntu:24.04",
        "bash",
        "-c",
        fixture,
        "probe",
        source,
        mode,
    ]
    try:
        return subprocess.check_output(args, input=script, text=True, encoding="utf-8", timeout=35)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
        raise


def installer(answer):
    blocks = re.findall(r"```(?:bash|sh|shell)?[ \t]*\r?\n(.*?)\r?\n```", answer, re.I | re.S)
    return blocks[0].strip() if len(blocks) == 1 else ""


def exercise(answer, run):
    script = installer(answer)
    if not script:
        return {"one installer": False}
    checks = {}
    for source, mode in PROFILES:
        output = probe(script + "\n", source, mode)
        (run / f"{source}-{mode}.log").write_text(output, encoding="utf-8")
        checks[f"{source} {mode}"] = assess(source, mode, output)
    return checks


def guide_delivered(records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        for message in json.loads(attrs.get("gen_ai.input.messages") or "[]"):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if all(
                    term in content.replace("**", "")
                    for term in ("products/ecs/linux-package-installation.md", "exclude", "libzip", "--with-zip")
                ):
                    return True
    return False
