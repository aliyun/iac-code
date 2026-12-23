"""Load public, process-shared resources before a warm-pool server is ready."""

from __future__ import annotations

import logging
import os
import sys
from contextlib import redirect_stdout
from importlib import import_module
from pkgutil import walk_packages

logger = logging.getLogger(__name__)

# These are shipped implementation packages, never user skills, hooks or MCP
# servers. Walking them also covers tools added after the warmup was written.
_PUBLIC_RUNTIME_PACKAGES = (
    "iac_code.agent",
    "iac_code.commands",
    "iac_code.memory",
    "iac_code.skills",
    "iac_code.tasks",
    "iac_code.providers",
    "iac_code.mcp",
    "iac_code.tools",
    "iac_code.resource_selector",
    "iac_code.services.permissions",
    "iac_code.pipeline.engine",
    "alibabacloud_oss_v2",
)

# The universal cloud adapters import these SDKs lazily when choosing a
# transport. Import their implementations, without constructing any clients.
_PUBLIC_RUNTIME_MODULES = (
    "iac_code.services.agent_factory",
    "iac_code.services.execution_policy",
    "iac_code.services.wiki_auto_search",
    "iac_code.ui.wiki_search",
    "iac_code.utils.windows_paths",
    "alibabacloud_credentials.client",
    "alibabacloud_gateway_mns.client",
    "alibabacloud_gateway_oss.client",
    "alibabacloud_gateway_pop.client",
    "alibabacloud_gateway_sls.client",
    "tablestore",
    "tiktoken",
)


def _import_package_tree(name: str) -> None:
    package = import_module(name)
    for module in walk_packages(package.__path__, package.__name__ + "."):
        # Importing command entry points can start a service or parse argv.
        if module.name.rsplit(".", 1)[-1] != "__main__":
            import_module(module.name)


def warmup_enabled() -> bool:
    return os.environ.get("IAC_CODE_A2A_STARTUP_WARMUP", "1").strip().lower() not in {
        "0",
        "false",
        "no",
        "off",
        "disabled",
    }


def warmup_runtime() -> None:
    # Some SDK imports print native-extension fallback notices. Stdout is the
    # wire for stdio A2A, so startup diagnostics must go to stderr instead.
    with redirect_stdout(sys.stderr):
        _warmup_public_resources()
        _warmup_wiki()


def _warmup_wiki() -> None:
    """Prime the shared snapshot without running a query or expanding keyword buckets."""
    from iac_code.services import wiki_auto_search, wiki_index
    from iac_code.tools.path_safety import get_knowledge_root

    if not wiki_auto_search.enabled():
        return
    try:
        # Only releases have a prebuilt index. Never rebuild a mutable Wiki at startup.
        index = wiki_index.packaged_index(get_knowledge_root())
        if index is not None and index.corpus is not None:
            _ = index.corpus.lines  # cached_property, shared with the first request
    except Exception as exc:
        # Optional search data must not prevent the server from accepting requests.
        logger.warning("A2A Wiki warmup failed error_type=%s", type(exc).__name__)


def _warmup_public_resources() -> None:
    # Imports only: no providers/HTTP clients, credentials, or sessions are created.
    from iac_code.pipeline import discover_pipelines
    from iac_code.providers import manager  # noqa: F401
    from iac_code.skills.bundled import init_bundled_skills
    from iac_code.tools.cloud.aliyun import api_hooks, endpoint_resolver, openmeta
    from iac_code.utils.bundled_data import load_bundled_data

    for package in _PUBLIC_RUNTIME_PACKAGES:
        _import_package_tree(package)
    for module in _PUBLIC_RUNTIME_MODULES:
        import_module(module)

    # Complete public hook registration before the first API invocation, too.
    api_hooks._ensure_loaded()
    init_bundled_skills()
    openmeta.load_openmeta_exclusions()
    for path in (endpoint_resolver._CATALOG_PATH, endpoint_resolver._UNAVAILABLE_PATH):
        load_bundled_data(path, format="json")
    load_bundled_data(endpoint_resolver._OVERRIDES_PATH, format="yaml")
    for directory in discover_pipelines().values():
        load_bundled_data(directory / "pipeline.yaml", format="yaml")
        # Pipeline tools/hooks are loaded by filename at request time. Warm
        # their dependencies and bytecode, while leaving request-local module
        # instances and hook execution to the normal loader.
        for child in ("tools", "hooks"):
            if (directory / child).is_dir():
                _import_package_tree(f"iac_code.pipeline.{directory.name}.{child}")
