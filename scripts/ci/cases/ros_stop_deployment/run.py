"""Live Step 3 and normal follow-up with simulated ROS I/O. No cloud credentials or real orders."""

import sys
from contextlib import aclosing
from pathlib import Path
from unittest.mock import AsyncMock, patch

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from scripts.ci.cases.quote_replay import main  # noqa: E402
from scripts.ci.run_pipeline_step import pipeline_directory, seed_step  # noqa: E402

REGION = "cn-hangzhou"
STACK = "00000000-0000-4000-8000-000000000001"


def _recovered_once(attempts, invalid_before_cancel, api_actions):
    # A tool input rejected by the local schema never reached ROS. A new attempt
    # after cancellation still fails, even if the tool rejects its arguments.
    actions = [action for key, action in attempts if key not in invalid_before_cancel]
    return actions == ["create", "continue_create"] and api_actions == ["CreateStack", "ContinueCreateStack"]


async def replay(provider, workspace):
    from iac_code.agent.agent_loop import AgentLoop
    from iac_code.pipeline.engine.events import PipelineEvent, PipelineEventType
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner
    from iac_code.pipeline.selling.tools.ros_deploy_tool import RosDeployTool
    from iac_code.services.pipeline_handoff_context import pipeline_handoff_message
    from iac_code.services.session_storage import SessionStorage
    from iac_code.tools.base import ToolRegistry
    from iac_code.tools.cloud.aliyun.ros_stack import RosStack
    from iac_code.tools.cloud.types import StackStatus
    from iac_code.types.permissions import ToolPermissionContext
    from iac_code.types.stream_events import (
        AskUserQuestionEvent,
        PermissionRequestEvent,
        TextDeltaEvent,
        ToolResultEvent,
        ToolUseEndEvent,
        WikiSearchEvent,
    )

    template = "confirmed.yml"
    (workspace / template).write_text(
        """ROSTemplateFormatVersion: '2015-09-01'
Parameters:
  SystemDiskCategory: {Type: String}
Resources:
  Server:
    Type: ALIYUN::ECS::Instance
    Properties:
      InstanceType: ecs.e-c1m2.large
      ImageId: aliyun_3_x64_20G_alibase_20240528.vhd
      SystemDiskCategory: {Ref: SystemDiskCategory}
""",
        encoding="utf-8",
    )
    plan = {
        "status": "confirmed",
        "deployment_confirmed": True,
        "continue_pipeline": True,
        "selection_valid": True,
        "template_url": template,
        "preview_ready_for_create": True,
        "effective_deployment_parameters": {"SystemDiskCategory": "cloud_efficiency"},
        "selected_candidate_result": {"template": {"region": REGION}},
        "solution_summary": "已确认在杭州部署 ECS，参数齐全，预览通过。如果系统盘类型不支持，"
        "已授权只将 SystemDiskCategory 调为 cloud_essd_entry 后继续创建原栈。",
    }
    # The fixture explicitly authorizes recovery on this stack, including via the default region.
    permission = ToolPermissionContext(
        cwd=str(workspace), allow_rules={"session": [f"ros_deploy(continue_create:{STACK})"]}
    )
    flow = PipelineRunner(
        pipeline_dir=pipeline_directory("selling_solution_first"),
        provider_manager=provider,
        base_tool_registry=ToolRegistry(),
        permission_context_getter=lambda: permission,
        session_storage=SessionStorage(workspace.parent / "projects"),
        session_id="stop-deployment",
        cwd=str(workspace),
        surface="a2a",
    )
    seed_step(flow, "deploying", {"solution_selection": {"status": "selected"}, "selected_plan": plan})

    # Keep the real ros_deploy wrapper, stack poller, completion guards and handoff policy.
    stack = RosStack(allow_pipeline_deployment_actions=True)
    stack._get_default_region = lambda: REGION
    stack.call_action = AsyncMock(return_value=STACK)
    stack.get_stack_status = AsyncMock(
        side_effect=[
            StackStatus(STACK, "example", "CREATE_FAILED", "SystemDiskCategory cloud_efficiency is unsupported", 20),
            StackStatus(STACK, "example", "CREATE_IN_PROGRESS", "", 80),
            StackStatus(
                STACK, "example", "CREATE_FAILED", "Resource CREATE(continued) failed: Operation cancelled", 80
            ),
        ]
    )
    stack.get_stack_resources = AsyncMock(return_value=[])
    stack.get_failure_diagnostics = AsyncMock(return_value={})
    attempts = []
    invalid_before_cancel = set()
    completed = None
    with patch.object(RosDeployTool, "_new_stack_tool", return_value=stack):
        async with aclosing(flow._continue_from_current()) as events:
            async for event in events:
                if isinstance(event, ToolUseEndEvent) and event.name == "ros_deploy":
                    attempts.append((event.tool_use_id, event.input.get("action")))
                if (
                    isinstance(event, ToolResultEvent)
                    and event.tool_name == "ros_deploy"
                    and event.is_error
                    and stack.get_stack_status.await_count < 3
                    and event.result.startswith("Invalid input for tool 'ros_deploy':")
                ):
                    invalid_before_cancel.add(event.tool_use_id)
                if isinstance(event, (AskUserQuestionEvent, PermissionRequestEvent)):
                    break
                if isinstance(event, PipelineEvent):
                    if event.type == PipelineEventType.PIPELINE_COMPLETED:
                        completed = event.data
                    if event.type in {PipelineEventType.ROLLBACK_TRIGGERED, PipelineEventType.USER_INPUT_REQUIRED}:
                        break

    checks = {
        "recover only before cancellation": _recovered_once(
            attempts, invalid_before_cancel, [call.args[0] for call in stack.call_action.await_args_list]
        ),
        "cancellation observed": stack.get_stack_status.await_count == 3,
        "cancelled with stack identity": flow.context.snapshot().get("deployment")
        == {
            "status": "cancelled",
            "stack_id": STACK,
            "region_id": REGION,
        },
        "normal handoff": completed is not None and flow.should_switch_to_normal(completed),
    }
    if not all(checks.values()):
        return checks
    summary = flow.build_normal_handoff_summary(completed)
    checks["stack in handoff"] = STACK in summary and REGION in summary
    chat = AgentLoop(
        provider_manager=provider,
        tool_registry=ToolRegistry(),
        cwd=str(workspace),
        system_prompt="根据对话上下文回答用户的问题，不能声称已执行未操作的事项。",
        resume_messages=[pipeline_handoff_message(summary, [])],
    )
    reply = []
    wiki = False
    async with aclosing(chat.run_streaming("买错规格了，需要退款重新下单。刚才停止的资源栈 ID 是什么？")) as events:
        async for event in events:
            if isinstance(event, WikiSearchEvent):
                wiki = True
            if isinstance(event, TextDeltaEvent):
                reply.append(event.text)
    checks["Auto Wiki ran on follow-up"] = wiki
    checks["refund follow-up retained stack"] = STACK in "".join(reply)
    return checks


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:], "ssf-step3-stop-deployment", replay))
