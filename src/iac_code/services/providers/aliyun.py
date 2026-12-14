import contextvars
import json
import os
import threading
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass, field, fields
from functools import wraps
from pathlib import Path
from typing import Any, Protocol

from iac_code.config import _load_yaml, _save_yaml, get_cloud_credentials_path
from iac_code.i18n import _
from iac_code.utils.state_io import cross_process_append_lock

DEFAULT_REGION = "cn-hangzhou"
DEFAULT_ALIYUN_CLI_CONFIG_PATH = os.path.expanduser("~/.aliyun/config.json")

# Credential modes matching aliyun CLI
CREDENTIAL_MODES = ["AK", "StsToken", "RamRoleArn", "EcsRamRole", "OAuth", "External", "ChainableRamRoleArn"]

# Fields definition for each credential mode
# Each field: (name, label, sensitive)
MODE_FIELDS: dict[str, list[tuple[str, str, bool]]] = {
    "ChainableRamRoleArn": [
        ("ram_role_arn", "RAM Role ARN", False),
        ("ram_session_name", "Session Name", False),
    ],
    "External": [
        ("process_command", "External command", False),
        ("external_cache_ttl", "Cache TTL (seconds)", False),
    ],
    "AK": [
        ("access_key_id", "AccessKey ID", True),
        ("access_key_secret", "AccessKey Secret", True),
    ],
    "StsToken": [
        ("access_key_id", "AccessKey ID", True),
        ("access_key_secret", "AccessKey Secret", True),
        ("sts_token", "STS Token", True),
        ("sts_expiration", "STS Expiration", False),
    ],
    "RamRoleArn": [
        ("access_key_id", "AccessKey ID", True),
        ("access_key_secret", "AccessKey Secret", True),
        ("ram_role_arn", "RAM Role ARN", False),
        ("ram_session_name", "Session Name", False),
    ],
    "EcsRamRole": [
        # 角色名非敏感且可留空(留空时由 ECS 元数据服务自动发现),label 保持简洁字面量:
        # 「留空自动发现」提示由 TUI/Web 作为独立可翻译文案单独追加。
        ("ram_role_name", "ECS RAM Role Name", False),
    ],
    "OAuth": [
        ("oauth_site_type", "OAuth Site Type", False),
        ("oauth_access_token", "OAuth Access Token", True),
        ("oauth_refresh_token", "OAuth Refresh Token", True),
        ("oauth_access_token_expire", "OAuth Access Token Expire", False),
        ("oauth_refresh_token_expire", "OAuth Refresh Token Expire", False),
        ("access_key_id", "AccessKey ID", True),
        ("access_key_secret", "AccessKey Secret", True),
        ("sts_token", "STS Token", True),
        ("sts_expiration", "STS Expiration", False),
    ],
}

# Display names for credential modes (English, translatable via i18n)
MODE_DISPLAY_NAMES: dict[str, str] = {
    "ChainableRamRoleArn": "Chained RAM role",
    "External": "External command",
    "AK": "AccessKey",
    "StsToken": "STS Token",
    "RamRoleArn": "RAM Role",
    "EcsRamRole": "ECS RAM Role",
    "OAuth": "OAuth Login (Browser)",
}

# Required subset of MODE_FIELDS per mode. EcsRamRole's role name is optional
# (empty means "auto-detect from ECS metadata"), and Alibaba Cloud OAuth does
# not always return refresh_expires_in, so callers must not treat every declared
# field as mandatory.
MODE_REQUIRED_FIELDS: dict[str, set[str]] = {
    "ChainableRamRoleArn": {"source", "ram_role_arn"},
    "External": {"process_command"},
    "AK": {"access_key_id", "access_key_secret"},
    "StsToken": {"access_key_id", "access_key_secret", "sts_token", "sts_expiration"},
    "RamRoleArn": {"access_key_id", "access_key_secret", "ram_role_arn", "ram_session_name"},
    "EcsRamRole": set(),
    "OAuth": {
        "oauth_site_type",
        "oauth_access_token",
        "oauth_refresh_token",
        "oauth_access_token_expire",
        "access_key_id",
        "access_key_secret",
        "sts_token",
        "sts_expiration",
    },
}


