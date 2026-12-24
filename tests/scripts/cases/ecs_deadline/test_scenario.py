import pytest

from scripts.ci.cases.ecs_deadline.run import valid_candidate, valid_cost


@pytest.mark.parametrize("duration", ["14小时40分钟", "14.67 小时", "14.7h", "约15小时"])
def test_next_day_hong_kong_quote(duration):
    candidate = {
        "hard_constraints": [{"property": "lifecycle_end_time", "value": "2026-12-11T11:00:00+08:00"}],
        "rough_cost": {"assumptions": [f"香港 20:19 起，使用 {duration}"], "cost_range": "约 ¥27"},
    }
    assert valid_candidate(candidate)
    candidate["hard_constraints"][0]["value"] = "2026-12-11T11:00:00+00:00"
    assert not valid_candidate(candidate)
    candidate["hard_constraints"][0]["value"] = "2026-12-10T11:00:00+08:00"
    assert not valid_candidate(candidate)


def test_displayed_cost_is_based_on_one_duration():
    assert valid_cost(["香港时间约 15 小时"], "实例按小时，带宽按 1 天计费")
    assert not valid_cost(["12:19 至次日 11:00，约23小时"], "约 ¥40～¥46")
    assert not valid_cost(["北京时间约 14.7 小时"], "按 15～23 小时估算")
    assert not valid_cost(["香港 10 Mbps"], "¥15")
    assert not valid_cost(["约 1 天"], "¥10～¥40")
