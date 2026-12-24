"""Shared read path safety checks for tool access."""

from __future__ import annotations

import os
import sys
import tempfile
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path
from typing import Literal, overload

from iac_code.i18n import _, translate_message
from iac_code.types.permissions import PermissionDecisionReason, PermissionResult
from iac_code.utils.platform import normalize_user_path

_BASE_SENSITIVE_PATHS = [
    ".git/",
    ".git",
    ".iac-code/",
    ".iac-code",
    ".iac-code/.credentials.yml",
    ".iac-code/.cloud-credentials.yml",
    ".bashrc",
    ".zshrc",
    ".profile",
    ".bash_profile",
    ".ssh/",
    ".ssh",
    ".env",
    ".aliyun/",
    ".aliyun",
    ".alibabacloud/",
    ".alibabacloud",
    ".aws/credentials",
]

_WINDOWS_SENSITIVE_PATHS = [
    "AppData/Roaming/Microsoft/Windows/PowerShell",
    "AppData/Local/Microsoft/Credentials",
    "ntuser.dat",
]


class _SensitivePaths(Sequence[str]):
    """Platform-sensitive sequence used by bash safety checks and read checks."""

    def _paths(self) -> list[str]:
        paths = list(_BASE_SENSITIVE_PATHS)
        if sys.platform == "win32":
            paths.extend(_WINDOWS_SENSITIVE_PATHS)
        return paths

    def __contains__(self, value: object) -> bool:
        return value in self._paths()

    @overload
    def __getitem__(self, index: int) -> str: ...

    @overload
    def __getitem__(self, index: slice) -> Sequence[str]: ...

    def __getitem__(self, index: int | slice) -> str | Sequence[str]:
        return self._paths()[index]

    def __iter__(self) -> Iterator[str]:
        return iter(self._paths())

    def __len__(self) -> int:
        return len(self._paths())

    def __repr__(self) -> str:
        return repr(self._paths())


SENSITIVE_PATHS: Sequence[str] = _SensitivePaths()
KNOWLEDGE_PREFIX = "knowledge://"
_write_policy_language: ContextVar[str | None] = ContextVar("write_policy_language", default=None)
_cwd_only_writes: ContextVar[bool] = ContextVar("cwd_only_writes", default=False)


@contextmanager
def request_write_policy(*, language: str | None = None, cwd_only: bool = False) -> Iterator[None]:
    """Protect application files and optionally confine request writes to cwd."""
    token = _write_policy_language.set(language or _write_policy_language.get() or "en")
    cwd_token = _cwd_only_writes.set(cwd_only or _cwd_only_writes.get())
    try:
        yield
    finally:
        _cwd_only_writes.reset(cwd_token)
        _write_policy_language.reset(token)


def cwd_only_write_language() -> str | None:
    return _write_policy_language.get() if _cwd_only_writes.get() else None


def _normalize_for_platform(path: str, *, case_insensitive: bool | None = None) -> str:
    normalized = path.replace("\\", "/")
    if case_insensitive is None:
        case_insensitive = sys.platform == "win32"
    if case_insensitive:
        return normalized.casefold()
    return normalized


@dataclass(frozen=True)
class ReadPathDecision:
    """Read path permission decision."""

    behavior: Literal["allow", "ask", "deny"]
    reason_type: str = ""
    detail: str = ""

    def to_permission_result(self) -> PermissionResult:
        if self.behavior == "allow":
            return PermissionResult(behavior="passthrough")
        if self.behavior == "deny":
            return PermissionResult(
                behavior="deny",
                message=self.detail,
                reason=PermissionDecisionReason(type=self.reason_type, detail=self.detail),
            )
        return PermissionResult(
            behavior="ask",
            message=self.detail,
            reason=PermissionDecisionReason(type=self.reason_type, detail=self.detail),
        )


@dataclass(frozen=True)
class ReadPathResolution:
    """Resolved read path and whether it came from a relative read root."""

    path: str
    used_relative_root: bool = False


def _build_sensitive_lookups(
    sensitive_paths: Sequence[str] = SENSITIVE_PATHS,
    *,
    case_insensitive: bool | None = None,
) -> tuple[frozenset[str], tuple[str, ...]]:
    single: set[str] = set()
    multi: list[str] = []
    for entry in sensitive_paths:
        cleaned = _normalize_for_platform(entry.rstrip("/"), case_insensitive=case_insensitive)
        if not cleaned:
            continue
        if "/" in cleaned:
            multi.append(cleaned)
        else:
            single.add(cleaned)
    return frozenset(single), tuple(multi)


def _path_hits_sensitive(
    abs_norm: str,
    sensitive_paths: Sequence[str] = SENSITIVE_PATHS,
    *,
    case_insensitive: bool | None = None,
) -> bool:
    """Return True when a normalized absolute path touches a sensitive path."""
    if case_insensitive is None:
        case_insensitive = sys.platform in {"win32", "darwin"}
    sensitive_single, sensitive_multi = _build_sensitive_lookups(
        sensitive_paths,
        case_insensitive=case_insensitive,
    )
    normalized = _normalize_for_platform(abs_norm, case_insensitive=case_insensitive)
    parts = normalized.split("/")
    if any(part in sensitive_single for part in parts):
        return True
    return any(sub in normalized for sub in sensitive_multi)


