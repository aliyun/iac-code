from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from iac_code.config import get_cloud_credentials_path
from iac_code.services.providers import aliyun_external as external
from iac_code.services.providers import aliyun_role_chain as chain
from iac_code.services.providers.aliyun import AliyunCredentials
from iac_code.services.providers.aliyun_credentials_runtime import AliyunCredentialRuntime


@pytest.fixture(autouse=True)
def isolate(monkeypatch, tmp_path):
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.delenv("ALIBABA_CLOUD_DISABLE_EXTERNAL_PROCESS", raising=False)
    chain.clear_role_chain_cache()
    external.clear_external_cache()
    yield
    chain.clear_role_chain_cache()
    external.clear_external_cache()


def data(source=None, **values):
    return {
        "mode": "ChainableRamRoleArn",
        "source": source or {"mode": "External", "process_command": "fake-helper"},
        "ram_role_arn": "acs:ram::123456789012:role/fake-target",
        "ram_session_name": "fake-session",
        "expired_seconds": 3600,
        "sts_region": "cn-hangzhou",
        **values,
    }


@pytest.fixture
def cloud(monkeypatch):
    from Tea.core import TeaCore

    calls = {"helper": 0, "sts": []}

    def helper(_command):
        calls["helper"] += 1
        return json.dumps(
            {
                "mode": "StsToken",
                "access_key_id": "fake-source-id",
                "access_key_secret": "fake-source-secret",
                "sts_token": "fake-source-token",
                "expires_in": 7200,
            }
        ).encode()

    def sts(request, _options):
        calls["sts"].append(dict(request.query))
        if request.query["RoleArn"] == data()["ram_role_arn"]:
            assert request.headers["host"] == "sts.cn-hangzhou.aliyuncs.com"
        payload = {
            "Credentials": {
                "AccessKeyId": "fake-target-id",
                "AccessKeySecret": "fake-target-secret",
                "SecurityToken": "fake-target-token",
                "Expiration": datetime.fromtimestamp(time.time() + 3600, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        }
        return SimpleNamespace(status_code=200, body=json.dumps(payload).encode())

    monkeypatch.setattr(external, "_run_command", helper)
    monkeypatch.setattr(TeaCore, "do_action", sts)
    return calls


def test_native_external_chain_passes_source_sts_and_preserves_validated_cache_on_save(cloud):
    credential = chain.credential_from_data(data())
    assert cloud["helper"] == 0 and cloud["sts"] == []
    state = chain.validate_role_chain(credential)
    assert state["cached"] and state["sourceMode"] == "External"
    assert state["sourceCache"]["suggestedTtl"] > 7000
    assert cloud["sts"][0]["AccessKeyId"] == "fake-source-id"
    assert cloud["sts"][0]["SecurityToken"] == "fake-source-token"
    assert cloud["sts"][0]["RoleArn"] == data()["ram_role_arn"]
    assert cloud["sts"][0]["DurationSeconds"] == "3600"
    credential.access_key_id = "must-not-persist-target"
    AliyunCredentials.save(credential)
    loaded = AliyunCredentials.load_from_iac_code_config()
    assert loaded.source.mode == "External"
    assert loaded.access_key_id == loaded.source.access_key_id == ""
    assert chain.RoleChainCredentialsProvider(loaded).get_credentials().get_access_key_id() == "fake-target-id"
    assert cloud["helper"] == len(cloud["sts"]) == 1
    contents = get_cloud_credentials_path().read_text(encoding="utf-8")
    assert "process_command: fake-helper" in contents
    assert all(
        value not in contents
        for value in [
            "fake-source-id",
            "fake-source-secret",
            "fake-source-token",
            "fake-target-id",
            "fake-target-secret",
            "fake-target-token",
            "must-not-persist-target",
        ]
    )
    assert "fake-target-secret" not in json.dumps(state)


@pytest.mark.parametrize(
    ("sts_region", "environment_region", "host"),
    [
        ("", "", "sts.aliyuncs.com"),
        ("", "cn-beijing", "sts.cn-beijing.aliyuncs.com"),
        ("cn-hangzhou", "cn-beijing", "sts.cn-hangzhou.aliyuncs.com"),
    ],
)
def test_sts_endpoint_uses_sdk_defaults_and_preserves_explicit_configuration(
    monkeypatch, sts_region, environment_region, host
):
    from alibabacloud_credentials.utils import auth_util
    from Tea.core import TeaCore

    monkeypatch.setattr(auth_util, "environment_sts_region", environment_region)
    monkeypatch.setattr(auth_util, "environment_enable_vpc", "false")
    hosts = []

    def sts(request, _options):
        hosts.append(request.headers["host"])
        return SimpleNamespace(
            status_code=200,
            body=json.dumps(
                {
                    "Credentials": {
                        "AccessKeyId": "fake-target-id",
                        "AccessKeySecret": "fake-target-secret",
                        "SecurityToken": "fake-target-token",
                        "Expiration": datetime.fromtimestamp(time.time() + 3600, timezone.utc).strftime(
                            "%Y-%m-%dT%H:%M:%SZ"
                        ),
                    }
                }
            ).encode(),
        )

    monkeypatch.setattr(TeaCore, "do_action", sts)
    credential = chain.credential_from_data(
        data(
            {"mode": "AK", "access_key_id": "fake-source-id", "access_key_secret": "fake-source-secret"},
            sts_region=sts_region,
            region_id="ap-southeast-1",
        )
    )
    assert chain.RoleChainCredentialsProvider(credential).get_credentials().get_access_key_id() == "fake-target-id"
    assert hosts == [host]


@pytest.mark.asyncio
async def test_all_cloud_transport_entry_points_share_the_chain_provider(cloud):
    from iac_code.tools.cloud.aliyun.aliyun_api import AliyunApi
    from iac_code.tools.cloud.aliyun.ros_client import RosClientFactory

    credential = chain.credential_from_data(data())
    runtime = AliyunCredentialRuntime()
    model = await runtime.sdk_client(credential).get_credential_async()
    assert model.access_key_id == "fake-target-id"
    resolved = await runtime.resolve(credential)
    assert resolved.mode == "StsToken" and resolved.sts_token == "fake-target-token"
    ros = RosClientFactory._build_config(credential, "cn-hangzhou")
    api = AliyunApi._build_config(credential, "ecs.cn-hangzhou.aliyuncs.com", "cn-hangzhou")
    assert ros.credential.get_credential().access_key_id == "fake-target-id"
    assert api.credential.get_credential().security_token == "fake-target-token"
    assert cloud["helper"] == len(cloud["sts"]) == 1


def test_concurrent_calls_fetch_once_and_explicit_validation_refreshes(cloud):
    credential = chain.credential_from_data(data())
    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(
            executor.map(lambda _: chain.RoleChainCredentialsProvider(credential).get_credentials(), range(8))
        )
    assert len(values) == 8 and cloud["helper"] == len(cloud["sts"]) == 1
    chain.validate_role_chain(credential)
    assert cloud["helper"] == len(cloud["sts"]) == 2


def test_source_ttl_policy_changes_preserve_target_sts_and_known_source_expiration(monkeypatch, cloud):
    clock = [time.monotonic()]
    monkeypatch.setattr(external.time, "monotonic", lambda: clock[0])
    credential = chain.credential_from_data(data())
    state = chain.validate_role_chain(credential)
    updated = chain.credential_from_data(
        data({"mode": "External", "process_command": "fake-helper", "external_cache_ttl": 1})
    )
    AliyunCredentials.save(updated)
    clock[0] += 2
    source_state = external.external_cache_summary(updated.source)
    assert source_state["cached"] is False
    assert source_state["credentialExpiration"] == state["sourceCache"]["credentialExpiration"]
    assert chain.role_chain_summary(updated)["cached"] is True
    chain.RoleChainCredentialsProvider(AliyunCredentials.load_from_iac_code_config()).get_credentials()
    assert cloud["helper"] == len(cloud["sts"]) == 1


def test_role_refresh_reuses_external_source_cache(monkeypatch, cloud):
    import alibabacloud_credentials.provider.ram_role_arn as sdk_role

    clock = [time.time()]
    original_localtime = time.localtime
    monkeypatch.setattr(
        sdk_role.time, "localtime", lambda seconds=None: original_localtime(clock[0] if seconds is None else seconds)
    )
    monkeypatch.setattr(chain.time, "time", lambda: clock[0])
    credential = chain.credential_from_data(data())
    provider = chain.RoleChainCredentialsProvider(credential)
    provider.get_credentials()
    clock[0] += 2800
    provider.get_credentials()
    assert cloud["helper"] == 1 and len(cloud["sts"]) == 2


@pytest.mark.parametrize(
    "source",
    [
        {"mode": "AK", "access_key_id": "fake-ak", "access_key_secret": "fake-secret"},
        {"mode": "StsToken", "access_key_id": "fake-ak", "access_key_secret": "fake-secret", "sts_token": "fake-token"},
        {
            "mode": "RamRoleArn",
            "access_key_id": "fake-ak",
            "access_key_secret": "fake-secret",
            "ram_role_arn": "acs:ram::123456789012:role/fake-source",
        },
    ],
)
def test_static_sources_and_existing_ram_role_source(source, cloud):
    credential = chain.credential_from_data(data(source))
    assert chain.RoleChainCredentialsProvider(credential).get_credentials().get_security_token() == "fake-target-token"
    assert cloud["helper"] == 0
    assert len(cloud["sts"]) == (2 if source["mode"] == "RamRoleArn" else 1)


def test_ecs_source_uses_existing_runtime_adapter(monkeypatch, cloud):
    from alibabacloud_credentials.provider.refreshable import Credentials

    from iac_code.services.providers import aliyun_credentials_runtime

    calls = []
    adapter = SimpleNamespace(
        get_credentials=lambda: Credentials(
            access_key_id="fake-ecs", access_key_secret="fake-secret", security_token="fake-token"
        )
    )
    monkeypatch.setattr(
        aliyun_credentials_runtime,
        "aliyun_credential_runtime",
        lambda: SimpleNamespace(ecs_adapter=lambda source: calls.append(source) or adapter),
    )
    credential = chain.credential_from_data(data({"mode": "EcsRamRole", "ram_role_name": "fake-role"}))
    chain.validate_role_chain(credential)
    assert len(calls) == 1 and calls[0].ram_role_name == "fake-role"
    assert cloud["sts"][0]["AccessKeyId"] == "fake-ecs"


def test_failures_do_not_log_or_return_sensitive_sdk_errors(monkeypatch, capsys):
    from Tea.core import TeaCore

    source = {"mode": "AK", "access_key_id": "fake-ak", "access_key_secret": "fake-secret"}
    monkeypatch.setattr(TeaCore, "do_action", lambda *_: (_ for _ in ()).throw(RuntimeError("must-not-log-secret")))
    credential = chain.credential_from_data(data(source))
    with pytest.raises(chain.RoleChainError) as captured:
        chain.validate_role_chain(credential)
    assert "must-not-log-secret" not in str(captured.value)
    assert "must-not-log-secret" not in capsys.readouterr().err
    assert not chain.role_chain_summary(credential)["cached"]


@pytest.mark.parametrize(
    "change",
    [
        {"source": None},
        {"source": {"mode": "ChainableRamRoleArn"}},
        {"source": {"mode": []}},
        {"source": {"mode": "AK"}},
        {"source": {"mode": "StsToken", "access_key_id": "fake", "access_key_secret": "fake"}},
        {"expired_seconds": True},
        {"expired_seconds": 899},
        {"expired_seconds": 43201},
        {"ram_role_arn": "invalid"},
        {"sts_region": "cn-hangzhou.evil.invalid"},
        {"region_id": "cn-hangzhou.evil.invalid", "sts_region": ""},
    ],
)
def test_invalid_native_configuration_is_rejected_before_execution(change, cloud):
    with pytest.raises(ValueError):
        chain.credential_from_data({**data(), **change})
    assert cloud["helper"] == 0 and cloud["sts"] == []


def test_external_kill_switch_blocks_a_cached_chain(monkeypatch, cloud):
    credential = chain.credential_from_data(data())
    chain.validate_role_chain(credential)
    monkeypatch.setenv("ALIBABA_CLOUD_DISABLE_EXTERNAL_PROCESS", "true")
    with pytest.raises(chain.RoleChainError, match="external_credential_disabled"):
        chain.RoleChainCredentialsProvider(credential).get_credentials()


@pytest.mark.parametrize("request_region, login_id", [("cn-hangzhou", "fake-login-generation"), ("cn-beijing", "")])
def test_oauth_refresh_updates_source_node_only_and_never_persists_generated_sts(monkeypatch, request_region, login_id):
    from iac_code.services.providers import aliyun_oauth

    now = int(time.time())
    source = {
        "mode": "OAuth",
        "oauth_site_type": "CN",
        "oauth_session_id": login_id,
        "oauth_access_token": "fake-old-access",
        "oauth_refresh_token": "fake-old-refresh",
        "oauth_access_token_expire": now - 1,
    }
    credential = chain.credential_from_data(data(source))
    AliyunCredentials.save(credential)

    class Client:
        def __init__(self, *_):
            pass

        def close(self):
            pass

        def refresh_access_token(self, token, **_):
            assert token == "fake-old-refresh"
            return SimpleNamespace(
                access_token="fake-new-access",
                refresh_token="fake-new-refresh",
                access_token_expire=now + 3600,
                refresh_token_expire=0,
            )

        def exchange_access_token_for_sts(self, token):
            assert token == "fake-new-access"
            return SimpleNamespace(
                access_key_id="generated-oauth-ak",
                access_key_secret="generated-oauth-secret",
                sts_token="generated-oauth-sts",
                sts_expiration=now + 3600,
            )

    monkeypatch.setattr(aliyun_oauth, "AliyunOAuthClient", Client)
    # A2A region-only metadata overrides the business region on a request-local copy.
    request = replace(credential, region_id=request_region)
    resolved = chain._source_provider(request).get_credentials()
    assert resolved.get_security_token() == "generated-oauth-sts"
    stored = AliyunCredentials.load_from_iac_code_config()
    assert stored.region_id == "cn-hangzhou" and request.region_id == request_region
    assert stored.source.oauth_session_id and stored.source.oauth_session_id == request.source.oauth_session_id
    assert stored.mode == "ChainableRamRoleArn" and stored.ram_role_arn == credential.ram_role_arn
    assert stored.source.oauth_refresh_token == "fake-new-refresh"
    assert stored.source.access_key_id == stored.source.sts_token == ""
    assert "generated-oauth" not in get_cloud_credentials_path().read_text(encoding="utf-8")

    for change in ({"ram_role_arn": "acs:ram::123456789012:role/other"}, {"sts_region": "cn-shanghai"}):
        with pytest.raises(chain.RoleChainError, match="role_chain_configuration_changed"):
            chain._source_provider(replace(request, **change)).get_credentials()


def test_configuration_identity_distinguishes_target_roles_and_ignores_oauth_rotation():
    from iac_code.tools.cloud.aliyun.resource_reference_extractors import credential_reference_context

    first = chain.credential_from_data(data())
    second = chain.credential_from_data(data(ram_role_arn="acs:ram::123456789012:role/other"))
    assert credential_reference_context(first) != credential_reference_context(second)
    source = {
        "mode": "OAuth",
        "oauth_site_type": "CN",
        "oauth_session_id": "fake-login",
        "oauth_access_token": "fake-access",
        "oauth_refresh_token": "fake-refresh",
    }
    first = chain.credential_from_data(data(source))
    second = chain.credential_from_data(data({**source, "oauth_refresh_token": "fake-rotated"}))
    assert credential_reference_context(first) == credential_reference_context(second)
