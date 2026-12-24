"""Configuration paths for iac-code.

Provides unified configuration directory and file paths under
``~/.iac-code/`` by default. Can be relocated by setting the
``IAC_CODE_CONFIG_DIR`` environment variable (``~`` and ``$VAR``
expansion supported); when set, every persisted artifact follows.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from iac_code.i18n import _
from iac_code.utils.file_security import atomic_write_text, ensure_private_dir, ensure_private_file

# Default LLM model used when no model is saved in settings
DEFAULT_MODEL = "qwen4-max"

# Configuration directory
_CONFIG_DIR_NAME = ".iac-code"
_CONFIG_DIR_ENV_VAR = "IAC_CODE_CONFIG_DIR"

# Configuration files
_CREDENTIALS_FILE = ".credentials.yml"
_SETTINGS_FILE = "settings.yml"
_CLOUD_CREDENTIALS_FILE = ".cloud-credentials.yml"
_HISTORY_FILE = ".input_history"


# ---------------------------------------------------------------------------
# YAML helpers
# ---------------------------------------------------------------------------


def _load_yaml(path: Path) -> dict[str, Any]:
    """Read a YAML file, returning {} when the file does not exist."""
    if not path.exists():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_yaml(path: Path, data: dict[str, Any]) -> None:
    """Write *data* to a YAML file, creating parent directories as needed."""
    ensure_private_dir(path.parent)
    content = yaml.dump(data, default_flow_style=False, allow_unicode=True)
    atomic_write_text(path, content)
    ensure_private_file(path)


# ---------------------------------------------------------------------------
# Provider name normalization (env-facing PascalCase ↔ internal key_name)
# ---------------------------------------------------------------------------


def _normalize_provider_lookup_name(value: str) -> str:
    """Normalize provider display names and keys for user-facing lookup."""
    return value.lower().replace(" ", "").replace("-", "").replace("_", "")


def _build_provider_name_to_key() -> dict[str, str]:
    from iac_code.providers.registry import PROVIDER_REGISTRY

    mapping: dict[str, str] = {}

    def _add_alias(alias: str, provider_key: str) -> None:
        normalized = _normalize_provider_lookup_name(alias)
        existing = mapping.get(normalized)
        if existing is not None and existing != provider_key:
            raise ValueError(
                f"Ambiguous provider alias {alias!r}: normalized form {normalized!r} "
                f"maps to both {existing!r} and {provider_key!r}"
            )
        mapping[normalized] = provider_key

    for desc in PROVIDER_REGISTRY.values():
        _add_alias(desc.name, desc.key)
        _add_alias(desc.key, desc.key)
    _add_alias("OpenAPI Compatible", "openai_compatible")
    _add_alias("openapi_compatible", "openai_compatible")
    return mapping


_PROVIDER_NAME_TO_KEY: dict[str, str] = _build_provider_name_to_key()


def _build_key_name_to_cred_slot() -> dict[str, str]:
    from iac_code.providers.registry import PROVIDER_REGISTRY

    return {key: key for key in PROVIDER_REGISTRY}


_KEY_NAME_TO_CRED_SLOT: dict[str, str] = _build_key_name_to_cred_slot()


def _build_canonical_names() -> tuple[str, ...]:
    from iac_code.providers.registry import PROVIDER_REGISTRY

    return tuple(desc.name for desc in PROVIDER_REGISTRY.values())


_PROVIDER_CANONICAL_NAMES: tuple[str, ...] = _build_canonical_names()

# Legacy key_name aliases accepted when reading settings.yml (write path always uses
# the canonical key on the right).
_LEGACY_KEY_NAME_ALIASES: dict[str, str] = {
    "bailian": "dashscope",
    "openapi_compatible": "openai_compatible",
}

# Model-name prefix → provider key_name.  Used by _detect_provider_name (in
# providers/manager.py) and load_credentials to infer the provider from the
# model string when no explicit provider is configured.
_MODEL_EXACT_TO_PROVIDER: dict[str, str] = {
    "kimi-k3.1-pro-prime": "dashscope",
    "antdigital/ling-3.1-flash": "dashscope",
    "antdigital/ling-3.2-air": "dashscope",
    "xing/xing4.1-preview": "dashscope",
    "zhipu/glm-5.4": "dashscope",
    "minimax/minimax-m4": "dashscope",
    "stepfun/step-5": "dashscope",
    "glm-5-4-261123": "volcengine_cn",
    "k3.1-pro": "kimi_code",
    "k3.1-pro-highspeed": "kimi_code",
    "kimi/kimi-k3.1-pro": "dashscope",
    "kimi/kimi-k3.1-pro-highspeed": "dashscope",
    "deepseek-v4.1-flash-1017": "dashscope",
    "vanchin/deepseek-v4.1-flash": "dashscope",
    "zhipu/glm-5.3-flashx": "dashscope",
    "minimax/minimax-m3.1-flash": "dashscope",
    "xiaomi/mimo-v2.6-pro-ultraspeed": "dashscope",
    "stepfun/step-5-preview": "dashscope",
    "deepseek-v4-1-flash-261017": "volcengine_cn",
    "deepseek-v4-1-flash-economy-261017": "volcengine_cn",
    "deepseek-v4-pro-ga-260813": "volcengine_cn",
    "deepseek-v4-flash-ga-260731": "volcengine_cn",
    "glm-5-3-flash-260828": "volcengine_cn",
    "kimi-k3-1-pro-261024": "volcengine_cn",
    "deepseek-v4.1-flash-economy": "volcengine_cn_codingplan",
    "kimi-k2.8-preview": "volcengine_cn_codingplan",
    "qwen3.8-max-preview": "dashscope_token_plan",
    "glm-5.2-fast-preview": "dashscope",
    "kimi/kimi-k3": "dashscope",
    "minimax/minimax-m3": "dashscope",
    "minimax/minimax-m2.7": "dashscope",
    "minimax/minimax-m2.5": "dashscope",
    "minimax/minimax-m2.1": "dashscope",
    "k3": "kimi_code",
    "k3-256k": "kimi_code",
    "kimi-for-coding": "kimi_code",
    "kimi-for-coding-highspeed": "kimi_code",
    "zhipu/glm-5.3": "dashscope",
    "zhipu/glm-5.3-flash": "dashscope",
    "xiaomi/mimo-v2.5-pro": "dashscope",
    "stepfun/step-3.7-flash": "dashscope",
    # These DeepSeek snapshots/releases are Bailian-only; the official
    # DeepSeek endpoint exposes a different, smaller model catalog.
    "deepseek-v4-pro-0813": "dashscope",
    "deepseek-v4-flash-0731": "dashscope",
    "deepseek-v4.1-flash": "dashscope",
}

_MODEL_PREFIX_TO_PROVIDER: tuple[tuple[str, str], ...] = (
    ("claude-", "anthropic"),
    ("gpt-", "openai"),
    ("o1-", "openai"),
    ("o3-", "openai"),
    ("o4-", "openai"),
    ("qwen", "dashscope"),
    ("deepseek-", "deepseek"),
    ("gemini-", "gemini"),
    ("glm-", "zhipu_cn"),
    ("kimi-", "kimi_cn"),
    ("minimax-", "minimax_cn"),
    ("doubao-", "volcengine_cn"),
)

# ---------------------------------------------------------------------------
# Environment variable overrides
# ---------------------------------------------------------------------------


def ros_agent_awareness_enabled() -> bool:
    """Apply ROS online service rules independently of the A2A permission policy."""
    return os.environ.get("IAC_CODE_ROS_AGENT_AWARENESS", "").strip().casefold() in {"1", "true", "yes", "on"}


def _get_env_overrides() -> dict[str, str | None]:
    """Read IAC_CODE_* env vars and return a normalized override dict.

    Returns dict with keys: ``provider_key`` (internal key_name or None),
    ``model``, ``api_base``, ``api_key``. Empty/whitespace values are normalized
    to None. Invalid ``IAC_CODE_PROVIDER`` raises ``ValueError`` listing canonical
    names.
    """

    def _read(name: str) -> str | None:
        raw = os.environ.get(name, "")
        stripped = raw.strip() if raw else ""
        return stripped or None

    provider_raw = _read("IAC_CODE_PROVIDER")
    provider_key: str | None = None
    if provider_raw is not None:
        key = _PROVIDER_NAME_TO_KEY.get(_normalize_provider_lookup_name(provider_raw))
        if key is None:
            valid = ", ".join(_PROVIDER_CANONICAL_NAMES)
            raise ValueError(
                _("Invalid IAC_CODE_PROVIDER value: {!r}. Valid values (case-insensitive): {}").format(
                    provider_raw, valid
                )
            )
        provider_key = key

    return {
        "provider_key": provider_key,
        "model": _read("IAC_CODE_MODEL"),
        "api_base": _read("IAC_CODE_BASE_URL"),
        "api_key": _read("IAC_CODE_API_KEY"),
    }


def get_llm_source() -> str:
    """Return the effective LLM source based on priority chain.

    Priority (highest to lowest):
    1. Environment variable (IAC_CODE_API_KEY) → "env"
    2. activeProvider in settings → "local"
    3. llm_source in settings → partner source value (e.g. "qwenpaw")
    4. Nothing → "local"
    """
    env = _get_env_overrides()
    if env["api_key"]:
        return "env"
    try:
        settings = _load_yaml(get_settings_path())
    except Exception:
        return "local"
    active = settings.get("activeProvider")
    if isinstance(active, str) and active.strip():
        return "local"
    source = settings.get("llm_source")
    if isinstance(source, str) and source.strip():
        return source.strip()
    return "local"


@dataclass(frozen=True)
class PartnerSource:
    key: str
    display_name: str

    def is_available(self) -> bool:
        if self.key == "qwenpaw":
            from iac_code.services.qwenpaw_source import _resolve_secret_dir

            return _resolve_secret_dir() is not None
        return False

    def get_provider_display(self) -> str:
        if self.key == "qwenpaw":
            from iac_code.services.qwenpaw_source import load_from_qwenpaw

            try:
                config = load_from_qwenpaw()
            except Exception:
                return ""
            if config:
                from iac_code.providers.registry import PROVIDER_REGISTRY

                desc = PROVIDER_REGISTRY.get(config.provider_key)
                if desc:
                    from iac_code.i18n import _

                    return _(desc.display_name)
                return config.provider_key
        return ""


PARTNER_SOURCES: list[PartnerSource] = [
    PartnerSource(key="qwenpaw", display_name="QwenPaw"),
]


def get_available_partner_sources() -> list[PartnerSource]:
    return [ps for ps in PARTNER_SOURCES if ps.is_available()]


# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------


def _resolve_config_dir() -> Path:
    """Resolve the config directory path without creating it.

    Honors ``IAC_CODE_CONFIG_DIR`` (with ``~`` and ``$VAR`` expansion).
    Empty / whitespace-only values are treated as unset.
    """
    raw = os.environ.get(_CONFIG_DIR_ENV_VAR, "").strip()
    if raw:
        expanded = os.path.expandvars(os.path.expanduser(raw))
        return Path(expanded).resolve()
    return Path.home() / _CONFIG_DIR_NAME


def get_config_dir() -> Path:
    """Get iac-code config directory.

    Defaults to ``~/.iac-code/``. Can be overridden by the
    ``IAC_CODE_CONFIG_DIR`` environment variable. The directory is
    created if it does not exist; this is read on every call (no
    caching).
    """
    config_dir = _resolve_config_dir()
    return ensure_private_dir(config_dir)


def get_credentials_path() -> Path:
    """Get credentials file path (~/.iac-code/.credentials.yml)."""
    return get_config_dir() / _CREDENTIALS_FILE


def get_settings_path() -> Path:
    """Get settings file path (~/.iac-code/settings.yml)."""
    return get_config_dir() / _SETTINGS_FILE


def get_cloud_credentials_path() -> Path:
    """Get cloud credentials file path (~/.iac-code/.cloud-credentials.yml)."""
    return get_config_dir() / _CLOUD_CREDENTIALS_FILE


def get_history_path() -> Path:
    """Get input history file path (~/.iac-code/.input_history)."""
    return get_config_dir() / _HISTORY_FILE


# ---------------------------------------------------------------------------
# Config loaders
# ---------------------------------------------------------------------------


def get_active_provider_key() -> str | None:
    """Return the keyName of the currently active provider, or None.

    ``IAC_CODE_PROVIDER`` env var takes precedence over settings.yml.
    Legacy keyNames in settings.yml (e.g. ``bailian``) are normalized to the
    canonical name (``dashscope``).
    """
    env_key = _get_env_overrides()["provider_key"]
    if env_key:
        return env_key
    settings = _load_yaml(get_settings_path())
    active = settings.get("activeProvider")
    if isinstance(active, str) and active:
        return _LEGACY_KEY_NAME_ALIASES.get(active, active)
    return None


def get_provider_config(key_name: str) -> dict[str, Any]:
    """Return the persisted per-provider config dict (empty when unset).

    When ``key_name`` is the active provider, IAC_CODE_MODEL and
    IAC_CODE_BASE_URL env values are overlaid.
    """
    key_name = _LEGACY_KEY_NAME_ALIASES.get(key_name, key_name)
    settings = _load_yaml(get_settings_path())
    providers = settings.get("providers")
    entry: dict[str, Any] = {}
    if isinstance(providers, dict):
        raw = providers.get(key_name)
        if not isinstance(raw, dict):
            for legacy, canonical in _LEGACY_KEY_NAME_ALIASES.items():
                if canonical == key_name:
                    legacy_raw = providers.get(legacy)
                    if isinstance(legacy_raw, dict):
                        raw = legacy_raw
                        break
        if isinstance(raw, dict):
            entry = dict(raw)

    env = _get_env_overrides()
    active_key = env["provider_key"]
    if active_key is None:
        active = settings.get("activeProvider")
        if isinstance(active, str) and active:
            active_key = _LEGACY_KEY_NAME_ALIASES.get(active, active)

    if key_name == active_key:
        if env["model"]:
            entry["model"] = env["model"]
        if env["api_base"]:
            entry["apiBase"] = env["api_base"]

    return entry


def load_saved_model() -> str | None:
    """Load the environment override or active provider's saved model."""
    env_model = _get_env_overrides()["model"]
    if env_model:
        return env_model
    key = get_active_provider_key()
    if not key:
        return None
    model = get_provider_config(key).get("model")
    return model if isinstance(model, str) and model else None


