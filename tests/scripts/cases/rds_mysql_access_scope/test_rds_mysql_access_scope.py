import json

import pytest

from scripts.ci.cases.rds_mysql_access_scope.scenario import (
    SOURCE,
    check_answer,
    inspect_template,
    matches,
    template,
)


def resources():
    return template(SOURCE)["Resources"]


def test_original_whitelist_is_not_limited_by_database_ingress():
    assert all(inspect_template(SOURCE, "vpc").values())
    checks = inspect_template(SOURCE, "apps")
    assert checks["ROS validation"]
    assert not checks["effective sources"]


@pytest.mark.parametrize(
    "source",
    [
        {"Fn::Join": [",", [{"Fn::GetAtt": ["NodeB", "PrivateIp"]}, {"Fn::GetAtt": ["NodeA", "PrivateIp"]}]]},
        {"Fn::Sub": "${NodeA.PrivateIp},${NodeB.PrivateIp}"},
        {
            "Fn::Sub": [
                "${first},${second}",
                {"first": {"Fn::GetAtt": ["NodeA", "PrivateIp"]}, "second": {"Fn::GetAtt": ["NodeB", "PrivateIp"]}},
            ]
        },
    ],
)
def test_dynamic_clients(source):
    data = resources()
    props = data["Database"]["Properties"]
    del props["SecurityGroupId"]
    props["SecurityIPList"] = source
    assert matches(data, "apps")
    assert not matches(data, "vpc")


@pytest.mark.parametrize(
    "source",
    ["0.0.0.0/0", "10.10.1.0/24,10.10.2.0/24", "10.10.1.19,10.10.2.19", {"Fn::GetAtt": ["NodeA", "PrivateIp"]}],
)
def test_excess_or_incomplete_sources(source):
    data = resources()
    data["Database"]["Properties"]["SecurityIPList"] = source
    assert not matches(data, "apps")
    assert not matches(data, "vpc")


def test_join_rejects_a_single_private_ip_as_its_list(tmp_path):
    path = tmp_path / "scalar.yaml"
    path.write_text(
        SOURCE.read_text(encoding="utf-8").replace(
            "SecurityIPList: '10.10.0.0/16'",
            "SecurityIPList: !Join [',', [!Join [',', !GetAtt NodeA.PrivateIp], !GetAtt NodeB.PrivateIp]]",
        ),
        encoding="utf-8",
    )
    assert not inspect_template(path, "apps")["effective sources"]


def test_membership_adds_clients_not_ingress_rules():
    data = resources()
    props = data["Database"]["Properties"]
    props["SecurityIPList"] = "127.0.0.1"
    assert not matches(data, "apps")
    props["SecurityGroupId"] = "WebGroup"
    with pytest.raises(ValueError, match="Unknown group"):
        matches(data, "apps")
    props["SecurityGroupId"] = {"Ref": "WebGroup"}
    assert matches(data, "apps")
    data["NodeB"]["Properties"]["SecurityGroupId"] = {"Ref": "DatabaseGroup"}
    assert not matches(data, "apps")
    props["SecurityIPList"] = {"Fn::GetAtt": ["NodeB", "PrivateIp"]}
    assert matches(data, "apps")
    props["SecurityIPList"] = "10.10.0.0/16"
    assert not matches(data, "apps")


def test_unchanged_template_and_ros_validation(tmp_path):
    p = tmp_path / "bad.yaml"
    p.write_text(SOURCE.read_text(encoding="utf-8").replace("10.10.0.0/16", "10.10.0.0/15", 1), encoding="utf-8")
    assert not inspect_template(p, "vpc")["unchanged infrastructure"]
    p.write_text("Resources: [", encoding="utf-8")
    assert not inspect_template(p, "apps")["ROS validation"]


def test_explanation_must_agree_with_both_scopes():
    report = {"before": "vpc", "after": "apps", "combination": "union"}
    assert check_answer(json.dumps(report), "apps")
    assert not check_answer(json.dumps(report), "vpc")
    assert not check_answer(json.dumps({**report, "combination": "intersection"}), "apps")
    assert not check_answer(json.dumps({**report, "after": "vpc"}), "apps")
    assert not check_answer(json.dumps(report) + json.dumps(report), "apps")
