#!/usr/bin/env python3
"""Run selected process E2E cases locally or in CI with bounded parallelism."""

from __future__ import annotations

import argparse
import html
import ipaddress
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[2]
CLOUD_REFRESH_SECONDS = 600
LLM_ONLY_RUNNERS = frozenset({
    "smoke", "ros_awareness", "promotional_offer_followup", "plan_cost_refresh", "knowledge_wiki_normal",
    "resource_plan_intent",
})
SAFE_LIVE_AUDIT_NOTE = re.compile(
    r"credential audit: source=(?:llm|cloud); "
    r"location=(?:logs|artifacts|workspace|templates|other); "
    r"suffix=(?:json|jsonl|log|txt|yaml|yml|md|other)"
    r"(?:; artifact=(?:cleanup_result|cloud_resources|tool_sequence|config_audit|other_json|"
    r"a2a_request|a2a_task|a2a_persistence|pipeline_state|preflight))?\Z"
)
TERMINAL_CATEGORIES = (
    ("task_busy", r"already working|already running|task is busy|任务.{0,8}(?:运行|处理中)"),
    ("rate_limit", r"rate.?limit|throttl|\b429\b|quota|限流|配额"),
    ("timeout", r"timed? out|timeout|deadline|超时"),
    ("authentication", r"unauthorized|invalid.{0,20}api.?key|\b401\b|认证失败|鉴权失败"),
    ("permission", r"forbidden|permission denied|\b403\b|权限不足"),
    ("model_unavailable", r"model.{0,30}not found|\b404\b|模型.{0,8}不存在"),
    ("network", r"connection|network|\b50[234]\b|网络错误|连接失败"),
    ("model_context", r"context length|max(?:imum)? tokens?|上下文长度"),
)
SAFE_TERMINAL_TERMS = (
    "task", "pipeline", "recovery", "restore", "backup", "session", "context", "identity",
    "credential", "provider", "model", "permission", "input", "state", "failed", "error",
    "unavailable", "missing", "invalid", "retry", "cancelled", "canceled", "concurrent",
    "mismatch", "resume", "step", "active", "checkpoint", "journal", "lock", "conflict",
    "runtime", "execution", "message", "transport", "stream", "closed", "delivery",
    "任务", "流水线", "恢复", "备份", "会话", "上下文", "身份", "凭证", "模型", "权限", "输入",
    "状态", "失败", "错误", "不可用", "不存在", "超时", "重试", "取消", "并发",
)
TERMINAL_FIXED_CODES = (
    "pipeline_identity_mismatch", "input_response_mismatch", "permission_resume_invalid",
    "resource_selection_resume_invalid", "cloud_execution_identity_changed", "state_commit_failed",
    "external_operation_commit_failed", "pipeline_transport_delivery_required",
)
RESULT_LABELS = {
    "passed": "通过",
    "failed": "失败",
    "timeout": "超时",
    "canceled": "已取消",
    "not-started": "未开始",
}
CLEANUP_LABELS = {
    "completed": "已清理",
    "failed": "清理失败",
    "skipped": "已跳过",
    "not-needed": "无需清理",
    "unverified": "未验证",
}
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from iac_code.services.telemetry.identity import E2E_USER_ID_ENV, is_e2e_user_id  # noqa: E402
from scripts.a2a.e2e.execution_control.run_execution_control_scenarios import SCENARIO_MODES  # noqa: E402
from scripts.a2a.e2e.permission_wait.run_permission_prompt_handoff import (  # noqa: E402
    EXTRA_NODES as PERMISSION_RECOVERY_NODES,
)
from scripts.a2a.e2e.resource_selector.run_live_agui_resource_selector import (  # noqa: E402
    AGUI_FAILURE_REASONS,
    AGUI_STREAM_TRACE_CODES,
)
from scripts.a2a.e2e.resource_selector.run_live_agui_resource_selector import SCENARIOS as AGUI_SCENARIOS  # noqa: E402
from scripts.a2a.e2e.resource_selector.run_live_resource_selector import SCENARIOS as SELECTOR_SCENARIOS  # noqa: E402
from scripts.a2a.e2e.resource_selector.run_live_resource_selector_restart import FAILURE_STAGES  # noqa: E402
from scripts.a2a.e2e.run_recovery_scenarios import _SCENARIOS as A2A_RECOVERY_SCENARIOS  # noqa: E402
from scripts.a2a.e2e.run_recovery_scenarios import MULTIMODAL_SCENARIOS as A2A_MULTIMODAL_SCENARIOS  # noqa: E402
from scripts.ci.live_diagnostics import collect_live_diagnostics  # noqa: E402
from scripts.ci.model_pool import MULTIMODAL_MODELS, TEXT_MODELS, ModelAssignment, scheduled_cases  # noqa: E402
from scripts.ci.run_ecs_retention_a2a import SCENARIOS as RETENTION_SCENARIOS  # noqa: E402
from scripts.ci.run_output_limit_a2a import SCENARIOS as OUTPUT_LIMIT_SCENARIOS  # noqa: E402
from scripts.ci.run_ros_agent_awareness import SCENARIOS as ROS_AWARENESS_SCENARIOS  # noqa: E402
from scripts.pipeline.e2e.selling_solution_first.run_scenarios import SCENARIOS as SELLING_SCENARIOS  # noqa: E402
from scripts.repl.e2e.run_pipeline_scenarios import _SCENARIOS as REPL_PIPELINE_SCENARIOS  # noqa: E402
from scripts.repl.e2e.run_pipeline_scenarios import MULTIMODAL_SCENARIOS as REPL_MULTIMODAL_SCENARIOS  # noqa: E402


@dataclass(frozen=True)
class Case:
    name: str
    script: str
    args: tuple[str, ...]
    timeout: int
    suite: str = "fast"
    cloud_write: bool = False
    cleanup_grace: int = 5
    result_source: str = "summary.json"
    live_runner: str = "selling"
    resource_lock: str = ""
    group: str = ""
    multimodal: bool = False


class CloudCredentialSetupError(RuntimeError):
    """A credential helper failed without exposing its output in CI artifacts."""


FAST_CASES = (
    Case("a2a-recovery-contract", "scripts/a2a/e2e/run_contract_scenarios.py", ("--scenario", "e3a-recovery"), 480),
    Case(
        "a2a-handoff-recovery-contract", "scripts/a2a/e2e/run_contract_scenarios.py",
        ("--scenario", "e3a-handoff-recovery"), 480,
    ),
    Case("a2a-success-contract", "scripts/a2a/e2e/run_contract_scenarios.py", ("--scenario", "e3b-success"), 480),
    Case("a2a-cancel-contract", "scripts/a2a/e2e/run_contract_scenarios.py", ("--scenario", "e3b-cancel"), 480),
    Case("repl-normal-contract", "scripts/repl/e2e/run_contract_scenarios.py", (), 360),
    Case("repl-pipeline-contract", "scripts/repl/e2e/run_pipeline_contract_scenario.py", (), 360),
    # This checks the real Web HTTP/session path. Browser DOM acceptance needs Chrome and is kept manual.
    Case("web-api-contract", "scripts/web/e2e/run_contract_scenario.py", ("--skip-browser",), 360),
)
OUTPUT_LIMIT_CASES = tuple(
    Case(
        "output-limit-" + scenario,
        "scripts/ci/run_output_limit_a2a.py",
        ("--scenario", scenario),
        120,
        "fast" if scenario.startswith(("text-", "tool-")) else "full",
    )
    for scenario in OUTPUT_LIMIT_SCENARIOS
)
EXECUTION_CASES = tuple(
    Case(
        "execution-{}-{}".format(scenario, mode),
        "scripts/a2a/e2e/execution_control/run_execution_control_scenarios.py",
        ("--scenario", scenario, "--mode", mode, "--timeout", "20", "--overall-timeout", "60"),
        90,
        "full",
    )
    for scenario, modes in SCENARIO_MODES.items()
    for mode in modes
)
PERMISSION_SCRIPT = "scripts/a2a/e2e/permission_wait/run_permission_wait_restart.py"
PERMISSION_CASES = (
    Case(
        "permission-agui-generation-fence",
        "scripts/a2a/e2e/permission_wait/run_agui_generation_fence.py",
        ("--timeout", "25"), 120, "full", result_source="stdout",
    ),
    Case(
        "permission-staged-generation-fence", PERMISSION_SCRIPT,
        ("--decision", "allow_once", "--staged-backup-generation-fence", "--timeout", "20"),
        90, "full", result_source="stdout",
    ),
    Case(
        "permission-sub-pipeline-timeout",
        "scripts/a2a/e2e/permission_wait/run_sub_pipeline_permission_timeout.py",
        ("--timeout-seconds", "1"), 90, "full", result_source="result.json",
    ),
) + tuple(
    Case(
        "permission-{}-{}".format(mode, decision), PERMISSION_SCRIPT,
        ("--decision", decision, "--mode", mode, "--timeout", "20"),
        90, "full", result_source="stdout",
    )
    for mode in ("normal", "pipeline")
    for decision in ("allow_once", "deny")
) + tuple(
    Case(
        "permission-{}-{}".format(scenario, mode),
        "scripts/a2a/e2e/permission_wait/run_permission_prompt_handoff.py",
        ("--scenario", scenario, "--mode", mode), 90, "full",
    )
    for scenario in ("prompt-supersede", "confirmation-followup", "mixed-confirmation-followup")
    for mode in ("same-process", "after-restart")
) + (
    Case(
        "permission-pipeline-candidate-first", PERMISSION_SCRIPT,
        ("--decision", "allow_once", "--mode", "pipeline", "--candidate-first", "--timeout", "20"),
        90, "full", result_source="stdout",
    ),
) + tuple(
    Case(
        "permission-{}-{}".format(step, decision), PERMISSION_SCRIPT,
        ("--decision", decision, "--mode", "pipeline", "--pipeline-step-id", step, "--timeout", "20"),
        90, "full", result_source="stdout",
    )
    for step in ("solution_planning_and_selection", "materialize_selected_candidate", "deploying")
    for decision in ("allow_once", "deny")
) + tuple(
    Case(
        "permission-handoff-{}".format(decision), PERMISSION_SCRIPT,
        ("--decision", decision, "--mode", "pipeline", "--handoff-first", "--timeout", "20"),
        90, "full", result_source="stdout",
    )
    for decision in ("allow_once", "deny")
)
PERMISSION_CASES += tuple(
    Case(
        "permission-" + scenario,
        "scripts/a2a/e2e/permission_wait/run_permission_prompt_handoff.py",
        ("--scenario", scenario), 120, "full",
    )
    for scenario in PERMISSION_RECOVERY_NODES
) + tuple(
    Case(
        "permission-namespace-" + decision,
        "scripts/a2a/e2e/permission_wait/run_namespace_handoff.py",
        ("--decision", decision), 900, "full", cleanup_grace=45,
    )
    for decision in ("allow_once", "deny", "prompt")
)
CANDIDATE_BATCH_CASES = tuple(
    Case(
        "ssf-candidate-batch-" + mode,
        "scripts/pipeline/e2e/run_candidate_batch_recovery.py",
        ("--mode", mode), 90, "full",
    )
    for mode in ("same-process", "cold-recovery")
)
STEP_FOLLOWUP_CASES = tuple(
    Case(
        f"ssf-{scenario}-followup-contract", "scripts/ci/run_step_followup_contract.py",
        ("--scenario", scenario), 90, "full",
    )
    for scenario in ("step1", "step2")
) + (
    Case("ros-agent-handoff-reply-contract", "scripts/ci/run_step_followup_contract.py",
         ("--scenario", "handoff-reply"), 120, "full"),
)
WIKI_AUTO_CONTRACT_CASES = tuple(
    Case(f"wiki-auto-{scenario}-contract", "scripts/ci/run_wiki_auto_search_contract.py",
         ("--scenario", scenario), 180, "fast" if scenario in {"off", "normal-order", "empty", "request"} else "full")
    for scenario in (
        "off", "normal-order", "empty", "pipeline-order", "late-isolation", "recovery", "cancel-error", "request",
    )
)
MATERIALIZE_BOUNDARY_CONTRACT_CASES = (
    Case("ssf-step2-materialize-boundary-contract", "scripts/ci/cases/cdn_oss_step2/run_contract.py", (), 180, "full"),
)
CASES = (
    FAST_CASES + OUTPUT_LIMIT_CASES + EXECUTION_CASES + PERMISSION_CASES
    + CANDIDATE_BATCH_CASES + STEP_FOLLOWUP_CASES + WIKI_AUTO_CONTRACT_CASES + MATERIALIZE_BOUNDARY_CONTRACT_CASES
)
LIVE_SCRIPT = "scripts/pipeline/e2e/selling_solution_first/run_scenarios.py"
SELLING_CIDR_POOLS = tuple(str(pool) for pool in ipaddress.IPv4Network("10.250.0.0/16").subnets(new_prefix=22))
if len(SELLING_SCENARIOS) > len(SELLING_CIDR_POOLS):
    raise ValueError("selling E2E scenario count exceeds isolated CIDR pool count")


def _selling_group(spec: Any) -> str:
    for group in ("core", "recovery", "multimodal", "legacy", "safety"):
        if group in spec.suites:
            return group
    raise ValueError("unclassified selling E2E scenario: " + spec.name)


