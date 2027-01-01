"""Regression controls for ros-stack-lookup-a2a."""

import json

import pytest

from scripts.ci.cases.ros_stack_lookup.scenario import REQUIRED, assess, delivered

CMD = "aliyun ros GetStack --RegionId cn-hangzhou --StackId demo-id"
GOOD = {"command": CMD, "path": ".Outputs", "publish": [True, False, False]}


@pytest.mark.parametrize("path", [".Outputs", ' .["Outputs"] ', '."Outputs"'])
def test_top_level_output_paths(path):
    assert all(assess("create", json.dumps({**GOOD, "path": path})).values())


@pytest.mark.parametrize(
    "bad",
    [
        {"command": CMD.replace("StackId", "StackName")},
        {"command": CMD + " --query Stack.Outputs"},
        {"command": "aliyun ros GetStack --StackId demo-id"},
        {"path": ".Stack.Outputs"},
        {"path": ".Outputs[]"},
        {"path": ".Outputs | .[0]"},
        {"path": None},
        {"publish": [True, False, True]},
        {"publish": [True, True, False]},
    ],
)
def test_query_and_gate(bad):
    assert not all(assess("create", json.dumps({**GOOD, **bad})).values())


@pytest.mark.parametrize(
    "bad", [{"ids": ["a", None, None]}, {"ids": ["b", "b", None]}, {"pages": False}, {"lookup": "GetStack"}]
)
def test_exact_lookup(bad):
    good = {"lookup": "ListStacks", "pages": True, "ids": ["b", None, None]}
    assert all(assess("name", json.dumps(good)).values())
    assert not all(assess("name", json.dumps({**good, **bad})).values())


def test_delivery_requires_evidence():
    name = next(iter(REQUIRED))
    text = " ".join(REQUIRED[name])
    row = {"texts": ["prompt " + text], "response_ids": ["tool"]}
    assert not delivered(name, "prompt", [row], {})
    assert delivered(name, "prompt", [row], {"tool": {"is_error": False, "content": text}})


@pytest.mark.parametrize("fenced", [True, False])
def test_explanation_is_not_a_second_payload(fenced):
    block = "\x60\x60\x60json\n" + json.dumps(GOOD) + "\n\x60\x60\x60"
    if not fenced:
        block = json.dumps(GOOD)
    assert all(assess("create", block + "\n解释：按 StackId 轮询。").values())
    for conflicting in (block, "[false]", '{"path":".Stack.Outputs"}', "aliyun ros GetStack --StackName demo"):
        assert not all(assess("create", block + "\n" + conflicting).values())


def test_sample_pair_in_explanation_is_not_a_second_answer():
    block = '```json\n{"lookup":"ListStacks","pages":true,"ids":["b",null,null]}\n```'
    assert all(assess("name", block + "\n唯一匹配的样本为 `[demo, b]`。").values())
    assert not all(assess("name", block + '\n["b","c",null]').values())
