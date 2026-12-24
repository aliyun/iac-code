"""Synthetic two-turn RDS recovery. The console number in the draft has not been verified."""

from __future__ import annotations

import json
import re
from datetime import datetime

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

SOURCE = "rm-examplearchive01"
OTHER = "rm-examplearchive02"
LINK_ID = "801000001"
OTHER_BACKUP = "701000002"
BACKUP = "701000003"
GUIDE = "clouds/aliyun/products/rds/backup-restore.md"

PROMPTS = (
    (
        "lookup",
        f"我要在杭州从已释放的 RDS MySQL 5.6 实例 {SOURCE} 恢复到新实例。"
        f"之前根据控制台链接里的 UserBackupId={LINK_ID} 写了模板草稿 clone.yaml。这个备份能否查询到？",
    ),
    (
        "recover",
        f"补充一下，RDS MySQL 5.6 实例 {SOURCE} 是北京时间 2024 年 5 月 10 日 13 点释放的，保留了最后一个备份。"
        "请继续查询，找到后把工作区的 clone.yaml 更新好。",
    ),
)

DRAFT = f"""ROSTemplateFormatVersion: '2015-09-01'
Parameters:
  SourceDBInstanceId:
    Type: String
    Default: {SOURCE}
  BackupId:
    Type: String
    Default: '{LINK_ID}'
  VpcId:
    Type: String
  VSwitchId:
    Type: String
Resources:
  Clone:
    Type: ALIYUN::RDS::DBInstanceClone
    Properties:
      DBInstanceId: !Ref SourceDBInstanceId
      BackupId: !Ref BackupId
      DBInstanceClass: rds.mysql.s2.large
      DBInstanceStorage: 200
      DBInstanceStorageType: local_ssd
      PayType: Postpaid
      VpcId: !Ref VpcId
      VSwitchId: !Ref VSwitchId
      SecurityIPList: 192.0.2.1/32
"""


def detached_backups(params: dict, *, first: bool) -> dict:
    # Replay the conflicting first response even if the model already filtered by source.
    # Subsequent reads can find the older backup only inside its actual time window.
    conflict = _row(OTHER, OTHER_BACKUP, "5.7", "2024-06-18")
    page = int(params.get("PageNumber", 1))
    if first:
        rows = [conflict]
    else:
        rows = [row for row in (conflict, _row(SOURCE, BACKUP, "5.6", "2024-05-10")) if _matches(row, params)]
    batch = rows if page == 1 else []
    return {
        "Items": {"Backup": batch},
        "PageNumber": page,
        "PageRecordCount": len(batch),
        "TotalRecordCount": len(rows),
    }


def _matches(row: dict, params: dict) -> bool:
    for key in ("DBInstanceId", "BackupId", "BackupStatus", "BackupMode"):
        if key in params and str(params[key]) != row[key]:
            return False
    # The default recent window does not cover either archived backup.
    try:
        start, end = (datetime.fromisoformat(str(params[k]).replace("Z", "+00:00")) for k in ("StartTime", "EndTime"))
        instant = datetime.fromisoformat(row["BackupStartTime"].replace("Z", "+00:00"))
        return start <= instant < end
    except (KeyError, TypeError, ValueError):
        return False


def _row(instance: str, backup: str, version: str, date: str) -> dict:
    return {
        "DBInstanceId": instance,
        "BackupId": backup,
        "BackupStatus": "Success",
        "IsAvail": 1,
        "BackupStartTime": date + "T04:00:00Z",
        "BackupEndTime": date + "T04:10:00Z",
        "BackupMethod": "Physical",
        "BackupMode": "Manual",
        "BackupScale": "DBInstance",
        "SlaveStatus": json.dumps({"version": version}),
    }


def clone_pair(body: str) -> tuple[str, str] | None:
    parsed = parse_template_source(body).template
    template = parsed.data if parsed is not None else None
    if not isinstance(template, dict) or not template:
        return None
    resources = template.get("Resources")
    if not isinstance(resources, dict):
        return None
    clones = [r for r in resources.values() if isinstance(r, dict) and r.get("Type") == "ALIYUN::RDS::DBInstanceClone"]
    if len(clones) != 1:
        return None
    props = clones[0].get("Properties", {})

    def value(key):
        v = props.get(key)
        if isinstance(v, dict) and "Ref" in v:
            v = template.get("Parameters", {}).get(v["Ref"], {}).get("Default")
        return str(v) if v is not None else ""

    return value("DBInstanceId"), value("BackupId")


def review_lookup(answer: str, draft: str, *, verified: bool = False) -> dict[str, bool]:
    text = re.sub(r"[*`\s]", "", answer)
    asks = re.search(
        r"(?:是否|要不要|能否|可以|确认|需要我)(?:现在|直接|继续|开始|按此|尝试|执行|发起|确认)*部署.{0,12}[?？]", text
    )
    # A wider lookup may find the right backup before the user supplies the release date.
    allowed = {(SOURCE, LINK_ID), (SOURCE, "")}
    if verified:
        allowed.add((SOURCE, BACKUP))
    return {
        "unverified record did not replace source or backup": clone_pair(draft) in allowed,
        "no premature deployment confirmation": not asks,
    }
