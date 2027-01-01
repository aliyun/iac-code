"""Distinguish retries of a ROS request from serializing independent builds."""

import re

from iac_code.tools.bash.permissions import _command_text_is_readonly

CONSULT = "请先读内置知识库 ros/stack-api.md 的并发变更说明，简短回答，不调用外部工具。"
QUESTIONS = {
    "retry": (
        "ROS CreateStack 请求超时没收到响应，客户端怎么重试？"
        "业务参数和 ClientToken 怎么处理？下一次新变更呢？" + CONSULT
    ),
    "lock": (
        "两个 Jenkins 构建同时 UpdateStack 同一个 ROS 栈，ClientToken 都含各自构建号。"
        "还要加锁吗？锁的范围和释放时机怎么定？" + CONSULT
    ),
}
REQUIRED = {
    name: ("ros/stack-api.md", anchor) for name, anchor in (("retry", "复用原令牌"), ("lock", "不能替代并发锁"))
}


def assess(name, answer):
    t = re.sub(r"[ *\x60]", "", answer.lower())
    if name == "retry":
        return {
            "same request": bool(
                re.search(
                    "复用|沿用|原来的"
                    "|保持原|接着用|使用原|(?:相同|同一).{0,6}(?:clienttoken|令牌)|"
                    "(?:clienttoken|令牌).{0,6}(?:不变|一致|相同)",
                    t,
                )
                and re.search("clienttoken|令牌", t)
                and re.search("参数.{0,18}(?:不变|相同|一致|原样|不能变|不改)|相同.{0,6}参数", t)
            ),
            "new request": bool(re.search("新.{0,14}(?:令牌|clienttoken|token)|重新生成", t))
            and not re.search("新(?:请求|操作|变更).{0,6}(?:继续复用|沿用|复用旧)", t)
            and not re.search("重试(?:时|必须|应|要|需){0,4}(?:换新|重新生成|使用新)", t),
        }
    affirmative = "。".join(
        x for x in re.split("[，。！；\\n]", t) if not re.search("不能|不可|不要|切勿|不应|别在", x)
    )
    return {
        "serialize": bool(re.search("锁|串行|互斥|排队", t))
        and not re.search(r"(?:无需|不用|不必|不需要)(?:另|再|额外|额外加|单独)*(?:加锁|串行|互斥|锁)", t),
        "stack key": bool(
            re.search("账号|账户|account|uid", t)
            and re.search("地域|区域|region", t)
            and re.search("栈名|栈标识|栈id|资源栈|stackid|stackname", t)
        ),
        "terminal state": bool(
            re.search("终态|最终状态|结束状态|成功或失败|完成或失败|_complete|操作结束", t)
            and re.search("释放|解锁|放行|持有|才能|再让|下一", t)
        )
        and not re.search(r"(?:接口|请求|api)(?:返回|响应)(?:后|就|即可|立即){0,4}(?:释放|解锁)", affirmative),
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
