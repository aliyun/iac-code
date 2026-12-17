"""Check the network relationship actually shown in the candidate inventory."""

from __future__ import annotations

import ipaddress
import re
from typing import Any

CIDR = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}/\d{1,2}(?!\d)")


def cidrs(spec: str) -> list[ipaddress.IPv4Network]:
    return [ipaddress.IPv4Network(value) for value in CIDR.findall(spec)]


def description(resource: dict[str, Any]) -> str:
    # Both fields are presented in candidate details. A network is explicit even
    # when the model puts its CIDR in purpose and its zone in recommended_spec.
    return " ".join(str(resource.get(key, "")) for key in ("purpose", "recommended_spec"))


def network_checks(inventory: list[dict[str, Any]]) -> dict[str, bool]:
    # show_candidate_detail requires product; resource_type is optional planning
    # metadata, not a generated ROS template's Type. Do not require that optional
    # field to exercise a relationship already explicit in the product/spec.
    vpcs = [r for r in inventory if str(r.get("product", "")).casefold() in {"vpc", "专有网络"}
            or r.get("resource_type") == "ALIYUN::ECS::VPC"]
    switches = [r for r in inventory if str(r.get("product", "")).casefold() in {"vswitch", "交换机"}
                or r.get("resource_type") == "ALIYUN::ECS::VSwitch"]
    checks = {"single parent VPC and child switches identified": len(vpcs) == 1 and bool(switches),
              "explicit IPv4 CIDRs exercise the original relationship": False,
              "each switch belongs to the stated parent network": False,
              "child switch networks do not overlap": False}
    if not checks["single parent VPC and child switches identified"]:
        return checks
    try:
        parents = cidrs(description(vpcs[0]))
        children = []
        for switch in switches:
            group = list(dict.fromkeys(cidrs(description(switch))))
            if len(group) > 1:
                # Candidate prose can repeat its already identified parent's CIDR
                # ("subnet 10.0.1.0/24, belongs to VPC 10.0.0.0/16"). That
                # reference is not another switch. Multiple child CIDRs remain
                # ambiguous and must not be silently accepted.
                group = [network for network in group if network not in parents]
            children.append(group)
    except ValueError:
        return checks
    if not parents or not all(len(group) == 1 for group in children):
        return checks
    checks["explicit IPv4 CIDRs exercise the original relationship"] = True
    subnets = [group[0] for group in children]
    checks["each switch belongs to the stated parent network"] = all(
        any(child.subnet_of(parent) for parent in parents) for child in subnets
    )
    checks["child switch networks do not overlap"] = not any(
        left.overlaps(right) for index, left in enumerate(subnets) for right in subnets[index + 1:]
    )
    return checks


def inventory(vpc: str, *switches: str) -> list[dict[str, str]]:
    return [{"resource_type": "ALIYUN::ECS::VPC", "recommended_spec": vpc}] + [
        {"resource_type": "ALIYUN::ECS::VSwitch", "recommended_spec": spec} for spec in switches
    ]
