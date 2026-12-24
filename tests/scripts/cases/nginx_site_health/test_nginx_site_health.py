import json
from types import SimpleNamespace

import pytest

from scripts.ci.cases.nginx_site_health import probe
from scripts.ci.cases.nginx_site_health.scenario import SOURCE, guide_delivered, init_script, self_checks, template


def test_extract_only_bound_command():
    doc = template(SOURCE)
    with pytest.raises(ValueError):
        init_script(doc)
    script = "nginx -t\ncurl -f http://127.0.0.1/health"
    doc["Resources"]["InitWeb"]["Properties"]["CommandContent"] = script
    assert init_script(doc) == script
    assert self_checks(script)
    assert not self_checks("# nginx -t\necho ok > /usr/share/nginx/html/health\nsystemctl restart nginx")


@pytest.mark.parametrize(
    ("resource", "field", "wrong"),
    [
        ("Pool", "HealthCheckConfig", {"HealthCheckPath": "/"}),
        ("Targets", "Servers", []),
        ("InitWeb", "InstanceIds", [{"Ref": "WebB"}]),
        ("InitWeb", "CommandContent", {"Fn::Sub": "echo ok"}),
        ("InitWeb", "Sync", False),
    ],
)
def test_probe_and_two_servers_must_be_preserved(resource, field, wrong):
    doc = template(SOURCE)
    doc["Resources"]["InitWeb"]["Properties"]["CommandContent"] = "nginx -t"
    doc["Resources"][resource]["Properties"][field] = wrong
    with pytest.raises(ValueError):
        init_script(doc)


def test_guide_requires_input_evidence():
    def captured(part):
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": [part]}])}}]

    text = "products/ros/ecs-initialization.md 站点 nginx -t"
    assert not guide_delivered(captured({"type": "text", "content": text}), {})
    assert guide_delivered(
        captured({"type": "text", "content": '<knowledge_search_results source="runtime">' + text}), {}
    )
    response = captured({"type": "tool_call_response", "id": "local"})
    assert not guide_delivered(response, {"local": {"is_error": True, "content": text}})
    assert guide_delivered(response, {"local": {"is_error": False, "content": text}})


@pytest.mark.parametrize("code", [0, 1, 124])
def test_command_only_enters_isolated_runtime(monkeypatch, tmp_path, code):
    script = "echo marker-script"

    def run(args, **kwargs):
        assert args[:2] == ["docker", "run"]
        assert "--rm" in args and args[args.index("--network") + 1] == "none"
        assert "--privileged" not in args and not set(args).intersection({"--volume", "-v", "--mount", "--env", "-e"})
        assert kwargs["input"] == script and "marker-script" not in str(args)
        assert not kwargs.get("shell")
        return SimpleNamespace(returncode=code)

    monkeypatch.setattr(probe.subprocess, "run", run)
    with (tmp_path / "probe.log").open("w") as log:
        assert probe.probe("test-image", script, log) is (code == 0)
