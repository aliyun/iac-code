"""Tests for AttributeBuilder."""

from unittest.mock import patch

import pytest
import yaml

from iac_code.config import _load_yaml
from iac_code.services.telemetry.attributes import AttributeBuilder, use_telemetry_channel
from iac_code.services.telemetry.identity import Identity, use_user_id


@pytest.fixture
def identity(tmp_path):
    return Identity(tmp_path / "settings.yml")


@pytest.fixture
def builder(identity):
    return AttributeBuilder(identity, service_name="iac-code", service_version="0.1.0")


def test_resource_contains_service_name_and_version(builder):
    attrs = builder.build_resource()
    assert attrs["service.name"] == "iac-code"
    assert attrs["service.version"] == "0.1.0"


def test_resource_contains_os_type_and_arch(builder):
    attrs = builder.build_resource()
    assert attrs["os.type"] in ("linux", "darwin", "win32")
    assert isinstance(attrs["host.arch"], str) and attrs["host.arch"]


def test_resource_contains_user_id(builder):
    assert builder.build_resource()["user.id"].startswith("iac_user_")


def test_resource_contains_session_id(builder):
    assert builder.build_resource()["session.id"].startswith("iac_sess_")


def test_resource_contains_tenant_id_when_set(builder, monkeypatch):
    monkeypatch.setenv("IAC_CODE_TENANT_ID", "acme")
    assert builder.build_resource()["tenant.id"] == "iac_tenant_acme"


def test_resource_omits_tenant_id_when_unset(builder, monkeypatch):
    monkeypatch.delenv("IAC_CODE_TENANT_ID", raising=False)
    assert "tenant.id" not in builder.build_resource()


def test_resource_contains_host_name(builder):
    attrs = builder.build_resource()
    assert isinstance(attrs["host.name"], str) and attrs["host.name"]


def test_resource_default_deployment_environment_is_production(builder, monkeypatch):
    monkeypatch.delenv("IAC_CODE_ENV", raising=False)
    assert builder.build_resource()["deployment.environment"] == "production"


def test_resource_channel_defaults_to_unknown(identity, monkeypatch):
    monkeypatch.delenv("IAC_CODE_CHANNEL", raising=False)
    attrs = AttributeBuilder(identity, "iac-code", "0.1.0").build_resource()

    assert attrs["iac_code.channel"] == "unknown"


@pytest.mark.parametrize(
    ("channel", "expected"),
    [
        ("  oos  ", "custom_oos"),
        ("X" * 150, "custom_" + "X" * 121),
        ("  ", "unknown"),
        (None, "unknown"),
        (False, "unknown"),
        (123, "unknown"),
        (["oos"], "unknown"),
        ({"name": "oos"}, "unknown"),
    ],
)
def test_settings_channel_is_bounded_and_only_accepts_nonempty_strings(tmp_path, monkeypatch, channel, expected):
    monkeypatch.setenv("IAC_CODE_CHANNEL", "   ")
    path = tmp_path / "settings.yml"
    path.write_text(yaml.safe_dump({"channel": channel}), encoding="utf-8")
    builder = AttributeBuilder(Identity(path), "iac-code")
    assert builder.build_signal_attributes() == {"iac_code.channel": expected}
    assert builder.build_resource()["iac_code.channel"] == expected


def test_channel_shares_user_id_read_and_is_stable_until_restart(tmp_path, monkeypatch):
    monkeypatch.delenv("IAC_CODE_CHANNEL", raising=False)
    path = tmp_path / "settings.yml"
    path.write_text("channel: oos\n", encoding="utf-8")
    with patch("iac_code.services.telemetry.identity._load_yaml", wraps=_load_yaml) as read:
        builder = AttributeBuilder(Identity(path), "iac-code")
        resource = builder.build_resource()
        assert resource["iac_code.channel"] == "custom_oos"
        assert _load_yaml(path) == {"channel": "oos", "userID": resource["user.id"]}
        path.write_text("channel: other\n", encoding="utf-8")
        assert builder.build_signal_attributes()["iac_code.channel"] == "custom_oos"
        assert builder.build_resource()["iac_code.channel"] == "custom_oos"
        read.assert_called_once_with(path)
    assert AttributeBuilder(Identity(path), "iac-code").build_signal_attributes()["iac_code.channel"] == "custom_other"


