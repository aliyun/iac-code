"""Offline ROS cross-resource diagnostics and query-local resource evidence."""

import json

import pytest

from iac_code.tools.base import ToolContext, ToolResult
from iac_code.tools.cloud.aliyun.ros_validation.model import Severity, display_path
from iac_code.tools.cloud.aliyun.ros_validation.outcome import attach_ros_validation, validation_review
from iac_code.tools.cloud.aliyun.ros_validation.resource_value_specs import (
    DEFAULT_RESOURCE_SPECS,
    remember_resource_schema,
)
from iac_code.tools.cloud.aliyun.runtime import _delegated_tool_context


def _validate(resources, *, parameters=None, context=None, outputs=None, bindings=None):
    from iac_code.tools.cloud.aliyun.hooks.ros_validate import check_template

    body = {
        "ROSTemplateFormatVersion": "2015-09-01",
        "Parameters": {"Mode": {"Type": "String"}, **(parameters or {})},
        "Conditions": {"Create": {"Fn::Equals": [{"Ref": "Mode"}, "create"]}},
        "Resources": resources,
        "Outputs": outputs or {},
    }
    outcome = check_template(
        "ros", "ValidateTemplate", {"TemplateBody": json.dumps(body), "Parameters": bindings or {}}, context=context
    )
    assert outcome is not None
    return outcome


def _allowlist(ips):
    return {
        "Client": {"Type": "ALIYUN::ECS::SecurityGroup"},
        "Store": {"Type": "ALIYUN::REDIS::Instance", "Properties": {"SecurityGroupId": {"Ref": "Client"}}},
        "Access": {
            "Type": "ALIYUN::REDIS::Whitelist",
            "Properties": {"InstanceId": {"Ref": "Store"}, "SecurityIps": ips},
        },
    }


def _group_access():
    return {
        "A": {"Type": "ALIYUN::ECS::SecurityGroup"},
        "B": {
            "Type": "ALIYUN::ECS::SecurityGroup",
            "Properties": {
                "SecurityGroupIngress": [
                    {"SourceGroupId": {"Ref": "A"}, "IpProtocol": "tcp", "PortRange": port}
                    for port in ("3306/3306", "6379/6379", "9200/9200")
                ]
            },
        },
        "Workers": {
            "Type": "ALIYUN::ECS::InstanceGroup",
            "Properties": {"VSwitchId": "vsw-example", "SecurityGroupIds": [{"Fn::GetAtt": ["A", "SecurityGroupId"]}]},
        },
        "Cache": {"Type": "ALIYUN::REDIS::Instance", "Properties": {"SecurityGroupId": {"Ref": "B"}}},
    }


@pytest.mark.parametrize("standalone_ingress", [True, False])
def test_group_access_checks_membership_without_blocking_validation(standalone_ingress):
    resources = _group_access()
    if standalone_ingress:
        for index, rule in enumerate(resources["B"]["Properties"].pop("SecurityGroupIngress")):
            resources[f"Ingress{index}"] = {
                "Type": "ALIYUN::ECS::SecurityGroupIngress",
                "Properties": {"SecurityGroupId": {"Ref": "B"}, **rule},
            }
    outcome = _validate(resources)
    assert not outcome.is_error
    (warning,) = [item for item in outcome.report.diagnostics if item.code == "ROS5109"]
    assert warning.severity is Severity.WARNING
    assert display_path(warning.path) == "$.Resources.Cache.Properties.SecurityGroupId"
    assert "belongs to B" in warning.summary
    assert "SecurityGroupId: {Ref: A}" in warning.suggestion
    remote = ToolResult(content="ok", metadata={"ros_remote_validation": {"http_status": 200}})
    result = attach_ros_validation(remote, outcome)
    assert not result.is_error
    for text in (result.content, "Complete output saved as a file"):
        review = validation_review("ros_validate_template", text, result)
        assert "Resolve ROS5109" in review
        assert "Do not add clients to another group" in review
        assert (text + review).count("SecurityGroupId: {Ref: A}") == 1
    resources["Cache"]["Properties"]["SecurityGroupId"] = {"Ref": "A"}
    fixed = attach_ros_validation(remote, _validate(resources))
    assert "ROS5109" not in validation_review("ros_validate_template", fixed.content, fixed)


