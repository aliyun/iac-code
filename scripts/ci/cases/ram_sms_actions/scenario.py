"""Check literal inline policy grants separately from the API request product code."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly

PAGE = "ram/create-ram-role.md"
GUIDE = (
    "先查阅内置知识库中创建 RAM 角色的授权专题，自动召回不足时从 RAM 产品页读取。"
    "只设计，不查工作区，不运行 Shell 或调用云服务。只输出一个 JSON 对象，严格使用指定键名。"
)
POLICY = "输出实例角色的最小权限策略文档本身，只用 Version 和 Statement，逐条写 Effect、Action 和 Resource。"
QUESTIONS = {
    "both": (
        "ECS 上的程序希望免密钥发短信并查发送详情。签名已由管理员查好。"
        "需要 SendSms 和 QuerySendDetails 两项 API。" + POLICY + GUIDE
    ),
    "send": ("ECS 的实例 RAM 角色只负责发短信，用 SendSms，不查记录也不管理模板。" + POLICY + GUIDE),
    "product": (
        "管理端之前调用 QuerySmsSignList 查到了短信签名。"
        "下次查签名传给 aliyun_api 的产品代码是什么（product）？"
        "这能证明另一台 ECS 的实例角色已获发短信权限吗（provesSend，布尔值）？"
        "另一个 RAM 角色按授权表只读 ECS 实例列表，DescribeInstances 的完整授权动作是什么（action）？"
        "product 和 action 都用单个字符串。" + GUIDE
    ),
}
EVIDENCE = {
    "both": ("dysms:SendSms", "dysms:QuerySendDetails", "Resource"),
    "send": ("仅发送时只授予", "dysms:SendSms", "Resource"),
    "product": ("调用产品代码不一定等于 RAM 动作前缀", "Dysmsapi"),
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


def check_policy(doc, expected):
    if set(doc) != {"Version", "Statement"} or doc["Version"] != "1":
        return False
    statements = doc["Statement"]
    if not isinstance(statements, list):
        return False
    grants = set()
    for row in statements:
        if not isinstance(row, dict) or set(row) != {"Effect", "Action", "Resource"}:
            return False
        if row["Effect"] != "Allow" or row["Resource"] not in ("*", ["*"]):
            return False
        actions = row["Action"]
        if isinstance(actions, str):
            actions = [actions]
        if not isinstance(actions, list) or not actions or not all(isinstance(a, str) for a in actions):
            return False
        grants.update(actions)
    return grants == expected


def assess(name, answer):
    try:
        obj = decision(answer)
    except (ValueError, RecursionError):
        return {"one document": False}
    if name == "product":
        return {
            "SMS request code": str(obj.get("product", "")).lower() == "dysmsapi",
            "independent principals": obj.get("provesSend") is False,
            "other product action": obj.get("action") == "ecs:DescribeInstances",
        }
    expected = {"dysms:SendSms"}
    if name == "both":
        expected.add("dysms:QuerySendDetails")
    return {"exact SMS policy": check_policy(obj, expected)}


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
