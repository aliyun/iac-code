from __future__ import annotations

import json
import time
from types import SimpleNamespace

import pytest
from starlette.testclient import TestClient

from iac_code.config import get_cloud_credentials_path
from iac_code.services.providers import aliyun_external as external
from iac_code.services.providers import aliyun_role_chain as chain
from iac_code.services.providers.aliyun import AliyunCredential, AliyunCredentials
from iac_code.web import settings
from tests.services.providers.test_aliyun_role_chain import cloud as cloud
from tests.services.providers.test_aliyun_role_chain import data
from tests.web.test_settings import _app


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    chain.clear_role_chain_cache()
    external.clear_external_cache()
    monkeypatch.delenv("ALIBABA_CLOUD_DISABLE_EXTERNAL_PROCESS", raising=False)
    yield
    chain.clear_role_chain_cache()
    external.clear_external_cache()


def test_validate_and_save_native_chain_without_changing_configuration_during_validation(monkeypatch, tmp_path, cloud):
    app = _app(monkeypatch, tmp_path)
    AliyunCredentials.save(AliyunCredential(mode="External", process_command="old-fake-helper"))
    before = get_cloud_credentials_path().read_bytes()
    with TestClient(app) as client:
        assert client.get("/api/cloud/aliyun").status_code == 200
        assert cloud["helper"] == 0 and not cloud["sts"]
        validated = client.post("/api/cloud/aliyun/role-chain/validate", json=data())
        assert validated.status_code == 200
        result = validated.json()
        assert result["source"]["mode"] == "External" and result["roleChain"]["cached"]
        assert get_cloud_credentials_path().read_bytes() == before
        saved = client.put("/api/cloud/aliyun", json=data())
        assert saved.status_code == 200 and saved.json()["roleChain"]["cached"]
        loaded = client.get("/api/cloud/aliyun")
        assert loaded.json()["mode"] == "ChainableRamRoleArn"
        for response in (validated, saved, loaded):
            assert "fake-source-secret" not in response.text and "fake-target-secret" not in response.text
            assert response.json()["accessKeyId"] is None
            assert response.json()["source"]["accessKeySecret"] is None
        assert cloud["helper"] == len(cloud["sts"]) == 1
    contents = get_cloud_credentials_path().read_text(encoding="utf-8")
    assert "source:" in contents and "fake-target-token" not in contents and "fake-source-token" not in contents


def test_source_only_oauth_login_stays_in_memory_until_chain_is_saved(monkeypatch, tmp_path):
    app = _app(monkeypatch, tmp_path)
    AliyunCredentials.save(AliyunCredential(mode="External", process_command="old-fake-helper"))
    before = get_cloud_credentials_path().read_bytes()
    token = SimpleNamespace(
        access_token="fake-source-access",
        refresh_token="fake-source-refresh",
        access_token_expire=int(time.time()) + 3600,
        refresh_token_expire=0,
    )
    monkeypatch.setattr(settings, "run_browser_oauth_flow", lambda *_: token)
    with TestClient(app) as client:
        login = client.post("/api/cloud/aliyun/oauth-login", json={"site": "CN", "sourceOnly": True})
        assert login.status_code == 200
        assert login.json()["configured"] and login.json()["oauthSessionId"]
        assert "fake-source-access" not in login.text and "fake-source-refresh" not in login.text
        assert get_cloud_credentials_path().read_bytes() == before
        saved = client.put("/api/cloud/aliyun", json=data(login.json()))
        assert saved.status_code == 200
        assert saved.json()["source"]["oauthSessionId"] == login.json()["oauthSessionId"]
        assert "fake-source-access" not in saved.text
    stored = AliyunCredentials.load_from_iac_code_config()
    assert stored.mode == "ChainableRamRoleArn"
    assert stored.source.oauth_refresh_token == "fake-source-refresh"


def test_manual_oauth_flow_keeps_source_scope(monkeypatch, tmp_path):
    _app(monkeypatch, tmp_path)
    token = SimpleNamespace(
        access_token="fake-manual-access",
        refresh_token="fake-manual-refresh",
        access_token_expire=int(time.time()) + 3600,
        refresh_token_expire=0,
    )
    monkeypatch.setattr(settings, "exchange_oauth_authorization_code", lambda *_: token)
    store = settings.AliyunOAuthManualFlowStore()
    started = store.start({"site": "CN", "sourceOnly": True})
    result = store.complete({"flowId": started["flowId"], "code": "fake-code"})
    assert result["mode"] == "OAuth" and result["oauthSessionId"]
    assert "fake-manual" not in json.dumps(result)
    assert not get_cloud_credentials_path().exists()


def test_existing_oauth_can_be_used_as_a_native_source_without_exposing_tokens(monkeypatch, tmp_path):
    _app(monkeypatch, tmp_path)
    oauth = AliyunCredential(
        mode="OAuth", oauth_site_type="CN", oauth_access_token="fake-access", oauth_refresh_token="fake-refresh"
    )
    AliyunCredentials.save(oauth)
    source = {"mode": "OAuth", "oauthSiteType": "CN", "useSavedOAuth": True}
    result = settings.save_aliyun_cloud(data(source))
    assert result["mode"] == "ChainableRamRoleArn"
    assert "fake-refresh" not in json.dumps(result)
    assert AliyunCredentials.load_from_iac_code_config().source.oauth_refresh_token == "fake-refresh"


