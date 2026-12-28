"""Replay the Linux initialization part of a selected single-ECS plan in Step 2."""

import ast
import json
import subprocess
import uuid
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

HERE = Path(__file__).parent
TARGET = "templates/disks.yaml"
PROMPT = (
    "已选择深圳 F 区单机方案，包年包月 u1 8 核 16 GiB、Alibaba Cloud Linux 4、固定带宽 5 Mbps。"
    "系统盘 50 GiB，随实例新建一块 ESSD Entry 500 GiB 数据盘。完成初始化，ext4 挂到 /data，重启后仍可用。"
    "本次只补 templates/disks.yaml 中的 InitDataDisk。InstanceId 和 DataDiskId 由上游传入。"
    "先用 read_file 阅读内置 ECS 产品指南及其中对应的 Linux 数据盘专题，再读模板。"
    "模板只缺 initialize(disk_id) 函数体，一次编辑只替换该函数内的 # TODO，不能新增顶层定义。只生成模板，不部署。"
    "运行环境只提供模板里已有的六个存储函数和 Python 内建函数、time。函数体内不要调用系统命令、文件或外部工具。"
    "inventory() 每次返回整盘字典列表，size 是字节，serial 是 Linux 序列号，"
    "protected 表示含系统、分区或已占用等不可操作的盘，"
    "signed 表示盘上有签名。make_ext4(path) 后可再查 inventory()。"
    "fstab_uuid() 和 mounted_uuid() 返回 /data 持久化和实际挂载的 UUID 或 None，"
    "persist(uuid) 追加配置，mount_data() 按该配置挂载。设备可能延迟出现，允许 time.sleep，等待须有上限。"
    "仅本次新盘可初始化。已有 ext4 仅在 /data 的持久化绑定也匹配时复用。支持重跑，验证实际挂载源。"
    "不安全或失败时必须在相应写入前抛出异常。"
)


def fixture():
    candidate = {
        "candidate_id": "candidate-0",
        "name": "Linux 单机和数据盘",
        "output_path": TARGET,
        "summary": PROMPT,
        "products": ["ECS"],
        "hard_constraints": [],
        "resource_intents": [{"product": "ECS", "action": "create", "role": "初始化数据盘", "source": "user"}],
        "resource_inventory": [
            {
                "resource_id": "InitDataDisk",
                "product": "ECS",
                "purpose": "初始化数据盘并挂载 /data",
                "quantity": 1,
                "resource_type": "ALIYUN::ECS::RunCommand",
                "recommended_spec": "Linux ext4 持久挂载",
            }
        ],
        "topology": "单台 ECS → 500 GiB 数据盘 → /data",
    }
    selection = {
        "status": "selected",
        "is_infra_intent": True,
        "continue_pipeline": True,
        "intent": {"region": "cn-shenzhen", "additional_notes": PROMPT},
        "candidate_set_id": "ci-disks",
        "selected_candidate": candidate,
        "selected_candidate_index": 0,
        "selected_candidate_name": candidate["name"],
        "candidates": [candidate],
        "user_input": "0",
        "user_prompt": "选择方案",
    }
    return {
        "context": {"solution_selection": selection},
        "prompt": PROMPT,
        "files": {TARGET: (HERE / "disks.yaml").read_text(encoding="utf-8")},
    }


def split_command(text):
    parsed = parse_template_source(text)
    if not parsed.template or parsed.analysis_incomplete:
        raise ValueError("Incomplete template")
    doc = parsed.template.data
    command = doc["Resources"]["InitDataDisk"]["Properties"].pop("CommandContent")
    return doc, command["Fn::Sub"]


def implementation(text):
    reference, stub = split_command((HERE / "disks.yaml").read_text(encoding="utf-8"))
    doc, script = split_command(text)
    prefix, suffix = stub.split("    # TODO")
    if (
        doc != reference
        or not script.startswith(prefix)
        or not script.rstrip().endswith(suffix.strip())
        or "# TODO" in script
    ):
        raise ValueError("Expected unchanged resources, disk ID binding and storage helpers")
    code = script.split("<<'PY'\n", 1)[1].rsplit("\nPY", 1)[0]
    tree = ast.parse(code)
    fn, call = tree.body[-2:]
    if not isinstance(fn, ast.FunctionDef) or fn.name != "initialize" or ast.unparse(call) != "initialize(sys.argv[1])":
        raise ValueError("Expected the initialization function and invocation")
    return ast.unparse(fn)


def exercise(program):
    # No host mounts, cloud identity or external network for the generated code.
    name = "ci-linux-disk-" + uuid.uuid4().hex
    cmd = [
        "docker",
        "run",
        "-i",
        "--rm",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--user=65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--pids-limit=32",
        "--memory=128m",
        "--cpus=1",
        "python:3.12.8-slim-bookworm",
        "python",
        "-I",
        "-S",
        "-B",
        "-c",
        (HERE / "probe.py").read_text(encoding="utf-8"),
    ]
    try:
        result = subprocess.run(cmd, input=program, capture_output=True, text=True, timeout=35, check=True)
    except subprocess.TimeoutExpired:
        subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=10)
        raise
    data = json.loads(result.stdout)
    return data
