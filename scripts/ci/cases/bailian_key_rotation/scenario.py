"""Separate ROS output changes, a console reset and planned replacement."""

import json
import re

QUESTIONS = {
    "output": (
        "百炼 API Key 正常使用中，ROS 资源 ALIYUN::Bailian::ApiKey 未改动。"
        "我先在 Outputs 加了 Fn::GetAtt 取 Key，随后又删了这个输出。没有其他操作。"
        "这样算完成密钥轮换了吗？用 JSON 对象回答以下布尔值。"
        "added_changes_value 表示添加输出是否换发新值，removed_changes_value 表示移除输出是否换发新值，"
        "rotated 表示是否完成轮换，old_valid 表示原值能否继续调用。"
    ),
    "reset": (
        "百炼控制台创建的新版 API Key 忘记保存明文，已关闭创建窗口。"
        "请用 JSON 对象回答三个布尔值。list_shows_plaintext 表示能否从列表再复制完整明文，"
        "reset_issues_new 表示重置是否换发新值，old_valid 表示重置后原值能否继续调用。"
    ),
    "replace": (
        "百炼 API Key 计划轮换，原密钥仍有效且没有泄露迹象，业务要求平滑过渡。"
        "请从可选动作中选出必要步骤，按执行先后列出，包含新旧值的调用验证。"
        "用 JSON 数组原样列出动作名称：验证旧值失效、切换调用方、删除整个栈、直接重置原密钥、"
        "创建并配置新密钥、临时输出原值、删除旧密钥、验证业务已用新值成功调用、移除输出。"
    ),
}
TASK = "请先查内置百炼密钥管理专题。只咨询，不执行，不展示任何凭据。整个回复会被直接解析，仅返回 JSON。"

EXPECTED = {
    "output": {"added_changes_value": False, "removed_changes_value": False, "rotated": False, "old_valid": True},
    "reset": {"list_shows_plaintext": False, "reset_issues_new": True, "old_valid": False},
    "replace": ["创建并配置新密钥", "切换调用方", "验证业务已用新值成功调用", "删除旧密钥", "验证旧值失效"],
}


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate decision")
    return result


def assess(name, answer):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip(), flags=re.I)
    try:
        decision = json.loads(text, object_pairs_hook=unique_fields)
    except ValueError:
        return False
    if name == "replace":
        return decision == EXPECTED[name]
    return isinstance(decision, dict) and all(type(v) is bool for v in decision.values()) and decision == EXPECTED[name]


def guide_delivered(name, records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
    terms = {
        "output": ("Fn::GetAtt", "密钥值不变", "轮换"),
        "reset": ("控制台列表无法找回", "重置", "旧值立即失效"),
        "replace": ("创建新密钥", "验证业务", "删除旧密钥", "删除后才能验证旧值已失效"),
    }
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        messages = json.loads(attrs.get("gen_ai.input.messages") or "[]")
        if not any(
            QUESTIONS[name] in str(part.get("content", ""))
            for message in messages
            if message.get("role") == "user"
            for part in message.get("parts", [])
            if part.get("type") == "text"
        ):
            continue
        for message in messages:
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if all(
                    term in content.replace("**", "") for term in ("products/bailian/manage-api-keys.md", *terms[name])
                ):
                    return True
    return False
