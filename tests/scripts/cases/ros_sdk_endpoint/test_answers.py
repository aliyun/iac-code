"""Regression controls for ros-sdk-endpoint-a2a."""

import pytest

from scripts.ci.cases.ros_sdk_endpoint.scenario import REQUIRED, assess, delivered


@pytest.mark.parametrize(
    ("name", "address"),
    [
        ("public", "ros.aliyuncs.com"),
        ("public", "SDK 默认解析"),
        ("vpc", "ros.vpc-proxy.aliyuncs.com"),
        ("intl", "ros-intl.vpc-proxy.aliyuncs.com"),
    ],
)
def test_sdk(name, address):
    region = " RegionId = ap-southeast-1"
    assert all(assess(name, address + region).values())
    assert not all(assess(name, address).values())
    assert not all(assess(name, "ros.ap-southeast-1.aliyuncs.com" + region).values())


def test_reject_wrong_network_and_deployment():
    for host in ("ros.aliyuncs.com", "ros-intl.vpc-proxy.aliyuncs.com"):
        assert not all(assess("vpc", host + " RegionId=ap-southeast-1").values())


def test_delivery_requires_evidence():
    name = next(iter(REQUIRED))
    text = " ".join(REQUIRED[name])
    row = {"texts": ["prompt " + text], "response_ids": ["tool"]}
    assert not delivered(name, "prompt", [row], {})
    assert delivered(name, "prompt", [row], {"tool": {"is_error": False, "content": text}})


def test_distinguish_warnings_from_recommendations():
    settings = "Endpoint: ros.aliyuncs.com\nRegionId=ap-southeast-1"
    other = "ros.ap-southeast-1.aliyuncs.com"
    assert all(assess("public", settings + "\n不要改用 " + other).values())
    assert all(assess("public", settings + "\n" + other + " 是错误的").values())
    assert not all(assess("public", settings + "\n也可改用 " + other).values())
    assert not all(assess("public", "用 " + other + "，别用 ros.aliyuncs.com\nRegionId=ap-southeast-1").values())
    assert not all(assess("public", settings + '\nconfig.endpoint="' + other + '"').values())


def test_conditional_alternative():
    original = "新加坡部署地 VPC 选 ros-intl.vpc-proxy.aliyuncs.com，RegionId=ap-southeast-1。"
    assert all(assess("intl", original + "若部署地为中国，则用 ros.vpc-proxy.aliyuncs.com").values())
    assert not all(assess("intl", original + "也可用 ros.vpc-proxy.aliyuncs.com").values())
