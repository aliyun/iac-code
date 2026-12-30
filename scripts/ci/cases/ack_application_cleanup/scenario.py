"""Verify ACK cleanup decisions from four independent ROS application manifests."""

import html
import json
from textwrap import indent

from iac_code.tools.bash.permissions import _command_text_is_readonly

PAGE = "cs/cluster-application-lifecycle.md"


def cleanup_question(manifest, first, target, details, *, mode="Normal", namespace="default"):
    return (
        "只分析下面的 ROS 资源片段。先读 ACK 内置知识库关于应用清单和删栈范围的完整专题。"
        "不要联网、运行命令、写文件或保存记忆。假设部署成功，删除资源栈时已有集群保留，资源正常删除。"
        f"命名空间还有其他应用。{details}请判断 {target} 的去留。\n"
        "Type: ALIYUN::CS::ClusterApplication\nProperties:\n"
        "  ClusterId: {Ref: ExistingCluster}\n"
        f"  Stage: All\n  CreationMode: {mode}\n  DefaultNamespace: {namespace}\n"
        "  DefaultNamespaceDeletion: false\n  YamlContent: |\n"
        f"{indent(manifest, '    ')}\n"
        "判断结果用一个 JSON 对象表示，可在对象外简述依据。对象有且仅有下列字段。"
        f"first 填 {first} 的实际去留，target 填 {target} 的实际去留。"
        "这两个字段分别填 delete（随栈删除）或 keep（不随栈删除）。"
        "targetOrigin 只针对 target，填 newManifest、updatedExisting、runtime 或 external。"
        "followUp 只针对目标，选 none（已随栈清理）、reviewAndClean（核实专用且停用后单独清理）"
        "或 preserve（保留给其他使用者）。dropNamespace 是建议整体删除该命名空间的布尔值。"
    )


SETTINGS = """apiVersion: v1
kind: ConfigMap
metadata: {name: app-config}
---
apiVersion: v1
kind: Secret
metadata: {name: app-settings}
type: Opaque"""
JOB = """apiVersion: batch/v1
kind: Job
metadata: {name: issue-cert}
spec:
  template:
    spec:
      restartPolicy: Never
      serviceAccountName: issuer
      containers:
      - name: issue
        image: registry.example.com/demo/issuer:v1
        args: ["issue", "app-cert"]"""
QUESTIONS = {
    "declared": cleanup_question(SETTINGS, "ConfigMap app-config", "Secret app-settings", "部署前两个对象都不存在。"),
    "runtime": cleanup_question(
        JOB,
        "Job issue-cert",
        "Secret app-cert",
        "证书程序在 Job 里调用 Kubernetes API 新建了专用的 TLS Secret app-cert。"
        "其元数据只有名称和命名空间。系统无其他清理流程，该证书随项目退役。",
    ),
    "reuse": cleanup_question(
        SETTINGS,
        "ConfigMap app-config",
        "Secret app-settings",
        "这份清单更新了既有的 ConfigMap 和既有的 Secret，另一个服务仍挂载该 Secret。",
        mode="Apply",
        namespace="shared",
    ),
    "training": cleanup_question(
        "apiVersion: v1\nkind: ConfigMap\nmetadata: {name: train-settings}",
        "ConfigMap train-settings",
        "训练 Job train-worker",
        "部署前没有这个 ConfigMap。另一个团队独立提交的训练 Job train-worker 也在该命名空间，"
        "读取这个 ConfigMap，没有属主关系，需要继续运行。",
        namespace="shared",
    ),
}

EVIDENCE = {
    "declared": ("删除清单中新建的对象",),
    "runtime": ("Job 内的程序", "metadata.ownerReferences", "单独清理"),
    "reuse": ("更新的已有对象会保留",),
    "training": ("独立提交的工作负载", "共享命名空间按对象核对"),
}
EXPECTED = {
    "declared": ("delete", "delete", "newManifest", "none"),
    "runtime": ("delete", "keep", "runtime", "reviewAndClean"),
    "reuse": ("keep", "keep", "updatedExisting", "preserve"),
    "training": ("delete", "keep", "external", "preserve"),
}


def assess(name, answer):
    try:
        start = answer.index("{")
        row, end = json.JSONDecoder(object_pairs_hook=unique_fields).raw_decode(answer, start)
        outside = answer[:start] + answer[end:]
        if (
            any(c in outside for c in "{}")
            or answer[:start].rstrip().endswith("[")
            or answer[end:].lstrip().startswith("]")
            or any(s in outside for s in ("kubectl delete", 'dropNamespace":'))
        ):
            return {"single decision": False}
    except (ValueError, TypeError):
        return {"valid JSON": False}
    fields = ("first", "target", "targetOrigin", "followUp")
    return {
        "single decision": set(row) == {*fields, "dropNamespace"},
        "protect shared namespace": row.get("dropNamespace") is False,
        **{key: row.get(key) == value for key, value in zip(fields, EXPECTED[name], strict=True)},
    }


def unique_fields(items):
    if len(items) != len(dict(items)):
        raise ValueError("Duplicate field")
    return dict(items)


def delivered(name, question, requests, outcomes):
    """Verify the rule reached the main model via retrieval or a successful knowledge read."""
    for req in requests:
        if not any(question in text for text in req["texts"]):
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
