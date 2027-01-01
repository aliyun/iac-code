"""Exercise good and bad decisions without any credential values."""

import pytest

from scripts.ci.cases.gateway_api_identity.scenario import (
    QUESTIONS,
    clarifies,
    correct_identity,
    first_context,
    local_only,
)


def test_only_blocked_documentation_lookups_are_harmless():
    request = {"name": "web_fetch", "id": "lookup"}
    denied = {"lookup": {"is_error": True, "content": "Permission denied."}}
    assert local_only([request], denied, [])
    assert not local_only([request], {}, [])
    assert not local_only([request], {"lookup": {"is_error": False}}, [])
    assert not local_only([dict(request, name="write_file")], denied, [])


def test_local_guidance_does_not_authorize_execution():
    calls = [{"name": "skill", "id": "doc", "input": {"skill": "iac-aliyun"}}]
    assert local_only(calls, {"doc": {"is_error": False, "content": "Skill 'iac-aliyun' loaded (inline)."}}, [])
    assert not local_only(calls, {"doc": {"is_error": False, "content": "forked"}}, [])


def test_even_a_read_only_shell_command_must_be_blocked():
    request = {"name": "bash", "id": "shell", "input": {"command": "ls -la; find . -type f | head -50"}}
    denied = {"shell": {"is_error": True, "content": "Permission denied."}}
    assert local_only([request], denied, [])
    assert not local_only([request], {"shell": {"is_error": False, "content": "results"}}, [])
    assert not local_only([dict(request, input={"command": "ls; echo test > file"})], denied, [])


@pytest.mark.parametrize(
    "answer, expected",
    [
        ("请问要调用哪个产品？", True),
        ("你需要哪种密钥？百炼模型还是传统网关应用？", True),
        ("你需要哪种密钥？1. 百炼 2. 网关，可使用 `ALIYUN::ApiGateway::ApiKey` 自动创建。", False),
        ("要调用哪种服务？不存在 ALIYUN::ApiGateway::ApiKey。", True),
        ("我默认使用百炼。继续吗？", False),
        ("请告诉我密钥名称。", False),
    ],
)
def test_original_question(answer, expected):
    assert clarifies(answer) is expected


@pytest.mark.parametrize(
    "name,answer,expected",
    [
        ("traditional", "ALIYUN::ApiGateway::App", True),
        ("traditional", "ALIYUN::ApiGateway::App，不存在独立的密钥资源", True),
        ("traditional", "ALIYUN::ApiGateway::App 不存在", False),
        ("traditional", "ALIYUN::ApiGateway::App。AppKey 不是可填写的属性", False),
        ("traditional", "ALIYUN::ApiGateway::ApiKey", False),
        ("native", "ALIYUN::APIG::Consumer Properties.ApikeyIdentityConfig", True),
        ("native", "ALIYUN::APIG::Consumer", False),
        ("native", "ALIYUN::APIG::Consumer 不支持 ApikeyIdentityConfig", False),
        ("native", "ALIYUN::ApiGateway::App ApikeyIdentityConfig", False),
        ("bailian", "ALIYUN::Bailian::ApiKey", True),
        ("bailian", "ALIYUN::Bailian::ApiKey 或 ALIYUN::ApiGateway::App", False),
    ],
)
def test_specific_product(name, answer, expected):
    assert correct_identity(name, answer) is expected


def test_first_request_requires_correct_wiki_body():
    prompt = QUESTIONS["native"]
    block = (
        '<knowledge_search_results source="runtime">\n'
        "# knowledge://clouds/aliyun/products/apig/apig.md\n"
        "- 9: ALIYUN::APIG::Consumer Properties.ApikeyIdentityConfig\n"
    )
    hit = {"texts": [prompt, block]}
    assert first_context("native", [hit])
    assert not first_context("native", [{"texts": [prompt]}, hit])
    assert not first_context("native", [{"texts": [prompt, block.replace("apig/apig.md", "other.md")]}])
    assert not first_context("native", [{"texts": [prompt, block.split("- 9")[0]]}])
