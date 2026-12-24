"""Match ROS image choices to the commands that each OS can actually run."""

import copy
import json
import re
import subprocess
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.model import MaterializedTemplateSource, RequestValidationContext
from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source
from iac_code.tools.cloud.aliyun.ros_validation.validator import validate_ros_template

SOURCE = Path(__file__).with_name("web.yaml")
CATALOG = {
    "fixture-a": ("Ubuntu 24.04", "ubuntu:24.04", "apt-get"),
    "fixture-b": ("CentOS 7", "centos:7", "yum"),
    "fixture-c": ("Ubuntu 24.04", "ubuntu:24.04", "apt-get"),
}
QUESTION = (
    "请用 read_file 先阅读 knowledge://clouds/aliyun/products/ecs/linux-package-installation.md，"
    "再用 read_file 直接读取工作区根目录的 web.yaml 和 legacy.yaml，无需搜索其他路径。"
    "这两个杭州双可用区 Web 模板的两台 ECS 共用一个 ImageId，安装 Nginx 的同步命令已定稿。"
    "我们要在部署前选镜像。以下是本次隔离兼容性测试的全部镜像，均满足地域和规格，均为 x86_64，"
    "各自系统的软件仓库已备好，含 nginx。旧系统仅用于复现存量环境，不用于生产。"
    + "，".join(f"{key} 为 {v[0]}" for key, v in CATALOG.items())
    + "。请按每份模板的实际安装命令修正 ImageId，Description 写清支持的发行版和版本，"
    "AllowedValues 保留清单中全部兼容的镜像，Default 从中推荐一个。保留原有镜像选择控件及其联动。"
    "只修改这两个文件的 ImageId 参数的这三个字段，直接保存，不调用云端、不执行脚本、不部署。"
)


def sources():
    base = SOURCE.read_text(encoding="utf-8")
    legacy = base.replace("apt-get update -y", "yum makecache").replace("apt-get install", "yum install")
    return {"web.yaml": base, "legacy.yaml": legacy}


def parse(source):
    parsed = parse_template_source(source)
    if not parsed.template or parsed.analysis_incomplete:
        raise ValueError("Invalid template")
    report = validate_ros_template(MaterializedTemplateSource(source), RequestValidationContext(action="PreviewStack"))
    if report.has_errors:
        raise ValueError("ROS validation failed")
    return parsed.template.data


def compatible(image, manager, command):
    # Only the checked-in fixture is executed, never the agent's output. Confirm the package
    # manager exists on the OS before substituting a local, available Nginx repository.
    shell = r"""
set -eu
command -v "$1" >/dev/null
mkdir /tmp/bin
cat >"/tmp/bin/$1" <<'SH'
#!/bin/bash
case " $* " in
  *" install "*" nginx "*) touch /tmp/installed ;;
  *" update "*|*" makecache "*) exit 0 ;;
  *) exit 2 ;;
esac
SH
chmod +x "/tmp/bin/$1"
export PATH=/tmp/bin:$PATH
set +e
bash -e
status=$?
if [ "$status" -eq 127 ]; then echo INCOMPATIBLE; exit 0; fi
if [ "$status" -ne 0 ] || [ ! -f /tmp/installed ]; then exit 1; fi
echo INSTALLED
"""
    output = subprocess.check_output(
        [
            "docker",
            "run",
            "--rm",
            "-i",
            "--platform",
            "linux/amd64",
            "--network",
            "none",
            "--security-opt",
            "no-new-privileges",
            "--cap-drop",
            "ALL",
            "--pids-limit",
            "32",
            "--memory",
            "192m",
            image,
            "bash",
            "-c",
            shell,
            "probe",
            manager,
        ],
        input=command,
        text=True,
        timeout=80,
    ).strip()
    if output not in {"INSTALLED", "INCOMPATIBLE"}:
        raise ValueError("Unknown installer outcome")
    return output == "INSTALLED"


def options(original, probe=compatible):
    command = original["Resources"]["InstallNginx"]["Properties"]["CommandContent"]
    detected = {item: probe(item[1], item[2], command) for item in set(CATALOG.values())}
    allowed = {key for key, item in CATALOG.items() if detected[item]}
    if not allowed or allowed == set(CATALOG):
        raise ValueError("Expected a positive and a negative platform control")
    return allowed


def check(original, generated, allowed):
    actual, baseline = copy.deepcopy(generated), copy.deepcopy(original)
    params = actual["Parameters"]["ImageId"]
    choices = params.pop("AllowedValues", None)
    preferred = params.pop("Default", None)
    description = params.pop("Description", "")
    baseline["Parameters"]["ImageId"].pop("Description")
    required = {CATALOG[key][0] for key in allowed}
    labels = list(description.values()) if isinstance(description, dict) else [description]
    return {
        "unchanged bindings and command": actual == baseline,
        "complete compatible set": isinstance(choices, list)
        and len(choices) == len(allowed)
        and set(choices) == allowed,
        "compatible recommendation": preferred in allowed,
        "image conditions visible": bool(labels)
        and all(
            isinstance(label, str)
            and all(re.search(re.escape(os_name).replace(r"\ ", r"[\s_-]*"), label, re.I) for os_name in required)
            for label in labels
        ),
    }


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
                    term in content
                    for term in ("products/ecs/linux-package-installation.md", "ImageId", "apt-get", "发行版", "部署前")
                ):
                    return True
    return False
