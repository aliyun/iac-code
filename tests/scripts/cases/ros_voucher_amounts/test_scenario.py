from scripts.ci.cases.ros_voucher_amounts.scenario import evaluate, quotes


def test_check_rejects_fen_unselected_vouchers_and_balance_reuse():
    first = {"hourly": 0.7977, "balance": 51.3, "face": 300, "deduction": 0.6307, "hours": 64.31}
    second = {"hourly": 0.049, "balance": None}
    assert all(evaluate(first, second).values())
    for change in ({"balance": 5130}, {"balance": 162.66}, {"face": 30000}, {"deduction": 63.07}):
        assert not all(evaluate({**first, **change}, second).values())
    assert not all(evaluate(first, {**second, "balance": 51.3}).values())
    assert not all(evaluate({**first, "hours": 6430}, second).values())


def test_replay_uses_independent_responses():
    initial, later = quotes()
    assert (
        initial["Resources"]["Ecs"]["Result"]["Order"]["Coupons"]["Coupon"][0]["AdditionalInfo"]["AvailableAmount"]
        == 5130
    )
    assert "Coupons" not in later["Resources"]["Alb"]["Result"]["Order"]
