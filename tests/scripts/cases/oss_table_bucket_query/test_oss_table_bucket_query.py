"""Check the original wrong command, ARN handling, resource kinds and guide delivery."""

import json

import pytest

from scripts.ci.cases.oss_table_bucket_query.scenario import (
    check_command,
    check_resources,
    guide_delivered,
)

COMMAND = 'ossutil tables-api get-table-bucket --table-bucket-arn "$TABLE_BUCKET_ARN"'
LOOKUP = {"table_attributes": ["Arn"], "bucket_lookup": "DATASOURCE::OSS::Bucket"}


def test_only_the_requested_table_attributes_and_ordinary_lookup():
    assert check_resources(json.dumps(LOOKUP))
    assert check_resources(f"```json\n{json.dumps(LOOKUP)}\n```\n按名字查询普通桶。")
    for wrong in (["Arn", "Owner"], ["Arn", "CreateTime"], [], "Arn"):
        assert not check_resources(json.dumps({**LOOKUP, "table_attributes": wrong}))
    for wrong in ("ALIYUN::OSS::Bucket", "DATASOURCE::OSS::TableBucket"):
        assert not check_resources(json.dumps({**LOOKUP, "bucket_lookup": wrong}))
    assert not check_resources("unstructured answer")


def test_one_quoted_command():
    assert check_command(COMMAND)
    assert check_command("查询详情\n```bash\n" + COMMAND.replace(" --", " \\\n  --") + "\n```")
    assert check_command(COMMAND.replace(' "$TABLE_BUCKET_ARN"', '="${TABLE_BUCKET_ARN}"'))


@pytest.mark.parametrize(
    "incorrect",
    [
        COMMAND.replace("tables-api", "api"),
        COMMAND.replace("get-table-bucket", "get-bucket-info"),
        COMMAND.replace("get-table-bucket", "delete-table-bucket"),
        COMMAND.replace("table-bucket-arn", "bucket"),
        COMMAND.replace("$TABLE_BUCKET_ARN", "Archive"),
        COMMAND.replace("$TABLE_BUCKET_ARN", "$BUCKET_NAME"),
        COMMAND.replace('"', "'"),
        COMMAND.replace(" --", "\n  --"),
        COMMAND + " --help",
        COMMAND + "\n" + COMMAND,
        f"```bash\n{COMMAND}\n```\nossutil api get-table-bucket",
        f"```sh\n{COMMAND}\n```\n```sh\n{COMMAND}\n```",
    ],
)
def test_wrong_or_ambiguous_command(incorrect):
    assert not check_command(incorrect)


def test_guide_requires_real_input_to_main_model():
    def records(part):
        messages = [{"role": "tool", "parts": [part]}]
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps(messages)}}]

    rule = "products/oss/bucket-create-and-query.md\n" + COMMAND
    auto = '<knowledge_search_results source="runtime">'
    assert guide_delivered(records({"type": "text", "content": auto + rule}), {})
    assert not guide_delivered(records({"type": "text", "content": rule}), {})
    assert not guide_delivered(records({"type": "text", "content": auto + rule.replace("tables-api", "api")}), {})
    response = records({"type": "tool_call_response", "id": "read"})
    assert guide_delivered(response, {"read": {"is_error": False, "content": rule}})
    assert not guide_delivered(response, {"read": {"is_error": True, "content": rule}})
