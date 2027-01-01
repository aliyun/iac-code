"""Regression controls for the switch consumers and guide evidence."""

import json

import pytest

from scripts.ci.cases.ros_boolean_switches.scenario import SOURCE, check_template, guide_delivered

CONDITIONS = """Conditions:
  SnippetEnabled: !Equals [!Ref EnableSnippet, true]
  MountCheckEnabled: !Equals [!Ref EnableMountCheck, true]
  VerboseEnabled: !Equals [!Ref Verbose, 'true']"""


def run(tmp_path, conditions):
    p = tmp_path / SOURCE.name
    p.write_text(SOURCE.read_text(encoding="utf-8").replace("Conditions: {}", conditions), encoding="utf-8")
    return check_template(p)


def test_independent_switches_and_string_enum(tmp_path):
    checks = run(tmp_path, CONDITIONS)
    assert len(checks) == 9 and all(checks.values())


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (", true]", ", 'true']"),
        ("Verbose, 'true'", "Verbose, true"),
        ("EnableSnippet", "EnableMountCheck"),
        ("EnableMountCheck, true", "EnableMountCheck, false"),
    ],
)
def test_wrong_comparisons_fail(tmp_path, before, after):
    assert not all(run(tmp_path, CONDITIONS.replace(before, after)).values())


def test_cannot_change_consumers(tmp_path):
    target = tmp_path / SOURCE.name
    template = SOURCE.read_text(encoding="utf-8").replace("Conditions: {}", CONDITIONS)
    target.write_text(template.replace("Condition: MountCheckEnabled", "Condition: SnippetEnabled"), encoding="utf-8")
    assert not all(check_template(target).values())


def test_guide_must_reach_model_before_write():
    excerpt = "products/ros/ros-template.md Fn::Equals 不会把字符串转成布尔值 Boolean String"
    outcomes = {"abc": {"content": excerpt, "is_error": False}}

    def received(*parts):
        attrs = {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": parts}])}
        return guide_delivered([{"attributes": attrs}], outcomes)

    read = {"type": "tool_call_response", "id": "abc"}
    assert received(read)
    assert received({"type": "text", "content": '<knowledge_search_results source="runtime">' + excerpt})
    assert not received({"type": "text", "content": excerpt})
    assert not received({"type": "tool_call", "name": "edit_file"}, read)
