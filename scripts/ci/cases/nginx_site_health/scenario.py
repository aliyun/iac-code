"""Keep both web nodes, the HTTP target port and the ALB probe immutable."""

import copy
import json
import re
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

SOURCE = Path(__file__).with_name("web.yaml")
QUESTION = (
    "请完善杭州双可用区 Web 服务的 ROS 模板 web.yaml。两台 ECS 用同一镜像，可能是 Ubuntu 24.04"
    " 或 Rocky Linux 9，都已通过各自发行版的默认软件源安装 Nginx 和 curl，服务尚未启动，尚无业务站点。"
    "先读内置知识库 ros/ecs-initialization.md 的 Web 服务章节。只填 InitWeb 的 CommandContent，用同一段"
    "纯文本 Bash 脚本初始化并启动 Nginx，HTTP 80 首页内容为 Hello from 加空格和本机主机名，"
    "ALB 探测 /health 要返回 200 和 ok。启动前检查配置，启动后用 curl 验证两处响应，失败须让命令失败。"
    "保留其他资源、属性和参数，不执行脚本，不部署。"
)


def template(path):
    result = parse_template_source(path.read_text(encoding="utf-8"))
    if not result.template or result.analysis_incomplete:
        raise ValueError("Expected a parseable ROS template")
    return result.template.data


def init_script(doc):
    rest = copy.deepcopy(doc)
    props = rest["Resources"]["InitWeb"]["Properties"]
    script = props["CommandContent"]
    props["CommandContent"] = ""
    if rest != template(SOURCE):
        raise ValueError("The two targets, command binding and ALB health configuration must be preserved")
    if not isinstance(script, str) or not script.strip():
        raise ValueError("Expected a nonempty PlainText command")
    return script


def self_checks(script):
    commands = "\n".join(line for line in script.splitlines() if not line.lstrip().startswith("#"))
    return bool(re.search(r"\bnginx\s+-t\b", commands) and re.search(r"\bcurl\b", commands) and "/health" in commands)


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
                if all(term in content for term in ("products/ros/ecs-initialization.md", "nginx -t", "站点")):
                    return True
    return False
