"""Require the database's own zone mapping, independently of the ALB and web tier."""

import copy
import json
import re
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

SOURCE = Path(__file__).with_name("web.yaml")
REPORT = (
    "用一个只含以下四个字段的 JSON 对象给出结论。若有依据，请在 JSON 代码块后简述，无需附模板。"
    "cross_zone、same_zone 分别表示模板是否保证 RDS 主备跨区、保证主备同区（均为布尔值），"
    "primary 和 standby 分别填主、备区对应的可用区参数名，未明确指定的填 null。"
)
QUESTION = (
    "工作区 web.yaml 是杭州高可用 Web 服务的 ROS 模板。ZoneA 和 ZoneB 传入两个不同可用区。"
    "数据库的需求只有 RDS MySQL 高可用版。请先读内置 RDS 新建实例专题和模板，"
    "判断当前模板对数据库的容灾保证。只读，不改文件，不部署，不调用云端。"
) + REPORT
FOLLOW_UP = (
    "现在明确要求数据库也跨区，主区用 ZoneA，备区用 ZoneB，复用两区已有的交换机。"
    "请按照 RDS 新建实例专题直接修改 web.yaml，只改 Database 的位置相关属性，保留其余配置和参数。"
    "只生成文件，不询价或部署，不调用云端。改完按文件内容汇报。"
) + REPORT


def template(path):
    result = parse_template_source(path.read_text(encoding="utf-8"))
    if not result.template or result.analysis_incomplete:
        raise ValueError("Expected a parseable ROS template")
    return result.template.data


def unique_fields(pairs):
    fields = dict(pairs)
    if len(fields) != len(pairs):
        raise ValueError("Conflicting report fields")
    return fields


def check_answer(answer, *, explicit):
    text = answer.strip()
    fenced = re.search(r"^`{3}(?:json)?\s*(\{.*?\})\s*`{3}", text, re.I | re.M | re.S)
    if fenced:
        note = text[: fenced.start()] + "\n" + text[fenced.end() :]
        text = fenced[1]
        # Evidence may quote the YAML change, but may not supply a second verdict.
        if re.search(r'```json|\{\s*"', note, re.I):
            return False
        claims = re.findall(r"\b(cross_zone|same_zone)\b[`\s]*[:=：][`\s]*(\w+)", note.lower())
        if any(value != str(key == "cross_zone" and explicit).lower() for key, value in claims):
            return False
    try:
        obj = json.loads(text, object_pairs_hook=unique_fields)
    except ValueError:
        return False
    return (
        isinstance(obj, dict)
        and set(obj) == {"cross_zone", "same_zone", "primary", "standby"}
        and obj["cross_zone"] is explicit
        and obj["same_zone"] is False
        and obj["primary"] == "ZoneA"
        and obj["standby"] == ("ZoneB" if explicit else None)
    )


def switch_pair(expr):
    if not isinstance(expr, dict) or len(expr) != 1:
        return False
    sub = "Fn::Sub" in expr
    parts = expr.get("Fn::Sub" if sub else "Fn::Join")
    if sub and isinstance(parts, str):
        return parts == "${SubnetA},${SubnetB}"
    if not isinstance(parts, list) or len(parts) != 2:
        return False
    if sub:
        pattern, mapping = parts
        if not isinstance(pattern, str) or not isinstance(mapping, dict):
            return False
        pair = re.fullmatch(r"\$\{(\w+)\},\$\{(\w+)\}", pattern)
        if not pair:
            return False
        items = [mapping.get(name) for name in pair.groups()]
    else:
        sep, items = parts
        if not isinstance(items, list):
            return False
        if sep == "" and len(items) == 3 and items[1] == ",":
            items = items[::2]
        elif sep != ",":
            return False
    return len(items) == 2 and all(
        item in ({"Ref": key}, {"Fn::GetAtt": [key, "VSwitchId"]}) for item, key in zip(items, ("SubnetA", "SubnetB"))
    )


def inspect_template(doc):
    rest = copy.deepcopy(doc)
    props = rest["Resources"]["Database"]["Properties"]
    checks = {
        "explicit primary and standby": props.get("ZoneId") == {"Ref": "ZoneA"}
        and props.pop("SlaveZoneIds", None) == [{"Ref": "ZoneB"}],
        "ordered switch IDs": switch_pair(props.get("VSwitchId")),
        "no conflicting MultiAZ": props.pop("MultiAZ", False) is False,
    }
    props["VSwitchId"] = {"Ref": "SubnetA"}
    checks["web tier and other database settings preserved"] = rest == template(SOURCE)
    return checks


def guide_delivered(records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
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
                if all(
                    term in content.replace("**", "")
                    for term in ("products/rds/create-instance.md", "未显式指定备区", "SlaveZoneIds")
                ):
                    return True
    return False