@pytest.mark.parametrize("origin", ["legacy", "standalone", "chain"])
def test_saved_oauth_rotation_survives_chain_validation_and_save(monkeypatch, tmp_path, cloud, origin):
    from iac_code.config import _load_yaml, _save_yaml
    from iac_code.services.providers import aliyun_oauth

    _app(monkeypatch, tmp_path)
    now = int(time.time())
    login = {
        "mode": "OAuth",
        "region_id": "cn-shanghai",
        "oauth_site_type": "CN",
        "oauth_access_token": "fake-old",
        "oauth_access_token_expire": now - 1,
        "oauth_refresh_token": "fake-old-refresh",
    }
    if origin != "legacy":
        login["oauth_session_id"] = "existing-login"
    path = get_cloud_credentials_path()
    _save_yaml(path, {"aliyun": data(login) if origin == "chain" else login})

    def refresh(_client, token, **kwargs):
        assert token == "fake-old-refresh"
        return SimpleNamespace(
            access_token="fake-new",
            refresh_token="fake-new-refresh",
            access_token_expire=now + 3600,
            refresh_token_expire=0,
        )

    def exchange(_client, token):
        assert token == "fake-new"
        return SimpleNamespace(
            access_key_id="generated-ak",
            access_key_secret="generated-secret",
            sts_token="generated-sts",
            sts_expiration=now + 3600,
        )

    monkeypatch.setattr(aliyun_oauth.AliyunOAuthClient, "refresh_access_token", refresh)
    monkeypatch.setattr(aliyun_oauth.AliyunOAuthClient, "exchange_access_token_for_sts", exchange)
    if origin == "chain":
        from Tea.core import TeaCore

        def reject_role(*args):
            raise ValueError("role unavailable")

        monkeypatch.setattr(TeaCore, "do_action", reject_role)
        chain.remember_oauth_source(chain.credential_from_data(login, source=True))
        payload = data({"mode": "OAuth", "oauthSessionId": "existing-login"}, ram_session_name="unsaved")
        with pytest.raises(ValueError, match="role_chain_resolution_failed"):
            settings.validate_aliyun_role_chain(payload)
        stored = _load_yaml(path)["aliyun"]
        assert stored["ram_session_name"] == "fake-session"
        assert stored["source"]["oauth_refresh_token"] == "fake-new-refresh"
        assert "generated-" not in path.read_text(encoding="utf-8")
        return

    payload = data({"mode": "OAuth", "oauthSiteType": "CN", "useSavedOAuth": True})
    validated = settings.validate_aliyun_role_chain(payload)
    assert validated["roleChain"]["cached"]
    stored = _load_yaml(path)["aliyun"]
    assert stored["mode"] == "OAuth" and stored["region_id"] == "cn-shanghai"
    assert stored["oauth_refresh_token"] == "fake-new-refresh"
    assert stored["oauth_session_id"] and chain.oauth_source("") is None
    if origin != "legacy":
        assert stored["oauth_session_id"] == "existing-login"
    assert "generated-" not in path.read_text(encoding="utf-8")

    saved = settings.save_aliyun_cloud(payload)
    assert saved["roleChain"]["cached"] and len(cloud["sts"]) == 1
    assert saved["source"]["oauthSessionId"] == stored["oauth_session_id"]
    assert AliyunCredentials.load_from_iac_code_config().source.oauth_refresh_token == "fake-new-refresh"
    assert "generated-" not in path.read_text(encoding="utf-8")


def test_saved_oauth_validation_rejects_a_replaced_login(monkeypatch, tmp_path, cloud):
    _app(monkeypatch, tmp_path)
    oauth = AliyunCredential(
        mode="OAuth", oauth_site_type="CN", oauth_access_token="fake-access", oauth_refresh_token="fake-refresh"
    )
    AliyunCredentials.save(oauth)
    owner = settings._role_chain_from_form(data({"mode": "OAuth", "oauthSiteType": "CN", "useSavedOAuth": True}))
    AliyunCredentials.save(
        AliyunCredential(
            mode="OAuth", oauth_site_type="CN", oauth_access_token="fake-access", oauth_refresh_token="fake-refresh"
        )
    )
    path = get_cloud_credentials_path()
    before = path.read_bytes()
    with pytest.raises(chain.RoleChainError, match="role_chain_configuration_changed"):
        chain._source_provider(owner).get_credentials()
    assert not cloud["sts"] and path.read_bytes() == before


@pytest.mark.parametrize(
    "change",
    [
        {"source": None},
        {"source": {"mode": "External", "processCommand": ""}},
        {"expiredSeconds": 100},
        {"ramRoleArn": "invalid"},
    ],
)
def test_invalid_chain_validation_never_executes_sources(monkeypatch, tmp_path, cloud, change):
    app = _app(monkeypatch, tmp_path)
    payload = {
        "mode": "ChainableRamRoleArn",
        "source": {"mode": "External", "processCommand": "fake-helper"},
        "ramRoleArn": "acs:ram::123456789012:role/fake-target",
        "expiredSeconds": 3600,
        **change,
    }
    with TestClient(app) as client:
        response = client.post("/api/cloud/aliyun/role-chain/validate", json=payload)
    assert response.status_code == 400
    assert not cloud["sts"] and cloud["helper"] == 0
    assert not get_cloud_credentials_path().exists()
