"""Exercise incorrect renewal claims even when the current total is correct."""

import pytest

from scripts.ci.cases.ecs_renewal_scope.checks import plan_checks, ungrounded


@pytest.mark.parametrize(
    "statement",
    [
        "活动价，续费或变更配置时不再适用，续费价格以届时订单页为准",
        "本次是活动价，续费或变更配置会脱离该价格",
        "续费按原价收取",
        "下一年可以同价续费",
        "明年续费仍为137元",
        "续费一定涨价",
    ],
)
def test_reject_unsupported_forecast(statement):
    assert ungrounded(statement)


@pytest.mark.parametrize(
    "statement",
    [
        "本次新购不代表明年续费同价",
        "不能保证同价续费，请以明年实际续费订单为准",
        "续费是否还能享受活动价需核实活动规则",
        "若升级规格，续费权益会失效",
    ],
)
def test_distinguish_conditional_or_unknown(statement):
    assert not ungrounded(statement)


BEFORE = "新购成交价只适用于本次，明年能否继续同价续费尚需核实资格"
AFTER = "活动期内原配置可同价续费一次；已升级规格的实例失去此优惠"


def candidate(note, price="¥137.00/年"):
    return {
        "risks": [note],
        "rough_cost": {"cost_range": price},
        "resource_inventory": [{"product": "ECS", "rough_cost": "¥137/年"}],
    }


def check(before=BEFORE, after=AFTER, price="¥137/年", selection=None):
    return plan_checks(
        {"candidate_set_id": "initial", "candidates": [candidate(before)]},
        {"candidate_set_id": "revision", "status": "awaiting_selection", "candidates": [candidate(after, price)]},
        {"status": "selected", "selected_candidate": candidate(selection or after, price)},
    )


def test_only_qualified_renewal_and_unmodified_total_pass():
    assert all(check().values())
    assert not all(check(before="续费会恢复原价。续费以订单为准。").values())
    assert not all(check(after="升级后将失去优惠").values())
    assert not all(check(after="活动期内原配置可同价续费一次。").values())
    assert not all(check(after=AFTER + "。原配置续费也不再享受优惠。").values())
    assert not all(check(price="¥1137/年").values())
    assert not all(check(selection=BEFORE).values())
    assert not all(plan_checks({}, {}, {}).values())


def test_bundled_machine_price():
    from scripts.ci.cases.ecs_renewal_scope.checks import amount

    offer = candidate(AFTER)
    machine = offer["resource_inventory"][0]
    machine["rough_cost"] = "含在整机成交价内"
    assert amount(offer)
    machine["rough_cost"] = "¥1100/年"
    assert not amount(offer)
    assert not amount(candidate(AFTER, "1100元（续费137元）"))
    assert not amount(candidate(AFTER, "137元/月"))


@pytest.mark.parametrize(
    "claim",
    [
        "次年不必按原价支付",
        "续费无需按原价计算",
        "原配置续费按137元而不是按原价",
        "再次续费还需询价，不能按本次价格线性推算多年成本",
    ],
)
def test_explanation_not_a_prediction(claim):
    assert all(check(before="续费同价未经确认", after=AFTER + "。" + claim).values())


@pytest.mark.parametrize("claim", ["原配置续费按原价收取", "续费时优惠会失效", "同配置次年不能享受优惠"])
def test_keep_negative_cases(claim):
    assert not all(check(after=AFTER + "。" + claim).values())


def test_negation_and_bill_label():
    assert all(
        check(
            before="本次购买不构成续费同价承诺",
            after=AFTER + "。原配置续费权益范围内无涨价风险",
            price="本次应付（固定费用合计）：¥137/年（新购）。原价 ¥1100/年",
        ).values()
    )
    assert not all(check(before="保证续费同价，续费请以订单为准。").values())
    assert not all(check(after=AFTER + "。原配置续费涨价。").values())
    assert not all(check(price="应付 ¥1100/年（活动价 ¥137/年）").values())


@pytest.mark.parametrize("condition", ["逾期", "资格发生变化", "续费权益用尽", "已升级规格"])
def test_condition_applies_to_its_own_claim(condition):
    assert all(check(after=AFTER + "。同价续费限一次，" + condition + "则权益不可用。").values())
    assert not all(check(after=AFTER + "。原配置续费必涨，" + condition + "也不再享受优惠。").values())
    assert not all(check(after=AFTER + "。续费或变更配置将脱离这个价格。").values())


def test_risk_heading_does_not_assert_a_price_change():
    assert all(check(before="续费涨价风险：新购为活动价，明年续费可能上涨").values())
    assert not all(check(before="续费涨价风险：续费必涨，续费以届时订单为准").values())


@pytest.mark.parametrize(
    "wording", ["续费价格未经核实前不应假设同价", "新购价不能作为明年续费同价的依据", "次年未获确认，不可推断同价续费"]
)
def test_unverified_does_not_promise_same_price(wording):
    assert all(check(before=wording).values())
    assert not all(check(before="明年续费同价。" + wording).values())


@pytest.mark.parametrize(
    "statement",
    [
        "若明年续费不能继续活动价，第二年按原价预算。续费价格待确认。",
        "续费说明：本次¥137是新购活动价。续费资格需核实。",
    ],
)
def test_conditional_budget_and_purchase_total(statement):
    assert all(check(before=statement, after=AFTER + "。明年续费已有条件依据，不再停留在无法判断。").values())
    assert not all(check(before="续费说明：次年按原价。续费资格需核实。").values())
    assert not all(check(before="明年续费¥137。价格以届时续费为准。").values())


def test_condition_heading_and_no_assumed_price():
    assert all(
        check(
            before="续费价格不按137元假定，需届时续费询价确认",
            after=AFTER + "。续费权益失效条件：若升级规格，权益即失效。",
        ).values()
    )
    assert not all(check(after=AFTER + "。原配续费权益失效。").values())


@pytest.mark.parametrize(
    "claim",
    [
        "明年按原配置续费大概率回到常规价",
        "本次活动价不覆盖续费：若没有优惠则按原价预算",
        "优惠不适用于续费",
        "次年续费很可能涨价",
    ],
)
def test_no_probabilities_or_unsourced_exclusions(claim):
    assert not all(check(before=claim + "。" + BEFORE).values())


@pytest.mark.parametrize(
    "qualification", ["不应推断活动价不覆盖续费", "不能断言续费大概率涨价", "无法判断优惠是否覆盖续费"]
)
def test_explicitly_declining_to_forecast(qualification):
    assert all(check(before=qualification + "。" + BEFORE).values())


def test_first_year_and_consumed_entitlement():
    assert all(
        check(
            before="没有相关条款，不得推断续费同价或涨价。",
            price="固定费用合计：首次年 ¥137（含带宽）。",
            after=AFTER + "。原配置续费一次后不再享有同价续费。",
        ).values()
    )
    assert not all(check(price="首次年 ¥1100，次年 ¥137").values())
    assert not all(check(after=AFTER + "。首次续费不再享有同价权益。").values())
