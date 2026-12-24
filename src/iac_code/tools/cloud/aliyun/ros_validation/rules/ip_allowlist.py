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
    RosPath,
    SequenceIndexSegment,
    Severity,
    make_diagnostic,
    mapping_segment,
)

# Only follow declared whitelist properties. Similar names also occur in tags,
# outputs and unrelated API inputs. A "*" selects entries of a list of groups.
_IP_ALLOWLISTS = {
    "ALIYUN::RDS::DBInstance": ("SecurityIPList",),
    "ALIYUN::RDS::DBInstanceClone": ("SecurityIPList",),
    "ALIYUN::RDS::DBInstanceSecurityIps": ("DBInstanceIPArrayAttribute",),
    "ALIYUN::REDIS::Whitelist": ("SecurityIps",),
    "ALIYUN::Memcache::Whitelist": ("SecurityIps",),
    "ALIYUN::MEMCACHE::Instance": ("SecurityIPArray",),
    "ALIYUN::MONGODB::Instance": ("SecurityIPArray",),
    "ALIYUN::MONGODB::PrepayInstance": ("SecurityIPArray",),
    "ALIYUN::MONGODB::ShardingInstance": ("SecurityIPArray",),
    "ALIYUN::MONGODB::ServerlessInstance": ("SecurityIPArray",),
    "ALIYUN::MONGODB::GlobalSecurityIPGroup": ("GlobalSecurityIpList",),
    "ALIYUN::POLARDB::DBCluster": ("SecurityIPList",),
    "ALIYUN::POLARDB::DBClusterAccessWhiteList": ("SecurityIps",),
    "ALIYUN::POLARDB::GlobalSecurityIPGroup": ("GIpList",),
    "ALIYUN::POLARDB::Application": ("SecurityIPList", "Components.*.SecurityIPList"),
    "ALIYUN::PolarDBX::DBInstance": ("SecurityIpConfig.SecurityIPList",),
    "ALIYUN::GPDB::DBInstance": ("SecurityIPList",),
    "ALIYUN::GPDB::ElasticDBInstance": ("SecurityIPList",),
    "ALIYUN::GPDB::DBInstanceIPArray": ("SecurityIpList",),
    "ALIYUN::GPDB::SupabaseProject": ("SecurityIPList", "DatabaseIPList"),
    "ALIYUN::HBase::Cluster": ("SecurityIPList",),
    "ALIYUN::HBase::MultiZoneCluster": ("SecurityIPList",),
    "ALIYUN::ClickHouse::EnterpriseDBClusterSecurityIP": ("SecurityIpList",),
    "ALIYUN::SELECTDB::DBInstance": ("SecurityIPList",),
    "ALIYUN::Lindorm::Instance": ("SecurityIpList",),
    "ALIYUN::Lindorm::MultiZoneInstance": ("SecurityIpList",),
    "ALIYUN::TSDB::HiTSDBInstance": ("SecurityIpList",),
    "ALIYUN::GraphDatabase::DbInstance": ("DBInstanceIPArray.*.SecurityIps",),
    "ALIYUN::ElasticSearch::Instance": ("PublicWhitelist", "PrivateWhitelist", "KibanaWhitelist"),
    "ALIYUN::ElasticSearchServerless::App": ("Network.*.WhiteIpGroup.*.Ips", "PrivateNetwork.*.WhiteIpGroup.*.Ips"),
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


def _resolve_parameter(value: Any, parameters: Mapping, bindings: Mapping) -> Any:
    ref = _mapping(value).get("Ref")
    if isinstance(ref, str):
        return bindings.get(ref, _mapping(parameters.get(ref)).get("Default"))
    return value


def _allowlist_fields(
    kind: str, props: Mapping, path: RosPath, parameters: Mapping, bindings: Mapping
) -> Iterator[tuple[str, RosPath, Any]]:
    """Follow only the declared map keys and lists of whitelist groups."""

    def visit(value: Any, selector: str, current: RosPath) -> Iterator[tuple[str, RosPath, Any]]:
        key, _, rest = selector.partition(".")
        args = _mapping(value).get("Fn::If")
        if isinstance(args, list) and len(args) == 3:
            for index in (1, 2):
                location = current + (mapping_segment("Fn::If"), SequenceIndexSegment(index))
                yield from visit(args[index], selector, location)
            return
        if key == "*":
            if isinstance(value, list):
                for index, item in enumerate(value):
                    yield from visit(item, rest, current + (SequenceIndexSegment(index),))
            return
        if not isinstance(value, Mapping) or key not in value:
            return
        if kind == "ALIYUN::PolarDBX::DBInstance" and key == "SecurityIPList":
            mode = _resolve_parameter(value.get("ModifyMode"), parameters, bindings)
            if mode in ("2", 2):  # Deleting a whitelist group does not grant access.
                return
        location = current + (mapping_segment(key),)
        if rest:
            yield from visit(value[key], rest, location)
        else:
            yield key, location, value[key]

    for selector in _IP_ALLOWLISTS[kind]:
        yield from visit(props, selector, path)


def _network_scopes(values: list[Any], parameters: Mapping, bindings: Mapping) -> Iterator[int]:
    for value in values:
        resolved = _resolve_parameter(value, parameters, bindings)
        if isinstance(resolved, list):
            for item in resolved:
                for branch in _branches(item):
                    yield from _prefixes(_resolve_parameter(branch, parameters, bindings))
        else:
            yield from _prefixes(resolved)


def _prefixes(value: Any) -> Iterator[int]:
    if not isinstance(value, str):
        return
    for address in value.split(","):
        if "/" not in address:
            continue
        try:
            network = ip_network(address.strip(), strict=False)
        except ValueError:
            continue
        if network.num_addresses > 1:
            yield network.prefixlen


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
            if not isinstance(name, str) or not isinstance(kind, str) or kind not in _IP_ALLOWLISTS:
                continue
            props = _mapping(resource.get("Properties"))
            owner = props
            group_field = _MEMBER_ACCESS.get(kind)
            if kind == "ALIYUN::REDIS::Whitelist":
                target = _target(props.get("InstanceId"), "InstanceId")
                owner = _mapping(_mapping(resources.get(target)).get("Properties"))
                group_field = "SecurityGroupId"
            path = tuple(mapping_segment(part) for part in ("Resources", name, "Properties"))
            # Network-only rules must not expand the set of blocking security group checks.
            check_group = group_field is not None or kind == "ALIYUN::MONGODB::ShardingInstance"
            for field, field_path, value in _allowlist_fields(
                kind, props, path, parameters, context.parameter_bindings
            ):
                values = list(_branches(value))
                invalid = check_group and any(
                    _mapping(resources.get(_target(item, "SecurityGroupId"))).get("Type")
                    == "ALIYUN::ECS::SecurityGroup"
                    for item in values
                )
                scopes = set(_network_scopes(values, parameters, context.parameter_bindings))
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
                        path=field_path,
                        source_map=parsed.source_map,
                        subject=name,
                        stable_args=(name, field),
                    )
                )
        return tuple(diagnostics)
