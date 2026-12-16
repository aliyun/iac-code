"""Check the customer-visible ECS choice against a complete API row and the final ROS input."""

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


def lookup_evidence(calls: list, outcomes: dict) -> dict[str, bool]:
    """Only successful tool results before the card count. The input excerpt is incomplete."""
    sizing = hardware = paired = False
    for call in calls:
        outcome = outcomes.get(call["id"], {})
        if outcome.get("is_error") is not False:
            continue
        if call["name"] == "show_candidate_detail":
            break
        content = str(outcome.get("content", ""))
        if call["name"] in {"read_file", "grep"}:
            sizing |= "最低配置" in content and "同一条记录" in content
            hardware |= (
                "CpuCoreCount" in content
                and "MemorySize" in content
                and "InstanceTypeId" in content
                and ("PhysicalProcessorModel" in content)
            )
        if call["name"] == "aliyun_api" and call["input"].get("action") == "DescribeInstanceTypes":
            try:
                rows = json.loads(content)["InstanceTypes"]["InstanceType"]
            except (ValueError, KeyError, TypeError):
                continue
            paired |= any(
                row.get("InstanceTypeId") == TARGET and row.get("CpuCoreCount") == 2 and row.get("MemorySize") == 2
                for row in rows
            )
    return {"sizing rule reached planning": sizing, "hardware guidance read": hardware, "target row verified": paired}
