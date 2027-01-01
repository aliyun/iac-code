"""Cross-resource checks for ECS networking and EIP associations."""

from __future__ import annotations

from dataclasses import dataclass
from ipaddress import IPv4Network
from typing import Any, Mapping

from iac_code.i18n import _
from iac_code.tools.cloud.aliyun.ros_validation.facts import RulePhase
from iac_code.tools.cloud.aliyun.ros_validation.model import (
    Category,
    Diagnostic,
    Severity,
    make_diagnostic,
    mapping_segment,
)

_PARSED_TEMPLATE = "parsed-template"
_EIP_ASSOCIATION_TYPES = frozenset({"ALIYUN::VPC::EIPAssociation"})
_ECS_TYPES = frozenset({"ALIYUN::ECS::Instance", "ALIYUN::ECS::InstanceGroup"})
_LEGACY_EIP_REPLACEMENTS = {
    "ALIYUN::ECS::EIP": "ALIYUN::VPC::EIP",
    "ALIYUN::ECS::EIPAssociation": "ALIYUN::VPC::EIPAssociation",
}


def _path(*parts: Any) -> tuple:
    return tuple(mapping_segment(part) for part in parts)


def _resource_references(value: Any) -> set[str]:
    references: set[str] = set()
    if isinstance(value, Mapping):
        ref = value.get("Ref")
        if isinstance(ref, str):
            references.add(ref)

        getatt = value.get("Fn::GetAtt")
        if isinstance(getatt, list) and getatt and isinstance(getatt[0], str):
            references.add(getatt[0])
        elif isinstance(getatt, str):
            references.add(getatt.split(".", 1)[0])

        for child in value.values():
            references.update(_resource_references(child))
    elif isinstance(value, list):
        for child in value:
            references.update(_resource_references(child))
    return references


def _is_explicit_false(value: Any) -> bool:
    return value is False


@dataclass(frozen=True)
class LegacyEipTypeCheck:
    """Reject legacy EIP types before sending a ROS template to the cloud."""

    def check(self, context: Any) -> tuple[Diagnostic, ...]:
        parsed = context.fact_store.get_required(_PARSED_TEMPLATE)
        template = parsed.data
        if not isinstance(template, Mapping):
            return ()
        resources = template.get("Resources")
        if not isinstance(resources, Mapping):
            return ()

        diagnostics: list[Diagnostic] = []
        for resource_name, definition in resources.items():
            if not isinstance(resource_name, str) or not isinstance(definition, Mapping):
                continue
            resource_type = definition.get("Type")
            replacement = _LEGACY_EIP_REPLACEMENTS.get(resource_type) if isinstance(resource_type, str) else None
            if replacement is None:
                continue
            diagnostics.append(
                make_diagnostic(
                    code="ROS5105",
                    severity=Severity.ERROR,
                    category=Category.COMPATIBILITY,
                    summary=_("Legacy EIP resource type {} is not supported.").format(resource_type),
                    detail="",
                    path=_path("Resources", resource_name, "Type"),
                    source_map=parsed.source_map,
                    subject=resource_name,
                    stable_args=(resource_type, replacement),
                    expected=replacement,
                    actual=resource_type,
                    suggestion=_("Use {} and validate the template again.").format(replacement),
                )
            )
        return tuple(diagnostics)


@dataclass(frozen=True)
class EipAssociationCheck:
    """Check the public-IP invariant for one EIP-to-ECS relationship."""

    def check(self, context: Any) -> tuple[Diagnostic, ...]:
        parsed = context.fact_store.get_required(_PARSED_TEMPLATE)
        template = parsed.data
        if not isinstance(template, Mapping):
            return ()
        resources = template.get("Resources")
        if not isinstance(resources, Mapping):
            return ()

        ecs_resources = {
            name: definition
            for name, definition in resources.items()
            if isinstance(name, str) and isinstance(definition, Mapping) and definition.get("Type") in _ECS_TYPES
        }
        diagnostics: list[Diagnostic] = []
        for association_name, association in resources.items():
            if not isinstance(association_name, str) or not isinstance(association, Mapping):
                continue
            if association.get("Type") not in _EIP_ASSOCIATION_TYPES:
                continue
            properties = association.get("Properties")
            if not isinstance(properties, Mapping):
                continue
            target_names = _resource_references(properties.get("InstanceId"))
            for target_name in sorted(target_names & set(ecs_resources)):
                target = ecs_resources[target_name]
                target_properties = target.get("Properties")
                allocate_public_ip = (
                    target_properties.get("AllocatePublicIP") if isinstance(target_properties, Mapping) else None
                )
                if _is_explicit_false(allocate_public_ip):
                    continue
                diagnostics.append(
                    make_diagnostic(
                        code="ROS5103",
                        severity=Severity.ERROR,
                        category=Category.QUALITY,
                        summary=_(
                            "ECS resource {} is associated with an EIP but does not explicitly disable "
                            "public IP allocation."
                        ).format(target_name),
                        detail=_(
                            "EIPAssociation {} provides the public entry point; the associated ECS resource "
                            "must set AllocatePublicIP to false."
                        ).format(association_name),
                        path=_path("Resources", target_name, "Properties", "AllocatePublicIP"),
                        source_map=parsed.source_map,
                        subject=target_name,
                        stable_args=(association_name, target_name, type(allocate_public_ip).__name__),
                        expected="false",
                        actual="missing" if allocate_public_ip is None else str(allocate_public_ip),
                        suggestion=_("Set AllocatePublicIP: false on the associated ECS resource."),
                    )
                )
        return tuple(diagnostics)


