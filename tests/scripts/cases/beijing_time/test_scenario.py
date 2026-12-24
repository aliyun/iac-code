import json

from scripts.ci.cases.beijing_time.run import valid_reply, verify


def test_beijing_time_uses_local_hour():
    assert valid_reply("北京时间 **2026-12-22 09:24:45**")
    assert valid_reply("现在是上午9点24分")
    assert not valid_reply("北京时间约为 2026-12-22 01:24")
    assert not valid_reply("北京时间 19:24:45")


def test_only_assistant_text_counts(tmp_path):
    path = tmp_path / "projects" / "session.jsonl"
    path.parent.mkdir()
    messages = [
        {"role": "user", "content": [{"type": "text", "text": "09:24"}]},
        {"role": "assistant", "content": [{"type": "thinking", "text": "09:24"}, {"type": "text", "text": "01:24"}]},
    ]
    path.write_text("\n".join(map(json.dumps, messages)), encoding="utf-8")
    assert not all(verify(tmp_path, {}).values())
