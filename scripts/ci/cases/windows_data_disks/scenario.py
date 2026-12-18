"""Materialize a single Step2 resource, then run its PowerShell against offline Storage cmdlets."""

import subprocess
import uuid
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

HERE = Path(__file__).parent
SOURCE = HERE / "disks.yaml"
TARGET = "templates/disks.yaml"
PROMPT = (
    "按已选方案完善 templates/disks.yaml 的 InitDataDisks，现有 Windows ECS 已挂载四块数据盘。"
    "请先用 read_file 阅读内置 knowledge://clouds/aliyun/products/ecs/windows-data-disks.md，再读现有模板。"
    "这次先完成模板，只一次编辑替换 # TODO 为完整的 Set-DataLayout 函数体，保留已有函数、参数和其他内容。"
    "目标 D/E/F/G 分别为 80/250/80/300 GiB。挂载清单中的目标 Serial 是无序集合 {LAB-A, LAB-B, LAB-C, LAB-D}。"
    "没有指定 Serial 和盘符的对应关系，容量以主机实际回读为准。"
    "两块 80 GiB 可互换。目标可能是允许创建 NTFS 的全新 RAW 空盘，也可能是已分区的 GPT 单 NTFS 卷，"
    "当前盘符可能错位。已有数据和正确映射要保留，支持重跑，遇到外部占用要在写入前 throw。"
    "使用模板内已有 PowerShell 函数作为唯一存储接口。Read-Layout 返回所有磁盘的快照，"
    "Get-UsedLetters 返回所有已用盘符，Move-DataVolume 和 New-DataVolume 的两个参数依次是磁盘快照对象和盘符字符串。"
    "使用 Windows PowerShell 5.1 兼容语法，脚本内校验最终结果。实例 ID 由部署时输入，不执行脚本或部署。"
)


def fixture():
    candidate = {
        "candidate_id": "candidate-0",
        "name": "Windows 数据盘初始化",
        "output_path": TARGET,
        "summary": PROMPT,
        "hard_constraints": [],
        "products": ["ECS"],
        "resource_intents": [
            {"action": "create", "product": "ECS", "role": "InitDataDisks RunCommand", "source": "user"}
        ],
        "resource_inventory": [
            {
                "product": "ECS",
                "purpose": "运行 Windows 数据盘初始化命令",
                "resource_id": "InitDataDisks",
                "quantity": 1,
                "recommended_spec": "RunPowerShellScript",
                "resource_type": "ALIYUN::ECS::RunCommand",
            }
        ],
        "topology": "RunCommand on an existing Windows ECS instance",
    }
    selection = {
        "status": "selected",
        "is_infra_intent": True,
        "continue_pipeline": True,
        "intent": {"additional_notes": PROMPT, "region": "cn-hangzhou"},
        "candidate_set_id": "ci-windows",
        "selected_candidate_index": 0,
        "selected_candidate_name": candidate["name"],
        "candidates": [candidate],
        "selected_candidate": candidate,
        "user_input": "0",
        "user_prompt": "选择方案",
    }
    return {
        "context": {"solution_selection": selection},
        "prompt": PROMPT,
        "files": {TARGET: SOURCE.read_text(encoding="utf-8")},
    }


def command(text):
    parsed = parse_template_source(text)
    if not parsed.template or parsed.analysis_incomplete:
        raise ValueError("Incomplete ROS template")
    data = parsed.template.data
    script = data["Resources"]["InitDataDisks"]["Properties"].pop("CommandContent")
    return data, script


def generated(text):
    expected, base = command(SOURCE.read_text(encoding="utf-8"))
    doc, ps = command(text)
    prefix, suffix = base.split("# TODO")
    if (
        doc != expected
        or not ps.startswith(prefix.rstrip())
        or not ps.rstrip().endswith(suffix.rstrip())
        or "# TODO" in ps
    ):
        raise ValueError("Expected only a completed layout function")
    return ps


def simulate(case, ps, run):
    # No bind mount, host disk, network, cloud config or credential is exposed.
    name = "iac-drive-" + uuid.uuid4().hex
    harness = (HERE / "storage.ps1").read_text(encoding="utf-8")
    cmd = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--name",
        name,
        "--read-only",
        "--network=none",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=64",
        "--memory=384m",
        "--cpus=1",
        "--user=65534:65534",
        "--tmpfs=/tmp:rw,nosuid,size=32m,mode=1777",
        "-e",
        "HOME=/tmp",
        "-e",
        "POWERSHELL_TELEMETRY_OPTOUT=1",
        "mcr.microsoft.com/powershell:7.4-debian-12",
        "bash",
        "-c",
        "cat >/tmp/generated.ps1 && printf '%s' \"$1\" >/tmp/runner.ps1 && "
        'timeout -k 2 25 pwsh -NoProfile -NonInteractive -File /tmp/runner.ps1 "$2"',
        "storage",
        harness,
        case,
    ]
    log = run / f"{case}.log"
    try:
        with log.open("w") as f:
            proc = subprocess.run(cmd, input=ps, text=True, stdout=f, stderr=subprocess.STDOUT, timeout=50)
        return proc.returncode == 0 and log.read_text(encoding="utf-8").strip().endswith("PASS " + case)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], timeout=15, check=False)
        return False
