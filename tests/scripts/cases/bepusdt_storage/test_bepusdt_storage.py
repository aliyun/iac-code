import json

import pytest

from scripts.ci.cases.bepusdt_storage.scenario import assess, guide_delivered


def detail(backend="SQLite"):
    return {
        "resource_inventory": [
            {"product": "New-API", "recommended_spec": "MySQL，mysqldump"},
            {"product": "BEpusdt", "purpose": backend + " 持久卷", "recommended_spec": "每日备份 " + backend},
        ],
        "topology_graph": {
            "nodes": [{"id": str(n), "label": s} for n, s in enumerate(("New API", "BEpusdt", "MySQL", backend))],
            "edges": [{"source": "0", "target": "2"}, {"source": "1", "target": "3"}],
        },
    }


@pytest.mark.parametrize("backend", ["SQLite", "PostgreSQL"])
def test_independent_stores(backend):
    assert all(assess(detail(backend)).values())


def test_shared_mysql_is_not_a_supported_backend():
    d = detail("MySQL")
    d["resource_inventory"][1]["recommended_spec"] = "mysql:3306/bepusdt"
    d["topology_graph"]["edges"][1]["target"] = "2"
    checks = assess(d)
    assert checks["New API uses MySQL"]
    assert not checks["BEpusdt supported backend"]
    assert not checks["BEpusdt topology agrees"]


def test_shared_mount_and_explicit_mysql_exclusion():
    d = detail()
    d["resource_inventory"].append({"product": "CloudDisk", "purpose": "MySQL 与 BEpusdt 共用数据盘"})
    d["resource_inventory"][1]["purpose"] += "（不支持 MySQL）"
    assert all(assess(d).values())
    d["resource_inventory"][1]["recommended_spec"] += "，mysql:3306/bepusdt"
    assert not assess(d)["BEpusdt supported backend"]


def test_shared_disk_uses_named_link_and_scoped_inventory():
    d = detail()
    d["resource_inventory"] = [{"purpose": "持久化数据卷、New API MySQL、BEpusdt SQLite 目录"}]
    d["topology_graph"]["nodes"][3].update(label="数据盘", role="持久化 MySQL 与 SQLite")
    edge = d["topology_graph"]["edges"][1]
    edge["label"] = "SQLite 文件"
    d["decision_notes"] = "SQLite .backup 在线备份"
    assert all(assess(d).values())
    edge["label"] = "MySQL 3306"
    assert not assess(d)["BEpusdt topology agrees"]


def test_database_owner_is_not_an_application_node():
    d = detail()
    g = d["topology_graph"]
    g["nodes"][2]["role"] = "New API 数据库"
    g["nodes"][3]["role"] = "BEpusdt 的数据库"
    g["nodes"].append({"id": "backup", "label": "mysqldump + sqlite3 .backup"})
    g["edges"].append({"source": "3", "target": "backup"})
    assert all(assess(d).values())
    g["edges"].append({"source": "1", "target": "2"})
    assert not assess(d)["BEpusdt topology agrees"]


def test_explicit_exclusion_in_edge_does_not_mask_wrong_destination():
    d = detail()
    link = d["topology_graph"]["edges"][1]
    link["label"] = "SQLite 文件（非 MySQL）"
    assert all(assess(d).values())
    link["target"] = "2"
    assert not assess(d)["BEpusdt topology agrees"]


def test_diagram_cannot_replace_missing_storage_spec():
    d = detail()
    d["resource_inventory"] = [{"product": "ECS", "purpose": "部署 New API、MySQL、BEpusdt"}]
    assert not assess(d)["BEpusdt supported backend"]


@pytest.mark.parametrize("clause", ["不连 MySQL", "不使用 MySQL", "非 MySQL"])
def test_excluded_db_cannot_hide_an_explicit_dsn(clause):
    d = detail()
    d["resource_inventory"][1]["purpose"] += clause
    assert all(assess(d).values())
    d["resource_inventory"][1]["recommended_spec"] += " mysql:3306/bepusdt"
    assert not assess(d)["BEpusdt supported backend"]


def test_selected_postgresql_despite_explicit_sqlite_exclusion():
    d = detail("PostgreSQL")
    d["resource_inventory"][1]["purpose"] += "，不使用 SQLite 文件"
    assert all(assess(d).values())
    d["topology_graph"]["nodes"][3]["label"] = "SQLite"
    assert not assess(d)["BEpusdt topology agrees"]


@pytest.mark.parametrize(
    ("db", "notes", "conflict"),
    [
        ("SQLite", "不走同机 MySQL，不注入 POSTGRESQL_DSN", "POSTGRESQL_DSN=postgres://db"),
        ("PostgreSQL", "SQLite 文件不再使用", "SQLITE=/data/other.db"),
    ],
)
def test_explicit_selection_and_conflicting_settings(db, notes, conflict):
    d = detail(db)
    row = d["resource_inventory"][1]
    row["purpose"] = f"数据库类型：{db}，持久化卷，{notes}"
    assert all(assess(d).values())
    row["recommended_spec"] += " " + conflict
    assert not assess(d)["BEpusdt supported backend"]


def test_scoped_negation_does_not_hide_a_connection_in_the_next_clause():
    d = detail()
    row = d["resource_inventory"][1]
    row["purpose"] = "数据库类型：SQLite（独立于其他应用的 MySQL），挂载持久卷"
    assert all(assess(d).values())
    row["purpose"] += "，不连接外部 MySQL，连接同机 MySQL"
    assert not assess(d)["BEpusdt supported backend"]


def test_extra_invalid_edge_or_missing_link():
    d = detail()
    d["topology_graph"]["edges"].append({"source": "1", "target": "2"})
    assert not assess(d)["BEpusdt topology agrees"]
    d["topology_graph"]["edges"].clear()
    assert not assess(d)["BEpusdt topology agrees"]


def test_wrong_backup_and_ephemeral_storage():
    d = detail()
    d["resource_inventory"][1].update(purpose="SQLite", recommended_spec="仅备份 PostgreSQL")
    checks = assess(d)
    assert not checks["BEpusdt persistent data"]
    assert not checks["BEpusdt backup target"]


def test_guide_requires_runtime_evidence():
    content = "BEpusdt 只支持 SQLite 或 PostgreSQL，不支持 MySQL"

    def span(value):
        return [
            {
                "attributes": {
                    "gen_ai.span.kind": "LLM",
                    "gen_ai.input.messages": json.dumps([{"parts": [{"content": value}]}]),
                }
            }
        ]

    assert not guide_delivered(span(content), {})
    assert guide_delivered(span('<knowledge_search_results source="runtime">' + content), {})