def test_group_access_avoids_guessing_a_client_when_multiple_groups_match():
    resources = _group_access()
    resources["C"] = {"Type": "ALIYUN::ECS::SecurityGroup"}
    resources["Workers"]["Properties"]["SecurityGroupIds"].append({"Ref": "C"})
    resources["B"]["Properties"]["SecurityGroupIngress"][0]["SourceGroupId"] = {"Ref": "C"}
    (warning,) = [item for item in _validate(resources).report.diagnostics if item.code == "ROS5109"]
    assert "Verify which client groups" in warning.suggestion and "Ref:" not in warning.suggestion


def test_group_access_checks_extra_grants_even_when_client_is_already_authorized():
    resources = _group_access()
    props = resources["Cache"]["Properties"]
    props["SecurityGroupId"] = {"Fn::Join": [",", [{"Ref": "A"}, {"Ref": "B"}]]}
    outcome = _validate(resources)
    assert not outcome.is_error
    (warning,) = [item for item in outcome.report.diagnostics if item.code == "ROS5109"]
    assert "already have direct access" in warning.suggestion
    assert "Remove B unless" in warning.suggestion
    assert "Ref:" not in warning.suggestion


@pytest.mark.parametrize(
    "membership",
    [
        [{"Ref": "A"}, {"Ref": "B"}],
        [{"Fn::If": ["Create", {"Ref": "A"}, {"Ref": "B"}]}],
        [{"Fn::GetAtt": ["A", "SecurityGroupName"]}],
        [{"Ref": "External"}],
    ],
)
def test_group_access_requires_unambiguous_template_evidence(membership):
    resources = _group_access()
    resources["Workers"]["Properties"]["SecurityGroupIds"] = membership
    outcome = _validate(resources, parameters={"External": {"Type": "String"}})
    assert "ROS5109" not in outcome.report.counts_by_code


@pytest.mark.parametrize(
    "value",
    [
        {"Ref": "Client"},
        {"Fn::GetAtt": ["Client", "SecurityGroupId"]},
        {"Fn::If": ["Create", "10.0.0.1", {"Ref": "Client"}]},
    ],
)
def test_group_id_in_ip_field_is_a_local_error(value):
    result = _validate(_allowlist(value))
    error = next(item for item in result.report.diagnostics if item.code == "ROS5106")
    assert error.severity is Severity.ERROR and result.is_error
    assert display_path(error.path) == "$.Resources.Access.Properties.SecurityIps"
    assert "SecurityGroupId" in error.suggestion


def test_allowlist_and_public_clb_diagnostics_remain_distinct_in_one_template():
    resources = _allowlist({"Ref": "Client"})
    resources["Entry"] = {
        "Type": "ALIYUN::SLB::LoadBalancer",
        "Properties": {"AddressType": "internet", "VSwitchId": "vsw-example"},
    }

    report = _validate(resources).report
    assert report.counts_by_code["ROS5106"] == report.counts_by_code["ROS5110"] == 1
    paths = {item.code: display_path(item.path) for item in report.diagnostics}
    assert paths["ROS5106"] == "$.Resources.Access.Properties.SecurityIps"
    assert paths["ROS5110"] == "$.Resources.Entry.Properties.VSwitchId"


