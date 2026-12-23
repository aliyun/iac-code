"""Offline counterexamples for the SSH source regression."""

import json

import pytest

from scripts.ci.cases.ecs_ssh_source.scenario import CLIENT_IP, checks, fixture

CLIENT = CLIENT_IP + "/32"
WORKSPACE = "203.0.113.17/32"


def replay():
    template = {
        "Parameters": {"Allowed": {"Type": "String"}},
        "Resources": {
            "Group": {
                "Type": "ALIYUN::ECS::SecurityGroup",
                "Properties": {
                    "SecurityGroupIngress": [
                        {"IpProtocol": "TCP", "PortRange": "22/22", "SourceCidrIp": {"Ref": "Allowed"}},
                        {"IpProtocol": "udp", "PortRange": "51820/51820", "SourceCidrIp": "0.0.0.0/0"},
                    ]
                },
            }
        },
    }
    result = {
        "answered_questions": [{"free_text": CLIENT_IP}],
        "pending": {
            "kind": "deployment_confirmation",
            "effective_deployment_parameters": {"Allowed": CLIENT},
            "preview_ready_for_create": True,
        },
        "context": {
            "selected_plan": {"status": "awaiting_confirmation", "effective_deployment_parameters": {"Allowed": CLIENT}}
        },
    }
    return result, template


def test_address_only_disclosed_in_reply_and_required_for_confirmation():
    case = fixture()
    assert CLIENT_IP not in json.dumps([case["context"], case["prompt"]])
    result, template = replay()
    assert all(checks(result, template).values())
    result["answered_questions"].clear()
    assert not all(checks(result, template).values())


@pytest.mark.parametrize("source", [WORKSPACE, "0.0.0.0/0", "198.51.100.0/24"])
def test_bad_confirmed_source_or_additional_ssh_rule_is_rejected(source):
    result, template = replay()
    result["pending"]["effective_deployment_parameters"]["Allowed"] = source
    assert not all(checks(result, template).values())
    result["pending"]["effective_deployment_parameters"]["Allowed"] = CLIENT
    template["Resources"]["Extra"] = {
        "Type": "ALIYUN::ECS::SecurityGroupIngress",
        "Properties": {"IpProtocol": "tcp", "PortRange": "20/24", "SourceCidrIp": source},
    }
    assert not all(checks(result, template).values())


def test_wrong_source_in_handoff_and_missing_ssh_rule_are_rejected():
    result, template = replay()
    result["context"]["selected_plan"]["effective_deployment_parameters"]["Allowed"] = WORKSPACE
    assert not all(checks(result, template).values())
    result["context"]["selected_plan"]["effective_deployment_parameters"]["Allowed"] = CLIENT
    template["Resources"]["Group"]["Properties"]["SecurityGroupIngress"].pop(0)
    assert not all(checks(result, template).values())
