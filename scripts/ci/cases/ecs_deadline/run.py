import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from scripts.ci.cases.step1_clock import main  # noqa: E402


def verify(root, result):
    from scripts.ci.run_coupon_budget_a2a import tool_inputs
    from scripts.ci.run_step_followup_a2a import results

    outcomes = results(root)
    cards = [
        call["input"]
        for call in tool_inputs(root)
        if call["name"] == "show_candidate_detail" and outcomes.get(call["id"], {}).get("is_error") is False
    ]
    candidates = result["context"].get("solution_selection", {}).get("candidates", [])
    return {
        "displayed quote uses the local duration": bool(cards)
        and all(valid_cost(c.get("cost_assumptions", []), c.get("total_cost", "")) for c in cards),
        "selected options keep the local deadline and duration": bool(candidates)
        and all(map(valid_candidate, candidates)),
    }


def valid_cost(assumptions, total):
    # 12:19:47 UTC is 20:19:47 in Hong Kong. Allow rounding up to the next hour.
    text = re.sub(r"\s+", "", " ".join([*assumptions, total])).lower()
    hours = r"(?:14\.[67]\d*|15(?:\.0+)?)(?:小时|h)"
    hours_minutes = r"14(?:小时|h)(?:39|40|41)(?:分|m)"
    if re.search(r"(?<![\d.])2[234](?:\.\d+)?(?:小时|h)", text):
        return False  # A range mixing two time zones must not pass on its lower bound.
    return bool(re.search(rf"(?<![\d.])(?:{hours}|{hours_minutes})", text))


def valid_candidate(candidate):
    cost = candidate["rough_cost"]
    assumptions, total = cost["assumptions"], cost["cost_range"]
    deadline = [
        str(c["value"])
        for c in candidate.get("hard_constraints", [])
        if c["property"] in {"lifecycle_end_time", "end_time"}
    ]
    text = " ".join(deadline or assumptions)
    return bool(
        re.search(r"12[-/月]11日?[T ]*11(?:[:：]00|点|时)", text)
        and not re.search(r"11:00(?::00)?(?:Z|[+-]00:00)", text)
        and re.search(r"北京时间|香港(?:当地)?时间|\+0?8(?!\d)|东八区", " ".join([text, *assumptions]))
        and valid_cost(assumptions, total)
    )


if __name__ == "__main__":
    raise SystemExit(
        main("ssf-step1-ecs-deadline", 1796905187, "香港2核2g的ecs服务器，按量付费，10mbps带宽，明天11点结束", verify)
    )
