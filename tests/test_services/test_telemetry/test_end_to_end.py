"""End-to-end smoke test for TelemetryClient.

Validates that log_event() calls made before bootstrap() are queued and
drained after activate + bootstrap. Uses a fresh TelemetryClient per test
for isolation (no shared singleton).
"""

from contextlib import nullcontext
from unittest.mock import MagicMock

import pytest
from opentelemetry.sdk._logs.export import InMemoryLogRecordExporter, SimpleLogRecordProcessor
from opentelemetry.sdk.metrics.export import InMemoryMetricReader
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from iac_code.services.telemetry import (
    add_metric,
    bootstrap_telemetry,
    graceful_shutdown,
    log_event,
    set_client,
    use_telemetry_channel,
)
from iac_code.services.telemetry.client import TelemetryClient
from iac_code.services.telemetry.events import EventEmitter
from iac_code.services.telemetry.names import Events, Metrics, Spans
from iac_code.services.telemetry.sink import AnalyticsSink


@pytest.fixture(autouse=True)
def _isolate(monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    # Default: block the hardcoded ARMS default backend so tests don't hit
    # real network. Individual tests that need the privacy gate open can
    # override with monkeypatch.delenv("DISABLE_TELEMETRY").
    monkeypatch.setenv("DISABLE_TELEMETRY", "1")
    monkeypatch.delenv("IAC_CODE_DISABLE_NONESSENTIAL_TRAFFIC", raising=False)
    monkeypatch.delenv("IAC_CODE_TELEMETRY_ENDPOINT", raising=False)
    monkeypatch.delenv("IAC_CODE_TELEMETRY_TRACES_ENDPOINT", raising=False)
    monkeypatch.delenv("IAC_CODE_TELEMETRY_METRICS_ENDPOINT", raising=False)
    monkeypatch.delenv("IAC_CODE_TELEMETRY_LOGS_ENDPOINT", raising=False)
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    set_client(None)  # reset facade singleton
    yield
    set_client(None)


def test_events_emitted_before_bootstrap_do_not_raise():
    log_event(Events.SESSION_STARTED, {"k": 1})
    add_metric(Metrics.SESSION_COUNT, 1, {})


def test_bootstrap_with_no_default_endpoint_does_not_crash():
    bootstrap_telemetry()


def test_prequeue_drained_after_bootstrap(tmp_path, monkeypatch):
    # This test needs the privacy gate open so the sink actually forwards
    # drained events to the mock emitter.
    monkeypatch.delenv("DISABLE_TELEMETRY", raising=False)
    # Build a custom client with a mock emitter so we can observe.
    mock_emitter = MagicMock(spec=EventEmitter)
    sink = AnalyticsSink(mock_emitter)
    client = TelemetryClient(sink=sink)
    set_client(client)

    # Call before bootstrap — must queue.
    log_event(Events.SESSION_STARTED, {"headless": False})
    assert mock_emitter.emit.call_count == 0

    # Bootstrap activates sink + drains.
    bootstrap_telemetry()
    # drain_soon schedules via asyncio; force sync drain for test.
    sink.drain_sync()
    assert mock_emitter.emit.call_count >= 1


def test_shutdown_is_safe_after_bootstrap():
    bootstrap_telemetry()
    graceful_shutdown()  # must not raise


@pytest.mark.parametrize(
    ("settings", "environment", "request_channel", "base", "expected"),
    [
        ("", "", None, "unknown", "unknown"),
        ("channel: oos", "", None, "custom_oos", "custom_oos"),
        ("channel: oos", "ros_official", None, "ros_official", "ros_official"),
        ("channel: oos", "", "a2a-request", "custom_oos", "a2a-request"),
        ("channel: oos", "ros_official", "a2a-request", "ros_official", "a2a-request"),
    ],
)
def test_exported_channel_precedence(tmp_path, monkeypatch, settings, environment, request_channel, base, expected):
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path))
    monkeypatch.setenv("IAC_CODE_CHANNEL", environment)
    (tmp_path / "settings.yml").write_text(f"userID: iac_user_test\n{settings}\n", encoding="utf-8")
    metrics = InMemoryMetricReader()
    logs = InMemoryLogRecordExporter()
    spans = InMemorySpanExporter()
    client = TelemetryClient()
    # Keep remote exporters disabled at bootstrap and capture the SDK output in memory.
    monkeypatch.setattr("iac_code.services.telemetry.client.set_logger_provider", lambda provider: None)
    monkeypatch.setattr(client, "_maybe_append_user_metric_reader", lambda readers: readers.append(metrics))
    monkeypatch.setattr(
        client,
        "_maybe_append_user_log_processor",
        lambda lp: lp.add_log_record_processor(SimpleLogRecordProcessor(logs)),
    )
    monkeypatch.setattr(
        client, "_maybe_append_user_span_processor", lambda tp: tp.add_span_processor(SimpleSpanProcessor(spans))
    )
    client.bootstrap()
    try:
        monkeypatch.delenv("DISABLE_TELEMETRY")
        attrs = {"iac_code.channel": "spoofed"}
        with use_telemetry_channel(request_channel) if request_channel else nullcontext():
            client.add_metric(Metrics.SESSION_COUNT, 1, attrs)
            client.log_event(Events.SESSION_STARTED, attrs)
            with client.start_span(Spans.ENTRY, attrs):
                pass
            client.start_detached_span(Spans.ENTRY, attrs).end()
        client.log_event(Events.SESSION_STARTED, {"headless": True})

        (batch,) = metrics.get_metrics_data().resource_metrics
        (point,) = batch.scope_metrics[0].metrics[0].data.data_points
        assert batch.resource.attributes["iac_code.channel"] == base
        assert point.attributes["iac_code.channel"] == expected
        assert [s.attributes["iac_code.channel"] for s in spans.get_finished_spans()] == [expected, expected]
        assert [r.log_record.attributes["iac_code.channel"] for r in logs.get_finished_logs()] == [expected, base]
    finally:
        client.shutdown()