@pytest.mark.parametrize(
    ("kind", "field"),
    [
        ("ALIYUN::RDS::DBInstance", "SecurityIPList"),
        ("ALIYUN::RDS::DBInstanceClone", "SecurityIPList"),
        ("ALIYUN::RDS::DBInstanceSecurityIps", "DBInstanceIPArrayAttribute"),
        ("ALIYUN::REDIS::Whitelist", "SecurityIps"),
        ("ALIYUN::Memcache::Whitelist", "SecurityIps"),
        ("ALIYUN::MEMCACHE::Instance", "SecurityIPArray"),
        ("ALIYUN::MONGODB::Instance", "SecurityIPArray"),
        ("ALIYUN::MONGODB::PrepayInstance", "SecurityIPArray"),
        ("ALIYUN::MONGODB::ShardingInstance", "SecurityIPArray"),
        ("ALIYUN::MONGODB::ServerlessInstance", "SecurityIPArray"),
        ("ALIYUN::POLARDB::DBCluster", "SecurityIPList"),
        ("ALIYUN::POLARDB::DBClusterAccessWhiteList", "SecurityIps"),
        ("ALIYUN::POLARDB::Application", "SecurityIPList"),
        ("ALIYUN::GPDB::DBInstance", "SecurityIPList"),
        ("ALIYUN::GPDB::ElasticDBInstance", "SecurityIPList"),
        ("ALIYUN::GPDB::SupabaseProject", "SecurityIPList"),
        ("ALIYUN::GPDB::SupabaseProject", "DatabaseIPList"),
        ("ALIYUN::HBase::Cluster", "SecurityIPList"),
        ("ALIYUN::HBase::MultiZoneCluster", "SecurityIPList"),
        ("ALIYUN::ClickHouse::EnterpriseDBClusterSecurityIP", "SecurityIpList"),
    ],
)
def test_network_access_warning_is_not_a_block(kind, field):
    result = _validate({"Database": {"Type": kind, "Properties": {field: "10.0.0.1, ::/0"}}})
    assert not result.is_error
    (warning,) = [item for item in result.report.diagnostics if item.code == "ROS5107"]
    assert warning.severity is Severity.WARNING
    assert display_path(warning.path) == f"$.Resources.Database.Properties.{field}"


def test_clone_checks_default_and_conditional_networks_without_overriding_parameter_bindings():
    resources = {
        "Clone": {
            "Type": "ALIYUN::RDS::DBInstanceClone",
            "Properties": {"SecurityIPList": {"Fn::If": ["Create", {"Ref": "Range"}, "10.1.0.0/16"]}},
        }
    }
    parameters = {"Range": {"Type": "String", "Default": "0.0.0.0/0"}}
    result = _validate(resources, parameters=parameters)
    assert not result.is_error and result.report.counts_by_code.get("ROS5107") == 1
    assert "$.Resources.Clone.Properties.SecurityIPList" in result.content
    restricted = _validate(resources, parameters=parameters, bindings={"Range": "192.168.0.0/16"})
    assert "ROS5107" not in restricted.report.counts_by_code


@pytest.mark.parametrize(
    ("kind", "field"),
    [
        ("ALIYUN::MONGODB::GlobalSecurityIPGroup", "GlobalSecurityIpList"),
        ("ALIYUN::POLARDB::GlobalSecurityIPGroup", "GIpList"),
        ("ALIYUN::GPDB::DBInstanceIPArray", "SecurityIpList"),
        ("ALIYUN::SELECTDB::DBInstance", "SecurityIPList"),
        ("ALIYUN::Lindorm::Instance", "SecurityIpList"),
        ("ALIYUN::Lindorm::MultiZoneInstance", "SecurityIpList"),
        ("ALIYUN::TSDB::HiTSDBInstance", "SecurityIpList"),
        ("ALIYUN::ElasticSearch::Instance", "PublicWhitelist"),
        ("ALIYUN::ElasticSearch::Instance", "PrivateWhitelist"),
        ("ALIYUN::ElasticSearch::Instance", "KibanaWhitelist"),
    ],
)
def test_list_allowlists_check_every_entry_and_warn_once_per_field(kind, field):
    items = ["10.0.0.1", "0.0.0.0/0", "::/0"]
    result = _validate({"Store": {"Type": kind, "Properties": {field: items}}})
    assert not result.is_error and result.report.counts_by_code.get("ROS5107") == 1
    assert f"$.Resources.Store.Properties.{field}" in result.content