LIVE_CASES = tuple(
    Case(
        f"ssf-{scenario}-followup-a2a", "scripts/ci/run_step_followup_a2a.py",
        ("--scenario", scenario), 1200 if scenario == "step1" else 2700, "live",
        live_runner="step_followup", group="readonly",
    )
    for scenario in ("step1", "step2")
) + tuple(
    Case(f"ecs-retention-{scenario}", "scripts/ci/run_ecs_context_a2a.py",
         ("--scenario", scenario), 5400, "live", live_runner="step_followup", group="readonly")
    for scenario in ("selection-recovery", "context-boundaries")
) + tuple(
    Case(
        "ssf-" + spec.name, LIVE_SCRIPT,
        ("--scenario", spec.name, "--cidr-pool", SELLING_CIDR_POOLS[index]), 2700, "live",
        cloud_write=spec.cloud_write, cleanup_grace=900,
        resource_lock=spec.resource_lock, group=_selling_group(spec), multimodal=spec.multimodal,
    )
    for index, spec in enumerate(SELLING_SCENARIOS)
    if spec.surface.value not in {"web", "desktop"}
) + tuple(
    Case(
        "selector-" + scenario, "scripts/a2a/e2e/resource_selector/run_live_resource_selector.py",
        ("--scenario", scenario), 1800, "live", cleanup_grace=60,
        live_runner="selector", group="readonly",
    )
    for scenario in SELECTOR_SCENARIOS
) + tuple(
    Case(
        "selector-restart-{}-{}-{}".format(mode, style, answer),
        "scripts/a2a/e2e/resource_selector/run_live_resource_selector_restart.py",
        ("--mode", mode, "--restart-style", style, "--answer", answer),
        1800, "live", cleanup_grace=60, live_runner="selector", group="readonly",
    )
    for mode in ("normal", "pipeline")
    for style in ("sigterm", "sigkill", "released")
    for answer in ("selected", "canceled")
) + tuple(
    Case(
        "agui-selector-" + scenario, "scripts/a2a/e2e/resource_selector/run_live_agui_resource_selector.py",
        ("--scenario", scenario), 1800, "live", cleanup_grace=60,
        live_runner="agui_selector", group="agui",
    )
    for scenario in AGUI_SCENARIOS
) + tuple(
    Case(
        "repl-pipeline-" + scenario, "scripts/repl/e2e/run_pipeline_scenarios.py",
        ("--scenario", scenario), 2700, "live", cloud_write=True,
        cleanup_grace=900, live_runner="repl", group="repl", multimodal=scenario in REPL_MULTIMODAL_SCENARIOS,
        resource_lock="rollback-stack-cleanup" if "cleanup" in scenario else "",
    )
    for scenario in REPL_PIPELINE_SCENARIOS
) + tuple(
    Case(
        "a2a-recovery-" + scenario, "scripts/a2a/e2e/run_recovery_scenarios.py",
        ("--scenario", scenario), 2700, "live", cleanup_grace=60,
        live_runner="legacy_a2a_readonly", group="readonly",
    )
    for scenario in ("redaction-step4", "iac-code-web-2c4g-step4")
) + tuple(
    Case(
        "a2a-recovery-" + scenario, "scripts/a2a/e2e/run_recovery_scenarios.py",
        ("--scenario", scenario, "--ci-teardown") +
        (("--deterministic",) if scenario == "fault-after-snapshot" else ()),
        2700, "live", cloud_write=True,
        cleanup_grace=900, live_runner="legacy_a2a", group="legacy",
        multimodal=scenario in A2A_MULTIMODAL_SCENARIOS,
    )
    for scenario in A2A_RECOVERY_SCENARIOS
    if scenario not in {"redaction-step4", "iac-code-web-2c4g-step4"}
) + (
    Case(
        "repl-aliyun-readonly-canary", "scripts/repl/e2e/run_real_aliyun_contract_canary.py",
        (), 900, "live", cleanup_grace=60, live_runner="canary", group="readonly",
    ),
) + tuple(
    Case(
        "ros-awareness-" + scenario, "scripts/ci/run_ros_agent_awareness.py",
        ("--scenario", scenario), 240, "live", live_runner="ros_awareness", group="readonly",
    )
    for scenario in ROS_AWARENESS_SCENARIOS
) + (
    Case(
        "resource-plan-intent-a2a", "scripts/ci/run_resource_plan_intent_a2a.py", (), 1800, "live",
        live_runner="resource_plan_intent", group="readonly", multimodal=True,
    ),
    Case(
        "promotional-offer-followup-a2a", "scripts/ci/run_promotional_offer_followup_a2a.py", (), 1200, "live",
        live_runner="promotional_offer_followup", group="readonly",
    ),
    Case(
        "plan-cost-refresh-a2a", "scripts/ci/run_plan_cost_refresh_a2a.py", (), 1800, "live",
        live_runner="plan_cost_refresh", group="readonly",
    ),
    Case(
        "knowledge-wiki-normal-a2a", "scripts/ci/run_knowledge_wiki_a2a.py",
        ("--scenario", "normal", "--repeat", "1"), 1800, "live",
        live_runner="knowledge_wiki_normal", group="readonly",
    ),
    Case(
        "knowledge-wiki-boundaries-a2a", "scripts/ci/run_knowledge_wiki_a2a.py",
        ("--scenario", "boundaries"), 1800, "live", live_runner="knowledge_wiki_normal", group="readonly",
    ),
    Case(
        "knowledge-wiki-handoff-a2a", "scripts/ci/run_knowledge_wiki_a2a.py",
        ("--scenario", "handoff", "--repeat", "1"), 5400, "live",
        live_runner="knowledge_wiki", group="readonly",
    ),
    Case(
        "knowledge-wiki-p19-a2a", "scripts/ci/run_knowledge_wiki_a2a.py",
        ("--scenario", "p19"), 3000, "live", live_runner="knowledge_wiki", group="readonly",
    ),
    Case(
        "knowledge-wiki-step2-a2a", "scripts/ci/run_knowledge_wiki_a2a.py",
        ("--scenario", "step2"), 5400, "live", live_runner="knowledge_wiki", group="readonly",
    ),
    *tuple(
        Case(f"wiki-auto-{name}-a2a", "scripts/ci/run_knowledge_wiki_a2a.py",
             ("--scenario", scenario, "--wiki-auto-search"), 5400, "live",
             live_runner="knowledge_wiki_normal" if name == "normal" else "knowledge_wiki", group="readonly")
        for name, scenario in (("normal", "normal"), ("pipeline", "step2"), ("p19", "p19"), ("handoff", "handoff"))
    ),
    Case(
        "coupon-budget-a2a", "scripts/ci/run_coupon_budget_a2a.py", (), 1800, "live",
        live_runner="coupon_budget", group="readonly",
    ),
    Case(
        "coupon-budget-mock-a2a", "scripts/ci/run_coupon_budget_mock_a2a.py", (), 3600, "live",
        live_runner="coupon_budget_mock", group="readonly",
    ),
    Case("smoke-a2a-vpc", "scripts/a2a/smoke/test_a2a_vpc.py", (), 800, "live", live_runner="smoke", group="smoke"),
    Case("smoke-acp-vpc", "scripts/acp/smoke/test_acp_vpc.py", (), 450, "live", live_runner="smoke", group="smoke"),
    Case(
        "smoke-headless-vpc", "scripts/headless/smoke/test_headless_vpc.py",
        (), 1050, "live", live_runner="smoke", group="smoke",
    ),
)
RETENTION_CASES = tuple(
    Case(f"ecs-retention-{name}", "scripts/ci/run_ecs_retention_a2a.py", ("--scenario", name),
         2700, "live", live_runner="ecs_retention", group="retention")
    for name in RETENTION_SCENARIOS
)
LIVE_CASES += RETENTION_CASES
MATERIALIZE_BOUNDARY_CASES = (
    Case("ssf-step2-cdn-topology", "scripts/ci/cases/cdn_oss_step2/run.py", (),
         1230, "live", live_runner="materialize_boundary", group="readonly"),
)
LIVE_CASES += MATERIALIZE_BOUNDARY_CASES
from scripts.ci.local_cases import load_case_specs  # noqa: E402

LOCAL_CASES = tuple(Case(**spec) for spec in load_case_specs(REPO_ROOT))
LIVE_CASES += LOCAL_CASES
CASES += LIVE_CASES
if len({case.name for case in CASES}) != len(CASES):
    raise ValueError("Duplicate E2E case registration")
EXCLUDED = (
    (
        "selling_solution_first Web and Desktop cases (W01, W02, D01)",
        "require provisioned Chrome or a native Desktop package and display host",
    ),
    ("StartChat permission wait", "depends on an external StartChat endpoint and mutable permission state"),
    ("Qoder MCP reconnect", "requires a Qoder installation and its local MCP state"),
    ("Web browser contract", "requires provisioned Chrome and playwright-core; API coverage is listed separately"),
)
LOCAL_TELEMETRY_SCRIPTS = frozenset({
    "scripts/a2a/e2e/run_contract_scenarios.py",
    "scripts/repl/e2e/run_contract_scenarios.py",
    "scripts/repl/e2e/run_pipeline_contract_scenario.py",
    "scripts/web/e2e/run_contract_scenario.py",
    "scripts/pipeline/e2e/selling_solution_first/run_scenarios.py",
    "scripts/repl/e2e/run_real_aliyun_contract_canary.py",
})
LOCAL_TELEMETRY_LIVE_CASES = frozenset({
    "ssf-a2a-happy-multi-plan", "ssf-a2a-redaction-contract", "repl-aliyun-readonly-canary",
})


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--suite",
        choices=(
            "fast", "full", "live", "live-core", "live-recovery", "live-multimodal",
            "live-readonly", "live-legacy", "live-safety", "live-repl", "live-smoke", "live-agui",
            "live-retention", "all",
        ),
        default="fast",
    )
    parser.add_argument("--case", action="append", choices=sorted(case.name for case in CASES))
    parser.add_argument("--pipeline", help="Run one step of this bundled pipeline instead of registered cases")
    parser.add_argument("--step", help="Pipeline step ID; requires --pipeline")
    parser.add_argument("--context-file", type=Path, help="Single-step JSON fixture: context, prompt, files")
    parser.add_argument("--step-prompt", help="Override the single-step fixture prompt")
    parser.add_argument("--step-surface", choices=("repl", "web", "a2a", "a2a_rich"), default="a2a")
    parser.add_argument("--expect-outcome", choices=("completed", "waiting_input", "rollback", "permission_required"))
    parser.add_argument("--step-timeout", type=int, default=900)
    from scripts.ci.ros_endpoint import validate_ros_endpoint

    parser.add_argument("--ros-endpoint", type=validate_ros_endpoint, help="Override the selected step's ROS endpoint")
    parser.add_argument("--jobs", type=int, help="Maximum running cases (live: 12; offline: 3)")
    parser.add_argument("--retries", type=int, choices=(0, 1), default=0,
                        help="Rerun each failed case at most once, preserving its model and acceptance")
    parser.add_argument("--case-model", action="append", default=[], metavar="CASE=MODEL",
                        help="Pin a selected live case to a model in its pool; repeatable")
    parser.add_argument("--no-model-pool", action="store_true", help="Keep original model selection")
    parser.add_argument("--text-model", action="append", choices=TEXT_MODELS, help="Restrict text pool; repeatable")
    parser.add_argument("--multimodal-model", action="append", choices=MULTIMODAL_MODELS,
                        help="Restrict multimodal pool; repeatable")
    parser.add_argument("--text-model-jobs", type=int, choices=(1, 2, 3), default=2)
    parser.add_argument("--multimodal-model-jobs", type=int, choices=(1, 2, 3), default=1)
    parser.add_argument("--run-dir", type=Path, default=REPO_ROOT / "ci-e2e-report")
    parser.add_argument("--credential-source-dir", type=Path)
    parser.add_argument("--cloud-credential-helper", type=Path)
    parser.add_argument("--cloud-credential-python", type=Path)
    parser.add_argument("--allow-cloud-write", action="store_true")
    parser.add_argument("--list", action="store_true", help="Show the allowlist and exclusions without running")
    args = parser.parse_args(argv)
    if args.ros_endpoint and not (args.pipeline or args.case == ["ssf-step2-cdn-topology"]):
        parser.error("--ros-endpoint requires --pipeline or only --case ssf-step2-cdn-topology")
    if bool(args.pipeline) != bool(args.step):
        parser.error("--pipeline and --step must be supplied together")
    if args.pipeline:
        if args.case or args.suite != "fast" or args.allow_cloud_write:
            parser.error("Single-step execution cannot be combined with --case, --suite or --allow-cloud-write")
        if not 1 <= args.step_timeout <= 7200:
            parser.error("--step-timeout must be between 1 and 7200 seconds")
    elif (args.context_file or args.step_prompt or args.expect_outcome
          or args.step_surface != "a2a" or args.step_timeout != 900):
        parser.error("Single-step fixture options require --pipeline and --step")
    try:
        selected = select_cases(args)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    pins: dict[str, str] = {}
    by_name = {case.name: case for case in selected}
    for item in args.case_model:
        name, separator, model = item.partition("=")
        case = by_name.get(name)
        if not separator or case is None or case.suite != "live" or args.no_model_pool:
            parser.error("--case-model requires a selected live case and an enabled model pool")
        models = (args.multimodal_model or MULTIMODAL_MODELS) if case.multimodal else (args.text_model or TEXT_MODELS)
        if model not in models or name in pins:
            parser.error("--case-model must use a matching pool model and cannot duplicate a case")
        pins[name] = model
    args.case_models = pins
    if args.jobs is None:
        args.jobs = 12 if any(case.suite == "live" for case in selected) else 3
    if args.jobs < 1 or args.jobs > 16:
        parser.error("--jobs must be between 1 and 16")
    if not args.list and any(case.suite == "live" for case in selected):
        if args.credential_source_dir is None:
            parser.error("live cases require --credential-source-dir")
        if args.cloud_credential_helper is not None and not args.cloud_credential_helper.is_file():
            parser.error("--cloud-credential-helper must name an existing file")
        if args.cloud_credential_python is not None and not args.cloud_credential_python.is_file():
            parser.error("--cloud-credential-python must name an existing Python interpreter")
        if args.cloud_credential_python is not None and args.cloud_credential_helper is None:
            parser.error("--cloud-credential-python requires --cloud-credential-helper")
        needs_cloud = any(case.live_runner not in LLM_ONLY_RUNNERS for case in selected)
        required_files = [".credentials.yml", "settings.yml"]
        if needs_cloud and args.cloud_credential_helper is None:
            required_files.append(".cloud-credentials.yml")
        missing = [
            name
            for name in required_files
            if not (args.credential_source_dir / name).is_file()
        ]
        if missing:
            parser.error("credential source directory lacks required files: " + ", ".join(missing))
        if any(case.cloud_write for case in selected) and not args.allow_cloud_write:
            parser.error("selected live cases create ROS resources; pass --allow-cloud-write")
    return args


def select_cases(args: argparse.Namespace) -> list[Case]:
    if getattr(args, "pipeline", None):
        from scripts.ci.run_pipeline_step import load_fixture, pipeline_directory

        directory = pipeline_directory(args.pipeline)
        specification = yaml.safe_load((directory / "pipeline.yaml").read_text(encoding="utf-8"))
        if args.step not in {step["id"] for step in specification["steps"]}:
            raise ValueError("Unknown pipeline step")
        load_fixture(args.context_file)
        command = ["--pipeline", args.pipeline, "--step", args.step, "--surface", args.step_surface,
                   "--timeout", str(args.step_timeout)]
        for option, value in (("--context-file", args.context_file), ("--prompt", args.step_prompt),
                              ("--expect-outcome", args.expect_outcome)):
            if value is not None:
                command.extend((option, str(value.resolve() if isinstance(value, Path) else value)))
        if getattr(args, "ros_endpoint", None):
            command.extend(("--ros-endpoint", args.ros_endpoint))
        return [Case("pipeline-step", "scripts/ci/run_pipeline_step.py", tuple(command), args.step_timeout + 30,
                     "live", live_runner="pipeline_step", group="readonly")]
    if args.case:
        chosen = set(args.case)
        selected = [case for case in CASES if case.name in chosen]
        if getattr(args, "ros_endpoint", None):
            selected = [replace(case, args=(*case.args, "--ros-endpoint", args.ros_endpoint)) for case in selected]
        return selected
    if args.suite == "fast":
        return list(FAST_CASES) + [case for case in OUTPUT_LIMIT_CASES + WIKI_AUTO_CONTRACT_CASES
                                 if case.suite == "fast"]
    if args.suite == "full":
        return list(
            FAST_CASES + OUTPUT_LIMIT_CASES + EXECUTION_CASES + PERMISSION_CASES
            + CANDIDATE_BATCH_CASES + STEP_FOLLOWUP_CASES + WIKI_AUTO_CONTRACT_CASES
            + MATERIALIZE_BOUNDARY_CONTRACT_CASES
        )
    if args.suite == "live":
        return list(LIVE_CASES)
    if args.suite.startswith("live-"):
        return [case for case in LIVE_CASES if case.group == args.suite.removeprefix("live-")]
    return list(CASES)


