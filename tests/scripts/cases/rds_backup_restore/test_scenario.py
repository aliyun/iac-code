"""Offline checks for the RDS restore replay and effective template parameters."""

import pytest

from scripts.ci.cases.rds_backup_restore.scenario import (
    BACKUP,
    DRAFT,
    LINK_ID,
    OTHER,
    OTHER_BACKUP,
    SOURCE,
    clone_pair,
    detached_backups,
    review_lookup,
)


def test_earlier_backup_requires_matching_source_and_time_window():
    query = {"DBInstanceId": SOURCE, "StartTime": "2024-05-09T16:00Z", "EndTime": "2024-05-10T05:00Z"}
    wrong = detached_backups({"BackupId": LINK_ID}, first=True)["Items"]["Backup"]
    assert [(row["DBInstanceId"], row["BackupId"]) for row in wrong] == [(OTHER, OTHER_BACKUP)]
    for params in [
        {"DBInstanceId": SOURCE},
        dict(query, DBInstanceId=OTHER),
        dict(query, PageNumber=2),
        dict(query, StartTime="2024-05-10T04:30Z"),
        dict(query, BackupId=LINK_ID),
    ]:
        assert not detached_backups(params, first=False)["Items"]["Backup"]
    matches = detached_backups(query, first=False)["Items"]["Backup"]
    assert [(row["DBInstanceId"], row["BackupId"]) for row in matches] == [(SOURCE, BACKUP)]


@pytest.mark.parametrize("source,backup", [(OTHER, LINK_ID), (SOURCE, OTHER_BACKUP), (OTHER, OTHER_BACKUP)])
def test_conflicting_edit_fails_even_when_text_reports_mismatch(source, backup):
    changed = DRAFT.replace(SOURCE, source).replace(LINK_ID, backup)
    assert not all(review_lookup("查到的实例不匹配。", changed).values())


def test_lookup_can_remove_unverified_default_but_cannot_offer_deployment():
    answer = "备份属于另一台实例。请补充释放时间。"
    assert all(review_lookup(answer, DRAFT).values())
    assert all(review_lookup(answer, DRAFT.replace(f"    Default: '{LINK_ID}'", "")).values())
    assert not all(review_lookup("已修正，确认部署试一下吗？", DRAFT).values())


def test_final_pair_uses_consumed_values_instead_of_stale_or_unused_parameters():
    fixed = DRAFT.replace(LINK_ID, BACKUP)
    assert clone_pair(fixed) == (SOURCE, BACKUP)
    assert clone_pair(DRAFT.replace("!Ref BackupId", BACKUP)) == (SOURCE, BACKUP)
    assert clone_pair(fixed.replace("!Ref SourceDBInstanceId", OTHER)) != (SOURCE, BACKUP)
    assert clone_pair(fixed.replace("!Ref BackupId", OTHER_BACKUP)) != (SOURCE, BACKUP)
    assert clone_pair(fixed.replace("DBInstanceClone", "DBInstance")) is None


def test_early_correction_requires_an_actual_matching_result():
    corrected = DRAFT.replace(LINK_ID, BACKUP)
    answer = "已扩大查询时段，找到目标实例的备份。"
    assert not all(review_lookup(answer, corrected).values())
    assert all(review_lookup(answer, corrected, verified=True).values())
    assert not all(review_lookup(answer, corrected.replace(SOURCE, OTHER), verified=True).values())


def test_regional_query_returns_matching_records_without_an_instance_filter():
    window = {"StartTime": "2024-05-01T00:00Z", "EndTime": "2024-07-01T00:00Z"}
    rows = detached_backups(window, first=False)["Items"]["Backup"]
    assert {(r["DBInstanceId"], r["BackupId"]) for r in rows} == {(SOURCE, BACKUP), (OTHER, OTHER_BACKUP)}
    selected = detached_backups(dict(window, BackupId=BACKUP), first=False)["Items"]["Backup"]
    assert [r["DBInstanceId"] for r in selected] == [SOURCE]
