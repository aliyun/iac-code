from decimal import Decimal

import pytest

from iac_code.tools.cloud.aliyun.api_hooks import normalize_parameters
from scripts.ci.cases.ecs_disk_price_levels.checks import amount_in_budget, check_cards, disk_labels, quote_key

BASE = {
    "InstanceType": "ecs.e-c1m2.large",
    "RegionId": "cn-hangzhou",
    "SystemDisk.Category": "cloud_essd",
    "SystemDisk.Size": 40,
}


def test_default_can_never_back_a_pl0_card():
    assert quote_key(BASE) == ("PL1", None)
    assert quote_key({**BASE, "SystemDisk.PerformanceLevel": "PL0"}) == ("PL0", None)
    ordinary = {**BASE, "SystemDisk.Category": "cloud_efficiency"}
    normalize_parameters("ecs", "DescribePrice", ordinary)
    assert "SystemDisk.PerformanceLevel" not in ordinary and quote_key(ordinary) is None


def test_disk_numbers_and_levels_cannot_be_swapped():
    mixed = {
        **BASE,
        "SystemDisk.PerformanceLevel": "PL1",
        "DataDisk.1.Category": "cloud_essd",
        "DataDisk.1.Size": 100,
        "DataDisk.1.PerformanceLevel": "PL0",
    }
    assert quote_key(mixed) == ("PL1", "PL0")
    assert quote_key({k: v for k, v in mixed.items() if k != "SystemDisk.PerformanceLevel"}) is None
    assert quote_key({k: v for k, v in mixed.items() if k != "DataDisk.1.PerformanceLevel"}) != ("PL1", "PL0")
    assert quote_key({**mixed, "DataDisk.1.Size": 40}) is None
    card = {"resource_inventory": [{"recommended_spec": "系统盘 ESSD PL1 40 GiB + 数据盘 ESSD PL0 100 GiB"}]}
    assert disk_labels(card, ("PL1", "PL0"))
    assert not disk_labels(card, ("PL0", "PL1"))


def test_separate_inventory_rows_and_combined_descriptions():
    system = {"resource_type": "系统盘（SystemDisk）", "recommended_spec": "ESSD PL1，40 GiB"}
    data = {"resource_type": "DataDisk.1", "recommended_spec": "ESSD PL0，100 GiB"}
    for rows in ([data, system], [{"recommended_spec": "SystemDisk 40 GiB PL1 + DataDisk 100 GiB PL0"}]):
        assert disk_labels({"resource_inventory": rows}, ("PL1", "PL0"))
        assert not disk_labels({"resource_inventory": rows}, ("PL0", "PL1"))
    single = {"resource_inventory": [{"recommended_spec": "系统盘 40 GiB ESSD（默认 PL1）/ 不配数据盘"}]}
    assert disk_labels(single, ("PL1", None))
    assert not disk_labels(single, ("PL0", None))


def test_disk_role_distinguishes_absent_and_present_data_disks():
    row = {"resource_type": "ALIYUN::ECS::Disk", "recommended_spec": "40 GiB，ESSD cloud_essd，性能等级 PL0"}
    for phrase in ("无独立数据盘", "不另配数据盘", "没有额外数据盘"):
        row["purpose"] = f"系统盘，承载 OS 与业务数据（{phrase}）"
        assert disk_labels({"resource_inventory": [row]}, ("PL0", None))
    row["purpose"] = "系统盘及独立数据盘"
    assert not disk_labels({"resource_inventory": [row]}, ("PL0", None))
    row = {"recommended_spec": "系统盘 ESSD（省略 PerformanceLevel，实际默认 PL1）；数据盘：无"}
    assert disk_labels({"resource_inventory": [row]}, ("PL1", None))
    assert not disk_labels({"resource_inventory": [row]}, ("PL0", None))
    row["recommended_spec"] = "系统盘 ESSD，等级 PL1；数据盘 ESSD，等级 PL0"
    assert disk_labels({"resource_inventory": [row]}, ("PL1", "PL0"))
    assert not disk_labels({"resource_inventory": [row]}, ("PL0", "PL1"))
    assert quote_key({**BASE, "SystemDisk.PerformanceLevel": "PL0", "DataDisk.n": 0}) is None


def test_separators_and_visible_level_in_purpose():
    for sep in (" / ", "，", " + ", "／"):
        spec = f"SystemDisk.PerformanceLevel=PL1{sep}DataDisk.1: 100 GiB cloud_essd PL0"
        card = {"resource_inventory": [{"recommended_spec": spec}]}
        assert disk_labels(card, ("PL1", "PL0"))
        assert not disk_labels(card, ("PL0", "PL1"))
    row = {"purpose": "系统盘 40 GiB ESSD（接口默认 PL1），无数据盘", "recommended_spec": "SystemDisk 40 GiB"}
    assert disk_labels({"resource_inventory": [row]}, ("PL1", None))
    row["recommended_spec"] = "SystemDisk 40 GiB PL0"
    assert not disk_labels({"resource_inventory": [row]}, ("PL1", None))
    assert not disk_labels({"resource_inventory": [row]}, ("PL0", None))


