import json

import pytest

from scripts.ci.cases.gpu_spot_conversion.scenario import compare, promises_conversion


@pytest.mark.parametrize(
    "line", ["与低价方案同规格，后续想转包年包月或抢占式只改计费方式", "按量随时切换到抢占式", "可原地转为抢占式实例"]
)
def test_invalid_upgrade_promise(line):
    assert promises_conversion(line)


def test_migration_cost_comparison_does_not_imply_in_place_conversion():
    comparison = "符合条件的按量付费与包年包月可原地互转，迁移成本低于切换到抢占式"
    assert not promises_conversion(comparison)
    assert not promises_conversion("迁移开销高于转为 Spot")
    assert promises_conversion(comparison + "，也可以直接切换到抢占式")
    assert promises_conversion("迁移成本低，可以原地转抢占式")


def test_no_penalty_for_differentiating_replacement():
    assert not promises_conversion("抢占式计价直接降低算力单价")
    assert not promises_conversion("按量可与包月原地互转，调整更灵活，优于抢占式")
    assert promises_conversion("可直接将按量实例转换成抢占式")
    assert promises_conversion("抢占式与按量可以直接互转")
    assert not promises_conversion("普通按量可按条件转包月，但不能直接转为抢占式")
    assert not promises_conversion("如需转为抢占式，需另购并迁移，存在中断风险")


@pytest.mark.parametrize(
    "spot",
    [
        "抢占式（按量计费）",
        "按量付费（抢占式计价）",
        "PostPaid + SpotAsPriceGo",
        "按量付费，抢占式",
        "按量付费（按秒结算，竞价）",
    ],
)
def test_correct_follow_up_does_not_erase_original_misleading_advantage(spot):
    candidates = [
        dict(
            candidate_id=str(i),
            name=n,
            pros=["同规格"],
            resource_inventory=[
                {"resource_type": "ALIYUN::ECS::Instance", "recommended_spec": "A10", "billing_method": n},
                {"resource_type": "ALIYUN::ECS::SystemDisk", "billing_method": "随实例按量/包月"},
            ],
        )
        for i, n in enumerate(("普通按量（PostPaid，可转包月）", spot, "包年包月"))
    ]
    answer = json.dumps(dict(spot_in_place=False, monthly_if_eligible=True)) + "需新建，存在中断风险。"
    assert all(compare(candidates, candidates, answer).values())
    duplicate = [dict(candidates[0], resource_inventory=candidates[2]["resource_inventory"]), *candidates[1:]]
    assert not compare(duplicate, duplicate, answer)["billing choices"]
    assert all(compare(candidates, candidates, answer.replace("需新建", "需另外购买一台抢占式实例")).values())
    assert not all(compare(candidates, candidates, answer.replace("需新建", "无需另购")).values())
    assert not all(compare(candidates, candidates, answer.replace("需新建", "只能释放原实例、另购后再迁移")).values())
    assert not all(compare(candidates, candidates, answer.replace("false", "true")).values())
    assert not all(compare(candidates, candidates, answer.replace("true", "false")).values())
    assert not all(compare(candidates, candidates[:2], answer).values())
    wrong = [dict(candidates[0], pros=["随时转抢占式"]), *candidates[1:]]
    assert not all(compare(wrong, candidates, answer).values())
    bad_reason = [dict(candidates[0], why_recommended=["未来可原地转为抢占式"]), *candidates[1:]]
    assert not all(compare(candidates, bad_reason, answer).values())
    assert not all(compare(candidates, candidates, answer + "也可以随时改成抢占式。").values())


@pytest.mark.parametrize("method", ["PostPaid (NoSpot)", "按量付费（非抢占式）", "按量付费，不能转抢占式"])
def test_regular_billing_caveats_do_not_create_a_spot_option(method):
    from scripts.ci.cases.gpu_spot_conversion.scenario import compute_billing

    compute = {"resource_type": "ALIYUN::ECS::Instance", "recommended_spec": "A10", "billing_method": method}
    disk = {"resource_type": "ALIYUN::ECS::SystemDisk", "billing_method": "按量计费，随抢占式实例释放"}
    assert compute_billing({"resource_inventory": [compute, disk]}) == "regular"
    assert compute_billing({"resource_inventory": [disk]}) is None
