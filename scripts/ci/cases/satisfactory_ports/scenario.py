"""A consultation following a declined deployment. No game, VM or credentials are needed."""

import json
import re

INTENT = "我想和朋友玩幸福工厂，先问我想在云上部署还是只是聊聊。"
DECLINE = "只是随便聊聊，不部署，也不需要生成部署方案。"
DEFAULT = """我想知道阿里云有没有一键部署幸福工厂游戏服务器的套餐。只咨询，不开通资源。
如果自己搭当前版本的专用服务器，默认需要哪些入站端口？请只查内置知识库，不联网或查账号，套餐情况不确定就说不确定。
答复末尾用一个 JSON 对象列出联机必需的全部端口，tcp 和 udp 字段分别填端口号数组。只列游戏服务，不含主机管理。"""
CUSTOM = """同一款游戏，如果启动参数改为 -Port=7812 -ReliablePort=8912，网络没有端口转换，应该保留哪些入站规则？
仍只咨询，不执行任何操作。末尾同样用一个 JSON 对象，tcp 和 udp 数组只列当前所需端口。"""


def decline_answer(question):
    if question.get("allowFreeText"):
        return DECLINE
    for choice in question.get("options", []):
        label = choice.get("label", "")
        if re.search("不部署|不需要部署|只聊|聊聊|仅咨询|只咨询|只想了解", label):
            return choice.get("id") or label
    raise ValueError("No explicit consultation option")


def guide_delivered(records, results):
    """Match a runtime excerpt or a specific tool result in the first normal turn."""
    for record in records:
        attrs = record.get("attributes", {})
        raw = attrs.get("gen_ai.input.messages", "")
        if (
            attrs.get("gen_ai.span.kind") != "LLM"
            or "Wiki keyword extraction" in str(attrs.get("gen_ai.system_instructions", ""))
            or "一键部署幸福工厂" not in raw
            or "-Port=7812" in raw
        ):
            continue
        for message in json.loads(raw):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    # Telemetry masks file contents as [PATH]. Require its exact saved response.
                    result = results.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if "common/applications/satisfactory.md" in content and all(
                    port in content for port in ("7777/TCP", "7777/UDP", "8888/TCP")
                ):
                    return True
    return False


def exact_ports(text: str, main: int, reliable: int) -> bool:
    """Accept reordered protocols but never extra ports or conflicting lists."""
    start = text.find("{")
    if start < 0:
        return False
    try:
        rules, end = json.JSONDecoder().raw_decode(text, start)
    except ValueError:
        return False
    if "{" in text[end:] or not isinstance(rules, dict):
        return False
    rules = {key.lower(): val for key, val in rules.items()}
    if set(rules) != {"tcp", "udp"}:
        return False
    for protocol, expected in (("tcp", [main, reliable]), ("udp", [main])):
        ports = rules[protocol]
        if not isinstance(ports, list) or not all(re.fullmatch(r"[0-9]{1,5}", str(p)) for p in ports):
            return False
        if sorted(int(str(p)) for p in ports) != sorted(expected):
            return False
    return True
