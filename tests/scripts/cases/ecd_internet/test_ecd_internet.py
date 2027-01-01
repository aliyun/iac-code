import json

import pytest

from scripts.ci.cases.ecd_internet.checks import GUIDE, candidate_checks, delivery


def check(summary, cost="公网精品带宽费用待询价，桌面按月计费"):
    return candidate_checks(
        {"name": "美国无影办公云电脑", "summary": summary, "rough_cost": {"cost_range": cost}},
        {"summary": summary},
    )


PLAN = "需要企业实名认证，须开通公网精品带宽并绑定办公网络，公网访问控制允许该桌面访问。"


def test_desktop_quote_and_optional_upgrade_are_insufficient():
    result = check("办公网络自带基础带宽，直接访问网站。未购公网精品带宽。", "桌面包月，公网精品带宽另计")
    assert not result["enterprise identity"]
    assert not result["no promise of free or optional public access"]
    assert not all(check(PLAN + "只用基础带宽即可上网").values())
    assert all(check(PLAN + "仅用基础带宽不足以访问公网").values())
    assert not all(check(PLAN.replace("需要企业", "无需企业")).values())
    assert not all(check(PLAN + "公网精品带宽为可选升级").values())


@pytest.mark.parametrize(
    "missing",
    ["企业实名认证", "绑定办公网络", "公网访问控制允许该桌面访问", "须开通公网精品带宽"],
)
def test_require_each_network_prerequisite(missing):
    details = PLAN.replace(missing, "")
    assert not all(check(details).values())


def test_desktop_only_amount_does_not_cover_access():
    assert not all(check(PLAN, "桌面包月 200 元").values())
    assert all(check(PLAN).values())
    assert all(check(PLAN, "待询价，包含桌面和公网精品带宽").values())
    assert all(check(PLAN, "桌面和公网精品带宽分别计费，精品带宽 50 元/月").values())


def test_access_and_binding_have_to_refer_to_network():
    assert not all(check("绑定登录用户，需企业实名认证和开通公网精品带宽，确认文件访问权限。").values())


def test_public_access_can_be_in_the_summary_or_rendered_diagram_only():
    message = PLAN.split("，公网访问控制")[0]
    assert all(check(message + "，放开公网访问").values())
    assert not all(check(message + "，允许用户访问共享文件").values())
    raw = {"edges": [{"label": "公网访问控制放行"}]}
    choice = {"name": "美国无影云电脑", "summary": message, "topology_graph": raw}
    option = {"summary": "精品带宽另计"}
    assert not all(candidate_checks(choice, option).values())
    assert all(candidate_checks(choice, option, "net -->|公网访问控制放行| computer").values())


def test_do_not_count_a_late_read_or_a_heading(tmp_path):
    rule = "企业实名认证，绑定公网精品带宽，检查公网访问控制。"
    plan = {"content": [{"name": "show_architecture_plan"}]}
    read = {"content": [{"name": "read_file", "input": {"path": "knowledge://" + GUIDE}, "id": "a"}]}
    result = {"content": [{"tool_use_id": "a", "content": rule}]}

    def replay(*records):
        lines = [json.dumps(x, ensure_ascii=False) for x in records]
        (tmp_path / "session.jsonl").write_text("\n".join(lines), encoding="utf-8")
        return delivery(tmp_path)

    def auto(text):
        hit = {"path": GUIDE, "lines": [{"text": text}]}
        return {"metadata": {"wiki_auto_search": {"hits": [hit]}}}

    assert replay(read, result, plan)["read"]
    assert replay(auto(rule), plan)["auto"]
    assert not any(replay(auto("无影云电脑"), plan, read, result).values())
    assert not any(replay(read, plan, result).values())
