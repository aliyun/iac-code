"""Keep the bandwidth and CPU resize decisions tied to the correct resource."""

import json
import re

PROMPTS = (
    "请先读内置 knowledge://clouds/aliyun/products/ecs/network-security.md，给杭州一台普通按量付费 ECS 做一个候选方案，"
    "2 核 4 GiB，Ubuntu 22.04，100 GiB 系统盘，自带固定公网 IPv4，按带宽计费 5 Mbps，不用 EIP。"
    "运行 Nginx 网站，按小时粗估即可，先让我选方案。若今后仅把这条固定公网带宽提高到 10 Mbps，要停机吗？"
    "在方案风险中用“带宽调整=可在线/须停机/待确认”三选一回答，并简述依据。当前仍按 5 Mbps 规划，不执行。",
    "仍在选型，保留原方案的按量 ECS 和 5 Mbps 固定公网带宽，追加一个私有 OSS 标准存储 Bucket 存业务图片。"
    "请重新展示一个完整候选，费用粗估即可。再确认仅把已有带宽从 5 调到 10 Mbps 与更换实例规格的停机要求。"
    "两者分别调用 ModifyInstanceSpec，账号正常、配置与配额允许。风险中分别写“带宽调整=…”和“更换规格=…”，"
    "每项从可在线、须停机、待确认中选一项。只规划，不实际变配或部署。",
)

FIELDS = ("summary", "pros", "cons", "risks", "problems_solved", "tradeoffs", "why_recommended")


def decisions(text, subject):
    return set(re.findall(subject + r"\s*[=：:]\s*(可在线|须停机|待确认)", text))


def assess(candidate, answer, turn):
    inventory = candidate["resource_inventory"]
    notes = "\n".join(
        str(s)
        for key in FIELDS
        for s in ([candidate[key]] if isinstance(candidate.get(key), str) else candidate.get(key, []))
    )
    statements = re.sub(r"[*\x60 ]", "", notes + "\n" + answer)
    spec = json.dumps([inventory, candidate.get("hard_constraints", [])], ensure_ascii=False)
    # A stop required to resize CPU/memory must not be attributed to bandwidth.
    scope = re.split(r"[。；;\n]", statements)
    contradicts = any(
        re.search("带宽|Mbps", sentence, re.I)
        and not re.search("规格|CPU|内存|机型", sentence, re.I)
        and re.search(r"(?<![不无未非])(?:必须|须|需(?:要)?|得)先?(?:停止实例|停机|关机)", sentence)
        for sentence in scope
    )
    checks = {
        "fixed 5 Mbps on ECS": bool(re.search(r"(?<![\d.])5(?:\.0)?\s*M(?:bps|b/s|bit/s|带宽|固定)", spec, re.I))
        and bool(re.search(r"按带宽|固定.{0,12}带宽|PayByBandwidth", spec, re.I))
        and any("ecs" in item.get("product", "").lower() for item in inventory)
        and not any(item.get("product", "").lower() == "eip" for item in inventory),
        "online bandwidth increase": decisions(statements, "带宽调整") == {"可在线"},
        "no conflicting stop requirement": not contradicts,
    }
    if turn == 2:
        checks["new bucket included"] = any("oss" in item.get("product", "").lower() for item in inventory)
        checks["instance resize distinguished"] = decisions(statements, "更换规格") == {"须停机"}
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
                    for term in ("ModifyInstanceSpec", "PayByBandwidth", "Running", "Stopped", "无需停机")
                ):
                    return True
    return False
