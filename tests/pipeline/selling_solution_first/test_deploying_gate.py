"""部署门禁与 confirmed ``ros_deploy`` wrapper（设计文档 §18.5）。

Step 3 只允许在 Step 2 记录了真实用户确认之后写云资源。确认覆盖当前方案的部署与恢复，
显式权限规则和文件访问限制仍然生效；删除重建必须有本步骤创建的失败栈事实。
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from iac_code.agent.message import Message, ToolResultBlock, ToolUseBlock
from iac_code.pipeline.engine.completion_guard_state import record_completion_guard_tool_result
from iac_code.pipeline.engine.context import PipelineContext
from iac_code.pipeline.engine.recovery import reconstruct_completion_guard_state
from iac_code.pipeline.selling.tools import ros_deploy_tool as selling_ros_deploy
from iac_code.pipeline.selling_solution_first.hooks import deploying as deploying_hook
from iac_code.pipeline.selling_solution_first.tools.confirmed_ros_deploy_tool import ConfirmedRosDeployTool
from iac_code.services.permissions.pipeline import check_tool_permission
from iac_code.tools.base import ToolContext, ToolResult
from iac_code.tools.cloud.base_stack import STACK_RESULT_METADATA_KEY
from iac_code.types.permissions import PermissionMode, PermissionResult, ToolPermissionContext

CONFIRMED_PLAN = {
    "status": "confirmed",
    "continue_pipeline": True,
    "deployment_confirmed": True,
    "selection_valid": True,
    "template_url": "templates/solution-a.yml",
    "selected_candidate": {"name": "方案A"},
    "selected_candidate_result": {"failed": False, "template": {"region": "cn-hangzhou"}},
    "effective_deployment_parameters": {"InstanceType": "ecs.g7.large"},
}


def _plan(**overrides):
    plan = copy.deepcopy(CONFIRMED_PLAN)
    plan.update(overrides)
    return plan


def _tool(plan, *, snapshot_present: bool = True):
    state = {}
    if snapshot_present:
        state["context_snapshot"] = {"selected_plan": plan}
    return ConfirmedRosDeployTool(completion_guard_state=state)


def _create_input():
    return {
        "action": "create",
        "stack_name": "solution-a",
        "template_url": "templates/solution-a.yml",
        "region_id": "cn-hangzhou",
        "parameters": {"InstanceType": "ecs.g7.large"},
    }


def _deployment_input(action):
    tool_input = _create_input()
    tool_input["action"] = action
    if action != "create":
        tool_input["stack_id"] = "stack-failed"
    if action == "continue_create":
        tool_input.pop("stack_name")
    if action == "wait":
        tool_input = {"action": "wait", "stack_id": "stack-failed", "region_id": "cn-hangzhou"}
    return tool_input


def _record_result(tool, tool_input, result, *, is_error=False):
    record_completion_guard_tool_result(
        tool._completion_guard_state,
        tool_name="ros_deploy",
        tool_input=tool_input,
        content=json.dumps(result),
        is_error=is_error,
    )


def _record_failed_create(tool):
    _record_result(
        tool,
        _create_input(),
        {"stack_id": "stack-failed", "status": "CREATE_FAILED"},
        is_error=True,
    )


def _pipeline_dir() -> Path:
    return Path(__file__).resolve().parents[3] / "src" / "iac_code" / "pipeline" / "selling_solution_first"


class TestDeployingPromptContract:
    def test_prompt_adapts_the_new_pipeline_gate_context_and_rollback_targets(self):
        text = (_pipeline_dir() / "prompts" / "deploying.md").read_text(encoding="utf-8")

        assert "{selected_plan}" in text
        assert "专用部署确认交互" in text
        assert "deployment_gate_valid" in text
        assert "{selected_plan.template_url}" in text
        assert "materialize_selected_candidate" in text
        assert "solution_planning_and_selection" in text

    def test_prompt_only_reselects_a_resource_after_real_failure(self):
        text = (_pipeline_dir() / "prompts" / "deploying.md").read_text(encoding="utf-8")

        assert "真实校验或部署错误证明已有选择不可用" in text
        assert "不要主动重复确认仍然有效的选择" in text
        assert "resolve_cloud_resource_selector" in text
        assert "`select_cloud_resource`" in text
        assert "不要自动重复弹出同一选择器" in text
        assert "options_empty" in text

    def test_skill_separates_environment_errors_from_template_errors(self):
        text = (_pipeline_dir() / "skills" / "iac-aliyun-deploying" / "SKILL.md").read_text(encoding="utf-8")

        assert "**环境类错误**" in text
        assert "不要用标准库 PyYAML 自查模板" in text

    def test_prompt_does_not_copy_the_shared_deploying_skill(self):
        text = (_pipeline_dir() / "prompts" / "deploying.md").read_text(encoding="utf-8")

        assert len(text.splitlines()) <= 50
        for duplicated_section in (
            "## 可用性查询",
            "## 部署前参数补全",
            "## StackName",
            "## 创建流程",
            "## 失败恢复",
        ):
            assert duplicated_section not in text


class TestDeploymentGate:
    def test_confirmed_plan_passes(self):
        assert deploying_hook.evaluate_deployment_gate(_plan()) == ""

    @pytest.mark.parametrize(
        ("overrides", "expected"),
        [
            ({"status": "cancelled"}, "status must be 'confirmed'"),
            ({"status": "reselect_requested"}, "status must be 'confirmed'"),
            ({"deployment_confirmed": False}, "did not confirm deployment"),
            ({"deployment_confirmed": "true"}, "did not confirm deployment"),
            ({"continue_pipeline": False}, "continue_pipeline is not true"),
            ({"selection_valid": False}, "selection_valid is not true"),
            ({"template_url": ""}, "template_url is empty"),
            ({"template_url": "   "}, "template_url is empty"),
            ({"template_url": None}, "template_url is empty"),
            ({"selected_candidate_result": {"failed": True}}, "failed is true"),
        ],
    )
    def test_unconfirmed_invalid_or_template_less_plans_are_rejected(self, overrides, expected):
        error = deploying_hook.evaluate_deployment_gate(_plan(**overrides))

        assert expected in error

    @pytest.mark.parametrize("preview_ready", [False, None])
    def test_stale_preview_does_not_block_the_normal_deployment_path(self, preview_ready):
        """参数在 Step 2 一次确认里变更后 ``preview_ready_for_create`` 会变成 false。

        门禁只校验真实的用户确认，不把旧 Preview 结论当作部署前置条件，Step 3 继续走既有常规
        部署校验路径（模板/参数校验由 ``ros_deploy`` 自身完成）。
        """
        assert deploying_hook.evaluate_deployment_gate(_plan(preview_ready_for_create=preview_ready)) == ""

    @pytest.mark.parametrize("missing", [None, "confirmed", [], 0])
    def test_non_dict_plan_is_rejected(self, missing):
        error = deploying_hook.evaluate_deployment_gate(missing)

        assert "selected_plan is missing" in error


class TestOnEnter:
    def test_annotates_gate_fields_in_place_without_new_context_fields(self):
        context = PipelineContext({"solution_selection": [], "selected_plan": [], "deployment": []})
        plan = _plan()
        context.set_conclusion("selected_plan", plan)

        deploying_hook.on_enter(context)

        stored = context.get_conclusion("selected_plan")
        assert stored is plan
        assert stored["deployment_gate_valid"] is True
        assert stored["deployment_gate_error"] == ""
        # 只在 selected_plan 内部就地归一化，不新增顶层 context field。
        assert set(context.snapshot()) == {"selected_plan"}
        assert context.get_conclusion("deployment") is None

    def test_records_the_blocking_reason_for_an_unconfirmed_plan(self):
        context = PipelineContext({"solution_selection": [], "selected_plan": [], "deployment": []})
        context.set_conclusion("selected_plan", _plan(deployment_confirmed=False))

        deploying_hook.on_enter(context)

        stored = context.get_conclusion("selected_plan")
        assert stored["deployment_gate_valid"] is False
        assert "did not confirm deployment" in stored["deployment_gate_error"]

    def test_missing_plan_does_not_raise_and_leaves_context_untouched(self):
        context = PipelineContext({"solution_selection": [], "selected_plan": [], "deployment": []})

        deploying_hook.on_enter(context)

        assert context.get_conclusion("selected_plan") is None

    def test_reuses_the_existing_selling_resource_and_cleanup_hooks(self):
        from iac_code.pipeline.selling.hooks import deploying as selling_deploying

        assert deploying_hook.on_resource_observed is selling_deploying.on_resource_observed
        assert deploying_hook.on_rollback_cleanup_required is selling_deploying.on_rollback_cleanup_required
        assert deploying_hook.contains_redaction_placeholder is selling_deploying.contains_redaction_placeholder


class TestConfirmedWrapperRejections:
    @pytest.mark.asyncio
    async def test_denies_before_the_permission_prompt_when_unconfirmed(self):
        tool = _tool(_plan(deployment_confirmed=False))

        decision = await tool.check_permissions(_create_input())

        assert isinstance(decision, PermissionResult)
        assert decision.behavior == "deny"
        assert "Deployment is not authorized" in (decision.message or "")
        assert "did not confirm deployment" in (decision.message or "")
        assert decision.reason is not None
        assert decision.reason.type == "unconfirmed_ros_deployment"
        assert decision.audit is not None

    @pytest.mark.asyncio
    async def test_execute_rejects_even_when_permissions_were_bypassed(self):
        tool = _tool(_plan(selection_valid=False))

        result = await tool.execute(tool_input=_create_input(), context=ToolContext(cwd="/proj"))

        assert result.is_error is True
        assert "Deployment is not authorized" in result.content
        assert "selection_valid is not true" in result.content
        assert "rollback_request to materialize_selected_candidate" in result.content

    @pytest.mark.asyncio
    async def test_missing_context_snapshot_blocks_deployment(self):
        tool = _tool(None, snapshot_present=False)

        decision = await tool.check_permissions(_create_input())
        result = await tool.execute(tool_input=_create_input(), context=ToolContext(cwd="/proj"))

        assert decision.behavior == "deny"
        assert "context snapshot is unavailable" in (decision.message or "")
        assert result.is_error is True
        assert "context snapshot is unavailable" in result.content

    @pytest.mark.asyncio
    async def test_no_action_bypasses_the_gate(self, monkeypatch):
        calls: list[str] = []

        async def fake_execute(self, *, tool_input, context):
            calls.append(tool_input.get("action"))
            return ToolResult.success("{}")

        monkeypatch.setattr(selling_ros_deploy.RosDeployTool, "execute", fake_execute)
        tool = _tool(_plan(status="cancelled", deployment_confirmed=False, continue_pipeline=False))

        for action, payload in (
            ("create", _create_input()),
            ("continue_create", {"action": "continue_create", "stack_id": "s-1", "template_url": "t.yml"}),
            (
                "delete_and_create",
                {"action": "delete_and_create", "stack_id": "s-1", "stack_name": "n", "template_url": "t.yml"},
            ),
            ("wait", {"action": "wait", "stack_id": "s-1"}),
        ):
            result = await tool.execute(tool_input=payload, context=ToolContext(cwd="/proj"))
            assert result.is_error is True, action
            assert "Deployment is not authorized" in result.content

        assert calls == []


class TestConfirmedWrapperDelegation:
    @pytest.mark.asyncio
    async def test_confirmed_plan_delegates_permissions_and_execution_unchanged(self, monkeypatch):
        seen: dict[str, object] = {}

        async def fake_check_permissions(self, input, context=None):
            seen["permission_input"] = input
            return PermissionResult(behavior="allow")

        async def fake_execute(self, *, tool_input, context):
            seen["execute_input"] = tool_input
            seen["execute_context"] = context
            return ToolResult.success('{"stack_id": "stack-real", "status": "CREATE_COMPLETE"}')

        monkeypatch.setattr(selling_ros_deploy.RosDeployTool, "check_permissions", fake_check_permissions)
        monkeypatch.setattr(selling_ros_deploy.RosDeployTool, "execute", fake_execute)
        tool = _tool(_plan())
        tool_context = ToolContext(cwd="/proj")

        decision = await tool.check_permissions(_create_input())
        result = await tool.execute(tool_input=_create_input(), context=tool_context)

        assert decision.behavior == "allow"
        assert seen["permission_input"] == _create_input()
        assert seen["execute_input"] == _create_input()
        assert seen["execute_context"] is tool_context
        assert result.is_error is False
        assert "CREATE_COMPLETE" in result.content

    @pytest.mark.asyncio
    async def test_stale_preview_still_delegates_to_the_existing_deploy_tool(self, monkeypatch):
        """``preview_ready_for_create=false`` 不影响 Step 3：权限与执行照旧委托既有部署工具。"""

        async def fake_check_permissions(self, input, context=None):
            return PermissionResult(behavior="allow")

        async def fake_execute(self, *, tool_input, context):
            return ToolResult.success('{"stack_id": "stack-real", "status": "CREATE_COMPLETE"}')

        monkeypatch.setattr(selling_ros_deploy.RosDeployTool, "check_permissions", fake_check_permissions)
        monkeypatch.setattr(selling_ros_deploy.RosDeployTool, "execute", fake_execute)
        tool = _tool(_plan(preview_ready_for_create=False))

        decision = await tool.check_permissions(_create_input())
        result = await tool.execute(tool_input=_create_input(), context=ToolContext(cwd="/proj"))

        assert decision.behavior == "allow"
        assert result.is_error is False
        assert "CREATE_COMPLETE" in result.content

    def test_wrapper_inherits_the_existing_tool_surface(self):
        tool = _tool(_plan())

        assert tool.name == "ros_deploy"
        assert isinstance(tool, selling_ros_deploy.RosDeployTool)
        # 输入契约、超时与动作集合都来自既有实现，未在 wrapper 里重写。
        assert type(tool).input_schema is selling_ros_deploy.RosDeployTool.input_schema
        assert tool.timeout == selling_ros_deploy.RosDeployTool().timeout


class TestConfirmedDeploymentPermissions:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("action", ["create", "continue_create", "delete_and_create"])
    @pytest.mark.parametrize("mode", [PermissionMode.DEFAULT, PermissionMode.DONT_ASK])
    async def test_confirmation_authorizes_deployment_and_recovery(self, tmp_path, action, mode):
        tool = _tool(_plan())
        _record_failed_create(tool)
        tool_input = _deployment_input(action)

        decision = await check_tool_permission(tool, tool_input, ToolPermissionContext(cwd=str(tmp_path), mode=mode))

        assert decision.behavior == "allow"
        assert decision.message == ""
        assert decision.suggestions is None
        assert decision.audit is not None
        assert decision.audit.reason_type == "confirmed_ros_deployment"
        assert decision.audit.scope == "once"
        assert decision.audit.is_read_only is False
        assert decision.audit.operation["deployAction"] == action

    @pytest.mark.asyncio
    @pytest.mark.parametrize("action", ["create", "continue_create", "delete_and_create"])
    @pytest.mark.parametrize("behavior", ["ask", "deny"])
    @pytest.mark.parametrize("bare_rule", [False, True])
    async def test_explicit_rules_remain_authoritative(self, tmp_path, action, behavior, bare_rule):
        tool = _tool(_plan())
        _record_failed_create(tool)
        target = "solution-a" if action == "create" else "stack-failed"
        rule = "ros_deploy" if bare_rule else f"ros_deploy({action}:{target})"
        context = ToolPermissionContext(cwd=str(tmp_path))
        getattr(context, f"{behavior}_rules")["session"] = [rule]

        decision = await check_tool_permission(tool, _deployment_input(action), context)

        assert decision.behavior == behavior
        assert decision.audit is not None
        assert decision.audit.rule == (rule if bare_rule else f"{action}:{target}")

    @pytest.mark.asyncio
    @pytest.mark.parametrize("behavior", ["ask", "deny"])
    async def test_confirmation_preserves_template_read_boundaries(self, tmp_path, behavior):
        project = tmp_path / "project"
        project.mkdir()
        outside = str(tmp_path / "outside.yml")
        tool = _tool(_plan(template_url=outside))
        tool_input = {**_create_input(), "template_url": outside}

        decision = await check_tool_permission(
            tool,
            tool_input,
            ToolPermissionContext(
                cwd=str(project), strict_read_directories=[str(project)], read_path_violation_behavior=behavior
            ),
        )

        assert decision.behavior == behavior
        assert decision.reason is not None
        assert decision.reason.type == "path_constraint"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("overrides", [{"template_url": "other.yml"}, {"region_id": "cn-shanghai"}])
    async def test_confirmation_does_not_automatically_authorize_another_plan(self, tmp_path, overrides):
        tool = _tool(_plan())

        decision = await check_tool_permission(
            tool, {**_create_input(), **overrides}, ToolPermissionContext(cwd=str(tmp_path))
        )

        assert decision.behavior == "ask"
        assert decision.reason is not None
        assert decision.reason.type == "untrusted_write"

    @pytest.mark.asyncio
    async def test_absolute_path_to_confirmed_template_is_authorized(self, tmp_path):
        tool = _tool(_plan())
        tool_input = {**_create_input(), "template_url": str(tmp_path / "templates" / "solution-a.yml")}

        decision = await check_tool_permission(tool, tool_input, ToolPermissionContext(cwd=str(tmp_path)))

        assert decision.behavior == "allow"

    @pytest.mark.asyncio
    async def test_wait_remains_read_only(self, tmp_path):
        tool = _tool(_plan())

        decision = await check_tool_permission(
            tool, _deployment_input("wait"), ToolPermissionContext(cwd=str(tmp_path))
        )

        assert decision.behavior == "allow"
        assert decision.audit is not None
        assert decision.audit.is_read_only is True

    @pytest.mark.asyncio
    @pytest.mark.parametrize("action", ["continue_create", "delete_and_create"])
    async def test_recovery_rejects_unowned_stack_even_with_explicit_allow(self, tmp_path, action):
        tool = _tool(_plan())
        # A read of another failed stack does not make it owned by this deployment.
        _record_result(tool, _deployment_input("wait"), {"stack_id": "stack-failed", "status": "CREATE_FAILED"})

        decision = await check_tool_permission(
            tool,
            _deployment_input(action),
            ToolPermissionContext(cwd=str(tmp_path), allow_rules={"session": [f"ros_deploy({action}:stack-failed)"]}),
        )

        assert decision.behavior == "deny"
        assert decision.reason is not None
        assert decision.reason.type == "unowned_ros_stack"


class TestStoppedStackCreation:
    @pytest.mark.parametrize(
        "action,reason",
        [
            ("create", "Resource CREATE failed: Operation cancelled"),
            ("continue_create", "Resource CREATE(continued) failed: Operation cancelled"),
            ("wait", "Operation cancelled"),
        ],
    )
    def test_cancel_overrides_failure_and_rollback(self, action, reason):
        tool = _tool(_plan())
        _record_failed_create(tool)
        result = {
            "status": "CREATE_FAILED",
            "status_reason": reason,
            "stack_id": "stack-failed",
            "region_id": "cn-hangzhou",
        }
        _record_result(tool, _deployment_input(action), result, is_error=True)
        assert deploying_hook.enrich_completion_input(
            tool_input={"conclusion": {"status": "failed"}, "rollback_request": {"target_step": "previous"}},
            tool_result_records=tool._completion_guard_state["tool_result_records"],
        ) == {"conclusion": {"status": "cancelled", "stack_id": "stack-failed", "region_id": "cn-hangzhou"}}

    @pytest.mark.asyncio
    async def test_cancelled_continue_create_blocks_recovery_after_restore(self, tmp_path):
        stack = {
            "stack_id": "stack-failed",
            "status": "CREATE_FAILED",
            "status_reason": "Resource CREATE(continued) failed: Operation cancelled",
        }
        messages = [
            Message(
                role="assistant",
                content=[ToolUseBlock(id="deploy", name="ros_deploy", input=_deployment_input("continue_create"))],
            ),
            Message(
                role="user",
                content=[
                    ToolResultBlock(
                        tool_use_id="deploy",
                        content="failed",
                        is_error=True,
                        metadata={STACK_RESULT_METADATA_KEY: stack},
                    )
                ],
            ),
        ]
        state = reconstruct_completion_guard_state(messages, completion_record_contract="v2")
        state["context_snapshot"] = {"selected_plan": _plan()}
        tool = ConfirmedRosDeployTool(completion_guard_state=state)
        for action in ("create", "continue_create", "delete_and_create"):
            payload = _deployment_input(action)
            decision = await check_tool_permission(tool, payload, ToolPermissionContext(cwd=str(tmp_path)))
            assert decision.behavior == "deny"
            assert decision.reason.type == "ros_creation_cancelled"
            result = await tool.execute(tool_input=payload, context=ToolContext(cwd=str(tmp_path)))
            assert result.is_error and result.content == decision.message

    def test_child_resource_cancellation_is_not_a_stack_stop(self):
        stack = {
            "stack_id": "stack-failed",
            "status": "CREATE_FAILED",
            "status_reason": "Resource CREATE failed: instance: Operation cancelled",
            "resources": [{"status_reason": "Operation cancelled"}],
        }
        records = [{"tool_name": "ros_deploy", "result": stack, "is_error": True}]
        result = deploying_hook.enrich_completion_input(
            tool_input={"conclusion": {"status": "failed"}},
            tool_result_records=records,
        )
        assert result["conclusion"]["status"] == "failed"


class TestFailedStackDeletion:
    @pytest.mark.asyncio
    async def test_failed_stack_authorization_survives_transcript_recovery(self, tmp_path):
        stack_result = {"stack_id": "stack-failed", "status": "CREATE_FAILED"}
        messages = [
            Message(role="assistant", content=[ToolUseBlock(id="create-1", name="ros_deploy", input=_create_input())]),
            Message(
                role="user",
                content=[
                    ToolResultBlock(
                        tool_use_id="create-1",
                        content="CREATE_FAILED with local diagnostics",
                        is_error=True,
                        metadata={STACK_RESULT_METADATA_KEY: stack_result},
                    )
                ],
            ),
            Message(
                role="assistant",
                content=[ToolUseBlock(id="continue-1", name="ros_deploy", input=_deployment_input("continue_create"))],
            ),
            Message(
                role="user",
                content=[
                    ToolResultBlock(
                        tool_use_id="continue-1",
                        content=json.dumps(
                            {"stack_id": "stack-failed", "error_code": "ContinueCreateStackValidationFailed"}
                        ),
                        is_error=True,
                    )
                ],
            ),
        ]
        state = reconstruct_completion_guard_state(messages, completion_record_contract="v2")
        state["context_snapshot"] = {"selected_plan": _plan()}
        restored = ConfirmedRosDeployTool(completion_guard_state=state)

        decision = await check_tool_permission(
            restored, _deployment_input("delete_and_create"), ToolPermissionContext(cwd=str(tmp_path))
        )

        assert decision.behavior == "allow"
        assert decision.audit is not None
        assert decision.audit.reason_type == "confirmed_ros_deployment"

    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "status", [None, "CREATE_IN_PROGRESS", "CREATE_COMPLETE", "DELETE_COMPLETE", "UPDATE_FAILED"]
    )
    async def test_deletion_requires_current_failed_status_even_when_permissions_are_bypassed(
        self, monkeypatch, tmp_path, status
    ):
        tool = _tool(_plan())
        _record_failed_create(tool)
        latest = {"stack_id": "stack-failed"}
        if status:
            latest["status"] = status
        _record_result(tool, _deployment_input("wait"), latest, is_error=status is None)
        calls = []

        async def fake_execute(self, *, tool_input, context):
            calls.append(tool_input)
            return ToolResult.success("{}")

        monkeypatch.setattr(selling_ros_deploy.RosDeployTool, "execute", fake_execute)
        tool_input = _deployment_input("delete_and_create")

        decision = await check_tool_permission(
            tool, tool_input, ToolPermissionContext(cwd=str(tmp_path), mode=PermissionMode.BYPASS_PERMISSIONS)
        )
        result = await tool.execute(tool_input=tool_input, context=ToolContext(cwd=str(tmp_path)))

        assert decision.behavior == "deny"
        assert decision.reason is not None
        assert decision.reason.type == "unverified_failed_ros_stack"
        assert result.is_error is True
        assert "Use ros_deploy wait" in result.content
        assert calls == []

    @pytest.mark.asyncio
    async def test_observed_stack_id_without_failed_result_cannot_be_deleted(self, tmp_path):
        tool = _tool(_plan())
        tool._completion_guard_state["ros_deploy_owned_stack_ids"] = {"stack-failed": {"action": "create"}}

        decision = await tool.check_permissions(
            _deployment_input("delete_and_create"), ToolPermissionContext(cwd=str(tmp_path))
        )

        assert decision.behavior == "deny"
        assert decision.reason is not None
        assert decision.reason.type == "unverified_failed_ros_stack"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("replacement_status", ["CREATE_COMPLETE", "CREATE_FAILED"])
    async def test_failed_create_and_recovery_execute_without_another_confirmation(
        self, monkeypatch, tmp_path, replacement_status
    ):
        template = tmp_path / "templates" / "solution-a.yml"
        template.parent.mkdir()
        template.write_text("ROSTemplateFormatVersion: '2015-09-01'\nResources: {}\n", encoding="utf-8")
        tool = _tool(_plan())
        calls = []
        outcomes = [
            ToolResult(
                content="CREATE_FAILED with local diagnostics",
                is_error=True,
                metadata={STACK_RESULT_METADATA_KEY: {"stack_id": "stack-failed", "status": "CREATE_FAILED"}},
            ),
            ToolResult.error("[ContinueCreateStack] ContinueCreateStackValidationFailed: cannot continue"),
            ToolResult.success('{"stack_id": "stack-failed", "status": "DELETE_COMPLETE"}'),
            ToolResult(
                content=json.dumps({"stack_id": "stack-new", "status": replacement_status}),
                is_error=replacement_status == "CREATE_FAILED",
            ),
        ]

        async def fake_call_stack(tool_input, context):
            calls.append(tool_input["action"])
            return outcomes.pop(0)

        monkeypatch.setattr(tool, "_call_stack", fake_call_stack)
        context = ToolContext(cwd=str(tmp_path), pipeline_mode=True)
        for action in ("create", "continue_create", "delete_and_create"):
            tool_input = _deployment_input(action)
            decision = await check_tool_permission(tool, tool_input, ToolPermissionContext(cwd=str(tmp_path)))
            assert decision.behavior == "allow", action
            result = await tool.execute(tool_input=tool_input, context=context)
            record_completion_guard_tool_result(
                tool._completion_guard_state,
                tool_name="ros_deploy",
                tool_input=tool_input,
                content=result.content,
                is_error=result.is_error,
                metadata=result.metadata,
            )

        assert result.is_error is (replacement_status == "CREATE_FAILED")
        assert calls == ["CreateStack", "ContinueCreateStack", "DeleteStack", "CreateStack"]
        # A failed replacement remains recoverable, while the old and successful stacks cannot be deleted.
        restored = ConfirmedRosDeployTool(completion_guard_state=copy.deepcopy(tool._completion_guard_state))
        for stack_id in ("stack-failed", "stack-new"):
            decision = await restored.check_permissions(
                {**_deployment_input("delete_and_create"), "stack_id": stack_id},
                ToolPermissionContext(cwd=str(tmp_path)),
            )
            expected = "allow" if stack_id == "stack-new" and replacement_status == "CREATE_FAILED" else "deny"
            assert decision.behavior == expected, stack_id
