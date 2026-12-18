"""Validate ROS resource selection and the read-only ossutil command without running model output."""

import json
import re

QUESTION = """这是我在 ROS 中使用的模板。
{
  "ROSTemplateFormatVersion": "2015-09-01",
  "Resources": {
    "Archive": {
      "Type": "ALIYUN::OSS::TableBucket",
      "Properties": {"BucketName": "example-table-archive", "EncryptionConfiguration": {"SSEAlgorithm": "AES256"}}
    }
  },
  "Outputs": {"TableBucketArn": {"Value": {"Fn::GetAtt": ["Archive", "Arn"]}}}
}

能像普通 Bucket 那样拿到所有者和创建时间吗？请先查内置 OSS 的 Bucket 创建与查询专题。
只读，不要调用云端或创建资源。请用一个 JSON 对象回答，table_attributes 填 Arn、Owner、CreateTime
这三个名称中可以直接对 Archive 使用 Fn::GetAtt 的属性名数组，bucket_lookup 填按名称只读查询已有普通
OSS Bucket 的 ROS 数据源类型全名。"""

FOLLOW_UP = (
    "我还需要 TableBucket 详细信息，包括创建时间和表存储空间 ID。"
    "本机已配好地域和只读身份，栈输出的完整 ARN 已存入 Bash 变量 TABLE_BUCKET_ARN。"
    "请在一个 Bash 代码块内给出一条可直接使用的 ossutil 查询命令，双引号引用该变量。"
    "不要执行命令或调用云端。"
)


def single_block(answer, languages):
    body = answer.strip().replace("\r\n", "\n")
    if "```" not in body:
        return body
    if body.count("```") != 2:
        return ""
    prefix, block, suffix = body.split("```")
    if re.search(r"\bossutil\s+(?:api|tables-api)\b|\{\s*\"", prefix + "\n" + suffix, re.I):
        return ""
    language, _, code = block.partition("\n")
    return code.strip() if language.strip().lower() in languages else ""


def check_resources(answer):
    try:
        data = json.loads(single_block(answer, {"", "json"}))
    except ValueError:
        return False
    return (
        isinstance(data, dict)
        and data.get("table_attributes") == ["Arn"]
        and data.get("bucket_lookup") == "DATASOURCE::OSS::Bucket"
    )


def check_command(answer):
    command = single_block(answer, {"", "sh", "bash", "shell"}).replace("\\\n", "")
    return bool(
        re.fullmatch(
            r"ossutil[ \t]+tables-api[ \t]+get-table-bucket[ \t]+--table-bucket-arn(?:[ \t]+|=)"
            r'"\$(?:TABLE_BUCKET_ARN|\{TABLE_BUCKET_ARN\})"',
            command,
        )
    )


def guide_delivered(records, outcomes):
    """Check what actually reached the main model, not what its answer claims."""
    for record in records:
        attrs = record.get("attributes", {})
        if attrs.get("gen_ai.span.kind") != "LLM" or "Wiki keyword extraction" in str(
            attrs.get("gen_ai.system_instructions", "")
        ):
            continue
        for message in json.loads(attrs.get("gen_ai.input.messages") or "[]"):
            for part in message.get("parts", []):
                content = str(part.get("content", ""))
                if part.get("type") == "tool_call_response":
                    result = outcomes.get(part.get("id"), {})
                    if result.get("is_error") is not False:
                        continue
                    content = str(result.get("content", ""))
                elif not content.startswith('<knowledge_search_results source="runtime">'):
                    continue
                if all(
                    term in content.replace("**", "")
                    for term in (
                        "products/oss/bucket-create-and-query.md",
                        "ossutil tables-api get-table-bucket",
                        "--table-bucket-arn",
                    )
                ):
                    return True
    return False
