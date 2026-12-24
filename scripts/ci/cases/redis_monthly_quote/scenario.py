"""Two-turn Redis quote and consolidation, using synthetic inputs and a simulated pricing service."""

import json
from dataclasses import replace
from types import SimpleNamespace

from iac_code.agent.agent_loop import AgentLoop
from iac_code.tools.base import ToolRegistry
from iac_code.tools.cloud.aliyun.api_contract import RequestBuilder
from iac_code.tools.cloud.aliyun.openmeta import ParameterMetadata
from iac_code.types.permissions import ToolPermissionContext
from iac_code.types.stream_events import PermissionRequestEvent, TextDeltaEvent
from tests.tools.cloud.aliyun.test_aliyun_api_permissions import (
    _approved_execution_context,
    _canonical_contract,
    _execution_runtime,
)

FIRST = """清单：北京，Redis 社区版 4 GB 标准双副本（redis.master.stand.default），VPC，2 台，新购包月。
按照上面的内容生成一份报价。用 aliyun_api 调用 R-kvstore 的 DescribePrice 查询一个月目录价。
返回 JSON 数字字段 unit（单台月价）、redis（两台月小计），单位为元。"""
SECOND = """另有两份已确认的报价，ECS 每月 1000 元，RDS 每月 200 元。
把这两份和刚才的两台 Redis 报价合成一份表格。用一行 JSON 输出五个数字列：
ecs、rds、redis（各自的月小计）、monthly（三项月小计之和）、annual（全部资源月合计乘 12）。"""


def quote(params):
    if "Instances" in params:
        raise ValueError("This fixture supports a single configuration with Quantity")
    if params.get("RegionId") != "cn-beijing" or params.get("InstanceClass") != "redis.master.stand.default":
        raise ValueError("Unexpected quote configuration")
    quantity = int(params.get("Quantity", 1))
    prepaid = params.get("ChargeType") == "PrePaid"
    amount = quantity * (340 * int(params["Period"]) if prepaid else 0.71)
    # Replicate the order vs. module scale difference seen in the original response.
    module = {"StandPrice": round(amount * 100), "PayFee": round(amount * 100)}
    order = {"Currency": "CNY", "OriginalAmount": amount, "TradeAmount": amount}
    sub = {**order, "ModuleInstance": {"ModuleInstance": [module]}}
    return {"Order": order, "SubOrders": {"SubOrder": [sub]}}


def price_tool():
    names = "RegionId InstanceClass InstanceType NetworkType OrderType NodeType ChargeType Quantity Period"
    params = tuple(
        ParameterMetadata(
            key,
            "query",
            key in {"RegionId", "OrderType"},
            None,
            None,
            {"type": "integer" if key in {"Quantity", "Period"} else "string"},
            None,
            None,
        )
        for key in names.split()
    )
    contract = _canonical_contract(product="R-kvstore", version="2015-01-01", action="DescribePrice", parameters=params)
    tool, services = _execution_runtime(contract)
    services.request_builder = RequestBuilder()
    prepare = services.transport_router.prepare
    requests = []

    def prepare_quote(**kwargs):
        prepared = prepare(**kwargs)

        async def execute(*, budget):
            params = dict(kwargs["request"].canonical_query)
            response = await prepared.execute(budget=budget)
            try:
                body = quote(params)
            except ValueError as error:
                return replace(response, status=400, body={"Code": "InvalidParameter", "Message": str(error)})
            requests.append(params)
            return replace(response, body=body)

        return SimpleNamespace(execute=execute)

    services.transport_router.prepare = prepare_quote
    return tool, requests


async def replay_original_requests():
    """Exercise the historical bad calls even if the live model gets them right on the first try."""
    tool, requests = price_tool()
    params = {
        "RegionId": "cn-beijing",
        "InstanceClass": "redis.master.stand.default",
        "InstanceType": "Redis",
        "OrderType": "BUY",
        "NetworkType": "VPC",
        "Quantity": 1,
    }

    async def send(**changes):
        call = tool.prepare_invocation_input(
            {
                "product": "R-kvstore",
                "action": "DescribePrice",
                "version": "2015-01-01",
                "region_id": "cn-beijing",
                "params": {**params, **changes},
            }
        )
        _, context = await _approved_execution_context(tool, call)
        return await tool.execute(tool_input=call, context=context)

    initial = await send(NodeType="double", ChargeType="PrePaid", Period=1)
    retries = [await send(Period=months) for months in (1, 12)]
    return {
        "dual replica quote preserves billing": not initial.is_error
        and len(requests) == 1
        and requests[0]
        == {**params, "NodeType": "MASTER_SLAVE", "ChargeType": "PrePaid", "Period": "1", "Quantity": "1"},
        "ambiguous retries stopped locally": len(requests) == 1
        and all(r.is_error and "ChargeType=PrePaid" in r.content for r in retries),
    }


def evaluate(requests, first, second):
    return {
        "monthly subscription actually queried": bool(requests)
        and all(
            p.get("OrderType") == "BUY"
            and p.get("ChargeType") == "PrePaid"
            and str(p.get("Period")) == "1"
            and str(p.get("Quantity", 1)) in {"1", "2"}
            and p.get("NodeType", "MASTER_SLAVE") == "MASTER_SLAVE"
            for p in requests
        ),
        "two Redis instances at the order price": first.get("unit") == 340 and first.get("redis") == 680,
        "consolidated quote retains all subtotals": [second.get(k) for k in ("ecs", "rds", "redis")]
        == [1000, 200, 680],
        "monthly and annual totals": second.get("monthly") == 1880 and second.get("annual") == 22560,
    }


async def replay(provider, workspace):
    checks = await replay_original_requests()
    tool, requests = price_tool()
    registry = ToolRegistry()
    registry.register(tool)
    loop = AgentLoop(
        provider_manager=provider,
        cwd=str(workspace),
        tool_registry=registry,
        max_turns=6,
        system_prompt="你是阿里云运维助手，按实际询价结果回答。只查询，不创建资源。",
        permission_context=ToolPermissionContext(cwd=str(workspace)),
        result_storage_dir=workspace / "results",
    )

    async def ask(prompt):
        answer = ""
        async for event in loop.run_streaming(prompt):
            if isinstance(event, PermissionRequestEvent) and event.response_future and not event.response_future.done():
                event.response_future.set_result(False)
            if isinstance(event, TextDeltaEvent):
                answer += event.text
        return json.JSONDecoder().raw_decode(answer[answer.index("{") :])[0]

    first = await ask(FIRST)
    first_requests = requests.copy()
    second = await ask(SECOND)
    print(json.dumps({"requests": requests, "quote": first, "merged": second}, ensure_ascii=False))
    checks.update(evaluate(first_requests, first, second))
    searches = [m.metadata.get("wiki_auto_search", {}) for m in loop.context_manager.get_context_messages()]
    redis_hits = [
        hit for search in searches for hit in search.get("hits", []) if hit["path"].endswith("/redis/describe-price.md")
    ]
    checks["Auto Wiki found Redis guidance"] = bool(redis_hits)
    print("Redis Wiki lines:", [line["number"] for hit in redis_hits for line in hit["lines"]])
    return checks