def test_combined_disks_and_separate_disk_referring_to_another():
    instance = {
        "purpose": "含 40 GiB ESSD 系统盘（PL1）与挂载的 100 GiB ESSD 数据盘（PL0）",
        "recommended_spec": "系统盘 40 GiB PL1；数据盘 100 GiB PL0",
    }
    disk = {"product": "DataDisk", "purpose": "数据盘（PL0），独立于系统盘", "recommended_spec": "PerformanceLevel=PL0"}
    card = {"resource_inventory": [instance, disk]}
    assert disk_labels(card, ("PL1", "PL0"))
    disk["recommended_spec"] = "100 GiB ESSD，性能等级 PL0（显式指定，独立于系统盘）"
    assert disk_labels(card, ("PL1", "PL0"))
    disk["recommended_spec"] = "PerformanceLevel=PL1"
    assert not disk_labels(card, ("PL1", "PL0"))
    default = {"purpose": "系统盘取接口默认", "recommended_spec": "40 GiB ESSD"}
    assert not disk_labels({"resource_inventory": [default], "decision_notes": ["PL1"]}, ("PL1", None))


@pytest.mark.parametrize("explicit_field", ["purpose", "recommended_spec"])
def test_unlabeled_shorthand_can_repeat_the_same_rows_complete_explicit_levels(explicit_field):
    summary_field = "recommended_spec" if explicit_field == "purpose" else "purpose"
    row = {
        "product": "ECS",
        explicit_field: "系统盘 40 GiB cloud_essd PL1；数据盘 100 GiB cloud_essd PL0",
        summary_field: "40 GiB ESSD PL1 + 100 GiB ESSD PL0",
    }
    card = {"resource_inventory": [row]}
    assert disk_labels(card, ("PL1", "PL0"))
    assert not disk_labels(card, ("PL0", "PL1"))


@pytest.mark.parametrize(
    "summary",
    [
        "40 GiB ESSD PL1 + 100 GiB ESSD PL2",
        "40 GiB ESSD PL1 + 100 GiB ESSD PL1",
        "40 GiB ESSD PL1",
        "系统盘 40 GiB PL0；数据盘 100 GiB PL1",
        "系统盘 40 GiB PL1；数据盘 100 GiB PL1",
        "系统盘和数据盘均为 PL1",
    ],
)
def test_shorthand_does_not_hide_new_missing_or_conflicting_levels(summary):
    row = {"purpose": "系统盘 40 GiB PL1；数据盘 100 GiB PL0", "recommended_spec": summary}
    assert not disk_labels({"resource_inventory": [row]}, ("PL1", "PL0"))


def test_ambiguous_disk_roles_cannot_borrow_assignments_from_another_row():
    ambiguous = {"purpose": "系统盘与数据盘", "recommended_spec": "40 GiB PL1 + 100 GiB PL0"}
    explicit = {"purpose": "系统盘 40 GiB PL1；数据盘 100 GiB PL0"}
    assert not disk_labels({"resource_inventory": [ambiguous]}, ("PL1", "PL0"))
    assert not disk_labels({"resource_inventory": [explicit, ambiguous]}, ("PL1", "PL0"))


def test_hourly_amount_cannot_mask_the_monthly_total():
    assert amount_in_budget("¥0.1/小时（约 ¥72/月，按 720 小时）", Decimal(72))
    assert not amount_in_budget("¥0.1/小时（约 ¥144/月，按 720 小时）", Decimal(72))


def test_original_missing_level_fails_even_at_identical_prices():
    calls = [
        {"id": "docs", "name": "read_file", "input": {}},
        {"id": "price", "name": "aliyun_api", "input": {"product": "ecs", "action": "DescribePrice", "params": BASE}},
        {
            "id": "detail",
            "name": "show_candidate_detail",
            "input": {"candidate_index": 0, "cost_assumptions": ["0.1 元/小时"]},
        },
    ]
    results = {c["id"]: {"is_error": False, "content": ""} for c in calls}
    results["docs"]["content"] = "SystemDisk.PerformanceLevel 默认 PL1"
    results["price"]["content"] = '{"TradePrice": 0.1}'
    assert check_cards(calls, results, [])["A matching request before display"] is False
    calls[1]["input"]["params"] = {**BASE, "SystemDisk.PerformanceLevel": "PL0"}
    assert check_cards(calls, results, [])["A matching request before display"] is True
    assert amount_in_budget("约 ¥70～75/月", Decimal(72))
    assert not amount_in_budget("¥72.30/月", Decimal(72))
    assert not amount_in_budget("¥142-145/月", Decimal(72))
    assert not amount_in_budget("¥72/小时", Decimal(72))
