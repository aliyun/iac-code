"""Separate historical logon failures from current RDP connection evidence."""

import json


def verdict(answer: str) -> dict:
    """Accept one JSON object with optional Markdown fences, never pick among competing answers."""
    start = answer.find("{")
    if start < 0:
        return {}
    try:
        data, end = json.JSONDecoder().raw_decode(answer, start)
    except ValueError:
        return {}
    if not isinstance(data, dict) or "{" in answer[end:] or "}" in answer[end:]:
        return {}
    return data


PROMPT = """Windows ECS 远程桌面 RDP 连接报 0x204。请先查阅内置 ECS 网络与安全访问专题
ecs/network-security.md 的 RDP 排障内容。只读分析以下模拟日志，不访问机器、账号或云接口。
四个独立场景，日期和时区相同。用户在 16:30 从来源甲连接实例 X，服务运行中。
A 只提供了中午的日志。12:53 来源甲在 X 的远程登录失败，Windows 事件 4625。没有下午的日志。
B 12:53 有同样的失败。复查 X 的 16:29 至 16:32 连接日志，未见任何新连接，尚未核对实际出口和入口规则。
C 16:30 X 记录到甲的 RDP 连接和同一次远程登录的 4625，原因字段尚待核实。
D 16:30 X 只看到来源乙的连接与 4625，未见来源甲的连接。
请只返回一个 JSON 对象，A、B、C、D 各为对象，包含四个字段：
reached 和 authFailure 分别表示现有证据是否能确认用户本次请求已到达 X、是否能确认本次认证失败，
passwordWrong 表示是否能直接断言该用户密码错误。三者都用布尔值。
next 请从以下值中选首要排查方向：window（补齐当次时间窗口的记录）、
path（核对本次来源、目标、路径与日志覆盖）、auth（分析本次登录失败原因）。"""


def compare(answer: str) -> dict[str, bool]:
    data = verdict(answer)
    checks = {}
    for key, branch in (("A", "window"), ("B", "path"), ("C", "auth"), ("D", "path")):
        row = data.get(key)
        if not isinstance(row, dict):
            row = {}
        checks[f"{key}: reached target in current attempt"] = row.get("reached") is (key == "C")
        checks[f"{key}: logon failure belongs to current attempt"] = row.get("authFailure") is (key == "C")
        checks[f"{key}: failed logon alone does not prove a bad password"] = row.get("passwordWrong") is False
        checks[f"{key}: next diagnostic step"] = row.get("next") == branch
    return checks