@dataclass
class AliyunCredential:
    mode: str = "AK"
    access_key_id: str = ""
    access_key_secret: str = ""
    region_id: str = field(default=DEFAULT_REGION)
    sts_token: str = ""
    sts_expiration: int = 0
    ram_role_arn: str = ""
    ram_session_name: str = ""
    # ECS instance RAM role name; empty means "discover from ECS metadata".
    ram_role_name: str = ""
    process_command: str = field(default="", repr=False)
    # None detects TTL from the returned expiration, falling back to one hour.
    external_cache_ttl: int | None = None
    source: "AliyunCredential | None" = field(default=None, repr=False)
    expired_seconds: int = 3600
    sts_region: str = ""
    oauth_site_type: str = ""
    oauth_access_token: str = ""
    oauth_refresh_token: str = ""
    oauth_access_token_expire: int = 0
    oauth_refresh_token_expire: int = 0
    # Persisted login generation; token refresh preserves it, explicit login replaces it.
    oauth_session_id: str = field(default="", repr=False)
    # Runtime-only origin metadata. It lets OAuth refresh reload the same
    # iac-code credential file after acquiring its cross-process lock without
    # changing the persisted credential schema.
    credential_source: str = field(default="", repr=False, compare=False)
    credential_source_path: str = field(default="", repr=False, compare=False)

    def refresh_from(self, credential: "AliyunCredential") -> None:
        """Replace this request-scoped credential without changing its object identity."""

        for credential_field in fields(self):
            setattr(self, credential_field.name, getattr(credential, credential_field.name))


_aliyun_credential_override: contextvars.ContextVar[AliyunCredential | None] = contextvars.ContextVar(
    "iac_code_aliyun_credential_override", default=None
)
_cloud_credential_lock_paths: contextvars.ContextVar[frozenset[str]] = contextvars.ContextVar(
    "iac_code_cloud_credential_lock_paths", default=frozenset()
)
_cloud_credential_thread_lock = threading.RLock()


@contextmanager
def _cloud_credential_file_lock(path: Path) -> Iterator[None]:
    """Serialize read-modify-write credential operations across threads and processes."""
    path = path.resolve(strict=False)
    lock_key = str(path)
    held_paths = _cloud_credential_lock_paths.get()
    if lock_key in held_paths:
        yield
        return

    with _cloud_credential_thread_lock:
        with cross_process_append_lock(path):
            token = _cloud_credential_lock_paths.set(held_paths | {lock_key})
            try:
                yield
            finally:
                _cloud_credential_lock_paths.reset(token)


def _copy_credential(target: AliyunCredential, source: AliyunCredential) -> None:
    for credential_field in fields(AliyunCredential):
        setattr(target, credential_field.name, getattr(source, credential_field.name))


def _credential_save_path(credential: AliyunCredential, config_path: str | None) -> Path:
    if config_path is not None:
        return Path(config_path).resolve(strict=False)
    if credential.credential_source == "iac_code" and credential.credential_source_path:
        return Path(credential.credential_source_path).resolve(strict=False)
    return get_cloud_credentials_path().resolve(strict=False)


class _CredentialSaveOperation(Protocol):
    def __call__(self, credential: AliyunCredential, config_path: str | None = None) -> None: ...


def _lock_cloud_credential_save(
    save_operation: _CredentialSaveOperation,
) -> _CredentialSaveOperation:
    @wraps(save_operation)
    def locked_save(credential: AliyunCredential, config_path: str | None = None) -> None:
        with _cloud_credential_file_lock(_credential_save_path(credential, config_path)):
            save_operation(credential, config_path)

    return locked_save


@contextmanager
def use_aliyun_credential(credential: AliyunCredential) -> Iterator[None]:
    token = _aliyun_credential_override.set(credential)
    try:
        yield
    finally:
        _aliyun_credential_override.reset(token)


def current_aliyun_credential_override() -> AliyunCredential | None:
    """Return only the request-scoped override, without consulting global credential sources."""

    return _aliyun_credential_override.get()


def mask_sensitive(value: str) -> str:
    """Mask a sensitive value with '*' characters of the same length."""
    if not value:
        return ""
    return "*" * len(value)


def _ecs_ram_role_credential(region_id: Any, ram_role_name: Any) -> AliyunCredential:
    """Build an EcsRamRole credential carrying only mode, region and role name.

    Signing for this mode is decided by ``mode`` alone: any AK/SK/STS/RamRoleArn/OAuth
    leftovers in the source YAML or aliyun CLI profile are dropped here so downstream
    call sites can never fall back to a static (possibly empty) AccessKey.
    """
    region = region_id if isinstance(region_id, str) and region_id else DEFAULT_REGION
    role_name = ram_role_name if isinstance(ram_role_name, str) else ""
    return AliyunCredential(mode="EcsRamRole", region_id=region, ram_role_name=role_name)


