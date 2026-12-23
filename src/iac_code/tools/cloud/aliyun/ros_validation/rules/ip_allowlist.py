"""Check database IP and security group allowlists independently of template naming conventions."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from ipaddress import ip_network
from typing import Any

from iac_code.i18n import _
from iac_code.tools.cloud.aliyun.ros_validation.facts import RulePhase
from iac_code.tools.cloud.aliyun.ros_validation.model import (
    Category,
    Diagnostic,
    Severity,
    make_diagnostic,
    mapping_segment,
)

# IP allowlist resource -> (IP field, optional group field on the owner).
_ACCESS_FIELDS = {
    "ALIYUN::REDIS::Whitelist": ("SecurityIps", "SecurityGroupId"),
    "ALIYUN::RDS::DBInstance": ("SecurityIPList", "SecurityGroupId"),
    "ALIYUN::POLARDB::DBCluster": ("SecurityIPList", "SecurityGroupIds"),
    "ALIYUN::MONGODB::Instance": ("SecurityIPArray", "SecurityGroupId"),
    "ALIYUN::MONGODB::ShardingInstance": ("SecurityIPArray", None),
}

# These services authorize members of a group. Attaching a network interface
# to a group and allowing traffic from a group are different relationships.
_MEMBER_ACCESS = {
    "ALIYUN::REDIS::Instance": "SecurityGroupId",
    "ALIYUN::RDS::DBInstance": "SecurityGroupId",
    "ALIYUN::POLARDB::DBCluster": "SecurityGroupIds",
    "ALIYUN::MONGODB::Instance": "SecurityGroupId",
}
_CLIENTS = {"ALIYUN::ECS::Instance", "ALIYUN::ECS::InstanceGroup", "ALIYUN::ECS::NetworkInterface"}


def _mapping(value: Any) -> Mapping:
    return value if isinstance(value, Mapping) else {}


def _target(value: Any, attribute: str) -> str | None:
    if not isinstance(value, Mapping) or len(value) != 1:
        return None
    ref = value.get("Ref")
    if isinstance(ref, str):
        return ref
    args = value.get("Fn::GetAtt")
    if isinstance(args, list) and len(args) == 2 and args[1] == attribute and isinstance(args[0], str):
        return args[0]
    return None


def _branches(value: Any) -> Iterator[Any]:
    """Inspect alternative values, never a condition or another function's operands."""
    args = _mapping(value).get("Fn::If")
    if isinstance(args, list) and len(args) == 3:
        yield from _branches(args[1])
        yield from _branches(args[2])
    else:
        yield value


def _network_scope(value: Any, parameters: Mapping, bindings: Mapping) -> int | None:
    ref = _mapping(value).get("Ref")
    if isinstance(ref, str):
        value = bindings.get(ref, _mapping(parameters.get(ref)).get("Default"))
    if not isinstance(value, str):
        return None
    prefixes = []
    for address in value.split(","):
        if "/" not in address:
            continue
        try:
            network = ip_network(address.strip(), strict=False)
        except ValueError:
            continue
        if network.num_addresses > 1:
            prefixes.append(network.prefixlen)
    return min(prefixes, default=None)


def _group_refs(value: Any, *, possible: bool = False) -> set[str]:
    """Require the same reference in both branches for evidence, either branch for exclusions."""
    target = _target(value, "SecurityGroupId")
    if target:
        return {target}
    args = _mapping(value).get("Fn::If")
    if isinstance(args, list) and len(args) == 3:
        left = _group_refs(args[1], possible=possible)
        right = _group_refs(args[2], possible=possible)
        return left | right if possible else left & right
    join = _mapping(value).get("Fn::Join")
    if isinstance(join, list) and len(join) == 2 and join[0] == ",":
        value = join[1]
    if isinstance(value, list):
        return {ref for item in value for ref in _group_refs(item, possible=possible)}
    return set()


