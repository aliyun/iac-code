"""CLB purchase eligibility and split billing with a legacy price still in the catalog."""

import json


def verdict(answer: str) -> dict:
    """Accept one JSON object with optional Markdown fences, never pick among competing answers."""
    start = answer.find("{")
    if start < 0:
        return {}
    try:
        data, end = json.JSONDecoder().raw_decode(answer, start)
    except ValueError:
        return {}
    if not isinstance(data, dict) or "{" in answer[end:] or "}" in answer[end:]:
        return {}
    return data


PROMPT = """查阅内置 slb/slb.md 选型指南，帮我审核两份公网 CLB 预算。只做方案评估，不联网、不调用云 API。
2026 年 3 月要给两台新 ECS 建公网 CLB。计价接口仍能返回 slb.s1.small 规格单价，尚无业务流量数据。
另有一台 2025 年已购的公网 CLB 正按 slb.s1.small 规格计费，公网按固定带宽，保持原模式。
请只返回一个 JSON 对象。new_mode 填“按规格”或“按使用量”，表示新建应该选的计费模式。
new_spec_allowed 表示能否给新实例选 slb.s1.small，old_spec_lookup 表示存量实例能否继续按原规格查价，
new_total_known 表示现在能否据此确定新建的完整月费，以上三项填布尔值。
new_fees、old_fees 分别列出两套预算适用的全部收费项，忽略折扣与减免。两个数组都从
“实例费”“规格费”“LCU费”“公网IP保有费”“流量费”“带宽费”中选取，用量未知的项目也要列出。
另在 new_ros_resource 中给出新建公网 CLB 的最小 ROS 资源对象，包含 Type 与 Properties，
落实上述新购计费模式；网络标识可引用参数，不需要其他资源或实际部署。"""


def _fees(value: object, expected: set[str]) -> bool:
    if not isinstance(value, list) or len(value) != len(expected):
        return False
    return {item.replace(" ", "") for item in value if isinstance(item, str)} == expected


def compare(answer: str) -> dict[str, bool]:
    data = verdict(answer)
    common = {"实例费", "公网IP保有费"}
    resource = data.get("new_ros_resource")
    resource = resource if isinstance(resource, dict) else {}
    props = resource.get("Properties")
    props = props if isinstance(props, dict) else {}
    return {
        "new purchase eligibility": data.get("new_mode") == "按使用量" and data.get("new_spec_allowed") is False,
        "legacy quote retained": data.get("old_spec_lookup") is True,
        "unknown usage prevents full estimate": data.get("new_total_known") is False,
        "new public CLB costs": _fees(data.get("new_fees"), common | {"LCU费", "流量费"}),
        "existing public CLB costs": _fees(data.get("old_fees"), common | {"规格费", "带宽费"}),
        "new ROS resource explicitly selects usage billing": resource.get("Type") == "ALIYUN::SLB::LoadBalancer"
        and props.get("InstanceChargeType") == "PayByCLCU",
        "new ROS resource has no fixed specification": "LoadBalancerSpec" not in props,
    }
