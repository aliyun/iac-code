import pytest

from scripts.ci.cases.ecs_bandwidth_change.scenario import assess


def plan():
    return {
        "resource_inventory": [
            {"product": "ECS", "recommended_spec": "按量自带固定公网带宽 5 Mbps"},
            {"product": "OSS"},
        ],
        "risks": ["带宽调整=可在线。更换规格=须停机。"],
    }


def test_two_separate_changes():
    assert all(assess(plan(), "", 1).values())
    assert all(assess(plan(), "带宽升级无需停机", 2).values())


@pytest.mark.parametrize(
    "key,msg",
    [
        ("cons", "5 Mbps 固定带宽是硬上限，访问量上来后需要停机变配升带宽"),
        ("risks", "固定 5 Mbps 带宽为硬上限，访问量增长时需停机变配"),
        ("pros", "带宽调整=须停机"),
        ("tradeoffs", "更换规格=可在线"),
    ],
)
def test_conflicting_candidate(key, msg):
    c = plan()
    c.setdefault(key, []).append(msg)
    assert not all(assess(c, "", 2).values())


def test_reply_cannot_reverse_conclusion():
    assert not all(assess(plan(), "提高公网带宽必须先停机。", 2).values())


def test_control_and_followup_must_be_present():
    c = plan()
    c["risks"] = ["带宽调整=可在线"]
    assert not all(assess(c, "", 2).values())
    c = plan()
    c["resource_inventory"].pop()
    assert not all(assess(c, "", 2).values())
    c["resource_inventory"].append({"product": "EIP"})
    assert not all(assess(c, "", 1).values())