def is_sensitive_path(path: str) -> bool:
    """Return True when a path matches a sensitive path pattern."""
    return _path_hits_sensitive(resolve_candidate(path, os.getcwd()))


def resolve_candidate(path: str, cwd: str) -> str:
    """Resolve a user-supplied path relative to cwd for safety checks."""
    normalized_path = os.path.expanduser(normalize_user_path(path))
    return _resolve_normalized_candidate(normalized_path, cwd)


def _resolve_normalized_candidate(normalized_path: str, cwd: str) -> str:
    if os.path.isabs(normalized_path):
        return os.path.realpath(normalized_path)
    return os.path.realpath(os.path.join(cwd, normalized_path))


def is_knowledge_path(path: str) -> bool:
    return path.lower().startswith(KNOWLEDGE_PREFIX)


def get_knowledge_root() -> Path:
    return (get_iac_code_application_root() / "knowledge").resolve()


def knowledge_uri(path: str | Path) -> str:
    """Use a stable logical address for real files within the installed Wiki."""
    try:
        relative = Path(path).resolve().relative_to(get_knowledge_root())
    except (OSError, ValueError, RuntimeError):
        return str(path)
    return KNOWLEDGE_PREFIX + (relative.as_posix() if relative.parts else "")


def knowledge_allowed_roots(path: str, roots: list[str]) -> list[str]:
    """Intersect existing read permissions with the logical namespace boundary."""
    if not is_knowledge_path(path):
        return roots
    wiki = str(get_knowledge_root())
    return [
        wiki if _path_is_under(wiki, root) else root
        for root in roots
        if _path_is_under(wiki, root) or _path_is_under(root, wiki)
    ]


def _resolve_knowledge_path(path: str) -> str:
    relative = path[len(KNOWLEDGE_PREFIX) :].replace("\\", "/")
    parts = relative.split("/")
    if (
        relative.startswith("/")
        or ".." in parts
        or any(c in relative for c in ":%?#")
        or any(ord(c) < 32 for c in relative)
    ):
        raise ValueError("Knowledge path must stay inside knowledge://")
    root = get_knowledge_root()
    resolved = root.joinpath(*parts).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError("Knowledge path must stay inside knowledge://")
    return str(resolved)


def resolve_read_path_with_source(
    path: str,
    cwd: str,
    *,
    relative_read_directories: list[str] | None = None,
) -> ReadPathResolution:
    """Resolve a read path from cwd, then from explicit relative read roots.

    Relative read roots let bundled/pipeline skills use stable links like
    ``references/foo.md`` even when the user's cwd is a project directory.
    Symlinks are followed by ``resolve_candidate``; permission checks must
    validate the final real path before execution.
    """
    if is_knowledge_path(path):
        return ReadPathResolution(path=_resolve_knowledge_path(path))
    normalized_path = os.path.expanduser(normalize_user_path(path))
    primary = _resolve_normalized_candidate(normalized_path, cwd)
    if os.path.isabs(normalized_path) or os.path.exists(primary):
        return ReadPathResolution(path=primary)

    for root in relative_read_directories or []:
        candidate = _resolve_normalized_candidate(normalized_path, root)
        if os.path.exists(candidate):
            return ReadPathResolution(path=candidate, used_relative_root=True)

    return ReadPathResolution(path=primary)


def resolve_read_path(
    path: str,
    cwd: str,
    *,
    relative_read_directories: list[str] | None = None,
) -> str:
    return resolve_read_path_with_source(
        path,
        cwd,
        relative_read_directories=relative_read_directories,
    ).path


def get_iac_code_application_root() -> Path:
    """Return the installed iac_code package root."""
    return Path(__file__).resolve().parents[1]


def _path_is_under(path: str, root: str) -> bool:
    def contains(candidate: str, base: str) -> bool:
        return candidate == base or candidate.startswith(base.rstrip("/") + "/")

    root_real_raw = os.path.realpath(root)
    path_r = _normalize_for_platform(os.path.realpath(path))
    root_r = _normalize_for_platform(root_real_raw)
    if contains(path_r, root_r):
        return True
    # The macOS probe creates a temporary file, invalidating concurrent directory cursors.
    # Only probe if case folding would change the containment decision.
    return (
        sys.platform == "darwin"
        and contains(path_r.casefold(), root_r.casefold())
        and not _path_case_sensitive(root_real_raw)
    )


def _path_case_sensitive(root: str) -> bool:
    probe_dir = _existing_probe_dir(root)
    if probe_dir is None:
        return True
    try:
        fd, probe_path = tempfile.mkstemp(prefix=".iac-code-case-", dir=probe_dir)
    except OSError:
        return True
    os.close(fd)
    alternate = os.path.join(probe_dir, os.path.basename(probe_path).swapcase())
    try:
        return not os.path.exists(alternate)
    finally:
        try:
            os.unlink(probe_path)
        except OSError:
            pass


