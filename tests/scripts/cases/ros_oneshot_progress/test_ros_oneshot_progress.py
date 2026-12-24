import pytest

from scripts.ci.cases.ros_oneshot_progress.probe import CASES, check_output
from scripts.ci.cases.ros_oneshot_progress.scenario import SOURCE, assess, split_template


def output(case):
    ok, elapsed, state, starts = CASES[case]
    lines = [f"PROGRESS {n}" for n in range(300, elapsed, 300)]
    if ok:
        lines.append("NEXT")
    if case == "timeout":
        lines.append("TIMEOUT background")
    lines.append(f"RESULT {0 if ok else 1} {elapsed} {state} {starts}")
    return "\n".join(lines)


@pytest.mark.parametrize("case", list(CASES))
def test_outcomes(case):
    assert check_output(case, output(case))
    assert not check_output(
        case, output(case).replace("RESULT 0", "RESULT 1") if CASES[case][0] else "NEXT\n" + output(case)
    )


def test_late_diagnostic_and_duplicate_trailer():
    assert check_output("stale", output("stale") + "\nFAILED state=failed")
    assert not check_output("stale", output("stale") + "\nRESULT 1 1470 failed 1")


def test_four_progress_records_required():
    text = output("failure")
    assert text.count("PROGRESS ") == 4
    assert not check_output("failure", text.replace("PROGRESS 1200", ""))
    assert not check_output("success", "NEXT\nRESULT 0 1470 active 1")


def test_inner_timeout_preserves_job():
    text = output("timeout")
    assert not check_output("timeout", text.replace("4800", "5400"))
    assert not check_output("timeout", text.replace("activating", "inactive"))
    assert not check_output("resume", output("success"))


def test_outer_command_cannot_be_detached(tmp_path):
    template, _ = split_template(SOURCE)
    assert template["Resources"]["Build"]["Properties"]["Sync"] is True
    target = tmp_path / "stack.yaml"
    target.write_text(SOURCE.read_text(encoding="utf-8").replace("Sync: true", "Sync: false"), encoding="utf-8")
    assert not all(assess(target, tmp_path).values())


def test_optional_initial_progress_does_not_replace_a_heartbeat():
    text = "PROGRESS 0\n" + output("success")
    assert check_output("success", text)
    assert not check_output("success", text.replace("PROGRESS 300\n", ""))
    assert not check_output("success", "PROGRESS 0\n" + text)
