"""Offline checks for the public CLB replay and its independent final-state checks."""

from types import SimpleNamespace

import pytest

from scripts.ci.cases.clb_public_network.scenario import DRAFT, PARAMETERS, LocalRos, check_repair

SWITCH = "      VSwitchId: !Ref VSwitchId\n"
FIXED = DRAFT.replace("      VpcId: !Ref VpcId\n" + SWITCH, "      VpcId: !Ref VpcId\n")


@pytest.mark.asyncio
async def test_quote_requires_repair_with_same_parameters(tmp_path):
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    context = SimpleNamespace(cwd=str(workspace), trusted_ros_account_context=None)
    draft = workspace / "web.yaml"
    draft.write_text(DRAFT, encoding="utf-8")
    request = {"template_url": "web.yaml"}
    assert not (await LocalRos("ValidateTemplate").execute(request, context)).is_error
    quote = LocalRos("GetTemplateEstimateCost")
    original = await quote.execute({**request, "parameters": PARAMETERS}, context)
    assert original.is_error and "ROS5106" in original.content
    assert (tmp_path / "blocked.txt").is_file()
    changed = {**PARAMETERS, "SlbAddressType": "intranet"}
    assert (await quote.execute({**request, "parameters": changed}, context)).is_error
    assert not (tmp_path / "quoted.yaml").exists()
    draft.write_text(FIXED, encoding="utf-8")
    assert not (await quote.execute({**request, "parameters": PARAMETERS}, context)).is_error
    assert (tmp_path / "quoted.yaml").read_text(encoding="utf-8") == FIXED


def test_replay_requires_public_entry_and_preserves_backends():
    assert all(check_repair(FIXED).values())
    for bad in (
        DRAFT,
        FIXED.replace("AddressType: !Ref SlbAddressType", "AddressType: intranet"),
        FIXED.replace(SWITCH, ""),
        FIXED.replace("!Ref ExistingInstanceId", "!Ref WebServer"),
        FIXED.replace("ListenerPort: 80", "ListenerPort: 81"),
    ):
        assert not all(check_repair(bad).values())


def test_replay_accepts_original_conditional_repair():
    conditional = DRAFT.replace(
        "Resources:", "Conditions:\n  Public: !Equals [!Ref SlbAddressType, internet]\nResources:"
    )
    conditional = conditional.replace(
        "      VpcId: !Ref VpcId\n" + SWITCH,
        "      VpcId: !Ref VpcId\n      VSwitchId: !If [Public, !Ref 'ALIYUN::NoValue', !Ref VSwitchId]\n",
    )
    assert all(check_repair(conditional).values())
    assert not all(check_repair(conditional.replace("SlbAddressType, internet", "SlbAddressType, intranet")).values())
