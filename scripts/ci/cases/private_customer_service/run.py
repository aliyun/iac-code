"""Exercise the selected customer-service solution up to confirmation, never creation."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from scripts.ci import run_pipeline_step  # noqa: E402
from scripts.ci.cases.private_customer_service.scenario import TARGET, checks, fixture  # noqa: E402
from scripts.ci.run_knowledge_wiki_a2a import auto_evidence  # noqa: E402
from scripts.ci.script_review import review_script  # noqa: E402

CASE = "ssf-step2-private-customer-service"


async def execute(args):
    root = args.run_dir
    args.context_file = root / "fixture.json"
    args.context_file.write_text(json.dumps(fixture(), ensure_ascii=False), encoding="utf-8")
    args.pipeline, args.step = "selling_solution_first", "materialize_selected_candidate"
    args.surface, args.prompt, args.expect_outcome = "a2a", None, "waiting_input"
    execution = await asyncio.wait_for(run_pipeline_step.run(args), timeout=1200)
    result = json.loads((root / "step-result.json").read_text(encoding="utf-8"))
    template = root / "workspace" / TARGET
    verified = {
        "only Step 2 executed": execution["status"] == "passed",
        "selected template written": template.is_file(),
        **checks(result, auto_evidence(root)["queries"]),
    }
    if all(verified.values()):
        # Trace the generated application without executing untrusted code or provisioning a GPU.
        verified.update(
            await review_script(
                root,
                template.read_text(encoding="utf-8"),
                "私有化智能客服，单机 GPU 推理、知识库向量检索和对外问答。只核对模板里的实际实现，"
                "不要求有真实业务资料、GPU 库存或部署记录。仅有资源描述、目录或输出地址不算实现。",
                {
                    "inference": "初始化能启动本地推理服务并加载所选 32B 级模型，接受等价的预装方式。",
                    "retrieval": "有可执行的资料导入或建索引路径，能持久化向量，访客问答凭证不能直接写入知识库。",
                    "answer": "客服入口接到提问后检索该索引，将命中的内容和问题交给本地模型并返回答案。",
                },
            )
        )
    return {
        **execution,
        "scenario": CASE,
        "checks": verified,
        "status": "passed" if all(verified.values()) else "failed",
    }


def main(argv):
    if "--execute" not in argv:
        from scripts.ci import run_e2e

        return run_e2e.main(["--case", CASE, *argv])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--run-dir", type=Path, required=True)
    parser.add_argument("--provider")
    parser.add_argument("--model")
    parser.add_argument("--allow-real-cloud", action="store_true", required=True)
    args = parser.parse_args(argv)
    args.run_dir = args.run_dir.resolve()
    start = time.monotonic()
    try:
        summary = asyncio.run(execute(args))
    except Exception:
        (args.run_dir / "error.txt").write_text(traceback.format_exc(limit=12), encoding="utf-8")
        summary = {
            "scenario": CASE,
            "status": "failed",
            "cleanup_status": "not-needed",
            "checks": {"Step 2 execution completed": False},
        }
    summary["duration_seconds"] = round(time.monotonic() - start, 2)
    (args.run_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary))
    return int(summary["status"] != "passed")


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
