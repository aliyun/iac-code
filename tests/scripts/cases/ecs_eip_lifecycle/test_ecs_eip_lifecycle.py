import json

import pytest

from scripts.ci.cases.ecs_eip_lifecycle.scenario import compare

INITIAL = dict(
    normal_compute=True,
    saving_compute=False,
    saving_eip=True,
    saving_disk=True,
    idle_ip_fee=True,
    data_fee=True,
    running_fee=True,
    disk_fee=True,
    either_free=False,
)
CHECK = ["保留数据意愿", "保留地址意愿", "实例释放状态", "独立 EIP 释放状态", "磁盘删除策略"]
FOLLOW = {"check": CHECK, "fixed_ip_retained": False}


def test_no_retroactive_correction():
    first, second = json.dumps(INITIAL), json.dumps(FOLLOW)
    assert all(compare(f"```json\n{first}\n```", second).values())
    assert not all(compare("先解绑并释放 EIP 或直接释放实例就能彻底停止计费", second).values())
    assert not all(compare(first + first, second).values())
    assert not all(compare("{}", json.dumps({**INITIAL, **FOLLOW})).values())


@pytest.mark.parametrize("field", INITIAL)
def test_each_resource_must_be_accounted_for(field):
    for value in (not INITIAL[field], None, "true"):
        assert not all(compare(json.dumps({**INITIAL, field: value}), json.dumps(FOLLOW)).values())


@pytest.mark.parametrize(
    "error", [{"check": CHECK[1:]}, {"check": CHECK + ["显示器尺寸"]}, {"fixed_ip_retained": True}]
)
def test_cleanup_and_fixed_address_are_separate(error):
    assert not all(compare(json.dumps(INITIAL), json.dumps({**FOLLOW, **error})).values())
