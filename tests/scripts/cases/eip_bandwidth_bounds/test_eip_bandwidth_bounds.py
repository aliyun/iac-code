import json

import pytest

from scripts.ci.cases.eip_bandwidth_bounds.scenario import accepts, guide_delivered, inspect_template


def example(mode, maximum):
    return {
        "Parameters": {
            "Peak": {
                "Type": "Number",
                "Default": 200 if mode == "PayByTraffic" else 5,
                "MinValue": 1,
                "MaxValue": maximum,
            },
        },
        "Resources": {
            "Ip": {
                "Type": "ALIYUN::VPC::EIP",
                "Properties": {"Isp": "BGP_PRO", "InternetChargeType": mode, "Bandwidth": {"Ref": "Peak"}},
            }
        },
    }


@pytest.mark.parametrize(
    ("mode", "maximum", "valid"),
    [
        ("PayByTraffic", 200, True),
        ("PayByTraffic", 1000, False),
        ("PayByTraffic", 201, False),
        ("PayByBandwidth", 200, False),
        ("PayByBandwidth", 500, True),
        ("PayByBandwidth", 1000, False),
    ],
)
def test_bounds_are_specific_to_billing_mode(mode, maximum, valid):
    assert all(inspect_template(example(mode, maximum), mode).values()) is valid


@pytest.mark.parametrize(
    ("value", "traffic", "fixed"),
    [
        (0, False, False),
        (1, True, True),
        (200, True, True),
        (201, False, True),
        (500, False, True),
        (501, False, False),
        (1000, False, False),
    ],
)
def test_input_boundaries(value, traffic, fixed):
    for mode, maximum, expected in (("PayByTraffic", 200, traffic), ("PayByBandwidth", 500, fixed)):
        assert accepts(example(mode, maximum)["Parameters"]["Peak"], value) is expected


@pytest.mark.parametrize(
    "override",
    [
        {"Bandwidth": 200},
        {"Bandwidth": {"Ref": "Other"}},
        {"InstanceChargeType": "Prepaid"},
        {"InternetChargeType": "PayByBandwidth"},
        {"Isp": "BGP"},
    ],
)
def test_parameter_must_control_the_right_product(override):
    doc = example("PayByTraffic", 200)
    doc["Resources"]["Ip"]["Properties"].update(override)
    assert not all(inspect_template(doc, "PayByTraffic").values())


def test_unconstrained_or_incomplete_input_is_not_valid():
    doc = example("PayByTraffic", 200)
    param = doc["Parameters"]["Peak"]
    del param["MaxValue"]
    assert not all(inspect_template(doc, "PayByTraffic").values())
    param["AllowedValues"] = [1, 200]
    assert not all(inspect_template(doc, "PayByTraffic").values())
    param["AllowedValues"] = list(range(1, 201))
    assert all(inspect_template(doc, "PayByTraffic").values())


@pytest.mark.parametrize("charge", ["PostPaid", "Postpaid", "PayAsYouGo", "PayOnDemand"])
def test_ros_postpaid_spellings(charge):
    doc = example("PayByTraffic", 200)
    doc["Resources"]["Ip"]["Properties"]["InstanceChargeType"] = charge
    assert all(inspect_template(doc, "PayByTraffic").values())


def test_allowed_values_cannot_add_an_unchecked_outlier():
    doc = example("PayByTraffic", 200)
    param = doc["Parameters"]["Peak"]
    del param["MaxValue"]
    param["AllowedValues"] = [*range(1, 201), 255]
    assert not all(inspect_template(doc, "PayByTraffic").values())


def test_require_both_limits_in_context():
    parts = [{"type": "tool_call_response", "id": "read"}]
    records = [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": parts}])}}]
    info = {"is_error": False, "content": "products/vpc/public-network-billing.md 1–200"}
    assert not guide_delivered(records, {"read": info})
    info["content"] += " 1–500"
    assert guide_delivered(records, {"read": info})
