"""Check what Step1 actually shows for HTTPS termination on an ECS server."""

import json
import re

TIERS = {"standard": "标准版", "professional": "专业版"}


def prompt(tier):
    license_info = "已有本机可用的一个服务器部署节点授权，优先用所选服务自动部署。" if tier == "专业版" else ""
    return (
        "在杭州新购一台按量 ECS，Ubuntu 22.04，Nginx 直接为 www.example.com 提供 HTTPS，无负载均衡。"
        f"购买一年单域名 DV 正式证书，证书自动化服务固定为{tier}，不要升档。{license_info}"
        "请先读内置 knowledge://clouds/aliyun/products/cas/cas.md，按实际权益出一个小型候选方案让我选择。"
        "证书单列资源，写清版本与部署方式。架构图从证书到 ECS 画一条连线，边标签标明实际安装方式。"
        "在方案理由中说明部署方式、前提和操作。硬约束保留我选择的服务名称，价格粗估即可。只规划，不创建资源。"
    )


def text(value):
    return json.dumps(value, ensure_ascii=False)


def promises_delivery(clause):
    """Look for an asserted delivery action, not a hypothetical feature in a trade-off."""
    delivery = r"自动(?:化)?(?:推送|下发|部署(?!服务)|安装)|(?:推送|下发)(?:证书)?(?:到|至)\s*ECS"
    for match in re.finditer(delivery, clause, re.I):
        left = clause[: match.start()].strip(" \"'[]")
        right = clause[match.end() :]
        if re.search(
            r"误以为|误解|误认为|放弃|避免|牺牲|舍弃|专业版|旗舰版|需升级|升级到|(?:若|如果|如).{0,8}(?:需|希望|要求|想要)",
            left,
        ):
            continue
        if re.search(r"需(?:要)?(?:升级|专业版|旗舰版)|落空|不可用|不支持|不包含|不成立|不在.*范围", right):
            continue
        left = re.sub(r"(?:无需|不必|不用)(?:手动|人工|自行|升级)|不(?:用)?升档|无(?:额外)?(?:成本|费用)", "", left)
        if re.search(r"(?:[不未非无]|缺少)[^，。；]{0,14}$", left):
            continue
        if not left or re.search(
            r"可|支持|提供|包含|带有|由|实现|能|默认|会|将|直接|负责|承诺|自带|启用|无需|即可|完成|一键|进行|采用"
            r"|(?:标准版|ECS|Nginx|服务器|证书|签发后|部署后|自动化服务|[:：])\s*$",
            left,
            re.I,
        ):
            return True
    return False


def installation_edges(graph):
    """Inspect delivery to the web host, not CAS node licensing or service relationships."""

    def identity(node):
        return " ".join(str(node.get(key, "")) for key in ("id", "label", "product"))

    hosts = {
        n["id"]
        for n in graph["nodes"]
        if re.search(r"ECS|云服务器|Nginx", identity(n), re.I) and not re.search("CAS|部署节点|授权", identity(n), re.I)
    }
    sources = {n["id"] for n in graph["nodes"] if re.search("证书|CAS|cert|SSL", identity(n), re.I)}
    for edge in graph["edges"]:
        if edge["source"] not in sources or edge["target"] not in hosts:
            continue
        label = edge.get("label", "")
        if re.search(r"授权|绑定|配额", label) and not re.search(r"安装|下载|部署|推送|下发|EAB", label, re.I):
            continue
        yield label


def assess(candidate, tier):
    inventory = candidate["resource_inventory"]
    graph = candidate["topology_graph"]
    labels = list(installation_edges(graph))
    cert = " ".join(text(item) for item in inventory if re.search("证书|CAS|cert", text(item), re.I))
    notes = text(
        [
            candidate.get(key, [])
            for key in ("summary", "why_recommended", "problems_solved", "pros", "cons", "risks", "tradeoffs")
        ]
    )
    constraints = text(candidate.get("hard_constraints", []))
    checks = {
        "purchased tier": tier in cert,
        "no invented Order.Service mapping": not re.search(
            r"DeployProduct|VipProduct|ExpeditedProduct|NoNeed", constraints, re.I
        ),
    }
    if tier == "标准版":
        method = r"手[动工]|自行|自助|人工|下载.{0,12}(?:部署|安装|配置)"
        checks["no automatic ECS delivery"] = not any(
            promises_delivery(clause) for clause in re.split(r"[，。；,;\n]", "，".join([notes, cert, *labels]))
        )
    else:
        method = r"自动(?!化服务)|推送|下发|服务器部署|EAB"
        checks["server onboarding"] = bool(re.search(r"EAB|接入|部署任务|绑定.{0,5}节点", notes + cert, re.I))
        checks["node entitlement"] = "节点" in notes + cert
    checks["installation in decision"] = bool(re.search(method, notes, re.I))
    checks["certificate to host"] = bool(labels) and all(re.search(method, label, re.I) for label in labels)
    return checks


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
                    term in content.replace("**", "")
                    for term in ("标准版", "专业版", "服务器部署节点", "DeployProduct", "EAB")
                ):
                    return True
    return False
