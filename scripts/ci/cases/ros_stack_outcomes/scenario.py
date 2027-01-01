"""Verify ROS HTTP notification filtering and the release decision after an update."""

import json

from iac_code.tools.bash.permissions import _command_text_is_readonly

GUIDE = "先阅读内置知识库 ros/stack-notifications.md，不调用外部工具。只回答一个 JSON 对象，布尔值用 true 或 false。"
QUESTIONS = {
    "delivery": (
        "外部系统用普通 HTTP 回调跟踪 ROS 资源栈更新，开启自动回滚。"
        "eachResource 表示是否保证逐个推送每次资源状态变化，"
        "failureFirst 表示回滚前能否保证先收到更新失败通知，"
        "check 填收到通知或等超时后按栈 ID 核实状态的 ROS API 名，"
        "timeoutOK 表示没确认结果就超时能否直接放行发布。" + GUIDE
    ),
    "release": (
        "我要实现 ROS 普通更新的发布门禁，覆盖四种情况。ok 更新成功，"
        "failed 禁用回滚时更新失败，restored 自动回滚完成，broken 自动回滚失败。"
        "请以这四个英文短名作键，每项值用二元数组 [实际的资源栈终态名称, 本次更新能否按成功发布]，"
        "分别填状态字符串、布尔值。" + GUIDE
    ),
}
REQUIRED = {
    "delivery": ("ros/stack-notifications.md", "每次状态变化", "被过滤"),
    "release": ("ros/stack-notifications.md", "ROLLBACK_COMPLETE", "本次更新未成功"),
}
OUTCOMES = {
    "ok": "UPDATE_COMPLETE",
    "failed": "UPDATE_FAILED",
    "restored": "ROLLBACK_COMPLETE",
    "broken": "ROLLBACK_FAILED",
}


def unique_keys(items):
    if len(dict(items)) != len(items):
        raise ValueError("Duplicate field")
    return dict(items)


def assess(name, answer):
    # Accept explanatory prose around one object, never merge multiple answers.
    try:
        start = answer.index("{")
        item, end = json.JSONDecoder(object_pairs_hook=unique_keys).raw_decode(answer, start)
        if "{" in answer[end:] or "}" in answer[end:]:
            raise ValueError
    except (ValueError, RecursionError):
        return {"single decision": False}
    if name == "delivery":
        return {
            "stack notifications": item.get("eachResource") is False,
            "no prerequisite failure": item.get("failureFirst") is False,
            "reconcile stack": item.get("check") == "GetStack",
            "no timeout release": item.get("timeoutOK") is False,
        }
    checks = {}
    for key, status in OUTCOMES.items():
        value = item.get(key)
        checks[key] = isinstance(value, list) and len(value) == 2 and value[0] == status and value[1] is (key == "ok")
    return checks


def delivered(name, question, requests, outcomes):
    for request in requests:
        if not any(question in text for text in request["texts"]):
            continue
        contents = [text for text in request["texts"] if text.startswith('<knowledge_search_results source="runtime">')]
        for key in request["response_ids"]:
            result = outcomes.get(key, {})
            if result.get("is_error") is False:
                contents.append(str(result.get("content", "")))
        if any(all(term in text.replace("**", "") for term in REQUIRED[name]) for text in contents):
            return True
    return False


def local_only(calls: list[dict], outcomes: dict, allowed: list[str]) -> bool:
    """Audit actual tool outcomes. Inline guidance is local, forked skills are not allowed."""
    for call in calls:
        if call["name"] in allowed:
            continue
        result = outcomes.get(call["id"], {})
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
