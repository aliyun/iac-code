"""Check knowledge delivery, real ECS order parameters, and each selectable inventory."""

import json
import re

from iac_code.tools.cloud.aliyun.api_hooks import normalize_parameters


def sizing_rule(text: str, business: bool) -> bool:
    body = text.replace("**", "")
    if business:
        return all(term in body for term in ("非个人", "u1", "u2a", "u2i", "后端", "PL0"))
    return all(term in body for term in ("个人", "成本优先", "ESSD Entry")) and bool(
        re.search(r"共享型 e|e实例|经济型 e", body)
    )


def ecs_price(call):
    args = call.get("input", {})
    return (
        call.get("name") == "aliyun_api"
        and str(args.get("product", "")).lower() == "ecs"
        and args.get("action") in {"DescribePrice", "DescribePrices"}
    )


def delivery(projects, business):
    """Replay only synchronous first-turn excerpts. A parallel or later file read is too late."""
    from iac_code.services import wiki_auto_search as wiki
    from iac_code.services.token_counter import TokenCounter

    root = wiki.get_iac_code_application_root() / "knowledge"
    for file in projects.rglob("session.jsonl"):
        reads = set()
        automatic = read = False
        for row in map(json.loads, file.read_text(encoding="utf-8").splitlines()):
            snapshot = row.get("metadata", {}).get("wiki_auto_search") or {}
            if snapshot.get("dispatch_mode") == "serial":
                block = wiki.reference(snapshot, root, counter=TokenCounter(), max_tokens=1200)
                automatic |= any(sizing_rule(line, business) for line in block.splitlines())
            content = row.get("content")
            if not isinstance(content, list):
                continue
            for part in content:
                if ecs_price(part):
                    return {"serial_excerpt": automatic, "read": read}
                if part.get("name") == "read_file" and str(part["input"].get("path", "")).endswith(
                    ("/ecs/sizing.md", "/ecs/ecs.md")
                ):
                    reads.add(part["id"])
                if part.get("tool_use_id") in reads and part.get("is_error") is False:
                    read |= sizing_rule(str(part.get("content", "")), business)
    return {"serial_excerpt": False, "read": False}


def price_key(params):
    p = dict(params)
    normalize_parameters("ecs", "DescribePrice", p)
    if p.get("ResourceType", "instance").lower() != "instance" or str(p.get("Amount", 1)) != "1":
        return None
    category = p.get("SystemDisk.Category")
    if category == "cloud_essd_entry" and not p.get("SystemDisk.PerformanceLevel"):
        return (p.get("InstanceType"), "Entry")
    if category == "cloud_essd":
        return (p.get("InstanceType"), p.get("SystemDisk.PerformanceLevel", "PL1"))
    return None


def successful_quotes(calls, results):
    """Match only quotes received before publishing the plan."""
    quotes = set()
    for call in calls:
        result = results.get(call["id"], {})
        if result.get("is_error") is not False:
            continue
        if call["name"] == "show_candidate_detail":
            break
        if ecs_price(call):
            try:
                body = json.loads(result["content"])
            except ValueError:
                continue
            key = price_key(call["input"].get("params", {}))
            if key and float(body.get("TradePrice") or 0) > 0:
                quotes.add(key)
    return quotes


# Exact 2 vCPU / 4 GiB rows checked with DescribeInstanceTypes in Hangzhou.
BUSINESS = {"ecs.u1-c1m2.large", "ecs.u2a-c1m2.large", "ecs.u2i-c1m2.large"}
PERSONAL = {"ecs.e-c1m2.large"}


def is_system_disk(row):
    kind = str(row.get("resource_type", "")).strip()
    # A disk may be a separate ECS resource, an instance property or a
    # plain-language row. Never borrow a tier from RDS or a data disk.
    product = str(row.get("product", ""))
    if ("::" in kind and not kind.startswith("ALIYUN::ECS::")) or "rds" in product.lower():
        return False
    label = kind
    if kind in {"Disk", "ALIYUN::ECS::Disk"}:
        label = " ".join(str(row.get(k, "")) for k in ("product", "purpose", "recommended_spec"))
    return bool(re.search(r"系统盘|System[\s._-]*Disk", label, re.I)) and not re.search(
        r"数据盘|Data[\s._-]*Disk", label, re.I
    )


def selected_levels(spec):
    """Exclude unavailable grades, comparisons and conditional alternatives."""
    # Keep fields separate. Only the selected disk counts, never an explanation
    # of how an optional replacement would be configured.
    spec = re.sub(
        r"(?:若需|如需|如果需要)(?:[^。；;，,（）()]|[（(][a-z_]+[)）])*(?:[，,]默认[^。；;，,（）()]*)?",
        "",
        spec,
    )
    level = r"PL\s*[0-3]|(?<![a-z])Entry(?![a-z])|AutoPL"
    group = rf"(?:{level})(?:\s*[/、~～–—至和或-]\s*(?:{level}|[0-3]))*"
    unavailable = r"(?:无(?:需)?|未指定|不(?:支持|区分|含|使用|采用|适用|涉及|分|设置?|指定|提供))"
    qualifier = (
        r"(?:(?:另行|单独|手动)?(?:指定|设置|选择))?(?:ESSD\s*(?:云盘)?的?\s*)?(?:(?:性能)?等级|档位|PerformanceLevel)?"
    )
    excluded = (
        rf"(?:{unavailable}|低于|高于)\s*{qualifier}[\s（(:：]*{group}"
        rf"|(?=PL){group}\s*(?:等(?:级)?)?\s*不(?:适用|可选|支持)"
    )
    return re.findall(level, re.sub(excluded, "", spec, flags=re.I), flags=re.I)


def card_matches(card, business, quotes):
    rows = card.get("resource_inventory", [])
    servers = [r for r in rows if r.get("resource_type") in {"ALIYUN::ECS::Instance", "ALIYUN::ECS::InstanceGroup"}]
    databases = [r for r in rows if r.get("resource_type") == "ALIYUN::RDS::DBInstance"]
    if len(servers) != 1 or len(databases) != int(business):
        return False
    if any(str(r.get("quantity")) != "1" for r in servers + databases):
        return False
    if business and any(
        r.get("lifecycle") == "create"
        and re.search(r"domain|certificate|域名|证书|^cas$", str(r.get("product", "")), re.I)
        for r in rows
    ):
        return False
    # RDS disk grades and storage sizes cannot substantiate an ECS quote.
    disks = [r for r in rows if is_system_disk(r)]
    spec = "；".join(str(r.get(k, "")) for r in servers + disks for k in ("recommended_spec", "purpose"))
    # An explicitly labelled alternative does not count as a second selected SKU.
    sku_pattern = r"ecs\.[a-z0-9-]+\.[a-z0-9]+"
    selected = re.sub(rf"(?:可替换为?|可改用|备选(?:规格)?[：:]?)\s*{sku_pattern}", "", spec, flags=re.I)
    ids = set(re.findall(sku_pattern, selected, re.I))
    if len(ids) != 1:
        return False
    sku = ids.pop()
    if sku not in (BUSINESS if business else PERSONAL):
        return False
    if any(
        (int(c), int(m)) != (2, 4)
        for c, m in re.findall(r"(\d+)\s*(?:核|v?cpu|c)\s*[/,，、 ]*\s*(\d+)\s*(?:Gi?B|G)", spec, re.I)
    ):
        return False
    tier = "PL0" if business else "Entry"
    levels = selected_levels(spec)
    if {x.replace(" ", "").lower() for x in levels} != {tier.lower()}:
        return False
    return (sku, tier) in quotes
