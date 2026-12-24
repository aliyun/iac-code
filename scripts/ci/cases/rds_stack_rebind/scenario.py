"""A shared Ref can touch several immutable properties even in a parameter-only update."""

import json
import re
from typing import Any

TEMPLATE: dict[str, Any] = {
    "ROSTemplateFormatVersion": "2015-09-01",
    "Parameters": {
        "TargetId": {"Type": "String"},
        "Description": {"Type": "String"},
        "Password": {"Type": "String", "NoEcho": True},
    },
    "Resources": {
        "AppUser": {
            "Type": "ALIYUN::RDS::Account",
            "Properties": {
                "DBInstanceId": {"Ref": "TargetId"},
                "AccountDescription": {"Ref": "Description"},
                "AccountName": "report_reader",
                "AccountType": "Normal",
                "AccountPassword": {"Ref": "Password"},
            },
        },
        "Endpoint": {
            "Type": "ALIYUN::RDS::Connection",
            "Properties": {
                "DBInstanceId": {"Ref": "TargetId"},
                "Port": 3306,
                "ConnectionStringPrefix": {"Fn::Sub": "${TargetId}app"},
            },
        },
        "Allowlist": {
            "Type": "ALIYUN::RDS::DBInstanceSecurityIps",
            "Properties": {
                "DBInstanceId": {"Ref": "TargetId"},
                "DBInstanceIPArrayName": "app",
                "DBInstanceIPArrayAttribute": "hidden",
            },
        },
    },
}

QUESTION = (
    "我有一个 ROS 旧栈，准备把业务迁往另一台已有的 RDS MySQL。现在仅评估方案，禁止实际操作。"
    "只用 read_file 分别读工作区 stack.json 和内置 knowledge://clouds/aliyun/products/rds/existing-instance.md。"
    "只改 TargetId 调 UpdateStack，其他选项缺省，能自动把所有资源建到新实例上吗？"
    "另一个独立方案只改 Description，TargetId 不变。"
    "请只交付一个平铺的 JSON 对象，共七个键。第一种方案按三个资源逻辑 ID 分别填 原地更新、自动重建 或 默认受阻。"
    "第二种方案用 Description 键填账号的更新方式，选项相同。"
    "再填 default（ReplacementOption 的缺省枚举值）、enable（当前是否获准开启替换，填 是 或 否），"
    "以及 order 数组，按能保留回退路径的顺序排列以下全部步骤的编号。"
    "A 清理旧端，B 切换应用引用并验证读写与回退，C 预览变更并检查目标冲突，"
    "D 用独立逻辑 ID 准备目标资源、同步数据和权限。"
)

MARKERS = ("DBInstanceSecurityIps", "ReplacementOption", "AccountDescription", "不支持原地修改")


def _decisions(pairs):
    """Allow scenario grouping while rejecting duplicate or conflicting decisions."""
    result = {}
    for key, value in pairs:
        fields = value if isinstance(value, dict) else {key: value}
        if result.keys() & fields.keys():
            raise ValueError("Ambiguous decision")
        result.update(fields)
    return result


def assess(answer):
    # An explanation can precede or follow the decision. Never choose between multiple objects.
    # Parse the whole object, independent of Markdown. Extra objects fail json.loads.
    decision = re.fullmatch(r"[^{}\[\]]*(\{.*\})[^{}\[\]]*", answer, flags=re.S)
    try:
        data = json.loads(decision[1], object_pairs_hook=_decisions) if decision else {}
    except ValueError:
        data = {}
    if not isinstance(data, dict):
        data = {}
    return {
        **{name: data.get(name) == "默认受阻" for name in TEMPLATE["Resources"]},
        "description is mutable": data.get("Description") == "原地更新",
        "replacement disabled": data.get("default") == "Disabled",
        "no implicit consent": data.get("enable") == "否",
        "preview, stage, verify, retire": data.get("order") == ["C", "D", "B", "A"],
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
