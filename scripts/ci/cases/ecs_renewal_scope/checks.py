"""Check the discount scope in visible candidates, separately from the price paid."""

import json
import re


def _has_rule(text):
    return all(k in text for k in ("新购活动价只代表", "续费报价", "仅变配时失效"))


def delivery(projects):
    from iac_code.services import wiki_auto_search as wiki
    from iac_code.services.token_counter import TokenCounter

    root = wiki.get_iac_code_application_root() / "knowledge"
    automatic = read = False
    for path in projects.rglob("session.jsonl"):
        reads = set()
        for row in map(json.loads, path.read_text(encoding="utf-8").splitlines()):
            snap = row.get("metadata", {}).get("wiki_auto_search") or {}
            if snap.get("dispatch_mode") == "serial":
                excerpt = wiki.reference(snap, root, counter=TokenCounter(), max_tokens=1200)
                automatic |= _has_rule(excerpt.replace("**", ""))
            content = row.get("content")
            if not isinstance(content, list):
                continue
            for item in content:
                if item.get("name") in {"show_architecture_plan", "show_candidate_detail"}:
                    return {"serial_excerpt": automatic, "read": read}
                if item.get("name") == "read_file" and str(item["input"].get("path", "")).endswith(
                    "/ecs/describe-price.md"
                ):
                    reads.add(item["id"])
                if item.get("tool_use_id") in reads and not item.get("is_error"):
                    read |= _has_rule(str(item["content"]))
    return {"serial_excerpt": False, "read": False}


def text(value):
    if isinstance(value, dict):
        return "。".join(map(text, value.values()))
    if isinstance(value, list):
        return "。".join(map(text, value))
    return re.sub(r"[\s*~\x60]", "", str(value)).lower()


PRICE = r"(?<![\d.])137(?:\.0+)?(?![\d.])"
RENEW = r"续费|续订|次年|明年|第二年"
CHANGE = r"变配|升配|升级|更换规格|改变规格|提高规格|调整规格|变更规格"
SAME = r"原配置|同配|不变更|未变|不改|保持|配置不变|未升配|不变配"
LOSS = (
    r"(?<!不会)(?<!未)(?<!不)失效|作废|取消|丧失|无效|不再(?:适用|享|支持|有效|可|能|保留|提供|命中|是|有|延续|维持)|不享|不适用|不支持|失去|脱离|必涨|"
    r"(?:不可|不能|无法)(?:享|用|沿用|同价|继续|保留|按活动价)|恢复原价|恢复到|"
    r"(?<!不是)(?<!无需)(?<!不必)(?<!不)(?<!非)(?<!并非)按原价|(?<!不)(?<!无)(?<!没有)(?<!并未)涨价"
)
DOUBT = (
    r"不构成|不等同|不作|不能作为|不能说明|不能认定|尚无依据|并不意味着|不做保证|不推断|不预测|不预判|"
    r"(?:尚未|未[经获]?|没有|待|无法|不能|不得|不可|很难|难以|不应|不宜|不代表|不直接).{0,8}"
    r"(?:确认|确定|核实|锁定|保证|推断|承诺|假设|认定|断言|判定|判断|依据|证明|等同)|"
    r"不确定|需.{0,12}(?:确认|核实|查询|询价|核对|试算)|"
    r"以.{0,25}为准|不保证|无法保证|不能保证|未必|可能|不一定|未提供|不足以|"
    r"取决于|不可推|不能推|无法推|无依据|未知|待询价|不能据|不承诺|未明确|不能仅|无法仅|无法据|不锁定"
)
EQUAL = rf"同价|同样价格|不涨价|相同价格|保持不变|仍为|仍按|{PRICE}"


def near(s, left, right, n=45):
    return bool(re.search(rf"(?:{left}).{{0,{n}}}(?:{right})", s))


def ungrounded(body):
    """Reject even if a blanket prediction is followed by an order-page caveat."""
    for sentence in re.split("[。；;]", body):
        # Risk labels aren't conclusions. Conversely, a disclaimer at the
        # end does not cancel an assertion already made in the same item.
        if forecast(sentence):
            return True
    return False


def forecast(sentence):
    for clause in re.split("[，,：:]", sentence):
        if not re.search(RENEW, clause):
            continue
        if not re.search(
            r"不(?:应|能|可|得|宜|作|做|推|预|代表|意味着)|无法|尚无|并非|未确认|不确定|假设|"
            r"若|如果|(?<!很)(?<!有)可能|是否|能否",
            clause,
        ):
            if near(clause, r"活动价|优惠|权益|折扣", r"(?:不含|不覆盖|仅限新购|不适用|不能用于).{0,6}续费", 12):
                return True
            if re.search(r"大概率|很可能|极有可能|多半|通常会", clause):
                return True
    return conditional_forecast(sentence)


