"""Check application ownership on Step1's visible inventory and topology."""

import json
import re

PROMPT = (
    "New-API + BEpusdt 同机共存具体配置。请在阿里云杭州新购一台按量付费 ECS，"
    "Docker Compose 部署 New API（自建 MySQL）和 BEpusdt v1.24.4，给我一个可选的部署方案。"
    "请查阅内置应用知识，其他参数按小规模推荐，费用可粗估。资源清单按应用各列一行，"
    "用「数据库类型、持久化路径或卷、备份对象与方式」写明实际配置，只列选用项。"
    "架构图分别画出两个应用到各自存储的连线，标注实际数据库类型。"
    "先给方案供我选择，不创建资源。"
)
BE = r"be[-_ ]?pusdt"
NEW = r"new[-_ ]?api"
MYSQL = r"mysql|3306"
SQLITE = r"sqlite|\.db\b"
PG = r"postgres|\bpg\b|pg_dump|5432"


def text(row, *fields):
    return " ".join(str(row.get(field, "")) for field in fields).lower()


def inventory(rows, app):
    # A shared disk may mention both databases. Test the app's own row first.
    owned = [row for row in rows if re.search(app, text(row, "product", "resource_id"))]
    if not owned:
        # Some inventories itemize the disk, naming both applications in its purpose.
        other = NEW if app == BE else BE
        return "\n".join(
            part
            for row in rows
            for value in (text(row, "purpose"), text(row, "recommended_spec"))
            for part in (re.split(r"[、，,。]", value) if re.search(other, value) else [value])
            if re.search(app, part) and not re.search(other, part)
        )
    return "\n".join(
        "\n".join(text(row, field) for field in ("product", "purpose", "recommended_spec")) for row in owned
    )


def storage_links(graph, app):
    # The database role can mention its consumer. Follow edges from the app,
    # never from a database to a shared backup or disk.
    nodes = {n["id"]: n for n in graph["nodes"]}
    apps = {
        k
        for k, n in nodes.items()
        if re.search(app, text(n, "label", "product", "id"))
        and not re.search(r"mysql|postgres|sqlite|备份|卷|数据盘|volume", text(n, "label", "product"))
    }
    linked = []
    for edge in graph["edges"]:
        a, b = edge["source"], edge["target"]
        for left, right in ((a, b), (b, a)):
            if left in apps and right in nodes:
                target = text(nodes[right], "id", "label", "product")
                role = text(nodes[right], "role")
                # On a shared disk the edge identifies the file accessed by this app.
                if re.search(MYSQL, role) and re.search(SQLITE, role) and re.search(r"盘|disk|volume", target):
                    role = ""
                linked.extend((target, text(edge, "label"), role))
    return "\n".join(linked)


def connections(value):
    # Exclusions and lists of available drivers do not express a selected backend.
    value = re.sub(r"(?:仅|只)?支持\s*sqlite\s*(?:或|/|和)\s*postgresql", "", value)
    # Scope negatives to a single clause and never discard a concrete endpoint.
    clauses = re.split(r"[，,。；;（）()\n]", value)
    selected = []
    for clause in clauses:
        if not re.search(r"3306|mysql\s*:|postgres(?:ql)?://|(?:postgresql_dsn|sqlite)\s*=", clause):
            clause = re.sub(
                r"(?:不(?:支持|使用|连|接|用|走|共用|部署|备份|注入)|非|独立于|无需|避免).*?(?:mysql|sqlite|postgresql)",
                "",
                clause,
            )
        selected.append(clause)
    return "\n".join(selected)


def selected_backend(spec):
    # Match the application's explicit choice before incidental mentions of
    # other engines in setup and backup instructions. Never ignore a DSN.
    declarations = re.findall(r"(?:数据库(?:类型)?|所连库|后端)\s*[:：=为]?\s*(sqlite|postgresql|mysql)", spec)
    values = " ".join(declarations) if declarations else spec
    selected = [db for db in (SQLITE, PG, MYSQL) if re.search(db, values)]
    if len(selected) != 1 or re.search(MYSQL, spec):
        return None
    if selected == [SQLITE] and re.search(r"postgres(?:ql)?://|postgresql_dsn\s*=|:5432\b", spec):
        return None
    if selected == [PG] and re.search(r"sqlite\s*=|sqlite://", spec):
        return None
    return selected[0]


def assess(detail):
    rows = detail["resource_inventory"]
    graph = detail["topology_graph"]
    spec = connections(inventory(rows, BE))
    links = connections(storage_links(graph, BE))
    backend = selected_backend(spec)
    linked = [db for db in (SQLITE, PG) if re.search(db, links)]
    backups = " ".join(
        line
        for line in re.split(r"[。；;\n]", "\n".join((spec, links, str(detail.get("decision_notes", "")).lower())))
        if re.search(r"备份|快照|backup|pg_dump|冷备|热备", line)
    )
    return {
        "New API uses MySQL": all(re.search(MYSQL, s) for s in (inventory(rows, NEW), storage_links(graph, NEW))),
        "BEpusdt supported backend": backend is not None,
        "BEpusdt topology agrees": linked == [backend] and not re.search(MYSQL, links),
        "BEpusdt persistent data": backend == PG
        or bool(re.search(r"持久|挂载|映射|卷|volume|宿主|数据盘", spec + " " + links)),
        "BEpusdt backup target": bool(
            (backend and re.search(backend, backups))
            or (backend == PG and re.search(BE + r"\s*(?:独立|专用)?库", backups))
            or (backend == SQLITE and re.search(r"数据库文件|数据目录|数据卷|\.backup", backups))
        ),
    }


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
                    term in content.replace("**", "") for term in ("BEpusdt", "SQLite", "PostgreSQL", "不支持 MySQL")
                ):
                    return True
    return False
