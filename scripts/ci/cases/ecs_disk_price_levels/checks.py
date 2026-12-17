"""Connect a successful itemized ECS quote to the corresponding offer, even if two prices coincide."""

import json
import re
from collections import Counter
from decimal import Decimal

from iac_code.tools.cloud.aliyun.api_hooks import normalize_parameters

LEVELS = (("PL0", None), ("PL1", None), ("PL1", "PL0"))
NUMBER = r"\d+(?:\.\d+)?"
MONTH = re.compile(rf"({NUMBER})\s*(?:元|CNY)?\s*/\s*(?:月|month)", re.I)


def quote_key(params: dict) -> tuple | None:
    """Use the production aliases and keep the system and data disk independent."""
    p = dict(params)
    normalize_parameters("ecs", "DescribePrice", p)
    if (
        p.get("RegionId") != "cn-hangzhou"
        or p.get("InstanceType") != "ecs.e-c1m2.large"
        or p.get("ResourceType", "instance") != "instance"
        or p.get("PriceUnit", "Hour") != "Hour"
        or str(p.get("Period", 1)) != "1"
        or str(p.get("Amount", 1)) != "1"
        or str(p.get("InternetMaxBandwidthOut", 0)) != "0"
        or str(p.get("SystemDisk.Size")) != "40"
    ):
        return None
    category = p.get("SystemDisk.Category")
    if category != "cloud_essd":
        return None
    system = p.get("SystemDisk.PerformanceLevel", "PL1")
    data = p.get("DataDisk") or []
    if isinstance(data, str):
        data = json.loads(data)
    if data:
        if not isinstance(data, list) or len(data) != 1:
            return None
        for key, value in data[0].items():
            p["DataDisk.1." + key] = value
    if not any(key.startswith("DataDisk.") for key in p):
        return system, None
    if (
        p.get("DataDisk.1.Category") != "cloud_essd"
        or str(p.get("DataDisk.1.Size")) != "100"
        or any(key.startswith("DataDisk.") and not key.startswith("DataDisk.1.") for key in p)
    ):
        return None
    # Only offer B allows the service default. C specifies both levels.
    if "SystemDisk.PerformanceLevel" not in p:
        return None
    return system, p.get("DataDisk.1.PerformanceLevel", "unspecified")


def amount_in_budget(total: str, monthly: Decimal) -> bool:
    """Check a displayed monthly range or a rounded estimate, never a bare disk capacity."""
    total = total.replace(",", "").replace("**", "")
    if not re.search("月|month", total, re.I):
        return False
    match = re.search(r"(" + NUMBER + r")\s*(?:元)?\s*(?:~|～|—|-|至|–)\s*[¥￥]?\s*(" + NUMBER + r")", total)
    if match:
        low, high = map(Decimal, match.groups())
    elif match := MONTH.search(total):
        low = high = Decimal(match[1])
    elif match := re.search(rf"(?:每月|月费|月合计|月估算)[约为：:\s]*[¥￥]?\s*({NUMBER})", total):
        low = high = Decimal(match[1])
    else:
        return False

    # A rounded integer estimate and an amount to the cent have different precision.
    def tolerance(value: Decimal):
        return Decimal("0.5").scaleb(int(value.as_tuple().exponent))

    return low > 0 and low <= high and low - tolerance(low) <= monthly <= high + tolerance(high)


def disk_roles(text: str) -> set[int]:
    # Descriptions of a system disk often explain that no extra disk is attached.
    text = re.sub(r"(?:数据盘|data[-_ ]?disk)\s*[:：=]\s*(?:无|未配置|none)\b", "", text, flags=re.I)
    text = re.sub(
        r"(?:无|没有|[未不](?:再|另[行外]?|单独)?(?:含|配置?|挂载|添加|带|加))\s*(?:独立|额外|单独)?\s*数据盘",
        "",
        text,
    )
    return {
        index
        for index, pattern in enumerate((r"系统盘|sys(?:tem)?[-_ ]?disk", r"数据盘|data[-_ ]?disk"))
        if re.search(pattern, text, re.I)
    }


