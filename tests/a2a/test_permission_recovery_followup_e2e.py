"""A cold permission reply must release its HTTP request at the next permission."""

import json
from concurrent.futures import ThreadPoolExecutor, TimeoutError
from queue import Queue

import pytest

from iac_code.a2a.persistence import A2APersistenceStore
from iac_code.services.permission_wait import PermissionWaitCheckpointStore
from tests.a2a.test_permission_prompt_e2e import Server, _permission, _reply

pytestmark = [pytest.mark.integration, pytest.mark.timeout(90)]


@pytest.mark.parametrize(
    ("cold", "decision", "restart_second"),
    [(False, "allow_once", False), (True, "allow_once", False), (True, "deny", False), (True, "allow_once", True)],
    ids=["warm", "cold", "cold-deny", "cold-second-restart"],
)
def test_permission_followup_releases_request_before_second_reply(
    tmp_path, monkeypatch, cold, decision, restart_second
):
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(tmp_path / "config"))
    (tmp_path / "workspace").mkdir()
    original = Server(
        tmp_path,
        tool_count=2,
        sequential_tools=True,
        resident_timeout=0.1 if cold else 30,
        strict_permission_pause=True,
    )
    # Only the first wait expires quickly. The second request must yield on its
    # own, rather than passing because another resident deadline expires.
    replacement = Server(
        tmp_path, tool_count=2, sequential_tools=True, resident_timeout=30, strict_permission_pause=True
    )
    pool = ThreadPoolExecutor(max_workers=1)
    observed = Queue()
    trace = {"first_handoff_committed": False, "second_card_published": False, "first_reply_stream_finished": False}
    first_reply_events = []
    active = original

    def executions():
        path = tmp_path / "executions.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []

    try:
        original.start()
        first = _permission(original.send("original"))
        assert executions() == []
        if cold:
            original.wait_for_permission_handoff(first)
            trace["first_handoff_committed"] = True
            original.stop()
            replacement.start()
            active = replacement

        def resume_first():
            with active.stream(_reply(first), task_id=first["requestTaskId"]) as response:
                for event in active.events(response):
                    first_reply_events.append(event)
                    permission = _permission([event], required=False)
                    if permission is not None:
                        observed.put(permission)

        resumed = pool.submit(resume_first)
        second = observed.get(timeout=10)
        trace["second_card_published"] = True
        assert first["toolUseId"] == "tool-1"
        assert second["toolUseId"] == "tool-2"
        assert first["requestTaskId"] == second["requestTaskId"]
        assert first["inputId"] != second["inputId"]
        assert executions() == [{"value": "tool-1"}], "The second command still requires explicit authorization"
        assert len((tmp_path / "model-inputs.jsonl").read_text(encoding="utf-8").splitlines()) == 2

        try:
            resumed.result(timeout=5)
        except TimeoutError:
            pytest.fail(
                "Second permission card was published, but the first permission reply's HTTP stream is still open; "
                "a caller holding a session reservation cannot admit the second reply."
            )
        trace["first_reply_stream_finished"] = True
        assert not any("error" in event for event in first_reply_events), first_reply_events
        context = A2APersistenceStore(tmp_path / "a2a").load_context("context-1")
        checkpoints = PermissionWaitCheckpointStore(context.cwd, context.session_id)
        assert checkpoints.find_by_input_id(first["inputId"])["phase"] == "RESOLVED"

        if restart_second:
            active.wait_for_permission_handoff(second)
            active.stop()
            active.start()
        events = active.send(_reply(second, decision), task_id=second["requestTaskId"])
        assert not any("error" in event for event in events), events
        assert "completed approved batch" in json.dumps(events)
        expected_executions = [{"value": "tool-1"}] + ([{"value": "tool-2"}] if decision == "allow_once" else [])
        assert executions() == expected_executions
        assert checkpoints.find_by_input_id(second["inputId"])["phase"] == "RESOLVED"
        assert "handled new prompt" in json.dumps(active.send("new prompt"))
        for permission, reply_decision in ((first, "allow_once"), (second, decision)):
            active.send(_reply(permission, reply_decision), task_id=permission["requestTaskId"])
        assert executions() == expected_executions, "Old replies must not re-execute tools"
        trace["followup_completed"] = True
    finally:
        trace["executions"] = executions()
        control_path = tmp_path / "a2a/execution-control/context-1.json"
        if control_path.exists():
            control = json.loads(control_path.read_text(encoding="utf-8"))
            trace["execution_phase"] = control.get("phase")
            trace["input_handoff_ready"] = control.get("inputHandoffReady")
        (tmp_path / "followup-trace.json").write_text(json.dumps(trace, indent=2) + "\n", encoding="utf-8")
        for server in (replacement, original):
            server.stop()
        pool.shutdown(wait=True, cancel_futures=True)
        (tmp_path / "first-reply-events.json").write_text(
            json.dumps(first_reply_events, indent=2) + "\n", encoding="utf-8"
        )
        for server in (replacement, original):
            server.client.close()
