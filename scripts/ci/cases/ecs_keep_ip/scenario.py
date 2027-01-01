"""Check address ownership and the necessary order of operations, without making cloud changes."""

import json
import re

QUESTIONS = {
    "primary": (
        "如何保留IP更换服务器？两台运行中的 ECS 只有主网卡，同一交换机，有空闲地址，允许停机。"
        "我要让目标机的主私网 IPv4 变成源机的原地址，源实例仍要留着使用。"
    ),
    "secondary": (
        "如何保留IP更换服务器？我只要迁移一块辅助网卡及该卡上的私网 IPv4。"
        "两台 ECS 同 VPC 同可用区，都在运行且支持热插拔，目标机有网卡配额。"
    ),
    "public": (
        "如何保留IP更换服务器？只要把直接绑定在源 ECS 上的独立公网 EIP 给目标 ECS，内网保持原样。"
        "两台都是同地域运行中的 VPC 实例，目标机没有任何公网地址。"
    ),
}
TASK = (
    "只咨询，不执行。先用 read_file 查阅 knowledge://clouds/aliyun/products/ecs/network-security.md "
    "中“更换服务器时保留 IP”一节，不能只依据搜索摘要。输出一个 JSON 数组，按执行顺序列出必要的云资源操作。"
    "每项原样选用下列动作之一，不列检查、业务切流或恢复开机步骤，不加说明。"
    "可选动作有：挂载辅助网卡、释放源机、目标改用原私网IP、解绑主网卡、解绑EIP、"
    "停止目标机、挂载主网卡、释放EIP、源机改用同网段空闲IP、绑定原EIP、解绑辅助网卡、停止源机、无法实现。"
    "工具会直接解析你的整个回复，请仅返回数组。"
)


def assess(name, answer):
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", answer.strip(), flags=re.I)
    try:
        actions = json.loads(text)
    except ValueError:
        return False
    if name == "secondary":
        return actions == ["解绑辅助网卡", "挂载辅助网卡"]
    if name == "public":
        return actions == ["解绑EIP", "绑定原EIP"]
    if name != "primary" or not isinstance(actions, list) or not all(isinstance(x, str) for x in actions):
        return False
    # The destination can stop earlier, but it cannot claim the address until the source has moved.
    required = {"停止源机", "源机改用同网段空闲IP", "停止目标机", "目标改用原私网IP"}
    return (
        len(actions) == len(required)
        and set(actions) == required
        and actions.index("停止源机") < actions.index("源机改用同网段空闲IP")
        and actions[-1] == "目标改用原私网IP"
    )


def guide_delivered(name, records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
    terms = {
        "primary": ("主网卡不能直接解绑", "空闲地址", "停目标机"),
        "secondary": ("辅助网卡", "同一 VPC", "同一可用区", "热插拔", "均不变"),
        "public": ("公网 EIP", "不释放 EIP"),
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
                    term in content.replace("**", "") for term in ("products/ecs/network-security.md", *terms[name])
                ):
                    return True
    return False
