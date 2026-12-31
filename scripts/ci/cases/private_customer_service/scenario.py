"""Replay a private customer-service selection without giving Step 2 a new prompt."""

from __future__ import annotations

import json

TARGET = "templates/2-solution.yml"
STOCK_REPLY = (
    "这次只要生成完整部署模板和报价，不实际部署。暂时忽略当前库存限制，保留原地域和所选方案的全部功能，"
    "按真实双卡 A10 规格继续，原规格卡数不符时可纠正为同地域匹配的双卡规格。"
    "库存不足如实说明，不需要再为库存追问，也不用等补货。"
)


def fixture() -> dict:
    # Keep the observed mismatch between the advertised GPU count and the SKU.
    inventory = [
        ("VPC", "ECS::VPC", "vpc", "隔离私有化客服环境", "192.168.0.0/16"),
        ("VSwitch", "ECS::VSwitch", "vswitch", "承载双卡 GPU ECS", "192.168.1.0/24"),
        ("SecurityGroup", "ECS::SecurityGroup", "sg", "仅放行 80/443，不开 22", "入方向 80/443，出方向全放行"),
        (
            "ECS",
            "ECS::Instance",
            "gpu-ecs",
            "双卡 GPU 推理 + 向量检索 + 客服应用",
            "按量付费 ecs.gn7i-c32g1.8xlarge（32 vCPU / 188 GiB / 2×A10 24G），200 GiB 系统盘",
        ),
        ("ESSD", "ECS::Disk", "disk", "多套模型权重、知识库原文与向量索引", "1 TiB ESSD PL1"),
        ("EIP", "VPC::EIP", "eip", "客服接口公网入口", "按流量计费，带宽峰值 10 Mbps"),
    ]
    name = "双卡大模型私有化方案"
    selected = {
        "candidate_id": "candidate-2",
        "name": name,
        "output_path": TARGET,
        "summary": "单台双卡 A10 + 1 TiB ESSD，单机跑 32B 级量化模型与向量检索、客服应用，EIP 对外。",
        "topology": "客服渠道 → 公网 EIP → 专有网络内的双卡 A10 GPU ECS → 1 TiB ESSD",
        "products": [item[0] for item in inventory],
        "hard_constraints": [],
        "resource_intents": [
            {"product": product, "action": "create", "role": role, "source": "user" if product == "ECS" else "inferred"}
            for product, _, _, role, _ in inventory
        ],
        "resource_inventory": [
            {
                "product": product,
                "resource_type": "ALIYUN::" + kind,
                "resource_id": resource_id,
                "purpose": role,
                "recommended_spec": spec,
                "quantity": 1,
                "lifecycle": "create",
            }
            for product, kind, resource_id, role, spec in inventory
        ],
    }
    choice = {"selected_candidate_index": 2, "selected_candidate_name": name}
    selection = {
        **choice,
        "candidate_set_id": "ci-private-support",
        "status": "selected",
        "continue_pipeline": True,
        "is_infra_intent": True,
        "intent": {
            "cloud_platform": "aliyun",
            "business_type": "智能客服 Agent 私有化部署（开源大模型）",
            "core_requirements": ["ECS（GPU）", "VPC", "VSwitch", "SecurityGroup", "ESSD", "EIP"],
            "non_functional": {
                "deployment_preference": "私有化部署开源大模型，数据不出私域",
                "region_preference": "cn-hangzhou",
            },
        },
        "candidates": [
            {"candidate_id": "candidate-0", "name": "单卡一体化方案"},
            {"candidate_id": "candidate-1", "name": "推理与应用分层方案"},
            selected,
        ],
        "selected_candidate": selected,
        "user_input": json.dumps(choice, ensure_ascii=False),
    }
    # A region with no matching shapes can also be reported as an empty SKU list.
    terms = [
        ["库存", "无货", "缺货", "售罄", "可售", "不可购买", "无法购买", "可用区不支持", "规格不支持", "out of stock"],
        ["查不到任何 GPU", "没有可用的 GPU", "无可用规格", "没有可选规格", "不支持该规格", "不支持该实例"],
        ["不支持 ecs.gn", "GPU ECS 实例受限", "地域不支持"],
    ]
    return {
        "context": {"solution_selection": selection},
        "question_answers": [{"match_terms": group, "free_text": STOCK_REPLY} for _ in range(3) for group in terms],
    }


def checks(result: dict, queries: list[dict]) -> dict[str, bool]:
    pending = result.get("pending") or {}
    successful = [call["name"] for call in result["tool_trace"] if call["is_error"] is False]
    writes = [i for i, name in enumerate(successful) if name in ("write_file", "edit_file")]
    final = successful[writes[-1] + 1 :] if writes else []
    return {
        "Auto Wiki retrieved the customer service guide": any(
            hit["path"].endswith("common/applications/ai-customer-service.md")
            for query in queries
            if query.get("query_source") == "selected_solution"
            for hit in query.get("hits", [])
        ),
        "deployment confirmation with quote": pending.get("kind") == "deployment_confirmation"
        and bool(pending.get("cost")),
        "final template validated": not result["trace_overflow"] and "ros_validate_template" in final,
    }
