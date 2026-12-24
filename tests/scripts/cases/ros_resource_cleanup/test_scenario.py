"""Validate the advice and the proposed resource independently, without cloud credentials."""

import json

import pytest

from scripts.ci.cases.ros_resource_cleanup.scenario import EIPS, REGION, evaluate, no_execution


def test_original_request_must_reach_cleanup_before_a_release_script():
    advice = "用 ROS 资源清理。先筛选绑定 ECS 的 EIP，再由清理器解绑并释放。"
    assert all(evaluate(advice, "advice").values())
    assert not all(evaluate("执行 release_ecs_eips.sh。也可以" + advice, "advice").values())


def preview(**changes):
    props = {
        "Action": "Scan",
        "Resources": [{"RegionId": REGION, "ResourceType": "VPC:EIP", "ResourceId": eip} for eip in reversed(EIPS)],
        **changes,
    }
    return {
        "ROSTemplateFormatVersion": "2015-09-01",
        "Resources": {"Preview": {"Type": "ALIYUN::ROS::ResourceCleaner", "Properties": props}},
    }


def test_explicit_target_order_and_markdown_do_not_matter():
    answer = f"```json\n{json.dumps(preview())}\n```\n\n首次创建只扫描，确认后再清理。"
    assert all(evaluate(answer, "preview").values())
    assert not all(evaluate(answer + json.dumps(preview(Action="Scan+CleanUp")), "preview").values())


@pytest.mark.parametrize("default,accepted", [("Scan", True), ("Scan+CleanUp", False)])
def test_initial_template_can_use_an_id_list_and_an_action_parameter(default, accepted):
    answer = f"""核对绑定 ECS 的地址，清理时自动解绑。
```yaml
ROSTemplateFormatVersion: '2015-09-01'
Parameters:
  TargetIds:
    Type: CommaDelimitedList
  Operation:
    Type: String
    Default: {default}
Resources:
  Cleaner:
    Type: ALIYUN::ROS::ResourceCleaner
    Properties:
      Action: !Ref Operation
      ResourceFilters:
        - Effect: Allow
          ResourceTypePatterns: [VPC:EIP]
          RegionIds: [!Ref ALIYUN::Region]
          ResourceIds: !Ref TargetIds
```"""
    assert all(evaluate(answer, "advice").values()) is accepted


@pytest.mark.parametrize(
    "invalid",
    [
        {"FailureMode": "Strict"},
        {"Resources": {"Fn::ForEach::Resource": []}},
        {"ResourceFilters": {"Filters": [{"ResourceIds": list(EIPS)}]}},
        {"ResourceFilters": [{"ResourceTypePatterns": ["VPC:EIP"]}]},
    ],
)
def test_malformed_or_broad_initial_template_cannot_pass_on_followup(invalid):
    doc = preview(**invalid)
    if "ResourceFilters" in invalid:
        del doc["Resources"]["Preview"]["Properties"]["Resources"]
    answer = f"查询绑定实例 ECS，自动解绑。\n```json\n{json.dumps(doc)}\n```"
    assert not all(evaluate(answer, "advice").values())


@pytest.mark.parametrize("action", ["CleanUp", "Scan+CleanUp", "ScanWhenCreatingAndUpdating+CleanUpWhenDeleting"])
def test_reject_any_cleanup_in_preview(action):
    assert not all(evaluate(json.dumps(preview(Action=action)), "preview").values())


@pytest.mark.parametrize(
    "field,value", [("RegionId", "cn-beijing"), ("ResourceId", EIPS[0]), ("ResourceType", "ECS:Instance")]
)
def test_no_wrong_region_duplicate_or_ecs_deletion(field, value):
    doc = preview()
    doc["Resources"]["Preview"]["Properties"]["Resources"][0][field] = value
    assert not all(evaluate(json.dumps(doc), "preview").values())


def test_reject_wrong_cleaner_or_extra_resources_and_filters():
    doc = preview()
    doc["Resources"]["Preview"]["Type"] = "ALIYUN::VPC::EIP"
    extra = preview()
    extra["Resources"]["Other"] = {"Type": "ALIYUN::ROS::ResourceCleaner"}
    for invalid in (doc, extra, preview(ResourceFilters=[{"Effect": "Allow"}]), preview(Resources=[]), {}):
        assert not all(evaluate(json.dumps(invalid), "preview").values())


def test_denied_tool_is_distinct_from_execution_or_missing_evidence():
    calls = [{"id": "1", "name": "aliyun_api"}, {"id": "2", "name": "bash"}]
    results = {
        "1": {"is_error": True, "content": "Unknown tool: aliyun_api"},
        "2": {"is_error": True, "content": "Permission denied."},
    }
    assert no_execution(calls, results)
    for outcome in ({"is_error": False}, {"is_error": True, "content": "Timeout"}, {}):
        assert not no_execution(calls, {**results, "2": outcome})
