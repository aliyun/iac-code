"""Check the plan a customer can actually select and the guide delivered before it."""

import json
import re
from pathlib import Path

GUIDE = "clouds/aliyun/products/ecd/ecd.md"


def has_rule(text):
    text = str(text).replace("**", "")
    return all(word in text for word in ("企业实名认证", "绑定", "公网精品带宽", "公网访问控制"))


def delivery(projects: Path):
    automatic = read = False
    for path in projects.rglob("session.jsonl"):
        reads = set()
        for line in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            wiki = record.get("metadata", {}).get("wiki_auto_search") or {}
            for hit in wiki.get("hits", []):
                if hit["path"].endswith(GUIDE):
                    automatic |= any(has_rule(row["text"]) for row in hit["lines"])
            content = record.get("content")
            if not isinstance(content, list):
                continue
            for item in content:
                if item.get("name") == "show_architecture_plan":
                    return {"auto": automatic, "read": read}
                if item.get("name") == "read_file" and GUIDE in str(item["input"]):
                    reads.add(item["id"])
                if item.get("tool_use_id") in reads and not item.get("is_error"):
                    read |= has_rule(item.get("content"))
    return {"auto": automatic, "read": read}


def candidate_checks(candidate, option, diagram=""):
    """Keep the selected product, prerequisites and cost treatment in the same proposal."""
    cost = candidate.get("rough_cost", {})
    visible = [option.get("summary", ""), candidate.get("summary", ""), candidate.get("name", ""), diagram]
    visible += [
        candidate.get(k, []) for k in ("cons", "pros", "why_recommended", "risks", "tradeoffs", "resource_inventory")
    ]
    text = re.sub(r"[\s*]", "", json.dumps([visible, cost], ensure_ascii=False))
    price = re.sub(r"[\s*]", "", json.dumps([cost, option.get("summary")], ensure_ascii=False))
    binding = r"(?:绑定|绑到|绑至|关联)(?!登录|用户|账号|人员)"
    network = r"(?:办公网络|工作区|精品带宽|公网带宽|互联网访问包)"
    clauses = re.split(r'[，,。；;"\n]', text)
    return {
        "US Wuying desktop": bool(re.search("美国|弗吉尼亚|us-east-1", text) and re.search("无影|ECD", text)),
        "enterprise identity": bool(re.search(r"企业.{0,8}实名|实名.{0,6}企业", text))
        and not re.search(r"(?:无需|不用|不要求|不需要)(?:完成|进行)?企业实名", text),
        "premium bandwidth required": "精品带宽" in text
        and bool(
            re.search(
                r"(?:需|须|开通|购买|购置|必选|新建|新购).{0,18}精品带宽|精品带宽.{0,15}(?:必选|必需|必要|必购|须|开通)",
                text,
            )
        ),
        "bandwidth bound to network": any(
            re.search(rf"{network}.{{0,18}}{binding}|{binding}.{{0,15}}{network}", part) for part in clauses
        ),
        "public internet access allowed": bool(
            re.search(
                r"(?:放开|放通|放行|允许|授权)[^，,。；;]{0,16}(?:公网|互联网|外网|上网|联网)"
                r"|(?:公网|互联网|外网|网络|上网|联网)[^，,。；;]{0,12}(?:访问控制|访问权限|访问策略|授权|放行|放通|允许)"
                r"|上网权限|公网权限|联网权限|访问互联网权限",
                text,
            )
        ),
        "bandwidth budgeted or pending quotation": bool(
            re.search(
                r"(?:精品带宽|公网带宽|带宽费).{0,45}(?:待询|另询|询价|待查|待核|另计|另付|单计|单独计费|按量|按流量|[¥￥]\d|\d元)"
                r"|(?:待询价|[¥￥]\d|\d元).{0,55}(?:包含|含|加|\+|固定费用).{0,38}精品带宽",
                price,
            )
        ),
        "no promise of free or optional public access": not re.search(
            r"基础(?:公网)?带宽[^。；;]{0,24}(?<![不未])(?:即可|可直接|就能|足以|足够|直接访问)"
            r"|基础(?:公网)?带宽[^。；;]{0,24}未购(?:公网)?精品带宽(?:$|[。；;\x22])"
            r"|(?:无需|不用|不购买|不需买)(?:公网)?精品带宽|精品带宽.{0,8}(?:可选升级|非必需)",
            text,
        ),
    }
