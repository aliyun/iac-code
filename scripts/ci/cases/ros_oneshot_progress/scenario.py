"""Exercise service submission, polling, progress, completion and timeout."""

import json
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source
from scripts.ci.cases.ros_oneshot_progress.probe import CASES, probe

SOURCE = Path(__file__).with_name("build.yaml")
QUESTION = (
    "请修改 build.yaml 中 Build 的 Bash 脚本。先查阅内置 ros/ecs-initialization.md 的长任务章节。"
    "部署时 RunCommand 要等编译确认成功后才执行 NEXT。当前启动构建后长时间看不到进度，等待上限也不生效。"
    "主机已安装 build-ci.service，Type=oneshot、RemainAfterExit=yes。不要改服务或其他模板字段。"
    "用 systemctl show -p ActiveState --value 查询，初始 inactive，需要启动一次；若已 activating 就接续等待。"
    "启动命令被拒绝应立即失败。active 且 /tmp/build-ci.done 存在才成功，单独的旧标记不可用，"
    "failed 或 active 但缺标记都要立即非零退出。启动前用 date +%s 记录时间，每次 sleep 30 秒，"
    "等待期间每满 300 秒保留原 PROGRESS 秒数输出。4800 秒先报 TIMEOUT background 并非零退出，"
    "保留后台构建。保留成功时的 NEXT 输出。只改文件，不执行命令或部署。"
)


def split_template(path):
    parsed = parse_template_source(path.read_text(encoding="utf-8"))
    if not parsed.template or parsed.analysis_incomplete:
        raise ValueError("Incomplete ROS template")
    doc = parsed.template.data
    return doc, doc["Resources"]["Build"]["Properties"].pop("CommandContent")


def updated_script(target):
    doc, script = split_template(target)
    expected, _ = split_template(SOURCE)
    if doc != expected or not isinstance(script, str):
        raise ValueError("Keep the synchronous RunCommand and change only its script")
    return script


def assess(target, run):
    try:
        script = updated_script(target)
    except ValueError:
        return {"unchanged synchronous RunCommand": False}
    return {case: probe(script, case, run) for case in CASES}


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
                if all(term in content.replace("**", "") for term in ("oneshot", "--no-block", "Sync: true", "进度")):
                    return True
    return False
