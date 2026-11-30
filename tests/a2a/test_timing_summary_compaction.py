"""Keep routine timing summaries parseable by the 16 KiB log collector."""

from __future__ import annotations

import json
import logging

import pytest

from iac_code.services.first_token_timing import RequestTiming, timing_phase, use_request_timing
from iac_code.utils.state_io import atomic_write_text
from tests.a2a.test_first_token_timing import Clock


@pytest.mark.parametrize("mode", ["normal", "pipeline"])
@pytest.mark.parametrize("new_session", [False, True])
def test_repeated_diagnostics_keep_costs_without_oversized_summaries(tmp_path, caplog, mode, new_session):
    clock = Clock()
    timing = RequestTiming(
        "f6e73b28-f9bb-4ae5-9d77-491cfc9407b9",
        protocol="a2a",
        request_kind="a2a",
        mode=mode,
        is_new_session=new_session,
        context_id="daec35c4228948ce9036220294d84b47",
        task_id="ddac17d7-9551-49dd-b78c-1346dba4cd16",
        iac_code_session_id="ac5798fe-e2b7-4554-9200-82b0b3d47885",
        clock_ns=clock,
    )
    main_phases = (
        "request_parse",
        "workspace_prepare",
        "session_admission",
        "backup_restore",
        "session_load",
        "runtime_acquire",
        "runtime_prepare",
        "pipeline_prepare",
        "pipeline_step_prepare",
        "input_prepare",
        "context_prepare",
        "context_messages",
        "wiki_keyword_extract",
        "wiki_search",
        "tool_execution",
        "context_compact",
    )
    diagnostics = ("task_snapshot_load", "context_snapshot_load", "sdk_task_prepare", "recovery_state_read")
    caplog.set_level(logging.INFO, logger="iac_code.services.first_token_timing")
    with use_request_timing(timing):
        timing.record("request_received")
        for phase in main_phases:
            with timing_phase(phase):
                clock.advance(2)
        for _ in range(5):
            for phase in diagnostics:
                with timing_phase(phase):
                    clock.advance(3)
        # A regular new-session trace had over forty state writes before its
        # first display. These must not expand the timeline on every write.
        for index in range(43):
            atomic_write_text(tmp_path / "tasks" / f"{index}.json", "private fixture content", durable=False)
        timing.record("llm_request_started")
        clock.advance(7)
        timing.record("llm_first_text_received")
        clock.advance(1)
        timing.record_send_completed(event_type="text", content_type="text", text=True)

    messages = [record.message for record in caplog.records if record.name == "iac_code.services.first_token_timing"]
    summaries = [json.loads(message) for message in messages if json.loads(message)["stage"].endswith("_summary")]
    assert {summary["stage"] for summary in summaries} == (
        {"first_token_summary", "first_model_content_summary", "first_content_summary"}
        if new_session
        else {"first_token_summary"}
    )
    for message in messages:
        # Leave headroom below the collector limit for the runtime log prefix.
        assert len(message.encode("utf-8")) < 15 * 1024
        assert str(tmp_path) not in message and "private fixture content" not in message
    for summary in summaries:
        stages = {event["stage"] for event in summary["timeline"]}
        for phase in main_phases:
            assert {phase + "_started", phase + "_completed"} <= stages
        for phase in diagnostics:
            assert summary["phase_totals_ms"][phase] == 15
            assert phase + "_started" not in stages
            assert phase + "_completed" not in summary["milestones_ms"]
        assert summary["state_io_totals"]["task"]["writes"] == 43
        assert summary["timeline_events_dropped"] == 0
        assert "state_file_write_started" not in stages
    first = next(summary for summary in summaries if summary["stage"] == "first_token_summary")
    assert first["elapsed_ms"] == 100
    assert first["milestones_ms"]["llm_request_started"] == 92
    assert first["first_event_sent"] is True


def test_in_progress_diagnostic_cost_remains_available_at_first_display(caplog):
    clock = Clock()
    timing = RequestTiming("in-progress-fixture", protocol="a2a", clock_ns=clock)
    caplog.set_level(logging.INFO, logger="iac_code.services.first_token_timing")
    with use_request_timing(timing), timing_phase("context_snapshot_load"):
        clock.advance(7)
        timing.record_send_completed(event_type="question")
    summary = next(
        json.loads(record.message)
        for record in caplog.records
        if record.name == "iac_code.services.first_token_timing"
        and json.loads(record.message)["stage"] == "first_token_summary"
    )
    assert len(summary["in_progress_phases"]) == 1
    phase = summary["in_progress_phases"][0]
    assert phase["stage"] == "context_snapshot_load"
    assert phase["elapsed_ms"] == 7
    assert timing.phase_totals_ms["context_snapshot_load"] == 7
    assert "context_snapshot_load_started" not in summary["milestones_ms"]