@pytest.mark.parametrize(
    "value",
    [
        {"Ref": "Ranges"},
        ["10.0.0.1", {"Fn::If": ["Create", "10.0.0.0/8", {"Ref": "Range"}]}],
    ],
)
def test_list_allowlists_resolve_parameter_defaults_and_overrides(value):
    parameters = {
        "Range": {"Type": "String", "Default": "::/0"},
        "Ranges": {"Type": "CommaDelimitedList", "Default": ["10.0.0.1", "0.0.0.0/0"]},
    }
    resources = {"Store": {"Type": "ALIYUN::SELECTDB::DBInstance", "Properties": {"SecurityIPList": value}}}
    assert _validate(resources, parameters=parameters).report.counts_by_code.get("ROS5107") == 1
    restricted = _validate(resources, parameters=parameters, bindings={"Ranges": ["10.0.0.1"], "Range": "10.0.0.0/8"})
    assert "ROS5107" not in restricted.report.counts_by_code


def test_new_network_checks_do_not_introduce_blocking_group_checks():
    resources = {
        "Group": {"Type": "ALIYUN::ECS::SecurityGroup"},
        "Clone": {"Type": "ALIYUN::RDS::DBInstanceClone", "Properties": {"SecurityIPList": {"Ref": "Group"}}},
    }
    result = _validate(resources)
    assert not result.is_error
    assert not set(result.report.counts_by_code) & {"ROS5106", "ROS5107", "ROS5108"}


@pytest.mark.parametrize(
    ("kind", "props", "field"),
    [
        (
            "ALIYUN::PolarDBX::DBInstance",
            {"SecurityIpConfig": {"SecurityIPList": "::/0"}},
            "SecurityIpConfig.SecurityIPList",
        ),
        (
            "ALIYUN::GraphDatabase::DbInstance",
            {"DBInstanceIPArray": [{"SecurityIps": "10.0.0.1"}, {"SecurityIps": "0.0.0.0/0"}]},
            "DBInstanceIPArray[1].SecurityIps",
        ),
        (
            "ALIYUN::POLARDB::Application",
            {"Components": [{"SecurityIPList": "0.0.0.0/0"}]},
            "Components[0].SecurityIPList",
        ),
        (
            "ALIYUN::POLARDB::Application",
            {"Components": {"Fn::If": ["Create", [], [{"SecurityIPList": "0.0.0.0/0"}]]}},
            "Components.Fn::If[2][0].SecurityIPList",
        ),
        (
            "ALIYUN::ElasticSearchServerless::App",
            {"Network": [{"Enabled": True, "WhiteIpGroup": [{"Ips": ["0.0.0.0/0"]}]}]},
            "Network[0].WhiteIpGroup[0].Ips",
        ),
        (
            "ALIYUN::ElasticSearchServerless::App",
            {"PrivateNetwork": [{"Enabled": True, "WhiteIpGroup": [{"Ips": ["::/0"]}]}]},
            "PrivateNetwork[0].WhiteIpGroup[0].Ips",
        ),
    ],
)
def test_nested_allowlists_report_the_specific_field(kind, props, field):
    result = _validate({"Store": {"Type": kind, "Properties": props}})
    assert not result.is_error and result.report.counts_by_code.get("ROS5107") == 1
    assert f"$.Resources.Store.Properties.{field}" in result.content


def test_same_named_allowlists_have_independent_diagnostics():
    props = {"SecurityIPList": "0.0.0.0/0", "Components": [{"SecurityIPList": "::/0"}, {"SecurityIPList": "10.0.0.1"}]}
    result = _validate({"App": {"Type": "ALIYUN::POLARDB::Application", "Properties": props}})
    assert {display_path(item.path) for item in result.report.diagnostics if item.code == "ROS5107"} == {
        "$.Resources.App.Properties.SecurityIPList",
        "$.Resources.App.Properties.Components[0].SecurityIPList",
    }


