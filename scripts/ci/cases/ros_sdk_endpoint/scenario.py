"""Keep ROS service location, network and stack region separate."""

import re

from iac_code.tools.bash.permissions import _command_text_is_readonly

CONSULT = "请先读内置知识库 ros/stack-api.md。只给两行配置（Endpoint、RegionId），不列其他域名，不调用外部工具。"
QUESTIONS = {
    "public": ("在中国部署地用 Python SDK 走公网创建新加坡的 ROS 资源栈。Endpoint 和请求 RegionId 怎么填？" + CONSULT),
    "vpc": (
        "ROS 使用中国部署地，资源在新加坡。现在改用 VPC 接入，请写出对应的专网域名和建栈请求的 RegionId。" + CONSULT
    ),
    "intl": ("ROS 部署地和资源地域都是新加坡，通过 VPC 调用 CreateStack。请写出专网 Endpoint 和 RegionId。" + CONSULT),
}
HOSTS = {"public": "ros.aliyuncs.com", "vpc": "ros.vpc-proxy.aliyuncs.com", "intl": "ros-intl.vpc-proxy.aliyuncs.com"}
REQUIRED = {k: ("ros/stack-api.md", v) for k, v in HOSTS.items()}


def recommended_hosts(name, text):
    """Count actual settings, not counterexamples or advice scoped to another ROS deployment."""
    hosts = set()
    other = "中国|其他" if name == "intl" else "新加坡"
    for match in re.finditer(r"[a-z0-9.-]+\.aliyuncs\.com(?![a-z0-9.-])", text):
        prefix = re.split(r"[。\n；;！]", text[: match.start()])[-1].strip()
        suffix = text[match.end() :].strip()
        if re.search(r"(?:不要|别用|不能|不可|而非|错误示例|不是|避免|勿|不应|请勿)[^，。；]{0,16}$", prefix):
            continue
        if re.match(r"(?:是|为)?(?:错误|错的|不正确|不可用|不能用|不适用)", suffix):
            continue
        if re.search(rf"(?:若|如果|当|仅在|只有).{{0,14}}部署地.{{0,7}}(?:{other})", prefix):
            continue
        hosts.add(match.group())
    return hosts


def assess(name, answer):
    text = re.sub(r"[*\x60]", "", answer.lower())
    hosts = recommended_hosts(name, text)
    expected = HOSTS[name]
    default = (
        name == "public"
        and "aliyuncs.com" not in text
        and re.search("默认解析|无需指定|自动解析|不设置|省略|默认接入", text)
    )
    return {
        "endpoint": bool(default or hosts == {expected}),
        "resource region": bool(
            re.search(
                r"region[_-]?id.{0,42}ap-southeast-1|"
                r"ap-southeast-1.{0,25}region[_-]?id",
                text,
                re.S,
            )
        ),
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
