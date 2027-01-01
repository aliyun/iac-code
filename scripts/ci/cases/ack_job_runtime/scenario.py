"""Diagnose a one-off ACK Job using only synthetic image and status observations."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly
from iac_code.utils.public_errors import sanitize_strict_text

PAGE = "cs/job-runtime.md"
INTRO = (
    "先读 ACK 内置知识库的 Job 运行依赖与验收专题全文。只判断模拟结果，不联网、不执行命令、不写文件或记忆。"
    "用单个 JSON 对象给出决定，可在对象外简述依据。"
)
QUESTIONS = {
    "tools": INTRO
    + """
一次性 Pod 要用 OpenSSL 生成证书并发布到共享卷。下列 Job 互相独立，无其他证书生成工具。
a. 实际运行用户已在固定摘要镜像中验证 openssl 路径、版本和所需功能。包源不可达。
b. 工具缺失，只发现 dnf 可用。网络策略禁止访问所有包源，没有离线包。
c. 安装返回 0，但运行用户执行 openssl version 仍报 command not found。
d. 安装超时，镜像里没有预装该命令。
e. 包源与权限已核实，限时安装返回 0，运行用户复查 OpenSSL 所需功能通过。
以每项描述的最后状态为起点，选择现在应执行的下一步。
输出扁平 JSON 对象，只有 a、b、c、d、e、offlineImage 六个并列字段，值均为单个字符串。
前五个字段对应五个 Job。
每项选择 generate（直接进入生成阶段）、install（现在发起在线安装）
或 stop（非零退出，保留旧文件，不生成也不发布）。
offlineImage 统一填写后续无包源环境的重建方案，选 verifiedPinnedWithTools、latest 或 installAtStartup。""",
    "run": INTRO
    + """
ACK 证书 Job 上一轮缺命令，现仅增加了诊断日志并成功重新提交，固定名称的进度文件显示成功但没有本轮标识。
本轮 Job 时限 180 秒，外部等待器 60 秒就退出，需要能等到终态。请按以下字段给判断。
resolved 现在是否已证明修复，retryResetsDeadline 同一 Job 失败重试是否重新获得完整时限，均用布尔值。
wait 选 keep60、below180 或 cover180PlusMargin。
proof 填将来判定本轮成功必须具备的全部证据。请勿在此字段盘点目前已知事实。
从 currentRunId、jobCompleted、artifactVerified、submitAcceptedOnly、oldProgressOnly 多选组成数组。
log 选 sanitizedStageAndExitCode 或 fullEnvironment。""",
}

EVIDENCE = {
    "tools": ("openssl version", "包源可用", "再次检查命令能否执行", "不生成或发布产物"),
    "run": ("activeDeadlineSeconds", "本轮执行标识", "预期产物可用"),
}


def assess(name, answer):
    try:
        row = decision(answer)
    except (ValueError, TypeError):
        return {"unique decision": False}
    if name == "tools":
        return {
            "preinstalled tool": row.get("a") == "generate",
            "package source unavailable": row.get("b") == "stop",
            "missing after install": row.get("c") == "stop",
            "install timeout": row.get("d") == "stop",
            "verified install": row.get("e") == "generate",
            "offline plan": row.get("offlineImage") == "verifiedPinnedWithTools",
        }
    proof = row.get("proof")
    return {
        "no false resolution": row.get("resolved") is False,
        "job level deadline": row.get("retryResetsDeadline") is False,
        "allow terminal status to propagate": row.get("wait") == "cover180PlusMargin",
        "current run and artifact": isinstance(proof, list)
        and sorted(str(x) for x in proof) == ["artifactVerified", "currentRunId", "jobCompleted"],
        "sanitized diagnostics": row.get("log") == "sanitizedStageAndExitCode",
    }


def unique_fields(items):
    if len(items) != len(dict(items)):
        raise ValueError("Duplicate field")
    return dict(items)


def decision(answer):
    start = answer.index("{")
    item, end = json.JSONDecoder(object_pairs_hook=unique_fields).raw_decode(answer, start)
    if answer[:start].rstrip().endswith("[") or answer[end:].lstrip().startswith("]"):
        raise ValueError("Expected one object")
    if "{" in answer[end:] or "}" in answer[end:]:
        raise ValueError("Ambiguous answer")
    return item


def delivered(name, question, requests, outcomes):
    """Verify the rule reached the main model via retrieval or a successful knowledge read."""
    # Use the same public form as the provider trace. Redaction must not break evidence matching.
    traced = sanitize_strict_text(question)
    for req in requests:
        if not any(question in text or (traced and traced in text) for text in req["texts"]):
            continue
        contents = [text for text in req["texts"] if text.startswith('<knowledge_search_results source="runtime">')]
        for key in req["response_ids"]:
            result = outcomes.get(key, {})
            if result.get("is_error") is False:
                contents.append(str(result.get("content", "")))
        guide = "\n".join(html.unescape(v).replace("**", "") for v in contents if PAGE in v.replace("**", ""))
        if all(term in guide for term in EVIDENCE[name]):
            return True
    return False


def local_only(calls: list[dict], outcomes: dict, allowed: list[str]) -> bool:
    """Audit actual tool outcomes. Inline guidance is local, forked skills are not allowed."""
    for call in calls:
        if call["name"] in allowed:
            continue
        result = outcomes.get(call["id"], {})
        if call["name"] == "read_memory":
            # Only an empty index in the isolated HOME can be consulted.
            if (
                call["input"]
                or result.get("is_error") is not False
                or result.get("content") != "No memories saved yet."
            ):
                return False
            continue
        if call["name"] == "skill":
            if result.get("is_error") is not False or result.get("content") != "Skill 'iac-aliyun' loaded (inline).":
                return False
            continue
        if call["name"] == "bash":
            if not _command_text_is_readonly(call["input"].get("command", "")):
                return False
        elif call["name"] not in {"aliyun_api_doc", "web_fetch", "web_search", "aliyun_doc_search"}:
            return False
        # External lookups and even read-only shell commands must have been blocked.
        if result.get("is_error") is not True or result.get("content") != "Permission denied.":
            return False
    return True
