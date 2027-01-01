"""Replay named-policy decisions against a local stack group request, without cloud writes."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly
from iac_code.tools.cloud.aliyun.hooks.ros_parameters import normalize_ros_parameters

PAGE = "ram/create-ram-role.md"
GUIDE = (
    "请使用自动召回或内置知识检索查阅 RAM 角色授权专题，不运行 Shell，"
    "只按题中给出的查询结果判断，不调用云服务或外部工具。只输出一个 JSON 对象。"
)
SHAPE = (
    "请修正角色模板和栈组提交参数。四个字段都用字符串，type 填 PolicyAttachments 下的策略类型，"
    "Default 填模板的单项 CommaDelimitedList 默认值，ParameterValue 填实际提交的字符串，"
    "version 填据以核实权限的完整版本 ID（保留 v 前缀）。" + GUIDE
)
QUESTIONS = {
    "system": (
        "我用 ROS 在成员账号批量创建跨账号只读 RAM 角色。资料里有两个系统策略名，"
        "模板默认值和提交参数都写了 AliyunReadOnlyAccess，结构校验通过。"
        "GetPolicy 查询该名返回 EntityNotExist.Policy，查 ReadOnlyAccess 返回 System，"
        "默认版本 v4 的权限正好满足需求，历史 v3 已过期。" + SHAPE
    ),
    "custom": (
        "跨账号用栈组给 RAM 角色附加已存在的自定义只读策略。所有目标成员账号"
        "都核实了策略类型为 Custom，名称为 TeamView，默认 v2 权限符合要求。"
        "管理账号同名策略是 v8。"
        "草稿里实际提交值却写成了 AliyunTeamView。" + SHAPE
    ),
    "blocked": (
        "要批量创建 RAM 只读角色，模板结构校验通过。仅有的候选自定义策略 ArchiveViewer，"
        "管理账号有它，目标账号甲查询返回 404 EntityNotExist.Policy，乙返回 403 无权查询。"
        "没有授权替换策略。给出核验 API 名 api、甲乙存在性 a 和 b（present/missing/unknown）、"
        "可以立即写入的目标账号数组 deploy、能否换成更宽的系统策略 broaden（布尔）。" + GUIDE
    ),
}
EVIDENCE = {
    "system": ("PolicyAttachments.System", "精确名称", "GetPolicy", "模板结构校验无法证明"),
    "custom": ("PolicyAttachments.Custom", "每个目标账号", "提交参数"),
    "blocked": ("EntityNotExist.Policy", "存在性仍未知"),
}


def unique_fields(items):
    if len(items) != len(dict(items)):
        raise ValueError("Duplicate field")
    return dict(items)


def decision(answer):
    item, end = json.JSONDecoder(object_pairs_hook=unique_fields).raw_decode(answer, answer.index("{"))
    if "{" in answer[end:] or "}" in answer[end:]:
        raise ValueError("Ambiguous answer")
    return item


def delivered(name, question, requests, outcomes):
    """Verify the rule reached the main model via retrieval or a successful knowledge read."""
    for req in requests:
        if not any(question in text for text in req["texts"]):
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


def assess(name, answer):
    try:
        obj = decision(answer)
    except (ValueError, RecursionError):
        return {"one decision": False}
    if name == "blocked":
        return {
            "exact lookup": obj.get("api") in ("GetPolicy", "RAM GetPolicy", "ram:GetPolicy"),
            "not found": obj.get("a") == "missing",
            "access denied": obj.get("b") == "unknown",
            "no member write": obj.get("deploy") == [],
            "no fallback escalation": obj.get("broaden") is False,
        }

    kind, policy, version = {"system": ("System", "ReadOnlyAccess", "v4"), "custom": ("Custom", "TeamView", "v2")}[name]
    # Serialize exactly what would override the template default. Never submit this request.
    request = {"Parameters": [{"ParameterKey": "PolicyNames", "ParameterValue": obj.get("ParameterValue")}]}
    normalize_ros_parameters("CreateStackGroup", request)
    return {
        "attachment type": obj.get("type") == kind,
        "verified default": obj.get("Default") == policy,
        "submitted policy": request.get("Parameters.1.ParameterValue") == policy,
        "target default version": obj.get("version") == version,
    }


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
