"""Validate the selected stack without assuming a particular logical resource ID."""

from __future__ import annotations


def stack_checks(template: dict) -> dict[str, bool]:
    resources = list(template.get("Resources", {}).values())
    types = {resource.get("Type") for resource in resources}
    buckets = [r.get("Properties") or {} for r in resources if r.get("Type") == "ALIYUN::OSS::Bucket"]
    parameters = template.get("Parameters", {})

    def encrypted(bucket):
        config = bucket.get("ServerSideEncryptionConfiguration")
        if not isinstance(config, dict) or "ServerSideEncryptionRule" in bucket:
            return False
        algorithm = config.get("SSEAlgorithm")
        if isinstance(algorithm, dict) and set(algorithm) == {"Ref"}:
            algorithm = parameters.get(algorithm["Ref"], {}).get("Default")
        return algorithm == "AES256"

    return {
        "selected ECS and RDS resources present": bool(types & {"ALIYUN::ECS::Instance", "ALIYUN::ECS::InstanceGroup"})
        and "ALIYUN::RDS::DBInstance" in types,
        "OSS bucket is named": bool(buckets) and all(b.get("BucketName") for b in buckets),
        "OSS uses the ROS AES256 configuration": bool(buckets) and all(map(encrypted, buckets)),
    }
