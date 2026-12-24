"""Check CLI syntax independently of any local CLI, accounts or network."""

import json

import pytest

from scripts.ci.cases.ros_preview_cli.scenario import assess, guide_delivered

BASE = 'aliyun ros PreviewStack --RegionId cn-hangzhou --StackName preview-check --TemplateBody "$TEMPLATE_BODY"'
ZONE = "--Parameters.1.ParameterKey ZoneId --Parameters.1.ParameterValue cn-hangzhou-k"
PASSWORD = '--Parameters.2.ParameterKey EcsPassword --Parameters.2.ParameterValue "$ECS_PASSWORD"'
CMD = f"{BASE} {ZONE} {PASSWORD}"


def test_cli_syntax():
    assert all(assess(CMD).values())
    assert all(assess(CMD.replace("--RegionId", "--region")).values())
    assert all(assess(f"```bash\n{CMD}\n```\n\n注意：勿将密码写入日志。").values())
    reordered = f"{BASE} {PASSWORD.replace('.2.', '.1.')} {ZONE.replace('.1.', '.2.')}"
    assert all(assess(reordered).values())
    multiline = (BASE + " \\\n  " + ZONE + " \\\n  " + PASSWORD).replace("$ECS_PASSWORD", "${ECS_PASSWORD}")
    assert all(assess(f"```bash\n{multiline}\n```").values())


@pytest.mark.parametrize(
    "cmd",
    [
        BASE + " --parameters ZoneId=cn-hangzhou-k",
        CMD + " --parameters ZoneId=cn-hangzhou-k",
        BASE + " " + ZONE,
        CMD.replace("Parameters.1.", "Parameters.0."),
        CMD.replace("Parameters.2.", "Parameters.3."),
        CMD.replace(".2.ParameterValue", ".1.ParameterValue"),
        CMD.replace("ParameterKey", "ParameterName"),
        CMD.replace("EcsPassword", "ZoneId"),
        CMD.replace("cn-hangzhou-k", "cn-hangzhou-i"),
        CMD.replace("--RegionId", "--Region"),
        CMD.replace("--RegionId cn-hangzhou ", ""),
        CMD + " --region cn-shanghai",
        f"```bash\n{CMD}\n```\naliyun ros CreateStack",
        f"```bash\n{CMD}\n```\n注意：ECS_PASSWORD=literal",
        f"```bash\n{CMD}\n```\n```bash\n{CMD}\n```",
        f"```bash\n{CMD}\n```\n--Parameters.2.ParameterValue literal",
        CMD.replace("PreviewStack", "CreateStack"),
        CMD.replace('"$ECS_PASSWORD"', "example"),
        CMD.replace('"$ECS_PASSWORD"', "'$ECS_PASSWORD'"),
        CMD.replace('"$ECS_PASSWORD"', "$ECS_PASSWORD"),
        CMD.replace('"$TEMPLATE_BODY"', "$TEMPLATE_BODY"),
        CMD.replace("ZoneId", "temporary").replace("EcsPassword", "ZoneId").replace("temporary", "EcsPassword"),
        CMD + " " + ZONE,
        CMD + "\necho extra",
        CMD[:-1],
    ],
)
def test_reject_invalid_command(cmd):
    assert not all(assess(cmd).values())


def test_guide_delivery():
    snippet = "products/ros/template-parameters.md **--Parameters.1.ParameterKey** --Parameters.1.ParameterValue"

    def span(part):
        msgs = [{"role": "user", "parts": [part]}]
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps(msgs)}}]

    runtime = span({"type": "text", "content": '<knowledge_search_results source="runtime">' + snippet})
    assert guide_delivered(runtime, {})
    assert not guide_delivered(span({"type": "text", "content": snippet}), {})
    read = span({"type": "tool_call_response", "id": "read"})
    assert not guide_delivered(read, {"read": {"is_error": True, "content": snippet}})
    assert guide_delivered(read, {"read": {"is_error": False, "content": snippet}})
