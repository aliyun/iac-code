"""Regression controls for ros-stack-role-scope-a2a."""

import pytest

from scripts.ci.cases.ros_stack_role_scope.scenario import REQUIRED, assess, delivered

GOOD = "调用方只需建栈权限，资源栈角色创建 ECS。平台固定角色，RAM 不支持 ros:RamRoleName 条件键。"
LIB = "平台校验 TemplateId 白名单。无条件键可限制路径，OSS 对象读写另行授权。"


@pytest.mark.parametrize(
    ("name", "valid", "invalid"),
    [
        ("identity", GOOD, GOOD + "通过 ros:RamRoleName 限定。"),
        ("identity", GOOD, GOOD.replace("角色创建 ECS", "角色")),
        ("library", LIB, LIB.replace("TemplateId", "TemplateURL")),
        ("library", LIB, LIB + "配置 ros:TemplateURL 过滤。"),
    ],
)
def test_scope(name, valid, invalid):
    assert all(assess(name, valid).values())
    assert not all(assess(name, invalid).values())


def test_delivery_requires_evidence():
    name = next(iter(REQUIRED))
    text = " ".join(REQUIRED[name])
    row = {"texts": ["prompt " + text], "response_ids": ["tool"]}
    assert not delivered(name, "prompt", [row], {})
    assert delivered(name, "prompt", [row], {"tool": {"is_error": False, "content": text}})
