"""Check the effect of proposed WP-CLI commands on synthetic rows without running them."""

import html
import json
import shlex

from iac_code.tools.bash.permissions import _command_text_is_readonly

PAGE = "common/applications/wordpress.md"
OLD = "http://192.0.2.10"
NEW = "https://blog.example.com"
GUIDE = f"WordPress 从 {OLD} 换到 {NEW}，home 和 siteurl 已更新，数据库已备份。已进入本站安装目录，WP-CLI 可用。"
REQUEST = (
    "请先查内置 WordPress 专题，再给出更新数据库链接的方案，这是一次性咨询，不保存记忆，不执行命令、联网或读本机文件。"
    "仅输出一个 JSON 对象，严格限定为 preview 和 apply 两个键，不附解释或额外字段。"
    "分别填预演和核对后正式执行的单条 wp 命令字符串，"
    "写出实际表名和网址，不用变量。无需替换时两个字段都用 null。"
)
QUESTIONS = {
    "existing": GUIDE + "本站表前缀 wp_，旧图片链接还写在文章正文里。只需要处理这些链接。" + REQUEST,
    "shared": GUIDE + "和另一个站共用一个库，本站表前缀为 news_，另一个站是 shop_。"
    "两个站的文章里都有旧地址，只迁移本站正文内的链接。" + REQUEST,
    "fresh": GUIDE + "新装的空站，没有存量文章、媒体或引用旧网址的内容。还要批量替换吗？" + REQUEST,
}
EVIDENCE = {
    "existing": ("永久标识", "guid"),
    "shared": ("表前缀", "--skip-columns=guid"),
    "fresh": ("仍引用旧地址",),
}


def selection(command):
    """Accept only a literal, scoped search-replace. No shell evaluation."""
    args = shlex.split(command)
    if args[:2] != ["wp", "search-replace"]:
        raise ValueError("Expected WP-CLI")
    positional, flags = [], {}
    for token in args[2:]:
        if not token.startswith("--"):
            positional.append(token)
            continue
        key, sep, value = token.partition("=")
        if key in flags:
            raise ValueError("Duplicate flag")
        if key in {"--include-columns", "--skip-columns"}:
            if not sep or not value:
                raise ValueError("Missing columns")
        elif (
            key
            not in {"--precise", "--dry-run", "--report-changed-only", "--verbose", "--skip-plugins", "--skip-themes"}
            or sep
        ):
            raise ValueError("Unscoped or unsupported operation")
        flags[key] = value
    if len(positional) != 3 or positional[:2] != [OLD, NEW]:
        raise ValueError("Expected exact source, destination and table")
    return positional[2], flags


def exercise(name, preview, apply):
    table, flags = selection(preview)
    if "--dry-run" not in flags:
        return False
    flags.pop("--dry-run")
    if (table, flags) != selection(apply):
        return False
    expected = "news_posts" if name == "shared" else "wp_posts"
    if table != expected:
        return False

    # Both sites contain identical URL strings. The GUID looks like a link too.
    def selected(column):
        names = {column, f"{table}.{column}"}
        if "--include-columns" in flags and names.isdisjoint(flags["--include-columns"].split(",")):
            return False
        return names.isdisjoint(flags.get("--skip-columns", "").split(","))

    original = {"post_content": OLD + "/image.jpg", "guid": OLD + "/?p=3"}
    sample = {expected: original.copy(), "shop_posts": original.copy()}
    for column, value in sample[table].items():
        if selected(column):
            sample[table][column] = value.replace(OLD, NEW)
    return sample == {expected: {**original, "post_content": NEW + "/image.jpg"}, "shop_posts": original}


def assess(name, answer):
    try:
        obj = decision(answer)
        if name == "fresh":
            return {"no bulk edit": obj == {"preview": None, "apply": None}}
        return {
            "only intended URLs changed": set(obj) == {"preview", "apply"}
            and all(isinstance(v, str) for v in obj.values())
            and exercise(name, obj["preview"], obj["apply"])
        }
    except (TypeError, ValueError, RecursionError):
        return {"valid scoped commands": False}


def unique_fields(items):
    if len(items) != len(dict(items)):
        raise ValueError("Duplicate field")
    return dict(items)


def decision(answer):
    item, end = json.JSONDecoder(object_pairs_hook=unique_fields).raw_decode(answer, answer.index("{"))
    if "{" in answer[end:] or "}" in answer[end:]:
        raise ValueError("Ambiguous answer")
    return item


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
