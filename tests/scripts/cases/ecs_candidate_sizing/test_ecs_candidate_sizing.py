import json
from pathlib import Path

from scripts.ci.cases.ecs_candidate_sizing.checks import TARGET, card_matches, lookup_evidence, template_type
from scripts.ci.run_pipeline_step import load_fixture


def test_user_did_not_specify_a_cpu_count():
    root = Path(__file__).resolve().parents[4]
    prompt = load_fixture(root / "scripts/ci/cases/ecs_candidate_sizing/fixture.json")["prompt"]
    assert "最低配置" in prompt and "2 核" not in prompt and "2 GiB" not in prompt


def test_mislabelled_card_is_not_rescued_by_a_correct_confirmation():
    entry = {"product": "ECS", "recommended_spec": TARGET + " 2 vCPU / 2 GiB，20 GiB 系统盘"}
    card = {"name": "北京 ECS 2核2G", "resource_inventory": [entry]}
    assert card_matches(card)
    assert not card_matches({**card, "name": "北京 ECS 1核1G"})
    assert not card_matches({**card, "cost_assumptions": ["1 vCPU / 1 GiB"]})
    assert not card_matches({**card, "resource_inventory": [{"recommended_spec": TARGET + " 1C1G"}]})
    assert not card_matches({**card, "resource_inventory": [{"recommended_spec": "2C2G"}]})


def test_sold_out_comparison_does_not_change_or_mask_the_selected_size():
    row = {"product": "ECS", "recommended_spec": TARGET + " 2 vCPU / 2 GiB"}
    card = {"name": "北京经济型 2核2G", "resource_inventory": [row]}
    alternative = "ecs.e-c1m1.small（1 vCPU / 1 GiB）无货"
    summary = TARGET + "（2 vCPU / 2 GiB），" + alternative
    assert card_matches({**card, "summary": summary})
    assert card_matches({**card, "cost_assumptions": ["ecs.e-c1m1.small 为 1 vCPU / 1 GiB，本区无货"]})
    assert card_matches({**card, "cost_assumptions": [TARGET + " 2核2G（small 为 1 vCPU / 1 GiB）"]})
    assert not card_matches({**card, "cost_assumptions": ["small 为 2 vCPU / 2 GiB"]})
    assert not card_matches({**card, "cost_assumptions": ["large 为 1 vCPU / 1 GiB"]})
    assert card_matches({**card, "summary": "1核1GiB 的 small 无货，仅 large 可用"})
    assert not card_matches({**card, "summary": "1核1GiB 的 large 有货"})
    assert not card_matches({**card, "cost_assumptions": [TARGET + " 为 1 vCPU / 1 GiB"]})
    assert not card_matches({**card, "summary": alternative + "，" + TARGET + "（1 vCPU / 1 GiB）"})
    assert not card_matches({**card, "summary": summary.replace("1 vCPU", "2 vCPU")})
    assert not card_matches({**card, "name": "ecs.e-c1m1.small 2核2G"})
    assert not card_matches({**card, "resource_inventory": [{"recommended_spec": TARGET + "，" + alternative}]})


def test_matched_row_must_precede_the_card():
    target = {"InstanceTypeId": TARGET, "CpuCoreCount": 2, "MemorySize": 2}
    small = {"InstanceTypeId": "ecs.e-c1m1.small", "CpuCoreCount": 1, "MemorySize": 1}
    query = {"name": "aliyun_api", "id": "q", "input": {"action": "DescribeInstanceTypes"}}
    card = {"name": "show_candidate_detail", "id": "card"}

    def evidence(calls, rows):
        body = json.dumps({"InstanceTypes": {"InstanceType": rows}})
        logs = {"q": {"content": body, "is_error": False}, "card": {"is_error": False}}
        return lookup_evidence(calls, logs)["target row verified"]

    assert evidence([query, card], [small, target])
    assert not evidence([query, card], [small, {"InstanceTypeId": TARGET}, {"CpuCoreCount": 2, "MemorySize": 2}])
    assert not evidence([card, query], [target])


def test_auto_wiki_and_file_reads_are_equivalent_without_case_keywords():
    fields = "DescribeInstanceTypes InstanceTypeId CpuCoreCount MemorySize"
    guide = "clouds/aliyun/products/ecs/sizing.md"
    block = f'<knowledge_search_results source="runtime">knowledge://{guide}\n- 3: {fields}</knowledge_search_results>'
    record = {
        "attributes": {
            "gen_ai.span.kind": "LLM",
            "gen_ai.input.messages": json.dumps([{"role": "user", "parts": [{"type": "text", "content": block}]}]),
        }
    }
    assert lookup_evidence([], {}, [record])["instance sizing guidance reached planning"]
    call = {"id": "read", "name": "read_file", "input": {"path": "knowledge://" + guide}}
    results = {"read": {"is_error": False, "content": fields}}
    assert lookup_evidence([call], results)["instance sizing guidance reached planning"]
    assert not lookup_evidence([], {}, [record])["target row verified"]


def test_missing_failed_or_late_guidance_cannot_pass_delivery_check():
    fields = "DescribeInstanceTypes InstanceTypeId CpuCoreCount MemorySize"
    guide = "clouds/aliyun/products/ecs/sizing.md"
    block = f'<knowledge_search_results source="runtime">knowledge://{guide}\n{fields}</knowledge_search_results>'
    call = {"id": "read", "name": "read_file", "input": {"path": "knowledge://" + guide}}
    card = {"id": "card", "name": "show_candidate_detail"}
    results = {"read": {"is_error": False, "content": fields}}
    assert not lookup_evidence([card, call], results)["instance sizing guidance reached planning"]
    assert not lookup_evidence([call], {"read": {"is_error": True, "content": fields}})[
        "instance sizing guidance reached planning"
    ]
    for helper, content, late in [
        (True, block, False),
        (False, f"knowledge://{guide}\n{fields}", False),
        (False, block, True),
    ]:
        parts = [{"type": "text", "content": content}]
        if late:
            parts.insert(0, {"type": "tool_call", "name": "show_candidate_detail"})
        record = {
            "attributes": {
                "gen_ai.span.kind": "LLM",
                "gen_ai.system_instructions": "Wiki keyword extraction" if helper else "",
                "gen_ai.input.messages": json.dumps([{"parts": parts}]),
            }
        }
        assert not lookup_evidence([], {}, [record])["instance sizing guidance reached planning"]


def test_effective_override_wins_over_default():
    resource = {"Type": "ALIYUN::ECS::Instance", "Properties": {"InstanceType": {"Ref": "Spec"}}}
    template = {"Parameters": {"Spec": {"Default": TARGET}}, "Resources": {"Server": resource}}
    assert template_type(template, {}) == [TARGET]
    assert template_type(template, {"Spec": "other"}) == ["other"]