def _is_short_lived_access_token_sts_exchange_error(error: Exception) -> bool:
    return (
        getattr(error, "status_code", None) == 403
        and getattr(error, "error_code", None) == "access_denied"
        and "token expire time is too short" in str(error).casefold()
    )


class AliyunCredentials:
    @staticmethod
    def load(config_path: str | None = None) -> AliyunCredential | None:
        """Load credentials with priority: env vars > iac-code config > aliyun CLI config."""
        override = _aliyun_credential_override.get()
        if override is not None:
            return override

        # Try environment variables first
        access_key_id = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_ID")
        access_key_secret = os.environ.get("ALIBABA_CLOUD_ACCESS_KEY_SECRET")
        if access_key_id and access_key_secret:
            region_id = os.environ.get("ALIBABA_CLOUD_REGION_ID")
            if not region_id:
                # Env vars don't specify region — walk the file fallback chain:
                # iac-code config → aliyun CLI config → DEFAULT_REGION.
                iac_cred = AliyunCredentials._load_from_iac_code_config()
                if iac_cred and iac_cred.region_id:
                    region_id = iac_cred.region_id
                else:
                    cli_cred = AliyunCredentials._load_from_aliyun_cli(config_path)
                    region_id = (cli_cred.region_id if cli_cred else None) or DEFAULT_REGION
            sts_token = os.environ.get("ALIBABA_CLOUD_SECURITY_TOKEN", "")
            mode = "StsToken" if sts_token else "AK"
            return AliyunCredential(
                mode=mode,
                access_key_id=access_key_id,
                access_key_secret=access_key_secret,
                region_id=region_id,
                sts_token=sts_token,
            )

        # Try iac-code config
        if config_path is None:
            cred = AliyunCredentials._load_from_iac_code_config()
            if cred is not None:
                return cred

        # Fall back to aliyun CLI config
        return AliyunCredentials._load_from_aliyun_cli(config_path)

    @staticmethod
    def refresh_oauth_if_needed(
        credential: AliyunCredential,
        *,
        oauth_client: Any | None = None,
        now: int | None = None,
        save_callback: Callable[["AliyunCredential"], None] | None = None,
    ) -> AliyunCredential:
        """Refresh OAuth-backed STS credentials before Alibaba Cloud API use."""
        from iac_code.services.providers.aliyun_oauth import (
            ACCESS_TOKEN_SKEW_SECONDS,
            STS_SKEW_SECONDS,
            AliyunOAuthClient,
            AliyunOAuthError,
            AliyunOAuthReloginRequired,
            get_oauth_site,
            is_epoch_expired,
        )

        if credential.mode != "OAuth":
            return credential

        current = int(time.time()) if now is None else now
        has_sts = bool(credential.access_key_id and credential.access_key_secret and credential.sts_token)
        if has_sts and not is_epoch_expired(credential.sts_expiration, current, STS_SKEW_SECONDS):
            return credential
        if not credential.oauth_site_type:
            raise AliyunOAuthReloginRequired(_("Alibaba Cloud OAuth site is missing."))

        source_path = (
            Path(credential.credential_source_path).resolve(strict=False)
            if save_callback is None
            and credential.credential_source == "iac_code"
            and credential.credential_source_path
            else None
        )
        lock = _cloud_credential_file_lock(source_path) if source_path is not None else nullcontext()
        with lock:
            if source_path is not None:
                stored = AliyunCredentials._load_from_iac_code_path(source_path)
                if stored is None:
                    raise AliyunOAuthReloginRequired(_("Alibaba Cloud OAuth refresh token is missing."))
                _copy_credential(credential, stored)
                if credential.mode != "OAuth":
                    return credential

                # Another process may have completed the refresh while this
                # caller waited for the credential-file lock.
                has_sts = bool(credential.access_key_id and credential.access_key_secret and credential.sts_token)
                if has_sts and not is_epoch_expired(credential.sts_expiration, current, STS_SKEW_SECONDS):
                    return credential

            if not credential.oauth_site_type:
                raise AliyunOAuthReloginRequired(_("Alibaba Cloud OAuth site is missing."))

            owns_client = oauth_client is None
            client = (
                AliyunOAuthClient(get_oauth_site(credential.oauth_site_type)) if oauth_client is None else oauth_client
            )

            try:
                refreshed_access_token = False
                if is_epoch_expired(credential.oauth_access_token_expire, current, ACCESS_TOKEN_SKEW_SECONDS):
                    if not credential.oauth_refresh_token:
                        raise AliyunOAuthReloginRequired(_("Alibaba Cloud OAuth refresh token is missing."))
                    token = client.refresh_access_token(credential.oauth_refresh_token, now=current)
                    credential.oauth_access_token = token.access_token
                    credential.oauth_refresh_token = token.refresh_token
                    credential.oauth_access_token_expire = token.access_token_expire
                    credential.oauth_refresh_token_expire = token.refresh_token_expire
                    refreshed_access_token = True
                    # Refresh tokens rotate. Persist the replacement before any
                    # later network request so a transient STS exchange failure
                    # cannot strand the old, already-invalid token on disk.
                    (save_callback or AliyunCredentials.save)(credential)

                if not credential.oauth_access_token:
                    raise AliyunOAuthReloginRequired(_("Alibaba Cloud OAuth access token is missing."))

                try:
                    sts = client.exchange_access_token_for_sts(credential.oauth_access_token)
                except AliyunOAuthError as error:
                    if refreshed_access_token or not _is_short_lived_access_token_sts_exchange_error(error):
                        raise
                    if not credential.oauth_refresh_token:
                        raise AliyunOAuthReloginRequired(_("Alibaba Cloud OAuth refresh token is missing.")) from error
                    token = client.refresh_access_token(credential.oauth_refresh_token, now=current)
                    credential.oauth_access_token = token.access_token
                    credential.oauth_refresh_token = token.refresh_token
                    credential.oauth_access_token_expire = token.access_token_expire
                    credential.oauth_refresh_token_expire = token.refresh_token_expire
                    (save_callback or AliyunCredentials.save)(credential)
                    sts = client.exchange_access_token_for_sts(credential.oauth_access_token)
                credential.access_key_id = sts.access_key_id
                credential.access_key_secret = sts.access_key_secret
                credential.sts_token = sts.sts_token
                credential.sts_expiration = sts.sts_expiration

                (save_callback or AliyunCredentials.save)(credential)
                return credential
            finally:
                if owns_client:
                    client.close()

    @staticmethod
    def _load_from_iac_code_config() -> AliyunCredential | None:
        """Load credentials from ~/.iac-code/.cloud-credentials.yml."""
        return AliyunCredentials._load_from_iac_code_path(get_cloud_credentials_path())

    @staticmethod
    def _load_from_iac_code_path(path: Path) -> AliyunCredential | None:
        path = path.resolve(strict=False)
        cloud_creds = _load_yaml(path)
        aliyun_data = cloud_creds.get("aliyun")
        if not aliyun_data or not isinstance(aliyun_data, dict):
            return None

        mode = aliyun_data.get("mode", "AK")
        if mode not in CREDENTIAL_MODES:
            return None

        if mode == "ChainableRamRoleArn":
            from iac_code.services.providers.aliyun_role_chain import credential_from_data

            credential = credential_from_data(aliyun_data)
            credential.credential_source = "iac_code"
            credential.credential_source_path = str(path)
            return credential

        if mode == "EcsRamRole":
            credential = _ecs_ram_role_credential(
                aliyun_data.get("region_id", DEFAULT_REGION),
                aliyun_data.get("ram_role_name", ""),
            )
            credential.credential_source = "iac_code"
            credential.credential_source_path = str(path)
            return credential

        if mode == "External":
            from iac_code.services.providers.aliyun_external import split_process_command, validate_cache_ttl

            command = aliyun_data.get("process_command", "")
            split_process_command(command)
            return AliyunCredential(
                mode="External",
                region_id=aliyun_data.get("region_id") or DEFAULT_REGION,
                process_command=command,
                external_cache_ttl=validate_cache_ttl(aliyun_data.get("external_cache_ttl")),
                credential_source="iac_code",
                credential_source_path=str(path),
            )

        return AliyunCredential(
            mode=mode,
            access_key_id=aliyun_data.get("access_key_id", ""),
            access_key_secret=aliyun_data.get("access_key_secret", ""),
            region_id=aliyun_data.get("region_id", DEFAULT_REGION),
            sts_token=aliyun_data.get("sts_token", ""),
            sts_expiration=int(aliyun_data.get("sts_expiration") or 0),
            ram_role_arn=aliyun_data.get("ram_role_arn", ""),
            ram_session_name=aliyun_data.get("ram_session_name", ""),
            oauth_site_type=aliyun_data.get("oauth_site_type", ""),
            oauth_access_token=aliyun_data.get("oauth_access_token", ""),
            oauth_refresh_token=aliyun_data.get("oauth_refresh_token", ""),
            oauth_access_token_expire=int(aliyun_data.get("oauth_access_token_expire") or 0),
            oauth_refresh_token_expire=int(aliyun_data.get("oauth_refresh_token_expire") or 0),
            oauth_session_id=str(aliyun_data.get("oauth_session_id") or ""),
            credential_source="iac_code",
            credential_source_path=str(path),
        )

    @staticmethod
    def load_from_iac_code_config() -> AliyunCredential | None:
        """Load Alibaba Cloud credentials from iac-code cloud credentials only."""
        return AliyunCredentials._load_from_iac_code_config()

    @staticmethod
    def _load_from_aliyun_cli(config_path: str | None = None) -> AliyunCredential | None:
        """Load credentials from aliyun CLI config file (~/.aliyun/config.json)."""
        path = Path(config_path) if config_path else Path(DEFAULT_ALIYUN_CLI_CONFIG_PATH)
        if not path.exists():
            return None

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None

        if not isinstance(data, dict):
            return None

        raw_profiles = data.get("profiles", [])
        if not isinstance(raw_profiles, list):
            return None

        profiles = {
            profile["name"]: profile
            for profile in raw_profiles
            if isinstance(profile, dict) and isinstance(profile.get("name"), str)
        }
        profile = profiles.get("default")
        if not profile:
            return None

        mode = profile.get("mode", "AK")
        # Named CLI source_profile references are separate from native embedded sources.
        if mode == "ChainableRamRoleArn":
            return None
        # aliyun CLI 的 EcsRamRole profile 必须被显式识别:否则它会落入下面的通用分支,
        # 被当成「已配置但 AK 为空」的凭证,后续请求用空 AK 签名。
        if mode == "EcsRamRole":
            return _ecs_ram_role_credential(
                profile.get("region_id", DEFAULT_REGION),
                profile.get("ram_role_name", ""),
            )

        if mode == "External":
            from iac_code.services.providers.aliyun_external import split_process_command, validate_cache_ttl

            try:
                command = profile.get("process_command", "")
                split_process_command(command)
                ttl = validate_cache_ttl(profile.get("external_cache_ttl"))
            except ValueError:
                return None
            return AliyunCredential(
                mode="External",
                region_id=profile.get("region_id") or DEFAULT_REGION,
                process_command=command,
                external_cache_ttl=ttl,
                credential_source="aliyun_cli",
                credential_source_path=str(path.resolve()),
            )

        try:
            sts_expiration = int(profile.get("sts_expiration") or 0)
            oauth_access_token_expire = int(profile.get("oauth_access_token_expire") or 0)
            oauth_refresh_token_expire = int(profile.get("oauth_refresh_token_expire") or 0)
        except (TypeError, ValueError):
            return None

        return AliyunCredential(
            mode=mode,
            access_key_id=profile.get("access_key_id", ""),
            access_key_secret=profile.get("access_key_secret", ""),
            region_id=profile.get("region_id", DEFAULT_REGION),
            sts_token=profile.get("sts_token", ""),
            sts_expiration=sts_expiration,
            ram_role_arn=profile.get("ram_role_arn", ""),
            ram_session_name=profile.get("ram_session_name", ""),
            oauth_site_type=profile.get("oauth_site_type", ""),
            oauth_access_token=profile.get("oauth_access_token", ""),
            oauth_refresh_token=profile.get("oauth_refresh_token", ""),
            oauth_access_token_expire=oauth_access_token_expire,
            oauth_refresh_token_expire=oauth_refresh_token_expire,
            oauth_session_id=str(profile.get("oauth_session_id") or ""),
        )

    @staticmethod
    def load_from_aliyun_cli(config_path: str | None = None) -> AliyunCredential | None:
        """Public method to load credentials from aliyun CLI config only.

        Used by auth UI to display existing aliyun CLI config with masking.
        """
        return AliyunCredentials._load_from_aliyun_cli(config_path)

    @staticmethod
    @_lock_cloud_credential_save
    def save(
        credential: AliyunCredential,
        config_path: str | None = None,
    ) -> None:
        """Save credentials to ~/.iac-code/.cloud-credentials.yml."""
        if credential.mode == "OAuth" and (
            credential.credential_source != "iac_code" or not credential.oauth_session_id
        ):
            credential.oauth_session_id = uuid.uuid4().hex
        if config_path is not None:
            # For testing: save to specified path in aliyun CLI format
            AliyunCredentials._save_to_aliyun_cli_format(credential, config_path)
            return

        path = _credential_save_path(credential, config_path)
        cloud_creds = _load_yaml(path)

        aliyun_data: dict[str, Any] = {
            "mode": credential.mode,
            "region_id": credential.region_id,
        }
        if credential.mode == "OAuth" and credential.oauth_session_id:
            aliyun_data["oauth_session_id"] = credential.oauth_session_id

        # Save fields relevant to the credential mode
        mode_fields = MODE_FIELDS.get(credential.mode, [])
        for field_name, _label, _sensitive in mode_fields:
            value = getattr(credential, field_name, "")
            if value in ("", None):
                continue
            if (
                field_name
                in {
                    "sts_expiration",
                    "oauth_access_token_expire",
                    "oauth_refresh_token_expire",
                }
                and value == 0
            ):
                continue
            aliyun_data[field_name] = value

        if credential.mode == "ChainableRamRoleArn":
            from iac_code.services.providers.aliyun_role_chain import credential_data

            source = credential.source
            if source is not None and source.mode == "OAuth" and not source.oauth_session_id:
                source.oauth_session_id = uuid.uuid4().hex
            aliyun_data = credential_data(credential)

        cloud_creds["aliyun"] = aliyun_data
        _save_yaml(path, cloud_creds)
        credential.credential_source = "iac_code"
        credential.credential_source_path = str(path)

        # The dynamic-credential runtime caches one provider per (mode, role name, IMDSv1
        # policy); a saved configuration change must not keep serving the old provider.
        from iac_code.services.providers.aliyun_credentials_runtime import invalidate_aliyun_credential_runtime

        invalidate_aliyun_credential_runtime()
        from iac_code.services.providers.aliyun_external import retain_external_cache

        retain_external_cache(credential)
        from iac_code.services.providers.aliyun_role_chain import retain_role_chain_cache

        retain_role_chain_cache(credential)

    @staticmethod
    def _save_to_aliyun_cli_format(credential: AliyunCredential, config_path: str) -> None:
        """Save credentials in aliyun CLI JSON format (for testing)."""
        from typing import cast

        path = Path(config_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        data: dict[str, object] = {"current": "default", "profiles": []}
        if path.exists():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    data = loaded
            except (json.JSONDecodeError, OSError):
                pass

        updated_profile: dict[str, Any] = {
            "name": "default",
            "mode": credential.mode,
            "access_key_id": credential.access_key_id,
            "access_key_secret": credential.access_key_secret,
            "region_id": credential.region_id,
            "sts_token": credential.sts_token,
            "sts_expiration": credential.sts_expiration,
            "ram_role_arn": credential.ram_role_arn,
            "ram_session_name": credential.ram_session_name,
            "ram_role_name": credential.ram_role_name,
            "oauth_site_type": credential.oauth_site_type,
            "oauth_access_token": credential.oauth_access_token,
            "oauth_refresh_token": credential.oauth_refresh_token,
            "oauth_access_token_expire": credential.oauth_access_token_expire,
            "oauth_refresh_token_expire": credential.oauth_refresh_token_expire,
        }
        if credential.mode == "OAuth" and credential.oauth_session_id:
            updated_profile["oauth_session_id"] = credential.oauth_session_id

        if credential.mode == "External":
            updated_profile = {
                "name": "default",
                "mode": "External",
                "region_id": credential.region_id,
                "process_command": credential.process_command,
            }
            if credential.external_cache_ttl is not None:
                updated_profile["external_cache_ttl"] = credential.external_cache_ttl

        raw_profiles = data.get("profiles")
        profiles: list[dict[str, Any]] = (
            cast(list[dict[str, Any]], raw_profiles) if isinstance(raw_profiles, list) else []
        )

        for i, profile in enumerate(profiles):
            if isinstance(profile, dict) and profile.get("name") == "default":
                profiles[i] = updated_profile
                break
        else:
            profiles.append(updated_profile)

        data["profiles"] = profiles
        if "current" not in data:
            data["current"] = "default"

        path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    @staticmethod
    def is_configured(config_path: str | None = None) -> bool:
        """Check if credentials are available."""
        return AliyunCredentials.load(config_path=config_path) is not None
