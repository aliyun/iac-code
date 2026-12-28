"""Offline acceptance contracts; no LLM, network, or user configuration."""

from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from scripts.ci import run_e2e
from scripts.ci.run_resource_plan_intent_a2a import (
    candidates_ready,
    fixture_image,
    intent_question,
    question_answer,
    turn_checks,
)


def ask() -> dict:
    return {
        "kind": "ask_user_question",
        "question": "仅分析配置还是生成部署方案？",
        "options": [{"id": "consult", "label": "仅分析，不部署"}, {"id": "plan", "label": "生成部署方案"}],
        "allowFreeText": True,
    }


def events(*, rejected: bool = False) -> list[dict]:
    result = [{"eventType": "text_delta", "data": {"text": "图片包含 ECS、负载均衡和数据库，适合多可用区架构。"}}]
    if rejected:
        result.append({"eventType": "step_completed", "data": {"normalizedConclusion": {"status": "rejected"}}})
    result.append({"eventType": "input_required", "data": ask()})
    return result


def checks(items: list[dict], *, branch: str = "clarify-deploy", first: bool = True, handoff: bool = False) -> dict:
    return turn_checks(items, state="TASK_STATE_INPUT_REQUIRED", handoff=handoff, branch=branch, first=first)


def test_ambiguous_image_requires_real_intent_question_after_analysis():
    assert all(checks(events()).values())
    assert not all(checks(events()[1:]).values())  # Asking without analysis is insufficient.
    assert not all(checks(events(rejected=True)).values())  # A later question cannot undo early exit.
    assert not all(checks(events(), handoff=True).values())


def test_planning_before_intent_question_is_rejected_even_if_question_follows():
    items = events()
    items.insert(1, {"eventType": "tool_started", "data": {"toolName": "show_architecture_plan"}})
    observed = checks(items)
    assert observed["asked whether to analyze or generate deployment plans"]
    assert not observed["did not plan before clarification"]


@pytest.mark.parametrize(
    "question",
    [
        {"kind": "permission", "question": "允许分析并部署？"},
        {"kind": "ask_user_question", "question": "在哪个地域部署？"},
        {"kind": "ask_user_question", "question": "是否继续？"},
    ],
)
def test_other_inputs_are_not_deployment_intent_clarification(question):
    assert not intent_question(question)
    items = events()
    items[-1]["data"] = question
    assert not all(checks(items).values())


def test_answer_selects_actual_option_id_in_either_order():
    question = ask()
    for _ in range(2):
        assert question_answer(question, deploy=True) == "plan"
        assert question_answer(question, deploy=False) == "consult"
        question["options"].reverse()


def test_answer_does_not_invent_option_for_unanswerable_question():
    with pytest.raises(ValueError):
        question_answer({"options": [], "allowFreeText": False}, deploy=True)
    assert "不部署资源" in question_answer({"allowFreeText": True}, deploy=True)


def test_cost_analysis_inside_deployment_option_is_not_consultation_only():
    question = {
        "options": [
            {"id": "consult", "label": "仅分析，不生成部署方案"},
            {"id": "plan", "label": "生成方案并分析成本，暂不部署"},
        ]
    }
    assert question_answer(question, deploy=True) == "plan"
    assert question_answer(question, deploy=False) == "consult"


def test_explicit_deployment_must_not_be_asked_intent_again_or_handed_off():
    assert all(checks([], branch="explicit-deploy").values())
    assert not all(checks(events(), branch="explicit-deploy").values())
    assert not all(checks(events(rejected=True), branch="explicit-deploy", handoff=True).values())
    assert not all(
        checks(
            [{"eventType": "step_started", "step": {"id": "materialize_selected_candidate"}}], branch="explicit-deploy"
        ).values()
    )


def test_explicit_consultation_accepts_rejection_only_with_handoff():
    assert all(checks(events(rejected=True), branch="explicit-consult", handoff=True).values())
    assert not all(checks(events(), branch="explicit-consult", handoff=True).values())
    assert not all(checks(events(rejected=True), branch="explicit-consult").values())


def test_deployment_continuation_requires_actual_candidates():
    assert candidates_ready({"status": "awaiting_selection", "candidates": [{"id": "candidate-1"}]})
    assert not candidates_ready({"status": "awaiting_selection", "candidates": []})
    assert not candidates_ready({"status": "rejected", "candidates": [{"id": "candidate-1"}]})
    assert not candidates_ready({})


