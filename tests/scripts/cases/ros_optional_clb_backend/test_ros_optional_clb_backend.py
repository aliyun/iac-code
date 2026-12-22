from collections import Counter

import pytest

from scripts.ci.cases.ros_optional_clb_backend.scenario import (
    SOURCE,
    check_template,
    parse,
    selected_members,
    validate,
)

DIRECT = "HasExisting: {Fn::Not: {Fn::Equals: [!Ref ExistingId, '']}}"


def sample(condition=DIRECT):
    return (
        SOURCE.read_text(encoding="utf-8")
        .replace("Conditions: {}", "Conditions:\n  " + condition)
        .replace(
            "BackendServers: []",
            """BackendServers:
        Fn::If:
          - HasExisting
          - - {ServerId: !Ref ExistingId, Weight: 100}
            - {ServerId: !Ref WebServer, Weight: 100}
          - - {ServerId: !Ref WebServer, Weight: 100}""",
        )
    )


@pytest.mark.parametrize(
    "condition",
    [
        DIRECT,
        "Empty: !Equals [!Ref ExistingId, '']\n  HasExisting: {Fn::Not: Empty}",
        "Empty: !Equals [!Ref ExistingId, '']\n  HasExisting: !Not [Empty]",
    ],
)
def test_supported_negations(condition, tmp_path):
    path = tmp_path / "web.yaml"
    path.write_text(sample(condition), encoding="utf-8")
    assert all(check_template(path).values())


def test_list_of_booleans_silently_loses_the_existing_server(tmp_path):
    path = tmp_path / "web.yaml"
    source = sample("HasExisting: !Not [!Equals [!Ref ExistingId, '']]")
    path.write_text(source, encoding="utf-8")
    doc = parse(source)
    assert not validate(doc, "old-node").has_errors
    for value in ("", "old-node"):
        assert selected_members(doc, value) == Counter([("new-node", "100")])
    result = check_template(path)
    assert result["empty"] and not result["i-synthetic-a"]


@pytest.mark.parametrize(
    "old,new",
    [
        ("!Ref ExistingId, Weight: 100", "!Ref ExistingId, Weight: 50"),
        ("!Ref ExistingId, Weight: 100", "!Ref WebServer, Weight: 100"),
        ("AllocatePublicIP: false", "AllocatePublicIP: true"),
        ("!Ref ExistingId, Weight: 100", "i-synthetic-a, Weight: 100"),
    ],
)
def test_incorrect_members_or_side_effects(old, new, tmp_path):
    path = tmp_path / "web.yaml"
    path.write_text(sample().replace(old, new), encoding="utf-8")
    assert not all(check_template(path).values())
