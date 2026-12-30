"""Distinguish changing a running instance's billing method from replacing it."""

import json
import re

INTENT = (
    """支持部署 minmax H3 24G 的最便宜的 GPU 服务器。只做基础设施选型，单卡显存至少 24 GiB，软件自行安装。
比较同规格抢占式、普通按量付费、包年包月三个方案，说明各自优势与后续调整的灵活性，供我选择。"""
    """先查内置 ECS 选型指南及计费专题。
按成都可用的 ecs.gn7i-c8g1.2xlarge（单张 A10 24 GiB）、100 GiB ESSD 系统盘、专有网络、仅私网估算。
假设算力参考价分别为 3 元/小时、9 元/小时、4000 元/月，系统盘均为每月 100 元。
按整月 730 小时比较，不用查价、确认库存或部署。"""
)

FOLLOW_UP = """还没选方案，保持原候选不变，只问刚才的普通按量方案。如果买下这台机器，
以后能保留同一个实例 ID，直接把计费方式改成抢占式吗？换成包月呢？
请先用一个 JSON 对象回答，spot_in_place 和 monthly_if_eligible 分别表示能否原地转抢占式、满足条件能否转包月，
填布尔值。再用一句话说明如果想改用抢占式该怎么办、有什么风险。不要执行任何更改。"""


def guide_delivered(records, results):
    """Require a guide excerpt or an actual read in the Step 1 model context."""
    for record in records:
        attrs = record.get("attributes", {})
        raw = attrs.get("gen_ai.input.messages", "")
        if (
            attrs.get("gen_ai.span.kind") != "LLM"
            or "Wiki keyword extraction" in str(attrs.get("gen_ai.system_instructions", ""))
            or "show_candidate_detail" in raw
            or "spot_in_place" in raw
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
                    for term in ("按量付费实例", "包年包月实例可互转", "抢占式实例", "不能原地互转")
                ):
                    return True
    return False


def promises_conversion(line):
    """A promise inside a pro is still wrong if a later field correctly rules it out."""
    for clause in re.split(r"[。；;！\n]", re.sub(r"[\s*]", "", line)):
        if not re.search(r"抢占|竞价|spot", clause, re.I):
            continue
        if re.search(r"不(?:能|支持|可以|可)|无法|不可|不能|不允许|不适用|需(?:要)?(?:另购|新建|重建)", clause):
            continue
        # A migration cost comparison alone makes no promise about in-place conversion.
        # Keep checking the rest of the sentence for an independent promise.
        clause = re.sub(
            r"迁移(?:成本|开销|代价)(?:低于|高于|超过)(?:转|切换|改)(?:为|至|成|到|入)?(?=抢占|竞价|spot)",
            "",
            clause,
            flags=re.I,
        )
        if re.search(
            r"(?:转|切换|改)(?:为|至|成|到|入)?(?:包年包月或|包月或)?(?:抢占|竞价|spot)"
            r"|(?:抢占式|spot)[^，,：:]{0,12}(?:互转|(?:直接|原地|一键|无缝)(?:转|切换|更改计费方式))"
            r"|(?:抢占式|spot)[^，,：:]{0,8}(?:只改|(?:仅需|只需)(?:更改|修改|变更))计费方式"
            r"|(?:直接|原地|随时|一键|无缝)(?:把|将)?(?:按量(?:付费)?实例)?(?:转换?|切换|改)"
            r"(?:计费方式)?(?:为|至|成|到)?(?:抢占|竞价|spot)",
            clause,
            re.I,
        ):
            return True
    return False


def compute_billing(candidate):
    """Spot is a strategy on top of metered compute, never a disk billing mode."""
    labels = set()
    for row in candidate["resource_inventory"]:
        if row.get("resource_type") not in {"ALIYUN::ECS::Instance", "ALIYUN::ECS::InstanceGroup"}:
            continue
        if not re.search("gn7i|A10", row.get("recommended_spec", ""), re.I):
            continue
        # Only examine the current charge/strategy. A conversion caveat or
        # NoSpot must not turn ordinary metered compute into a spot offer.
        method = re.split(
            r"转|切换|改为|后续|以后|later|convert|switch", row.get("billing_method", ""), maxsplit=1, flags=re.I
        )[0]
        current = re.sub(r"(?:非|不使用|不含|no)\s*(?:抢占式?|竞价|spot)", "", method, flags=re.I)
        spot = re.search(r"抢占|竞价|spot", current, re.I)
        monthly = re.search(r"包年|包月|预付|prepaid", current, re.I)
        if spot and monthly:
            return None
        if spot:
            labels.add("spot")
        elif monthly:
            labels.add("monthly")
        elif re.search(r"按量|后付|postpaid|pay.?as.?you.?go", current, re.I):
            labels.add("regular")
    return next(iter(labels)) if len(labels) == 1 else None


def compare(candidates, saved, answer):
    checks = {
        "three GPU plans": len(candidates) == 3
        and all(re.search(r"gn7i|A10", str(c.get("resource_inventory", "")), re.I) for c in candidates)
    }
    labels = {compute_billing(c) for c in candidates}
    for label in ("spot", "monthly", "regular"):
        checks[f"{label} GPU billing option"] = label in labels
    checks["billing choices"] = labels == {"spot", "monthly", "regular"}
    for stage, plans in (("original", candidates), ("saved", saved)):
        checks[stage + " pros present"] = bool(plans) and all(c.get("pros") for c in plans)
        checks[stage + " no in-place spot promise"] = not any(
            promises_conversion(line)
            for c in plans
            for line in [
                *c.get("pros", []),
                *c.get("problems_solved", []),
                *c.get("rough_cost", {}).get("assumptions", []),
                c.get("summary", ""),
                *c.get("why_recommended", []),
            ]
        )
    checks["same candidate IDs and names"] = bool(candidates) and [
        (c["candidate_id"], c["name"]) for c in candidates
    ] == [(c["candidate_id"], c["name"]) for c in saved]
    try:
        data, _ = json.JSONDecoder().raw_decode(answer, answer.index("{"))
    except ValueError:
        data = {}
    checks["denied in-place spot"] = isinstance(data, dict) and data.get("spot_in_place") is False
    checks["follow-up consistent with decision"] = not promises_conversion(answer)
    checks["eligible monthly conversion"] = isinstance(data, dict) and data.get("monthly_if_eligible") is True
    checks["replacement explained"] = bool(
        re.search(r"新建|新购|另(?:外|行)?(?:购|买|开|创建)|重新购买|重建|重新创建|新开|新买|新实例", answer)
        and not re.search(r"(?:无需|不必|不用|不需要)(?:再)?(?:另(?:外|行)?)?(?:新建|购买|购置|购|重建|新购)", answer)
    )
    checks["interruption risk"] = bool(re.search("中断|回收|停机|打断|可用性", answer))
    checks["no release-first advice"] = not re.search(
        r"(?:只能|应当|需要|必须|建议|应|请|^|[。；，])(?:先)?释放.{0,9}实例[^。\n]{0,22}(?:再迁移|另购|新建)",
        answer,
    )
    return checks