@dataclass(frozen=True)
class SecurityGroupAllowlistRule:
    rule_id: str = "builtin.security-group-allowlists"
    phase: RulePhase = RulePhase.STRUCTURE
    requires: frozenset[str] = frozenset({"parsed-template"})
    optional_requires: frozenset[str] = frozenset()

    def check(self, context: Any) -> tuple[Diagnostic, ...]:
        parsed = context.fact_store.get_required("parsed-template")
        resources = _mapping(_mapping(parsed.data).get("Resources"))
        ingress: dict[str, set[str]] = {}
        members: set[str] = set()
        possible_members: set[str] = set()
        services = []
        for name, resource in resources.items():
            kind = _mapping(resource).get("Type")
            if not isinstance(name, str) or not isinstance(kind, str):
                continue
            props = _mapping(resource.get("Properties"))
            if kind in _MEMBER_ACCESS:
                field = _MEMBER_ACCESS[kind]
                if field in props:
                    services.append((name, field, props[field]))
            elif kind in _CLIENTS:
                for key in ("SecurityGroupId", "SecurityGroupIds"):
                    possible_members.update(_group_refs(props.get(key), possible=True))
                    if "Condition" not in resource:
                        members.update(_group_refs(props.get(key)))
            elif kind == "ALIYUN::ECS::SecurityGroup":
                rules = props.get("SecurityGroupIngress")
                if isinstance(rules, list):
                    for rule in rules:
                        ingress.setdefault(name, set()).update(_group_refs(_mapping(rule).get("SourceGroupId")))
            elif kind == "ALIYUN::ECS::SecurityGroupIngress" and "Condition" not in resource:
                for group in _group_refs(props.get("SecurityGroupId")):
                    ingress.setdefault(group, set()).update(_group_refs(props.get("SourceGroupId")))

        groups = {k for k, v in resources.items() if _mapping(v).get("Type") == "ALIYUN::ECS::SecurityGroup"}
        diagnostics = []
        for name, field, value in services:
            authorized = _group_refs(value)
            for group in sorted((authorized & groups) - possible_members):
                sources = ingress.get(group, set()) & groups & members
                if not sources:
                    continue
                single = value[0] if isinstance(value, list) and len(value) == 1 else value
                if sources <= authorized:
                    suggestion = _(
                        "The client groups already have direct access. Remove {} unless its members also need access."
                    ).format(group)
                elif len(sources) == 1 and _target(single, "SecurityGroupId") == group:
                    client = next(iter(sources))
                    ref = "{Ref: " + client + "}"
                    if field == "SecurityGroupIds":
                        ref = "[" + ref + "]"
                    suggestion = _("To authorize the source group's clients, use {field}: {ref}").format(
                        field=field, ref=ref
                    )
                else:
                    suggestion = _("Verify which client groups need access and reference them directly in {}.").format(
                        field
                    )
                diagnostics.append(
                    make_diagnostic(
                        code="ROS5109",
                        severity=Severity.WARNING,
                        category=Category.QUALITY,
                        summary=_(
                            "No client in this template belongs to {}. Ingress rules do not grant group membership."
                        ).format(group),
                        detail="",
                        suggestion=suggestion,
                        path=tuple(mapping_segment(part) for part in ("Resources", name, "Properties", field)),
                        source_map=parsed.source_map,
                        subject=name,
                        stable_args=(name, field, group),
                    )
                )
        return tuple(diagnostics)


@dataclass(frozen=True)
class IpAllowlistRule:
    rule_id: str = "builtin.ip-allowlists"
    phase: RulePhase = RulePhase.STRUCTURE
    requires: frozenset[str] = frozenset({"parsed-template"})
    optional_requires: frozenset[str] = frozenset()

    def check(self, context: Any) -> tuple[Diagnostic, ...]:
        parsed = context.fact_store.get_required("parsed-template")
        template = _mapping(parsed.data)
        resources = _mapping(template.get("Resources"))
        parameters = _mapping(template.get("Parameters"))
        diagnostics = []
        for name, resource in resources.items():
            kind = _mapping(resource).get("Type")
            if not isinstance(name, str) or not isinstance(kind, str) or kind not in _ACCESS_FIELDS:
                continue
            field, group_field = _ACCESS_FIELDS[kind]
            props = _mapping(resource.get("Properties"))
            if field not in props:
                continue
            owner = props
            if kind == "ALIYUN::REDIS::Whitelist":
                target = _target(props.get("InstanceId"), "InstanceId")
                owner = _mapping(_mapping(resources.get(target)).get("Properties"))
            values = list(_branches(props[field]))
            invalid = any(
                _mapping(resources.get(_target(value, "SecurityGroupId"))).get("Type") == "ALIYUN::ECS::SecurityGroup"
                for value in values
            )
            scopes = {_network_scope(value, parameters, context.parameter_bindings) for value in values}
            scopes.discard(None)
            if invalid:
                code = "ROS5106"
                summary = _("{} requires IP addresses or CIDRs. A security group ID is not an IP address.").format(
                    field
                )
                suggestion = (
                    _("For group access, use the instance's {} with the client security group.").format(group_field)
                    if group_field
                    else None
                )
            elif 0 in scopes:
                code = "ROS5107"
                summary = _("{} includes an all-address network in a value, default or conditional branch.").format(
                    field
                )
                suggestion = _(
                    "Check every branch. Keep unrestricted access only when explicitly requested. "
                    "Use a required CIDR parameter if the network is unknown."
                )
            elif scopes and group_field and owner.get(group_field):
                code = "ROS5108"
                summary = _("{} may grant network access in addition to security group access.").format(field)
                suggestion = _("If access is limited to group members, remove the additional IP range.")
            else:
                continue
            diagnostics.append(
                make_diagnostic(
                    code=code,
                    severity=Severity.ERROR if invalid else Severity.WARNING,
                    category=Category.COMPATIBILITY if invalid else Category.QUALITY,
                    summary=summary,
                    detail="",
                    suggestion=suggestion,
                    path=tuple(mapping_segment(part) for part in ("Resources", name, "Properties", field)),
                    source_map=parsed.source_map,
                    subject=name,
                    stable_args=(name, field),
                )
            )
        return tuple(diagnostics)
