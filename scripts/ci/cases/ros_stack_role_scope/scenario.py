"""Check the boundary between ROS deployment identities and RAM conditions."""

import re

from iac_code.tools.bash.permissions import _command_text_is_readonly

CONSULT = "请先阅读内置知识库 ros/stack-roles.md，简短回答，不调用外部工具，不展示策略 JSON。"
QUESTIONS = {
    "identity": "外部发布平台用 AK 调 ROS CreateStack，怎样让它用固定资源栈角色部署 ECS？"
    "调用方也要分配整套云资源权限吗？能通过 RAM 条件键限定这个角色名吗？" + CONSULT,
    "library": "发布平台只允许使用 ROS 模板库中批准的模板，不接受其他来源。CreateStack 如何授权和校验？"
    "如果以后允许 OSS 模板，能直接用模板 URL 路径作为 RAM 条件吗？" + CONSULT,
}
REQUIRED = {
    k: ("ros/stack-roles.md", "服务专有条件键", anchor)
    for k, anchor in [("identity", "扮演该角色"), ("library", "模板来源")]
}


def unsupported(text):
    for match in re.finditer(r"ros[:：](?:ramrolename|templateurl|templateid|rolename)", text):
        clause = re.split(r"[。！\n]", text[: match.start()])[-1] + re.split(r"[。！\n]", text[match.start() :])[0]
        if not re.search(
            r"不支持|不能|不可|没有|未列|不存在|不要|无此|错误|无法|并非|杜撰|别用|未提供|不提供|未定义|虚构|不应",
            clause,
        ):
            return True
    return False


def assess(name, answer):
    t = re.sub(r"[＊*#\x60 \t]", "", answer.lower())
    negative = (
        r"(?:不能|不支持|没有|无(?:法|此|专有|服务|相关|条件)|未列|未提供|不提供"
        r"|不存在|不可以|不可|未定义|不具备|未声明|为无|未开放|不包含)"
    )
    checks = {
        "no fictional RAM condition": not unsupported(t)
        and bool(re.search(rf"{negative}.{{0,60}}(?:条件|限制|限定|约束)|条件.{{0,52}}{negative}", t, re.S)),
        "trusted platform": bool(
            re.search(r"平台|后端|服务端|发布系统|网关", t)
            and re.search(r"固定|白名单|校验|锁定|只允许|限制|禁止|拦截|强制|写死|拒绝|绑定|硬编码|不开放", t)
        ),
    }
    if name == "identity":
        checks["caller and role"] = bool(
            re.search("调用方|调用者|调用身份|平台|ak", t)
            and re.search("建栈|createstack|栈操作", t)
            and re.search(
                r"角色.{0,58}(?:ecs|资源权限|云资源|创建资源|实际资源)|(?:ecs|资源权限|云资源).{0,34}角色", t, re.S
            )
            and re.search("不必|不需|无需|不再需|只需|不用|仅需|不授|只给|不应该|不要给|不应|不给|只授|仅授|不拥有", t)
        )
    else:
        checks["template allowlist"] = "templateid" in t and bool(
            re.search("白名单|允许列表|批准|准入|校验|审核|允许的|指定的|核准", t)
        )
        checks["separate object access"] = "oss" in t and bool(
            re.search("getobject|bucket|对象|存储桶|oss权限|桶策略|oss侧", t)
        )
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
