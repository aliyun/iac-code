"""Local regressions are selectable by CI and keep offline tests in its collection tree."""

import json
import shlex
from pathlib import Path

import pytest

from scripts.ci import run_e2e
from scripts.ci.local_cases import load_case_specs


def test_every_local_manifest_is_selected_once_by_live_and_readonly_suites():
    specs = load_case_specs(run_e2e.REPO_ROOT)
    assert specs
    for suite in ("live", "live-readonly", "all"):
        cases = run_e2e.select_cases(run_e2e.parse_args(["--suite", suite, "--list"]))
        for spec in specs:
            matches = [case for case in cases if case.name == spec["name"]]
            assert len(matches) == 1 and matches[0].script == spec["script"]
            selected = run_e2e.select_cases(run_e2e.parse_args(["--case", spec["name"], "--list"]))
            assert selected == matches


def test_local_cases_have_offline_tests_under_tests_and_not_next_to_runners():
    for spec in load_case_specs(run_e2e.REPO_ROOT):
        directory = Path(spec["script"]).parent
        assert not list((run_e2e.REPO_ROOT / directory).rglob("test_*.py"))
        assert list((run_e2e.REPO_ROOT / "tests/scripts/cases" / directory.name).glob("test_*.py"))


@pytest.mark.parametrize("case", run_e2e.LOCAL_CASES, ids=lambda case: case.name)
def test_reproduction_command_selects_only_the_original_registered_case(case):
    reproduction = run_e2e._rerun_configuration(case, None)
    assert reproduction["parameters"]["case"] == case.name
    command = shlex.split(reproduction["localCommand"])
    arguments = command[command.index("scripts/ci/run_e2e.py") + 1 :]
    assert run_e2e.select_cases(run_e2e.parse_args([*arguments, "--list"])) == [case]


@pytest.mark.parametrize(
    "change",
    [
        {"name": "../outside"},
        {"timeout": True},
        {"timeout": 0},
        {"multimodal": "true"},
        {"cloud_write": True},
        {"live_runner": "selling"},
    ],
)
def test_invalid_manifest_cannot_silently_change_safety_or_registration(tmp_path, change):
    directory = tmp_path / "scripts/ci/cases/fixture"
    directory.mkdir(parents=True)
    (directory / "run.py").write_text("raise AssertionError('registration must not execute runners')", encoding="utf-8")
    (directory / "case.json").write_text(
        json.dumps(
            {
                "name": "fixture-case",
                "timeout": 120,
                "live_runner": "knowledge_wiki_normal",
                **change,
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        load_case_specs(tmp_path)


def test_registry_does_not_import_runners_and_rejects_duplicate_names(tmp_path):
    for name in ("one", "two"):
        directory = tmp_path / "scripts/ci/cases" / name
        directory.mkdir(parents=True)
        (directory / "run.py").write_text("raise AssertionError('must not execute')", encoding="utf-8")
        (directory / "case.json").write_text(
            json.dumps(
                {
                    "name": "same-name",
                    "timeout": 120,
                    "live_runner": "knowledge_wiki_normal",
                }
            ),
            encoding="utf-8",
        )
        if name == "one":
            assert len(load_case_specs(tmp_path)) == 1
    with pytest.raises(ValueError):
        load_case_specs(tmp_path)
