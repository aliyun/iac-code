"""Ensure the Step 2 regression tests the connected subnet and final parameter values."""

import pytest

from scripts.ci.cases.vpc_cidr_step2.scenario import fixture, network_matches


@pytest.fixture
def template():
    return {
        "Resources": {
            "Server": {"Type": "ALIYUN::ECS::Instance", "Properties": {"VSwitchId": {"Ref": "Switch"}}},
            "Switch": {
                "Type": "ALIYUN::ECS::VSwitch",
                "Properties": {"VpcId": {"Ref": "Network"}, "CidrBlock": "10.0.0.0/24"},
            },
            "Network": {"Type": "ALIYUN::ECS::VPC", "Properties": {"CidrBlock": "192.168.0.0/16"}},
            "Other": {"Type": "ALIYUN::ECS::VPC", "Properties": {"CidrBlock": "10.0.0.0/16"}},
        }
    }


def test_selected_offer_retains_original_conflict():
    seed = fixture()
    assert "prompt" not in seed
    selection = seed["context"]["solution_selection"]
    selected = selection["candidates"][selection["selected_candidate_index"]]
    assert selected == selection["selected_candidate"]
    specs = {row["product"]: row["recommended_spec"] for row in selected["resource_inventory"]}
    assert "64 GiB" in specs["ECS"] and "192.168.0.0/16" in specs["VPC"] and "10.0.0.0/24" in specs["VSwitch"]


def test_wrong_vpc_or_missing_link_does_not_pass(template):
    assert not network_matches(template, {})
    props = template["Resources"]["Switch"]["Properties"]
    props["CidrBlock"] = "192.168.0.0/24"
    assert network_matches(template, {})
    del template["Resources"]["Server"]["Properties"]["VSwitchId"]
    assert not network_matches(template, {})


def test_final_parameter_overrides_default(template):
    template["Parameters"] = {"Subnet": {"Type": "String", "Default": "192.168.1.0/24"}}
    template["Resources"]["Switch"]["Properties"]["CidrBlock"] = {"Ref": "Subnet"}
    assert network_matches(template, {})
    assert not network_matches(template, {"Subnet": "10.0.0.0/24"})


def test_secondary_network_and_getatt(template):
    template["Resources"]["Network"]["Properties"]["SecondaryCidrBlocks"] = ["10.0.0.0/16"]
    props = template["Resources"]["Switch"]["Properties"]
    props["VpcId"] = {"Fn::GetAtt": ["Network", "VpcId"]}
    assert network_matches(template, {})
    props["VpcId"] = {"Fn::GetAtt": "Network.CidrBlock"}
    assert not network_matches(template, {})
