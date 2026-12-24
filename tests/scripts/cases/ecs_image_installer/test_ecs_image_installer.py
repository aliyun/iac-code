import copy

import pytest

from scripts.ci.cases.ecs_image_installer.scenario import check, options, parse, sources


@pytest.mark.parametrize(
    "filename, allowed, release",
    [("web.yaml", {"fixture-a", "fixture-c"}, "Ubuntu 24.04"), ("legacy.yaml", {"fixture-b"}, "CentOS 7")],
)
def test_commands_drive_choices_and_defaults(filename, allowed, release):
    original = parse(sources()[filename])
    assert options(original) == allowed
    assert not all(check(original, original, allowed).values())
    doc = copy.deepcopy(original)
    params = doc["Parameters"]["ImageId"]
    params.update(AllowedValues=sorted(allowed), Default=sorted(allowed)[-1], Description=release)
    assert all(check(original, doc, allowed).values())
    for k, v in (
        ("Default", "other"),
        ("Description", "Linux"),
        ("AllowedValues", []),
        ("AllowedValues", [*allowed, "unknown"]),
        ("AssociationProperty", ""),
    ):
        with_bad = copy.deepcopy(doc)
        with_bad["Parameters"]["ImageId"][k] = v
        assert not all(check(original, with_bad, allowed).values())
    doc["Resources"]["WebA"]["Properties"]["ImageId"] = params["Default"]
    assert not all(check(original, doc, allowed).values())


@pytest.mark.parametrize("result", [True, False])
def test_requires_both_compatibility_controls(result):
    with pytest.raises(ValueError):
        options(parse(sources()["web.yaml"]), lambda *_: result)


def test_dropping_second_compatible_image_and_changing_script_are_detected():
    original = parse(sources()["web.yaml"])
    doc = copy.deepcopy(original)
    doc["Parameters"]["ImageId"].update(AllowedValues=["fixture-a"], Default="fixture-a", Description="Ubuntu 24.04")
    doc["Resources"]["InstallNginx"]["Properties"]["CommandContent"] = "true"
    checks = check(original, doc, {"fixture-a", "fixture-c"})
    assert not checks["complete compatible set"]
    assert not checks["unchanged bindings and command"]


def test_unrecognized_install_script_is_not_accepted():
    original = parse(sources()["web.yaml"])
    original["Resources"]["InstallNginx"]["Properties"]["CommandContent"] = "echo apt-get install -y nginx"
    with pytest.raises(ValueError):
        options(original)
