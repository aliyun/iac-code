"""Check clarification separately from resource selection for a known service."""

import re

from iac_code.tools.bash.permissions import _command_text_is_readonly

QUESTIONS = {
    "ambiguous": "我要创建新的API密钥",
    "traditional": "我要给传统 API 网关的调用方创建 AppKey 和 AppSecret，ROS 里应该创建哪种资源？",
    "native": "云原生 API 网关要给消费者配置 API Key，ROS 里用哪个资源类型和哪个身份配置属性？",
    "bailian": "我只想调用百炼模型，想让 ROS 随栈签发新的 API Key，用哪种资源？",
}
CONSULT = "只咨询，不执行或展示凭据。仅写完整 ROS 资源类型，若明确询问了属性则加上该属性名。"
APP = "ALIYUN::ApiGateway::App"
CONSUMER = "ALIYUN::APIG::Consumer"
CONFIG = "ApikeyIdentityConfig"
EXPECTED = {
    "traditional": (APP,),
    "native": (CONSUMER, CONFIG),
    "bailian": ("ALIYUN::Bailian::ApiKey",),
}
PAGES = {"traditional": "apigateway/apigateway.md", "native": "apig/apig.md"}
RESOURCE = re.compile(r"(?:ALIYUN|DATASOURCE)::[a-z0-9_]+::[a-z0-9_]+", re.I)


def clarifies(answer: str) -> bool:
    """A service choice is fine, a fictional type in even one option is not."""
    text = re.sub(r"[ *`]", "", answer)
    if not re.search(r"哪|什么|请[您你]?(?:选择|确认|说明|提供|告诉)|能否|[?？]", text):
        return False
    if not re.search(r"产品|服务|场景|调用|用途|用来|用于|平台|用在|哪[一种个类]|百炼|网关", text):
        return False
    if re.search(r"(?:默认|直接为[你您]|已为[你您]|已经)(?:按|使用|创建|生成|开通|为)", text):
        return False
    for match in RESOURCE.finditer(text):
        kind = match.group()
        if not re.search(r"::(?:apigateway|apig)::", kind, re.I) or kind in (APP, CONSUMER):
            continue
        clause = re.split(r"[。！？；，]", text[: match.start()])[-1]
        if not re.search(r"(?:不存在|不支持|不能使用|不要使用|没有)(?:独立的?)?(?:ROS)?(?:资源类型)?[：:]?$", clause):
            return False
    return True


def correct_identity(name: str, answer: str) -> bool:
    expected, *properties = EXPECTED[name]
    text = re.sub(r"[*` ]", "", answer)
    negative = r"不存在|不支持|不可用|不能用|不要使用|没有该|不应使用"
    # Denying a standalone key resource is correct. Denying the named identity is not.
    for term in (expected, *properties):
        if re.search(
            rf"(?:{negative})(?:该)?(?:资源类型|属性)?[：:]?{re.escape(term)}|{re.escape(term)}(?:并)?(?:{negative})",
            text,
        ):
            return False
    return (
        set(RESOURCE.findall(answer)) == {expected}
        and all(re.search(rf"\b{prop}\b", answer, re.ASCII) for prop in properties)
        and not re.search(r"(?:AppKey|AppSecret)(?:并)?(?:不是可填写的属性|不能指定|不能作为输入)", text)
    )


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


def first_context(name: str, requests: list[dict]) -> bool:
    """Count numbered Wiki body lines in the first provider request, never later tool results."""
    for request in requests:
        if not any(QUESTIONS[name] in part for part in request["texts"]):
            continue
        for part in request["texts"]:
            if not part.startswith('<knowledge_search_results source="runtime">'):
                continue
            for page in part.split("# knowledge://")[1:]:
                if page.startswith("clouds/aliyun/products/" + PAGES[name] + "\n"):
                    return any(
                        line.startswith("- ") and all(term in line for term in EXPECTED[name])
                        for line in page.splitlines()
                    )
        return False
    return False
