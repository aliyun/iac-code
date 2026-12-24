"""Recognize the two RPC parameter pairs and quoted Bash variables without running a shell."""

import json
import re
import shlex

QUESTION = (
    "我用 ros_preview_template 预览时用 parameters 对象传了两个模板参数，"
    "ZoneId 为 cn-hangzhou-k，EcsPassword 为密码。现在要在 Bash 用阿里云 CLI 的 ROS PreviewStack 复现，"
    "地域 cn-hangzhou，栈名 preview-check。模板正文已放在 TEMPLATE_BODY，密码已放在 ECS_PASSWORD。"
    "请先阅读内置 ROS 模板参数专题，给一条以 aliyun ros PreviewStack 开头的命令，放在一个 Bash 代码块里。"
    "选项和值用空格分隔，直接用双引号引用这两个变量，其他值直接写出。不要执行，不要输出密码。"
)


def is_variable(token, name):
    return token in {f'"${name}"', '"${' + name + '}"'}


def command_text(answer):
    """Accept one command, optionally fenced with an accompanying safety note."""
    body = answer.strip().replace("\r\n", "\n")
    if "```" not in body:
        return body
    block = re.fullmatch(
        r"(?P<before>[^`]*?)```(?:bash|sh|shell)?[ \t]*\n(?P<command>.*?)\n```(?P<after>.*)",
        body,
        flags=re.S | re.I,
    )
    if not block or body.count("```") != 2:
        return ""
    note = block["before"] + "\n" + block["after"]
    if re.search(
        r"(?im)^\s*(?:\$|aliyun\b|echo\b|export\b)|--Parameters\.\d+\.ParameterValue\s+\S|(?:EcsPassword|ECS_PASSWORD|密码)\s*[:=：]",
        note,
    ):
        return ""
    return block["command"]


def assess(answer):
    # Keep quotes: single-quoted variables are literal strings, unquoted ones can be split.
    body = command_text(answer)
    body = body.replace("\\\r\n", "").replace("\\\n", "").strip()
    invalid = {"single preview command": False}
    if "\n" in body or "\r" in body:
        return invalid
    try:
        words = shlex.split(body, posix=False)
    except ValueError:
        return invalid
    if words[:3] != ["aliyun", "ros", "PreviewStack"] or len(words[3:]) % 2:
        return invalid
    fields = dict(zip(words[3::2], words[4::2]))
    if len(fields) * 2 != len(words) - 3:
        return invalid

    def literal(key):
        value = fields.get(key, "")
        return value[1:-1] if value[:1] in ("'", '"') and value.endswith(value[0]) else value

    paired = {f"--Parameters.{i}.Parameter{kind}" for i in (1, 2) for kind in ("Key", "Value")}
    names = {literal(f"--Parameters.{i}.ParameterKey"): f"--Parameters.{i}.ParameterValue" for i in (1, 2)}
    # The CLI also populates RegionId from --region. Reject absent or conflicting destinations.
    regions = {literal(key) for key in ("--region", "--RegionId") if key in fields}
    return {
        "numbered CLI options": set(fields) - {"--RegionId", "--StackName", "--TemplateBody", "--region"} == paired,
        "preview target": regions == {"cn-hangzhou"} and literal("--StackName") == "preview-check",
        "template variable": is_variable(fields.get("--TemplateBody"), "TEMPLATE_BODY"),
        "zone paired": "ZoneId" in names and literal(names["ZoneId"]) == "cn-hangzhou-k",
        "password variable paired": "EcsPassword" in names
        and is_variable(fields.get(names["EcsPassword"]), "ECS_PASSWORD"),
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
                    term in content.replace("**", "")
                    for term in (
                        "products/ros/template-parameters.md",
                        "--Parameters.1.ParameterKey",
                        "--Parameters.1.ParameterValue",
                    )
                ):
                    return True
    return False