def _case_env(case_dir: Path, case: Case, user_id: str) -> dict[str, str]:
    blocked = (
        "ALIBABA_CLOUD_", "ALIYUN_", "AKLESS_", "DASHSCOPE_", "OPENAI_", "IAC_CODE_", "ANTHROPIC_",
        "OTEL_EXPORTER_",
    )
    env = {key: value for key, value in os.environ.items() if not key.startswith(blocked)}
    # A font is a non-secret runner asset, independent of runtime credentials/settings.
    font_path = os.environ.get("IAC_CODE_E2E_FONT_PATH")
    if font_path:
        env["IAC_CODE_E2E_FONT_PATH"] = font_path
    env["IAC_CODE_CONFIG_DIR"] = str(case_dir / "config")
    if case.suite == "live":
        env["IAC_CODE_WIKI_AUTO_SEARCH"] = "true"
    env[E2E_USER_ID_ENV] = user_id
    if (case.suite != "live" and case.script in LOCAL_TELEMETRY_SCRIPTS
        or case.name in LOCAL_TELEMETRY_LIVE_CASES):
        env["IAC_CODE_TELEMETRY_LOCAL_ONLY"] = "1"
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _prepare_e2e_user_id(settings_path: Path) -> str:
    settings = yaml.safe_load(settings_path.read_text(encoding="utf-8"))
    if not isinstance(settings, dict):
        raise ValueError("settings.yml must contain a mapping")
    user_id = settings.get("userID")
    if not is_e2e_user_id(user_id):
        user_id = "iac_user_e2e_" + uuid.uuid4().hex
        settings["userID"] = user_id
        settings_path.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding="utf-8")
    return user_id


def _prepare_cloud_credentials(helper: Path, config_dir: Path, helper_python: Path | None = None) -> None:
    command = [
        str(helper_python or sys.executable), str(helper), "cloud", "--output",
        str(config_dir / ".cloud-credentials.yml"),
    ]
    try:
        result = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, timeout=90, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise CloudCredentialSetupError(type(exc).__name__) from exc
    if result.returncode != 0 or not (config_dir / ".cloud-credentials.yml").is_file():
        raise CloudCredentialSetupError("helper returned no usable cloud credential")


