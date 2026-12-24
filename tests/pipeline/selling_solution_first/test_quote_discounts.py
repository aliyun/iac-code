"""Step2 uses the quoted period and applied promotions, never just the difference in amounts."""

import pytest

from iac_code.pipeline.selling_solution_first.hooks.materialize_selected_candidate import _quote_projection


def _resource(order, **period):
    return {"Result": {"Order": order, "OrderSupplement": period or {"PeriodUnit": "Month", "Period": 1}}}


def _project(**resources):
    return _quote_projection({"result": {"Resources": resources}})


@pytest.mark.parametrize(
    ("selected", "effective", "payable", "detail"),
    [
        (True, True, 0, "Coupon deduction ¥56.00 · estimated due ¥0.00"),
        ("true", "true", 12, "Coupon deduction ¥44.00 · estimated due ¥12.00"),
        (False, True, 12, "Estimated due ¥12.00"),
        (True, "false", 12, "Estimated due ¥12.00"),
    ],
)
def test_only_applied_voucher_explains_this_months_difference(selected, effective, payable, detail):
    promo = {
        "ActivityCategory": "youhui_quan",
        "Selected": selected,
        "Effective": effective,
        "ActivityExtInfo": {"IsContractActivity": "false"},
    }
    cost = _project(Server=_resource({"OriginalAmount": 56, "TradeAmount": payable, "OptionalPromotions": [promo]}))
    assert (
        cost["monthly_estimate"]
        == cost["resources"][0]["cost"]
        == "List price ¥56.00/month · This quote (1 mo) " + detail
    )


def test_hourly_coupon_is_not_multiplied_by_720_and_preserves_subcent_amounts():
    ecs = {
        "OriginalAmount": "0.12316",
        "TradeAmount": 0,
        "Coupons": {"Coupon": [{"IsSelected": True, "Effective": True}]},
        "IsContractPromotion": "false",
    }
    eip = {"OriginalAmount": "0.03", "TradeAmount": "0.03"}
    cost = _project(Ecs=_resource(ecs, PriceUnit="/Hour"), Eip=_resource(eip, PriceUnit="Hour"))
    assert cost["monthly_estimate"] == (
        "List price ¥110.28/month · This quote (1 h) Coupon deduction ¥0.12316 · estimated due ¥0.03"
    )
    assert cost["resources"][0]["cost"].endswith("Coupon deduction ¥0.12316 · estimated due ¥0.00")
    assert cost["resources"][1]["cost"] == "¥21.60/month"


@pytest.mark.parametrize("other", [{"IsContractPromotion": True}, {"Promotions": {"Promotion": [{"Id": 1}]}}])
def test_stacked_discounts_do_not_attribute_the_entire_difference_to_the_voucher(other):
    order = {
        "OriginalAmount": 120,
        "TradeAmount": 24,
        "Coupons": {"Coupon": [{"IsSelected": True, "Effective": True}]},
        **other,
    }
    cost = _project(Server=_resource(order, PeriodUnit="Month", Period=3))
    assert cost["monthly_estimate"] == (
        "List price ¥40.00/month · This quote (3 mo) Estimated due after coupon and other discounts ¥24.00"
    )


def test_coupon_without_list_price_does_not_imply_a_free_month():
    order = {"TradeAmount": 0, "Coupons": {"Coupon": [{"IsSelected": True, "Effective": True}]}}
    cost = _project(Server=_resource(order, PriceUnit="/Hour"))
    assert "This quote (1 h)" in cost["monthly_estimate"]
    assert cost["monthly_estimate"].endswith("¥0.00")
    assert "/month" not in cost["monthly_estimate"]
