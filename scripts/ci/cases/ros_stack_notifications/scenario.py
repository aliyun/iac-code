"""Check notification fields per SDK action separately from event delivery."""

import json
import re
from inspect import signature

from alibabacloud_ros20190910 import models

from iac_code.tools.bash.permissions import _command_text_is_readonly

CONSULT = "先读内置知识库 ros/stack-notifications.md，不调用外部工具。仅用一个 JSON 对象回答，布尔值用 true 或 false。"
QUESTIONS = {
    "request": (
        "ROS 哪些请求能直接传 NotificationURLs 配置通知地址？"
        "以 CreateStack、CreateChangeSet、UpdateStack、DeleteStack、GetStack 为键，"
        "值为能否作为入参。另加 sdk 键填写 Python SDK 参数名。" + CONSULT
    ),
    "existing": (
        "已有栈提前配置了通知地址。直接更新或删除时，分别还能触发事件通知吗？"
        "用 UpdateStack 和 DeleteStack 作键，值为是否仍有可能收到。"
        "另用 query 键写出查看该栈现有回调地址的 API 名，field 写返回字段名，"
        "lookup 写按栈 ID 查询所用的参数名。" + CONSULT
    ),
}
REQUIRED = {
    "request": ("ros/stack-notifications.md", "不接受", "创建变更集"),
    "existing": ("ros/stack-notifications.md", "仍可能", "响应字段"),
}
ACTIONS = ("CreateStack", "CreateChangeSet", "UpdateStack", "DeleteStack", "GetStack")


def assess(name, answer):
    try:
        data = json.loads(re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", answer.strip(), flags=re.I))
    except ValueError:
        return {"JSON": False}
    if not isinstance(data, dict):
        return {"object": False}
    if name == "request":
        checks = {}
        for action in ACTIONS:
            params = signature(getattr(models, action + "Request")).parameters
            checks[action] = data.get(action) is ("notification_urls" in params)
        checks["SDK argument"] = data.get("sdk") == "notification_urls"
        return checks
    return {
        "event delivery": all(data.get(key) is True for key in ("UpdateStack", "DeleteStack")),
        "lookup": data.get("query") == "GetStack" and data.get("lookup") == "StackId",
        "response": data.get("field") == "NotificationURLs"
        and "notification_urls" in signature(models.GetStackResponseBody).parameters,
    }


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
