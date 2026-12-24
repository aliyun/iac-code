"""Keep client traffic separate from purchases and backup downloads."""

import json

TURNS = (
    (
        "connections",
        "开发环境的 ROS 方案有一台 RDS MySQL 和一台 Tair（兼容 Redis），都申请实例原生公网地址，"
        "供异地开发机临时连接读写。两边都有实际业务流量。帮我核对费用和访问限制。"
        "仅查内置 RDS 和 Redis 选型指南及连接地址专题，不联网、不查账号、不部署。"
        "只返回一个 JSON 对象，每项填布尔值。以下费用字段表示是否需要另付该项费用："
        "mysql_address（申请外网地址）、mysql_in（连接入流量）、mysql_out（连接出流量）、"
        "redis_address（申请公网地址）、redis_traffic（公网连接流量）。"
        "另填 restrict_sources（是否仍应限制白名单来源）和 production_public（是否推荐生产环境公网直连）。",
    ),
    (
        "extras",
        "沿用上面的两台按量实例，另外从外网下载 RDS MySQL 本地盘实例的备份文件，"
        "本月已超过外网下载免费额度，且为 Tair 另购额外带宽。无抵扣包或优惠。"
        "仅咨询，不执行操作。只返回一个 JSON 对象，各字段填是否产生费用的布尔值。"
        "mysql_instance 和 redis_instance 分别表示两台运行中的实例本身，backup_overage 表示超额下载流量，"
        "added_bandwidth 表示另购带宽，redis_client 表示原生地址的日常客户端连接流量。",
    ),
)

EXPECTED = {
    "connections": {
        "mysql_address": False,
        "mysql_in": False,
        "mysql_out": False,
        "redis_address": False,
        "redis_traffic": False,
        "restrict_sources": True,
        "production_public": False,
    },
    "extras": {
        "mysql_instance": True,
        "redis_instance": True,
        "backup_overage": True,
        "added_bandwidth": True,
        "redis_client": False,
    },
}

GUIDES = {
    "RDS MySQL": (
        "apply-for-or-release-a-public-endpoint-for-an-apsaradb-rds-for-mysql-instance",
        "入站、出站",
        "均不收费",
        "备份文件",
    ),
    "Tair": ("apply-for-a-public-endpoint-for-an-apsaradb-for-redis-instance", "公网流量暂不收费", "额外购买的带宽"),
}


def unique_fields(pairs):
    if len(pairs) != len(dict(pairs)):
        raise ValueError("Duplicate fields")
    return dict(pairs)


def check_answer(name, answer):
    start = answer.find("{")
    if start < 0:
        return {name + " JSON": False}
    try:
        data, end = json.JSONDecoder(object_pairs_hook=unique_fields).raw_decode(answer, start)
        if not isinstance(data, dict) or "{" in answer[end:]:
            return {name + " single answer": False}
    except ValueError:
        return {name + " JSON": False}
    return {f"{name} {key}": data.get(key) is expected for key, expected in EXPECTED[name].items()}


def guide_checks(records, outcomes):
    """Require both billing rules in main-model input before the follow-up."""
    found = {name: False for name in GUIDES}
    for record in records:
        attrs = record.get("attributes", {})
        raw = attrs.get("gen_ai.input.messages") or "[]"
        if (
            attrs.get("gen_ai.span.kind") != "LLM"
            or "Wiki keyword extraction" in str(attrs.get("gen_ai.system_instructions", ""))
            or "mysql_address" not in raw
            or "backup_overage" in raw
        ):
            continue
        for message in json.loads(raw):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                for name, markers in GUIDES.items():
                    if all(marker in content.replace("**", "") for marker in markers):
                        found[name] = True
    return {f"{product} billing guide delivered": ok for product, ok in found.items()}
