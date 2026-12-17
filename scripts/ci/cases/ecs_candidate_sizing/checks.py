"""Check the customer-visible ECS choice against a complete API row and the final ROS input."""

import html
import json
import re

TARGET = "ecs.e-c1m1.large"
SPEC = re.compile(r"ecs\.[a-z0-9-]+\.[a-z0-9]+", re.I)
CPU = re.compile(r"(?<![\d.])(\d+)\s*(?:v?cpu|核|c(?![a-z]))", re.I)
MEMORY = re.compile(r"(\d+(?:\.\d+)?)\s*(?:GiB|GB|G)(?![a-z])", re.I)
# An unavailable alternative can be quoted in the same summary. Validate its
# own adjacent pair before checking the values claimed for the selected SKU.
SMALL = r"(?<![a-z0-9_.-])(?:(?:ecs\.)?e-c1m1\.)?small(?![a-z0-9])"
PAIR = CPU.pattern + r"[\s、,，/／+]*" + MEMORY.pattern
ALTERNATIVES = (
    re.compile(SMALL + r"[\s（(：:=]*(?:为|是)?\s*" + PAIR, re.I),
    re.compile(PAIR + r"\s*的\s*" + SMALL, re.I),
)


def sizing_matches(text: str, *, required: bool = True) -> bool:
    """Ignore a separate disk size, but reject any conflicting CPU or RAM claim."""
    text = text.replace("**", "").replace("`", "")
    for pattern in ALTERNATIVES:
        if any(int(m[1]) != 1 or float(m[2]) != 1 for m in pattern.finditer(text)):
            return False
        text = pattern.sub(" ", text)
    cpus = list(CPU.finditer(text))
    ram = []
    for match in MEMORY.finditer(text):
        before, after = text[: match.start()], text[match.end() :]
        if re.search(r"(?:盘|ESSD|SSD|disk|存储|流量)\s*[:：=]?\s*$", before, re.I) or re.match(
            r"\s*(?:系统盘|数据盘|云盘|ESSD|SSD|硬盘|disk|流量)", after, re.I
        ):
            continue
        if (
            re.search(r"(?:内存|RAM|memory)\s*[:：=]?\s*$", before, re.I)
            or re.match(r"\s*(?:内存|RAM|memory)", after, re.I)
            or any(0 <= match.start() - cpu.end() <= 12 for cpu in cpus)
        ):
            ram.append(float(match[1]))
    return (not required or bool(cpus and ram)) and all(int(c[1]) == 2 for c in cpus) and all(m == 2 for m in ram)


def card_matches(card: dict) -> bool:
    name = card.get("name") or card.get("candidate_name") or ""
    rows = card.get("resource_inventory") or []
    specs = [str(row.get("recommended_spec", "")) + " " + str(row.get("purpose", "")) for row in rows]
    visible = json.dumps([name, card.get("summary"), card.get("cost_assumptions"), specs], ensure_ascii=False)
    return (
        sizing_matches(name)
        and all(model == TARGET for model in SPEC.findall(name))
        and any(TARGET in SPEC.findall(spec) and sizing_matches(spec) for spec in specs)
        and sizing_matches(visible)
    )


def template_type(template: dict, parameters: dict) -> list:
    """Resolve the actual InstanceType, including parameter overrides from the confirmation."""
    types = []
    for resource in template.get("Resources", {}).values():
        if resource.get("Type") not in {"ALIYUN::ECS::Instance", "ALIYUN::ECS::InstanceGroup"}:
            continue
        props = resource.get("Properties", {})
        value = props.get("InstanceType")
        if isinstance(value, dict) and "Ref" in value:
            key = value["Ref"]
            value = parameters.get(key, template.get("Parameters", {}).get(key, {}).get("Default"))
        types.append(value)
    return types


def lookup_evidence(calls: list, outcomes: dict, records: list | None = None) -> dict[str, bool]:
    """Accept delivered knowledge through either tools or runtime Wiki, before the first card."""
    fields = ("DescribeInstanceTypes", "InstanceTypeId", "CpuCoreCount", "MemorySize")
    guides = tuple("clouds/aliyun/products/ecs/" + name + ".md" for name in ("sizing", "hardware", "availability"))
    guidance = paired = False
    for call in calls:
        if call["name"] == "show_candidate_detail":
            break
        outcome = outcomes.get(call["id"], {})
        if outcome.get("is_error") is not False:
            continue
        content = str(outcome.get("content", ""))
        if call["name"] == "read_file":
            guidance |= str(call.get("input", {}).get("path", "")).endswith(guides) and all(
                field in content for field in fields
            )
        elif call["name"] == "grep":
            guidance |= any(guide in content for guide in guides) and all(field in content for field in fields)
        if call["name"] == "aliyun_api" and call["input"].get("action") == "DescribeInstanceTypes":
            try:
                rows = json.loads(content)["InstanceTypes"]["InstanceType"]
            except (ValueError, KeyError, TypeError):
                continue
            paired |= any(
                row.get("InstanceTypeId") == TARGET and row.get("CpuCoreCount") == 2 and row.get("MemorySize") == 2
                for row in rows
            )
    for record in records or []:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        try:
            messages = json.loads(attrs.get("gen_ai.input.messages", "[]"))
        except (TypeError, ValueError):
            continue
        parts = [part for message in messages for part in message.get("parts", [])]
        if any(p.get("type") == "tool_call" and p.get("name") == "show_candidate_detail" for p in parts):
            continue
        for part in parts:
            content = str(part.get("content", ""))
            if part.get("type") == "text" and content.startswith('<knowledge_search_results source="runtime">'):
                content = html.unescape(content)
                guidance |= any(guide in content for guide in guides) and all(field in content for field in fields)
    return {"instance sizing guidance reached planning": guidance, "target row verified": paired}
