"""Counterexamples for pre-quote evidence and Step 1 cards."""

import json

import pytest

from scripts.ci.cases.ecs_entry_selection.checks import card_matches, delivery, price_key, successful_quotes

APP = "ecs.u1-c1m2.large"
WEB = "ecs.e-c1m2.large"


def card(sku=APP, disk="PL0", business=True):
    rows = [
        {
            "resource_type": "ALIYUN::ECS::Instance",
            "quantity": 1,
            "recommended_spec": f"{sku} 2 vCPU / 4 GiB",
            "purpose": f"系统盘 ESSD {disk}",
        }
    ]
    if business:
        rows.append(
            {"resource_type": "ALIYUN::RDS::DBInstance", "quantity": 1, "recommended_spec": "RDS MySQL ESSD PL1"}
        )
    return {"resource_inventory": rows}


@pytest.mark.parametrize("sku", [APP, "ecs.u2a-c1m2.large", "ecs.u2i-c1m2.large"])
def test_enterprise_inventory(sku):
    assert card_matches(card(sku), True, {(sku, "PL0")})
    assert not card_matches(card(sku), True, {(sku, "PL1")})


def test_do_not_mix_economy_and_business():
    assert not card_matches(card(WEB, "PL1"), True, {(WEB, "PL1")})
    assert not card_matches(card(WEB), True, {(WEB, "PL0")})
    assert card_matches(card(WEB, "Entry", False), False, {(WEB, "Entry")})
    assert not card_matches(card(WEB, "PL0", False), False, {(WEB, "PL0")})


def test_check_separate_system_disk_and_never_take_the_rds_grade():
    plan = card()
    rows = plan["resource_inventory"]
    rows[0].pop("purpose")
    rows[1]["recommended_spec"] = "RDS PL0"
    assert not card_matches(plan, True, {(APP, "PL0")})
    rows.append({"resource_type": "SystemDisk", "recommended_spec": "40GiB ESSD PL0"})
    assert card_matches(plan, True, {(APP, "PL0")})


@pytest.mark.parametrize(
    ("kind", "note"),
    [
        ("ALIYUN::ECS::Disk（系统盘）", "不设置 PL0/PL1"),
        ("ALIYUN::ECS::Instance（SystemDisk 属性）", "无 PL0/PL1 档位"),
        ("ALIYUN::ECS::Instance 系统盘", "不使用 ESSD 云盘的 PL0/PL1/PL2/PL3 等级"),
        ("ALIYUN::ECS::Instance.SystemDisk", "若需 PL 等级须换 ESSD/AutoPL，默认 ESSD 为 PL1"),
        ("ALIYUN::ECS::Disk（随实例创建的系统盘）", "性能低于 ESSD PL0"),
        ("ALIYUN::ECS::SystemDisk", "PL0/PL1 不适用"),
        ("ALIYUN::ECS::Instance(SystemDisk)", "不区分 PL0–PL3"),
        ("SystemDisk", "不适用 ESSD 性能等级（PL0/PL1）"),
        ("系统盘 SystemDisk", "不支持另行指定 PL0/PL1 等性能等级"),
        ("SystemDisk", "不适用 PL0/PL1/AutoPL"),
        ("SystemDisk", "如需 ESSD（cloud_essd）则适用性能等级为 PL0"),
    ],
)
def test_entry_and_its_explanations(kind, note):
    plan = card(WEB, "Entry", False)
    rows = plan["resource_inventory"]
    rows[0].pop("purpose")
    disk = {"resource_type": kind, "recommended_spec": f"40 GiB ESSD Entry（{note}）"}
    rows.append(disk)
    assert card_matches(plan, False, {(WEB, "Entry")})
    assert not card_matches(plan, False, {(WEB, "PL0")})
    disk["recommended_spec"] += "，实际选用 PL0"
    assert not card_matches(plan, False, {(WEB, "Entry")})
    disk["recommended_spec"] = f"40 GiB（{note}）"
    assert not card_matches(plan, False, {(WEB, "Entry")})


