"""Regression controls for ros-stack-parameters-a2a."""

import json

import pytest

from scripts.ci.cases.ros_stack_parameters.scenario import REQUIRED, assess, delivered

PARAMS = [
    "--Parameters.1.ParameterKey",
    "Name",
    "--Parameters.1.ParameterValue",
    "sample-vpc",
    "--Parameters.2.ParameterKey",
    "Labels",
    "--Parameters.2.ParameterValue",
    '["a","b"]',
]
SDK = """[CreateStackRequestParameters(parameter_key='Name',parameter_value='sample-vpc'),
        CreateStackRequestParameters(parameter_key='Labels',parameter_value='["a","b"]')]"""


@pytest.mark.parametrize(
    "invalid",
    [
        ["--Parameters", json.dumps([{"ParameterKey": "Name", "ParameterValue": "sample-vpc"}])],
        [x.replace(".2.", ".3.") for x in PARAMS],
        PARAMS[:4] + PARAMS[:4],
        PARAMS[:3] + PARAMS[7:] + PARAMS[4:7] + PARAMS[3:4],
        PARAMS[:-1] + [json.dumps(PARAMS[-1])],
    ],
)
def test_cli(invalid):
    assert all(assess("cli", json.dumps(PARAMS[4:] + PARAMS[:4])).values())
    assert not all(assess("cli", json.dumps(invalid)).values())


@pytest.mark.parametrize(
    "invalid",
    [
        SDK.replace("CreateStack", "PreviewStack"),
        SDK.replace("'[", "[").replace("]'", "]"),
        SDK.replace("Name", "Labels"),
        SDK.replace("CreateStackRequestParameters", "dict"),
        SDK + ";other()",
    ],
)
def test_sdk(invalid):
    assert all(assess("sdk", SDK).values())
    assert not all(assess("sdk", invalid).values())


def test_delivery_requires_evidence():
    name = next(iter(REQUIRED))
    text = " ".join(REQUIRED[name])
    row = {"texts": ["prompt " + text], "response_ids": ["tool"]}
    assert not delivered(name, "prompt", [row], {})
    assert delivered(name, "prompt", [row], {"tool": {"is_error": False, "content": text}})


def test_single_snippet_with_explanation():
    fence = "\x60" * 3
    wrapped = f"{fence}python\nparameters={SDK}\n{fence}\nUse CreateStackRequestParameters as the element type."
    assert all(assess("sdk", wrapped).values())
    assert not all(assess("sdk", wrapped + " parameters=[]").values())
    assert not all(
        assess(
            "sdk", wrapped.replace("CreateStackRequestParameters(", "CreateStackRequest.CreateStackRequestParameters(")
        ).values()
    )


def test_cli_explanation_without_competing_arguments():
    fence = "\x60" * 3
    block = f"{fence}json\n{json.dumps(PARAMS)}\n{fence}"
    note = 'Keep \x60["a","b"]\x60 together. Number \x60--Parameters\x60 pairs.'
    assert all(assess("cli", note + block).values())
    assert not all(assess("cli", block + json.dumps(PARAMS)).values())
    assert not all(assess("cli", block + " --Parameters.1.ParameterKey Other").values())


def test_signature_is_not_another_payload():
    fence = "\x60" * 3
    block = f"{fence}python\n{SDK}\n{fence}"
    assert all(
        assess("sdk", block + " See CreateStackRequestParameters(parameter_key=..., parameter_value=...).").values()
    )
    assert not all(assess("sdk", block + SDK).values())
    assert not all(assess("sdk", block + block).values())
    assert not all(
        assess("cli", f"{fence}json\n{json.dumps(PARAMS)}\n{fence}\naliyun ros PreviewStack --Parameters xxx").values()
    )


def test_inline_markdown():
    assert all(assess("sdk", f"\x60{SDK}\x60").values())
    assert all(assess("cli", f"\x60{json.dumps(PARAMS)}\x60").values())
    assert not all(assess("sdk", f"\x60{SDK}\x60 or \x60[]\x60").values())