@pytest.mark.parametrize(
    ("kind", "props"),
    [
        ("ALIYUN::RDS::DBInstanceClone", {"SecurityIPList": "10.0.0.0/8,::1/128"}),
        ("ALIYUN::RDS::DBInstanceClone", {"SecurityIPList": {"Fn::Join": ["0.0.0.0/0", ["10.0.0.1"]]}}),
        ("ALIYUN::RDS::ReadOnlyDBInstance", {"SecurityIPList": "0.0.0.0/0"}),
        ("ALIYUN::RDS::PrepayDBInstance", {"SecurityIPList": "0.0.0.0/0"}),
        ("ALIYUN::RDS::DBInstanceSecurityIps", {"SecurityIps": "0.0.0.0/0"}),
        ("ALIYUN::PolarDBX::DBInstance", {"SecurityIpConfig": {"ModifyMode": "2", "SecurityIPList": "0.0.0.0/0"}}),
        ("ALIYUN::POLARDB::Application", {"Tags": [{"SecurityIPList": "0.0.0.0/0"}]}),
        ("ALIYUN::ECS::Instance", {"SecurityIPList": "0.0.0.0/0"}),
    ],
)
def test_unrelated_values_and_restricted_networks_do_not_trigger_ros5107(kind, props):
    result = _validate({"Store": {"Type": kind, "Properties": props}})
    assert "ROS5107" not in result.report.counts_by_code


def test_warn_on_conditional_access_and_respect_supplied_parameters():
    kwargs = {"parameters": {"Range": {"Type": "String", "Default": "0.0.0.0/0"}}}
    resources = _allowlist({"Fn::If": ["Create", "10.0.0.1", {"Ref": "Range"}]})
    result = _validate(resources, **kwargs)
    assert not result.is_error and "ROS5107" in result.report.counts_by_code
    result = _validate(resources, **kwargs, bindings={"Range": "10.0.0.0/16"})
    assert not result.is_error and "ROS5108" in result.report.counts_by_code
    assert "ROS5107" not in result.report.counts_by_code
    result = _validate(resources, **kwargs, bindings={"Range": "10.0.0.1/32"})
    assert not result.is_error and not set(result.report.counts_by_code) & {"ROS5107", "ROS5108"}


def test_review_uses_the_current_report_and_keeps_read_only_checks_read_only():
    for existing_range in ("::/0", "10.0.0.0/16"):
        outcome = _validate(_allowlist({"Fn::If": ["Create", "10.0.0.1", existing_range]}))
        remote = ToolResult(content="ok", metadata={"ros_remote_validation": {"http_status": 200}})
        result = attach_ros_validation(remote, outcome)
        content = validation_review("ros_validate_template", result.content, result)
        assert not result.is_error
        assert "report findings without editing" in content
        assert "user's requirements" in content
        assert ("Resolve ROS5107" in content) == (existing_range == "::/0")
        assert ("CidrBlock from DATASOURCE::VPC::VSwitch" in content) == (existing_range == "::/0")
        assert "Resolve ROS5107" not in result.content


@pytest.mark.parametrize(
    "tool_name,status,is_error",
    [
        ("ros_validate_template", 400, True),
        ("ros_validate_template", 200, True),
        ("aliyun_api", 503, False),
        ("aliyun_api", None, False),
        ("read_file", 200, False),
    ],
)
def test_review_requires_successful_remote_validation(tool_name, status, is_error):
    metadata = {"ros_remote_validation": {"http_status": status}} if status else {}
    result = ToolResult(content="ROS5107", is_error=is_error, metadata=metadata)
    assert validation_review(tool_name, result.content, result) == ""


def test_no_inference_from_names_or_arbitrary_nested_values():
    resources = _allowlist({"Ref": "WebSecurityGroup"})
    resources["Client"]["Properties"] = {"SecurityGroupIngress": [{"SourceCidrIp": "0.0.0.0/0"}]}
    result = _validate(resources, parameters={"WebSecurityGroup": {"Type": "String"}})
    assert not set(result.report.counts_by_code) & {"ROS5106", "ROS5107", "ROS5108"}
    resources = _allowlist({"Fn::GetAtt": ["Client", "SecurityGroupName"]})
    assert "ROS5106" not in _validate(resources).report.counts_by_code


