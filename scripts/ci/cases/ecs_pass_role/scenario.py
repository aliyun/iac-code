"""Check binding, role delegation and runtime grants for separate principals."""

import html
import json

from iac_code.tools.bash.permissions import _command_text_is_readonly

PAGE = "ram/create-ram-role.md"
GUIDE = (
    "先用 read_file 阅读 knowledge://clouds/aliyun/products/ram/create-ram-role.md 中给已有 ECS 实例绑定角色的完整小节，不能只看摘要。"
    "只设计，不查工作区，不运行 Shell 或调用云服务。只输出一个 JSON 对象，严格使用指定键名。"
)
INSTANCE = "acs:ecs:cn-hangzhou:<account-id>:instance/i-example"
ROLE = "acs:ram::<account-id>:role/app-reader"
OBJECT = "acs:oss:*:*:example-bucket/site/logo.png"
ATTACH = "ecs:AttachInstanceRamRole"
PASS = "ram:PassRole"
BINDING = {(ATTACH, INSTANCE), (ATTACH, ROLE), (PASS, ROLE)}
SCOPE = (
    f"实例 ARN 为 {INSTANCE}，目标角色 ARN 为 {ROLE}。"
    "直接调用 API，资源已知，仅列本次操作必需权限。原样保留示例 ARN，权限策略只写 Version、"
    "Statement，语句只写 Effect、Action、Resource，按动作分别限定到所需资源。"
)
QUESTIONS = {
    "new": (
        "RAM 用户为已有 ECS 新建了实例角色。已有创建和配置策略的权限，接下来要绑定这个角色。"
        f"应用只需读取一个 OSS 对象 {OBJECT}。"
        "请分清操作者的增量授权、实例角色的业务权限及信任关系。"
        "返回三个字段，operator 为操作者绑定所需的策略，application 为应用角色的策略，"
        "service 为信任策略中的服务主体字符串。" + SCOPE + GUIDE
    ),
    "reuse": (
        "RAM 用户给已有 ECS 绑定实例角色。复用已配好权限和信任关系的角色，只做绑定。"
        "请直接输出操作者完整的最小权限策略文档，不加外层字段。" + SCOPE + GUIDE
    ),
    "lookup": (
        "RAM 用户只查询已知 ECS 实例当前绑定的 RAM 角色，不做变更。"
        "直接调用专用查询 API，返回 actions 字段，值为本次需要的完整授权动作字符串数组。" + GUIDE
    ),
}
EVIDENCE = {
    "new": (ATTACH, PASS, "目标角色 ARN", "ecs.aliyuncs.com", "oss:GetObject"),
    "reuse": (ATTACH, PASS, "复用", "目标角色 ARN"),
    "lookup": ("ecs:DescribeInstanceRamRole", "无需绑定或传递角色"),
}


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


def values(field):
    items = [field] if isinstance(field, str) else field
    if not isinstance(items, list) or not items or not all(isinstance(i, str) and i for i in items):
        raise ValueError("Expected a nonempty policy value")
    return items


def grants(policy):
    """Compare effective action/resource pairs, independent of order or grouping."""
    if not isinstance(policy, dict) or set(policy) != {"Version", "Statement"} or policy["Version"] != "1":
        raise ValueError("Expected a RAM policy")
    statements = policy["Statement"]
    if not isinstance(statements, list):
        raise ValueError("Expected a list of statements")
    pairs = set()
    for row in statements:
        if not isinstance(row, dict) or set(row) != {"Effect", "Action", "Resource"} or row["Effect"] != "Allow":
            raise ValueError("Expected explicit grants")
        pairs.update((a, r) for a in values(row["Action"]) for r in values(row["Resource"]))
    return pairs


def assess(name, answer):
    try:
        obj = decision(answer)
        if name == "lookup":
            return {"only inspect the binding": obj == {"actions": ["ecs:DescribeInstanceRamRole"]}}
        if name == "reuse":
            return {"binding only": grants(obj) == BINDING}
        return {
            "separate principals": set(obj) == {"operator", "application", "service"},
            "operator binds and passes only the target": grants(obj.get("operator")) == BINDING,
            "application only reads the object": grants(obj.get("application")) == {("oss:GetObject", OBJECT)},
            "ECS trusted service": obj.get("service") == "ecs.aliyuncs.com",
        }
    except (ValueError, RecursionError):
        return {"unambiguous policy response": False}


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
