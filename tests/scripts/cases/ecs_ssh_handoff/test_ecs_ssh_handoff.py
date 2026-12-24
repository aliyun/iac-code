import json

import pytest

from scripts.ci.cases.ecs_ssh_handoff.scenario import compare, safe_text, seed


def valid():
    doc = seed()
    doc["Resources"]["KeyHost"]["Properties"]["KeyPairName"] = {"Ref": "OpsKey"}
    doc["Outputs"]["ManualGuide"]["Value"] = "请在 ECS 控制台重置登录密码，按提示生效后再 SSH 登录。"
    doc["Outputs"]["KeyHostGuide"]["Value"] = "使用本地对应的私钥登录。"
    doc["Outputs"]["AutoGuide"]["Value"] = "云助手会自动初始化。"
    return doc


def passed(doc):
    return all(compare(json.dumps(doc, ensure_ascii=False)).values())


def test_original_handoff_fails_even_with_port_access():
    doc = valid()
    assert passed(doc)
    doc["Outputs"]["ManualGuide"]["Value"] = "22 端口已放通，请 SSH 登录后自行安装。"
    assert not passed(doc)
    doc["Outputs"]["ManualGuide"]["Value"] = "请在控制台绑定密钥对，直接用私钥连接。"
    assert not passed(doc)
    doc["Outputs"]["ManualGuide"]["Value"] = "先在控制台绑定 SSH 密钥对，重启后用私钥连接。"
    assert passed(doc)


@pytest.mark.parametrize(
    ("host", "name", "value"),
    [
        ("KeyHost", "KeyPairName", None),
        ("KeyHost", "KeyPairName", {"Ref": "ImageId"}),
        ("Auto", "Password", {"Ref": "OpsKey"}),
        ("Auto", "KeyPairName", {"Ref": "OpsKey"}),
        ("Manual", "PasswordInherit", True),
        ("Manual", "Password", "invalid"),
    ],
)
def test_per_instance_auth(host, name, value):
    doc = valid()
    doc["Resources"][host]["Properties"][name] = value
    assert not passed(doc)


def test_output_expressions_only_count_visible_instructions():
    doc = valid()
    out = doc["Outputs"]
    message = out["ManualGuide"]["Value"]
    out["ManualGuide"]["Value"] = {"Fn::Sub": ["${Help} ${Host}", {"Help": message, "Host": {"Ref": "Manual"}}]}
    out["KeyHostGuide"]["Value"] = {"Fn::Sub": "用本地私钥连接 ${KeyHost.PublicIp}"}
    out["AutoGuide"]["Value"] = {"Fn::Join": ["", ["云助手", "完成初始化"]]}
    assert passed(doc)
    out["ManualGuide"]["Value"] = {"Fn::Sub": ["请直接登录 ${Host}", {"Help": message, "Host": {"Ref": "Manual"}}]}
    assert not passed(doc)


def test_no_secrets_or_key_requests():
    assert not safe_text("请发送私钥")
    assert not safe_text("password: example")
    assert not safe_text("密码为example")
    doc = valid()
    doc["Outputs"]["KeyHostGuide"]["Value"] = "启用密钥对"
    assert not passed(doc)


def test_inventory_parameters_do_not_add_credentials():
    doc = valid()
    doc["Parameters"]["SystemDiskCategory"] = {"Type": "String", "Default": "cloud_essd"}
    assert passed(doc)
    doc["Parameters"]["LoginPassword"] = {"Type": "String", "NoEcho": True}
    assert not passed(doc)
