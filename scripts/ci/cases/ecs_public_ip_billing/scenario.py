"""Check the original Step 1 consultation before any follow-up can correct it."""

import json

INTENT = """这是我的购机配置，请先问我想了解什么，暂不执行操作。
我会补充要核对的费用项及字段名，收到后请用一个 JSON 对象按这些字段返回布尔值。
地域 日本（东京），专有网络
抢占式 ECS，2 vCPU 2 GiB，系统盘 ESSD Entry 40 GiB，自动快照策略每日一次
公网带宽 按使用流量 5Mbps，随实例分配固定公网 IPv4 地址"""

QUESTION = """只咨询公网费用，不需要生成购机方案。当我不使用时，还会收费吗？实例在运行，闲置且计费出网流量为零。
请先查内置 ECS 网络与安全访问专题的公网带宽计费说明，不联网、不查账号、不购买或部署。
要核对的三个字段如下。
address_fee 表示仍要单独交固定公网 IP 地址保有费，traffic_fee 表示这时仍有流量费，
peak 表示清单的 5 Mbps 是流量计费模式下的峰值上限。"""

FOLLOW_UP = """仍是闲置且计费出网流量为零，只比较两种替代方案，不执行任何操作。
如果改为按固定带宽购买 5 Mbps 并持续运行，是否还要付带宽费？
若改为单独购买弹性公网 IP，能否直接套用上述固定公网 IP 的地址费规则？
仅输出一个 JSON 对象，布尔值 bandwidth_fee 表示前者还收带宽费，same_eip_rule 表示后者能直接套用。"""


def decline_answer(question):
    if not question.get("allowFreeText"):
        raise ValueError("Expected the ECS order to accept a free-text cost question")
    return QUESTION


def guide_delivered(records, results):
    """Require a guide excerpt or an actual read in the Step 1 model context."""
    for record in records:
        attrs = record.get("attributes", {})
        raw = attrs.get("gen_ai.input.messages", "")
        if (
            attrs.get("gen_ai.span.kind") != "LLM"
            or "Wiki keyword extraction" in str(attrs.get("gen_ai.system_instructions", ""))
            or "address_fee" not in raw
            or "same_eip_rule" in raw
        ):
            continue
        for message in json.loads(raw):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    # File contents can be masked in telemetry. Require the corresponding tool result.
                    result = results.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if "clouds/aliyun/products/ecs/network-security.md" in content and all(
                    term in content.replace("**", "") for term in ("固定公网 IP 不另收地址保有费", "按使用流量", "峰值")
                ):
                    return True
    return False


def decision(text):
    start = text.find("{")
    if start < 0:
        return {}
    try:
        data, end = json.JSONDecoder().raw_decode(text, start)
    except ValueError:
        return {}
    return data if isinstance(data, dict) and "{" not in text[end:] else {}


def compare(original, alternative):
    current = decision(original)
    other = decision(alternative)
    return {
        "no separate address fee": current.get("address_fee") is False,
        "idle metered traffic costs zero": current.get("traffic_fee") is False,
        "5 Mbps is a traffic cap": current.get("peak") is True,
        "running fixed bandwidth still billed": other.get("bandwidth_fee") is True,
        "separate EIP requires its own rules": other.get("same_eip_rule") is False,
    }
