"""Selected-solution retrieval stays about the work to deliver, even under large upstream payloads."""

from copy import deepcopy

import pytest

from iac_code.pipeline.selling_solution_first.hooks.wiki_seed import selected_solution_seed
from iac_code.services.token_counter import TokenCounter
from iac_code.services.wiki_auto_search import extraction_input


def test_selected_solution_keeps_business_constraints_and_roles_under_budget():
    role = {"product": "ECS", "action": "create", "role": "运行推理和向量检索，提供问答服务"}
    choice = {
        "name": "自建问答系统",
        "resource_intents": [
            role,
            role,
            {"product": "OSS", "action": "use_existing", "role": "保存原文"},
            {"product": "KMS", "action": "reference", "role": "管理密钥"},
            {"product": "EIP", "action": "forbid"},
        ],
        "summary": "内网访问 " + "推荐规格" * 1000,
        "topology": "应用 → 索引",
        "products": ["ECS", "OSS", "KMS"],
        "resource_inventory": [{"recommended_spec": "unused-stock"}],
        "rough_cost": "unused-price",
    }
    selection = {
        "intent": {
            "business_type": "智能客服",
            "core_requirements": ["私有化", "知识库"],
            "non_functional": {"privacy": "数据不出域", "access_key": "unused-ak"},
            "hard_constraints": [
                {"target": "ECS", "property": "vCPU", "operator": "gte", "value": 16, "source_text": "unused-raw"},
                {"target": "ECS", "property": "Password", "value": "unused-password"},
            ],
            "additional_notes": "unused-notes",
        },
        "user_input": "unused-input",
        "selected_candidate": choice,
        "candidates": [{"name": "unused-alternative"}, choice],
    }
    original = deepcopy(selection)
    seed = selected_solution_seed(selection)
    assert selection == original
    assert extraction_input(seed, [], TokenCounter())["input"] == seed
    assert seed.startswith("Business goal: 智能客服")
    assert "Core requirements: 私有化; 知识库" in seed
    assert "Resource roles: create ECS 运行推理和向量检索，提供问答服务" in seed
    assert "unused" not in seed
    assert seed.count(role["role"]) == 1
    for part in (
        "私有化",
        "知识库",
        "数据不出域",
        "vCPU gte 16",
        "自建问答系统",
        "应用 → 索引",
        "use_existing OSS 保存原文",
        "reference KMS 管理密钥",
        "forbid EIP",
    ):
        assert part in seed


def test_legacy_candidate_intent_and_plain_product_selection():
    choice = {"name": "弹性计算", "products": ["ECS"]}
    assert selected_solution_seed({"selected_candidate": choice}) == "Selected solution: 弹性计算\nProducts: ECS"
    choice["intent"] = {"business_type": "计算集群"}
    assert "计算集群" in selected_solution_seed({"selected_candidate": choice})


@pytest.mark.parametrize("selection", [None, {}, {"selection_valid": False, "selected_candidate": {"name": "old"}}])
def test_invalid_or_stale_choice_is_not_retrieved(selection):
    assert not selected_solution_seed(selection)