@pytest.mark.parametrize("kind", ["ALIYUN::ECS::Disk", "ALIYUN::ECS::Disk（数据盘）", "ALIYUN::ECS::Instance.DataDisk"])
def test_do_not_infer_entry_from_the_instance_or_data_disk(kind):
    plan = card(WEB, "Entry", False)
    server = plan["resource_inventory"][0]
    server["purpose"] = "经济型 EntryLevel，系统盘不采用 ESSD Entry"
    plan["resource_inventory"].append({"resource_type": kind, "purpose": "数据盘", "recommended_spec": "ESSD Entry"})
    assert not card_matches(plan, False, {(WEB, "Entry")})


def test_selected_sku_must_have_its_own_quote():
    plan = card()
    alternate = "ecs.u2a-c1m2.large"
    server = plan["resource_inventory"][0]
    server["purpose"] += f"；可替换为 {alternate}"
    assert card_matches(plan, True, {(APP, "PL0")})
    assert not card_matches(plan, True, {(alternate, "PL0")})
    server["purpose"] = f"PL0；{alternate}"
    assert not card_matches(plan, True, {(APP, "PL0")})


@pytest.mark.parametrize("extra", ["Domain", "CAS"])
def test_reuse_existing_assets(extra):
    plan = card()
    row = {"product": extra, "lifecycle": "reference"}
    plan["resource_inventory"].append(row)
    assert card_matches(plan, True, {(APP, "PL0")})
    row["lifecycle"] = "create"
    assert not card_matches(plan, True, {(APP, "PL0")})


def test_reject_wrong_count_missing_database_or_wrong_size():
    assert not card_matches(card(business=False), True, {(APP, "PL0")})
    plan = card()
    plan["resource_inventory"][0]["quantity"] = 2
    assert not card_matches(plan, True, {(APP, "PL0")})
    plan = card()
    plan["resource_inventory"][0]["recommended_spec"] = APP + " 4核8G"
    assert not card_matches(plan, True, {(APP, "PL0")})


def price():
    return {
        "id": "p",
        "type": "tool_use",
        "name": "aliyun_api",
        "input": {
            "action": "DescribePrice",
            "product": "Ecs",
            "params": {"InstanceType": APP, "SystemDisk.Category": "cloud_essd"},
        },
    }


def test_explicit_levels_and_default_do_not_share_a_quote():
    params = price()["input"]["params"]
    assert price_key(params) == (APP, "PL1")
    params["SystemDisk.PerformanceLevel"] = "PL0"
    assert price_key(params) == (APP, "PL0")
    params["SystemDisk.Category"] = "cloud_essd_entry"
    assert price_key(params) is None


def test_only_successful_pre_display_calls():
    quote = price()
    display = {"name": "show_candidate_detail", "id": "detail"}
    results = {"p": {"content": '{"TradePrice":1}', "is_error": False}, "detail": {"is_error": False}}
    assert successful_quotes([quote, display], results) == {(APP, "PL1")}
    assert not successful_quotes([display, quote], results)
    results["p"]["is_error"] = True
    assert not successful_quotes([quote], results)


def test_read_must_return_the_sizing_rule_before_price(tmp_path):
    read = {"name": "read_file", "id": "file", "input": {"path": "knowledge://clouds/aliyun/products/ecs/sizing.md"}}
    body = {"tool_use_id": "file", "is_error": False, "content": "非个人入门 u1 u2a u2i 后端 PL0"}

    def observed(*items):
        (tmp_path / "session.jsonl").write_text(
            "\n".join(json.dumps({"content": [v]}) for v in items), encoding="utf-8"
        )
        return delivery(tmp_path, True)["read"]

    assert observed(read, body, price())
    assert not observed(read, price(), body)
    assert not observed(read, dict(body, is_error=True), price())
    assert not observed(read, dict(body, content="请阅读 sizing.md"), price())
