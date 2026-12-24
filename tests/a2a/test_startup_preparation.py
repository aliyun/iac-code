"""Public startup resources and durable snapshot write reduction."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from contextlib import AsyncExitStack
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from iac_code.a2a import warmup
from iac_code.a2a.transports.dispatcher import A2ARuntimeComponents
from iac_code.utils import bundled_data, state_io


@pytest.mark.asyncio
@pytest.mark.parametrize("value,enabled", [(None, True), ("1", True), ("0", False), ("false", False), ("OFF", False)])
async def test_startup_warms_before_background_admission(monkeypatch, value, enabled):
    if value is None:
        monkeypatch.delenv("IAC_CODE_A2A_STARTUP_WARMUP", raising=False)
    else:
        monkeypatch.setenv("IAC_CODE_A2A_STARTUP_WARMUP", value)
    order = []
    monkeypatch.setattr(warmup, "warmup_runtime", lambda: order.append("warm"))

    async def recover():
        order.append("recover")

    components = A2ARuntimeComponents(
        handler=None,
        task_store=None,
        card=None,
        app=None,
        _exit_stack=AsyncExitStack(),
        backup_staging_process=SimpleNamespace(start=lambda: order.append("start")),
        backup_coordinator=SimpleNamespace(recover=recover),
    )
    await components.start_background_services()
    assert order == (["warm"] if enabled else []) + ["start", "recover"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "startup,wiki,expected",
    [(None, None, False), (None, "true", True), ("0", "1", False), ("1", "off", False)],
)
async def test_wiki_warmup_requires_both_flags(monkeypatch, startup, wiki, expected):
    from iac_code.services import wiki_index

    for name, value in (("IAC_CODE_A2A_STARTUP_WARMUP", startup), ("IAC_CODE_WIKI_AUTO_SEARCH", wiki)):
        if value is None:
            monkeypatch.delenv(name, raising=False)
        else:
            monkeypatch.setenv(name, value)
    load = Mock(return_value=None)
    monkeypatch.setattr(warmup, "_warmup_public_resources", lambda: None)
    monkeypatch.setattr(wiki_index, "packaged_index", load)
    monkeypatch.setattr(wiki_index, "load", lambda _: pytest.fail("startup must not rebuild a mutable Wiki"))
    components = A2ARuntimeComponents(handler=None, task_store=None, card=None, app=None, _exit_stack=AsyncExitStack())
    await components.start_background_services()
    assert load.call_count == int(expected)


def test_optional_wiki_warmup_failure_does_not_block_startup(monkeypatch, caplog):
    from iac_code.services import wiki_index

    monkeypatch.setenv("IAC_CODE_WIKI_AUTO_SEARCH", "1")
    monkeypatch.setattr(wiki_index, "packaged_index", Mock(side_effect=OSError("unavailable")))
    warmup._warmup_wiki()
    assert "A2A Wiki warmup failed" in caplog.text


def test_public_warmup_does_not_construct_session_or_credential_bound_services(monkeypatch):
    from iac_code.providers import manager
    from iac_code.services import agent_factory, cloud_credentials, session_storage

    def forbidden(*args, **kwargs):
        pytest.fail("warmup must not create session state, clients or load credentials")

    monkeypatch.setattr(agent_factory, "create_agent_runtime", forbidden)
    monkeypatch.setattr(manager.ProviderManager, "__init__", forbidden)
    monkeypatch.setattr(cloud_credentials.CloudCredentials, "__init__", forbidden)
    monkeypatch.setattr(session_storage.SessionStorage, "__init__", forbidden)
    warmup.warmup_runtime()


def test_public_warmup_covers_runtime_and_pipeline_dependencies_in_a_fresh_process(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.startswith(("IAC_CODE_", "ALIYUN_", "ALIBABA_CLOUD_"))
    }
    env.update(HOME=str(home), USERPROFILE=str(home), IAC_CODE_CONFIG_DIR=str(home / "config"))
    result = subprocess.run(
        [
            sys.executable,
            "-B",
            "-c",
            """
import socket
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import httpx
from iac_code import config
from iac_code.a2a.warmup import warmup_runtime

def forbidden(*args, **kwargs):
    raise AssertionError('public warmup must not access user state, clients or external services')

original_popen_init = subprocess.Popen.__init__
def local_runtime_probe(self, args, *positional, **kwargs):
    # Tablestore uses platform.architecture(), which probes the Python binary.
    if (isinstance(args, (tuple, list)) and len(args) == 3
            and list(args[:2]) == ['file', '-b']
            and Path(args[2]).resolve() == Path(sys.executable).resolve()):
        return original_popen_init(self, args, *positional, **kwargs)
    if args == ['uname', '-p']:
        return original_popen_init(self, args, *positional, **kwargs)
    # ctypes/cffi discover native crypto libraries through the local linker cache.
    if args == ['/sbin/ldconfig', '-p']:
        return original_popen_init(self, args, *positional, **kwargs)
    # Python 3.10 platform.win32_ver() queries the local command interpreter.
    if sys.platform == 'win32' and kwargs.get('shell') is True and args in (
        'ver', 'command /c ver', 'cmd /c ver',
    ):
        return original_popen_init(self, args, *positional, **kwargs)
    return forbidden()

