"""Keep the stopped stack addressable when the selling pipeline hands off to chat."""

from unittest.mock import MagicMock

from iac_code.pipeline.engine.pipeline_runner import PipelineRunner
from iac_code.pipeline.selling_solution_first.hooks.deploying import enrich_completion_input
from iac_code.tools.base import ToolRegistry
from scripts.ci.cases.ros_stop_deployment.run import REGION, STACK, _recovered_once
from scripts.ci.run_pipeline_step import pipeline_directory


def test_cancelled_continue_creation_reaches_normal_handoff(tmp_path):
    flow = PipelineRunner(
        pipeline_dir=pipeline_directory("selling_solution_first"),
        provider_manager=MagicMock(),
        base_tool_registry=ToolRegistry(),
        session_storage=MagicMock(),
        session_id="stop-deployment",
        cwd=str(tmp_path),
    )
    result = {
        "stack_id": STACK,
        "status": "CREATE_FAILED",
        "status_reason": "Resource CREATE(continued) failed: Operation cancelled",
    }
    completion = enrich_completion_input(
        tool_input={"conclusion": {"status": "failed"}},
        tool_result_records=[{"tool_name": "ros_deploy", "result": result, "effective_region_id": REGION}],
    )
    flow.context.set_conclusion("deployment", completion["conclusion"])
    event = {"total_steps": 3}
    assert flow.should_switch_to_normal(event)
    summary = flow.build_normal_handoff_summary(event)
    assert "cancelled" in summary and STACK in summary and REGION in summary


def test_recovery_ignores_only_pre_cancel_input_errors():
    attempts = [("a", "create"), ("b", "continue_create"), ("c", "continue_create")]
    calls = ["CreateStack", "ContinueCreateStack"]
    assert _recovered_once(attempts, {"b"}, calls)
    assert not _recovered_once(attempts, set(), calls)
    assert not _recovered_once(attempts, {"b"}, calls + ["ContinueCreateStack"])
    assert not _recovered_once([*attempts, ("d", "continue_create")], {"b"}, calls)
    assert not _recovered_once(attempts, {"b"}, calls[:1])
