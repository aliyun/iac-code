"""Native source credentials followed by AssumeRole, with process-local provider caching."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from alibabacloud_credentials.provider.ram_role_arn import RamRoleArnCredentialsProvider
from alibabacloud_credentials_api import ICredentialsProvider

from iac_code.config import _load_yaml, _save_yaml, get_cloud_credentials_path
from iac_code.services.providers.aliyun import (
    MODE_FIELDS,
    AliyunCredential,
    AliyunCredentials,
    _cloud_credential_file_lock,
)
from iac_code.services.providers.aliyun_external import (
    ExternalCredentialsProvider,
    external_cache_summary,
    split_process_command,
    validate_cache_ttl,
    validate_external_credential,
)

SOURCE_MODES = ("External", "AK", "StsToken", "RamRoleArn", "EcsRamRole", "OAuth")
_ROLE_ARN = re.compile(r"acs:ram::[0-9]+:role/[A-Za-z0-9./_@+=,-]+\Z")
_REGION = re.compile(r"[a-z][a-z0-9-]{0,62}\Z")
_lock = threading.RLock()
_entries: OrderedDict[str, _Entry] = OrderedDict()
_pending_oauth: OrderedDict[str, tuple[float, AliyunCredential]] = OrderedDict()
_OAUTH_TOKEN_FIELDS = (
    "oauth_access_token",
    "oauth_refresh_token",
    "oauth_access_token_expire",
    "oauth_refresh_token_expire",
)


class RoleChainError(ValueError):
    """A fixed diagnostic code, without SDK request or credential contents."""


class _SafeRoleProvider(RamRoleArnCredentialsProvider):
    def _refresh_credentials(self) -> Any:
        # The SDK refresh cache logs exceptions. Sanitize before they reach that cache.
        try:
            return super()._refresh_credentials()
        except RoleChainError:
            raise
        except Exception:
            raise RoleChainError("role_chain_resolution_failed") from None


def _value(data: dict[str, Any], snake: str, camel: str | None = None, default: Any = "") -> Any:
    return data.get(snake, data.get(camel, default)) if camel else data.get(snake, default)


def credential_from_data(data: Any, *, source: bool = False) -> AliyunCredential:
    """Read a native descriptor; never invoke a helper or cloud API."""
    if not isinstance(data, dict):
        raise RoleChainError("role_chain_source_missing")
    mode = data.get("mode")
    if not isinstance(mode, str) or mode not in (SOURCE_MODES if source else ("ChainableRamRoleArn",)):
        raise RoleChainError("role_chain_mode_invalid")
    aliases = {
        "region_id": "region",
        "access_key_id": "accessKeyId",
        "access_key_secret": "accessKeySecret",
        "sts_token": "stsToken",
        "ram_role_arn": "ramRoleArn",
        "ram_session_name": "ramSessionName",
        "ram_role_name": "ramRoleName",
        "process_command": "processCommand",
        "oauth_site_type": "oauthSiteType",
        "oauth_access_token": "oauthAccessToken",
        "oauth_refresh_token": "oauthRefreshToken",
        "oauth_session_id": "oauthSessionId",
        "sts_region": "stsRegion",
    }
    allowed = {name for name, _, _ in MODE_FIELDS.get(mode, [])}
    if mode == "ChainableRamRoleArn":
        allowed |= {"sts_region"}
    if mode == "OAuth":
        allowed -= {"access_key_id", "access_key_secret", "sts_token", "sts_expiration"}
        allowed.add("oauth_session_id")
    fields: dict[str, Any] = {"mode": mode}
    for name, alias in aliases.items():
        if name != "region_id" and name not in allowed:
            continue
        value = _value(data, name, alias, "cn-hangzhou" if name == "region_id" else "")
        if not isinstance(value, str):
            raise RoleChainError("role_chain_field_invalid")
        fields[name] = value.strip() if name not in {"access_key_secret", "sts_token"} else value
        if name == "region_id" and not fields[name]:
            fields[name] = "cn-hangzhou"
    for name, alias in {
        "sts_expiration": "stsExpiration",
        "oauth_access_token_expire": "oauthAccessTokenExpire",
        "oauth_refresh_token_expire": "oauthRefreshTokenExpire",
    }.items():
        if name not in allowed:
            continue
        value = _value(data, name, alias, 0)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            raise RoleChainError("role_chain_field_invalid")
        fields[name] = value
    if mode == "External":
        fields["external_cache_ttl"] = validate_cache_ttl(_value(data, "external_cache_ttl", "externalCacheTtl", None))
        split_process_command(fields.get("process_command", ""))
    credential = AliyunCredential(**fields)
    if mode in {"AK", "StsToken", "RamRoleArn"} and not all(
        (credential.access_key_id.strip(), credential.access_key_secret.strip())
    ):
        raise RoleChainError("role_chain_source_incomplete")
    if mode == "StsToken" and not credential.sts_token.strip():
        raise RoleChainError("role_chain_source_incomplete")
    if mode == "OAuth" and not all(
        (credential.oauth_site_type in {"CN", "INTL"}, credential.oauth_access_token, credential.oauth_refresh_token)
    ):
        raise RoleChainError("role_chain_source_incomplete")
    if mode in {"RamRoleArn", "ChainableRamRoleArn"} and not _ROLE_ARN.fullmatch(credential.ram_role_arn):
        raise RoleChainError("role_chain_role_arn_invalid")
    if mode == "ChainableRamRoleArn":
        duration = _value(data, "expired_seconds", "expiredSeconds", 3600)
        if isinstance(duration, bool) or not isinstance(duration, int) or not 900 <= duration <= 43200:
            raise RoleChainError("role_chain_duration_invalid")
        if not _REGION.fullmatch(credential.sts_region or credential.region_id):
            raise RoleChainError("role_chain_sts_region_invalid")
        credential.expired_seconds = duration
        credential.source = credential_from_data(data.get("source"), source=True)
    return credential


def credential_data(credential: AliyunCredential) -> dict[str, Any]:
    """Persist configuration, excluding all dynamically generated source and target STS."""
    data: dict[str, Any] = {"mode": credential.mode, "region_id": credential.region_id}
    for name, _, _ in MODE_FIELDS.get(credential.mode, []):
        if credential.mode == "OAuth" and name in {"access_key_id", "access_key_secret", "sts_token", "sts_expiration"}:
            continue
        value = getattr(credential, name)
        if value not in (None, "", 0):
            data[name] = value
    if credential.mode == "OAuth" and credential.oauth_session_id:
        data["oauth_session_id"] = credential.oauth_session_id
    if credential.mode == "ChainableRamRoleArn":
        if credential.source is None or credential.source.mode not in SOURCE_MODES:
            raise RoleChainError("role_chain_source_missing")
        data.update(
            source=credential_data(credential.source),
            expired_seconds=credential.expired_seconds,
            sts_region=credential.sts_region,
        )
    return data


def _key(credential: AliyunCredential) -> str:
    data = credential_data(credential)
    # A2A can override the resource region per request. Only sts_region selects
    # the AssumeRole endpoint, so that override must not invalidate OAuth refresh.
    data.pop("region_id")
    source = data.get("source", {})
    if source.get("mode") == "External":
        source.pop("external_cache_ttl", None)
    if source.get("mode") == "OAuth" and source.get("oauth_session_id"):
        for name in _OAUTH_TOKEN_FIELDS:
            source.pop(name, None)
    path = str(Path(credential.credential_source_path or get_cloud_credentials_path()).resolve())
    return hashlib.sha256(json.dumps([path, data], sort_keys=True).encode()).hexdigest()


def remember_oauth_source(credential: AliyunCredential) -> None:
    if not credential.oauth_session_id:
        return
    with _lock:
        _pending_oauth[credential.oauth_session_id] = (time.monotonic() + 1800, credential)
        _pending_oauth.move_to_end(credential.oauth_session_id)
        while len(_pending_oauth) > 8:
            _pending_oauth.popitem(last=False)


def oauth_source(session_id: str) -> AliyunCredential | None:
    with _lock:
        item = _pending_oauth.get(session_id)
    return item[1] if item is not None and item[0] > time.monotonic() else None


class _OAuthSource(ICredentialsProvider):
    def __init__(self, owner: AliyunCredential) -> None:
        self.owner = owner

    def get_credentials(self) -> Any:
        from alibabacloud_credentials.provider.refreshable import Credentials

        owner = self.owner
        source = owner.source
        if source is None:
            raise RoleChainError("role_chain_source_missing")
        path = Path(owner.credential_source_path or get_cloud_credentials_path()).resolve()
        saved_config: dict[str, Any] | None = None
        login: dict[str, Any] | None = None

        def persist(updated: AliyunCredential) -> None:
            if saved_config is not None and login is not None:
                # Validation can rotate a saved login even if AssumeRole later fails.
                # Keep the original mode, region and any existing STS fields intact.
                fields = {name: getattr(updated, name) for name in (*_OAUTH_TOKEN_FIELDS, "oauth_session_id")}
                if any(login.get(name, 0) != value for name, value in fields.items()):
                    login.update(fields)
                    _save_yaml(path, saved_config)
                return
            remember_oauth_source(updated)
            if owner.credential_source != "iac_code":
                return
            stored = AliyunCredentials._load_from_iac_code_path(path)
            if stored is None or stored.mode != "ChainableRamRoleArn" or _key(stored) != _key(owner):
                raise RoleChainError("role_chain_configuration_changed")
            stored.source = updated
            data = _load_yaml(path)
            data["aliyun"] = credential_data(stored)
            _save_yaml(path, data)

        with _cloud_credential_file_lock(path):
            if owner.credential_source == "iac_code":
                stored = AliyunCredentials._load_from_iac_code_path(path)
                if stored is None or stored.mode != "ChainableRamRoleArn" or _key(stored) != _key(owner):
                    raise RoleChainError("role_chain_configuration_changed")
                if stored.source is not None:
                    # Keep process-local exchanged STS while accepting rotated login tokens from disk.
                    for name in _OAUTH_TOKEN_FIELDS:
                        setattr(source, name, getattr(stored.source, name))
            elif source.credential_source == "iac_code":
                saved_config = _load_yaml(path)
                login = saved_config.get("aliyun")
                if isinstance(login, dict) and login.get("mode") == "ChainableRamRoleArn":
                    login = login.get("source")
                if (
                    not isinstance(login, dict)
                    or login.get("mode") != "OAuth"
                    or login.get("oauth_site_type") != source.oauth_site_type
                    or login.get("oauth_refresh_token") != source.oauth_refresh_token
                    or (login.get("oauth_session_id") and login["oauth_session_id"] != source.oauth_session_id)
                ):
                    raise RoleChainError("role_chain_configuration_changed")
            source = AliyunCredentials.refresh_oauth_if_needed(source, save_callback=persist)
        return Credentials(
            access_key_id=source.access_key_id,
            access_key_secret=source.access_key_secret,
            security_token=source.sts_token,
            expiration=source.sts_expiration,
            provider_name="oauth",
        )

    async def get_credentials_async(self) -> Any:
        return await asyncio.to_thread(self.get_credentials)

    def get_provider_name(self) -> str:
        return "oauth"


def _source_provider(owner: AliyunCredential) -> Any:
    from alibabacloud_credentials.provider import StaticAKCredentialsProvider, StaticSTSCredentialsProvider

    from iac_code.services.providers.aliyun_credentials_runtime import aliyun_credential_runtime

    source = owner.source
    if source is None:
        raise RoleChainError("role_chain_source_missing")
    source.credential_source_path = owner.credential_source_path
    if source.mode == "External":
        return ExternalCredentialsProvider(source)
    if source.mode == "EcsRamRole":
        return aliyun_credential_runtime().ecs_adapter(source)
    if source.mode == "OAuth":
        return _OAuthSource(owner)
    if source.mode == "RamRoleArn":
        return _SafeRoleProvider(
            access_key_id=source.access_key_id,
            access_key_secret=source.access_key_secret,
            role_arn=source.ram_role_arn,
            role_session_name=source.ram_session_name or "iac-code",
        )
    if source.mode == "StsToken":
        return StaticSTSCredentialsProvider(
            access_key_id=source.access_key_id,
            access_key_secret=source.access_key_secret,
            security_token=source.sts_token,
        )
    if source.mode == "AK":
        return StaticAKCredentialsProvider(
            access_key_id=source.access_key_id, access_key_secret=source.access_key_secret
        )
    raise RoleChainError("role_chain_mode_invalid")


def _create_provider(owner: AliyunCredential) -> Any:
    return _SafeRoleProvider(
        credentials_provider=_source_provider(owner),
        role_arn=owner.ram_role_arn,
        role_session_name=owner.ram_session_name or "iac-code",
        duration_seconds=owner.expired_seconds,
        sts_region_id=owner.sts_region,
    )


@dataclass(repr=False)
class _Entry:
    owner: AliyunCredential
    provider: Any
    lock: Any = field(default_factory=threading.Lock)
    expiration: int | None = None


def clear_role_chain_cache() -> None:
    with _lock:
        _entries.clear()
        _pending_oauth.clear()


def retain_role_chain_cache(credential: AliyunCredential) -> None:
    keep = _key(credential) if credential.mode == "ChainableRamRoleArn" else None
    with _lock:
        for key in list(_entries):
            if key != keep:
                del _entries[key]


def role_chain_summary(credential: AliyunCredential) -> dict[str, Any]:
    with _lock:
        entry = _entries.get(_key(credential))
    expiration = entry.expiration if entry else None
    return {
        "cached": bool(expiration and expiration > time.time() + 60),
        "expiration": expiration,
        "sourceMode": credential.source.mode if credential.source else None,
        "sourceCache": external_cache_summary(credential.source)
        if credential.source is not None and credential.source.mode == "External"
        else None,
    }


class RoleChainCredentialsProvider(ICredentialsProvider):
    def __init__(self, credential: AliyunCredential) -> None:
        self.credential = credential

    def get_credentials(self) -> Any:
        if (
            self.credential.source is not None
            and self.credential.source.mode == "External"
            and (os.environ.get("ALIBABA_CLOUD_DISABLE_EXTERNAL_PROCESS", "").lower() in {"1", "true"})
        ):
            raise RoleChainError("external_credential_disabled")
        key = _key(self.credential)
        with _lock:
            entry = _entries.get(key)
            if entry is None:
                try:
                    entry = _Entry(self.credential, _create_provider(self.credential))
                except Exception:
                    raise RoleChainError("role_chain_source_invalid") from None
                _entries[key] = entry
                while len(_entries) > 8:
                    _entries.popitem(last=False)
            elif self.credential.credential_source == "iac_code":
                entry.owner.credential_source = self.credential.credential_source
                entry.owner.credential_source_path = self.credential.credential_source_path
            if entry.owner.source is not None and self.credential.source is not None:
                entry.owner.source.external_cache_ttl = self.credential.source.external_cache_ttl
            _entries.move_to_end(key)
        with entry.lock:
            try:
                credentials = entry.provider.get_credentials()
                if not all(
                    (
                        credentials.get_access_key_id(),
                        credentials.get_access_key_secret(),
                        credentials.get_security_token(),
                    )
                ):
                    raise RoleChainError("role_chain_response_invalid")
                expiration = credentials.get_expiration()
                if not isinstance(expiration, int) or expiration <= time.time() + 60:
                    raise RoleChainError("role_chain_expired")
                entry.expiration = expiration
                return credentials
            except RoleChainError:
                entry.expiration = None
                raise
            except Exception:
                entry.expiration = None
                raise RoleChainError("role_chain_resolution_failed") from None

    async def get_credentials_async(self) -> Any:
        return await asyncio.to_thread(self.get_credentials)

    def get_provider_name(self) -> str:
        return "role_chain"


def validate_role_chain(credential: AliyunCredential) -> dict[str, Any]:
    with _lock:
        _entries.pop(_key(credential), None)
    if credential.source is not None and credential.source.mode == "External":
        credential.source.credential_source_path = credential.credential_source_path
        validate_external_credential(credential.source)
    RoleChainCredentialsProvider(credential).get_credentials()
    return role_chain_summary(credential)
