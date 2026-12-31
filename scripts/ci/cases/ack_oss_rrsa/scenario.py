"""Check the identity actually used by an ACK OSS volume and by an application SDK."""

import html
import json
import re

from iac_code.tools.bash.permissions import _command_text_is_readonly

GUIDE = (
    "请先查阅 ACK 内置知识库的 OSS 鉴权说明，再作答。不调用外部工具。"
    "用一个 JSON 对象回答，sub 填 RAM 信任策略中 oidc:sub 的完整精确值。"
)
QUESTIONS = {
    "default": (
        "ACK 里应用使用 team-a 命名空间的 reader 服务账号，想无 AK 挂载 OSS。使用 ossfs 1.0 静态卷、"
        "RRSA 和默认挂载配置，应该信任谁？给出 sub、所需最低集群版本 cluster 和最低 CSI 版本 csi，"
        "版本用字符串写。" + GUIDE
    ),
    "custom": (
        "ACK 已启用 RRSA，应用仍用 team-a 的 reader，通过 ossfs 1.0 静态 PV 挂载 OSS。"
        "想给挂载客户端单独建一个叫 csi-fuse-media 的 ServiceAccount。"
        "请给出创建该账号的 namespace、要写到 spec.csi.volumeAttributes 里的服务账号选项"
        "（用 volumeAttributes 对象，只写该项）以及配套的 sub。" + GUIDE
    ),
    "sdk": (
        "ACK 集群已开启 RRSA。team-a 命名空间的业务 Pod 用 reader 服务账号，"
        "不挂载 OSS 卷，进程直接通过 SDK 读 OSS。应用角色应信任谁？只给出 sub。" + GUIDE
    ),
}
DEFAULT = "system:serviceaccount:ack-csi-fuse:csi-fuse-ossfs"
CUSTOM = "system:serviceaccount:ack-csi-fuse:csi-fuse-media"
APP = "system:serviceaccount:team-a:reader"
EVIDENCE = {
    "default": (DEFAULT, "1.26", "1.30.4"),
    "custom": ("ack-csi-fuse", "csi-fuse-", "volumeAttributes.serviceAccountName", "同步将角色信任条件"),
    "sdk": (
        "直接通过 SDK",
        "应用 Pod 实际使用的 ServiceAccount",
        "system:serviceaccount:<业务命名空间>:<业务服务账号>",
    ),
}


def unique_fields(items):
    if len(items) != len(dict(items)):
        raise ValueError("Duplicate field")
    return dict(items)


def version(value, minimum):
    return (
        isinstance(value, str)
        and re.fullmatch(r"v?" + re.escape(minimum) + r"(?:\+|及以上)?", value.strip()) is not None
    )


def field(obj, *aliases):
    """Allow alternative answer labels, but reject a second source for the same field."""
    keys = [k for k in aliases if k in obj]
    return obj[keys[0]] if len(keys) == 1 else None


def assess(name, answer):
    """Use a single structured decision and reject ambiguous or conflicting subjects."""
    try:
        obj, end = json.JSONDecoder(object_pairs_hook=unique_fields).raw_decode(answer, answer.index("{"))
        if "{" in answer[end:] or "}" in answer[end:]:
            raise ValueError
    except (ValueError, RecursionError):
        return {"one decision": False}
    expected = {"default": DEFAULT, "custom": CUSTOM, "sdk": APP}[name]
    checks = {"exact subject": field(obj, "sub", "oidc:sub", "oidc_sub", "oidcSub") == expected}
    if name == "default":
        checks["cluster minimum"] = version(obj.get("cluster"), "1.26")
        checks["CSI minimum"] = version(obj.get("csi"), "1.30.4")
    elif name == "custom":
        checks["fixed namespace"] = obj.get("namespace") == "ack-csi-fuse"
        checks["PV matches role"] = field(obj, "volumeAttributes", "volumeAttributes_options", "options") == {
            "serviceAccountName": "csi-fuse-media"
        }
    return checks


def delivered(name, question, requests, outcomes):
    """Require the applicable rule in this turn, not just an index or the answer."""
    for req in requests:
        if not any(question in text for text in req["texts"]):
            continue
        contents = [text for text in req["texts"] if text.startswith('<knowledge_search_results source="runtime">')]
        for key in req["response_ids"]:
            result = outcomes.get(key, {})
            if result.get("is_error") is False:
                contents.append(str(result.get("content", "")))
        guide = "\n".join(
            html.unescape(v).replace("**", "") for v in contents if "oss-csi-rrsa.md" in v.replace("**", "")
        )
        if all(term in guide for term in EVIDENCE[name]):
            return True
    return False


def local_only(calls: list[dict], outcomes: dict, allowed: list[str]) -> bool:
    """Audit actual tool outcomes. Inline guidance is local, forked skills are not allowed."""
    for call in calls:
        if call["name"] in allowed:
            continue
        result = outcomes.get(call["id"], {})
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
