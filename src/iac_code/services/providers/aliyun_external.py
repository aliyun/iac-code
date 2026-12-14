"""External credential commands and their process-local, secret-only-in-memory cache."""

from __future__ import annotations

import asyncio
import json
import math
import os
import shlex
import subprocess
import threading
import time
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any

from alibabacloud_credentials_api import ICredentialsProvider

from iac_code.config import get_cloud_credentials_path

if TYPE_CHECKING:
    from iac_code.services.providers.aliyun import AliyunCredential

DEFAULT_CACHE_TTL = 3600
MAX_CACHE_TTL = 365 * 24 * 3600
EXPIRATION_SKEW = 60
COMMAND_TIMEOUT = 30
MAX_OUTPUT_BYTES = 64 * 1024


class ExternalCredentialError(ValueError):
    """A fixed error code that never includes command output or credential material."""


def validate_cache_ttl(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= MAX_CACHE_TTL:
        raise ExternalCredentialError("external_credential_ttl_invalid")
    return value


def split_process_command(command: str, *, windows: bool | None = None) -> list[str]:
    if not isinstance(command, str) or not command.strip() or "\x00" in command:
        raise ExternalCredentialError("external_credential_command_invalid")
    windows = os.name == "nt" if windows is None else windows
    try:
        if not windows:
            args = shlex.split(command)
        else:
            # Windows backslashes are path separators, not POSIX escapes. Quotes
            # group arguments, including paths under Program Files and empty args.
            args = []
            token: list[str] = []
            quote = ""
            started = False
            index = 0
            while index < len(command):
                char = command[index]
                if quote:
                    if char == quote:
                        quote = ""
                    elif char == "\\" and quote == '"' and command[index + 1 : index + 2] == '"':
                        token.append('"')
                        index += 1
                    else:
                        token.append(char)
                elif char in {"'", '"'}:
                    quote = char
                    started = True
                elif char.isspace():
                    if started:
                        args.append("".join(token))
                        token, started = [], False
                else:
                    token.append(char)
                    started = True
                index += 1
            if quote:
                raise ValueError("unclosed quote")
            if started:
                args.append("".join(token))
        if not args or not args[0]:
            raise ValueError("empty command")
        return args
    except ValueError:
        raise ExternalCredentialError("external_credential_command_invalid") from None


def _run_command(command: str) -> bytes:
    from iac_code.desktop.external_env import guarded_command, popen_external, spawn_env_kwargs

    if os.environ.get("ALIBABA_CLOUD_DISABLE_EXTERNAL_PROCESS", "").lower() in {"1", "true"}:
        raise ExternalCredentialError("external_credential_disabled")
    args = split_process_command(command)
    try:
        process = popen_external(
            guarded_command(args),
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            **spawn_env_kwargs(),
        )
    except (OSError, ValueError):
        raise ExternalCredentialError("external_credential_process_failed") from None
    chunks: list[bytes] = []
    overflow = threading.Event()
    read_failed = threading.Event()
    finished = threading.Event()

    def read_output() -> None:
        size = 0
        try:
            if process.stdout is None:
                return
            while block := process.stdout.read(4096):
                size += len(block)
                if size > MAX_OUTPUT_BYTES:
                    overflow.set()
                    process.kill()
                    break
                chunks.append(block)
        except (OSError, ValueError):
            read_failed.set()
        finally:
            finished.set()

    reader = threading.Thread(target=read_output, daemon=True)
    reader.start()
    deadline = time.monotonic() + COMMAND_TIMEOUT
    try:
        process.wait(timeout=COMMAND_TIMEOUT)
        if not finished.wait(timeout=max(0, deadline - time.monotonic())):
            raise subprocess.TimeoutExpired(args[0], COMMAND_TIMEOUT)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        raise ExternalCredentialError("external_credential_timeout") from None
    finally:
        reader.join(timeout=1)
        if finished.is_set() and process.stdout is not None:
            process.stdout.close()
    if overflow.is_set():
        raise ExternalCredentialError("external_credential_output_too_large")
    if process.returncode != 0 or read_failed.is_set():
        raise ExternalCredentialError("external_credential_process_failed")
    return b"".join(chunks)


def _expiration(data: dict[str, Any], now: float) -> int | None:
    raw = next(
        (data[key] for key in ("sts_expiration", "expiration", "Expiration") if data.get(key) not in (None, "")),
        None,
    )
    try:
        if raw is None:
            relative = data.get("expires_in")
            if relative is None:
                return None
            if isinstance(relative, bool) or not isinstance(relative, (int, float)) or not math.isfinite(relative):
                raise ValueError
            return int(now + relative)
        if isinstance(raw, bool):
            raise ValueError
        if isinstance(raw, (int, float)) or (isinstance(raw, str) and raw.isdigit()):
            return int(raw)
        if isinstance(raw, str):
            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                raise ValueError
            return int(parsed.timestamp())
    except (ValueError, OverflowError, OSError):
        pass
    raise ExternalCredentialError("external_credential_expiration_invalid")


@dataclass(repr=False)
class _Snapshot:
    mode: str
    access_key_id: str
    access_key_secret: str
    security_token: str
    expiration: int | None
    fetched_at: float
    fetched_monotonic: float

    @property
    def suggested_ttl(self) -> int:
        if self.expiration is None:
            return DEFAULT_CACHE_TTL
        return min(MAX_CACHE_TTL, max(1, int(self.expiration - self.fetched_at - EXPIRATION_SKEW)))

    def ttl(self, configured: int | None) -> int:
        if self.expiration is not None:
            return min(configured or self.suggested_ttl, self.suggested_ttl)
        return configured or DEFAULT_CACHE_TTL


@dataclass(repr=False)
class _Entry:
    lock: Any = field(default_factory=threading.Lock)
    snapshot: _Snapshot | None = None


_cache_lock = threading.Lock()
_cache: OrderedDict[tuple[str, str], _Entry] = OrderedDict()


def _key(credential: AliyunCredential) -> tuple[str, str]:
    source = os.path.realpath(credential.credential_source_path or str(get_cloud_credentials_path()))
    return source, credential.process_command


def retain_external_cache(credential: AliyunCredential) -> None:
    """Discard old configurations while preserving an explicitly validated saved command."""
    if credential.mode == "ChainableRamRoleArn" and credential.source is not None:
        credential.source.credential_source_path = credential.credential_source_path
        credential = credential.source
    keep = _key(credential) if credential.mode == "External" else None
    with _cache_lock:
        for key in list(_cache):
            if key != keep:
                del _cache[key]


def clear_external_cache() -> None:
    with _cache_lock:
        _cache.clear()


def _entry(credential: AliyunCredential) -> _Entry:
    key = _key(credential)
    with _cache_lock:
        entry = _cache.setdefault(key, _Entry())
        _cache.move_to_end(key)
        while len(_cache) > 8:
            _cache.popitem(last=False)
        return entry


def _usable(snapshot: _Snapshot, ttl: int | None) -> bool:
    return time.monotonic() < snapshot.fetched_monotonic + snapshot.ttl(ttl) and (
        snapshot.expiration is None or snapshot.expiration > time.time() + EXPIRATION_SKEW
    )


def _fetch(credential: AliyunCredential, *, force: bool = False) -> _Snapshot:
    if os.environ.get("ALIBABA_CLOUD_DISABLE_EXTERNAL_PROCESS", "").lower() in {"1", "true"}:
        raise ExternalCredentialError("external_credential_disabled")
    validate_cache_ttl(credential.external_cache_ttl)
    split_process_command(credential.process_command)
    entry = _entry(credential)
    with entry.lock:
        if not force and entry.snapshot is not None and _usable(entry.snapshot, credential.external_cache_ttl):
            return entry.snapshot
        # Failed validation or refresh must not leave a previous result available.
        entry.snapshot = None
        output = _run_command(credential.process_command)
        try:
            data = json.loads(output.decode("utf-8"))
        except (UnicodeError, ValueError, RecursionError):
            raise ExternalCredentialError("external_credential_response_invalid") from None
        if (
            not isinstance(data, dict)
            or not isinstance(data.get("mode"), str)
            or data["mode"] not in {"AK", "StsToken"}
        ):
            raise ExternalCredentialError("external_credential_response_invalid")
        for key in ("access_key_id", "access_key_secret"):
            if not isinstance(data.get(key), str) or not data[key].strip():
                raise ExternalCredentialError("external_credential_response_invalid")
        token = data.get("sts_token", "") if data["mode"] == "StsToken" else ""
        if data["mode"] == "StsToken" and (not isinstance(token, str) or not token.strip()):
            raise ExternalCredentialError("external_credential_response_invalid")
        now = time.time()
        expiration = _expiration(data, now)
        if expiration is not None and expiration > 253402300799:  # Last valid Unix second in year 9999.
            raise ExternalCredentialError("external_credential_expiration_invalid")
        if expiration is not None and expiration <= now + EXPIRATION_SKEW:
            raise ExternalCredentialError("external_credential_expired")
        entry.snapshot = _Snapshot(
            data["mode"], data["access_key_id"], data["access_key_secret"], token, expiration, now, time.monotonic()
        )
        return entry.snapshot


def external_cache_summary(credential: AliyunCredential) -> dict[str, Any]:
    """Read metadata without executing the command or exposing generated credentials."""
    with _cache_lock:
        entry = _cache.get(_key(credential))
    snapshot = entry.snapshot if entry is not None else None
    cached = snapshot is not None and _usable(snapshot, credential.external_cache_ttl)
    return {
        "cached": cached,
        "credentialMode": snapshot.mode if snapshot is not None else None,
        "credentialExpiration": snapshot.expiration if snapshot is not None else None,
        "suggestedTtl": snapshot.suggested_ttl if snapshot is not None else DEFAULT_CACHE_TTL,
        "effectiveTtl": snapshot.ttl(credential.external_cache_ttl)
        if snapshot is not None
        else (credential.external_cache_ttl or DEFAULT_CACHE_TTL),
        "cachedUntil": (
            int(snapshot.fetched_at + snapshot.ttl(credential.external_cache_ttl)) if snapshot is not None else None
        ),
    }


def validate_external_credential(credential: AliyunCredential) -> dict[str, Any]:
    _fetch(credential, force=True)
    return external_cache_summary(credential)


class ExternalCredentialsProvider(ICredentialsProvider):
    def __init__(self, credential: AliyunCredential) -> None:
        self._credential = credential

    def get_credentials(self) -> Any:
        from alibabacloud_credentials.provider.refreshable import Credentials

        snapshot = _fetch(self._credential)
        fields: dict[str, Any] = {
            "access_key_id": snapshot.access_key_id,
            "access_key_secret": snapshot.access_key_secret,
            "provider_name": self.get_provider_name(),
        }
        if snapshot.security_token:
            fields["security_token"] = snapshot.security_token
        if snapshot.expiration is not None:
            fields["expiration"] = snapshot.expiration
        return Credentials(**fields)

    async def get_credentials_async(self) -> Any:
        return await asyncio.to_thread(self.get_credentials)

    def get_provider_name(self) -> str:
        return "external"
