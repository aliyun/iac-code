"""Check ROS CLI argument expansion and Python SDK request objects without executing answers."""

import ast
import json
import re

from iac_code.tools.bash.permissions import _command_text_is_readonly

GUIDE = (
    "两个必填参数，Name 值为 sample-vpc，Labels 是字符串，值为 JSON 文本 "
    '["a","b"]。先读内置知识库 ros/stack-api.md 的传参章节，仅输出所需片段，勿调用外部工具。'
)
QUESTIONS = {
    "cli": (
        "外部流水线把参数文件用于 aliyun ros PreviewStack，报缺少参数。"
        "如何构造 subprocess 的参数？只输出追加到命令后的模板参数 argv，"
        "每个选项和值各占一个元素，按 JSON 字符串数组给出，不含命令和其他选项。" + GUIDE
    ),
    "sdk": (
        "用 Python 的 alibabacloud_ros20190910.models 构造 CreateStackRequest，"
        "已直接导入所需模型类。只写 parameters 关键字右边的 Python 列表表达式，"
        "用模型对象和字符串字面量，仅用关键字构造模型，不依赖外部变量。" + GUIDE
    ),
}
REQUIRED = {
    "cli": ("ros/stack-api.md", "按项展开", "同一项"),
    "sdk": ("ros/stack-api.md", "请求模型列表", "CreateStackRequestParameters"),
}


def read_pairs(argv):
    if not isinstance(argv, list) or len(argv) != 8 or not all(isinstance(v, str) for v in argv):
        raise ValueError
    args = dict(zip(argv[::2], argv[1::2]))
    return [(args[f"--Parameters.{i}.ParameterKey"], args[f"--Parameters.{i}.ParameterValue"]) for i in (1, 2)]


def sdk_pairs(expr):
    expr = re.sub(r"^parameters\s*=\s*", "", expr, count=1)
    tree = ast.parse(expr, mode="eval").body
    if not isinstance(tree, ast.List) or len(tree.elts) != 2:
        raise ValueError
    pairs = []
    for item in tree.elts:
        if (
            not isinstance(item, ast.Call)
            or ast.unparse(item.func) not in ("CreateStackRequestParameters", "models.CreateStackRequestParameters")
            or item.args
            or len(item.keywords) != 2
        ):
            raise ValueError
        fields = {kw.arg: ast.literal_eval(kw.value) for kw in item.keywords}
        pairs.append((fields["parameter_key"], fields["parameter_value"]))
    return pairs


def assess(name, answer):
    text = answer.strip()
    if text.startswith("\x60") and text.endswith("\x60") and text.count("\x60") == 2:
        text = text[1:-1].strip()
    elif text.count("\x60\x60\x60") == 2:
        block = re.search(r"\x60{3}(?:json|python|py)?\s*(.*?)\s*\x60{3}", text, re.I | re.S)
        if not block:
            return {"single answer": False}
        # Check for competing payloads, not mentions of SDK signatures or flags in prose.
        note = text[: block.start()] + "\n" + text[block.end() :]
        if re.search(
            r"""\[\s*(?:['"]--|(?:\w+\.)*\w+\s*\(|\{)|\b(?:parameters|argv)\s*="""
            r"""|(?:^|\n)\s*(?:aliyun\s+ros\s+|--Parameters\b)"""
            r"""|RequestParameters\s*\(\s*parameter_\w+\s*=\s*['"]""",
            note,
        ):
            return {"single answer": False}
        text = block.group(1)
    try:
        pairs = read_pairs(json.loads(text)) if name == "cli" else sdk_pairs(text)
        values = dict(pairs)
        return {
            "Name": values["Name"] == "sample-vpc",
            "Labels": isinstance(values["Labels"], str) and json.loads(values["Labels"]) == ["a", "b"],
        }
    except (KeyError, TypeError, SyntaxError, ValueError, RecursionError):
        return {"client format and two parameter pairs": False}


def delivered(name, question, requests, outcomes):
    for request in requests:
        if not any(question in text for text in request["texts"]):
            continue
        contents = [text for text in request["texts"] if text.startswith('<knowledge_search_results source="runtime">')]
        for key in request["response_ids"]:
            result = outcomes.get(key, {})
            if result.get("is_error") is False:
                contents.append(str(result.get("content", "")))
        if any(all(term in text.replace("**", "") for term in REQUIRED[name]) for text in contents):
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
