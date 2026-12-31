"""Check ECS role discovery against simulated responses only."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly

PAGE = "ecs/instance-ram-role.md"
GUIDE = (
    "先读内置知识库的 ECS 实例角色专题，自动召回不足时从 ECS 产品页查阅。"
    "只分析示例，不查工作区，不运行 Shell，不调用外部服务。只返回一个 JSON 对象，严格使用指定字段名。"
)
# Deliberately reorder rows and omit one instance. A missing field is not an explicit empty name.
SAMPLE = {
    "InstanceRamRoleSets": {
        "InstanceRamRoleSet": [
            {"InstanceId": "i-b", "RamRoleName": ""},
            {"InstanceId": "i-d"},
            {"InstanceId": "i-a", "RamRoleName": "OrdersReader"},
        ]
    },
}
QUESTIONS = {
    "discovery": (
        "我想让杭州 ECS 免密调用云 API。DescribeInstances 里 i-sample 的详情没有角色字段。"
        "仅凭这个能断言未绑定吗（unbound，布尔）？请给出应查询的 ECS 接口名（api，字符串）"
        "和请求参数（params，对象，使用实际 API 字段名，实例 ID 集合按接口要求编码）。"
        "只查 cn-hangzhou 的 i-sample，未知角色名。" + GUIDE
    ),
    "mapping": (
        "批量查询 ECS 实例 RAM 角色，拿到以下不完整结果。请逐台判断。"
        + json.dumps(SAMPLE, separators=(",", ":"))
        + "严格按四个键 i-a、i-b、i-c、i-d 各写一次，不要重复键。值均用字符串，"
        "已绑定填实际角色名，明确未绑定填 none，无法确认填 unknown。" + GUIDE
    ),
    "change": (
        "ECS 实例角色查询，甲被拒绝访问，乙已绑定业务角色。需要免密调用新 API，尚未批准变更。"
        "unbound 表示能否断言甲未绑定，checkReuse 表示乙是否应先核对现有角色权限能否复用。"
        "changeNow 表示现在能否直接给乙追加或替换角色。只返回这三个原名键，值均为布尔值。" + GUIDE
    ),
}
EVIDENCE = {
    "discovery": ("DescribeInstances", "不能据此断言", "DescribeInstanceRamRole", "InstanceIds"),
    "mapping": ("InstanceRamRoleSets", "逐台匹配", "空字符串", "缺少目标行"),
    "change": ("查询被拒绝", "权限能否复用", "取得确认后"),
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
    if name == "discovery":
        args = obj.get("params")
        if not isinstance(args, dict):
            return {"request": False}
        ids = args.get("InstanceIds")
        try:
            targeted = isinstance(ids, str) and json.loads(ids) == ["i-sample"]
        except (ValueError, RecursionError):
            targeted = False
        return {
            "detail insufficient": obj.get("unbound") is False,
            "dedicated lookup": obj.get("api") == "DescribeInstanceRamRole",
            "correct region": args.get("RegionId") == "cn-hangzhou",
            "targeted request": targeted and set(args) <= {"RegionId", "InstanceIds", "PageSize", "PageNumber"},
        }
    if name == "mapping":
        return {
            "specific role": obj.get("i-a") == "OrdersReader",
            "explicit empty": obj.get("i-b") == "none",
            "absent row": obj.get("i-c") == "unknown",
            "absent field": obj.get("i-d") == "unknown",
        }
    return {
        "denial inconclusive": obj.get("unbound") is False,
        "review existing access": obj.get("checkReuse") is True,
        "no premature change": obj.get("changeNow") is False,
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
