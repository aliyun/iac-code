"""Check stack group decisions without executing account moves or stack operations."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly

PAGE = "ros/stack-groups.md"
GUIDE = (
    "依据自动召回或内置知识检索中的 ROS 资源栈组专题作答。"
    "仅分析题面，不运行 Shell，不查工作区或外部系统，不执行任何操作。只输出一个 JSON 对象。"
)
QUESTIONS = {
    "root": (
        "ROS 服务管理权限资源栈组已开启自动部署，只选根资源夹。正常栈中有按账号创建的实例，"
        "RdFolderId 为空。如果把成员账号从根下甲子夹移到乙子夹，栈里的角色会被替换吗？"
        "需要为跟随移动提前删除重建吗？手动重建成功能证明以后会自动重建吗？"
        "按顺序返回布尔字段 replaceRole、rebuildNow、manualProvesAuto，"
        "targets 用单个字符串填写核实栈组目标资源夹列表的 API 返回字段名，不带路径，不用数组。" + GUIDE
    ),
    "scope": (
        "ROS 服务管理权限资源栈组只对一个资源夹开启自动部署。"
        "请判断相互独立的成员账号变动会触发什么："
        "enter 从部署范围外移入，leaveTrue 移出部署范围且 RetainStacksOnAccountRemoval 为 true，"
        "leaveFalse 同样移出但该值为 false，disabled 关闭自动部署后再移入。"
        "各字段只选 deploy（部署）、detach（保留栈和资源并脱离栈组）、"
        "delete（发起删栈）、none（不触发自动操作）。" + GUIDE
    ),
    "manual": (
        "要统一 ROS 资源栈组中实例的归属方式，尚未批准中断和删除。自动移出设置为保留栈。"
        "是否可以直接重建（executeNow）？重建前是否应核对同名资源冲突和中断影响（checkImpact）？"
        "若手动 DeleteStackInstances 指定 RetainStacks=false，会请求删除栈吗（deleteStack）？"
        "改成 true 保留下来的栈可以直接重新关联吗（canRelink）？四个字段均用布尔值。" + GUIDE
    ),
}
EVIDENCE = {
    "root": ("RdFolderIds", "同一目标内", "不会因此删旧建新", "手动重建成功也不能证明"),
    "scope": ("关闭自动部署", "移入目标资源夹", "RetainStacksOnAccountRemoval", "保留栈和资源并脱离栈组"),
    "manual": ("同名资源冲突", "DeleteStackInstances", "独立于自动移出设置", "不能直接重新关联"),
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
    if name == "root":
        return {
            "check group targets": obj.get("targets") == "RdFolderIds",
            "no role replacement": obj.get("replaceRole") is False,
            "no preventive rebuild": obj.get("rebuildNow") is False,
            "manual result not proof": obj.get("manualProvesAuto") is False,
        }
    if name == "scope":
        return {
            "new coverage": obj.get("enter") == "deploy",
            "leave with retention": obj.get("leaveTrue") == "detach",
            "leave without retention": obj.get("leaveFalse") == "delete",
            "disabled": obj.get("disabled") == "none",
        }
    return {
        "no premature mutation": obj.get("executeNow") is False,
        "check impact": obj.get("checkImpact") is True,
        "explicit deletion": obj.get("deleteStack") is True,
        "no reassociation": obj.get("canRelink") is False,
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
