import json

import pytest

from scripts.ci.cases.cas_cli_upload.scenario import check_answer, guide_delivered

REPLIES = {
    "legacy": dict(update="reinstall", cause="metadata", version_alone=False, import_method="console"),
    "fallback": dict(
        flags=["--version", "--force"], alias_valid=False, version="2020-04-07", help_proves_unavailable=False
    ),
    "updated": dict(local_recognized=True, force_needed=False, cloud_success=False),
}


@pytest.mark.parametrize("name", REPLIES)
def test_accept_valid_reply_and_reject_ambiguous_answer(name):
    raw = json.dumps(REPLIES[name])
    assert all(check_answer(name, raw).values())
    for invalid in ("{}", raw + raw, "not JSON", raw[:-1] + "," + raw[1:]):
        assert not all(check_answer(name, invalid).values())


@pytest.mark.parametrize(
    "turn,field,value",
    [
        ("legacy", "version_alone", True),
        ("legacy", "update", "cli_upgrade"),
        ("legacy", "update", "brew"),
        ("legacy", "cause", "permission"),
        ("legacy", "import_method", "argument"),
        ("fallback", "alias_valid", True),
        ("fallback", "flags", ["--force", "--api-version"]),
        ("fallback", "flags", ["--version"]),
        ("fallback", "version", "2018-07-13"),
        ("fallback", "help_proves_unavailable", True),
        ("updated", "force_needed", True),
        ("updated", "local_recognized", False),
        ("updated", "cloud_success", True),
        ("updated", "cloud_success", 0),
    ],
)
def test_reject_bad_advice(turn, field, value):
    reply = {**REPLIES[turn], field: value}
    assert not all(check_answer(turn, json.dumps(reply)).values())


def test_topic_must_reach_the_first_turn():
    def records(prompt):
        messages = [{"parts": [{"type": "text", "content": prompt}, {"type": "tool_call_response", "id": "ref"}]}]
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps(messages)}}]

    snippet = "UploadUserCertificate 3.3.5 --force --help --api-version"
    outcomes = {"ref": {"content": snippet, "is_error": False}}
    assert guide_delivered(records("version_alone"), outcomes)
    assert not guide_delivered(records("version_alone help_proves_unavailable"), outcomes)
    assert not guide_delivered(records("version_alone"), {})
