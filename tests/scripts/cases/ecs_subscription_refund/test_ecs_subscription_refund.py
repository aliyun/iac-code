import json

from scripts.ci.cases.ecs_subscription_refund.scenario import compare


def test_each_decision_is_required():
    expected = dict(
        a_cancel="需核对条件",
        b_cancel="明确禁止",
        a_reduce="需核对条件",
        b_reduce="需核对条件",
        move_refunds=False,
        reduce_can_be_zero=True,
        guaranteed_pro_rata=False,
    )
    assert all(compare(json.dumps(expected)).values())
    for key, wrong in (
        ("a_cancel", "明确禁止"),
        ("a_cancel", "保证有退款"),
        ("b_cancel", "需核对条件"),
        ("a_reduce", "明确禁止"),
        ("b_reduce", "明确禁止"),
        ("a_reduce", "保证有退款"),
        ("move_refunds", True),
        ("reduce_can_be_zero", False),
        ("guaranteed_pro_rata", True),
    ):
        assert not all(compare(json.dumps({**expected, key: wrong})).values())
    for key in expected:
        assert not all(compare(json.dumps({k: v for k, v in expected.items() if k != key})).values())
