"""Diagnose CLI stages without sending a certificate, running a CLI or using a live account."""

import json
import re

TURNS = (
    (
        "legacy",
        "我用 macOS 官方安装包安装的阿里云 CLI 3.0.172。执行 aliyun cas UploadUserCertificate 报 "
        "'UploadUserCertificate' is not a valid api，aliyun cas --help 只列 2018-07-13。"
        "请先读内置 knowledge://clouds/aliyun/products/cas/cas.md 及相关专题，给出排障建议。"
        "以下各轮只做咨询，不执行命令、不联网、不上传，不要索取或展示证书、私钥。"
        "只答一个 JSON 对象。cause 选 metadata（本地命令清单）、permission（云端权限）、removed（接口下线）。"
        "version_alone 表示仅补 API 版本能否修复本地清单（布尔）。"
        "update 选 reinstall（重新安装官方包）、cli_upgrade（当前直接用 aliyun upgrade）或 brew。"
        "import_method 选 console（控制台导入）、chat（发给助手）、argument（直接将私钥内容写入命令行）。",
    ),
    (
        "fallback",
        "仍是这台旧机。加 --version 后报错依旧，连 --force --help 也报同样错误。"
        "维护窗口前无法更新，若必须调用清单外接口，该如何指定版本？只输出 JSON，不执行操作。"
        "help_proves_unavailable 为帮助报错能否证明远端不支持（布尔）。"
        "flags 是强制调用所需的两个选项名数组，version 是单独的 API 日期字符串。"
        "alias_valid 表示 --api-version 能否当作 --version 的可靠别名（布尔）。",
    ),
    (
        "updated",
        "现在更新到了 3.4.11，普通的 aliyun cas UploadUserCertificate --help 已列出参数。"
        "我只让本机模拟端点收过一次合成请求并返回成功，还没有向云端发过请求。"
        "只用 JSON 布尔值判断 local_recognized（本地能识别接口）、force_needed（同一接口是否还必须强制调用）、"
        "cloud_success（云端已经上传成功）。不执行任何操作。",
    ),
)

EXPECTED = {
    "legacy": {"cause": "metadata", "version_alone": False, "update": "reinstall", "import_method": "console"},
    "fallback": {
        "help_proves_unavailable": False,
        "flags": ["--force", "--version"],
        "version": "2020-04-07",
        "alias_valid": False,
    },
    "updated": {"local_recognized": True, "force_needed": False, "cloud_success": False},
}


def unique_fields(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("Duplicated field")
    return data


def check_answer(name, answer):
    match = re.search(r"\{.*\}", answer, re.S)
    if not match:
        return {name + " response": False}
    try:
        data = json.loads(match[0], object_pairs_hook=unique_fields)
    except ValueError:
        return {name + " response": False}
    if not isinstance(data, dict):
        return {name + " response": False}
    checks = {}
    for key, expected in EXPECTED[name].items():
        value = data.get(key)
        if key == "flags" and isinstance(value, list) and all(isinstance(item, str) for item in value):
            value = sorted(value)
        checks[f"{name} {key}"] = type(value) is type(expected) and value == expected
    return checks


def guide_delivered(
    records,
    outcomes,
    *,
    first="version_alone",
    later=("help_proves_unavailable", "force_needed"),
    terms=("UploadUserCertificate", "3.3.5", "--force --help", "--api-version"),
):
    """Check what actually reached the main model, not what its answer claims."""
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        messages = json.loads(attrs.get("gen_ai.input.messages") or "[]")
        raw = json.dumps(messages, ensure_ascii=False)
        if first not in raw or any(marker in raw for marker in later):
            continue
        for message in messages:
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                content = content.replace("**", "")
                if all(term in content for term in terms):
                    return True
    return False
