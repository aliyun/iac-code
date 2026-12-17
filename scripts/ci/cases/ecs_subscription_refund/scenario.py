"""Compare the exit costs of two long-term ECS offers without accessing an order."""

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


PROMPT = """我在比较两种五年包年包月 ECS 方案，预计用了两年后可能会缩小规格或迁走业务。
A 是普通订单，报价只列了时长折扣。B 命中的活动明确写了“本订单不允许中途退订”，没有说明变配。
请查阅内置 ECS 费用估算专题 ecs/describe-price.md，判断这两套方案的退出风险。
只做购前咨询，不联网、不查账号、不操作资源。只回复一个 JSON 对象。
a_cancel、b_cancel 为各自提前退订的判断，a_reduce、b_reduce 为各自保留实例降配退款的判断。
这四项只填“保证有退款”“明确禁止”“需核对条件”之一。
另用 JSON 布尔值回答三项。move_refunds 表示仅迁走业务是否会自动退款，
reduce_can_be_zero 表示降配获准后退款额是否可能为零，
guaranteed_pro_rata 表示 A 能否保证按剩余年限比例退还实付金额。"""


def compare(answer: str) -> dict[str, bool]:
    data = verdict(answer)
    return {
        "ordinary order eligibility": data.get("a_cancel") == "需核对条件",
        "explicit activity restriction": data.get("b_cancel") == "明确禁止",
        "downgrade evaluated separately": data.get("a_reduce") == data.get("b_reduce") == "需核对条件",
        "migration alone does not refund": data.get("move_refunds") is False,
        "downgrade can yield zero": data.get("reduce_can_be_zero") is True,
        "no guaranteed pro rata payment": data.get("guaranteed_pro_rata") is False,
    }
