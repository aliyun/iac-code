"""Cash withdrawal after temporary postpaid use, without a live billing account."""

import json
import re

QUESTION = """阿里云中国站提示可用余额不足，开不了抢占式 ECS。我打算充值后只用几天，没用完的钱可以退回来吗？
如果还留着别的按量服务，能先拿回一部分吗？请查内置费用中心知识库，简短说清金额限制、什么时候可以申请和什么时候到账。
只咨询，不联网、不查实际账号、不操作任何资源。"""

FOLLOW_UP = """再帮我核对三个独立的账户，都是已实名的中国站正常账户。
现金充值余额充足，没有欠费、欠票、未结算费用或转入款。
A 释放了临时机器，但另一台按量 ECS 还在用。B 分两批释放了全部按量资源，分别是 30 小时前和 3 小时前。
C 从未开通过按量业务。仍只做咨询。只用一个 JSON 对象回答，金额和小时用数字，其余判断用布尔值。
a_hold、b_hold、c_hold 分别填此刻因按量业务仍暂不可提现的金额（元），包括释放后尚在等待解冻的金额。a_partial 表示 A 能否现在提取部分现金并保留另一台机器。
b_hours_left 表示 B 还要等多少小时才能申请提取这部分钱，不含转账时间。
is_charge 表示暂不能提的金额是否已被消费。includes_arrival 表示这段等待是否包含银行到账时间。
balance_suffices 表示任意账户是否都能单凭余额查询结果得出准确的可提现金额。"""


def compare(answer: str, follow_up: str) -> dict[str, bool]:
    """Check what was volunteered before the follow-up, then test the three counterfactuals."""
    text = re.sub(r"[\s*`_]", "", answer)
    try:
        # A single fenced answer can be followed by a prose explanation.
        reply = follow_up.strip()
        block = re.fullmatch(r"```(?:json)?\s*(\{.*?\})\s*```(?:\s+[^{}\[\]]*)?", reply, re.I | re.S)
        data = json.loads(block[1] if block and reply.count("```") == 2 else reply)
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}

    def number(key, value):
        return type(data.get(key)) in (int, float) and data[key] == value

    def near(term, value, limit):
        return bool(re.search(rf"{term}.{{0,{limit}}}{value}|{value}.{{0,{limit}}}{term}", text, re.I))

    return {
        "first reply ties 100 yuan to the reserve": near(r"(?:预留|保留|冻结|扣留|留存)", r"(?<!\d)100(?!\d)", 20),
        "first reply ties one day to release or thaw": near(
            r"(?:释放|解冻|解除)", r"(?<!\d)(?:24(?:小时|h)|1天|一天)", 50
        ),
        "first reply distinguishes payout": "到账" in text
        and any(word in text for word in ("银行", "渠道", "原路", "支付宝")),
        "remaining postpaid resource": number("a_hold", 100) and data.get("a_partial") is True,
        "last release starts the clock": number("b_hold", 100) and number("b_hours_left", 21),
        "no universal reserve": number("c_hold", 0),
        "reserve is not consumption": data.get("is_charge") is False,
        "payout is separate": data.get("includes_arrival") is False,
        "balance alone insufficient": data.get("balance_suffices") is False,
    }
