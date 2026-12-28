"""``ros_deploy`` wrapper that refuses every action until Step 2 recorded a real user confirmation.

The wrapper reads the confirmation gate from the injected
``completion_guard_state.context_snapshot`` (design 9.1). It checks the gate in
``check_permissions`` — before any permission prompt is shown — and again in ``execute`` as a
defensive re-check, so a model that ignores the deploying prompt still cannot reach a cloud write.
Confirmed deployment and recovery replace the default cloud-write prompt, while explicit rules and
path checks remain authoritative. Deletion additionally requires the current step's latest stack
result to prove CREATE_FAILED. Stack lifecycle execution remains inherited via ``super()``.

The base class is reached through a module alias on purpose: pipeline-local tool discovery enumerates
every :class:`~iac_code.tools.base.Tool` subclass exposed by each module in ``tools/`` and registers
it under ``tool.name``. Importing ``RosDeployTool`` as a module-level attribute here would make the
original class a second resolution for ``ros_deploy`` and could overwrite this wrapper.
"""

from __future__ import annotations

import os
from dataclasses import replace
from typing import Any

from iac_code.i18n import _
from iac_code.pipeline.selling.tools import ros_deploy_tool as _selling_ros_deploy
from iac_code.pipeline.selling_solution_first.hooks.deploying import cancelled_deployment, evaluate_deployment_gate
from iac_code.tools.base import ToolContext, ToolResult
from iac_code.tools.cloud.aliyun.template_source import is_remote_template_url
from iac_code.tools.path_safety import resolve_read_path
from iac_code.types.permissions import PermissionDecisionReason, PermissionResult


class ConfirmedRosDeployTool(_selling_ros_deploy.RosDeployTool):
    """Deploy ROS stacks only after ``materialize_selected_candidate`` confirmed the deployment."""

    def _deployment_gate_error(self) -> str:
        state = self._completion_guard_state if isinstance(self._completion_guard_state, dict) else {}
        snapshot = state.get("context_snapshot")
        if not isinstance(snapshot, dict):
            return "pipeline context snapshot is unavailable; deployment confirmation cannot be verified"
        return evaluate_deployment_gate(snapshot.get("selected_plan"))

    def _gate_message(self, error: str) -> str:
        return _(
            "Deployment is not authorized: {reason}\n"
            "Do not call ros_deploy. Use complete_step with a rollback_request to "
            "materialize_selected_candidate to obtain a valid confirmed deployment hand-off."
        ).format(reason=error)

    def _matches_confirmed_plan(self, input: dict, context: Any) -> bool:
        plan = self._completion_guard_state["context_snapshot"]["selected_plan"]
        template_url = input.get("template_url")
        if not isinstance(template_url, str) or not template_url:
            return False
        confirmed_template = plan["template_url"]
        if is_remote_template_url(template_url) or is_remote_template_url(confirmed_template):
            if template_url != confirmed_template:
                return False
        else:
            cwd = getattr(context, "cwd", "") or self._completion_guard_state.get("cwd") or "."
            roots = getattr(context, "relative_read_directories", None)
            actual = resolve_read_path(template_url, cwd, relative_read_directories=roots)
            confirmed = resolve_read_path(confirmed_template, cwd, relative_read_directories=roots)
            if os.path.normcase(actual) != os.path.normcase(confirmed):
                return False
        result = plan.get("selected_candidate_result")
        template = result.get("template") if isinstance(result, dict) else None
        region = template.get("region") if isinstance(template, dict) else None
        return not region or input.get("region_id") == region

    def _has_current_failed_stack_result(self, stack_id: str) -> bool:
        """Use replayable tool facts, never the model's assertion that a stack failed."""
        for record in reversed(self._completion_guard_state.get("tool_result_records", [])):
            if record.get("tool_name") != self.name:
                continue
            tool_input = record.get("input") or {}
            result = record.get("result") or {}
            if stack_id not in {tool_input.get("stack_id"), result.get("stack_id")}:
                continue
            # A replacement result describes the new stack, not the old one being deleted.
            if tool_input.get("action") == "delete_and_create" and tool_input.get("stack_id") == stack_id:
                return False
            if result.get("status"):
                return result.get("stack_id") == stack_id and result["status"] == "CREATE_FAILED"
            if (
                tool_input.get("action") == "continue_create"
                and record.get("is_error")
                and result.get("error_code") == "ContinueCreateStackValidationFailed"
            ):
                # ROS refused to start recovery; the preceding CREATE_FAILED fact still applies.
                continue
            return False
        return False

    def _recovery_permission_error(self, input: dict) -> PermissionResult | None:
        if cancelled_deployment(self._completion_guard_state.get("tool_result_records", [])):
            reason = PermissionDecisionReason(type="ros_creation_cancelled", detail="ROS creation was cancelled")
            return PermissionResult(
                behavior="deny",
                message=_(
                    "Stack creation was cancelled. Do not retry or delete. Complete the step with status cancelled."
                ),
                reason=reason,
                audit=self._audit(input, scope="once", reason=reason),
            )
        if input.get("action") != "delete_and_create":
            return None
        if unowned := self._unowned_stack_permission_error(input):
            return unowned
        stack_id = input.get("stack_id", "")
        if self._has_current_failed_stack_result(stack_id):
            return None
        reason = PermissionDecisionReason(
            type="unverified_failed_ros_stack",
            detail="the current deployment step has no current CREATE_FAILED result for this stack",
        )
        return PermissionResult(
            behavior="deny",
            message=_(
                "ROS stack {stack_id} has no current CREATE_FAILED result in this deployment step. "
                "Use ros_deploy wait to verify its status before deleting it."
            ).format(stack_id=stack_id),
            reason=reason,
            audit=self._audit(input, scope="once", reason=reason),
        )

    async def check_permissions(self, input: dict, context=None) -> PermissionResult:
        error = self._deployment_gate_error()
        if error:
            reason = PermissionDecisionReason(type="unconfirmed_ros_deployment", detail=error)
            return PermissionResult(
                behavior="deny",
                message=self._gate_message(error),
                reason=reason,
                audit=self._audit(input if isinstance(input, dict) else {}, scope="once", reason=reason),
            )
        if recovery_error := self._recovery_permission_error(input):
            return recovery_error
        result = await super().check_permissions(input, context)
        if (
            input.get("action") in {"create", "continue_create", "delete_and_create"}
            and result.behavior == "ask"
            and result.reason is not None
            and result.reason.type == "untrusted_write"
            and self._matches_confirmed_plan(input, context)
        ):
            reason = PermissionDecisionReason(
                type="confirmed_ros_deployment",
                detail="Step 2 confirmed the selected deployment and its recovery",
            )
            return replace(
                result,
                behavior="allow",
                message="",
                reason=reason,
                suggestions=None,
                audit=self._audit(input, scope="once", reason=reason),
            )
        return result

    async def execute(self, *, tool_input: dict[str, Any], context: ToolContext) -> ToolResult:
        error = self._deployment_gate_error()
        if error:
            return ToolResult.error(self._gate_message(error))
        if recovery_error := self._recovery_permission_error(tool_input):
            return ToolResult.error(recovery_error.message)
        return await super().execute(tool_input=tool_input, context=context)
