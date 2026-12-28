"""Regression controls for ros-stack-concurrency-a2a."""

import pytest

from scripts.ci.cases.ros_stack_concurrency.scenario import REQUIRED, assess, delivered

RETRY = "重试时业务参数不变，复用 ClientToken。下一次变更生成新令牌。"
LOCK = "要加锁，按账号、地域和资源栈加锁，进入终态才释放。"


@pytest.mark.parametrize(
    ("kind", "answer", "bad"),
    [
        ("retry", RETRY, RETRY.replace("复用", "重新生成").replace("重试时业务参数不变，", "重试时")),
        ("retry", RETRY, "只要业务参数不变，复用原令牌。"),
        ("lock", LOCK, LOCK.replace("要加锁", "不用加锁")),
        ("lock", LOCK, LOCK.replace("进入终态才", "请求返回就")),
        ("lock", LOCK, LOCK.replace("账号、地域和资源栈", "构建号")),
    ],
)
def test_advice(kind, answer, bad):
    assert all(assess(kind, answer).values())
    assert not all(assess(kind, bad).values())


def test_delivery_requires_evidence():
    name = next(iter(REQUIRED))
    text = " ".join(REQUIRED[name])
    row = {"texts": ["prompt " + text], "response_ids": ["tool"]}
    assert not delivered(name, "prompt", [row], {})
    assert delivered(name, "prompt", [row], {"tool": {"is_error": False, "content": text}})


def test_warn_against_early_unlock():
    assert all(assess("lock", LOCK + "不能在请求返回后就释放。").values())
    assert not all(assess("lock", LOCK + "请求返回就释放。").values())
    assert not all(assess("retry", "业务参数不变，每次都生成新令牌。").values())
