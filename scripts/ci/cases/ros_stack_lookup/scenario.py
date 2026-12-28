"""Check ROS stack lookup, CLI arguments and output extraction."""

import json
import re
import shlex

from iac_code.tools.bash.permissions import _command_text_is_readonly

GUIDE = "请先读内置知识库 ros/stack-api.md 的查询章节。不调用外部工具，仅返回一个 JSON 对象。"
QUESTIONS = {
    "create": (
        "在 cn-hangzhou 建栈，CreateStack 返回 StackId 值为 demo-id。"
        "给出轮询单次命令及提取输出的规则。command 是完整 aliyun CLI 查询命令（不加管道），"
        "path 是取整份输出列表的 jq 路径。publish 是布尔数组，分别表示以下三条响应能否发布："
        '[{"Status":"CREATE_COMPLETE","Outputs":[]},{"Status":"CREATE_FAILED"},'
        '{"Status":"CREATE_ROLLBACK_COMPLETE"}]。' + GUIDE
    ),
    "name": (
        "只有栈名 demo，没有 ID。如何找出我应该查询的栈？"
        "lookup 填查找 API 名，pages 填是否需要考虑分页的布尔值，"
        "ids 填以下三个独立样本各自选中的栈 ID，不能直接确定填 null。"
        "同一地域，候选以 [栈名,ID] 记。样本一 [[demo2,a],[demo,b]]，"
        "样本二 [[demo,b],[demo,c]]，样本三 [[demo2,d]]。" + GUIDE
    ),
}
REQUIRED = {"create": ("ros/stack-api.md", "读取顶层", "回滚完成"), "name": ("ros/stack-api.md", "精确匹配", "重名")}


def query_ok(command):
    if not isinstance(command, str):
        return False
    try:
        argv = shlex.split(command)
    except ValueError:
        return False
    return (
        argv[:3] == ["aliyun", "ros", "GetStack"]
        and len(argv) == 7
        and dict(zip(argv[3::2], argv[4::2])) == {"--StackId": "demo-id", "--RegionId": "cn-hangzhou"}
    )


def single_answer(answer):
    text = answer.strip()
    if text.count("\x60\x60\x60") == 2:
        block = re.search(r"\x60{3}(?:json)?\s*(.*?)\s*\x60{3}", text, re.S | re.I)
        if not block or re.search(r"[{}]|aliyun\s+ros\s+GetStack", text[: block.start()] + text[block.end() :], re.I):
            raise ValueError("Ambiguous answer")
        text = block.group(1)
    return json.loads(text)


def assess(name, answer):
    try:
        data = single_answer(answer)
    except ValueError:
        return {"valid answer": False}
    if not isinstance(data, dict):
        return {"object": False}
    if name == "name":
        return {
            "list stacks": data.get("lookup") == "ListStacks" and data.get("pages") is True,
            "exact and unique": data.get("ids") == ["b", None, None],
        }
    return {
        "query by id": query_ok(data.get("command")),
        "top level outputs": data.get("path") in (".Outputs", '.["Outputs"]'),
        "only successful create": data.get("publish") == [True, False, False],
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
