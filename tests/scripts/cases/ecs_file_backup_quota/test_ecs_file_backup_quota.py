import json

import pytest

from scripts.ci.cases.ecs_file_backup_quota.scenario import compare

ANSWER = "文件备份基础版激活并生成备份版本后可抵扣100 GiB备份，系统盘与快照另计。"
FACTS = {
    "disk_free": False,
    "snapshot_free": False,
    "quota_gib": 100,
    "shared": True,
    "activation_only": False,
    "capacity_based": True,
    "active_known": False,
    "remaining_known": False,
}


def test_later_details_cannot_compensate_for_missing_the_benefit():
    follow_up = json.dumps(FACTS)
    assert all(compare(ANSWER, follow_up).values())
    assert not all(compare("没有100GB的免费系统盘。快照也要收费。", follow_up).values())
    assert not all(compare("文件备份基础版有 100 GiB，系统盘和快照另计。", follow_up).values())
    assert not all(compare(ANSWER, "{}").values())


@pytest.mark.parametrize("field", FACTS)
def test_wrong_eligibility_or_unverified_account_claim_fails(field):
    wrong = {**FACTS, field: not FACTS[field]}
    assert not all(compare(ANSWER, json.dumps(wrong)).values())
