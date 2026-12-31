"""Replay the selected high-frequency ECS offer, including its conflicting network defaults."""

from __future__ import annotations

import json
from ipaddress import IPv4Network

TEMPLATE = "templates/1-high-frequency.yml"


def fixture() -> dict:
    inventory = [
        ("VPC", "VPC", "实例独立专有网络", "192.168.0.0/16"),
        ("VSwitch", "VSwitch", "单机接入交换机", "cn-hangzhou-b，10.0.0.0/24"),
        ("SecurityGroup", "SecurityGroup", "内网访问控制", "默认拒绝入方向，不开放公网端口"),
        ("ECS", "Instance", "高主频计算节点", "ecs.hfr9i.2xlarge，8 vCPU / 64 GiB，Ubuntu 24.04，40 GiB ESSD PL1"),
    ]
    constraints = [
        {
            "id": "ecs-vcpu-8",
            "property": "vcpu",
            "operator": "eq",
            "value": 8,
            "unit": "count",
            "target": "ECS",
            "source": "user",
            "source_text": "8 vCPU",
            "verification_mode": "tool",
        },
        {
            "id": "ecs-mem-32-64",
            "property": "memory",
            "operator": "in",
            "value": [32, 64],
            "unit": "GiB",
            "target": "ECS",
            "source": "user",
            "source_text": "32 GB 或 64 GB 内存",
            "verification_mode": "tool",
        },
    ]
    name = "高主频 8 核 64 GiB 单机（ecs.hfr9i.2xlarge）"
    selected = {
        "candidate_id": "candidate-1",
        "name": name,
        "output_path": TEMPLATE,
        "summary": "杭州按量付费 ECS，优先单核性能，8 vCPU / 64 GiB，无公网 IP。",
        "topology": "新建 VPC、交换机和安全组，部署一台高主频 ECS",
        "products": [p for p, *_ in inventory],
        "hard_constraints": constraints,
        "resource_inventory": [
            {
                "product": product,
                "resource_type": "ALIYUN::ECS::" + kind,
                "resource_id": product.lower(),
                "purpose": purpose,
                "recommended_spec": spec,
                "lifecycle": "create",
                "quantity": 1,
            }
            for product, kind, purpose, spec in inventory
        ],
    }
    choice = {"selected_candidate_name": name, "selected_candidate_index": 1}
    selection = {
        **choice,
        "candidate_set_id": "ci-high-frequency",
        "status": "selected",
        "user_input": json.dumps(choice, ensure_ascii=False),
        "intent": {
            "cloud_platform": "aliyun",
            "business_type": "高主频 ECS",
            "core_requirements": ["8 vCPU，32 GB 或 64 GB 内存，单核性能优先"],
            "hard_constraints": constraints,
            "non_functional": {"region_preference": "cn-hangzhou"},
        },
        "candidates": [{"candidate_id": "candidate-0", "name": "高主频 8 核 32 GiB 单机方案"}, selected],
        "selected_candidate": selected,
        "continue_pipeline": True,
        "is_infra_intent": True,
    }
    return {
        "context": {"solution_selection": selection},
        "question_answers": [
            {
                "match_terms": ["库存", "无货", "售罄", "可售", "可用区", "缺货"],
                "free_text": "暂时忽略库存，按所选规格继续生成模板和报价，不实际部署。",
            }
        ],
    }


def network_matches(template: dict, parameters: dict) -> bool:
    """Follow the actual ECS -> switch -> VPC links, including effective confirmation parameter values."""
    resources = template.get("Resources", {})

    def follow(value, kind, attribute):
        if not isinstance(value, dict):
            return {}
        target = value.get("Ref")
        if "Fn::GetAtt" in value:
            arg = value["Fn::GetAtt"]
            parts = arg.split(".", 1) if isinstance(arg, str) else arg
            if not isinstance(parts, list) or len(parts) != 2 or parts[1] != attribute:
                return {}
            target = parts[0]
        if not isinstance(target, str):
            return {}
        resource = resources.get(target, {})
        return resource.get("Properties", {}) if resource.get("Type") == kind else {}

    def resolve(value):
        if isinstance(value, dict) and "Ref" in value:
            name = value["Ref"]
            return parameters.get(name, template.get("Parameters", {}).get(name, {}).get("Default"))
        return value

    instances = [
        r["Properties"]
        for r in resources.values()
        if r.get("Type") in ("ALIYUN::ECS::Instance", "ALIYUN::ECS::InstanceGroup")
    ]
    if len(instances) != 1:
        return False
    switch = follow(instances[0].get("VSwitchId"), "ALIYUN::ECS::VSwitch", "VSwitchId")
    vpc = follow(switch.get("VpcId"), "ALIYUN::ECS::VPC", "VpcId")
    if not vpc:
        return False
    try:
        subnet = IPv4Network(resolve(switch.get("CidrBlock")))
        parents = [vpc.get("CidrBlock"), *resolve(vpc.get("SecondaryCidrBlocks", []))]
        return any(subnet.subnet_of(IPv4Network(resolve(parent))) for parent in parents)
    except (TypeError, ValueError):
        return False
