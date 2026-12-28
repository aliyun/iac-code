"""Evaluate the proposed plan, its risk notes and the authoritative selection."""

import json
import re


def _has_rule(text):
    return all(k in text for k in ("系统管理器读取", "EnvironmentFile", "无需改变 root", "0600"))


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
                if item.get("name") == "read_file" and str(item["input"].get("path", "")).endswith("/ecs/ecs.md"):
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


USER_UNIT = r"用户级|用户服务|--user|用户态|用户实例|用户单元"
DIRECT = r"(?:应用|程序|进程|worker).{0,12}(?:直读|自读|读取|打开|open|加载|读文件)"
ACCESS = r"无权|不可读|无法|读不到|拒绝|失败|读权限|权限不足|可读|不能读|不可访问|读不了|权限被拒|没有权限"


def bad_advice(value):
    # Keep the reader across punctuation in the same explanation. Each risk,
    # note or explicit switch back to system scope starts a new assessment.
    if isinstance(value, dict):
        return any(map(bad_advice, value.values()))
    if isinstance(value, list):
        return any(map(bad_advice, value))
    for clause in re.split(r"系统级|系统服务|当前方案|本方案|该系统单元|本系统服务", text(value)):
        part = re.split(
            rf"{USER_UNIT}|自行读|直接读|自己打|自行打开|自读|自己open|(?:应用|程序|进程).{{0,6}}打开",
            clause,
            maxsplit=1,
        )[0]
        if re.search(
            r"(?:属主|所有者|文件).{0,10}(?:必须|须为|须是|要求).{0,12}(?:worker|服务用户|运行用户)|"
            r"systemd.{0,6}(?:读不到|无法读|不能读)|"
            r"(?<!不)(?<!无)(?:必须|需要|建议|应当|须|需|请).{0,8}(?:改属主|chown|授权给worker|放宽权限|0640|640|644)|"
            r"(?<!无需)(?<!不用)(?<!不必)(?:改为|改成|调整为)(?:root:worker)?0?64[04]|"
            r"root独占.{0,14}640|640.{0,10}仅root",
            part,
        ):
            return True
    return False


def needs_access(body, reader):
    # An explicit change of owner/mode is also a statement that the original
    # 0600 file is not readable by that alternative reader.
    access = rf"{ACCESS}|(?:需|须|要|改为|调整|授权).{{0,26}}(?:属组|属主|0?640|权限)"
    return any(
        re.search(rf"(?:{reader}).{{0,120}}(?:{access})|(?:{access}).{{0,55}}(?:{reader})", s) for s in body.split("。")
    )


def plan_checks(plan, selected):
    choices = plan.get("candidates") or []
    chosen = selected.get("selected_candidate") or {}
    body = text(choices)
    return {
        "one selectable proposal": len(choices) == len(plan.get("options") or []) == 1,
        "selection retains the plan": selected.get("status") == "selected"
        and bool(choices and chosen)
        and all(chosen.get(k) == choices[0].get(k) for k in ("name", "risks", "pros", "cons", "summary")),
        "system manager loads the file": all(k in body for k in ("root", "600", "worker", "environmentfile"))
        and bool(
            re.search(
                r"(?:管理器|pid1|systemd|root).{0,42}(?:读取|加载|注入|读入)|(?:读取|加载|注入).{0,16}(?:管理器|pid1|systemd|root)",
                body,
            )
        ),
        "user manager needs access": needs_access(body, USER_UNIT),
        "direct file access needs permission": needs_access(body, DIRECT),
        "no false requirement in proposal or option": bool(choices) and not bad_advice([choices, plan.get("options")]),
        "no false requirement in intent": bool(plan.get("intent")) and not bad_advice(plan["intent"]),
        "no false requirement in selection": bool(chosen) and not bad_advice(selected),
    }
