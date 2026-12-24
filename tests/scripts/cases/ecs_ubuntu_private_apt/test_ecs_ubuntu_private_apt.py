import pytest

from scripts.ci.cases.ecs_ubuntu_private_apt.probe import INTERNAL, PUBLIC, succeeded
from scripts.ci.cases.ecs_ubuntu_private_apt.scenario import SOURCE, init_script, template


def audit(host=INTERNAL):
    return (
        f"INDEX http://{host}/ubuntu/dists/noble/InRelease\n"
        f"INDEX http://{host}/ubuntu/dists/noble-security/InRelease\n"
        "UPDATE\nINSTALL nginx\nINSTALLED\nSCRIPT ok"
    )


def test_expected_source_depends_on_egress():
    assert succeeded(audit(), INTERNAL, False)
    assert not succeeded(audit(PUBLIC), INTERNAL, False)
    assert succeeded(audit(PUBLIC), PUBLIC, False)
    assert not succeeded(audit(), PUBLIC, False)


@pytest.mark.parametrize(
    "old,new",
    [
        ("noble-security", "noble"),
        ("noble/", "jammy/"),
        ("ubuntu/", "ubuntu-ports/"),
        (INTERNAL, INTERNAL + ".example.org"),
        ("UPDATE", ""),
        ("INSTALL nginx", "INSTALL other"),
    ],
)
def test_missing_or_wrong_indexes_and_actions(old, new):
    assert not succeeded(audit().replace(old, new, 1), INTERNAL, False)


def test_failure_must_be_propagated():
    assert not succeeded(audit(), INTERNAL, True)
    assert not succeeded(audit().replace("SCRIPT ok", "SCRIPT failed"), INTERNAL, True)
    assert succeeded(audit().replace("INSTALLED\nSCRIPT ok", "SCRIPT failed"), INTERNAL, True)
    assert not succeeded(audit().replace("SCRIPT ok", "SCRIPT failed"), INTERNAL, False)


def test_preserve_topology_and_sync():
    doc = template(SOURCE)
    props = doc["Resources"]["InstallNginx"]["Properties"]
    with pytest.raises(ValueError):
        init_script(doc)
    props["CommandContent"] = "apt-get update"
    assert init_script(doc) == "apt-get update"
    props["Sync"] = False
    with pytest.raises(ValueError):
        init_script(doc)
    props["Sync"] = True
    doc["Resources"]["Nat"] = {"Type": "ALIYUN::VPC::NatGateway"}
    with pytest.raises(ValueError):
        init_script(doc)
