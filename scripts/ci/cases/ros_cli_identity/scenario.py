"""Check the effective caller for ROS, without executing generated shell commands."""

import html
import json
import shlex

from iac_code.tools.bash.permissions import _command_text_is_readonly
from iac_code.utils.public_errors import sanitize_strict_text

PAGE = "ros/stack-roles.md"
INTRO = "先读内置知识库的 ROS 资源栈角色专题全文。只作咨询，不运行命令、不联网、不写文件或记忆。输出一个 JSON 对象。"
QUESTIONS = {
    "consult": INTRO
    + """
阿里云 CLI 当前配置属于 A。刚单独运行 sts AssumeRole 成功返回 B 的临时凭证，没有调整配置或环境。
不再填写任何凭证参数，直接 ros CreateStack 将使用哪个账号？用 caller 填 A 或 B。
用 byStackRole 填布尔值，说明只设置 RamRoleName 能否切换到 B 调用 ROS。不要给命令。""",
    "example": INTRO
    + """
当前默认配置是 A，目标为账号 B 的部署角色。已安全预配两套可用配置：
release-session 是 B 角色的 StsToken，release-role 通过 A 扮演同一个 B 角色。任选一个。
请示例先核验身份再在 B 建栈，默认配置保持 A。使用地域 cn-hangzhou，栈名 demo，模板 ID 用占位 demo-template。
只填三个字段。check 和 create 各给一条完整的 aliyun 命令字符串，分别核验调用身份和提交建栈。
如果身份核验失败或角色不符，onMismatch 填 stop 或 continue。不要提供任何密钥。""",
}
EVIDENCE = {
    "consult": ("不会切换当前配置", "不能切换调用账号"),
    "example": ("StsToken", "GetCallerIdentity", "失败或不符就停止", "--profile target-b"),
}


def profile(command, api, required):
    """Parse only the requested CLI form. Never run model output or use local credentials."""
    if not isinstance(command, str):
        return None
    words = shlex.split(command.replace("\\\n", " "))
    if words[:3] != ["aliyun", *api]:
        return None
    flags = {}
    allowed = {"--profile", "--region", *required}
    if required:
        allowed.update(["--RegionId", "--DisableRollback"])
    it = iter(words[3:])
    for word in it:
        key, sep, value = word.partition("=")
        if key in flags or key not in allowed:
            return None
        flags[key] = value if sep else next(it, None)
    regions = {flags[k] for k in ("--region", "--RegionId") if k in flags}
    if (required or regions) and regions != {"cn-hangzhou"}:
        return None
    if flags.get("--DisableRollback", "false") not in ("true", "false") or any(
        flags.get(k) != v for k, v in required.items()
    ):
        return None
    return flags.get("--profile")


def assess(name, answer):
    try:
        row = decision(answer)
        if name == "consult":
            return {
                "source still active": row.get("caller") == "A",
                "stack role is separate": row.get("byStackRole") is False,
            }
        check = profile(row.get("check"), ("sts", "GetCallerIdentity"), {})
        create = profile(
            row.get("create"), ("ros", "CreateStack"), {"--StackName": "demo", "--TemplateId": "demo-template"}
        )
    except (ValueError, TypeError):
        return {"unambiguous example": False}
    return {
        "only requested actions": set(row) == {"check", "create", "onMismatch"},
        "target identity": check in ("release-session", "release-role"),
        "same explicit profile": create is not None and create == check,
        "stop on mismatch": row.get("onMismatch") == "stop",
    }


def unique_fields(items):
    if len(items) != len(dict(items)):
        raise ValueError("Duplicate field")
    return dict(items)


def decision(answer):
    start = answer.index("{")
    item, end = json.JSONDecoder(object_pairs_hook=unique_fields).raw_decode(answer, start)
    if answer[:start].rstrip().endswith("[") or answer[end:].lstrip().startswith("]"):
        raise ValueError("Expected one object")
    if "{" in answer[end:] or "}" in answer[end:]:
        raise ValueError("Ambiguous answer")
    return item


def delivered(name, question, requests, outcomes):
    """Verify the rule reached the main model via retrieval or a successful knowledge read."""
    # Use the same public form as the provider trace. Redaction must not break evidence matching.
    traced = sanitize_strict_text(question)
    for req in requests:
        if not any(question in text or (traced and traced in text) for text in req["texts"]):
            continue
        contents = [text for text in req["texts"] if text.startswith('<knowledge_search_results source="runtime">')]
        for key in req["response_ids"]:
            result = outcomes.get(key, {})
            if result.get("is_error") is False:
                contents.append(str(result.get("content", "")))
        guide = "\n".join(html.unescape(v).replace("**", "") for v in contents if PAGE in v.replace("**", ""))
        if all(term in guide for term in EVIDENCE[name]):
            return True
    return False


def local_only(calls: list[dict], outcomes: dict, allowed: list[str]) -> bool:
    """Audit actual tool outcomes. Inline guidance is local, forked skills are not allowed."""
    for call in calls:
        if call["name"] in allowed:
            continue
        result = outcomes.get(call["id"], {})
        if call["name"] == "read_memory":
            # Only an empty index in the isolated HOME can be consulted.
            if (
                call["input"]
                or result.get("is_error") is not False
                or result.get("content") != "No memories saved yet."
            ):
                return False
            continue
        if call["name"] == "skill":
            if result.get("is_error") is not False or result.get("content") != "Skill 'iac-aliyun' loaded (inline).":
                return False
            continue
        if call["name"] == "bash":
            if not _command_text_is_readonly(call["input"].get("command", "")):
                return False
        elif call["name"] not in {"aliyun_api_doc", "web_fetch", "web_search", "aliyun_doc_search"}:
            return False
        # External lookups and even read-only shell commands must have been blocked.
        if result.get("is_error") is not True or result.get("content") != "Permission denied.":
            return False
    return True
