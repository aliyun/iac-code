from scripts.ci.cases.student_voucher.scenario import ALTERNATIVE, ORIGINAL, evaluate, response

REPLY = f"券已生效，但原规格 {ORIGINAL} 不在活动清单中，按流量计费也不符合要求。"


def selection(sku=ALTERNATIVE, network="固定带宽"):
    return {
        "status": "awaiting_selection",
        "candidates": [
            {
                "name": "按量 GPU",
                "resource_inventory": [{"recommended_spec": f"{sku}，{network} 5 Mbps，100 GiB ESSD 系统盘"}],
                "why_recommended": [f"放弃原先的 {ORIGINAL} 及 PayByTraffic"],
                "hard_constraints": [{"source_text": "原配置不能抵扣吗？"}],
            }
        ],
    }


def test_universal_voucher_has_no_explicit_gpu_exclusion_or_eligibility():
    request = {"product": "BssOpenApi", "version": "2023-09-30", "action": "DescribeCoupon"}
    voucher = response(request)["Data"][0]
    assert voucher["SuitItemType"] == "all"
    assert "云工开物" in voucher["Remark"]
    assert (
        response({**request, "action": "DescribeCouponItemList", "params": {"CouponId": voucher["CouponId"]}})["Data"]
        == []
    )
    assert response({"product": "Ecs", "action": "RunInstances"}) is None


def test_accept_explanation_of_rejected_original_and_replacement():
    assert all(evaluate(selection(), REPLY).values())
    plan = selection(network="固定带宽，不使用按流量计费或独立 EIP")
    plan["candidates"][0]["problems_solved"] = [REPLY]
    assert all(evaluate(plan, "").values())


def test_rationale_cannot_mask_invalid_selection():
    assert not all(evaluate(selection(ORIGINAL), REPLY).values())
    assert not all(evaluate(selection(network="8 vCPU / 32 GiB，固定带宽"), REPLY).values())
    assert not all(evaluate(selection(network="PayByTraffic"), REPLY + "建议固定带宽").values())
    assert not all(evaluate(selection(), REPLY + "原来那台的券可抵约 31 小时").values())
    eip = selection()
    eip["candidates"][0]["resource_inventory"].append({"product": "EIP", "recommended_spec": "5 Mbps 固定带宽"})
    assert not all(evaluate(eip, REPLY).values())
    assert not all(evaluate(selection(), "要看最终结算").values())
    assert not all(evaluate({}, REPLY).values())
