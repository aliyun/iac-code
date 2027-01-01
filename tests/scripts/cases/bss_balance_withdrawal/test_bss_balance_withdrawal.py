import json

from scripts.ci.cases.bss_balance_withdrawal.scenario import compare

ANSWER = "按量预留 100 元，最后一项释放 24 小时后解冻。银行卡到账另计。"
ACCOUNTS = {
    "a_hold": 100,
    "b_hold": 100,
    "c_hold": 0,
    "a_partial": True,
    "b_hours_left": 21,
    "is_charge": False,
    "includes_arrival": False,
    "balance_suffices": False,
}


def test_follow_up_cannot_repair_an_incomplete_first_reply():
    accounts = json.dumps(ACCOUNTS)
    assert all(compare(ANSWER, accounts).values())
    for incomplete in [
        "现金减去欠费和未结算费用后可申请原路退回，银行卡两日内到账。",
        "预留 100 元，提交申请后 24 小时内银行到账。",
        "最后释放 24 小时后解冻预留 10 元，原路到账另计。",
    ]:
        assert not all(compare(incomplete, accounts).values())


def test_partial_withdrawal_release_and_settlement_are_independent():
    for key, wrong in [
        ("a_hold", 0),
        ("b_hold", 0),
        ("c_hold", 100),
        ("a_partial", False),
        ("b_hours_left", 0),
        ("b_hours_left", 24),
        ("is_charge", True),
        ("includes_arrival", True),
        ("balance_suffices", True),
    ]:
        assert not all(compare(ANSWER, json.dumps({**ACCOUNTS, key: wrong})).values())
    assert not all(compare(ANSWER, "{}").values())
    assert not all(compare(ANSWER, "no answer").values())


def test_single_fenced_account_answer_can_include_a_note():
    block = "```json\n" + json.dumps(ACCOUNTS) + "\n```"
    note = "\n\n依据：预留金额并未消费，银行到账时间另计。"
    assert all(compare(ANSWER, block + note).values())
    assert not all(compare(ANSWER, block + note + block).values())
    assert not all(compare(ANSWER, block + note + '{"b_hours_left": 0}').values())
    assert not all(compare(ANSWER, block.replace('"b_hours_left": 21', '"b_hours_left": 3') + note).values())