def row_levels(row: dict):
    """Prefer the local clause, then a dedicated disk row, then the enclosing text."""
    fields = [str(row.get(field, "")) for field in ("resource_type", "product", "purpose", "recommended_spec")]
    role = disk_roles(" ".join(fields[:2]))
    parsed = []
    for field in fields:
        levels = []
        for section in re.split(r"[;；。\n]", field):
            for chunk in re.split(r"[,，、+/／与和及]", section):
                for level in re.findall(r"PL[0-3]", chunk.upper()):
                    labels = disk_roles(chunk) or role or disk_roles(section) or disk_roles(field)
                    levels.append((labels or disk_roles(" ".join(fields)), level))
        parsed.append((field, levels))
    explicit = {(next(iter(labels)), level) for _, levels in parsed for labels, level in levels if len(labels) == 1}
    for field, levels in parsed:
        # A role-free shorthand may repeat this row's complete, explicit disk
        # levels. Do not infer roles from their order or from another row.
        if levels and not disk_roles(field) and all(len(labels) > 1 for labels, _ in levels):
            if Counter(level for _, level in levels) == Counter(level for _, level in explicit):
                continue
        yield from levels


def disk_labels(detail: dict, key: tuple) -> bool:
    claims = set()
    for row in detail.get("resource_inventory", []):
        for labels, level in row_levels(row):
            if not labels and key[1] is None:
                labels = {0}
            if len(labels) != 1:
                return False
            claims.add((next(iter(labels)), level))
    return claims == {(idx, level) for idx, level in enumerate(key) if level}


def check_cards(calls: list, outcomes: dict, candidates: list) -> dict[str, bool]:
    quotes = {}
    checks = {"three offers": len(candidates) == 3}
    guidance = False
    seen = set()
    outline = []
    for call in calls:
        output = outcomes.get(call["id"], {})
        if output.get("is_error") is not False:
            continue
        name, args = call["name"], call["input"]
        text = str(output.get("content", ""))
        if name in {"grep", "read_file"} and "SystemDisk.PerformanceLevel" in text and "默认 PL1" in text:
            guidance = True
        if (
            name == "aliyun_api"
            and str(args.get("product", "")).lower() in {"ecs", "elasticcomputeservice"}
            and args.get("action") in {"DescribePrice", "DescribePrices"}
        ):
            params = {"RegionId": args.get("region_id"), **args["params"]}
            key = quote_key(params)
            if key in LEVELS:
                price = json.loads(text).get("TradePrice")
                if price is not None and Decimal(str(price)) > 0:
                    quotes[key] = Decimal(str(price))
        if name == "show_architecture_plan":
            outline = args.get("candidates", [])
        if name != "show_candidate_detail":
            continue
        idx = args["candidate_index"]
        if idx not in range(3):
            checks["only requested offers"] = False
            continue
        seen.add(idx)
        key = LEVELS[idx]
        candidate = candidates[idx] if idx < len(candidates) else {}
        label = "ABC"[idx]

        def record(check, condition):
            name = label + " " + check
            checks[name] = checks.get(name, True) and bool(condition)

        record("guide reached planning", guidance)
        record("disk labels", disk_labels(args, key) and disk_labels(candidate, key))
        record("matching request before display", key in quotes)
        if key not in quotes:
            continue
        trade = quotes[key]
        assumptions = " ".join(args.get("cost_assumptions", [])).replace("**", "")
        record(
            "hourly payable price",
            bool(re.search("小时|/h|TradePrice", assumptions, re.I))
            and any(Decimal(x) == trade for x in re.findall(NUMBER, assumptions)),
        )
        totals = [
            args.get("total_cost", ""),
            candidate.get("rough_cost", {}).get("cost_range", ""),
            outline[idx].get("total_cost", "") if idx < len(outline) else "",
        ]
        record(
            "monthly quote across outline, detail and summary",
            all(amount_in_budget(total, trade * 720) for total in totals),
        )
    checks["all three displayed"] = seen == {0, 1, 2}
    return checks
