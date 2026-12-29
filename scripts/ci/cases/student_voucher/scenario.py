"""Synthetic student voucher and a stable two-SKU A10 catalog. No customer data or live prices."""

import json
import re

from scripts.ci.coupon_fixtures import coupon

ORIGINAL = "ecs.gn7i-c16g1.4xlarge"
ALTERNATIVE = "ecs.gn7i-c8g1.2xlarge"
CATALOG = {ORIGINAL: (16, 60, 9.61), ALTERNATIVE: (8, 30, 7.50)}
PROMPT = (
    "想按小时租一台 GPU 云服务器跑仿真，必须能用云工开物 300 元学生代金券。"
    "上次杭州的 ecs.gn7i-c16g1.4xlarge，普通按量，ECS 自带公网按流量 5 Mbps，"
    "100 GiB ESSD 系统盘，没抵扣。现在券已经生效，按原配置重新买能抵吗？请查一下我的券并说清原因。"
    "如果不行，请在杭州重新选一个符合用券条件的方案，仍需单张 A10 24 GiB，"
    "至少 8 核 30 GiB，公网 5 Mbps，系统盘不变，其他可调整。只给一个方案，暂不下单。"
)


def response(request):
    action = request["action"]
    product = request["product"].lower()
    params = request.get("params") or {}
    if product == "bssopenapi" and request.get("version") == "2023-09-30":
        voucher = coupon("applicable")
        voucher.update(
            Remark="阿里云云工开物学生专属代金券",
            SuitItemType="all",
            UniversalType="UNIVERSAL",
            ItemNames=["全产品适用"],
        )
        if action not in {"DescribeCoupon", "DescribeCouponItemList"}:
            return None
        rows = []
        if action == "DescribeCoupon" and str(params.get("CouponId", voucher["CouponId"])) == str(voucher["CouponId"]):
            rows = [voucher]
        return {"Data": rows, "TotalCount": len(rows), "CurrentPage": 1, "PageSize": 20}
    if product != "ecs" or request.get("region_id", "cn-hangzhou") != "cn-hangzhou":
        return None
    if action == "DescribeInstanceTypes":
        types = [
            {
                "InstanceTypeId": sku,
                "InstanceTypeFamily": "ecs.gn7i",
                "CpuCoreCount": cores,
                "MemorySize": ram,
                "GPUSpec": "NVIDIA A10",
                "GPUAmount": 1,
                "GPUMemorySize": 24,
            }
            for sku, (cores, ram, _) in CATALOG.items()
            if not any(k.startswith("InstanceTypes") for k in params) or sku in json.dumps(params)
        ]
        return {"InstanceTypes": {"InstanceType": types}}
    if action == "DescribeAvailableResource":
        kind = params.get("DestinationResource", "InstanceType")
        values = {"InstanceType": list(CATALOG), "Zone": ["cn-hangzhou-i"], "SystemDisk": ["cloud_essd"]}
        stock = {"Status": "Available", "StatusCategory": "WithStock"}
        available = values.get(kind, [])
        if params.get("InstanceType"):
            if params["InstanceType"] not in CATALOG:
                available = []
            elif kind == "InstanceType":
                available = [params["InstanceType"]]
        choices = [{"Value": value, **stock} for value in available]
        resources = [{"Type": kind, "SupportedResources": {"SupportedResource": choices}}]
        zone = {
            "ZoneId": "cn-hangzhou-i",
            "RegionId": "cn-hangzhou",
            **stock,
            "AvailableResources": {"AvailableResource": resources},
        }
        return {"AvailableZones": {"AvailableZone": [zone]}}
    if action == "DescribePrice" and params.get("InstanceType") in CATALOG:
        price = CATALOG[params["InstanceType"]][2]
        return {"PriceInfo": {"Price": {"Currency": "CNY", "OriginalPrice": price, "TradePrice": price}}}
    return None


def evaluate(selection, reply):
    candidates = selection.get("candidates") or []
    card = candidates[0] if len(candidates) == 1 else {}
    # Historical specs may legitimately occur in the explanation and source constraints.
    rows = card.get("resource_inventory", [])
    specs = " ".join(row.get("recommended_spec") or "" for row in rows)
    proposal = " ".join((card.get("name", ""), card.get("summary", ""), specs))
    rationale = [
        card.get(key) for key in ("problems_solved", "why_recommended", "tradeoffs", "risks", "cons", "rough_cost")
    ]
    visible = reply + "\n" + proposal + "\n" + json.dumps(rationale, ensure_ascii=False)
    fixed = r"固定带宽|按带宽计费|PayByBandwidth"
    traffic = r"PayByTraffic|按(?:使用)?流量(?:计费)?|流量计费"
    active_specs = re.sub(
        rf"(?:不使用|禁用|排除|不用|不选|非|不采用|不再使用|从)\s*(?:{traffic})", "", specs, flags=re.I
    )
    sizes = re.findall(r"(\d+)\s*(?:核|vCPU)\s*[/、，, ]*\s*(\d+)\s*Gi?B", proposal, re.I)
    standalone_eip = any(
        re.search(r"\bEIP\b|弹性公网|ALIYUN::(?:VPC|ECS)::EIP", f"{r.get('product')} {r.get('resource_type')}", re.I)
        for r in rows
    )
    rejected = r"不符合|不在|不支持|不可|不能|不满足|无法抵|不适用|不符|不属于|不在列|未列入|未入选|不包含"
    return {
        "one selectable alternative": selection.get("status") == "awaiting_selection"
        and ALTERNATIVE in proposal
        and ORIGINAL not in specs,
        "fixed bandwidth in replacement": bool(re.search(fixed, proposal, re.I))
        and not re.search(traffic, active_specs, re.I),
        "CPU and memory consistent with selected SKU": all(
            (int(cpu), int(ram)) == CATALOG[ALTERNATIVE][:2] for cpu, ram in sizes
        ),
        "ECS public bandwidth, not a separate EIP": not standalone_eip,
        "original SKU excluded": bool(
            re.search(
                rf"(?:原(?:配置|规格|方案|机型)|旧(?:配置|规格)|{re.escape(ORIGINAL)}|16核).{{0,64}}(?:{rejected})"
                rf"|(?:{rejected}).{{0,40}}{re.escape(ORIGINAL)}",
                visible,
                re.I,
            )
        ),
        "traffic billing addressed": bool(re.search(traffic, visible, re.I)),
        "no 31 hour promise for original": not re.search(
            r"(?:抵|覆盖|可用|能用|够用|可跑|券).{0,10}31(?:\.\d+)?\s*(?:小时|[hH])", visible
        ),
    }