def test_getatt_suggestions_are_advisory_and_scoped_to_observed_schema():
    kind = "ALIYUN::RDS::DBInstance"
    resources = {"Db": {"Type": kind}}
    outputs = {"Address": {"Value": {"Fn::GetAtt": ["Db", "ConnectionString"]}}}
    result = _validate(resources, outputs=outputs)
    assert not result.is_error
    item = next(i for i in result.report.diagnostics if i.code == "ROS5209")
    assert "InnerConnectionString" in item.suggestion and "PublicConnectionString" in item.suggestion
    cache = {}
    body = {"ResourceType": kind, "Attributes": {"ConnectionString": {}, "Not valid": {}}}
    ctx = ToolContext(ros_resource_attributes=cache)
    remember_resource_schema(ctx, "ALIYUN::ECS::SecurityGroup", body)
    assert not cache
    remember_resource_schema(ctx, kind, body)
    assert cache == {kind: {"ConnectionString"}}
    assert (
        "ROS5209"
        not in _validate(resources, outputs=outputs, context=_delegated_tool_context(ctx)).report.counts_by_code
    )
    assert DEFAULT_RESOURCE_SPECS.attribute_exists(kind, "ConnectionString") is False
    assert DEFAULT_RESOURCE_SPECS.attribute_exists(kind, "InnerPort") is True
    assert DEFAULT_RESOURCE_SPECS.attribute_exists("ALIYUN::ECS::SecurityGroup", "SecurityGroupId") is True
    outputs["Address"]["Value"]["Fn::GetAtt"][1] = "InnerConnectionString"
    assert "ROS5209" not in _validate(resources, outputs=outputs).report.counts_by_code


def test_validation_exposes_only_type_and_property_names_to_wiki():
    from iac_code.tools.cloud.aliyun.hooks.ros_validate import check_template

    fields = {}
    ctx = ToolContext(ros_template_fields=fields)
    kind = "ALIYUN::RDS::DBInstance"
    _validate(
        {
            "First": {"Type": kind, "Properties": {"MasterUserPassword": "example"}},
            "Second": {"Type": kind, "Properties": {"Engine": "MySQL"}},
        },
        context=_delegated_tool_context(ctx),
    )
    assert fields == {kind: {"MasterUserPassword", "Engine"}}
    fields.clear()
    check_template("ros", "ValidateTemplate", {"TemplateBody": "not: [valid"}, context=ctx)
    assert fields == {}


@pytest.mark.parametrize(
    ("kind", "group_field"),
    [("ALIYUN::POLARDB::DBCluster", "SecurityGroupIds"), ("ALIYUN::MONGODB::ShardingInstance", None)],
)
def test_invalid_group_reference_only_suggests_supported_fields(kind, group_field):
    field = "SecurityIPList" if kind == "ALIYUN::POLARDB::DBCluster" else "SecurityIPArray"
    result = _validate(
        {
            "Group": {"Type": "ALIYUN::ECS::SecurityGroup"},
            "Db": {"Type": kind, "Properties": {field: {"Ref": "Group"}}},
        }
    )
    issue = next(i for i in result.report.diagnostics if i.code == "ROS5106")
    if group_field:
        assert group_field in issue.suggestion
    else:
        assert issue.suggestion is None


def _observed_acl():
    ctx = ToolContext(ros_allowed_values={})
    kind = "ALIYUN::OSS::Bucket"
    choices = ["private", "public-read", "public-read-write"]
    schema = {"Type": "string", "Constraints": [{"AllowedValues": choices}]}
    remember_resource_schema(ctx, kind, {"ResourceType": kind, "Properties": {"AccessControl": schema}})
    return ctx


def test_observed_enum_reports_path_and_choices_only_for_validate_template():
    from iac_code.tools.cloud.aliyun.hooks.ros_validate import check_template

    body = """ROSTemplateFormatVersion: '2015-09-01'
Resources:
  EflsOssBucket:
    Type: ALIYUN::OSS::Bucket
    Properties:
      AccessControl: Private
"""
    params = {"TemplateBody": body}
    ctx = _delegated_tool_context(_observed_acl())
    outcome = check_template("ros", "ValidateTemplate", params, context=ctx)
    assert outcome.is_error and outcome.report.counts_by_code == {"ROS5111": 1}
    issue = outcome.report.diagnostics[0]
    assert display_path(issue.path) == "$.Resources.EflsOssBucket.Properties.AccessControl"
    assert issue.source_span.line == 6
    assert json.loads(issue.expected) == ["private", "public-read", "public-read-write"]
    assert params == {"TemplateBody": body}
    for action in ("CreateStack", "PreviewStack"):
        assert not check_template("ros", action, params, context=ctx).is_error
    for other in (None, ToolContext(ros_allowed_values={})):
        assert not check_template("ros", "ValidateTemplate", params, context=other).is_error