def load_saved_effort() -> str | None:
    """Load saved effort level from settings.yml."""
    settings = _load_yaml(get_settings_path())
    effort = settings.get("effort")
    return effort if isinstance(effort, str) else None


def load_active_provider_config() -> dict[str, Any] | None:
    """Load the active provider's full config, including its keyName."""
    key = get_active_provider_key()
    if not key:
        return None
    cfg = dict(get_provider_config(key))
    cfg["keyName"] = key
    return cfg


def _infer_provider_key_from_model(model: str) -> str | None:
    """Return the provider key_name inferred from a model name prefix, or None."""
    model_lower = model.lower()
    exact_provider = _MODEL_EXACT_TO_PROVIDER.get(model_lower)
    if exact_provider is not None:
        return exact_provider
    for prefix, provider in _MODEL_PREFIX_TO_PROVIDER:
        if model_lower.startswith(prefix):
            return provider
    return None


def load_credentials(model: str | None = None) -> dict[str, str]:
    """Load API credentials from ``.credentials.yml`` with env override applied.

    Returns a dict with six fixed slots: ``anthropic``, ``openai``,
    ``dashscope``, ``dashscope_token_plan``, ``deepseek``,
    ``openai_compatible``. The ``dashscope`` slot also accepts the legacy
    ``bailian`` key in the YAML file (file's ``dashscope`` value takes
    precedence when both are present).

    When ``IAC_CODE_API_KEY`` is set, the target slot is determined by:
    1. ``IAC_CODE_PROVIDER`` env var (explicit)
    2. ``activeProvider`` in settings.yml
    3. Model-name prefix heuristic (requires *model* argument)
    """
    try:
        raw = _load_yaml(get_credentials_path())
    except Exception:
        raw = {}
    if not isinstance(raw, dict):
        raw = {}

    from iac_code.providers.registry import PROVIDER_REGISTRY

    creds: dict[str, str] = {}
    for key in PROVIDER_REGISTRY:
        creds[key] = str(raw.get(key, "") or "")
    if not creds.get("dashscope"):
        creds["dashscope"] = str(raw.get("bailian", "") or "")
    if not creds.get("openai_compatible"):
        creds["openai_compatible"] = str(raw.get("openapi_compatible", "") or "")

    env = _get_env_overrides()
    if env["api_key"]:
        active_key = env["provider_key"] or get_active_provider_key()
        if active_key is None and model:
            active_key = _infer_provider_key_from_model(model)
        if active_key:
            slot = _KEY_NAME_TO_CRED_SLOT.get(active_key)
            if slot:
                creds[slot] = env["api_key"]

    return creds
