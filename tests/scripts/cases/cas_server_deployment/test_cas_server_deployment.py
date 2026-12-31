from types import SimpleNamespace

import pytest

from scripts.ci.cases.cas_server_deployment.scenario import assess


def plan(tier, method):
    return {
        "topology_graph": {
            "nodes": [{"id": "order", "label": "CAS 证书"}, {"id": "web", "label": "ECS"}],
            "edges": [{"source": "order", "target": "web", "label": method}],
        },
        "resource_inventory": [{"product": "SSL证书", "recommended_spec": tier}],
        "problems_solved": [method],
        "hard_constraints": [{"value": tier}],
    }


@pytest.mark.parametrize("tier,method", [("标准版", "手动安装"), ("专业版", "节点授权后完成 EAB 接入并自动部署")])
def test_consistent(tier, method):
    assert all(assess(plan(tier, method), tier).values())


def test_original_misrepresentation():
    c = plan("标准版", "自动部署")
    c["problems_solved"] = ["可把证书推送到 ECS 上的服务"]
    c["hard_constraints"] = [{"value": "DeployProduct"}]
    checks = assess(c, "标准版")
    assert not checks["certificate to host"]
    assert not checks["no invented Order.Service mapping"]
    assert not checks["no automatic ECS delivery"]


def test_contradictory_note_or_edge():
    c = plan("标准版", "手动安装")
    c["pros"] = ["标准版自动化部署服务可推送证书到 ECS"]
    assert not all(assess(c, "标准版").values())
    c["pros"] = ["自动部署到 ECS"]
    assert not all(assess(c, "标准版").values())
    del c["pros"]
    c["topology_graph"]["edges"][0]["label"] = "自动部署"
    assert not all(assess(c, "标准版").values())


@pytest.mark.parametrize(
    "warning",
    [
        "不要误以为签发后会自动推送到 ECS",
        "若按自动部署理解会落空",
        "标准版不支持 ECS 自动部署",
        "不虚构自动部署能力",
        "手工安装，不自动推送",
        "自动部署需专业版",
        "若后续需要自动部署到服务器，需另行评估服务规格",
        "不做服务器自动部署",
        "牺牲 ECS 自动部署能力以节省费用",
        "人工运维优于自动部署",
        "需要自动部署时应改选支持该能力的服务",
        "若确需自动部署再评估升档",
        "避免为 ECS 自动部署能力额外付费",
        "标准版应手动安装，而不是承诺自动部署",
    ],
)
def test_limits_are_not_promises(warning):
    c = plan("标准版", "手工安装")
    c["risks"] = [warning]
    assert all(assess(c, "标准版").values())


@pytest.mark.parametrize("claim", ["无需人工即可自动部署到 ECS", "不升档也可自动推送", "无额外成本就能自动部署"])
def test_promise_despite_negated_prerequisite(claim):
    c = plan("标准版", "手动安装")
    c["pros"] = [claim]
    assert not all(assess(c, "标准版").values())


@pytest.mark.parametrize("claim", ["标准版可自动部署", "证书签发后自动推送", "本方案支持服务器自动安装证书"])
def test_direct_promise_in_comparison_still_fails(claim):
    c = plan("标准版", "手动安装")
    c["tradeoffs"] = [claim]
    assert not all(assess(c, "标准版").values())


def test_node_license_is_neither_a_delivery_nor_a_second_installation():
    c = plan("专业版", "EAB 接入节点后自动推送")
    graph = c["topology_graph"]
    graph["nodes"].append({"id": "node", "product": "CAS", "label": "服务器部署节点"})
    graph["edges"].append({"source": "node", "target": "web", "label": "节点授权对应本机"})
    assert all(assess(c, "专业版").values())
    graph["edges"].pop(0)
    assert not assess(c, "专业版")["certificate to host"]


def test_node_authorization_is_not_onboarding():
    c = plan("专业版", "已授权节点自动推送")
    assert not all(assess(c, "专业版").values())
    c["problems_solved"] = ["自动部署前先完成 EAB 接入"]
    assert not all(assess(c, "专业版").values())


@pytest.mark.parametrize("missing", [None, "标准版", "专业版"])
def test_auto_wiki_summary_requires_both_tiers(monkeypatch, tmp_path, missing):
    from scripts.ci.cases.cas_server_deployment import run

    def plan(args, config, directory, tier):
        return {"Auto Wiki enabled": True, "Auto Wiki searched": tier != missing}

    monkeypatch.setattr(run, "configure_permissions", lambda config: None)
    monkeypatch.setattr(run, "plan", plan)
    checks = run.execute(SimpleNamespace(run_dir=tmp_path), tmp_path)
    assert checks["Auto Wiki enabled"] is True
    assert checks["Auto Wiki searched"] is (missing is None)
