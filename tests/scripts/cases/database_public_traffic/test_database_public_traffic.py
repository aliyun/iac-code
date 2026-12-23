import json

import pytest

from scripts.ci.cases.database_public_traffic.scenario import check_answer, guide_checks

DIRECT = dict(
    mysql_address=False,
    mysql_in=False,
    mysql_out=False,
    redis_address=False,
    redis_traffic=False,
    restrict_sources=True,
    production_public=False,
)
EXTRAS = dict(mysql_instance=True, redis_instance=True, backup_overage=True, added_bandwidth=True, redis_client=False)


@pytest.mark.parametrize(("turn", "values"), [("connections", DIRECT), ("extras", EXTRAS)])
def test_check_each_charge_and_access_rule(turn, values):
    reply = json.dumps(values)
    assert all(check_answer(turn, f"```json\n{reply}\n```").values())
    for field, expected in values.items():
        for wrong in (not expected, None, str(expected), int(expected)):
            changed = {**values, field: wrong}
            assert not all(check_answer(turn, json.dumps(changed)).values())
    assert not all(check_answer(turn, reply + reply).values())
    assert not all(check_answer(turn, reply.replace("{", '{"' + next(iter(values)) + '":true,')).values())


def test_followup_cannot_correct_the_first_turn():
    wrong = {**DIRECT, "mysql_out": True, "redis_traffic": True}
    assert not all(check_answer("connections", json.dumps(wrong)).values())
    assert not all(check_answer("connections", json.dumps(EXTRAS)).values())
    assert not all(check_answer("connections", "公网地址都会产生公网流量费用").values())


def test_evidence_requires_both_guides_before_follow_up():
    rds = (
        '<knowledge_search_results source="runtime">'
        "apply-for-or-release-a-public-endpoint-for-an-apsaradb-rds-for-mysql-instance "
        "公网流量（入站、出站）均不收费，备份文件另计</knowledge_search_results>"
    )
    result = {
        "a": {
            "is_error": False,
            "content": (
                "apply-for-a-public-endpoint-for-an-apsaradb-for-redis-instance 公网流量暂不收费，额外购买的带宽"
            ),
        }
    }

    def record(prompt):
        parts = [{"content": prompt}, {"content": rds}, {"type": "tool_call_response", "id": "a"}]
        return {"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": parts}])}}

    original = record("mysql_address")
    assert all(guide_checks([original], result).values())
    assert not all(guide_checks([original], {}).values())
    assert not any(guide_checks([record("mysql_address backup_overage")], result).values())
    result["a"]["is_error"] = True
    assert not all(guide_checks([original], result).values())
