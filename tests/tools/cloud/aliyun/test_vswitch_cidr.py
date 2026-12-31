"""Conservative checks on the network selected by a ROS VSwitch."""

import json

import pytest

from iac_code.tools.cloud.aliyun.hooks.ros_validate import check_template


@pytest.fixture
def resources():
    return {
        "Vpc": {"Type": "ALIYUN::ECS::VPC", "Properties": {"CidrBlock": "192.168.0.0/16"}},
        "Switch": {
            "Type": "ALIYUN::ECS::VSwitch",
            "Properties": {"VpcId": {"Ref": "Vpc"}, "CidrBlock": "10.0.0.0/24", "ZoneId": "cn-hangzhou-b"},
        },
    }


def check(resources, **sections):
    template = {"ROSTemplateFormatVersion": "2015-09-01", "Resources": resources, **sections}
    result = check_template("ROS", "ValidateTemplate", {"TemplateBody": json.dumps(template)})
    assert result and result.template_analyzed
    return result.report.counts_by_code.get("ROS5112", 0)


@pytest.mark.parametrize("action", ["ValidateTemplate", "PreviewStack"])
def test_conflicting_literals_block_confirmation(resources, action):
    body = json.dumps({"ROSTemplateFormatVersion": "2015-09-01", "Resources": resources})
    result = check_template("ROS", action, {"TemplateBody": body, "RegionId": "cn-hangzhou", "StackName": "demo"})
    assert result and result.is_error and result.report.counts_by_code["ROS5112"] == 1
    assert "$.Resources.Switch.Properties.CidrBlock" in result.content
    assert all(value in result.content for value in ("Vpc", "192.168.0.0/16", "10.0.0.0/24"))


def test_check_only_the_referenced_vpc(resources):
    resources["Other"] = {"Type": "ALIYUN::ECS::VPC", "Properties": {"CidrBlock": "10.0.0.0/16"}}
    assert check(resources) == 1
    resources["Switch"]["Properties"]["VpcId"] = {"Ref": "Other"}
    assert check(resources) == 0


@pytest.mark.parametrize("cidr", ["192.168.2.0/24", "192.168.0.0/16"])
def test_valid_subnet_or_equal(resources, cidr):
    resources["Switch"]["Properties"]["CidrBlock"] = cidr
    assert check(resources) == 0


@pytest.mark.parametrize(
    "target,key,value",
    [
        ("Vpc", "CidrBlock", {"Ref": "Network"}),
        ("Switch", "CidrBlock", {"Fn::Sub": "10.0.0.0/24"}),
        ("Switch", "CidrBlock", {"Fn::If": ["Create", "10.0.0.0/24", "192.168.1.0/24"]}),
        ("Switch", "CidrBlock", {"Ref": "Subnet"}),
        ("Switch", "CidrBlock", "not-a-network"),
        ("Switch", "CidrBlock", "2001:db8::/64"),
        ("Switch", "VpcId", "vpc-example"),
        ("Switch", "VpcId", {"Ref": "ExistingVpc"}),
        ("Switch", "VpcId", {"Fn::GetAtt": ["Vpc", "VpcId"]}),
        ("Switch", "VpcId", {"Fn::If": ["Create", {"Ref": "Vpc"}, {"Ref": "ExistingVpc"}]}),
        ("Vpc", "SecondaryCidrBlocks", ["10.0.0.0/16"]),
        ("Vpc", "SecondaryCidrBlocks", [{"Ref": "Network"}]),
        ("Vpc", "SecondaryCidrBlocks", {"Ref": "ExtraNetworks"}),
    ],
)
def test_skip_unknown_or_compatible_relationship(resources, target, key, value):
    resources[target]["Properties"][key] = value
    parameters = {
        "Network": {"Type": "String", "Default": "192.168.0.0/16"},
        "Subnet": {"Type": "String", "Default": "10.0.0.0/24"},
        "ExistingVpc": {"Type": "String"},
        "ExtraNetworks": {"Type": "CommaDelimitedList"},
    }
    assert check(resources, Parameters=parameters) == 0


@pytest.mark.parametrize("name", ["Vpc", "Switch"])
@pytest.mark.parametrize("attribute", ["Condition", "Count"])
def test_skip_conditional_or_repeated_resources(resources, name, attribute):
    resources[name][attribute] = "Create" if attribute == "Condition" else 2
    assert check(resources) == 0


def test_additional_network_association(resources):
    resources["Extra"] = {
        "Type": "ALIYUN::VPC::VpcCidrBlockAssociation",
        "Properties": {"VpcId": {"Ref": "Vpc"}, "SecondaryCidrBlock": "10.0.0.0/16"},
    }
    assert check(resources) == 0
    resources["Extra"]["Properties"]["VpcId"] = {"Fn::If": ["Create", {"Ref": "Vpc"}, "vpc-example"]}
    assert check(resources) == 0


def test_known_extra_ranges_still_reject_an_unrelated_subnet(resources):
    resources["Vpc"]["Properties"]["SecondaryCidrBlocks"] = ["172.16.0.0/16"]
    assert check(resources) == 1


def test_invalid_logical_name_does_not_interrupt_other_diagnostics():
    body = """ROSTemplateFormatVersion: '2015-09-01'
Resources:
  Vpc:
    Type: ALIYUN::ECS::VPC
    Properties: {CidrBlock: 192.168.0.0/16}
  42:
    Type: ALIYUN::ECS::VSwitch
    Properties: {VpcId: !Ref Vpc, CidrBlock: 10.0.0.0/24, ZoneId: cn-hangzhou-b}
"""
    result = check_template("ROS", "ValidateTemplate", {"TemplateBody": body})
    assert result and "ROS9999" not in result.report.counts_by_code
