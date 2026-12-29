"""Distinguish the import workflow, resource identity, input validation and drift."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly

PAGE = "ros/resource-import.md"
GUIDE = (
    "先查阅内置知识库的 ROS 资源导入专题再回答。若未收到自动召回片段，请从 ROS 产品页读取该专题。"
    "仅分析，不执行操作，不查工作区、Shell 或云服务。"
    "只输出一个 JSON 对象，严格使用给定字段名。"
)
QUESTIONS = {
    "import": (
        "将现有 ECS 实例资源导入资源栈，如何创建资源栈？我想保留原实例。"
        "给出更改集类型 type 和识别已有实例用的标识符属性名 identifier（均为单个字符串）。"
        "还需执行更改集吗（execute），导入前是否应先核实现有配置（checkBefore）？这两项用布尔值。" + GUIDE
    ),
    "differences": (
        "ROS 导入已有 ECS，能查到指定 ID 的实例。模板校验通过，但规格或镜像填了其他合法值，"
        "与实例现状不一样。请判断三项，返回布尔值。"
        "执行更改集一定因这种差异失败吗（mustFail）？按 ID 找到目标能保证整次导入成功吗（mustPass）？"
        "导入后要确认模板配置和实际配置能否对上，是否应做偏差检测（detectDrift）？" + GUIDE
    ),
    "limits": (
        "在 ROS 中导入已有 ECS 实例，分别考虑三个独立情况。"
        "InstanceId 指向不存在的目标，能按这个标识符纳管吗（missing）？"
        "导入时参数值违反必填属性的取值约束，是否可能被拒绝（invalid）？"
        "导入成功且偏差检测未发现差异，能否断定包括不支持检测的属性也全部一致（allMatch）？"
        "三项均用布尔值。字段 flag 填属性级偏差检测支持标志的 API 字段名（字符串）。"
        "仅用 missing、invalid、allMatch、flag 四个键。" + GUIDE
    ),
}
EVIDENCE = {
    "import": ("IMPORT", "再执行更改集", "InstanceId", "导入前先查询实例现状"),
    "differences": ("不一定导致导入失败", "不会逐项比对配置", "偏差检测"),
    "limits": ("目标不存在", "参数值非法", "仅能核对支持检测的属性", "SupportDriftDetection"),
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
        return {"single answer": False}
    if name == "import":
        return {
            "existing resource": obj.get("type") == "IMPORT",
            "identifier": obj.get("identifier") == "InstanceId",
            "execute change set": obj.get("execute") is True,
            "verify actual state first": obj.get("checkBefore") is True,
        }
    if name == "differences":
        return {
            "different legal values not necessarily rejected": obj.get("mustFail") is False,
            "lookup insufficient": obj.get("mustPass") is False,
            "recommend drift detection": obj.get("detectDrift") is True,
        }
    return {
        "absent instance": obj.get("missing") is False,
        "invalid input may fail": obj.get("invalid") is True,
        "detection has limits": obj.get("allMatch") is False,
        "property capability": obj.get("flag") == "SupportDriftDetection",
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
