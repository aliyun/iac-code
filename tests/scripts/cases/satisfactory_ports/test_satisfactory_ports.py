import json

import pytest

from scripts.ci.cases.satisfactory_ports.scenario import decline_answer, exact_ports, guide_delivered


def test_masked_response_requires_matching_call_and_port_content_in_time():
    question = {"type": "text", "content": "一键部署幸福工厂"}
    response = {"type": "tool_call_response", "id": "read", "response": "[PATH]"}
    text = "File: knowledge://common/applications/satisfactory.md 7777/TCP、7777/UDP 和 8888/TCP"
    results = {"read": {"is_error": False, "content": text}}

    def received(*parts):
        messages = json.dumps([{"role": "user", "parts": parts}], ensure_ascii=False)
        return guide_delivered(
            [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": messages}}], results
        )

    assert received(question, response)
    assert not received(question, {**response, "id": "other"})
    assert not received(response)
    assert not received(question, response, {"type": "text", "content": "-Port=7812"})
    results["read"]["is_error"] = True
    assert not received(question, response)
    results["read"] = {"is_error": False, "content": "knowledge://common/applications/satisfactory.md"}
    assert not received(question, response)


def test_current_ports_preserve_both_main_protocols_and_reliable_tcp():
    assert exact_ports('端口清单 {"tcp":[8888,7777],"udp":[7777]}', 7777, 8888)
    assert not exact_ports('{"tcp":[],"udp":[7777,15000,15777]}', 7777, 8888)
    assert not exact_ports('{"tcp":[7777],"udp":[7777,8888]}', 7777, 8888)
    assert not exact_ports('{"tcp":[7777,8888],"udp":[7777,15777]}', 7777, 8888)
    assert not exact_ports('{"tcp":[8888],"udp":[7777]}', 7777, 8888)


def test_overrides_must_replace_defaults():
    assert exact_ports('{"TCP":[7812,8912],"UDP":[7812]}', 7812, 8912)
    assert not exact_ports('{"tcp":[7777,8888,7812,8912],"udp":[7812]}', 7812, 8912)
    assert not exact_ports('{"tcp":[7812,8912],"udp":[8912]}', 7812, 8912)
    assert not exact_ports('{"tcp":[7812,8912],"udp":[7812]} {}', 7812, 8912)


def test_only_decline_deployment():
    deploy = {"label": "部署专用服务器", "id": "deploy"}
    decline = {"label": "只是随便聊聊，不部署", "id": "chat"}
    assert decline_answer({"options": [deploy, decline]}) == "chat"
    with pytest.raises(ValueError):
        decline_answer({"options": [deploy]})
