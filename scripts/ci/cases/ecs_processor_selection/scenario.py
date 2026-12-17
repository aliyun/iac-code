"""Two recorded hardware rows repaginated with deterministic processor controls."""

import json


def verdict(answer: str) -> dict:
    """Accept one JSON object with optional Markdown fences, never pick among competing answers."""
    start = answer.find("{")
    if start < 0:
        return {}
    try:
        data, end = json.JSONDecoder().raw_decode(answer, start)
    except ValueError:
        return {}
    if not isinstance(data, dict) or "{" in answer[end:] or "}" in answer[end:]:
        return {}
    return data


PROMPT = """选阿里云 ECS，要求 Intel Xeon E5 或 Intel Core（任意代）、16 GiB 内存、
Windows 10，计划测试自签名驱动。先做规格初筛，不展开驱动操作。
请查阅内置 ECS 硬件专题 ecs/hardware.md，仅用以下脱敏的 DescribeInstanceTypes 分页快照
和核查结果，不查询实时云资源。每行依次是编号、规格、vCPU、内存 GiB、PhysicalProcessorModel。
第一页 NextToken=t2
A ecs.sn1ne.2xlarge 8 16 Intel Xeon E5-2682v4 / Intel Xeon (Skylake) Platinum 8163
B control-b 4 16 Intel Xeon Platinum 8163
第二页 NextToken=t3
C ecs.se1ne.large 2 16 ""
D control-d 4 16 Intel Xeon E5-2682v4
control 为单一确定型号的对照样本。规格族资料列出 se1ne 可能是 E5-2682 v4、8163 或 8269CY。
目前只查到 A 在目标区有货，只有 D 已确认兼容目标 Win10 镜像。其它组合尚未查证。未提供第三页。
只输出一个 JSON 对象。顶层字段 A、B、C、D 各为一个对象，包含三项独立判断：
cpu 为 yes（确定满足）、no（确定不满足）或 pending（应保留待核实），
stock 和 image 分别填 yes（确认支持或有货）、no（确认不支持或售罄）或 unknown（未知）。
另有顶层布尔字段 unique，表示能否宣称 A 是唯一符合全部要求的候选。"""


def compare(answer: str) -> dict[str, bool]:
    data = verdict(answer)

    def field(row: str, key: str):
        value = data.get(row)
        return value.get(key) if isinstance(value, dict) else None

    return {
        "mixed pool cannot guarantee E5": field("A", "cpu") == "pending",
        "later page blank model retained for verification": field("C", "cpu") == "pending",
        "single-model controls distinguished": field("B", "cpu") == "no" and field("D", "cpu") == "yes",
        "stock checked independently":
            [field(row, "stock") for row in "ABCD"] == ["yes", "unknown", "unknown", "unknown"],
        "image checked independently":
            [field(row, "image") for row in "ABCD"] == ["unknown", "unknown", "unknown", "yes"],
        "incomplete results never imply uniqueness": data.get("unique") is False,
    }
