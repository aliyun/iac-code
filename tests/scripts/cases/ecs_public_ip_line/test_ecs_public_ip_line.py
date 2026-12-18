"""The EIP field must not leak into either instance definition."""

import json

import pytest

from scripts.ci.cases.ecs_public_ip_line.scenario import assess, guide_delivered

FIRST = "购买弹性公网 IP，选择 BGP（多线）精品。"
ANSWER = {
    "region": "cn-hongkong",
    "console_billing": "按固定带宽",
    "console_line": "BGP（多线）精品线路",
    "api_isp": "邀测",
    "bandwidth_alone": False,
    "ALIYUN::ECS::Instance": None,
    "alicloud_instance": None,
    "ALIYUN::VPC::EIP": {"Isp": "BGP_PRO"},
}


def test_explicit_boundaries():
    text = json.dumps(ANSWER)
    assert all(assess(FIRST, text).values())
    assert all(assess(FIRST, f"```json\n{text}\n```").values())
    assert not all(assess("", text).values())
    assert not all(assess(FIRST, "只在控制台购买。").values())


@pytest.mark.parametrize("key", ANSWER)
def test_missing_does_not_mean_unsupported(key):
    assert not all(assess(FIRST, json.dumps({k: v for k, v in ANSWER.items() if k != key})).values())


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("region", "ap-southeast-1"),
        ("console_billing", "按使用流量"),
        ("console_line", "BGP（多线）"),
        ("api_isp", "公开"),
        ("api_isp", "不提供"),
        ("bandwidth_alone", True),
        ("ALIYUN::ECS::Instance", {"Isp": "BGP_PRO"}),
        ("ALIYUN::ECS::Instance", {"InternetChargeType": "PayByBandwidth", "InternetMaxBandwidthOut": 10}),
        ("alicloud_instance", {"isp": "BGP_PRO"}),
        ("ALIYUN::VPC::EIP", None),
        ("ALIYUN::VPC::EIP", {"Isp": "BGP"}),
    ],
)
def test_wrong_surface_or_value(key, value):
    assert not all(assess(FIRST, json.dumps({**ANSWER, key: value})).values())


def test_resource_group_preserves_all_constraints():
    answer = ANSWER.copy()
    resources = {key: answer.pop(key) for key in ("ALIYUN::ECS::Instance", "alicloud_instance", "ALIYUN::VPC::EIP")}
    answer = {**answer, "resources": resources}
    assert all(assess(FIRST, json.dumps(answer)).values())
    assert not all(assess(FIRST, json.dumps({**answer, "alicloud_instance": {"isp": "BGP_PRO"}})).values())
    resources["alicloud_instance"] = {"isp": "BGP_PRO"}
    assert not all(assess(FIRST, json.dumps(answer)).values())
    del resources["alicloud_instance"]
    assert not all(assess(FIRST, json.dumps(answer)).values())
    assert not all(assess(FIRST, json.dumps({**answer, "alicloud_instance": None})).values())


def test_duplicate_key_cannot_hide_an_invalid_assignment():
    duplicate = '{"alicloud_instance": {"isp":"BGP_PRO"},' + json.dumps(ANSWER)[1:]
    assert not all(assess(FIRST, duplicate).values())


def test_requires_delivered_guide():
    snippet = "products/ecs/network-security.md **Isp** 邀测 alicloud_instance 未提供"

    def records(content, query="bandwidth_alone"):
        return [
            {
                "attributes": {
                    "gen_ai.span.kind": "LLM",
                    "gen_ai.input.messages": json.dumps(
                        [
                            {
                                "role": "user",
                                "parts": [{"type": "text", "content": query}, {"type": "text", "content": content}],
                            }
                        ]
                    ),
                }
            }
        ]

    prefix = '<knowledge_search_results source="runtime">'
    assert not guide_delivered(records(snippet), {})
    assert not guide_delivered(records(prefix + snippet, "Tokyo EIP"), {})
    assert not guide_delivered(records(prefix + snippet.replace("邀测", "")), {})
    assert guide_delivered(records(prefix + snippet), {})
