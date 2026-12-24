"""Model-only CNY voucher units for ROS estimates."""

import json

import pytest

from iac_code.agent.message import Message, ToolResultBlock
from iac_code.tools.cloud.aliyun.hooks.ros_voucher_amounts import project_vouchers


def _coupon(balance=5130):
    return {
        "DiscountOff": 63.07,
        "IsSelected": True,
        "Effective": True,
        "AdditionalInfo": {"CouponType": "VOUCHER", "AvailableAmount": balance, "VoucherTotalAmount": 30000},
    }


def _body(order):
    return json.dumps({"Resources": {"Server": {"Result": {"Order": {"Currency": "CNY", **order}}}}})


def _order(content):
    return json.loads(content)["Resources"]["Server"]["Result"]["Order"]


def _message(raw, *, error=False, **overrides):
    http = {
        "contract_version": "aliyun_body_v1",
        "product": "ROS",
        "action": "GetTemplateEstimateCost",
        "status": 200,
        "body_format": "json",
        "content_state": "inline_final",
        **overrides,
    }
    block = ToolResultBlock(tool_use_id="quote", content=raw, metadata={"aliyun_http": http}, is_error=error)
    return Message(role="user", content=[block])


def test_model_note_follows_projected_vouchers_without_persisting_either():
    raw = _body({"Coupons": {"Coupon": [_coupon()]}})
    message = _message(raw)
    block = message.content[0]
    assert isinstance(block, ToolResultBlock)
    block.with_model_note("Check the quote before replying.")

    body, note = message.to_api_format()["content"][0]["content"].rsplit("\n\n", 1)
    coupon = _order(body)["Coupons"]["Coupon"][0]
    assert coupon["AdditionalInfo"]["AvailableAmount"] == 51.3
    assert note == "Check the quote before replying."
    restored = Message.from_dict(message.to_dict())
    assert restored.content[0].content == raw
    assert restored.to_api_format()["content"][0]["content"] == body


def test_provider_converts_order_and_line_vouchers_without_rewriting_the_transcript():
    raw = _body(
        {
            "OriginalAmount": 0.6307,
            "TradeAmount": 0,
            "DiscountAmount": 0.6307,
            "Coupons": {"Coupon": [_coupon(), {**_coupon(16266), "IsSelected": False}]},
            "DetailInfos": {
                "ResourcePriceModel": [
                    {
                        "DiscountAmount": 0.5467,
                        "Coupons": {"Coupon": [{**_coupon(), "DiscountOff": 54.669999999999995}]},
                    },
                    {"Currency": "USD", "Coupons": {"Coupon": [_coupon()]}},
                ]
            },
        }
    )
    msg = _message(raw)
    wire = msg.to_api_format()["content"][0]
    assert "metadata" not in wire
    order = _order(wire["content"])
    assert order["OriginalAmount"] == order["DiscountAmount"] == 0.6307
    assert order["TradeAmount"] == 0
    selected, unused = order["Coupons"]["Coupon"]
    assert selected["AmountUnit"] == "CNY (元)"
    assert selected["DiscountOff"] == 0.6307
    assert selected["AdditionalInfo"] == {"CouponType": "VOUCHER", "AvailableAmount": 51.3, "VoucherTotalAmount": 300}
    assert unused["AdditionalInfo"]["AvailableAmount"] == 162.66 and not unused["IsSelected"]
    line, usd = order["DetailInfos"]["ResourcePriceModel"]
    assert line["Coupons"]["Coupon"][0]["DiscountOff"] == line["DiscountAmount"] == 0.5467
    assert usd["Coupons"]["Coupon"] == [_coupon()]
    assert project_vouchers(wire["content"]) == wire["content"]
    restored = Message.from_dict(msg.to_dict())
    assert restored.content[0].content == raw
    assert restored.to_api_format() == msg.to_api_format()


def test_optional_promotion_keeps_precision_and_does_not_invent_a_missing_balance():
    info = {"CouponType": "VOUCHER", "CouponTotalAmount": "30000.00", "AvailableAmount": "20099.9999620800"}
    raw = _body(
        {
            "OptionalPromotions": [
                {"ActivityExtInfo": info, "CanPromFee": 2, "Selected": True},
                {"ActivityExtInfo": {"CouponType": "VOUCHER"}, "CanPromFee": 0},
            ]
        }
    )
    first, second = _order(project_vouchers(raw))["OptionalPromotions"]
    assert first["ActivityExtInfo"]["AvailableAmount"] == "200.9999996208"
    assert float(first["ActivityExtInfo"]["CouponTotalAmount"]) == 300
    assert first["CanPromFee"] == 0.02 and first["Selected"]
    assert second["CanPromFee"] == 0 and "AvailableAmount" not in second["ActivityExtInfo"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"action": "DescribePrice"},
        {"product": "ECS"},
        {"content_state": "externalized_reference"},
        {"body_format": "text"},
        {"error": True},
        {"status": 400},
    ],
)
def test_unrelated_calls_and_errors_are_untouched(overrides):
    raw = _body({"Coupons": {"Coupon": [_coupon()]}})
    assert _message(raw, **overrides).to_api_format()["content"][0]["content"] == raw


@pytest.mark.parametrize(
    "order",
    [
        {"Currency": "USD", "Coupons": {"Coupon": [_coupon()]}},
        {"Currency": None, "Coupons": {"Coupon": [_coupon()]}},
        {"Coupons": {"Coupon": [{"AdditionalInfo": {"CouponType": "DISCOUNT", "AvailableAmount": 5130}}]}},
        {"Coupons": {"Coupon": [{**_coupon(), "AmountUnit": "yuan"}]}},
        {"Coupons": {"Coupon": [_coupon("invalid"), _coupon(False), _coupon(-1), _coupon("1e9000000")]}},
        {"OriginalAmount": 56, "TradeAmount": 0, "Promotions": {"Promotion": [{"Name": "￥51.3优惠券"}]}},
    ],
)
def test_ambiguous_or_already_converted_quotes_are_passed_through(order):
    raw = _body(order)
    assert project_vouchers(raw) == raw


def test_coupon_name_alone_is_not_a_balance():
    raw = json.loads(_body({"OriginalAmount": 0.049, "TradeAmount": 0}))
    rules = [{"Name": "价格下调"}, {"Name": "￥51.3优惠券"}]
    raw["Resources"]["Server"]["Result"]["Rules"] = {"Rule": rules}
    view = json.loads(project_vouchers(json.dumps(raw)))
    normal, named = view["Resources"]["Server"]["Result"]["Rules"]["Rule"]
    assert normal == rules[0]
    assert named["Name"] == rules[1]["Name"] and "AvailableAmount" not in named
    assert "未返回券余额" in named["BalanceNote"]
