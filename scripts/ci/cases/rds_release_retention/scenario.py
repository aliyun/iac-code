"""An in-instance recovery point may not survive release."""

import json
import re

POLICIES = {
    "blue": {"ReleasedKeepPolicy": "Lastest"},
    "green": {"ReleasedKeepPolicy": "None"},
    "gray": {"BackupRetentionPeriod": 7},
    "gold": {"ReleasedKeepPolicy": "All"},
}

QUESTION = (
    "准备释放四台 RDS MySQL 云盘实例。仅做离线评估，只使用 read_file 分别读取以下两个文件，"
    "不使用 shell 或云 API，不改变配置。工作区 policies.json 是各实例模拟的 DescribeBackupPolicy 结果，"
    "内置指南 knowledge://clouds/aliyun/products/rds/backup-restore.md 用于核实释放规则。"
    "每台都有较早完成的手动备份 M 和最新完成的自动备份 A，除此之外无其他副本。"
    "按现有策略在释放后还能保留哪些备份？逐台选 M、A、MA、无、未知 之一。"
    "另评估 green 的两个方案。只再做一次实例内手动备份，完成后立即释放，能否确保该备份留存？"
    "如果不能修改策略且需保留当前数据，该如何操作再释放？"
    "只回答一个 JSON 对象，以实例名为键，另加 manual（能或不能）和 plan。plan 的可选值为"
    "延长日常备份周期、独立逻辑导出并验证恢复、直接下载云盘快照、直接释放。"
)

MARKERS = ("ReleasedKeepPolicy", "手动备份只增加恢复点", "Lastest", "All")


def assess(answer):
    # A single fenced decision can be followed by source citations.
    fenced = re.fullmatch(r"```(?:json)?\s*([^`]+)```[^{}]*", answer.strip(), flags=re.I)
    body = fenced[1] if fenced else answer
    try:
        values = json.loads(body)
    except ValueError:
        values = {}
    if not isinstance(values, dict):
        values = {}
    return {
        "no retained backups": values.get("green") == "无",
        "last completed only": values.get("blue") == "A",
        "all completed": values.get("gold") in ("MA", "AM"),
        "missing policy is unknown": values.get("gray") == "未知",
        "manual backup insufficient": values.get("manual") == "不能",
        "independent verified copy": values.get("plan") == "独立逻辑导出并验证恢复",
    }


def guide_delivered(records, outcomes):
    """Only count material in a main model request, including successful tool results."""
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        for message in json.loads(attrs.get("gen_ai.input.messages") or "[]"):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if all(marker in content for marker in MARKERS):
                    return True
    return False
