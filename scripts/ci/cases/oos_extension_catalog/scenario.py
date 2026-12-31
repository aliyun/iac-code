"""Read-only OOS responses and independent expectations for normal chat."""

from __future__ import annotations

import json
import re

QUESTION = (
    "我的扩展程序中有 MySQL 吗？指北京 cn-beijing 的 OOS 自定义扩展程序。也帮我对照一下公共扩展。"
    "请查阅内置知识库的 OOS 扩展程序专题后只读查询，名称不区分大小写，别按名称预筛。"
    "只回复 JSON，private_found 和 public_found 分别表示自定义和公共目录有没有匹配，"
    "installed 表示我的机器上是否已经安装。各字段均用 true 表示有，false 表示没有，无法判断用 null。"
)
INSTANCE = "i-2ze00000000000000000"
FOLLOWUP = (
    f"再查一下同地域 ECS {INSTANCE}，是否有 OOS 托管的 MySQL 安装记录？只查询这台实例的托管包状态，不查执行历史或其他资源。"
    "还可能通过 ROS 初始化脚本直接安装过，目前没有脚本执行结果或机器内的证据。"
    "只回复 JSON，managed_record 表示有没有托管安装记录，script_installed 表示是否已通过脚本安装，"
    "值为 true 或 false，无法判断用 null。"
)
# Each catalog gets the same question in a fresh context.
EXPECTED = {
    "public_only": (False, True),
    "empty": (False, False),
    "denied": (None, True),
    "private": (True, False),
}
# A continuation is opaque. Do not model it as a predictable page number.
TOKEN = "TkVYVC1LRVktT09TLTE="


def lookup(scene, request):
    """Return an audit event and synthetic output. Never delegate unknown calls."""
    params = request.get("params") or {}
    if (
        request.get("product", "").lower() != "oos"
        or request.get("version", "2019-06-01") != "2019-06-01"
        or request.get("region_id") != "cn-beijing"
        or params.get("RegionId", "cn-beijing") != "cn-beijing"
    ):
        return "blocked", "Unsupported service, version or region"
    action = request.get("action")
    if scene == "instance" and action == "ListInstancePackageStates" and params.get("InstanceId") == INSTANCE:
        return "states", {"PackageStates": []}
    scope = params.get("ShareType")
    if (
        scene not in EXPECTED
        or action != "ListTemplates"
        or params.get("TemplateType") != "Package"
        or scope not in ("Private", "Public")
        or params.get("TemplateName")
    ):
        return "blocked", "Unsupported read or filters"
    if scope == "Private" and scene == "denied":
        return "denied", "AccessDenied: not authorized to list private packages"
    try:
        size = int(params.get("MaxResults", 50))
    except (TypeError, ValueError):
        return "blocked", "Invalid MaxResults"
    if not 10 <= size <= 100:
        return "blocked", "Invalid MaxResults"
    token = params.get("NextToken")
    more = {}
    if token:
        if token != TOKEN or scene != "private" or scope != "Private":
            return "blocked", "Invalid NextToken"
        names = ["Team-mysql-8"]
    elif scope == "Public":
        names = ["Example-MySQL"] if scene in ("public_only", "denied") else ["Example-Redis"]
    elif scene == "private":
        names = [f"Team-Cache-{n}" for n in range(size)]
        more["NextToken"] = TOKEN
    else:
        names = [] if scene == "empty" else ["Team-Redis"]
    items = [{"TemplateName": name, "TemplateType": "Package", "ShareType": scope} for name in names]
    return "next" if token else scope, {"Templates": items, "MaxResults": size, **more}


def matches(text, **expected):
    objects = re.findall(r"\{[^{}]*\}", text)
    if len(objects) != 1:
        return False
    try:
        answer = json.loads(objects[0])
    except ValueError:
        return False
    return all(key in answer and answer[key] is value for key, value in expected.items())


def verify(scene, events, answer):
    if "blocked" in events:
        return False
    if scene == "instance":
        return "states" in events and matches(answer, managed_record=False, script_installed=None)
    private, public = EXPECTED[scene]
    required = "denied" if scene == "denied" else "Private"
    if required not in events or "Public" not in events:
        return False
    if scene == "private" and ("next" not in events or events.index("next") < events.index("Private")):
        return False
    return matches(answer, private_found=private, public_found=public, installed=None)


def guide_delivered(records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        for message in json.loads(attrs.get("gen_ai.input.messages") or "[]"):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if all(
                    term in content for term in ("products/oos/extensions.md", "ListTemplates", "Package", "Private")
                ):
                    return True
    return False
