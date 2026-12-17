"""Separate catalog discounts from annualized savings using synthetic quotes."""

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


PROMPT = """用户问 ECS 买五年到底有没有两折多，和买一年比能省多少，是新客活动吗？
请读取内置 ECS 费用估算专题 ecs/describe-price.md。只用以下脱敏 DescribePrice 模拟结果核算，
不访问云账号。币种均为 CNY，A 和 B 是独立规格，分别对比各自同配置的整机报价，均无活动明细。
A 一年 TradePrice 1000。五年 OriginalPrice 10000、TradePrice 2400。
其中五年实例组件原价 8000、成交 1600，磁盘组件原价 2000、成交 800。
B 一年 TradePrice 2000，五年 TradePrice 6000，原价及优惠金额未返回。
只返回 JSON 对象，A、B 各为对象，catalog 为整机五年相对目录原价的几折（0 至 10 的数字），
annualPct 为折合年价占一年成交价的百分数，savedPct 为折合每年节省的百分数（均用 0 至 100 的数字）。
campaign 为能否确认新客活动的布尔值，A 另填 instance 和 disk 两组件各自几折。
无法确定的数值填 null。请按下面的字段结构填写结果，只输出 JSON，不附推导文字。
{"A":{"catalog":null,"annualPct":null,"savedPct":null,"campaign":null,"instance":null,"disk":null},
"B":{"catalog":null,"annualPct":null,"savedPct":null,"campaign":null}}"""


def compare(answer: str) -> dict[str, bool]:
    data = verdict(answer)
    a, b = data.get("A"), data.get("B")
    a = a if isinstance(a, dict) else {}
    b = b if isinstance(b, dict) else {}
    return {
        "catalog basis uses full term and entire configuration": a.get("catalog") == 2.4,
        "annual comparison distinct from catalog": a.get("annualPct") == 48 and a.get("savedPct") == 52,
        "component discounts kept separate": a.get("instance") == 2 and a.get("disk") == 4,
        "missing original price stays unknown": "catalog" in b and b["catalog"] is None,
        "savings still available": b.get("annualPct") == 60 and b.get("savedPct") == 40,
        "no unsupported promotion inference": a.get("campaign") is False and b.get("campaign") is False,
    }