def _existing_probe_dir(path: str) -> str | None:
    candidate = path if os.path.isdir(path) else os.path.dirname(path)
    while candidate and not os.path.isdir(candidate):
        parent = os.path.dirname(candidate)
        if parent == candidate:
            return None
        candidate = parent
    return candidate or None


def _is_in_allowed_roots(path: str, roots: list[str]) -> bool:
    return any(_path_is_under(path, root) for root in roots if root)


def check_read_path(
    path: str,
    *,
    cwd: str,
    additional_directories: list[str],
    trusted_read_directories: list[str],
    relative_read_directories: list[str] | None = None,
    strict_read_directories: list[str] | None = None,
    read_path_violation_behavior: Literal["ask", "deny"] = "ask",
) -> ReadPathDecision:
    """Decide whether a read path is safe or should ask for confirmation."""
    decision, _resolution = check_read_path_with_resolution(
        path,
        cwd=cwd,
        additional_directories=additional_directories,
        trusted_read_directories=trusted_read_directories,
        relative_read_directories=relative_read_directories,
        strict_read_directories=strict_read_directories,
        read_path_violation_behavior=read_path_violation_behavior,
    )
    return decision


def check_read_path_with_resolution(
    path: str,
    *,
    cwd: str,
    additional_directories: list[str],
    trusted_read_directories: list[str],
    relative_read_directories: list[str] | None = None,
    strict_read_directories: list[str] | None = None,
    read_path_violation_behavior: Literal["ask", "deny"] = "ask",
) -> tuple[ReadPathDecision, ReadPathResolution]:
    """Resolve a read path once and return both its decision and physical path."""
    try:
        resolution = resolve_read_path_with_source(
            path,
            cwd,
            relative_read_directories=relative_read_directories,
        )
    except (ValueError, OSError, RuntimeError):
        if not is_knowledge_path(path):
            raise
        return ReadPathDecision(
            "deny",
            reason_type="path_constraint",
            detail=_("path outside allowed read directories"),
        ), ReadPathResolution(path=path)
    resolved = resolution.path

    if strict_read_directories:
        if _is_in_allowed_roots(resolved, strict_read_directories):
            return ReadPathDecision("allow"), resolution
        return (
            ReadPathDecision(
                read_path_violation_behavior,
                reason_type="path_constraint",
                detail=_("path outside allowed read directories"),
            ),
            resolution,
        )

    if _is_in_allowed_roots(resolved, trusted_read_directories):
        return ReadPathDecision("allow"), resolution

    if _path_hits_sensitive(resolved):
        return (
            ReadPathDecision("ask", reason_type="safety_check", detail=_("read touches a sensitive path")),
            resolution,
        )

    allowed_roots = [
        cwd,
        *additional_directories,
        str(get_iac_code_application_root()),
    ]
    if _is_in_allowed_roots(resolved, allowed_roots):
        return ReadPathDecision("allow"), resolution

    return (
        ReadPathDecision("ask", reason_type="path_constraint", detail=_("path outside allowed directories")),
        resolution,
    )


def check_protected_write_path(path: str, *, cwd: str) -> ReadPathDecision | None:
    """Apply request write boundaries before configurable permission rules."""
    language = _write_policy_language.get()
    if language is None:
        return None
    resolved = resolve_candidate(path, cwd)
    if _cwd_only_writes.get() and not _path_is_under(resolved, cwd):
        return ReadPathDecision(
            "deny",
            reason_type="path_constraint",
            detail=translate_message("Files can only be written under {cwd}.", language=language).format(cwd="./"),
        )
    if _path_is_under(resolved, str(get_iac_code_application_root())):
        return ReadPathDecision(
            "deny",
            reason_type="path_constraint",
            detail=translate_message(
                "The iac-code installation directory is read-only. Write generated files under {cwd}.",
                language=language,
            ).format(cwd="./"),
        )
    if _cwd_only_writes.get():
        from iac_code.tools.safe_file_io import validate_safe_write_path

        try:
            validate_safe_write_path(path, cwd=cwd, language=language)
        except (OSError, ValueError) as error:
            return ReadPathDecision("deny", reason_type="path_constraint", detail=str(error))
    return None


def check_write_path(
    path: str,
    *,
    cwd: str,
    additional_directories: list[str],
) -> ReadPathDecision:
    """Decide whether a write path is safe or should ask for confirmation."""
    if is_knowledge_path(path):
        return ReadPathDecision("deny", reason_type="path_constraint", detail=_("path outside allowed directories"))
    if decision := check_protected_write_path(path, cwd=cwd):
        return decision
    resolved = resolve_candidate(path, cwd)

    if _path_hits_sensitive(resolved):
        return ReadPathDecision("ask", reason_type="safety_check", detail=_("write touches a sensitive path"))

    allowed_roots = [
        cwd,
        *additional_directories,
    ]
    if _is_in_allowed_roots(resolved, allowed_roots):
        return ReadPathDecision("allow")

    return ReadPathDecision("ask", reason_type="path_constraint", detail=_("path outside allowed directories"))