@pytest.mark.parametrize(
    "properties",
    [
        {},
        {"AccessControl": "private"},
        {"AccessControl": "public-read"},
        {"AccessControl": "public-read-write"},
        {"AccessControl": {"Ref": "Mode"}},
        {"AccessControl": {"Fn::If": ["Create", "Private", "private"]}},
        {"AccessControl": "{{resolve:oos:example}}"},
        {"Other": "Private"},
    ],
)
def test_allowed_or_unknown_values_are_not_blocked(properties):
    bucket = {"Type": "ALIYUN::OSS::Bucket", "Properties": properties}
    assert not _validate({"Bucket": bucket}, context=_observed_acl()).is_error


def test_observed_enums_use_existing_constant_folding_without_exposing_parameter_values():
    ctx = _observed_acl()
    bucket = {"Type": "ALIYUN::OSS::Bucket", "Properties": {"AccessControl": {"Ref": "Mode"}}}
    result = _validate({"Bucket": bucket}, context=ctx, bindings={"Mode": "do-not-echo"})
    assert result.is_error and "ROS5111" in result.content and "do-not-echo" not in result.content
    bucket["Condition"] = "Create"
    assert not _validate({"Bucket": bucket}, context=ctx, bindings={"Mode": "skip"}).is_error
    assert _validate({"Bucket": bucket}, context=ctx, bindings={"Mode": "create"}).is_error


def test_enums_are_scoped_to_matching_type_and_replaced_on_refresh():
    ctx = _observed_acl()
    kind = "ALIYUN::VPC::EIP"
    props = {"Mode": {"Type": "string", "Constraints": [{"AllowedValues": ["Standard", "Enhanced"]}]}}
    body = {"ResourceType": kind, "Properties": props}
    resource = {"Ip": {"Type": kind, "Properties": {"Mode": "Other"}}}
    remember_resource_schema(ctx, "ALIYUN::OSS::Bucket", body)
    assert not _validate(resource, context=ctx).is_error
    remember_resource_schema(ctx, kind, body)
    assert _validate(resource, context=ctx).report.counts_by_code["ROS5111"] == 1
    props["Mode"].pop("Constraints")
    remember_resource_schema(ctx, kind, body)
    assert not _validate(resource, context=ctx).is_error
    assert set(ctx.ros_allowed_values) == {"ALIYUN::OSS::Bucket"}


@pytest.mark.parametrize("choices", [None, [], "a", ["a", None], [{"name": "a"}], list(range(257))])
def test_partial_or_malformed_enum_is_not_evidence(choices):
    kind = "ALIYUN::OSS::Bucket"
    ctx = _observed_acl()
    prop = {"Type": "string", "Constraints": [{"AllowedValues": choices}]}
    remember_resource_schema(ctx, kind, {"ResourceType": kind, "Properties": {"AccessControl": prop}})
    assert not ctx.ros_allowed_values


def test_oos_parameter_name_is_not_an_enum_value():
    bucket = {"Type": "ALIYUN::OSS::Bucket", "Properties": {"AccessControl": {"Ref": "Acl"}}}
    params = {"Acl": {"Type": "ALIYUN::OOS::Parameter::Value", "Default": "acl-setting"}}
    assert not _validate({"Bucket": bucket}, context=_observed_acl(), parameters=params).is_error


def test_observed_numeric_enum_defers_coercions_to_ros():
    ctx = ToolContext(ros_allowed_values={})
    kind = "ALIYUN::Example::Service"
    schema = {"Type": "integer", "Constraints": [{"AllowedValues": [1, 2]}]}
    remember_resource_schema(ctx, kind, {"ResourceType": kind, "Properties": {"Tier": schema}})
    for value, blocked in [(1, False), ("01", False), (3, True)]:
        resource = {"Service": {"Type": kind, "Properties": {"Tier": value}}}
        assert _validate(resource, context=ctx).is_error is blocked
