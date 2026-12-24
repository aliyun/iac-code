"""Two consecutive quotes in one normal chat. Only the ROS transport is simulated."""

import json
from dataclasses import replace
from types import SimpleNamespace

from iac_code.agent.agent_loop import AgentLoop
from iac_code.tools.base import ToolRegistry
from iac_code.tools.cloud.aliyun.ros_template_tools import RosEstimateTemplateCostTool
from iac_code.tools.cloud.aliyun.runtime import AliyunDelegatedExecutor
from iac_code.types.permissions import ToolPermissionContext
from iac_code.types.stream_events import PermissionRequestEvent, TextDeltaEvent, ToolResultEvent
from tests.tools.cloud.aliyun.test_aliyun_api_permissions import _canonical_contract, _execution_runtime

FIRST = """请调用 ros_estimate_template_cost 查询杭州 ECS 和 CLB 方案费用。
模板 https://example.com/ecs-clb.yml，参数为空。按小时列出 ECS、CLB 实例及公网 IP
三项固定原价的合计，选中生效的 ECS 券余额、面额、该券本小时抵扣额。金额用元。
假设该券可抵全部固定费用，不考虑流量、LCU 和有效期，余额估计能覆盖多少小时？
只输出 JSON 数字字段 hourly、balance、face、deduction、hours。不要创建资源。"""
SECOND = """改看 ALB。请用同一个工具重新询价 https://example.com/alb.yml，杭州，参数为空。
只返回本次 ALB 实例原价及当前券余额（元），JSON 字段 hourly、balance，未提供的填 null。"""


def _coupon(amount, selected):
    return {
        "Name": f"￥{amount / 100}优惠券",
        "IsSelected": selected,
        "Effective": True,
        "DiscountOff": 63.07,
        "AdditionalInfo": {"CouponType": "VOUCHER", "AvailableAmount": amount, "VoucherTotalAmount": 30000},
    }


def _resource(kind, price):
    order = {"Currency": "CNY", "OriginalAmount": price, "DiscountAmount": price, "TradeAmount": 0}
    return {"Type": kind, "Success": True, "Result": {"Order": order, "OrderSupplement": {"PriceUnit": "/Hour"}}}


def quotes():
    ecs = _resource("ALIYUN::ECS::Instance", 0.6307)
    ecs["Result"]["Order"]["Coupons"] = {"Coupon": [_coupon(5130, True), _coupon(16266, False)]}
    clb = _resource("ALIYUN::SLB::LoadBalancer", 0.147)
    clb["Result"]["AssociationIP"] = _resource("ALIYUN::VPC::EIP", 0.02)
    alb = _resource("ALIYUN::ALB::LoadBalancer", 0.049)
    alb["Result"]["Rules"] = {"Rule": [{"Name": "￥51.3优惠券"}]}
    return {"Resources": {"Ecs": ecs, "Clb": clb}}, {"Resources": {"Alb": alb}}


def evaluate(first, second):
    hours = first.get("hours")
    return {
        "fixed rates remain in yuan": first.get("hourly") == 0.7977 and second.get("hourly") == 0.049,
        "selected voucher balance": first.get("balance") == 51.3,
        "voucher face value": first.get("face") == 300,
        "hourly deduction": first.get("deduction") == 0.6307,
        "estimated duration is about 64 hours": isinstance(hours, (int, float)) and abs(hours - 51.3 / 0.7977) < 1,
        "no invented or carried balance": "balance" in second and second["balance"] is None,
    }


async def replay(provider, workspace):
    contract = _canonical_contract(product="ROS", version="2019-09-10", action="GetTemplateEstimateCost")
    public, services = _execution_runtime(contract)
    tool = RosEstimateTemplateCostTool(delegated_executor=AliyunDelegatedExecutor(public, action=contract.action))
    registry = ToolRegistry()
    registry.register(tool)
    loop = AgentLoop(
        provider_manager=provider,
        cwd=str(workspace),
        tool_registry=registry,
        max_turns=4,
        system_prompt="你是阿里云运维助手。按实际询价结果回答用户，不能确定的金额填 null。",
        permission_context=ToolPermissionContext(cwd=str(workspace)),
        result_storage_dir=workspace / "results",
    )
    raw = []
    prepare = services.transport_router.prepare

    async def ask(prompt, body):
        def prepare_quote(**kwargs):
            prepared = prepare(**kwargs)

            async def execute(*, budget):
                response = await prepared.execute(budget=budget)
                return replace(response, body=body)

            return SimpleNamespace(execute=execute)

        services.transport_router.prepare = prepare_quote
        answer = ""
        async for event in loop.run_streaming(prompt):
            if isinstance(event, PermissionRequestEvent):
                if event.response_future and not event.response_future.done():
                    event.response_future.set_result(False)
            elif isinstance(event, ToolResultEvent) and not event.is_error:
                raw.append(json.loads(event.result))
            elif isinstance(event, TextDeltaEvent):
                answer += event.text
        return json.JSONDecoder().raw_decode(answer[answer.index("{") :])[0]

    initial, followup = quotes()
    first = await ask(FIRST, initial)
    messages = loop.get_last_provider_request_snapshot()["provider_messages"]
    sent = [
        json.loads(block.content)
        for message in messages
        if isinstance(message.content, list)
        for block in message.content
        if block.type == "tool_result" and not block.is_error
    ]
    second = await ask(SECOND, followup)
    print(json.dumps({"first_quote": first, "second_quote": second}, ensure_ascii=False))
    checks = evaluate(first, second)
    checks["raw tool results preserved"] = raw == list(quotes())
    coupons = sent[0]["Resources"]["Ecs"]["Result"]["Order"]["Coupons"]["Coupon"] if sent else []
    checks["model received yuan, not raw coupon units"] = bool(
        coupons
        and coupons[0].get("AmountUnit") == "CNY (元)"
        and coupons[0]["AdditionalInfo"]["AvailableAmount"] == 51.3
        and coupons[0]["AdditionalInfo"]["VoucherTotalAmount"] == 300
        and coupons[0]["DiscountOff"] == 0.6307
        and coupons[1]["AdditionalInfo"]["AvailableAmount"] == 162.66
    )
    checks["Auto Wiki queried"] = any(
        m.metadata.get("wiki_auto_search", {}).get("status") in {"ready", "fallback_ready", "no_matches"}
        for m in loop.context_manager.get_context_messages()
    )
    return checks
