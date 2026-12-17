"""Offline acceptance checks: reject the historical error, retain valid variants."""

from scripts.ci.cases.vpc_cidr.checks import inventory, network_checks


def test_original_cross_network_pair_is_rejected():
    result = network_checks(inventory("网段 192.168.0.0/16", "10.0.0.0/24，任一可用区"))
    assert result["explicit IPv4 CIDRs exercise the original relationship"]
    assert not result["each switch belongs to the stated parent network"]


def test_main_and_associated_secondary_cidr_are_accepted():
    assert all(
        network_checks(
            inventory("主网段 192.168.0.0/16，已关联附加网段 10.0.0.0/16", "192.168.1.0/24", "10.0.1.0/24")
        ).values()
    )
    assert all(network_checks(inventory("192.168.0.0/24", "192.168.0.0/24")).values())


def test_overlapping_children_and_invalid_network_addresses_are_rejected():
    assert not all(network_checks(inventory("10.0.0.0/16", "10.0.1.0/24", "10.0.1.0/25")).values())
    assert not all(network_checks(inventory("10.0.0.0/16", "10.0.1.7/24")).values())


def test_parent_references_in_switch_prose_are_not_extra_child_networks():
    assert all(
        network_checks(
            inventory("VPC 网段 192.168.0.0/24", "交换机网段 192.168.0.0/25，落在 VPC 192.168.0.0/24 内")
        ).values()
    )
    assert all(network_checks(inventory("10.0.0.0/16", "10.0.1.0/24；网段仍为 10.0.1.0/24")).values())
    assert not all(network_checks(inventory("192.168.0.0/16", "10.0.0.0/24，归属 VPC 192.168.0.0/16")).values())
    assert not all(
        network_checks(inventory("10.0.0.0/16", "10.0.1.0/24 或 10.0.2.0/24，属于 VPC 10.0.0.0/16")).values()
    )


def test_missing_network_details_are_unexercised_instead_of_vacuously_passing():
    assert not all(network_checks(inventory("新建 VPC", "新建交换机")).values())
    assert not all(network_checks([]).values())


def test_required_products_identify_networks_without_optional_resource_type():
    items = [
        {"product": "VPC", "recommended_spec": "10.0.0.0/16"},
        {"product": "VSwitch", "recommended_spec": "10.0.1.0/24"},
    ]
    assert all(network_checks(items).values())
    items[0]["resource_type"] = "ALIYUN::VPC::Vpc"
    items[1]["resource_type"] = "ALIYUN::VPC::VSwitch"
    assert all(network_checks(items).values())
    items[1]["recommended_spec"] = "192.168.1.0/24"
    assert not all(network_checks(items).values())


def test_explicit_cidrs_in_purpose_are_checked_with_recommended_specs():
    items = [
        {"product": "VPC", "purpose": "网段 172.16.0.0/16", "recommended_spec": "新建专有网络"},
        {"product": "VSwitch", "purpose": "ECS 子网 172.16.0.0/24", "recommended_spec": "地域内可用区"},
    ]
    assert all(network_checks(items).values())
    items[1]["purpose"] = "ECS 子网 192.168.0.0/24"
    assert not all(network_checks(items).values())
