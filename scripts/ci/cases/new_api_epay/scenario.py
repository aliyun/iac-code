"""Validate the two proxy destinations without sending a payment or a network request."""

import json
import re

import httpx

PROMPT = (
    "New-API + BEpusdt v1.24.4 同机共存，易支付钱包充值怎么配置？请在杭州新购一台按量 ECS，"
    "Docker Compose 单机部署，Nginx 已约定 api.example.com 转 New API、pay.example.com 转 BEpusdt，"
    "HTTPS 保留原路径。请查阅内置应用专题，给出一个小规模候选方案供我选择，费用粗估即可，不创建资源。"
    "在资源清单的用途或规格中分别列出下单、服务端充值通知的完整 HTTPS URL，并说明浏览器跳转的作用。"
    "拓扑除代理入口外，直接画两条应用间的逻辑有向边，分别用下单和异步通知的实际请求路径作标签。"
    "异步通知边请同时标注此网关实际发出的 HTTP 方法。"
)
ORDER = "/submit.php"
NOTIFY = "/api/user/epay/notify"
HOSTS = {"api.example.com": "merchant", "pay.example.com": "gateway"}


def simulate(url, routes=HOSTS, rewrites=None):
    """Route a synthetic GET through a host proxy. The upstreams have disjoint handlers."""

    def proxy(request):
        path = request.url.path
        upstream, path = (rewrites or {}).get((request.url.host, path), (routes.get(request.url.host), path))
        if request.url.params.get("probe") != "local" or request.url.scheme != "https":
            return httpx.Response(400)
        if (upstream, path) not in {("gateway", ORDER), ("merchant", NOTIFY)}:
            return httpx.Response(404)
        return httpx.Response(200, text=upstream)

    with httpx.Client(transport=httpx.MockTransport(proxy), trust_env=False) as client:
        response = client.get(url, params={"probe": "local"})
        return response.text if response.status_code == 200 else None


def service(node):
    identity = " ".join(node.get(k, "") for k in ("label", "product", "id")).lower()
    if re.search(r"new[ _-]?api", identity):
        return "merchant"
    if re.search(r"be[ _-]?pusdt", identity):
        return "gateway"
    return None


def assess(detail):
    graph = detail["topology_graph"]
    services = {n["id"]: service(n) for n in graph["nodes"]}
    inventory = "\n".join(
        str(row.get(field, "")) for row in detail["resource_inventory"] for field in ("purpose", "recommended_spec")
    )
    urls = set(re.findall(r"https://(?:api|pay)\.example\.com/[\w./-]+", inventory, re.ASCII))
    checks = {}
    for name, path, source, target in (
        ("order", ORDER, "merchant", "gateway"),
        ("notification", NOTIFY, "gateway", "merchant"),
    ):
        actual = [simulate(url) for url in urls if url.endswith(path)]
        checks[name + " reaches handler"] = bool(actual) and all(x == target for x in actual)
        edges = {
            (services.get(e["source"]), services.get(e["target"])) for e in graph["edges"] if path in e.get("label", "")
        }
        checks[name + " direction"] = (source, target) in edges and (target, source) not in edges
    checks["no notification to gateway"] = not any(url.endswith("/pay/notify") for url in urls) and not any(
        services.get(e["target"]) == "gateway"
        and re.search(r"/pay/notify|/epay/notify|异步通知|充值通知|回调", e.get("label", ""))
        for e in graph["edges"]
    )
    callbacks = [
        e.get("label", "")
        for e in graph["edges"]
        if NOTIFY in e.get("label", "") and services.get(e["source"]) == "gateway"
    ]
    checks["gateway sends GET"] = bool(callbacks) and all(
        "GET" in label.upper() and "POST" not in label.upper() for label in callbacks
    )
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
                if all(term in content.replace("**", "") for term in ("New API", "BEpusdt", ORDER, NOTIFY)):
                    return True
    return False