@dataclass(frozen=True)
class EcsVSwitchNetworkCheck:
    """Require every ECS instance resource to select a vSwitch."""

    def check(self, context: Any) -> tuple[Diagnostic, ...]:
        parsed = context.fact_store.get_required(_PARSED_TEMPLATE)
        template = parsed.data
        if not isinstance(template, Mapping):
            return ()
        resources = template.get("Resources")
        if not isinstance(resources, Mapping):
            return ()

        diagnostics: list[Diagnostic] = []
        for resource_name, definition in resources.items():
            if (
                not isinstance(resource_name, str)
                or not isinstance(definition, Mapping)
                or definition.get("Type") not in _ECS_TYPES
            ):
                continue
            properties = definition.get("Properties")
            if isinstance(properties, Mapping) and "VSwitchId" in properties:
                continue
            diagnostics.append(
                make_diagnostic(
                    code="ROS5104",
                    severity=Severity.ERROR,
                    category=Category.COMPATIBILITY,
                    summary=_("ECS resource {} must explicitly set VSwitchId.").format(resource_name),
                    detail="",
                    path=_path("Resources", resource_name, "Properties", "VSwitchId"),
                    source_map=parsed.source_map,
                    subject=resource_name,
                    stable_args=(resource_name,),
                    expected="VSwitchId",
                    actual="missing",
                )
            )
        return tuple(diagnostics)


def _direct_vpc(properties: Mapping) -> str | None:
    value = properties.get("VpcId")
    if isinstance(value, Mapping) and len(value) == 1 and isinstance(value.get("Ref"), str):
        return value["Ref"]
    return None


@dataclass(frozen=True)
class VSwitchCidrCheck:
    """Reject only literal IPv4 mismatches on an unconditional, locally created VPC."""

    def check(self, context: Any) -> tuple[Diagnostic, ...]:
        parsed = context.fact_store.get_required(_PARSED_TEMPLATE)
        resources = parsed.data.get("Resources") if isinstance(parsed.data, Mapping) else None
        if not isinstance(resources, Mapping):
            return ()

        # A separate association can extend the address space outside the VPC declaration.
        extended = set()
        for resource in resources.values():
            if isinstance(resource, Mapping) and resource.get("Type") == "ALIYUN::VPC::VpcCidrBlockAssociation":
                props = resource.get("Properties")
                target = _direct_vpc(props) if isinstance(props, Mapping) else None
                if target is None:
                    return ()
                extended.add(target)

        diagnostics = []
        for name, switch in resources.items():
            if (
                not isinstance(name, str)
                or not isinstance(switch, Mapping)
                or switch.get("Type") != "ALIYUN::ECS::VSwitch"
            ):
                continue
            props = switch.get("Properties")
            if not isinstance(props, Mapping) or "Condition" in switch or "Count" in switch:
                continue
            target = _direct_vpc(props)
            if target is None or target in extended:
                continue
            vpc = resources.get(target)
            if not isinstance(vpc, Mapping) or vpc.get("Type") != "ALIYUN::ECS::VPC":
                continue
            network = vpc.get("Properties")
            if not isinstance(network, Mapping) or "Condition" in vpc or "Count" in vpc:
                continue
            cidr = props.get("CidrBlock")
            extra = network.get("SecondaryCidrBlocks", [])
            if not isinstance(extra, list):
                continue
            parents = [network.get("CidrBlock"), *extra]
            if not all(isinstance(value, str) and "/" in value for value in (cidr, *parents)):
                continue
            try:
                subnet = IPv4Network(cidr)
                if any(subnet.subnet_of(IPv4Network(parent)) for parent in parents):
                    continue
            except ValueError:
                continue
            diagnostics.append(
                make_diagnostic(
                    code="ROS5112",
                    severity=Severity.ERROR,
                    category=Category.COMPATIBILITY,
                    summary=_("VSwitch {} CIDR {} is outside VPC {} CIDRs ({}).").format(
                        name, cidr, target, ", ".join(parents)
                    ),
                    detail="",
                    path=_path("Resources", name, "Properties", "CidrBlock"),
                    source_map=parsed.source_map,
                    subject=name,
                    stable_args=(name, target),
                    suggestion=_("Choose a subnet within the referenced VPC and validate the template again."),
                )
            )
        return tuple(diagnostics)


@dataclass(frozen=True)
class ResourceRelationshipRule:
    """Run checks that validate relationships between ROS resources."""

    rule_id: str = "builtin.resource-relationships"
    phase: RulePhase = RulePhase.STRUCTURE
    requires: frozenset[str] = frozenset({_PARSED_TEMPLATE})
    optional_requires: frozenset[str] = frozenset()
    checks: tuple[LegacyEipTypeCheck | EipAssociationCheck | EcsVSwitchNetworkCheck | VSwitchCidrCheck, ...] = (
        LegacyEipTypeCheck(),
        EipAssociationCheck(),
        EcsVSwitchNetworkCheck(),
        VSwitchCidrCheck(),
    )

    def check(self, context: Any) -> tuple[Diagnostic, ...]:
        diagnostics: list[Diagnostic] = []
        for relationship_check in self.checks:
            diagnostics.extend(relationship_check.check(context))
        return tuple(diagnostics)
