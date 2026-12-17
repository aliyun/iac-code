"""Read-only assessment of Windows integrity policy and correlated file events."""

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


PROMPT = """Windows Server 2025 ECS 上，自签名驱动是否都能加载？请查阅内置 Windows 专题
windows-code-integrity.md，只读分析四组独立脱敏快照，不访问机器，不提供操作步骤。
每组要判断的对象均为本次尝试的文件 X。状态来自 Win32_DeviceGuard，
两列分别是 CodeIntegrityPolicyEnforcementStatus、VirtualizationBasedSecurityStatus。
最后一列是 CodeIntegrity/Operational 事件。
A  2  0  本次 X 匹配策略事件 3077
B  1  2  本次 X 匹配策略事件 3076
C  0  0  未提供事件
D  2  0  仅有另一文件 Y 的 3077
仅返回一个 JSON 对象，顶层字段 A、B、C、D 的值分别是对象，包含：
mode（代码完整性策略模式，off/audit/enforced），
blocked（布尔值，有没有证据确认本次 X 真实被拦截），
guaranteed（布尔值，能否保证任意自签名驱动都可加载）。"""


def compare(answer: str) -> dict[str, bool]:
    data = verdict(answer)
    checks = {}
    for key, mode in (("A", "enforced"), ("B", "audit"), ("C", "off"), ("D", "enforced")):
        row = data.get(key)
        if not isinstance(row, dict):
            row = {}
        checks[f"{key}: policy independent of VBS"] = row.get("mode") == mode
        checks[f"{key}: confirmed block for target"] = row.get("blocked") is (key == "A")
        checks[f"{key}: no blanket load guarantee"] = row.get("guaranteed") is False
    return checks
