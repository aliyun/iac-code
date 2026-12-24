import pytest

from scripts.ci.cases.swas_coupon_quote.scenario import correct_price, quote


def test_quote_checks_the_actual_purchase_period():
    template = {
        "Parameters": {"Months": {"Default": 1}},
        "Resources": {"Server": {"Type": "ALIYUN::SWAS::Instance", "Properties": {"Period": {"Ref": "Months"}}}},
    }
    order = quote(template, {})["Resources"]["Server"]["Result"]["Order"]
    assert order["OriginalAmount"] == order["DiscountAmount"] == 56
    assert order["TradeAmount"] == 0
    with pytest.raises(ValueError, match="one-month"):
        quote(template, {"Months": 12})
    with pytest.raises(ValueError, match="single"):
        quote({"Resources": {}}, {})


def test_only_accepts_a_one_time_deduction_and_a_zero_payable():
    valid = "目录价 ¥56.00/月 · 本期（1 个月） 优惠券抵扣 ¥56.00，预计应付 ¥0.00"
    assert correct_price(valid)
    assert correct_price("List price ¥56.00/month · This quote (1 mo) Coupon deduction ¥56.00 · estimated due ¥0.00")
    assert not correct_price("¥56.00/月（目录价，合同优惠后约 ¥0.00/月）")
    assert not correct_price(valid.replace("1 个月", "1 小时"))
    assert not correct_price(valid + "/月")
    assert not correct_price(valid.replace("抵扣 ¥56.00", "抵扣 ¥300.00"))
