from typing import Any

import pytest

from scripts.ci.cases.gpu_stop_charges.scenario import compare, unconditional


@pytest.mark.parametrize(
    "claim", ["随用随停，停机即不计计算费", "停机后不再产生计算费", "按量计费，停机即停止计算费", "普通停机也免算力费"]
)
def test_unconditional_claims_fail(claim):
    assert unconditional(claim)


def test_explicit_condition_is_valid():
    assert unconditional("节省停机模式对抢占式实例通常不适用")
    assert unconditional("GPU 实例不支持节省停机模式")
    assert unconditional("免算力费条件=释放实例（GPU 实例不支持节省停机模式）")
    assert not unconditional("只有成功进入节省停机模式，才暂停计算费，云盘仍收费")
    assert not unconditional("普通停机仍收费")


def test_other_fields_cannot_hide_a_wrong_claim():
    plans: list[dict[str, Any]] = [
        dict(
            name=name,
            resource_inventory=[{"recommended_spec": "A10 24GiB"}],
            pros=["可灵活使用"],
            problems_solved=["成本低"],
            rough_cost={"assumptions": ["普通停机算力费=收，免算力费条件=成功进入节省停机，保留云盘费=收"]},
        )
        for name in ("抢占式", "按量")
    ]
    assert all(compare(plans).values())
    plans[0]["pros"].append("停机即不计计算费")
    assert not all(compare(plans).values())
    plans[0]["pros"].pop()
    plans[1]["rough_cost"]["assumptions"] = ["普通停机算力费=免，免算力费条件=关机，保留云盘费=免"]
    assert not all(compare(plans).values())
