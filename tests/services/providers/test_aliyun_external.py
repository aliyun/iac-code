from __future__ import annotations

import json
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from iac_code.config import get_cloud_credentials_path
from iac_code.services.providers import aliyun_external as external
from iac_code.services.providers.aliyun import AliyunCredential, AliyunCredentials
from iac_code.services.providers.aliyun_credentials_runtime import AliyunCredentialRuntime


@pytest.fixture(autouse=True)
def isolated_external_cache(monkeypatch, tmp_path):
    external.clear_external_cache()
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.delenv("ALIBABA_CLOUD_DISABLE_EXTERNAL_PROCESS", raising=False)
    yield
    external.clear_external_cache()


def credential(**values):
    return AliyunCredential(mode="External", process_command="fake-helper --account test", **values)


def output(mode="AK", **values):
    return json.dumps(
        {
            "mode": mode,
            "access_key_id": "fake-external-ak",
            "access_key_secret": "fake-external-secret",
            **values,
        }
    ).encode("utf-8")


def test_configuration_and_cli_loading_never_execute_or_save_generated_secrets(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(external, "_run_command", lambda command: calls.append(command) or output())
    configured = credential(external_cache_ttl=7200)
    configured.access_key_id = "stale-key-that-must-not-be-saved"
    AliyunCredentials.save(configured)
    stored = get_cloud_credentials_path().read_text(encoding="utf-8")
    assert "process_command" in stored and "external_cache_ttl: 7200" in stored
    assert "stale-key" not in stored and "fake-external" not in stored
    loaded = AliyunCredentials.load_from_iac_code_config()
    assert loaded.mode == "External" and loaded.process_command == configured.process_command
    assert loaded.access_key_id == loaded.access_key_secret == loaded.sts_token == ""
    cli = tmp_path / "cli.json"
    cli.write_text(
        json.dumps(
            {
                "profiles": [
                    {
                        "name": "default",
                        "mode": "External",
                        "process_command": "fake-helper",
                        "region_id": "cn-hangzhou",
                        "access_key_id": "stale-cli-key",
                        "access_key_secret": "stale-cli-secret",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    loaded = AliyunCredentials.load_from_aliyun_cli(str(cli))
    assert loaded.mode == "External" and loaded.process_command == "fake-helper"
    assert loaded.access_key_id == loaded.access_key_secret == ""
    assert calls == []


def test_cache_reuses_whole_snapshot_and_refreshes_at_configured_ttl(monkeypatch):
    clock = [2000000000.0, 100.0]
    monkeypatch.setattr(external.time, "time", lambda: clock[0])
    monkeypatch.setattr(external.time, "monotonic", lambda: clock[1])
    calls = []
    monkeypatch.setattr(external, "_run_command", lambda command: calls.append(command) or output())
    provider = external.ExternalCredentialsProvider(credential(external_cache_ttl=7200))
    first = provider.get_credentials()
    assert first.get_access_key_id() == "fake-external-ak"
    clock[0] += 7199
    clock[1] += 7199
    provider.get_credentials()
    assert len(calls) == 1
    clock[0] += 1
    clock[1] += 1
    provider.get_credentials()
    assert len(calls) == 2


@pytest.mark.parametrize("expiry_field", ["sts_expiration", "expiration", "Expiration", "expires_in"])
def test_detected_ttl_and_manual_override_never_outlive_real_expiration(monkeypatch, expiry_field):
    now = int(time.time())
    value = 7200 if expiry_field == "expires_in" else now + 7200
    if expiry_field == "Expiration":
        value = datetime.fromtimestamp(now + 7200, timezone.utc).isoformat()
    monkeypatch.setattr(
        external, "_run_command", lambda command: output("StsToken", sts_token="fake-sts", **{expiry_field: value})
    )
    configured = credential()
    state = external.validate_external_credential(configured)
    assert 7138 <= state["suggestedTtl"] <= 7140
    assert state["effectiveTtl"] == state["suggestedTtl"]
    assert (
        external.external_cache_summary(replace(configured, external_cache_ttl=86400))["effectiveTtl"]
        == state["suggestedTtl"]
    )
    assert external.external_cache_summary(replace(configured, external_cache_ttl=120))["effectiveTtl"] == 120
    assert state["credentialExpiration"] >= now + 7199
    assert state["cachedUntil"] <= state["credentialExpiration"] - 60
    assert "fake-sts" not in json.dumps(state)


def test_no_expiration_defaults_to_one_hour_and_explicit_validation_refreshes(monkeypatch):
    calls = []
    monkeypatch.setattr(external, "_run_command", lambda command: calls.append(command) or output())
    configured = credential()
    assert external.external_cache_summary(configured)["cached"] is False
    assert calls == []
    first = external.validate_external_credential(configured)
    assert first["effectiveTtl"] == first["suggestedTtl"] == 3600
    assert first["credentialExpiration"] is None
    external.validate_external_credential(configured)
    assert len(calls) == 2


def test_concurrent_requests_share_one_fetch(monkeypatch):
    calls = []

    def run(command):
        calls.append(command)
        time.sleep(0.03)
        return output()

    monkeypatch.setattr(external, "_run_command", run)
    configured = credential()
    with ThreadPoolExecutor(max_workers=8) as executor:
        values = list(
            executor.map(lambda _: external.ExternalCredentialsProvider(configured).get_credentials(), range(8))
        )
    assert len(calls) == 1
    assert {value.get_access_key_id() for value in values} == {"fake-external-ak"}


def test_save_reuses_validated_cache_and_switching_configuration_discards_it(monkeypatch):
    calls = []
    monkeypatch.setattr(external, "_run_command", lambda command: calls.append(command) or output())
    configured = credential()
    external.validate_external_credential(configured)
    AliyunCredentials.save(configured)
    loaded = AliyunCredentials.load_from_iac_code_config()
    assert external.external_cache_summary(loaded)["cached"]
    assert len(calls) == 1
    AliyunCredentials.save(replace(configured, process_command="another-fake-helper"))
    assert not external.external_cache_summary(configured)["cached"]
    AliyunCredentials.save(AliyunCredential(mode="AK", access_key_id="fake-ak", access_key_secret="fake-secret"))
    assert not external.external_cache_summary(loaded)["cached"]


def test_resource_scopes_distinguish_external_commands_without_fetching(monkeypatch):
    from iac_code.tools.cloud.aliyun.resource_reference_extractors import credential_reference_context

    calls = []
    monkeypatch.setattr(external, "_run_command", lambda command: calls.append(command) or output())
    configured = credential()
    first = credential_reference_context(configured)
    assert first == credential_reference_context(replace(configured, external_cache_ttl=120))
    assert first != credential_reference_context(replace(configured, process_command="another-fake-helper"))
    assert "fake-helper" not in json.dumps(first)
    assert calls == []


@pytest.mark.asyncio
async def test_sdk_ros_and_static_transport_share_cached_credentials(monkeypatch):
    from iac_code.tools.cloud.aliyun.aliyun_api import AliyunApi
    from iac_code.tools.cloud.aliyun.ros_client import RosClientFactory

    calls = []
    monkeypatch.setattr(
        external, "_run_command", lambda command: calls.append(command) or output("StsToken", sts_token="fake-sts")
    )
    configured = credential()
    sdk = AliyunCredentialRuntime().sdk_client(configured)
    model = await sdk.get_credential_async()
    assert model.access_key_id == "fake-external-ak" and model.security_token == "fake-sts"
    resolved = await AliyunCredentialRuntime().resolve(configured)
    assert resolved.mode == "StsToken" and resolved.sts_token == "fake-sts"
    ros = RosClientFactory._build_config(configured, "cn-hangzhou")
    api = AliyunApi._build_config(configured, "ecs.cn-hangzhou.aliyuncs.com", "cn-hangzhou")
    assert ros.credential.get_credential().access_key_id == "fake-external-ak"
    assert api.credential.get_credential().security_token == "fake-sts"
    assert len(calls) == 1
    assert configured.access_key_id == configured.access_key_secret == configured.sts_token == ""


@pytest.mark.parametrize(
    "response",
    [
        b"fake-secret-not-json",
        b"[]",
        b"[" * 10000 + b"]" * 10000,
        output([]),
        output("External"),
        output("AK", access_key_secret=""),
        output("StsToken"),
        output("StsToken", sts_token=123),
        output("AK", Expiration="invalid"),
        output("AK", Expiration=0),
        output("AK", Expiration=True),
        output("AK", Expiration=10**100),
        output("AK", expires_in=-1),
    ],
)
def test_invalid_output_is_rejected_without_exposing_material(monkeypatch, response):
    monkeypatch.setattr(external, "_run_command", lambda command: response)
    with pytest.raises(external.ExternalCredentialError) as captured:
        external.validate_external_credential(credential())
    assert "fake-secret" not in str(captured.value)
    assert "fake-external" not in str(captured.value)
    assert not external.external_cache_summary(credential())["cached"]


def test_kill_switch_blocks_even_cached_credentials(monkeypatch):
    monkeypatch.setattr(external, "_run_command", lambda command: output())
    configured = credential()
    external.validate_external_credential(configured)
    monkeypatch.setenv("ALIBABA_CLOUD_DISABLE_EXTERNAL_PROCESS", "true")
    with pytest.raises(external.ExternalCredentialError, match="external_credential_disabled"):
        external.ExternalCredentialsProvider(configured).get_credentials()


@pytest.mark.parametrize("value", [True, 0, -1, 1.5, "3600", external.MAX_CACHE_TTL + 1])
def test_invalid_cache_ttl_is_rejected(value):
    with pytest.raises(external.ExternalCredentialError, match="ttl_invalid"):
        external.validate_cache_ttl(value)


def test_windows_and_posix_commands_preserve_quoted_arguments():
    assert external.split_process_command(r'"C:\Program Files\helper.exe" "" C:\test\input', windows=True) == [
        r"C:\Program Files\helper.exe",
        "",
        r"C:\test\input",
    ]
    assert external.split_process_command("helper 'two words' arg\\ with\\ spaces", windows=False) == [
        "helper",
        "two words",
        "arg with spaces",
    ]
    with pytest.raises(external.ExternalCredentialError):
        external.split_process_command('"unclosed', windows=True)


def test_real_helper_output_is_captured_only_in_memory(tmp_path):
    script = tmp_path / "helper.py"
    script.write_text("import json\nprint(" + repr(output().decode("utf-8")) + ")\n", encoding="utf-8")
    command = (
        subprocess.list2cmdline([sys.executable, str(script)])
        if sys.platform == "win32"
        else (shlex.join([sys.executable, str(script)]))
    )
    state = external.validate_external_credential(replace(credential(), process_command=command))
    assert state["cached"] is True
    assert not get_cloud_credentials_path().exists()


def test_command_timeout_and_output_limit_have_safe_errors(monkeypatch, tmp_path):
    script = tmp_path / "helper.py"
    command = (
        subprocess.list2cmdline([sys.executable, str(script)])
        if sys.platform == "win32"
        else shlex.join([sys.executable, str(script)])
    )
    script.write_text("import time\ntime.sleep(2)\n", encoding="utf-8")
    monkeypatch.setattr(external, "COMMAND_TIMEOUT", 0.05)
    with pytest.raises(external.ExternalCredentialError, match="external_credential_timeout"):
        external.validate_external_credential(replace(credential(), process_command=command))
    monkeypatch.setattr(external, "COMMAND_TIMEOUT", 5)
    script.write_text("print('fake-secret-' * 10000)\n", encoding="utf-8")
    with pytest.raises(external.ExternalCredentialError, match="external_credential_output_too_large"):
        external.validate_external_credential(replace(credential(), process_command=command))
