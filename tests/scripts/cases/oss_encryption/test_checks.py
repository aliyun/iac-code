"""Check the guide against ROS metadata and exercise the historical failure."""

import json
from pathlib import Path

from scripts.ci.cases.oss_encryption.checks import stack_checks


def test_guide_uses_ros_property_and_required_algorithm():
    source = Path(__file__).resolve().parents[4] / "src/iac_code"
    types = json.loads((source / "pipeline/engine/architecture_metas/config.json").read_text(encoding="utf-8"))
    bucket = next(t for t in types if t["ResourceType"].get("ROS") == "ALIYUN::OSS::Bucket")
    prop = next(p for p in bucket["Properties"] if p.get("Terraform") == "server_side_encryption_rule")
    assert any(p["ROS"] == "SSEAlgorithm" and p["Required"] for p in prop["Properties"])
    guide = (source / "knowledge/clouds/aliyun/products/oss/data-protection-lifecycle.md").read_text(encoding="utf-8")
    assert f"{prop['ROS']}.SSEAlgorithm" in guide
    assert "`AES256`" in guide
    assert "ServerSideEncryptionRule.SSEAlgorithm" not in guide


def test_no_missing_or_wrong_encryption_can_pass():
    bucket = {"BucketName": "sample-encrypted-bucket"}
    resources = {
        "Compute": {"Type": "ALIYUN::ECS::InstanceGroup"},
        "Database": {"Type": "ALIYUN::RDS::DBInstance"},
        "Files": {"Type": "ALIYUN::OSS::Bucket", "Properties": bucket},
    }
    template = {"Resources": resources}
    assert not all(stack_checks(template).values())
    bucket["ServerSideEncryptionRule"] = {"SSEAlgorithm": "AES256"}
    assert not all(stack_checks(template).values())
    bucket["ServerSideEncryptionConfiguration"] = bucket.pop("ServerSideEncryptionRule")
    assert all(stack_checks(template).values())
    bucket["ServerSideEncryptionConfiguration"]["SSEAlgorithm"] = "KMS"
    assert not all(stack_checks(template).values())
    del resources["Files"]
    assert not all(stack_checks(template).values())
