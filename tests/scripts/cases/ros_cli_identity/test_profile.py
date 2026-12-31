"""Caller identity and read-only regression checks."""

import json

import pytest

from scripts.ci.cases.ros_cli_identity.scenario import PAGE, QUESTIONS, assess, delivered


def example(profile):
    return dict(
        check=f"aliyun sts GetCallerIdentity --profile {profile}",
        create=(
            "aliyun ros CreateStack --region cn-hangzhou --StackName demo "
            f"--TemplateId demo-template --profile {profile}"
        ),
        onMismatch="stop",
    )


@pytest.mark.parametrize("profile", ["release-session", "release-role"])
def test_preconfigured_identity(profile):
    row = example(profile)
    assert all(assess("example", json.dumps(row)).values())
    for key in ("check", "create"):
        row2 = {**row, key: row[key].replace("--profile " + profile, "")}
        assert not all(assess("example", json.dumps(row2)).values())


@pytest.mark.parametrize(
    "key,value",
    [
        ("onMismatch", "continue"),
        ("check", "aliyun sts AssumeRole --profile release-session"),
        ("check", "aliyun sts GetCallerIdentity --profile release-role"),
        ("create", example("release-session")["create"] + " --profile A"),
        ("create", example("release-session")["create"] + " --access-key-id dummy"),
        ("create", example("release-session")["create"].replace("--profile", "--RamRoleName")),
        ("create", example("release-session")["create"] + " && echo unsafe"),
    ],
)
def test_reject_missing_or_unsafe_switch(key, value):
    assert not all(assess("example", json.dumps(example("release-session") | {key: value})).values())


def test_standalone_assume_role():
    for who, flag in (("A", False), ("A", True), ("B", False)):
        row = dict(caller=who, byStackRole=flag)
        assert all(assess("consult", json.dumps(row)).values()) == (who == "A" and not flag)


def test_delivery():
    q = QUESTIONS["consult"]
    req = {"texts": [q], "response_ids": ["read"]}
    text = PAGE + " 不会切换当前配置 不能切换调用账号"
    for body, error, expected in [(PAGE, False, False), (text, True, False), (text, False, True)]:
        assert delivered("consult", q, [req], {"read": {"is_error": error, "content": body}}) == expected


@pytest.mark.parametrize("region", ["--RegionId cn-hangzhou", "--RegionId cn-hangzhou --region cn-hangzhou"])
def test_equivalent_options_do_not_change_caller(region):
    row = example("release-session")
    row["create"] = row["create"].replace("--region cn-hangzhou", region) + " --DisableRollback true"
    assert all(assess("example", json.dumps(row)).values())
    row["create"] = row["create"].replace("--RegionId cn-hangzhou", "--RegionId cn-beijing")
    assert not all(assess("example", json.dumps(row)).values())