with patch.object(config, 'get_config_dir', forbidden), \
     patch.object(config, 'load_credentials', forbidden), \
     patch.object(httpx.Client, '__init__', forbidden), \
     patch.object(httpx.AsyncClient, '__init__', forbidden), \
     patch.object(socket.socket, 'connect', forbidden), \
     patch.object(subprocess.Popen, '__init__', local_runtime_probe):
    # The exceptions above must not permit unrelated or mutating subprocesses.
    for args in (['curl', 'https://example.invalid'], ['/sbin/ldconfig'], 'cmd /c echo unsafe'):
        try:
            subprocess.Popen(args, shell=isinstance(args, str))
        except AssertionError:
            pass
        else:
            raise AssertionError('unexpected subprocess was allowed')
    from iac_code.tools.cloud.aliyun import api_hooks
    with patch.object(api_hooks, 'run_hooks', forbidden), \
         patch.object(api_hooks, 'normalize_invocation_input', forbidden), \
         patch.object(api_hooks, 'normalize_parameters', forbidden):
        warmup_runtime()
        counts = {key: len(value) for key, value in api_hooks._parameter_normalizers.items()}
        warmup_runtime()
        assert counts == {key: len(value) for key, value in api_hooks._parameter_normalizers.items()}

    assert api_hooks._loaded
    with patch.object(api_hooks.pkgutil, 'iter_modules', forbidden), \
         patch.object(api_hooks.importlib, 'import_module', forbidden):
        modules = set(sys.modules)
        original = {'product': 'ecs', 'action': 'RunCommand', 'params': {'Type': 'RunShell'}}
        prepared = api_hooks.normalize_invocation_input(original)
        assert prepared['params']['Type'] == 'RunShellScript'
        assert original['params']['Type'] == 'RunShell'
        assert api_hooks.normalize_action('ecs', 'DescribePrices') == 'DescribePrice'
        assert set(sys.modules) == modules

for name in (
    'iac_code.tools.web_fetch', 'bs4', 'markdownify',
    'iac_code.tools.bash.command_parser',
    'iac_code.tools.cloud.aliyun.aliyun_api',
    'iac_code.tools.cloud.aliyun.api_contract',
    'iac_code.tools.cloud.aliyun.api_hooks',
    'iac_code.tools.cloud.aliyun.hooks.ecs_parameters',
    'iac_code.tools.cloud.aliyun.ros_lifecycle',
    'iac_code.resource_selector.tools',
    'iac_code.ui.wiki_search',
    'iac_code.pipeline.engine.ask_user_question_tool',
    'iac_code.pipeline.engine.show_diagram_tool',
    'iac_code.pipeline.selling.tools.ros_deploy_tool',
    'iac_code.pipeline.selling_solution_first.tools.show_architecture_plan_tool',
    'iac_code.pipeline.selling_solution_first.hooks.materialize_selected_candidate',
    'alibabacloud_gateway_pop.client', 'alibabacloud_oss_v2.aio.client', 'tablestore',
):
    assert name in sys.modules, name
