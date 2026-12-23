import pytest

from scripts.ci.cases.redis_monthly_quote.scenario import evaluate, quote, replay_original_requests


@pytest.mark.asyncio
async def test_original_requests_reach_the_public_tool_with_a_fake_transport():
    assert all((await replay_original_requests()).values())


def test_fixture_distinguishes_order_and_module_amounts():
    params = {"RegionId": "cn-beijing", "InstanceClass": "redis.master.stand.default", "Period": 1}
    usage = quote(params)
    assert usage["Order"]["OriginalAmount"] == 0.71
    assert usage["SubOrders"]["SubOrder"][0]["ModuleInstance"]["ModuleInstance"][0]["PayFee"] == 71
    assert quote({**params, "Period": 12}) == usage
    assert quote({**params, "ChargeType": "PrePaid", "Quantity": 2})["Order"]["OriginalAmount"] == 680
    with pytest.raises(ValueError, match="Quantity"):
        quote({**params, "Instances": "1"})


def test_correct_numbers_alone_do_not_prove_a_subscription_quote():
    request = {"OrderType": "BUY", "ChargeType": "PrePaid", "Period": "1"}
    first = {"unit": 340, "redis": 680}
    merged = {"ecs": 1000, "rds": 200, "redis": 680, "monthly": 1880, "annual": 22560}
    assert all(evaluate([request], first, merged).values())
    assert not all(evaluate([], first, merged).values())
    assert not all(evaluate([{"OrderType": "BUY", "Period": "1"}], first, merged).values())
    assert not all(evaluate([request], {"unit": 71, "redis": 142}, merged).values())
    assert not all(evaluate([request], first, {**merged, "redis": 142}).values())
    assert not all(evaluate([request], first, {**merged, "monthly": 1342}).values())
    assert not all(evaluate([request], first, {"redis": 680, "monthly": 680, "annual": 8160}).values())
