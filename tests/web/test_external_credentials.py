from __future__ import annotations

import json
import time

import pytest
from starlette.testclient import TestClient

from iac_code.config import get_cloud_credentials_path
from iac_code.services.providers import aliyun_external as external
from iac_code.services.providers.aliyun import AliyunCredential, AliyunCredentials
from tests.web.test_settings import _app


@pytest.fixture(autouse=True)
def isolated_cache():
    external.clear_external_cache()
    yield
    external.clear_external_cache()


def test_validate_then_save_exposes_only_metadata_and_reuses_the_memory_cache(monkeypatch, tmp_path):
    app = _app(monkeypatch, tmp_path)
    calls = []

    def run(command):
        calls.append(command)
        return json.dumps(
            {
                "mode": "StsToken",
                "access_key_id": "fake-generated-ak",
                "access_key_secret": "fake-generated-secret",
                "sts_token": "fake-generated-token",
                "sts_expiration": int(time.time()) + 7200,
            }
        ).encode("utf-8")

    monkeypatch.setattr(external, "_run_command", run)
    data = {"mode": "External", "processCommand": "fake-helper --profile dev", "region": "cn-hangzhou"}
    with TestClient(app) as client:
        assert client.get("/api/cloud/aliyun").status_code == 200
        assert calls == []
        validated = client.post("/api/cloud/aliyun/external/validate", json=data)
        assert validated.status_code == 200
        body = validated.json()
        assert body["externalCache"]["cached"] is True
        assert body["externalCache"]["credentialMode"] == "StsToken"
        assert 7138 <= body["externalCache"]["suggestedTtl"] <= 7140
        assert not get_cloud_credentials_path().exists()
        saved = client.put("/api/cloud/aliyun", json={**data, "externalCacheTtl": 86400})
        assert saved.status_code == 200
        assert saved.json()["externalCacheTtl"] == 86400
        assert saved.json()["externalCache"]["effectiveTtl"] < 7200
        assert saved.json()["externalCache"]["cached"] is True
        loaded = client.get("/api/cloud/aliyun")
        assert loaded.status_code == 200
        assert len(calls) == 1
        for response in (validated, saved, loaded):
            assert "fake-generated" not in response.text
            assert response.json()["accessKeyId"] is None
            assert response.json()["accessKeySecret"] is None
            assert response.json()["stsToken"] is None
    contents = get_cloud_credentials_path().read_text(encoding="utf-8")
    assert "fake-generated" not in contents
    assert "access_key" not in contents and "sts_token" not in contents
    assert "external_cache_ttl: 86400" in contents
    assert AliyunCredentials.load_from_iac_code_config().mode == "External"


def test_automatic_ttl_stays_automatic_after_save_and_credential_rotation(monkeypatch, tmp_path):
    app = _app(monkeypatch, tmp_path)
    lifetime = [7200]

    def run(_command):
        return json.dumps(
            {"mode": "AK", "access_key_id": "fake-ak", "access_key_secret": "fake-secret", "expires_in": lifetime[0]}
        ).encode()

    monkeypatch.setattr(external, "_run_command", run)
    data = {"mode": "External", "processCommand": "fake-helper", "externalCacheTtl": None}
    with TestClient(app) as client:
        first = client.post("/api/cloud/aliyun/external/validate", json=data).json()
        assert first["externalCacheTtl"] is None
        assert first["externalCache"]["suggestedTtl"] > 7000
        assert client.put("/api/cloud/aliyun", json=data).status_code == 200
        lifetime[0] = 14400
        second = client.post("/api/cloud/aliyun/external/validate", json=data).json()
        assert second["externalCache"]["suggestedTtl"] > 14000
        assert second["externalCacheTtl"] is None
    assert "external_cache_ttl" not in get_cloud_credentials_path().read_text(encoding="utf-8")


def test_failed_validation_is_safe_and_does_not_save_or_keep_previous_credentials(monkeypatch, tmp_path):
    app = _app(monkeypatch, tmp_path)
    monkeypatch.setattr(
        external,
        "_run_command",
        lambda command: b'{"mode":"AK","access_key_id":"fake-ak","access_key_secret":"fake-secret"}',
    )
    data = {"mode": "External", "processCommand": "fake-helper"}
    with TestClient(app) as client:
        assert client.post("/api/cloud/aliyun/external/validate", json=data).status_code == 200
        monkeypatch.setattr(external, "_run_command", lambda command: b"private-secret stdout must never be exposed")
        failed = client.post("/api/cloud/aliyun/external/validate", json=data)
        assert failed.status_code == 400
        assert "external_credential_response_invalid" in failed.text
        assert "private-secret" not in failed.text and "fake-secret" not in failed.text
    assert not get_cloud_credentials_path().exists()


@pytest.mark.parametrize("ttl", [True, 0, -2, 1.5, "3600"])
def test_validation_rejects_bad_ttl_before_starting_command(monkeypatch, tmp_path, ttl):
    app = _app(monkeypatch, tmp_path)
    calls = []
    monkeypatch.setattr(external, "_run_command", lambda command: calls.append(command))
    with TestClient(app) as client:
        response = client.post(
            "/api/cloud/aliyun/external/validate",
            json={
                "processCommand": "fake-helper",
                "externalCacheTtl": ttl,
            },
        )
    assert response.status_code == 400
    assert calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize("mode", ["AK", "StsToken"])
async def test_external_console_signin_and_role_source_use_the_same_cache(monkeypatch, tmp_path, mode):
    from iac_code.services.providers.aliyun_identity import AliyunCallerIdentity
    from iac_code.web.resource_signin import resource_console_open_capability
    from iac_code.web.resource_signin_role import _resolve_source_credential

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setattr(
        "iac_code.web.settings.console_signin_role_settings", lambda: {"roleArn": "", "configured": False}
    )
    calls = []

    def run(command):
        calls.append(command)
        return json.dumps(
            {"mode": mode, "access_key_id": "fake-ak", "access_key_secret": "fake-secret", "sts_token": "fake-sts"}
        ).encode()

    monkeypatch.setattr(external, "_run_command", run)
    source = AliyunCredential(mode="External", process_command="fake-helper")

    async def identity(temporary, _region):
        assert temporary.mode == "StsToken" and temporary.sts_token == "fake-sts"
        return AliyunCallerIdentity(kind="ram_role", account_id="1001", subject_id="role-1")

    result = await resource_console_open_capability(credential_loader=lambda: source, identity_resolver=identity)
    assert result == {"openMode": "embedded" if mode == "StsToken" else "external"}
    resolved = await _resolve_source_credential(source)
    assert resolved.mode == mode and resolved.access_key_id == "fake-ak"
    assert len(calls) == 1