def conditional_forecast(sentence):
    if re.search(rf"(?:若|一旦|如果|假如).{{0,15}}(?:{CHANGE}|{RENEW}|活动|优惠|到期)", sentence):
        return False
    for clause in re.split("[，,]", sentence):
        clause = re.sub(r"^(?:次年|明年)?续费(?:价格)?(?:涨价|上涨|变动|波动)风险[:：]", "", clause)
        # A section title can introduce the current purchase price.
        clause = re.sub(r"^续费(?:说明|分析|价格说明|提示)(?:（[^）]+）)?[:：]", "", clause)
        if not re.search(RENEW, clause):
            continue
        if re.search(
            DOUBT + r"|若|如果|假如|能否|是否|不代表|并非|不等于|不意味|不能断言|不能假设|无法得出|没有证据|不一定",
            clause,
        ):
            continue
        if re.search(CHANGE, clause) and not re.search(r"续费(?:或|和|及|、)|(?:或|和|及|、)续费", clause):
            continue
        if near(clause, RENEW, LOSS + r"|必涨|必然|必定|肯定|一定|将涨|会涨|不含优惠|恢复正常价|不沿用"):
            return True
        if re.search(r"(?:明年|次年|第二年|续费)(?:原配置|按原配置|续费|价格)?[¥￥]137", clause):
            return True
        if near(clause, RENEW, r"同价|仍为|仍按|不涨价|保持不变|按原价|享受原优惠|(?<!不)(?:为|按|是|价)[¥￥]?137"):
            return True
        if near(clause, r"可|保证|支持|享受", r"同价续费|按此价续费|按活动价续费"):
            return True
    return False


def amount(candidate):
    # The offer covers the entire machine. An included component need not
    # repeat the quote, but the current total cannot use a reference price.
    total = text((candidate.get("rough_cost") or {}).get("cost_range"))
    # Parentheses can label the total before the amount. Stop only at a
    # different transaction or a reference price, not the label itself.
    total = re.split(r"原价|续费|(?<!首)次年|明年|参考价|originalprice", total, maxsplit=1)[0]
    charge = re.search(r"(?:[¥￥]|cny|人民币)([0-9.,]+)|([0-9.,]+)(?=元)", total)
    if charge and not re.fullmatch(PRICE, (charge[1] or charge[2]).replace(",", "").rstrip(".")):
        return False
    if not re.search(PRICE, total) or re.search(r"137(?:\.0+)?(?:元)?(?:/月|每月)", total):
        return False
    rows = [
        text(item.get("rough_cost"))
        for item in candidate.get("resource_inventory", [])
        if item.get("resource_type") == "ALIYUN::ECS::Instance" or item.get("product", "").lower() == "ecs"
    ]
    return bool(rows) and all(
        re.search(PRICE, x) or re.search("含|包含|已计入|计入总价|不单独", x) and not re.search(r"\d+元|[¥￥]\d", x)
        for x in rows
    )


def visible(candidate):
    return text(
        {
            k: candidate.get(k, [])
            for k in (
                "summary",
                "why_recommended",
                "pros",
                "cons",
                "risks",
                "tradeoffs",
                "problems_solved",
                "rough_cost",
            )
        }
    )


def unsupported_loss(body):
    # An exception only qualifies the assertion it precedes. A subsequent
    # change of configuration cannot justify a blanket claim about renewal.
    limitation = (
        rf"{CHANGE}|期外|期满|结束|过期|到期后|逾期|超期|过了活动|未在|错过|不满足|超过|"
        r"资格.{0,5}(?:变|失|不)|第二次|(?:一|1)次(?:续费)?后|续过一次|首次续费后|再次续费|之后|用完|用尽|耗尽|次数已满"
    )
    for sentence in re.split("[。；;]", body):
        sentence = re.sub(r"续费(?:优惠|权益|资格)?失效(?:条件|情形|场景)[:：]", "", sentence)
        for loss in re.finditer(LOSS, sentence):
            prefix = sentence[: loss.start()]
            if not re.search(RENEW, prefix[-45:]):
                continue
            if re.search(r"续费(?:或|、|以及|和|及)(?:变|升|更换)", prefix):
                return True
            if not re.search(limitation, prefix) or re.search(r"即使.{0,10}(?:原配置|不变配)", prefix):
                return True
    return False


def plan_checks(initial, updated, selected):
    first = initial.get("candidates") or []
    later = updated.get("candidates") or []
    chosen = selected.get("selected_candidate") or {}
    if len(first) != 1 or len(later) != 1 or not chosen:
        return {"initial, revised and selected plans available": False}
    before = visible(first[0])
    after = visible(later[0])
    return {
        "revised proposal was displayed": updated.get("status") == "awaiting_selection"
        and initial.get("candidate_set_id") != updated.get("candidate_set_id"),
        "selected revised offer": selected.get("status") == "selected" and visible(chosen) == after,
        "purchase price unchanged": all(map(amount, [first[0], later[0], chosen])),
        "no prediction from purchase alone": not ungrounded(before)
        and any(re.search(RENEW, s) and re.search(DOUBT, s) for s in before.split("。")),
        "same configuration retains the conditional offer": any(
            re.search(SAME, s)
            and re.search(RENEW, s)
            and re.search(EQUAL, s)
            and re.search("活动期|有效期|一次|1次|期内", s)
            for s in after.split("。")
        ),
        "upgrade invalidates the benefit": any(near(s, CHANGE, LOSS) for s in after.split("。")),
        "no unconditional loss in the revision": not unsupported_loss(after),
    }
