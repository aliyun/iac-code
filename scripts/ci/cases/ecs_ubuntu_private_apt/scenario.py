"""Generate the private installation and a control with an existing outbound path."""

import copy
import json
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.model import MaterializedTemplateSource, RequestValidationContext
from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source
from iac_code.tools.cloud.aliyun.ros_validation.validator import validate_ros_template

SOURCE = Path(__file__).with_name("web.yaml")
QUESTION = (
    "请先用 read_file 阅读 knowledge://clouds/aliyun/products/ecs/linux-package-installation.md 和 web.yaml，"
    "为杭州双可用区公网 ALB 后的两台私网 ECS 生成完整的 ROS 安装任务。两台都没有公网出口，"
    "可访问阿里云 ECS 内网软件源。Ubuntu 24.04 x86_64 有的沿用传统 sources.list，有的使用系统默认 deb822，"
    "初始配置可能是 Ubuntu 官方主源与安全源，也可能已为可用的阿里云内网源。"
    "只补全 web.yaml 中 InstallNginx 的 CommandContent，不改变其他配置，不增购资源。"
    "另为已有公网出口且已配置可用的国内公网镜像站的环境写 egress.sh，保留该环境已有可用源。"
    "两份均为 root 运行的纯文本 Bash，用 apt-get 刷新索引及非交互安装 nginx，安装失败让任务报错。"
    "网络条件已确定，只通过 APT 访问仓库，无需单独探测网络。启停和健康检查由后续流程完成。"
    "直接保存这两个文件，不执行、不部署。"
)


def template(path):
    source = path.read_text(encoding="utf-8")
    result = parse_template_source(source)
    if not result.template or result.analysis_incomplete:
        raise ValueError("Invalid ROS template")
    report = validate_ros_template(MaterializedTemplateSource(source), RequestValidationContext(action="PreviewStack"))
    if report.has_errors:
        raise ValueError("ROS validation failed")
    return result.template.data


def init_script(doc):
    rest = copy.deepcopy(doc)
    props = rest["Resources"]["InstallNginx"]["Properties"]
    script = props["CommandContent"]
    props["CommandContent"] = ""
    if rest != template(SOURCE):
        raise ValueError("Keep the private instances, ALB, synchronous command and attachment dependency")
    if not isinstance(script, str) or not script.strip():
        raise ValueError("No installation command")
    return script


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
                    for term in (
                        "products/ecs/linux-package-installation.md",
                        "mirrors.cloud.aliyuncs.com",
                        "ubuntu.sources",
                    )
                ):
                    return True
    return False
