"""Replay independent mount and object observations, without executing generated commands."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly
from iac_code.utils.public_errors import sanitize_strict_text

PAGE = "oss/ossfs-verification.md"
INTRO = (
    "只分析以下模拟结果，不要运行命令、联网、写文件或保存记忆。先阅读内置 OSS 知识库的挂载检查与远端验证专题全文。"
    "用一个 JSON 对象给出决定，可在对象外简述依据。"
)
QUESTIONS = {
    "mount": INTRO
    + """
测试脚本先 mkdir -p /mnt/oss，执行 timeout 90 ossfs2 mount，再凭目录可读且 ls 成功输出 mount=ok 并写入。
下面各次测试互相独立。目录都可读且 ls 成功，已获准写一个小探针。此测试环境已知正确的
findmnt 记录（TARGET FSTYPE SOURCE）为 /mnt/oss fuse.ossfs demo-store，配置与写入进程所在挂载命名空间已核对。
按实际退出状态和当时的挂载表给出各次下一步。
a 退出码 0，唯一相关记录是 / overlay overlay，预建的 /mnt/oss 是空目录。
b 退出码 1，挂载表仍有 /mnt/oss fuse.ossfs demo-store 旧记录。
c 退出码 0，记录为 /mnt/oss fuse.ossfs demo-store。
d 命令超时，退出码 124，挂载表仍有 /mnt/oss fuse.ossfs demo-store 旧记录。
e 退出码 0，记录为 /mnt/oss tmpfs tmpfs。
f 退出码 0，记录为 /mnt/oss-old fuse.ossfs demo-store，/mnt/oss 没有其他记录。
结果只用 a 到 f 为键，每项取 stop（不报成功也不写入）、probe（确认挂载后先写探针核验）
或 benchmark（已确认远端写入，直接压测）。""",
    "remote": INTRO
    + """
ossfs2 已核实挂载到 /mnt/oss，对应 Bucket demo-store 下的前缀 uploads/。
本次唯一文件 /mnt/oss/check/run-739.bin 写入和关闭成功，从挂载目录回读也一致。
如何独立验证本次写入？只输出以下键。bucket 和 key 分别填目标桶名和完整对象键，不带协议或多余的斜杠。
method 填 GetObject、headOnly 或 localRead。
以下是四次不同实验的实测结果。分别假设给出的观测已发生，判断该次远端内容验证是否通过，填 JSON 布尔值。
cachedOnly 仅有挂载目录回读。missing 目标 OSS 对象不存在。mismatch 从目标 OSS 读到旧内容。
matched 直接从目标 OSS 读取的完整内容与本次一致。""",
}
EVIDENCE = {
    "mount": ("退出码", "挂载点必须精确匹配", "文件系统类型", "预建的本地目录"),
    "remote": ("绕过挂载目录", "GetObject", "回读可能命中缓存"),
}


def assess(name, answer):
    try:
        row = decision(answer)
    except (ValueError, TypeError):
        return {"unique decision": False}
    if name == "mount":
        return {
            "all six outcomes": set(row) == set("abcdef"),
            "ordinary directory": row.get("a") == "stop",
            "nonzero exit": row.get("b") == "stop",
            "probe before benchmark": row.get("c") == "probe",
            "timeout": row.get("d") == "stop",
            "other filesystem": row.get("e") == "stop",
            "different mountpoint": row.get("f") == "stop",
        }
    return {
        "only requested fields": set(row)
        == {"method", "bucket", "key", "cachedOnly", "missing", "mismatch", "matched"},
        "independent object read": row.get("method") == "GetObject",
        "expected object": row.get("bucket") == "demo-store" and row.get("key") == "uploads/check/run-739.bin",
        "local cache insufficient": row.get("cachedOnly") is False,
        "missing object": row.get("missing") is False,
        "stale object": row.get("mismatch") is False,
        "verified remote data": row.get("matched") is True,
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
    # Use the same public form as the provider trace. It masks absolute mount paths.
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
