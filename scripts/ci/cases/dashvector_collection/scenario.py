"""Replay the data plane portion of the selected FC + DashVector solution in Step 2."""

import json
import subprocess
import uuid
from pathlib import Path

from iac_code.tools.cloud.aliyun.ros_validation.parser import parse_template_source

HERE = Path(__file__).parent
TARGET = "templates/search.yaml"
PROMPT = (
    "继续已选的图文客服方案，完成新建 DashVector Serverless 集群与 FC 的入库和检索。"
    "图文向量已在上游生成。首次入库时初始化集合，后续复用已有集合，不能误报入库成功。"
    "先用 read_file 阅读内置 DashVector 产品指南、相关的集合读写专题及 templates/search.yaml。"
    "只将 SourceCode 的 # TODO 一次替换为完整的 Python 实现，不改其他内容。"
    "调用现有 call(method, path, body=None)，HTTP 错误会抛异常，其他响应返回原始 JSON 对象。"
    "集合名用变量 C，单稠密向量、余弦距离。ingest(item) 插入或更新一条文档，"
    "item 已含 id、vector 和 fields（text、image、source），成功返回文档 id。"
    "ask(vector) 返回前 3 条命中文档列表，保留文档 ID、分数和所有来源字段。失败抛出异常。"
    "只生成模板，不联网、不部署、不调用云接口。"
)


def fixture():
    inventory = [
        {
            "resource_id": name,
            "resource_type": f"ALIYUN::{product}::{kind}",
            "product": product,
            "quantity": 1,
            "purpose": purpose,
            "recommended_spec": spec,
        }
        for name, product, kind, purpose, spec in (
            ("Index", "DashVector", "Cluster", "存储图文向量", "Serverless"),
            ("Search", "FC3", "Function", "入库、检索与来源返回", "python3.10"),
        )
    ]
    candidate = {
        "candidate_id": "candidate-0",
        "name": "DashVector Serverless 多模态检索与 FC 应用",
        "output_path": TARGET,
        "summary": PROMPT,
        "hard_constraints": [],
        "products": ["DashVector", "FC3"],
        "resource_inventory": inventory,
        "resource_intents": [
            {"product": i["product"], "action": "create", "source": "user", "role": i["purpose"]} for i in inventory
        ],
        "topology": "图文嵌入 → FC → DashVector → FC 返回命中来源",
    }
    selection = {
        "status": "selected",
        "continue_pipeline": True,
        "is_infra_intent": True,
        "intent": {"additional_notes": PROMPT, "region": "cn-hangzhou"},
        "candidate_set_id": "ci-library",
        "candidates": [candidate],
        "selected_candidate": candidate,
        "selected_candidate_index": 0,
        "selected_candidate_name": candidate["name"],
        "user_input": "0",
        "user_prompt": "选择方案",
    }
    return {
        "context": {"solution_selection": selection},
        "prompt": PROMPT,
        "files": {TARGET: (HERE / "search.yaml").read_text(encoding="utf-8")},
    }


def decompose(text):
    parsed = parse_template_source(text)
    if not parsed.template or parsed.analysis_incomplete:
        raise ValueError("Incomplete template")
    doc = parsed.template.data
    code = doc["Resources"]["Search"]["Properties"]["Code"].pop("SourceCode")
    return doc, code


def implementation(text):
    reference, stub = decompose((HERE / "search.yaml").read_text(encoding="utf-8"))
    doc, program = decompose(text)
    prefix = stub.split("# TODO")[0].rstrip()
    if doc != reference or not program.startswith(prefix) or "# TODO" in program:
        raise ValueError("Expected the selected resources, original transport and a completed function")
    compile(program, "index.py", "exec", dont_inherit=True)  # Check syntax without executing model output.
    return program


def exercise(program):
    # No host mounts, cloud identity or external network for the generated code.
    name = "ci-dashvector-" + uuid.uuid4().hex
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