def test_settings_channel_works_when_user_id_is_overridden(tmp_path, monkeypatch):
    monkeypatch.delenv("IAC_CODE_CHANNEL", raising=False)
    path = tmp_path / "settings.yml"
    path.write_text("channel: oos\n", encoding="utf-8")
    with use_user_id("iac_user_request"):
        resource = AttributeBuilder(Identity(path), "iac-code").build_resource()
    assert resource["iac_code.channel"] == "custom_oos"
    assert resource["user.id"] == "iac_user_request"
    assert _load_yaml(path) == {"channel": "oos"}


def test_resource_channel_comes_from_environment(identity, monkeypatch):
    monkeypatch.setenv("IAC_CODE_CHANNEL", "  ros_official  ")
    builder = AttributeBuilder(identity, "iac-code", "0.1.0")

    assert builder.build_resource()["iac_code.channel"] == "ros_official"
    assert builder.build_signal_attributes() == {"iac_code.channel": "ros_official"}


def test_request_channel_overrides_environment_and_is_restored(identity, monkeypatch):
    monkeypatch.setenv("IAC_CODE_CHANNEL", "environment")
    builder = AttributeBuilder(identity, "iac-code", "0.1.0")

    with use_telemetry_channel("  a2a-request  "):
        assert builder.build_resource()["iac_code.channel"] == "a2a-request"
        assert builder.build_signal_attributes() == {"iac_code.channel": "a2a-request"}

    assert builder.build_signal_attributes() == {"iac_code.channel": "environment"}


def test_request_channel_isolated_between_async_tasks(identity, monkeypatch):
    import asyncio

    monkeypatch.setenv("IAC_CODE_CHANNEL", "environment")
    builder = AttributeBuilder(identity, "iac-code", "0.1.0")

    async def under_override(channel: str, started: asyncio.Event, release: asyncio.Event) -> str:
        with use_telemetry_channel(channel):
            started.set()
            await release.wait()
            return builder.build_signal_attributes()["iac_code.channel"]

    async def run() -> tuple[str, str, str]:
        started_a = asyncio.Event()
        started_b = asyncio.Event()
        release = asyncio.Event()
        task_a = asyncio.create_task(under_override("channel-a", started_a, release))
        task_b = asyncio.create_task(under_override("channel-b", started_b, release))
        await started_a.wait()
        await started_b.wait()
        outside = builder.build_signal_attributes()["iac_code.channel"]
        release.set()
        return outside, await task_a, await task_b

    assert asyncio.run(run()) == ("environment", "channel-a", "channel-b")


def test_resource_deployment_environment_overridable(builder, monkeypatch):
    monkeypatch.setenv("IAC_CODE_ENV", "staging")
    assert builder.build_resource()["deployment.environment"] == "staging"


def test_resource_contains_acs_cms_workspace(builder):
    assert builder.build_resource()["acs.cms.workspace"] == "iac-code-cli"


def test_resource_contains_acs_arms_service_feature(builder):
    assert builder.build_resource()["acs.arms.service.feature"] == "genai_app"


def test_event_attributes_has_name_and_timestamp(builder):
    attrs = builder.build_event("iac.test.happened")
    assert attrs["event.name"] == "iac.test.happened"
    assert "event.timestamp" in attrs


def test_event_sequence_monotonically_increases_within_instance(builder):
    a = builder.build_event("iac.a")["event.sequence"]
    b = builder.build_event("iac.b")["event.sequence"]
    c = builder.build_event("iac.c")["event.sequence"]
    assert b == a + 1
    assert c == b + 1


def test_event_sequence_starts_fresh_per_instance(identity):
    b1 = AttributeBuilder(identity, "iac-code", "0.1.0")
    b2 = AttributeBuilder(identity, "iac-code", "0.1.0")
    assert b1.build_event("x")["event.sequence"] == b2.build_event("y")["event.sequence"]