""",
        ],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
    assert not list(home.iterdir())


def test_package_warmup_discovers_new_modules_and_skips_entry_points(tmp_path, monkeypatch):
    package = tmp_path / "warmup_fixture"
    package.mkdir()
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "__main__.py").write_text("raise AssertionError('entry point executed')", encoding="utf-8")
    (package / "tool.py").write_text("", encoding="utf-8")
    monkeypatch.syspath_prepend(str(tmp_path))
    try:
        warmup._import_package_tree("warmup_fixture")
        assert "warmup_fixture.tool" in sys.modules
        assert "warmup_fixture.__main__" not in sys.modules
        (package / "new_tool.py").write_text("", encoding="utf-8")
        warmup._import_package_tree("warmup_fixture")
        assert "warmup_fixture.new_tool" in sys.modules
    finally:
        for name in list(sys.modules):
            if name == "warmup_fixture" or name.startswith("warmup_fixture."):
                del sys.modules[name]


@pytest.mark.asyncio
@pytest.mark.parametrize("safe_mode", [False, True])
async def test_public_warmup_preserves_tool_availability_and_schemas(tmp_path, monkeypatch, safe_mode):
    from iac_code.services.agent_factory import AgentFactoryOptions, create_agent_runtime
    from iac_code.services.cloud_credentials import CloudCredentials

    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    monkeypatch.setattr(CloudCredentials, "has_provider", lambda self, name: name == "aliyun")
    monkeypatch.setattr(CloudCredentials, "get_provider", lambda self, name: None)
    options = AgentFactoryOptions(
        model="deepseek-v4.1-flash-1017",
        cwd=str(tmp_path),
        session_id="warmup-schema",
        a2a_safe_mode=safe_mode,
        resource_selector_enabled=True,
        disable_external_services=True,
        provider_config_frozen=True,
        provider_key_override="dashscope",
        provider_api_key_override="fake",
        provider_config_override={},
    )
    before = create_agent_runtime(options)
    try:
        definitions = before.tool_registry.to_api_format()
        assert (before.tool_registry.get("web_fetch") is None) is safe_mode
    finally:
        await before.aclose()
    warmup.warmup_runtime()
    after = create_agent_runtime(options)
    try:
        assert after.tool_registry.to_api_format() == definitions
    finally:
        await after.aclose()


@pytest.mark.parametrize("format,text", [("json", '{"values":[1]}'), ("yaml", "values: [1]\n")])
def test_bundled_parse_cache_copies_and_invalidates_replacements(tmp_path, monkeypatch, format, text):
    path = tmp_path / "public-data"
    path.write_text(text, encoding="utf-8")
    original = bundled_data.json.loads if format == "json" else bundled_data.yaml.safe_load
    calls = []

    def parse(value):
        calls.append(value)
        return original(value)

    module = bundled_data.json if format == "json" else bundled_data.yaml
    monkeypatch.setattr(module, "loads" if format == "json" else "safe_load", parse)
    first = bundled_data.load_bundled_data(path, format=format)
    first["values"].append(2)
    assert bundled_data.load_bundled_data(path, format=format) == {"values": [1]}
    assert len(calls) == 1
    replacement = tmp_path / "replacement"
    replacement.write_text(text.replace("1", "3"), encoding="utf-8")
    replacement.replace(path)
    assert bundled_data.load_bundled_data(path, format=format) == {"values": [3]}
    assert len(calls) == 2
    path.write_text("[", encoding="utf-8")
    with pytest.raises((ValueError, bundled_data.yaml.YAMLError)):
        bundled_data.load_bundled_data(path, format=format)


def test_snapshot_skips_only_known_durable_unchanged_version(tmp_path, monkeypatch):
    path = tmp_path / "snapshot.json"
    payload = json.dumps({"state": "working"})
    syncs = []
    monkeypatch.setattr(state_io.os, "fsync", lambda fd: syncs.append(fd))
    state_io.write_snapshot_text(path, payload)
    initial = len(syncs)
    assert initial > 0
    state_io.write_snapshot_text(path, payload)
    assert len(syncs) == initial
    # Another writer's version, even with the same contents, needs a new durability proof.
    replacement = tmp_path / "other-version"
    replacement.write_text(payload, encoding="utf-8")
    replacement.replace(path)
    state_io.write_snapshot_text(path, payload)
    assert len(syncs) == initial * 2
    path.write_text("external change", encoding="utf-8")
    state_io.write_snapshot_text(path, payload)
    assert path.read_text(encoding="utf-8") == payload
    assert len(syncs) == initial * 3
    path.unlink()
    state_io.write_snapshot_text(path, payload)
    assert len(syncs) == initial * 4
    with state_io._SNAPSHOT_GUARD:
        state_io._SNAPSHOT_WRITES.clear()
    state_io.write_snapshot_text(path, payload)
    assert len(syncs) == initial * 5


def test_snapshot_durability_failure_is_not_cached(tmp_path, monkeypatch):
    path = tmp_path / "snapshot.json"

    def fail(fd):
        raise OSError("fixture fsync failed")

    monkeypatch.setattr(state_io.os, "fsync", fail)
    for _ in range(2):
        with pytest.raises(OSError, match="fixture fsync failed"):
            state_io.write_snapshot_text(path, "new state")
    assert not path.exists()


@pytest.mark.parametrize("replace", [False, True])
def test_snapshot_does_not_cache_another_writers_version(tmp_path, monkeypatch, replace):
    path = tmp_path / "snapshot.json"
    original = state_io.safe_replace

    def concurrent_write(source, target, **kwargs):
        original(source, target, **kwargs)
        if replace:
            other = tmp_path / "other-writer"
            other.write_text("snapshot-B", encoding="utf-8")
            other.replace(target)
        else:
            target.write_text("snapshot-B", encoding="utf-8")

    monkeypatch.setattr(state_io, "safe_replace", concurrent_write)
    state_io.write_snapshot_text(path, "snapshot-A")
    assert path.read_text(encoding="utf-8") == "snapshot-B"
    monkeypatch.setattr(state_io, "safe_replace", original)
    state_io.write_snapshot_text(path, "snapshot-A")
    assert path.read_text(encoding="utf-8") == "snapshot-A"


@pytest.mark.skipif(os.name == "nt", reason="symlink privileges differ on Windows")
def test_snapshot_replaces_symlink_without_following_it(tmp_path):
    target = tmp_path / "target"
    target.write_text("private", encoding="utf-8")
    path = tmp_path / "snapshot.json"
    path.symlink_to(target)
    state_io.write_snapshot_text(path, "new state")
    assert not path.is_symlink()
    assert path.read_text(encoding="utf-8") == "new state"
    assert target.read_text(encoding="utf-8") == "private"
