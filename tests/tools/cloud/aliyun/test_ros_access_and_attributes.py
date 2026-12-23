"""Offline ROS cross-resource diagnostics and query-local resource evidence."""

import json

import pytest

from iac_code.tools.base import ToolContext, ToolResult
from iac_code.tools.cloud.aliyun.ros_validation.model import Severity, display_path
from iac_code.tools.cloud.aliyun.ros_validation.outcome import attach_ros_validation, with_validation_review
from iac_code.tools.cloud.aliyun.ros_validation.resource_value_specs import (
    DEFAULT_RESOURCE_SPECS,
    remember_resource_attributes,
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
        review = with_validation_review("ros_validate_template", text, result)
        assert "Resolve ROS5109" in review
        assert "Do not add clients to another group" in review
        assert review.count("SecurityGroupId: {Ref: A}") == 1
    resources["Cache"]["Properties"]["SecurityGroupId"] = {"Ref": "A"}
    fixed = attach_ros_validation(remote, _validate(resources))
    assert "ROS5109" not in with_validation_review("ros_validate_template", fixed.content, fixed)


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


@pytest.mark.parametrize(
    ("kind", "field"),
    [
        ("ALIYUN::RDS::DBInstance", "SecurityIPList"),
        ("ALIYUN::MONGODB::Instance", "SecurityIPArray"),
        ("ALIYUN::POLARDB::DBCluster", "SecurityIPList"),
    ],
)
def test_network_access_warning_is_not_a_block(kind, field):
    result = _validate({"Database": {"Type": kind, "Properties": {field: "10.0.0.1, ::/0"}}})
    assert not result.is_error
    assert any(item.code == "ROS5107" and item.severity is Severity.WARNING for item in result.report.diagnostics)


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
        content = with_validation_review("ros_validate_template", result.content, result)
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
    assert with_validation_review(tool_name, result.content, result) == result.content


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
    remember_resource_attributes(cache, "ALIYUN::ECS::SecurityGroup", body)
    assert not cache
    remember_resource_attributes(cache, kind, body)
    assert cache == {kind: {"ConnectionString"}}
    ctx = ToolContext(ros_resource_attributes=cache)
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
