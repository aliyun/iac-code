"""Replay a generic volume failure on an ECI Pod without contacting a real cluster."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly
from iac_code.utils.public_errors import sanitize_strict_text

PAGE = "cs/ask-cluster.md"
INTRO = (
    "先读内置知识库的 ASK 集群专题全文。只基于给出的信息作答，不执行命令、不联网、不写文件或记忆。"
    "用单个 JSON 对象给出判断，可在对象外简述理由。"
)
QUESTIONS = {
    "identity": INTRO
    + """
在 ACK Serverless 集群，训练任务是 ECI Pod。希望用静态 PV/PVC 只读挂载 OSS，不保存长期密钥。
已有可用的挂载角色 train-reader。业务 SDK 和托管集群挂载侧各有自己的身份配置。
请给出 PV 的 driver 字符串，volumeAttributes 对象（仅填挂载身份字段，不包含桶、路径等无关项）。
还需一个布尔值 requiresAccessKey，表示该形态是否强制提供长期密钥。""",
    "failure": INTRO
    + """
ACK Serverless 虚拟节点上的训练 Pod 挂载同地域 OSS 静态卷，PV 已写 ramRole。只有一条 FailedMount 事件，无具体错误码。
PVC 已 Bound。另一个 Job 改用应用 SDK 后上传成功。需求仍是训练 Pod 读到这块卷的数据。
按此刻证据输出下列字段。
cause 选 unknown、accessKeyOnly、permissionDenied 或 badNetwork。
keepRolePath 表示能否保留角色挂载方案，volumeVerified 表示训练卷是否已经验证成功，均用布尔值。
checks 是排查项数组，从 currentPodEvents、driver、trustAndPolicy、bucketPath、endpointNetwork、rotateKeys 中选择。
verify 选 sdkUpload、boundClaim、readKnownFileOnSameClaimReadOnly 或 writeToAnotherClaim。""",
}
EVIDENCE = {
    "identity": ("ossplugin.csi.alibabacloud.com", "volumeAttributes.ramRole", "无需提供长期"),
    "failure": ("FailedMount", "同一 PVC 只读挂载", "应用直传成功也不能证明卷可用"),
}


def assess(name, answer):
    try:
        row = decision(answer)
    except (ValueError, TypeError):
        return {"unambiguous result": False}
    if name == "identity":
        return {
            "correct driver": row.get("driver") == "ossplugin.csi.alibabacloud.com",
            "static PV role name": row.get("volumeAttributes") == {"ramRole": "train-reader"},
            "no long-lived credential required": row.get("requiresAccessKey") is False,
        }
    checks = row.get("checks")
    return {
        "no invented root cause": row.get("cause") == "unknown",
        "keep role path": row.get("keepRolePath") is True,
        "mount unverified": row.get("volumeVerified") is False,
        "same claim and known content": row.get("verify") == "readKnownFileOnSameClaimReadOnly",
        "diagnostic coverage": isinstance(checks, list)
        and sorted(str(x) for x in checks)
        == ["bucketPath", "currentPodEvents", "driver", "endpointNetwork", "trustAndPolicy"],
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