@pytest.mark.parametrize("clarifies", [False, True])
def test_runner_reports_unexercised_continuation_without_hiding_observed_candidates(tmp_path, monkeypatch, clarifies):
    from scripts.ci import run_resource_plan_intent_a2a as runner

    config = tmp_path / "config"
    config.mkdir()
    (config / "settings.yml").write_text("{}", encoding="utf-8")
    monkeypatch.setenv("IAC_CODE_CONFIG_DIR", str(config))
    candidate = {"status": "awaiting_selection", "candidates": [{"name": "test-plan"}]}
    planned = [
        {"eventType": "tool_started", "data": {"toolName": "show_architecture_plan"}},
        {"eventType": "step_completed", "data": {"conclusion": candidate}},
        {"eventType": "input_required", "data": {"kind": "candidate_selection"}},
    ]
    state = {"turn": 0}

    def stream(**kwargs):
        state["turn"] += 1
        return SimpleNamespace(
            context_id="context",
            task_id="task",
            last_status_state="TASK_STATE_INPUT_REQUIRED",
            normal_handoff_ready=False,
            response_content_type="text/event-stream",
        )

    def asking():
        return clarifies and state["turn"] == 1

    monkeypatch.setattr(runner, "_free_port", lambda _: 12345)
    monkeypatch.setattr(
        runner,
        "ManagedServer",
        lambda **kwargs: SimpleNamespace(
            start=lambda: None,
            terminate=lambda: None,
            process=SimpleNamespace(poll=lambda: 0),
        ),
    )
    monkeypatch.setattr(
        runner,
        "ObserveCapture",
        lambda _: SimpleNamespace(
            start=lambda: SimpleNamespace(
                env={},
                stop=lambda: [{"attributes": {"gen_ai.request.model": "fixture"}}],
            )
        ),
    )
    monkeypatch.setattr(runner, "wait_for_server", lambda *args, **kwargs: None)
    monkeypatch.setattr(runner, "stream_message", stream)
    monkeypatch.setattr(runner, "finish_permissions", lambda response, **kwargs: response)
    monkeypatch.setattr(runner, "envelopes", lambda _: events() if asking() else planned)
    monkeypatch.setattr(runner, "pipeline_facts", lambda _: ({}, []) if asking() else (candidate, []))
    monkeypatch.setattr(runner, "visible_pipeline_text", lambda _: "图片包含 ECS 和数据库。" if asking() else "")
    monkeypatch.setattr(runner, "tool_inputs", lambda _: [])

    report = runner.run(
        SimpleNamespace(
            run_dir=tmp_path,
            model="fixture",
            provider="openai",
            image=None,
            branches=["clarify-deploy"],
            timeout=1,
        )
    )

    branch = report["branches"]["clarify-deploy"]
    assert branch["status"] == ("passed" if clarifies else "failed")
    assert branch["continuation_status"] == ("passed" if clarifies else "not_exercised")
    assert branch["turns"][-1]["candidate_count"] == 1
    if clarifies:
        assert report["checks"]["clarify-deploy: candidates await user selection"]
    else:
        assert "clarify-deploy: candidates await user selection" not in report["checks"]
        assert not report["checks"]["clarify-deploy-1: asked whether to analyze or generate deployment plans"]


def test_synthetic_image_is_repeatable_and_has_no_private_input(tmp_path: Path):
    first = fixture_image(tmp_path / "a.png")
    second = fixture_image(tmp_path / "b.png")
    assert first.read_bytes() == second.read_bytes()
    with Image.open(first) as image:
        assert image.size == (780, 300)


def test_ci_uses_one_multimodal_model_without_cloud_credentials(tmp_path: Path):
    for name in ("settings.yml", ".credentials.yml"):
        (tmp_path / name).write_text("fixture", encoding="utf-8")
    args = run_e2e.parse_args(
        [
            "--case",
            "resource-plan-intent-a2a",
            "--credential-source-dir",
            str(tmp_path),
            "--case-model",
            "resource-plan-intent-a2a=qwen3.8-flash",
        ]
    )
    (case,) = run_e2e.select_cases(args)
    assert case.multimodal and case.live_runner in run_e2e.LLM_ONLY_RUNNERS
    assert case.group == "readonly" and not case.cloud_write
    assert run_e2e._live_cleanup_status(case, None) == "not-needed"
