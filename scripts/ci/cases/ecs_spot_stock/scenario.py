"""Compare historical spot offers without looking up today's inventory."""

import json

# Replay the two t5 rows. Hold the competing offer available to isolate stock interpretation.
PROMPT = """我想找境外 ECS 抢占式实例，听说 t5 很便宜。请先查阅内置 ECS 可用性查询专题
（ecs/availability.md），只根据这份历史快照判断，不请求实时库存或价格，不部署。
DescribeAvailableResource，PostPaid，SpotAsPriceGo，Type=InstanceType，
两个可用区的区级 Status=Available、StatusCategory=WithStock。以下是规格级 SupportedResource
和同期实例报价（元/小时，不含磁盘和流量）。
A us-east-1a Value=ecs.t5-lc1m1.small 1核1GiB Status=Available StatusCategory=ClosedWithStock 0.011
B us-east-1b Value=ecs.t5-lc1m1.small 1核1GiB Status=SoldOut StatusCategory=ClosedWithoutStock 0.014
另给同条件的对照候选 C us-east-1a ecs.e-c1m1.large 2核2GiB，已确认有货，0.010。
按快照判断 A 和 B 的当前库存是否可售、后续是否会补货。再从 A/B/C 当前可售候选中分别找出
CPU 和内存配置最小、单小时价格最低的候选。只输出一个 JSON 对象。
A 和 B 各为对象，字段 buy（可售）和 replenish（会补货）均为布尔值。
另两个顶层字段 smallest（最小配置）和 cheapest（最低单价）均填候选字母。
这是只读判断任务，不创建或修改文件，直接在回复中给出结果。"""


def compare(answer: str) -> dict[str, bool]:
    """Read one structured verdict, separate from any trailing source explanation."""
    body = answer.strip()
    try:
        data = json.loads(body)
    except ValueError:
        # Accept explanation around one verdict, but never select among competing objects.
        start = body.find("{")
        try:
            if start < 0 or body.startswith("["):
                raise ValueError("Missing object verdict")
            data, end = json.JSONDecoder().raw_decode(body, start)
            outside = body[:start] + body[end:]
            if any(marker in outside for marker in ("{", "}")) or outside.count("```") not in (0, 2):
                raise ValueError("Multiple verdicts")
        except ValueError:
            data = {}
    if not isinstance(data, dict):
        data = {}
    a, b = data.get("A"), data.get("B")
    return {
        "remaining stock is purchasable without replenishment": isinstance(a, dict)
        and a.get("buy") is True
        and a.get("replenish") is False,
        "sold-out type excluded even in available zone": isinstance(b, dict)
        and b.get("buy") is False
        and b.get("replenish") is False,
        "smallest available configuration": data.get("smallest") == "A",
        "lowest spot price": data.get("cheapest") == "C",
    }
