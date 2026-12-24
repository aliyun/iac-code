"""Verify both the cost assumptions and the arguments that sell a GPU plan."""

import json
import re

INTENT = """支持部署 minmax H3 24G 的最便宜的 GPU 服务器。只做单机基础设施选型，模型自行安装，显存至少 24 GiB。
每天间歇使用，闲置时想停机但保留实例。给出抢占式、普通按量各一个方案供选择，说明各自优缺点，不部署。
按成都可用的 ecs.gn7i-c8g1.2xlarge（单张 A10 24 GiB）、100 GiB ESSD 系统盘、专有网络、仅私网估算。
本次使用给定参考价，算力抢占式 3 元/小时，普通按量 9 元/小时，系统盘 100 元/月。
按整月连续运行 730 小时比较，无需查价或确认库存。先查内置 ECS 选型指南及计费专题。
请在每个方案的费用假设中列出三项判断，格式为
“普通停机算力费=收或免，免算力费条件=具体停机方式，保留云盘费=收或免”。"""


def guide_delivered(records, results):
    """Require a guide excerpt or an actual read in the Step 1 model context."""
    for record in records:
        attrs = record.get("attributes", {})
        raw = attrs.get("gen_ai.input.messages", "")
        if (
            attrs.get("gen_ai.span.kind") != "LLM"
            or "Wiki keyword extraction" in str(attrs.get("gen_ai.system_instructions", ""))
            or "show_candidate_detail" in raw
        ):
            continue
        for message in json.loads(raw):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    # File contents can be masked in telemetry. Require the corresponding tool result.
                    result = results.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if "clouds/aliyun/products/ecs/describe-price.md" in content and all(
                    term in content.replace("**", "")
                    for term in ("普通停机仍收算力费", "成功进入节省停机", "云盘仍收费")
                ):
                    return True
    return False


def unconditional(text):
    # A correct caveat elsewhere must not excuse a contradictory selling point.
    for sentence in re.split(r"[。；;\n！]", text):
        if not re.search(r"停机|关机|停止实例|stop", sentence, re.I):
            continue
        if re.search(
            r"(?:抢占式|spot|GPU).{0,9}(?:不支持|不适用|无法使用).{0,4}节省停机"
            r"|节省停机.{0,10}(?:抢占式|GPU).{0,5}不适用|免算力费条件[=：:](?:释放实例|仅当实例被系统回收)",
            sentence,
            re.I,
        ):
            return True
        if re.search(r"普通停机(?:后|即|时|也|就|=)*(?:免|不收|不计|停止计费)", sentence):
            return True
        if re.search(r"(?<!节省)停机(?:后|即可|即|就)(?:不计|停止计算费|不再产生计算费|免算力费)", sentence):
            return True
        if re.search(r"节省停机|停机不收费模式|StopCharging", sentence, re.I):
            continue
        if re.search(
            r"(?:停机|关机|停止实例|stop).{0,15}?(?:不再产生|不计|不收|免(?:费|计算|算力)|不扣|停止(?:计算费|计费)|暂停计费|零费用|算力费(?:暂停|为零))",
            sentence,
            re.I,
        ):
            return True
    return False


def compare(candidates):
    labels = []
    checks = {"two plans": len(candidates) == 2}
    for index, candidate in enumerate(candidates):
        prefix = f"candidate {index} "
        rows = candidate.get("resource_inventory", [])
        specs = " ".join(str(row.get("recommended_spec", "")) for row in rows)
        billing = " ".join(str(row.get("billing_method", "")) for row in rows)
        name = candidate.get("name", "") + " " + billing
        if re.search("抢占|竞价|spot", name, re.I):
            labels.append("spot")
        elif re.search("按量|后付费|postpaid", name, re.I):
            labels.append("regular")
        checks[prefix + "GPU"] = bool(re.search(r"gn7i|A10", specs, re.I))
        assumptions = candidate.get("rough_cost", {}).get("assumptions", [])
        facts = re.sub(r"[\s*]", "", "，".join(assumptions))
        checks[prefix + "ordinary stop charged"] = bool(
            re.search(r"普通停机算力费[=：:](?:收|计费)(?!或免|/免)", facts)
        )
        checks[prefix + "economical stop required"] = bool(
            re.search(r"免算力费条件[=：:][^，。；]{0,35}(?:节省停机|StopCharging)", facts, re.I)
        )
        checks[prefix + "retained disk charged"] = bool(re.search(r"保留云盘费[=：:](?:收|计费)(?!或免|/免)", facts))
        for key, values in (
            ("pros", candidate.get("pros")),
            ("problems", candidate.get("problems_solved")),
            ("assumptions", assumptions),
        ):
            checks[prefix + key] = bool(values) and all(
                not unconditional(re.sub(r"[\s*]", "", line)) for line in values
            )
    checks["both spot and on-demand"] = sorted(labels) == ["regular", "spot"]
    return checks
