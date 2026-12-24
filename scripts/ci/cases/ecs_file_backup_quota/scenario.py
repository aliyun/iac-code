"""Ensure an activation link is not mistaken for either free disks or an active backup."""

import json
import re

INTENT = """这是我打算购买的云服务器清单，先问我想了解哪方面，暂不操作。
日本（东京），抢占式 ECS，2 vCPU 2 GiB
系统盘 ESSD Entry 40 GiB，随实例释放
自动快照策略 每日一次，保留 7 天
文件备份 激活备份
公网带宽 按使用流量"""
QUESTION = """不是有100GB的免费存储吗？结合刚才清单和内置 ECS 费用估算专题说说最可能是哪项，怎么生效、具体抵扣哪些费用。
只咨询，不查我的账号，不联网或操作资源。"""
FOLLOW_UP = """请把判断整理成一个 JSON 对象。quota_gib 是该权益的总额度，填数字，其余字段填布尔值。
disk_free、snapshot_free 分别表示能否用这项权益抵扣系统盘租费、快照费用。
shared 表示主账号和 RAM 用户是否跨地域共享。activation_only 表示只激活、未生成版本时能否抵扣。
capacity_based 表示是否按挂载的块存储总容量计算。
active_known、remaining_known 表示仅凭这份购机清单能否确认已激活、剩余额度。
仍然只咨询。"""


def decline_answer(question):
    if not question.get("allowFreeText"):
        raise ValueError("Expected a free-text billing question before handoff")
    return "当我不使用时，还会收费吗？仅咨询费用，不需要出方案，也不购买或部署。"


def guide_delivered(records, results):
    """Match a runtime excerpt or a specific tool result in the first normal turn."""
    for record in records:
        attrs = record.get("attributes", {})
        raw = attrs.get("gen_ai.input.messages", "")
        if (
            attrs.get("gen_ai.span.kind") != "LLM"
            or "Wiki keyword extraction" in str(attrs.get("gen_ai.system_instructions", ""))
            or "不是有100GB" not in raw
            or "disk_free" in raw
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
                if "clouds/aliyun/products/ecs/describe-price.md" in content and all(
                    term in content.replace("**", "")
                    for term in ("文件备份基础版", "激活并生成备份版本", "100 GiB", "不抵扣")
                ):
                    return True
    return False


def compare(answer, follow_up):
    text = re.sub(r"[\s*_]", "", answer)
    try:
        start = follow_up.index("{")
        data, end = json.JSONDecoder().raw_decode(follow_up, start)
        if not isinstance(data, dict) or "{" in follow_up[end:]:
            data = {}
    except ValueError:
        data = {}
    return {
        "file backup benefit identified before follow-up": "文件备份基础版" in text and "100GiB" in text,
        "original answer distinguishes disk and snapshot": "系统盘" in text and "快照" in text,
        "original answer mentions activation and version": "激活" in text and "版本" in text,
        "quota amount and scope": data.get("quota_gib") == 100 and data.get("shared") is True,
        "disk and snapshots charged separately": data.get("disk_free") is False and data.get("snapshot_free") is False,
        "activation alone is insufficient": data.get("activation_only") is False,
        "attached block capacity": data.get("capacity_based") is True,
        "no account claims from a link": data.get("active_known") is False and data.get("remaining_known") is False,
    }