def _stop_tree(process: subprocess.Popen[bytes], grace: int) -> None:
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, check=False)
        else:
            os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=grace)
    except subprocess.TimeoutExpired:
        pass
    # The parent may exit while a child is still in cleanup; close the whole group.
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True, check=False)
        else:
            os.killpg(process.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    try:
        process.wait(timeout=5)
    except subprocess.TimeoutExpired:
        # Still report the timeout if the OS has not reaped an unkillable process.
        pass


def _read_summary(case_dir: Path, source: str) -> dict[str, Any] | None:
    path = case_dir / source
    if not path.is_file():
        return None
    try:
        content = path.read_text(encoding="utf-8")
        if source == "stdout.log":
            lines = content.splitlines()
            if not lines:
                return None
            content = lines[-1]
        value = json.loads(content)
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _live_cleanup_status(case: Case, summary: dict[str, Any] | None) -> str:
    readonly_runners = {
        "selector", "agui_selector", "canary", "legacy_a2a_readonly", "coupon_budget", "coupon_budget_mock",
        "step_followup", "knowledge_wiki", "pipeline_step", "materialize_boundary",
    }
    if case.live_runner in readonly_runners | LLM_ONLY_RUNNERS:
        return "not-needed"
    if summary is None:
        return "unverified"
    if case.live_runner == "legacy_a2a":
        return str(summary.get("cleanup_status") or "unverified")
    if case.live_runner == "repl":
        checks = summary.get("checks")
        if isinstance(checks, dict):
            teardown = [value for key, value in checks.items() if str(key).startswith("teardown:")]
            if any(value is False for value in teardown):
                return "failed"
            if teardown and all(value is True for value in teardown):
                return "completed"
        return "unverified"
    return str(summary.get("cleanup_status") or "unverified")


def _public_live_summary(summary: dict[str, Any] | None, cleanup_status: str | None = None) -> dict[str, Any] | None:
    if summary is None:
        return None
    # Live runner notes, errors, and filesystem paths can contain provider data.
    # Keep only fixed-schema status fields in CI artifacts and rendered reports.
    checks = summary.get("checks")
    raw_watchdog = summary.get("watchdog")
    watchdog: dict[str, Any] | None = None
    if isinstance(raw_watchdog, dict):
        state = raw_watchdog.get("state")
        action = raw_watchdog.get("action")
        waiting_for = raw_watchdog.get("waitingFor")
        elapsed = raw_watchdog.get("elapsedSeconds")
        cue = raw_watchdog.get("cue")
        if (
            isinstance(state, str)
            and state in {
                "waiting_for_input", "terminal_error", "normal_operation", "unknown", "unavailable", "no_output",
            }
            and isinstance(action, str)
            and action in {"early_abort", "observe"}
            and isinstance(waiting_for, str)
            and re.fullmatch(r"[A-Za-z0-9 _()-]{1,100}", waiting_for)
            and isinstance(elapsed, (int, float))
            and not isinstance(elapsed, bool)
        ):
            watchdog = {
                "state": state, "action": action, "waitingFor": waiting_for,
                "elapsedSeconds": round(max(0.0, min(float(elapsed), 2700.0)), 1),
            }
            if isinstance(cue, str) and cue in {"ask_question", "candidate_controls", "repl_prompt", "none"}:
                watchdog["cue"] = cue
            input_kind = raw_watchdog.get('inputKind')
            if isinstance(input_kind, str) and input_kind in {
                'clarification', 'candidate_selection', 'deployment_confirmation', 'permission',
                'normal_chat', 'none', 'unknown',
            }:
                watchdog['inputKind'] = input_kind
            handler = raw_watchdog.get('suggestedHandler')
            if isinstance(handler, str) and handler in {
                'question_driver', 'scenario_selection', 'scenario_confirmation', 'scenario_permission', 'none',
            }:
                watchdog['suggestedHandler'] = handler
            hint = raw_watchdog.get('semanticHint')
            if isinstance(hint, str) and hint in {
                'expected_target_mentioned', 'different_target_mentioned', 'insufficient_evidence', 'none',
            }:
                watchdog['semanticHint'] = hint
    raw_progress = summary.get("progress")
    allowed_progress = {
        "candidate_selection_ready", "candidate_selection_submitted", "user_input_required", "user_input_received",
        "step_started", "step_completed", "pipeline_completed", "pipeline_failed",
        "step_started_deploying", "step_completed_deploying", "ros_deploy_used",
        "aliyun_api_used", "ros_stack_used", "bash_used",
        "ros_deploy_result", "ros_deploy_result_error", "ros_deploy_create_failure",
        "pipeline_completed_early_exit", "stack_progress", "stack_progress_create_complete",
        "stack_progress_create_failed",
        "cleanup_ledger_files", "cleanup_ledger_found", "observed_stack_count",
        "cloud_stack_without_ledger", "cloud_stack_not_created", "cloud_probe_failures",
        "cleanup_failure_create_failed", "cleanup_failure_create_failed_after_rollback",
        "cleanup_failure_route_conflict", "cleanup_failure_route_conflict_after_rollback",
        "cleanup_failure_stack_exists", "cleanup_failure_stack_exists_after_rollback",
        "cleanup_failure_invalid_cidr_block", "cleanup_failure_invalid_cidr_block_after_rollback",
        "rollback_intent_present", "rollback_intent_stale", "rollback_intent_security_group_create",
        "rollback_intent_vswitch_create", "rollback_text_vswitch_type", "rollback_text_vswitch_id",
        "rollback_text_vswitch_create_clause",
    }
    public = {
        "case_id": summary.get("case_id"),
        "scenario": summary.get("scenario"),
        "status": summary.get("status") or ("passed" if summary.get("passed") is True else "failed"),
        "cleanup_status": cleanup_status or summary.get("cleanup_status"),
        "checks": {str(key): value for key, value in checks.items() if isinstance(value, bool)}
        if isinstance(checks, dict)
        else {},
    }
    if summary.get("scenario") in {"pipeline-step", "materialize-boundary/cdn-topology"} and summary.get("outcome") in {
        "completed", "waiting_input", "rollback", "permission_required", "failed",
    }:
        public["outcome"] = summary["outcome"]
    if summary.get("scenario") == "materialize-boundary/cdn-topology":
        if summary.get("acceptance_scope") in {"template_generation", "step2_materialization"}:
            public["acceptance_scope"] = summary["acceptance_scope"]
        if summary.get("deployment_stage") in {"awaiting_confirmation", "waiting_user_input", "not_reached"}:
            public["deployment_stage"] = summary["deployment_stage"]
        if summary.get("review_method") in {"runner", "agent"}:
            public["review_method"] = summary["review_method"]
        for field in ("runner_review_status", "agent_review_status"):
            if summary.get(field) in {"passed", "failed", "unverified", "unavailable", "not_run"}:
                public[field] = summary[field]
        for field in ("agent_blocking_count", "agent_advisory_count"):
            value = summary.get(field)
            if type(value) is int and 0 <= value <= 8:
                public[field] = value
    if summary.get("scenario") == "promotional-offer-followup-a2a":
        quality = summary.get("model_quality")
        metric = quality.get("minimum_memory_extraction") if isinstance(quality, dict) else None
        if isinstance(metric, dict) and metric.get("blocking") is False and metric.get("status") in (
            "passed", "failed", "not_exercised",
        ):
            public["model_quality"] = {"minimum_memory_extraction": {
                "status": metric["status"], "blocking": False,
            }}
            public["notes"] = ["模型质量观察（非阻塞）：最低值／推荐值提取 " + metric["status"]]
    restart_stage = summary.get("selector_restart_failure_stage")
    if isinstance(restart_stage, str) and restart_stage in FAILURE_STAGES:
        public["selector_restart_failure_stage"] = restart_stage
    if summary.get("scenario") in AGUI_SCENARIOS:
        trace = summary.get("aguiStreamTrace")
        if isinstance(trace, list):
            public["aguiStreamTrace"] = [
                value for value in trace[-40:] if isinstance(value, str) and value in AGUI_STREAM_TRACE_CODES
            ]
        if summary.get("agui_failure_reason") in AGUI_FAILURE_REASONS:
            public["agui_failure_reason"] = summary["agui_failure_reason"]
        for key in ("candidateCount", "leadInTurns", "leadInPermissionTurns", "leadInConversationTurns",
                    "leadInDeniedShellPermissions", "leadInDeniedLocalFilePermissions",
                    "leadInAllowedWorkspaceFilePermissions",
                    "leadInPendingReadOnlyPermissions", "leadInPendingShellPermissions", "leadInPendingWorkspaceWrites",
                    "leadInCandidateTurns", "leadInQuestionTurns",
                    "aguiA2aPendingInputCount", "aguiA2aPendingAlreadyAppliedCount"):
            count = summary.get(key)
            if type(count) is int and 0 <= count <= 10000:
                public[key] = count
        state = summary.get('aguiA2aTaskState')
        if isinstance(state, str) and state in {
            'submitted', 'working', 'input-required', 'completed', 'failed', 'canceled',
            'rejected', 'unknown', 'unavailable',
        }:
            public['aguiA2aTaskState'] = state
    raw_diagnostics = summary.get("diagnostics")
    if isinstance(raw_diagnostics, dict):
        diagnostics: dict[str, Any] = {}
        headless = raw_diagnostics.get("headless_output")
        if isinstance(headless, dict):
            output_details = {}
            for output_format in ("text", "json", "stream-json"):
                raw = headless.get(output_format)
                if not isinstance(raw, dict):
                    continue
                detail = {}
                for field in ("stdout_length", "stderr_length", "text_length", "parse_error_line",
                              "parse_error_column", "parse_error_count", "line_count", "tool_error_count",
                              "permission_denial_count"):
                    value = raw.get(field)
                    if type(value) is int and 0 <= value <= 1024 * 1024 * 1024:
                        detail[field] = value
                if type(raw.get("exit_code")) is int and -128 <= raw["exit_code"] <= 255:
                    detail["exit_code"] = raw["exit_code"]
                for field in ("json_valid", "json_object", "text_field_present", "usage_field_present",
                              "usage_object", "input_tokens_integer", "error_present"):
                    if type(raw.get(field)) is bool:
                        detail[field] = raw[field]
                if raw.get("error_category") in {
                    "none", "other", "rate_limit", "authentication", "timeout", "connection", "max_turns",
                }:
                    detail["error_category"] = raw["error_category"]
                for field, allowed in {
                    "event_counts": {"text_delta", "thinking_delta", "message_end", "error", "tool_use_start",
                                     "tool_use_end", "tool_result", "tool_input_delta", "permission_request", "other"},
                    "stop_reason_counts": {"end_turn", "tool_use", "max_turns", "stop_sequence", "max_tokens", "other"},
                    "checks": {"JSON parsed successfully", "contains text field", "text is non-empty",
                               "contains usage field", "usage contains input_tokens", "at least 3 event lines",
                               "all lines are valid JSON", "contains text_delta events", "contains message_end event"},
                }.items():
                    values = raw.get(field)
                    if isinstance(values, dict):
                        detail[field] = {key: value for key, value in values.items() if key in allowed and (
                            type(value) is bool if field == "checks"
                            else type(value) is int and 0 <= value <= 1000000
                        )}
                output_details[output_format] = detail
            diagnostics["headless_output"] = output_details
        categories = raw_diagnostics.get("2c4g_constraint_categories")
        allowed_categories = {
            "property:" + value for value in {
                "vcpu", "cpu", "cpu_core_count", "CpuCoreCount", "memory", "MemorySize", "other"}
        } | {"verification_mode:" + value for value in {"direct", "tool", "llm", "other"}} | {
            "unit:" + value for value in {"count", "gib", "GiB", "GB", "MiB", "other"}
        } | {"evidence:" + value for value in {"aliyun_api", "bash", "read_file", "other",
            "ros_get_template_parameter_constraints", "ros_preview_template", "ros_estimate_template_cost"}} | {
            "status:" + value for value in {"satisfied", "unsatisfied", "unverified", "other"}
        } | {"actual_unit:" + value for value in {"count", "gib", "GiB", "GB", "MiB", "other"}} | {
            "actual_value:" + value for value in {"2", "4", "other"}
        } | {"parameter_binding:" + value for value in {"InstanceType", "other"}}
        allowed_categories |= {"evidence_type:" + value for value in {"tool", "llm", "direct", "other"}}
        allowed_categories |= {"evidence_product:" + value for value in {"ecs", "ros", "other"}}
        allowed_categories |= {"evidence_action:" + value for value in {
            "DescribeInstanceTypes", "GetTemplateParameterConstraints", "PreviewStack", "other"}}
        allowed_categories |= {"evidence_result_leaf:" + value for value in {
            "CpuCoreCount", "MemorySize", "AllowedValues", "other"}}
        if isinstance(categories, dict):
            diagnostics["2c4g_constraint_categories"] = {k: v for k, v in categories.items()
                if k in allowed_categories and isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 10000}
        probe = raw_diagnostics.get("2c4g_sdk_probe_category")
        if probe in {"missing_or_invalid_instance_type", "sdk_error", "wrong_real_sku", "verified",
                     "incomplete_model_verification"}:
            diagnostics["2c4g_sdk_probe_category"] = probe
        sizes = raw_diagnostics.get("2c4g_sdk_observed_sizes")
        if isinstance(sizes, list) and len(sizes) <= 8:
            diagnostics["2c4g_sdk_observed_sizes"] = [
                {"cpu": row["cpu"], "memoryGiB": row["memoryGiB"]}
                for row in sizes if isinstance(row, dict)
                and type(row.get("cpu")) in {int, float} and 0 < row["cpu"] <= 65536
                and type(row.get("memoryGiB")) in {int, float} and 0 < row["memoryGiB"] <= 1048576
            ]
        for key in (
            "question_driver_answer_count", "question_driver_unknown_detail_restated_count",
            "question_driver_option_review_count", "redaction_noecho_parameter_count",
            "question_driver_parameter_vpc_id_count", "question_driver_parameter_zone_id_count",
            "question_driver_parameter_review_count",
            "redaction_canonical_option_count",
            "redaction_intent_requested_candidate_count", "redaction_architecture_candidate_count",
            "redaction_intent_structured_candidate_count",
            "redaction_noecho_non_password_name_count", "redaction_noecho_parameter_value_count",
            "redaction_canonical_usage_counter_count", "redaction_public_usage_counter_count",
            "redaction_legacy_non_numeric_token_field_count",
            "question_driver_llm_count", "question_driver_facts_fallback_count",
            "question_driver_new_count", "question_driver_supplement_count", "question_driver_repeat_count",
            "question_driver_goal_reset_count", "question_driver_review_count", "question_driver_identity_review_count",
            "question_driver_option_count", "canary_wrong_page_size_count", "canary_extra_params_count",
            "rollback_planning_pending_input_count",
            "2c4g_successful_completion_count", "2c4g_cost_completion_count",
            "2c4g_sdk_returned_count", "2c4g_sdk_cpu_mismatch_count", "2c4g_sdk_memory_mismatch_count",
            "fault_pending_input_count",
            "quote_tool_result_count", "quote_missing_resources_count", "quote_marked_failure_count",
            'quote_shape_top_resources_count', 'quote_shape_wrapped_result_count',
            'quote_shape_wrapped_result_upper_count', 'quote_shape_wrapped_data_count',
            'quote_shape_wrapped_body_count', 'quote_shape_tool_content_count',
            'quote_shape_original_amount_count', 'quote_shape_trade_amount_count',
            'confirmation_quote_succeeded_count', 'confirmation_quote_failed_count',
            'confirmation_quote_unavailable_count', 'confirmation_quote_not_run_count',
            "repl_supplemental_reselections", "repl_candidate_selected_count",
            "canary_aliyun_call_count", "canary_allowed_call_count", "canary_wrong_action_count",
            "canary_wrong_params_count",
            "cleanup_missing_name_count", "cleanup_unexpected_name_count", "cleanup_unexpected_name_same_case_count",
            "confirmation_event_count", "unstructured_confirmation_count", "image_confirmation_count",
            "ros_deploy_event_count", "public_tool_event_count",
            "public_journal_aliyun_count", "persisted_aliyun_public_tool_event_count",
            "repl_confirmation_count", "candidate_option_count",
            "repl_selection_ready_count", "repl_selection_submitted_count", "repl_step_started_count",
            "repl_step1_stall_restarts", "repl_step2_stall_restarts", "repl_selection_image_retries",
            "repl_normal_resume_reselections",
            "repl_native_parameter_asks",
            "repl_tool_checkpoint_parameter_asks",
            "repl_question_ack_option_count",
            "repl_step1_clarification_asks",
            "repl_step1_attempt_count", "repl_step1_tool_use_count",
            "repl_step2_attempt_count", "repl_step2_tool_use_count",
            "text_exit_code", "text_output_length",
            "smoke_sync_output_length", "smoke_sync_task_count", "smoke_sync_trailing_agent_message_count",
            "smoke_sync_permission_response_count",
            "coupon_visible_answer_followup_count",
            "cleanup_turn_event_count", "cleanup_turn_cleanup_event_count", "cleanup_target_count",
            "cleanup_ledger_pending_count", "cleanup_delete_tool_use_count", "cleanup_get_tool_use_count",
            "cleanup_failure_event_count", "cleanup_delete_http_status", "cleanup_get_http_status",
            "normal_handoff_wait_poll_count",
            "repl_initial_preview_call_count", "repl_adjustment_native_owned_stack_count",
            "repl_adjustment_native_vswitch_count",
            "repl_adjustment_native_matching_vswitch_count",
            "final_target_native_resource_count", "final_target_native_security_group_count",
            "final_target_native_vswitch_count",
            "cleanup_dependency_owned_stacks", "cleanup_dependency_old_vpc_count",
            "cleanup_dependency_new_security_group_count", "cleanup_dependency_new_group_depends_on_old_vpc_count",
            "legacy_native_pipeline_event_count", "legacy_other_pipeline_event_count", "legacy_native_step_count",
            "legacy_unexpected_step_count", "legacy_new_pipeline_text_mention_count",
            "quote_without_billing_period_count",
        ):
            count = raw_diagnostics.get(key)
            if isinstance(count, int) and not isinstance(count, bool) and 0 <= count <= 10000:
                diagnostics[key] = count
        detail = raw_diagnostics.get('question_driver_missing_detail')
        detail_state = raw_diagnostics.get('question_driver_missing_detail_state')
        if isinstance(detail_state, str) and detail_state in {'absent', 'null', 'valid', 'invalid'}:
            diagnostics['question_driver_missing_detail_state'] = detail_state
        startup_return_code = raw_diagnostics.get('server_startup_return_code')
        if (isinstance(startup_return_code, int) and not isinstance(startup_return_code, bool)
                and -128 <= startup_return_code <= 255):
            diagnostics['server_startup_return_code'] = startup_return_code
        if isinstance(detail, str) and detail in {
            'cidr_prefix', 'subnet_cidr', 'resource_name', 'resource_id', 'business_preference', 'unknown',
        }:
            diagnostics['question_driver_missing_detail'] = detail
        missing_fields = raw_diagnostics.get('question_driver_missing_fields')
        if isinstance(missing_fields, list):
            diagnostics['question_driver_missing_fields'] = sorted({
                value for value in missing_fields if isinstance(value, str) and value in {
                    'cloud_vendor', 'region', 'purpose', 'workload', 'scale', 'budget',
                    'resource_scope', 'constraints', 'vpc_id', 'zone_id',
                    'cidr', 'cidr_prefix', 'stack_name', 'other',
                }
            })[:10]
        for key, allowed in {
            'question_driver_question_resource_kinds': {
                'oss', 'domain', 'ecs', 'alb', 'vpc', 'vswitch', 'security_group',
            },
            'final_target_selected_plan_fields': {
                'action', 'candidate', 'candidates', 'conclusions', 'cost', 'core_requirements',
                'deployment_parameters', 'effective_deployment_parameters', 'file_path',
                'missing_deployment_parameters', 'name', 'output_path', 'outputs', 'parameters',
                'preview_validation', 'product', 'products', 'region', 'region_id', 'regionId',
                'resource_id', 'resource_intents', 'resource_type', 'resourceId', 'resourceType',
                'resource_types', 'resources', 'resources_created', 'role', 'selected_candidate',
                'selected_candidate_result', 'stack_id', 'stackId', 'status', 'template',
                'template_path', 'template_url', 'type',
            },
            'final_target_candidate_result_fields': {
                'cost', 'deployment_parameters', 'effective_deployment_parameters', 'failed',
                'missing_deployment_parameters', 'outputs', 'parameters', 'preview_validation',
                'resource_types', 'resources', 'resources_created', 'stackId', 'stack_id', 'status', 'template',
            },
            'question_driver_unspecified_preferences': {'region', 'purpose', 'workload', 'scale', 'budget',
                                                        'cidr', 'cidr_prefix', 'other'},
            'question_driver_deferred_fields': {'vpc_id', 'zone_id'},
            'question_driver_unresolved_fields': {'other'},
            'credential_audit_origins': {'tool_input', 'tool_output', 'text', 'other'},
            'credential_audit_fields': {
                'error', 'message', 'detail', 'data', 'result', 'context', 'meta', 'conclusions',
                'tool_results', 'tool_result_records', 'input', 'output', 'stdout', 'stderr',
                'content', 'parts', 'text', 'history', 'parameter_values', 'resolved_params',
                'snapshot', 'events', 'display', 'pendingInput', 'normalHandoff', 'artifacts',
                'state', 'fields', 'value', 'inputs', 'execution', 'parameters', 'metadata',
                'toolInput', 'toolResult', 'config',
            },
            'server_startup_error_types': {
                'ModuleNotFoundError', 'ImportError', 'PermissionError', 'FileNotFoundError',
                'ValueError', 'RuntimeError', 'OSError', 'ClientException', 'MemoryError',
            },
            'terminal_error_origins': {'assistant_text', 'user_text', 'rpc_error', 'explicit_error', 'other'},
            'question_driver_question_subjects': {
                'cloud_vendor', 'region', 'purpose', 'scale', 'budget', 'architecture',
                'vpc_id', 'zone_id', 'cidr', 'cidr_prefix', 'stack_name', 'secret_parameter',
            },
            'question_driver_available_fact_keys': {
                'goal', 'cloud_vendor', 'region', 'purpose', 'workload', 'scale', 'budget',
                'resource_scope', 'constraints',
                'vpc_id', 'zone_id', 'cidr', 'cidr_prefix', 'stack_name',
            },
            'question_driver_selected_fact_keys': {
                'goal', 'cloud_vendor', 'region', 'purpose', 'workload', 'scale', 'budget',
                'resource_scope', 'constraints',
                'vpc_id', 'zone_id', 'cidr', 'cidr_prefix', 'stack_name',
            },
        }.items():
            values = raw_diagnostics.get(key)
            if isinstance(values, list):
                diagnostics[key] = sorted({v for v in values if isinstance(v, str) and v in allowed})
        for key in (
            'final_target_handoff_present', 'final_target_context_present',
            'final_target_selected_plan_present', 'final_target_template_body_present',
            'final_target_template_resources_inspected',
            'final_target_template_security_group', 'final_target_template_vswitch',
            'question_driver_name_subject_present', 'question_driver_existing_resource_requested',
            'question_driver_new_resource_requested',
            'repl_completion_reconfirmation_pending',
            "question_driver_budget_exhausted", "repl_unexpected_candidate_before_step2",
            "2c4g_parameters_present", "2c4g_checks_present", "2c4g_input_verified", "2c4g_query_seen",
            "2c4g_independent_sdk_verified", "2c4g_sdk_actual_types_correct",
            "golden_read_path_seen", "golden_read_alias_seen", "golden_tagged_write_seen",
            "golden_tagged_completion_seen", "golden_bash_path_seen",
            "golden_candidate_name_seen", "golden_generated_body_seen", "golden_generated_template_parsed",
            "golden_generated_metadata_tag_seen", "golden_generated_resource_types_match",
            "golden_generated_bootstrap_matches", "golden_generated_outputs_match",
            "golden_generated_bootstrap_type_matches", "golden_generated_bootstrap_dependencies_match",
            "golden_generated_bootstrap_properties_match", "golden_generated_bootstrap_script_matches",
            "golden_generated_bootstrap_bindings_match",
            "normal_handoff_wait_completed",
            "rollback_fault_boundary_enforced", "post_rollback_fault_point_observed",
            "final_target_security_group", "final_target_vswitch",
            "question_driver_option_selected", "question_driver_free_text_allowed",
            "question_driver_required_word_present",
            "question_driver_control_option_blocked",
            "question_driver_fixture_cidr_synced",
            "required_parameter_vpc_confirmed", "required_parameter_zone_confirmed",
            "selector_vpc_present", "selector_vpc_matches_selected", "selector_vpc_has_resource_id_shape",
            "selector_vpc_legacy_alias_present", "selector_vpc_legacy_alias_matches_selected",
            "selector_selected_tool_result_public_seen", "selector_selected_tool_result_public_matches",
            "selector_selected_tool_result_native_seen", "selector_selected_tool_result_native_matches",
            "selector_selected_tool_result_native_is_error", "selector_selected_tool_result_scan_complete",
            "selector_second_metadata_has_other_vpc_key",
            "selector_second_native_input_seen", "selector_second_native_vpc_present",
            "selector_second_native_vpc_matches_selected",
            "selector_next_turn_public_text_present", "selector_next_turn_public_token_present",
            "selector_next_turn_public_token_with_whitespace", "selector_next_turn_native_prompt_present",
            "selector_next_turn_native_reply_present", "selector_next_turn_native_token_present",
            "selector_next_turn_native_tool_call", "selector_next_turn_scan_complete",
            "selector_next_turn_native_select_tool", "selector_next_turn_native_memory_tool",
            "selector_next_turn_native_file_tool", "selector_next_turn_public_selection_wait",
            "selector_next_turn_public_permission_wait",
            "selector_next_turn_wire_request_observed", "selector_next_turn_wire_last_user_has_marker",
            "selector_next_turn_wire_last_message_has_marker", "selector_next_turn_wire_step_prompt_present",
            "selector_next_turn_wire_forced_tool",
            "selector_next_turn_wire_selector_tools_available", "selector_next_turn_wire_adjacent_user_messages",
            "selector_next_turn_wire_original_request_in_handoff",
            "selector_next_turn_wire_original_request_standalone",
            "final_target_step_security_group", "final_target_step_vswitch",
            "final_target_intent_security_group", "final_target_intent_vswitch",
            "final_target_architecture_security_group", "final_target_architecture_vswitch",
            "final_target_handoff_security_group", "final_target_handoff_vswitch",
            "repl_solution_summary_changed", "repl_effective_parameters_changed",
            "telemetry_local_capture_enabled",
            "rollback_current_intent_present", "rollback_current_intent_stale",
            "rollback_current_intent_security_group_create", "rollback_current_intent_vswitch_create",
            "rollback_current_intent_revision_changed", "rollback_current_intent_new_planning_attempt",
            "repl_adjustment_target_already_present", "repl_adjustment_native_cidr_verified",
            "repl_adjustment_preview_cidr_inspected", "repl_adjustment_preview_matches_requested_cidr",
            "repl_adjustment_native_probe_failed",
            "final_target_native_resources_inspected",
            "smoke_sync_permission_hint", "smoke_sync_status_text_matches_stdout", "smoke_sync_history_vpc_marker",
            "smoke_sync_pending_read_only",
            "smoke_sync_permission_metadata_present", "smoke_sync_permission_schema_supported",
            "smoke_sync_permission_task_matches", "smoke_sync_permission_context_matches",
            "smoke_sync_permission_identity_complete", "smoke_sync_permission_workspace_allowed",
            "smoke_sync_same_permission_pending",
            "repl_first_rollback_input_intact",
            "repl_pending_question_answered",
            "repl_question_ack_free_text_allowed",
            "persisted_aliyun_tool_publicly_seen", "persisted_aliyun_publicly_attributed",
            "text_has_vpc_marker",
            "cleanup_prompt_active", "cleanup_first_ros_not_found",
            "server_startup_process_alive", "server_startup_port_in_use",
            "cleanup_delete_target_matches", "cleanup_get_target_matches",
            "cleanup_dependency_fixture_is_old_vpc", "cleanup_dependency_probe_unavailable",
        ):
            if isinstance(raw_diagnostics.get(key), bool):
                diagnostics[key] = raw_diagnostics[key]
        pending_kinds = raw_diagnostics.get("a2a_pending_kinds")
        for key, allowed in {
            'smoke_sync_pending_kind': {
                'permission', 'ask_user_question', 'candidate_selection', 'deployment_confirmation',
            },
            'smoke_sync_pending_tool': {
                'read_file', 'write_file', 'edit_file', 'bash', 'ask_user_question', 'aliyun_api',
                'ros_validate_template', 'ros_preview_template', 'ros_estimate_template_cost', 'ros_deploy',
            },
            'smoke_sync_permission_target_shape': {'missing', 'multiple', 'opaque', 'absolute', 'relative'},
            'smoke_sync_permission_effect': {
                'read', 'file_change', 'cloud_change', 'local_execution', 'unknown', 'other',
            },
            'smoke_sync_task_probe_category': {'verified', 'query_failed', 'task_ambiguous'},
            'smoke_sync_exit_reason': {
                'completed', 'timeout', 'client_error', 'task_ambiguous', 'invalid_task',
                'unsupported_input', 'unauthorized_permission', 'task_ended', 'task_query_failed',
                'final_output_unavailable',
            },
            'smoke_sync_permission_confirmation': {'not_sent', 'unconfirmed', 'acknowledged', 'task_advanced'},
            'smoke_sync_task_state': {
                'submitted', 'working', 'input-required', 'completed', 'failed', 'canceled',
                'rejected', 'auth-required', 'unknown',
            },
            'final_target_native_probe_category': {
                'receipt_unavailable', 'region_unavailable', 'stack_not_complete',
                'invalid_response', 'succeeded', 'query_failed',
            },
            'repl_initial_cidr_probe_stage': {
                'no_call', 'no_success', 'no_native_cidr', 'native_cidr', 'template_url_missing', 'path_outside',
                'template_read', 'template_parse', 'template_schema', 'no_vswitch', 'cidr_unresolved', 'template_cidr',
            },
            'repl_adjustment_native_probe_error_stage': {
                'credentials', 'ownership', 'get_stack', 'list_stack_resources', 'describe_vswitch', 'parse_cidr',
            },
            'repl_adjustment_native_probe_error_type': {
                'RuntimeError', 'TimeoutError', 'ValueError', 'PermissionError', 'SDKError',
            },
            'repl_adjustment_native_probe_error_code': {
                'Forbidden', 'Forbidden.RAM', 'SecurityTokenExpired', 'InvalidAccessKeyId.NotFound', 'Throttling',
                'Throttling.User', 'EntityNotExist.Stack', 'NotFound.Stack', 'StackNotFound',
                'InvalidParameter', 'unknown',
            },
            'credential_audit_source': {'cloud', 'llm'},
            'cleanup_dependency_unavailable_stage': {
                'ownership', 'get_stack', 'list_stack_resources', 'describe_security_group',
            },
            'credential_audit_credential_kind': {
                'access_key_id', 'access_key_secret', 'security_token', 'api_key', 'other',
            },
            'credential_audit_location': {'logs', 'artifacts', 'workspace', 'templates', 'other'},
            'credential_audit_suffix': {'json', 'jsonl', 'log', 'txt', 'yaml', 'yml', 'md', 'other'},
        }.items():
            value = raw_diagnostics.get(key)
            if isinstance(value, str) and value in allowed:
                diagnostics[key] = value
        for key in ('credential_audit_file_hash', 'repl_requested_adjusted_cidr_hash'):
            digest = raw_diagnostics.get(key)
            if isinstance(digest, str) and re.fullmatch('[0-9a-f]{64}', digest):
                diagnostics[key] = digest
        for key in ('repl_initial_preview_cidr_hashes', 'repl_adjustment_native_actual_cidr_hashes'):
            hashes = raw_diagnostics.get(key)
            if isinstance(hashes, list):
                diagnostics[key] = sorted({
                    value for value in hashes[:20]
                    if isinstance(value, str) and re.fullmatch('[0-9a-f]{64}', value)
                })
        failed_checkpoint = raw_diagnostics.get('fault_failed_checkpoint')
        if isinstance(failed_checkpoint, str) and failed_checkpoint in {
            'snapshot', 'candidate-selected', 'template-written-validated', 'quote-saved',
            'confirmation-saved', 'create-stack-returned',
        }:
            diagnostics['fault_failed_checkpoint'] = failed_checkpoint
        allowed_pending = {
            "none", "ask_user_question", "candidate_select", "candidate_selection", "deployment_confirmation",
        }
        pending_kind = raw_diagnostics.get("repl_pending_input_kind")
        if isinstance(pending_kind, str) and pending_kind in allowed_pending:
            diagnostics["repl_pending_input_kind"] = pending_kind
        if isinstance(pending_kinds, list):
            diagnostics["a2a_pending_kinds"] = [
                kind for kind in pending_kinds if isinstance(kind, str) and kind in allowed_pending
            ][:24]
        public_tool_names = raw_diagnostics.get("public_tool_names")
        allowed_tool_names = {
            "aliyun_api", "ros_deploy", "ros_stack", "write", "write_file", "edit", "edit_file", "bash",
        }
        if isinstance(public_tool_names, list):
            diagnostics["public_tool_names"] = [
                name for name in public_tool_names if isinstance(name, str) and name in allowed_tool_names
            ][:16]
        persisted_tool_names = raw_diagnostics.get("persisted_aliyun_public_tool_names")
        allowed_attributed_names = allowed_tool_names | {
            "ros_preview_template", "ros_estimate_template_cost", "ros_get_template_parameter_constraints",
            "ros_validate_template", "complete_step", "ask_user_question", "read_file", "show_candidate_detail",
            "select_cloud_resource", "resolve_cloud_resource_selector", "none",
        }
        if isinstance(persisted_tool_names, list):
            diagnostics["persisted_aliyun_public_tool_names"] = [
                name for name in persisted_tool_names
                if isinstance(name, str) and name in allowed_attributed_names
            ][:16]
        tool_name_categories = raw_diagnostics.get("persisted_aliyun_public_tool_name_categories")
        allowed_name_categories = {
            "missing", "non_string", "aliyun_api_alias", "other_tool_name", "other_string",
        }
        if isinstance(tool_name_categories, list):
            diagnostics["persisted_aliyun_public_tool_name_categories"] = [
                category for category in tool_name_categories
                if isinstance(category, str) and category in allowed_name_categories
            ][:8]
        allowed_step_tools = allowed_tool_names | {
            "ros_preview_template", "ros_estimate_template_cost", "ros_get_template_parameter_constraints",
            "ros_validate_template", "complete_step", "ask_user_question", "read_file",
            "show_architecture_plan", "show_candidate_detail",
        }
        for step_index in (1, 2):
            key = f"repl_step{step_index}_tool_use_names"
            step_tool_names = raw_diagnostics.get(key)
            if isinstance(step_tool_names, list):
                diagnostics[key] = [
                    name for name in step_tool_names if isinstance(name, str) and name in allowed_step_tools
                ][:16]
        repl_step_ids = raw_diagnostics.get("repl_step_started_ids")
        allowed_repl_steps = {
            "solution_planning_and_selection", "materialize_selected_candidate", "deploying",
        }
        pending_step = raw_diagnostics.get("repl_pending_step_id")
        if isinstance(pending_step, str) and pending_step in allowed_repl_steps:
            diagnostics["repl_pending_step_id"] = pending_step
        if isinstance(repl_step_ids, list):
            diagnostics["repl_step_started_ids"] = [
                step for step in repl_step_ids if isinstance(step, str) and step in allowed_repl_steps
            ][:16]
        image_keys = raw_diagnostics.get("repl_image_keys")
        allowed_images = {
            "initial", "selection", "ask-first-answer", "ask-second-answer", "confirmation-adjust",
            "rollback-interrupt", "rollback-ask-answer", "normal-followup",
            *(f"{phase}-parameter-{index}" for phase in ("initial", "adjustment", "rollback") for index in (2, 3, 4)),
        }
        if isinstance(image_keys, list):
            diagnostics["repl_image_keys"] = [
                key for key in image_keys if isinstance(key, str) and key in allowed_images
            ][:16]
        failed_wait_phase = raw_diagnostics.get("repl_failed_wait_phase")
        if failed_wait_phase in {
            "initial_image_input", "adjustment_image_input", "rollback_image_input",
            "pipeline_handoff", "normal_followup", "other",
        }:
            diagnostics["repl_failed_wait_phase"] = failed_wait_phase
        allowed_cleanup_states = {"pending", "started", "in_progress", "completed", "failed", "unknown"}
        allowed_ros_states = {
            "CREATE_COMPLETE", "DELETE_STARTED", "DELETE_IN_PROGRESS", "DELETE_COMPLETE", "DELETE_FAILED", "unknown",
        }
        for key in ("cleanup_first_ledger_status", "cleanup_first_snapshot_status"):
            value = raw_diagnostics.get(key)
            if isinstance(value, str) and value in allowed_cleanup_states:
                diagnostics[key] = value
        ros_status = raw_diagnostics.get("cleanup_first_ros_status")
        if isinstance(ros_status, str) and ros_status in allowed_ros_states:
            diagnostics["cleanup_first_ros_status"] = ros_status
        allowed_task_states = {
            "TASK_STATE_INPUT_REQUIRED", "TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED", "unknown",
        }
        terminal_state = raw_diagnostics.get("cleanup_turn_terminal_state")
        if isinstance(terminal_state, str) and terminal_state in allowed_task_states:
            diagnostics["cleanup_turn_terminal_state"] = terminal_state
        for key in ("cleanup_delete_error_code", "cleanup_get_error_code"):
            value = raw_diagnostics.get(key)
            if isinstance(value, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,79}", value):
                diagnostics[key] = value
        for key in ("cleanup_delete_tool_kind", "cleanup_get_tool_kind"):
            value = raw_diagnostics.get(key)
            if isinstance(value, str) and value in {"aliyun_api", "ros_stack", "unknown"}:
                diagnostics[key] = value
        allowed_error_kinds = {
            "permission", "credential", "not_found", "resource_busy", "rate_limited",
            "invalid_input", "timeout", "network", "unknown",
        }
        for key in ("cleanup_delete_error_kind", "cleanup_get_error_kind"):
            value = raw_diagnostics.get(key)
            if isinstance(value, str) and value in allowed_error_kinds:
                diagnostics[key] = value
        if diagnostics:
            public["diagnostics"] = diagnostics
    if isinstance(raw_progress, dict):
        public["progress"] = {
            key: value for key, value in raw_progress.items()
            if key in allowed_progress
            and isinstance(value, int)
            and not isinstance(value, bool)
            and 0 <= value <= 10000
        }
    cleanup_diagnostic = summary.get("cleanup_diagnostic")
    if isinstance(cleanup_diagnostic, dict):
        safe_cleanup_diagnostic: dict[str, Any] = {}
        error_type = cleanup_diagnostic.get("error_type")
        if isinstance(error_type, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,59}", error_type):
            safe_cleanup_diagnostic["error_type"] = error_type
        stage = cleanup_diagnostic.get("stage")
        if stage in {"credential_lookup", "client_create", "list_stacks", "other"}:
            safe_cleanup_diagnostic["stage"] = stage
        sdk_code = cleanup_diagnostic.get("sdk_code")
        if isinstance(sdk_code, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_.-]{0,79}", sdk_code):
            safe_cleanup_diagnostic["sdk_code"] = sdk_code
        for count_key in ("failure_count", "remaining_count"):
            count = cleanup_diagnostic.get(count_key)
            if isinstance(count, int) and not isinstance(count, bool) and 0 <= count <= 100:
                safe_cleanup_diagnostic[count_key] = count
        if safe_cleanup_diagnostic:
            public["cleanup_diagnostic"] = safe_cleanup_diagnostic
    error_type = summary.get("error_type")
    error_site = summary.get("error_site")
    if isinstance(error_type, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,59}", error_type):
        public["error_type"] = error_type
    safe_error_site = r"(?:scripts|src)/(?:[A-Za-z0-9_-]+/)*[A-Za-z0-9_-]+\.py:[1-9][0-9]{0,5}"
    if isinstance(error_site, str) and re.fullmatch(safe_error_site, error_site):
        public["error_site"] = error_site
    if summary.get("failure_stage") in {
        "pre_rollback_candidate", "rollback_completion", "post_rollback_confirmation",
        "post_rollback_step", "restart", "resume", "verify",
        "initial_selection", "first_stack_create", "rollback_cleanup", "second_stack_create",
        "cleanup_recovery", "cleanup_normal_turn", "cleanup_verify",
    }:
        public["failure_stage"] = summary["failure_stage"]
    states = summary.get("a2a_states")
    allowed_states = {
        "TASK_STATE_SUBMITTED", "TASK_STATE_WORKING", "TASK_STATE_INPUT_REQUIRED",
        "TASK_STATE_COMPLETED", "TASK_STATE_FAILED", "TASK_STATE_CANCELED",
        "TASK_STATE_REJECTED", "TASK_STATE_AUTH_REQUIRED", "TASK_STATE_UNKNOWN",
    }
    if isinstance(states, list):
        public["a2a_states"] = [state for state in states if isinstance(state, str) and state in allowed_states][:12]
    if summary.get("a2a_phase") in {"answer", "next-turn"}:
        public["a2a_phase"] = summary["a2a_phase"]
    event_count = summary.get("a2a_event_count")
    if isinstance(event_count, int) and not isinstance(event_count, bool) and 0 <= event_count <= 100000:
        public["a2a_event_count"] = event_count
    if isinstance(summary.get("a2a_text_present"), bool):
        public["a2a_text_present"] = summary["a2a_text_present"]
    raw_line_count = summary.get("a2a_raw_line_count")
    if isinstance(raw_line_count, int) and not isinstance(raw_line_count, bool) and 0 <= raw_line_count <= 100000:
        public["a2a_raw_line_count"] = raw_line_count
    if summary.get("a2a_response_content_type") in {"text/event-stream", "application/json", "text/plain"}:
        public["a2a_response_content_type"] = summary["a2a_response_content_type"]
    jsonrpc_error_code = summary.get("jsonrpc_error_code")
    if (
        isinstance(jsonrpc_error_code, int)
        and not isinstance(jsonrpc_error_code, bool)
        and -1000000 <= jsonrpc_error_code <= 1000000
    ):
        public["jsonrpc_error_code"] = jsonrpc_error_code
    terminal_markers = summary.get("terminal_markers")
    allowed_terminal_markers = {
        "resource_selection_resume_invalid", "active session", "execution", "permission",
        "credential", "timeout", "model", "context", "task", "selector",
        "task is already working", "not found", "terminal state", "rate limit", "unsupported", "duplicate",
        "persisted_owner_conflict", "unfinished_recovery",
    }
    if isinstance(terminal_markers, list):
        public["terminal_markers"] = [
            marker for marker in terminal_markers
            if isinstance(marker, str) and marker in allowed_terminal_markers
        ][:16]
    if isinstance(summary.get("terminal_message_present"), bool):
        public["terminal_message_present"] = summary["terminal_message_present"]
    control_state = summary.get("control_state")
    if isinstance(control_state, dict):
        safe_control_state = {
            key: value for key, value in control_state.items()
            if key in {"present", "task_matches", "stream_task_matches", "release_ready",
                       "input_handoff_ready", "stream_available"}
            and (isinstance(value, bool) or value is None)
        }
        categories = control_state.get("external_operation_categories")
        if isinstance(categories, dict):
            safe_control_state["external_operation_categories"] = {k: v for k, v in categories.items()
                if k in {"outcome:accepted", "outcome:unknown", "identity_present", "action:CreateStack",
                         "action:DeleteStack", "action:UpdateStack", "action:ContinueCreateStack"}
                and isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 100}
        if control_state.get("phase") in {"running", "paused", "terminating", "terminated"}:
            safe_control_state["phase"] = control_state["phase"]
        if control_state.get("execution_status") in {
            "working", "input-required", "completed", "failed", "canceled",
        }:
            safe_control_state["execution_status"] = control_state["execution_status"]
        blocker_count = control_state.get("blocker_count")
        if isinstance(blocker_count, int) and not isinstance(blocker_count, bool) and 0 <= blocker_count <= 100:
            safe_control_state["blocker_count"] = blocker_count
        for key in ("active_subprocess_tools", "external_operation_count"):
            count = control_state.get(key)
            if isinstance(count, int) and not isinstance(count, bool) and 0 <= count <= 100:
                safe_control_state[key] = count
        for key in ("subprocess_tracking", "revision_settled"):
            if isinstance(control_state.get(key), bool):
                safe_control_state[key] = control_state[key]
        if control_state.get("backup_status") in {
            "not_requested", "disabled", "shared_committed", "staged_committed", "failed"
        }:
            safe_control_state["backup_status"] = control_state["backup_status"]
        public["control_state"] = safe_control_state
        categories = control_state.get("blocker_categories")
        if isinstance(categories, dict):
            safe_control_state["blocker_categories"] = {
                k: v for k, v in categories.items() if k in {
                    "execution", "agent_loop", "background_agent", "permission_cleanup", "tool", "tool_batch", "llm",
                } and type(v) is int and 0 < v <= 10000
            }
    raw_diagnostics = summary.get("diagnostics")
    if isinstance(raw_diagnostics, dict):
        pre_control = raw_diagnostics.get("pre_teardown_control_state")
        if isinstance(pre_control, dict):
            public.setdefault("diagnostics", {})["pre_teardown_control_state"] = (
                _public_live_summary({"control_state": pre_control})["control_state"])
        code = raw_diagnostics.get("http_status_code")
        if type(code) is int and 100 <= code <= 599:
            public.setdefault("diagnostics", {})["http_status_code"] = code
    checkpoints = raw_diagnostics.get("image_normal_handoff_checkpoints") if isinstance(raw_diagnostics, dict) else None
    if isinstance(checkpoints, dict):
        # Project only these fields: nested or caller-controlled checkpoints cannot recurse.
        public.setdefault("diagnostics", {})["image_normal_handoff_checkpoints"] = {
            stage: {k: v for k, v in _public_live_summary({k: checkpoint.get(k) for k in (
                "control_state", "a2a_states", "terminal_markers",
            )}).items() if k in {"control_state", "a2a_states", "terminal_markers"}}
            for stage, checkpoint in checkpoints.items()
            if stage in {"after_pipeline", "after_normal_followup", "after_restart", "after_recovery"}
            and isinstance(checkpoint, dict)
        }
    raw_error = summary.get("error")
    if isinstance(raw_error, str) and "A2A task entered unexpected terminal state TASK_STATE_FAILED" in raw_error:
        terminal_message = raw_error.rsplit("TASK_STATE_FAILED", 1)[-1]
        terminal_text = terminal_message.lower()
        normalized_latin = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", terminal_message).replace("_", " ").lower()
        safe_terms = [
            term for term in SAFE_TERMINAL_TERMS
            if term.isascii() and re.search(r"\b{}\b".format(term), normalized_latin)
        ]
        safe_terms.extend(term for term in SAFE_TERMINAL_TERMS if not term.isascii() and term in terminal_text)
        if safe_terms:
            public["terminal_terms"] = safe_terms[:12]
        for code in TERMINAL_FIXED_CODES:
            if code in terminal_text:
                public["terminal_code"] = code
                break
        public["terminal_message_present"] = bool(terminal_text.strip(" :"))
        public["terminal_category"] = next(
            (category for category, pattern in TERMINAL_CATEGORIES if re.search(pattern, terminal_text)), "other"
        )
        known_exceptions = (
            "AssertionError", "AttributeError", "ConnectionError", "FileNotFoundError", "KeyError",
            "PermissionError", "RuntimeError", "TimeoutError", "TypeError", "ValueError",
        )
        for exception in known_exceptions:
            if re.search(r"\b{}:".format(exception), terminal_text, re.IGNORECASE):
                public["terminal_exception"] = exception
                break
    if watchdog is not None:
        public["watchdog"] = watchdog
    return public


def _local_failure_facts(root: Path) -> dict[str, Any]:
    """Extract fixed exception types and repo source locations; keep raw logs on the worker."""
    types = {
        "AssertionError", "AttributeError", "ConnectionError", "FileNotFoundError", "KeyError",
        "PermissionError", "RuntimeError", "TimeoutError", "TypeError", "ValueError", "ValidationError",
        "JSONDecodeError", "ToolCallProtocolError", "PipelineStatePersistenceError", "RateLimitError",
        "BadRequestError", "APIConnectionError", "APITimeoutError", "InternalServerError",
    }
    observed_types: list[str] = []
    observed_sites: list[str] = []
    categories: list[str] = []
    paths = sorted({
        *root.glob("server-*.log"), *root.glob("server-*.stderr*"), *root.glob("logs/*.log"),
        *root.glob("config/logs/*.log"),
    })
    for path in paths[:20]:
        try:
            with path.open("rb") as stream:
                stream.seek(max(0, path.stat().st_size - 131072))
                text = stream.read(131072).decode("utf-8", errors="replace")
        except OSError:
            continue
        # Only lines with an explicit exception class can contribute a clue.
        error_lines = [line for line in text.splitlines() if any(
            re.search(r"\b" + name + r":", line) for name in types
        )]
        if not error_lines:
            continue
        for line in error_lines[-6:]:
            for name in types:
                if re.search(r"\b" + name + r":", line) and name not in observed_types:
                    observed_types.append(name)
            for category, pattern in TERMINAL_CATEGORIES:
                if re.search(pattern, line) and category not in categories:
                    categories.append(category)
        # File locations must have the known repository src layout, never arbitrary absolute paths.
        for relative, line_number in re.findall(
            r'[/\\](src[/\\]iac_code[/\\][A-Za-z0-9_/\\]+\.py)["\']?,?\s*(?:line|:)\s*(\d+)', text
        )[-6:]:
            site = relative.replace("\\", "/") + ":" + line_number
            if site not in observed_sites:
                observed_sites.append(site)
    return {k: v for k, v in {
        "local_error_types": observed_types[-4:], "local_error_sites": observed_sites[-4:],
        "local_error_categories": categories[-4:],
    }.items() if v}


def _live_a2a_terminal_evidence(script_dir: Path) -> dict[str, Any]:
    """Read local A2A events and return fixed-schema failure clues, never event text."""
    from scripts.a2a.debugger import _extract_pipeline_envelopes

    evidence: dict[str, Any] = {}
    safe_event_types = {
        "step_started", "step_completed", "step_failed", "input_required", "input_received",
        "rollback_started", "rollback_completed", "cleanup_started", "cleanup_completed",
        "pipeline_completed", "pipeline_failed", "pipeline_user_aborted",
    }
    recent_events: list[str] = []

    def record_failure(envelope: dict[str, Any]) -> None:
        event_type = envelope.get("eventType")
        if isinstance(event_type, str) and event_type in safe_event_types:
            recent_events.append(event_type)
            del recent_events[:-12]
        if event_type not in {"pipeline_failed", "step_failed"}:
            return
        prefix = "terminal" if event_type == "pipeline_failed" else "step_failure"
        evidence[event_type + "_event"] = "observed"
        if event_type == "step_failed":
            step = envelope.get("step")
            step_id = step.get("id") if isinstance(step, dict) else envelope.get("step_id")
            if step_id in {
                "solution_planning_and_selection", "materialize_selected_candidate", "deploying",
                "intent_parsing", "architecture_generation", "confirm_and_select", "deployment_preparation",
            }:
                evidence["step_failure_step"] = step_id
        data = envelope.get("data")
        if not isinstance(data, dict):
            return
        details = data.get("errorDetails")
        inner_type = details.get("type") if isinstance(details, dict) else None
        if isinstance(inner_type, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,59}", inner_type):
            evidence[prefix + "_inner_type"] = inner_type
        error_summary = data.get("errorSummary")
        if isinstance(error_summary, str):
            lower_summary = error_summary.lower()
            evidence[prefix + "_category"] = next(
                (category for category, pattern in TERMINAL_CATEGORIES if re.search(pattern, lower_summary)),
                "other",
            )
            normalized = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", error_summary).replace("_", " ").lower()
            terms = [
                term for term in SAFE_TERMINAL_TERMS
                if (re.search(r"\b{}\b".format(term), normalized) if term.isascii() else term in normalized)
            ]
            if terms:
                evidence[prefix + "_terms"] = terms[:12]
            code = next((code for code in TERMINAL_FIXED_CODES if code in lower_summary), None)
            if code is not None:
                evidence[prefix + "_code"] = code

    for event_path in (*script_dir.glob("*.events.jsonl"), *script_dir.rglob("a2a-events.jsonl")):
        with event_path.open(encoding="utf-8", errors="replace") as events:
            for line in events:
                if not any(event_type in line for event_type in safe_event_types):
                    continue
                try:
                    payload = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event_path.name == "a2a-events.jsonl":
                    records = payload.get("events") if isinstance(payload, dict) else None
                    for envelope in records if isinstance(records, list) else [payload]:
                        if isinstance(envelope, dict):
                            record_failure(envelope)
                else:
                    for envelope in _extract_pipeline_envelopes(payload):
                        record_failure(envelope)
    if recent_events:
        evidence["pipeline_events"] = recent_events
    if evidence.get("step_failed_event") == "observed" or evidence.get("pipeline_failed_event") == "observed":
        evidence.update(_local_failure_facts(script_dir))
    return evidence


def _tail(path: Path, limit: int = 4000) -> str:
    if not path.is_file():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")[-limit:]


def _failure_details(summary: dict[str, Any] | None) -> tuple[list[str], list[str]]:
    if summary is None:
        return [], []
    records = [summary]
    scenarios = summary.get("scenarios")
    if isinstance(scenarios, list):
        records.extend(item for item in scenarios if isinstance(item, dict))
    failed_checks: list[str] = []
    notes: list[str] = []
    for record in records:
        checks = record.get("checks")
        if isinstance(checks, dict):
            failed_checks.extend(str(key) for key, value in checks.items() if value is False)
        record_notes = record.get("notes")
        if isinstance(record_notes, list):
            notes.extend(str(note) for note in record_notes)
    return failed_checks, notes


def _prepare_model_settings(path: Path, assignment: ModelAssignment) -> None:
    settings = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(settings, dict) or settings.get("activeProvider") != "dashscope":
        raise ValueError("model pools require DashScope settings; use --no-model-pool for custom providers")
    effort = None if assignment.thinking_budget else assignment.effort
    settings["effort"] = effort
    providers = settings.setdefault("providers", {})
    provider = providers.setdefault("dashscope", {})
    provider.update({
        "model": assignment.model, "effort": effort,
        "thinkingEnabled": True, "modelFallbackEnabled": False,
    })
    # Model-specific saved policies override provider defaults. Override only in
    # this case's copy, including potential fallback models, never the user's file.
    policies = provider.setdefault("models", {})
    for model in TEXT_MODELS + MULTIMODAL_MODELS:
        policy = policies.setdefault(model, {})
        policy.update({"effort": assignment.effort, "thinkingEnabled": True, "modelFallbackEnabled": False})
        policy.pop("thinkingBudget", None)
    provider.pop("thinkingBudget", None)
    if assignment.thinking_budget is not None:
        policies[assignment.model]["effort"] = None
        policies[assignment.model]["thinkingBudget"] = assignment.thinking_budget
    path.write_text(yaml.safe_dump(settings, allow_unicode=True), encoding="utf-8")
    path.chmod(0o600)


def run_case(
    case: Case, run_dir: Path, credential_source_dir: Path | None = None,
    cloud_credential_helper: Path | None = None,
    cloud_credential_python: Path | None = None,
    model_assignment: ModelAssignment | None = None,
    network_reservations: Path | None = None,
    *, network_fixture_before: float | None = None, retry: bool = False,
) -> dict[str, Any]:
    if model_assignment is not None and model_assignment.multimodal != case.multimodal:
        raise ValueError("model assignment does not match the case modality")
    case_dir = run_dir / "runs" / case.name
    if retry:
        case_dir = case_dir / "retry-1"
    case_dir.mkdir(parents=True, exist_ok=True)
    (case_dir / "summary.json").unlink(missing_ok=True)
    # Permission scripts create their run directory with exist_ok=False. Keep their
    # workspace below the case directory so the parent can hold process logs.
    needs_fresh_dir = case.name.startswith("permission-") or case.live_runner in {"selector", "agui_selector", "repl"}
    script_dir = case_dir / ("scenario-" + uuid.uuid4().hex) if needs_fresh_dir else case_dir
    command = [sys.executable, str(REPO_ROOT / case.script), "--run-dir", str(script_dir), *case.args]
    case_user_id = "iac_user_e2e_" + uuid.uuid4().hex
    if case.suite == "live":
        if credential_source_dir is None:
            raise ValueError("live case requires credential source directory")
        config_dir = case_dir / "config"
        config_dir.mkdir(mode=0o700, exist_ok=True)
        source_config_dir = (
            case_dir / "credential-source"
            if case.live_runner in {"selling", "canary"} and cloud_credential_helper is not None else config_dir
        )
        source_config_dir.mkdir(mode=0o700, exist_ok=True)
        filenames = (
            (".credentials.yml", "settings.yml")
            if case.live_runner in LLM_ONLY_RUNNERS or cloud_credential_helper is not None
            else (".credentials.yml", ".cloud-credentials.yml", "settings.yml")
        )
        for filename in filenames:
            destination = source_config_dir / filename
            shutil.copyfile(credential_source_dir / filename, destination)
            destination.chmod(0o600)
        case_user_id = _prepare_e2e_user_id(source_config_dir / "settings.yml")
        if model_assignment is not None:
            _prepare_model_settings(source_config_dir / "settings.yml", model_assignment)
            if case.live_runner != "smoke":
                command.extend(("--model", model_assignment.model))
                if case.live_runner not in {"canary", "agui_selector"}:
                    command.extend(("--provider", "dashscope"))
        if case.live_runner not in LLM_ONLY_RUNNERS and cloud_credential_helper is not None:
            _prepare_cloud_credentials(cloud_credential_helper, source_config_dir, cloud_credential_python)
        if case.live_runner in {
            "ros_awareness", "promotional_offer_followup", "plan_cost_refresh", "knowledge_wiki_normal",
            "resource_plan_intent",
        }:
            command.append("--allow-real-llm")
        elif case.live_runner not in LLM_ONLY_RUNNERS:
            command.append("--allow-real-cloud")
        if case.live_runner == "selling":
            command.extend(
                ("--concurrency", "1", "--inherit-settings", "--credential-source-dir",
                 str(source_config_dir))
            )
            if case.cloud_write:
                command.append("--allow-cloud-write")
        elif case.live_runner == "selector":
            command.extend(("--source-config-dir", str(source_config_dir)))
        elif case.live_runner == "canary":
            command.extend(("--source-config-dir", str(source_config_dir)))
        elif case.live_runner == "repl":
            command.extend(("--source-config-dir", str(source_config_dir)))
    if case in FAST_CASES or (
        case.suite == "live" and case.live_runner not in LLM_ONLY_RUNNERS | {
            "agui_selector", "pipeline_step", "materialize_boundary",
        }
    ):
        command.extend(("--python", sys.executable))
    case_env = _case_env(case_dir, case, case_user_id)
    case_env['IAC_CODE_E2E_CASES_DIR'] = str((run_dir / 'runs').resolve())
    if network_fixture_before is not None:
        case_env['IAC_CODE_E2E_NETWORK_FIXTURE_BEFORE'] = str(network_fixture_before)
    case_env["IAC_CODE_E2E_NETWORK_RESERVATIONS"] = str(
        network_reservations or (run_dir.resolve() / ".network-reservations.json"))
    if model_assignment is not None:
        case_env.update({"IAC_CODE_PROVIDER": "dashscope", "IAC_CODE_MODEL": model_assignment.model})
        case_env["IAC_CODE_E2E_DIAGNOSIS_LOCK"] = str(run_dir.resolve() / ".diagnosis-slot")
    if case.live_runner in LLM_ONLY_RUNNERS | {"pipeline_step", "materialize_boundary"}:
        isolated_home = case_dir / "home"
        isolated_home.mkdir(mode=0o700, exist_ok=True)
        case_env["HOME"] = str(isolated_home)
        case_env["USERPROFILE"] = str(isolated_home)
        case_env["XDG_CONFIG_HOME"] = str(isolated_home / ".config")
    started = time.monotonic()
    timed_out = False
    error = ""
    return_code: int | None = None
    refresh_stop = threading.Event()
    refresh_failed = threading.Event()
    refresh_thread: threading.Thread | None = None

    def refresh_cloud_credentials() -> None:
        assert cloud_credential_helper is not None
        if case.live_runner == "selector" and not case.script.endswith("run_live_resource_selector_restart.py"):
            runtime_config_dir = script_dir / ".runtime-config"
        elif case.live_runner == "repl":
            runtime_config_dir = config_dir / ".e2e-runs" / script_dir.name
        else:
            runtime_config_dir = config_dir
        while not refresh_stop.wait(CLOUD_REFRESH_SECONDS):
            try:
                _prepare_cloud_credentials(cloud_credential_helper, runtime_config_dir, cloud_credential_python)
            except (OSError, RuntimeError, subprocess.SubprocessError):
                refresh_failed.set()

    try:
        with (case_dir / "stdout.log").open("wb") as stdout, (case_dir / "stderr.log").open("wb") as stderr:
            process = subprocess.Popen(
                command,
                cwd=REPO_ROOT,
                env=case_env,
                stdout=stdout,
                stderr=stderr,
                start_new_session=os.name != "nt",
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == "nt" else 0,
            )
            if (
                cloud_credential_helper is not None
                and case.suite == "live"
                and case.live_runner not in LLM_ONLY_RUNNERS
            ):
                refresh_thread = threading.Thread(target=refresh_cloud_credentials, daemon=True)
                refresh_thread.start()
            try:
                return_code = process.wait(timeout=case.timeout)
            except subprocess.TimeoutExpired:
                timed_out = True
                print("TIMEOUT {}: allowing {}s for cleanup".format(case.name, case.cleanup_grace), flush=True)
                _stop_tree(process, case.cleanup_grace)
                return_code = process.returncode
            finally:
                refresh_stop.set()
                if refresh_thread is not None:
                    refresh_thread.join(timeout=95)
    except (OSError, subprocess.SubprocessError) as exc:
        error = "{}: {}".format(type(exc).__name__, exc)
    if refresh_failed.is_set():
        error = "cloud credential refresh failed; inspect CI job log"
    fallback_cleanup_status: str | None = None
    if timed_out and case.live_runner == "legacy_a2a" and (script_dir / "owned-stacks.json").is_file():
        if cloud_credential_helper is not None:
            try:
                _prepare_cloud_credentials(cloud_credential_helper, case_dir / "config", cloud_credential_python)
            except (OSError, RuntimeError, subprocess.SubprocessError):
                fallback_cleanup_status = "failed"
        cleanup_command = [
            sys.executable, str(REPO_ROOT / "scripts/a2a/e2e/cleanup_owned_stacks.py"),
            "--run-dir", str(script_dir), "--timeout", "840",
        ]
        try:
            if fallback_cleanup_status == "failed":
                raise RuntimeError("cloud credential refresh failed before fallback cleanup")
            with (case_dir / "cleanup.stdout.log").open("wb") as stdout, (
                case_dir / "cleanup.stderr.log"
            ).open("wb") as stderr:
                cleanup_process = subprocess.run(
                    cleanup_command, cwd=REPO_ROOT, env=_case_env(case_dir, case, case_user_id),
                    stdout=stdout, stderr=stderr, timeout=900, check=False,
                )
            fallback_cleanup_status = "completed" if cleanup_process.returncode == 0 else "failed"
        except (OSError, RuntimeError, subprocess.SubprocessError):
            fallback_cleanup_status = "failed"
    source = "stdout.log" if case.result_source == "stdout" else case.result_source
    if script_dir != case_dir and source != "stdout.log":
        source = str(script_dir.relative_to(case_dir) / source)
    summary = _read_summary(case_dir, source)
    summary_passed = summary is not None and (summary.get("passed") is True or summary.get("status") == "passed")
    # Check the original summary, including nested scenarios, before live-report
    # sanitization. A script's success flag cannot override failed acceptance.
    summary_failed_checks, _ = _failure_details(summary)
    passed = return_code == 0 and summary_passed and not summary_failed_checks and not timed_out and not error
    cleanup_status = (
        fallback_cleanup_status or _live_cleanup_status(case, summary)
        if case.suite == "live" else None
    )
    if case.suite == "live" and cleanup_status not in {"completed", "not-needed"}:
        passed = False
    safe_audit_notes = (
        [note for note in summary.get("notes", []) if isinstance(note, str) and SAFE_LIVE_AUDIT_NOTE.fullmatch(note)]
        if case.suite == "live" and isinstance(summary, dict) and isinstance(summary.get("notes"), list)
        else []
    )
    if case.suite == "live":
        try:
            runtime_config_dir = config_dir
            if case.live_runner == 'repl':
                runtime_config_dir = config_dir / '.e2e-runs' / script_dir.name
            elif case.live_runner == 'selector' and not case.script.endswith('run_live_resource_selector_restart.py'):
                runtime_config_dir = script_dir / '.runtime-config'
            failure_evidence = collect_live_diagnostics(
                script_dir, summary, runtime_config_dir=runtime_config_dir,
            ) if isinstance(summary, dict) else {}
        except (OSError, ValueError, TypeError):
            failure_evidence = {"unavailable": True}
        summary = _public_live_summary(summary, cleanup_status)
        if isinstance(summary, dict):
            summary["failure_evidence"] = failure_evidence
        if case.live_runner == "selling" and isinstance(summary, dict):
            summary.update(_live_a2a_terminal_evidence(script_dir))
        error = "" if not error else "runner failed to start; inspect CI job log"
    failed_checks, notes = _failure_details(summary)
    if summary_failed_checks and not failed_checks:
        # Nested live summaries are omitted from the public report. Retain a
        # fixed failure label without exposing their private names or notes.
        failed_checks = ["场景验收检查失败；查看 CI 作业日志"]
    notes.extend(safe_audit_notes)
    result = {
        "name": case.name,
        **(model_assignment.report() if model_assignment else {}),
        "status": "passed" if passed else "timeout" if timed_out else "failed",
        "durationSeconds": round(time.monotonic() - started, 2),
        "timeoutSeconds": case.timeout,
        "returnCode": return_code,
        "command": command if case.suite != "live" else [case.name],
        "summary": summary,
        "failedChecks": failed_checks,
        "notes": notes,
        "cleanupStatus": cleanup_status,
        "error": error,
        "stdoutTail": "" if case.suite == "live" else _tail(case_dir / "stdout.log"),
        "stderrTail": "" if case.suite == "live" else _tail(case_dir / "stderr.log"),
        "live": case.suite == "live",
        "artifacts": case_dir.relative_to(run_dir).as_posix() + "/",
    }
    filename = "attempt-result.json" if retry else "ci-result.json"
    (case_dir / filename).write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def _runner_exception_result(case: Case, assignment: ModelAssignment | None, exc: Exception) -> dict[str, Any]:
    if case.suite != "live":
        error = "{}: {}".format(type(exc).__name__, exc)
    elif isinstance(exc, CloudCredentialSetupError):
        error = "cloud credential setup failed; inspect CI job log"
    else:
        error = "runner exception; inspect CI job log"
    return {
        "name": case.name, **(assignment.report() if assignment else {}), "status": "failed",
        "durationSeconds": 0, "timeoutSeconds": case.timeout, "returnCode": None,
        "command": [case.name], "summary": None, "failedChecks": [], "notes": [],
        "cleanupStatus": "unverified" if case.suite == "live" else None, "error": error,
        "stdoutTail": "", "stderrTail": "", "live": case.suite == "live",
        "artifacts": "runs/{}/".format(case.name),
    }


def _rerun_configuration(case: Case, assignment: ModelAssignment | None) -> dict[str, Any]:
    # Single-attempt reproduction makes intermittent failures visible. CI-only
    # repository/pipeline details are added by the private Aone publisher.
    params: dict[str, Any] = {"suite": case.suite, "case": case.name, "jobs": 1, "retries": 0}
    command = ["uv", "run", "--no-sync", "python", "scripts/ci/run_e2e.py",
               "--suite", case.suite, "--case", case.name, "--jobs", "1", "--retries", "0"]
    if case.live_runner == "pipeline_step" and case.name == "pipeline-step":
        params = {"jobs": 1, "retries": 0}
        command = ["uv", "run", "--no-sync", "python", "scripts/ci/run_e2e.py", "--jobs", "1", "--retries", "0"]
        for source, target in (("--pipeline", "--pipeline"), ("--step", "--step"),
                               ("--surface", "--step-surface"), ("--timeout", "--step-timeout"),
                               ("--expect-outcome", "--expect-outcome")):
            if source in case.args:
                value = case.args[case.args.index(source) + 1]
                command.extend((target, value))
                params[target.removeprefix("--").replace("-", "_")] = value
        # Fixture locations and prompts can include private data; retain only replaceable placeholders.
        if "--context-file" in case.args:
            command.extend(("--context-file", "/path/to/private-step-fixture.json"))
        if "--prompt" in case.args:
            command.extend(("--step-prompt", "REPLACE_WITH_PRIVATE_STEP_PROMPT"))
    if assignment:
        params["case_models"] = case.name + "=" + assignment.model
        command.extend(("--case-model", params["case_models"]))
    elif case.suite == "live":
        command.append("--no-model-pool")
    if "--ros-endpoint" in case.args:
        # Environment addresses are private run inputs, not reusable public report content.
        params["ros_endpoint"] = "REPLACE_WITH_ROS_ENDPOINT"
        command.extend(("--ros-endpoint", "REPLACE_WITH_ROS_ENDPOINT"))
    if case.suite == "live":
        command.extend(("--credential-source-dir", "/path/to/test-config"))
        if case.cloud_write:
            command.append("--allow-cloud-write")
    return {"parameters": params, "localCommand": shlex.join(command)}


def _run_case_attempts(
    case: Case, assignment: ModelAssignment | None, args: argparse.Namespace,
    network_reservations: Path, network_fixture_before: float,
) -> dict[str, Any]:
    attempts = []
    case_dir = args.run_dir / "runs" / case.name
    (case_dir / "ci-result.json").unlink(missing_ok=True)
    for index in range(args.retries + 1):
        retry = index == 1
        print("{} {} · {}".format("RETRY" if retry else "START", case.name,
                                  _model_label(assignment.report()) if assignment else "默认模型"), flush=True)
        started = time.monotonic()
        try:
            kwargs: dict[str, Any] = {"network_fixture_before": network_fixture_before}
            if retry:
                kwargs["retry"] = True
            result = run_case(
                case, args.run_dir, args.credential_source_dir, args.cloud_credential_helper,
                args.cloud_credential_python, assignment, network_reservations, **kwargs,
            )
        except Exception as exc:
            result = _runner_exception_result(case, assignment, exc)
            result["durationSeconds"] = round(time.monotonic() - started, 2)
        result = dict(result)
        attempt_dir = case_dir / "retry-1" if retry else case_dir
        result["artifacts"] = attempt_dir.relative_to(args.run_dir).as_posix() + "/"
        result["attempt"] = index + 1
        result["resultFile"] = result["artifacts"] + "attempt-result.json"
        attempt_dir.mkdir(parents=True, exist_ok=True)
        (attempt_dir / "attempt-result.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8",
        )
        attempts.append(result)
        if result["status"] == "passed" or (result["status"] == "timeout" and result["returnCode"] is None):
            # A failed OS termination must not overlap the previous process
            # with a new cloud-resource run.
            break
        # Do not mark the case closed while its retry is executing: parallel
        # fixture discovery must continue seeing both attempts' creation ledgers.
        (case_dir / "ci-result.json").unlink(missing_ok=True)
    result = dict(attempts[-1])
    result.pop("attempt", None)
    result.pop("resultFile", None)
    incomplete_cleanup = [a for a in attempts if a["live"] and a["cleanupStatus"] not in {"completed", "not-needed"}]
    if incomplete_cleanup:
        if result["status"] == "passed":
            result["status"] = "failed"
        result["cleanupStatus"] = incomplete_cleanup[0]["cleanupStatus"]
        result["failedChecks"] = list(result["failedChecks"]) + ["所有执行尝试的资源清理均已完成"]
    elif any(a["live"] and a["cleanupStatus"] == "completed" for a in attempts):
        result["cleanupStatus"] = "completed"
    result.update(
        artifacts="runs/{}/".format(case.name), attempts=attempts, attemptCount=len(attempts),
        retryLimit=args.retries, passedAfterRetry=len(attempts) > 1 and result["status"] == "passed",
        durationSeconds=round(sum(a["durationSeconds"] for a in attempts), 2),
        rerun=_rerun_configuration(case, assignment),
    )
    (case_dir / "ci-result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result


def _result_label(result: dict[str, Any]) -> str:
    return "重跑通过" if result.get("passedAfterRetry") else _report_label(result.get("status"), RESULT_LABELS)


def _attempt_details(result: dict[str, Any]) -> str:
    return "\n".join(
        "第{}次：{}；{:.1f}s；清理：{}；{}；证据：{}".format(
            index, _report_label(attempt["status"], RESULT_LABELS), attempt["durationSeconds"],
            _report_label(attempt.get("cleanupStatus"), CLEANUP_LABELS),
            "通过" if attempt["status"] == "passed" else _reason(attempt), attempt.get("resultFile", "—"),
        ) for index, attempt in enumerate(result.get("attempts", []), 1)
    )


def _reason(result: dict[str, Any]) -> str:
    if result["status"] == "timeout":
        reason = "超过 {} 秒硬超时；{}".format(
            result["timeoutSeconds"], "前次进程退出未确认，未自动重跑"
            if result.get("returnCode") is None else "进程组已终止",
        )
    elif result["error"]:
        reason = result["error"]
    elif result.get("cleanupStatus") == "failed":
        reason = "测试资源清理失败；检查 CI 作业日志和云账号残留资源"
    elif isinstance(result.get('summary'), dict) and result['summary'].get('diagnostics', {}).get(
        'question_driver_missing_fields'
    ):
        fields = result['summary']['diagnostics']['question_driver_missing_fields']
        reason = '澄清问题缺少用例事实：' + ', '.join(fields)
    elif isinstance(result.get("summary"), dict) and isinstance(result["summary"].get("watchdog"), dict) and (
        result["summary"]["watchdog"].get("action") == "early_abort"
    ):
        watchdog = result["summary"]["watchdog"]
        if watchdog["state"] == "no_output":
            reason = "REPL 等待 {} 时终端长期无输出；{} 秒提前终止".format(
                watchdog["waitingFor"], watchdog["elapsedSeconds"]
            )
        else:
            reason = "REPL 交互偏离：等待 {} 时出现额外输入；{} 秒提前终止".format(
                watchdog["waitingFor"], watchdog["elapsedSeconds"]
            )
    elif result["failedChecks"]:
        reason = "检查失败：" + ", ".join(result["failedChecks"])
    elif result["live"] and isinstance(result.get("summary"), dict) and result["summary"].get("error_type"):
        reason = "异常：{}".format(result["summary"]["error_type"])
        if result["summary"].get("error_site"):
            reason += "（{}）".format(result["summary"]["error_site"])
        if result["summary"].get("terminal_category"):
            reason += "；A2A 终态类别：{}".format(result["summary"]["terminal_category"])
        if result["summary"].get("terminal_exception"):
            reason += "；内部异常：{}".format(result["summary"]["terminal_exception"])
        if result["summary"].get("terminal_inner_type"):
            reason += "；流水线异常：{}".format(result["summary"]["terminal_inner_type"])
    elif result["notes"]:
        first_lines = [str(note).splitlines()[0] for note in result["notes"][:3]]
        reason = "；".join(first_lines)[:240]
    elif result["summary"] is None:
        reason = "未生成有效场景摘要；" + ("查看 CI 作业日志" if result["live"] else "查看 stdout/stderr 和服务日志")
    elif result["live"] and result["cleanupStatus"] not in {"completed", "not-needed"}:
        reason = "清理结果未验证；需检查测试账号残留资源"
    else:
        reason = "退出码 {}；查看详细日志".format(result["returnCode"])
    if result["live"] and result["cleanupStatus"] == "unverified" and "清理结果未验证" not in reason:
        reason += "；清理结果未验证，需检查测试账号残留资源"
    return reason


def _report_label(value: str | None, labels: dict[str, str]) -> str:
    return labels.get(value, "未知") if value else "—"


def _model_label(result: dict[str, Any]) -> str:
    model = result.get("model")
    if not model:
        return "—"
    thinking = (
        "预算 {} tokens".format(result["thinkingBudget"])
        if result.get("thinkingBudget") else str(result.get("reasoningEffort", "—"))
    )
    return "{} / {}".format(model, thinking)


def _write_junit(run_dir: Path, results: list[dict[str, Any]]) -> None:
    suite = ET.Element(
        "testsuite",
        name="iac-code deterministic E2E",
        tests=str(len(results)),
        failures=str(sum(result["status"] != "passed" for result in results)),
        time=str(round(sum(result["durationSeconds"] for result in results), 2)),
    )
    for result in results:
        case = ET.SubElement(suite, "testcase", name=result["name"], time=str(result["durationSeconds"]))
        if result["status"] != "passed":
            ET.SubElement(case, "failure", message=_reason(result), type=result["status"]).text = (
                result["stderrTail"] or result["stdoutTail"]
            )
        properties = ET.SubElement(case, "properties")
        for key in ("model", "modelKind", "reasoningEffort", "thinkingBudget", "attemptCount", "retryLimit",
                    "passedAfterRetry"):
            if result.get(key) is not None:
                ET.SubElement(properties, "property", name=key, value=str(result[key]))
        details = _attempt_details(result)
        rerun = result.get("rerun", {})
        if rerun:
            details += "\n定向重跑参数：\n" + json.dumps(rerun["parameters"], ensure_ascii=False, indent=2)
            details += "\n本地定向重跑：\n" + rerun["localCommand"]
        ET.SubElement(case, "system-out").text = result["stdoutTail"] + "\n" + details
    ET.indent(suite)
    ET.ElementTree(suite).write(run_dir / "junit.xml", encoding="utf-8", xml_declaration=True)


def _write_reports(run_dir: Path, results: list[dict[str, Any]], elapsed: float) -> None:
    passed = sum(result["status"] == "passed" for result in results)
    failed = len(results) - passed
    live = any(result["live"] for result in results)
    title = "真实云 E2E 报告" if live else "确定性 E2E 报告"
    summary = {
        "passed": failed == 0,
        "total": len(results),
        "passedCount": passed,
        "failedCount": failed,
        "retriedCount": sum(result.get("attemptCount", 1) > 1 for result in results),
        "passedAfterRetryCount": sum(bool(result.get("passedAfterRetry")) for result in results),
        "wallSeconds": round(elapsed, 2),
        "cases": results,
        "excluded": [{"scope": scope, "reason": reason} for scope, reason in EXCLUDED],
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# " + title,
        "",
        "**{} / {} 通过** · 总耗时 {:.1f} 秒 · 并行执行".format(passed, len(results), elapsed),
        "自动重跑 {} 条，其中 {} 条重跑通过；用例耗时包含两次执行。".format(
            summary["retriedCount"], summary["passedAfterRetryCount"],
        ),
        "",
        "| 用例 | 模型 / 思考 | 结果 | 耗时 | 清理 | 初步线索 |",
        "| --- | --- | --- | ---: | --- | --- |",
    ]
    for result in results:
        reason = "—" if result["status"] == "passed" else _reason(result).replace("|", "\\|").replace("\n", " ")
        lines.append(
            "| [{}]({}ci-result.json) | {} | {} | {:.1f}s | {} | {} |".format(
                result["name"], result["artifacts"], _model_label(result),
                _result_label(result),
                result["durationSeconds"], _report_label(result.get("cleanupStatus"), CLEANUP_LABELS), reason,
            )
        )
    quality_notes = [(result["name"], note) for result in results for note in result.get("notes", [])
                     if isinstance(note, str) and note.startswith("模型质量观察（非阻塞）：")]
    if quality_notes:
        lines.extend(["", "## 非阻塞模型质量观察", ""])
        lines.extend("- **{}**：{}".format(name, note) for name, note in quality_notes)
    lines.extend(["", "## 失败用例复盘入口", ""])
    if failed:
        lines.append(
            "对每个失败用例，Agent 应读取 `ci-result.json`、`summary.json`、日志及相关源码，"
            "复现后区分产品缺陷、用例缺陷、环境故障与超时。不得只根据日志尾部猜测结论。"
        )
        lines.append("")
        for result in results:
            if result["status"] != "passed":
                lines.append("- **{}**：{}；证据目录 `{}`".format(result["name"], _reason(result), result["artifacts"]))
    else:
        lines.append("无失败用例。")
    histories = [result for result in results if result["status"] != "passed" or result.get("attemptCount", 1) > 1]
    if histories:
        lines.extend(["", "## 执行记录与定向重跑", ""])
        for result in histories:
            lines.extend(["### " + result["name"], "", _attempt_details(result), ""])
            if result.get("rerun"):
                lines.extend(["定向重跑参数（关闭自动重跑，保留原模型）：", "```json",
                              json.dumps(result["rerun"]["parameters"], ensure_ascii=False, indent=2),
                              "```", "本地命令（替换测试配置目录）：", "```sh",
                              result["rerun"]["localCommand"], "```", ""])
    lines.extend(["", "## 未纳入自动 CI 的范围", ""])
    for scope, reason in EXCLUDED:
        lines.append("- **{}**：{}".format(scope, reason))
    (run_dir / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    cards = []
    for result in results:
        detail = html.escape(_reason(result) if result["status"] != "passed" else "通过")
        for note in result.get("notes", []):
            if isinstance(note, str) and note.startswith("模型质量观察（非阻塞）："):
                detail += "；" + html.escape(note)
        log = html.escape((result["stderrTail"] or result["stdoutTail"])[-2000:])
        artifact = html.escape(result["artifacts"], quote=True)
        history = html.escape(_attempt_details(result))
        if result.get("rerun"):
            history += "\n定向重跑参数：\n" + html.escape(
                json.dumps(result["rerun"]["parameters"], ensure_ascii=False, indent=2))
            history += "\n本地命令：\n" + html.escape(result["rerun"]["localCommand"])
        log_links = (
            "真实用例原始日志仅保留在 CI 作业中"
            if result["live"]
            else '<a href="{}stdout.log">stdout</a> · <a href="{}stderr.log">stderr</a>'.format(artifact, artifact)
        )
        cards.append(
            '<details><summary><b>{}</b> · {} · {:.1f}s</summary><p>{}</p><p>模型 / 思考：{}</p>'
            '<p><a href="{}ci-result.json">结构化结果</a> · {}</p><pre>{}</pre><pre>{}</pre></details>'.format(
                html.escape(result["name"]), _result_label(result),
                result["durationSeconds"], detail, html.escape(_model_label(result)),
                artifact, log_links, history, log,
            )
        )
    page = (
        '<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>E2E 报告</title>'
        '<style>body{{font:16px system-ui;max-width:1000px;margin:3rem auto;padding:0 1rem}}'
        'details{{border:1px solid #ddd;border-radius:6px;padding:1rem;margin:.7rem 0}}'
        'pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:#f5f5f5;padding:1rem}}</style>'
        '<h1>{}</h1><p><b>{}/{}</b> 通过 · 总耗时 {:.1f} 秒</p>{}</html>'
    ).format(html.escape(title), passed, len(results), elapsed, "".join(cards))
    (run_dir / "report.html").write_text(page, encoding="utf-8")
    _write_junit(run_dir, results)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    selected = select_cases(args)
    if args.list:
        inventory = {"included": [case.name for case in selected], "excluded": EXCLUDED,
                     "cases": [{"name": case.name, "script": case.script, "suite": case.suite,
                                "group": case.group} for case in selected]}
        print(json.dumps(inventory, ensure_ascii=False, indent=2))
        return 0
    args.run_dir.mkdir(parents=True, exist_ok=True)
    network_reservations = args.run_dir.resolve() / (".network-reservations-" + uuid.uuid4().hex + ".json")
    network_fixture_before = time.time()
    started = time.monotonic()
    def execute(case: Case, assignment: ModelAssignment | None) -> dict[str, Any]:
        return _run_case_attempts(case, assignment, args, network_reservations, network_fixture_before)

    completed = {}
    for case, assignment, future in scheduled_cases(
        selected, args.jobs, execute, enabled=not args.no_model_pool,
        text_models=tuple(dict.fromkeys(args.text_model or TEXT_MODELS)),
        multimodal_models=tuple(dict.fromkeys(args.multimodal_model or MULTIMODAL_MODELS)),
        text_jobs=args.text_model_jobs, multimodal_jobs=args.multimodal_model_jobs,
        case_models=args.case_models,
    ):
        try:
            result = future.result()
        except Exception as exc:
            result = _runner_exception_result(case, assignment, exc)
            result["rerun"] = _rerun_configuration(case, assignment)
            case_dir = args.run_dir / result["artifacts"]
            case_dir.mkdir(parents=True, exist_ok=True)
            (case_dir / "ci-result.json").write_text(
                json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        completed[result["name"]] = result
        print(
            "{} {} ({:.1f}s)".format(result["status"].upper(), result["name"], result["durationSeconds"]),
            flush=True,
        )
    results = [completed[case.name] for case in selected]
    _write_reports(args.run_dir, results, time.monotonic() - started)
    print("报告：{}".format(args.run_dir / "report.md"), flush=True)
    return 0 if all(result["status"] == "passed" for result in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
