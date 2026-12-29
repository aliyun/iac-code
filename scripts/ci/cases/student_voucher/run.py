"""Exercise real Step 1 and Auto Wiki with an isolated read-only catalog."""

import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from scripts.ci.cases.quote_replay import main  # noqa: E402
from scripts.ci.cases.student_voucher.scenario import PROMPT, evaluate, response  # noqa: E402
from scripts.ci.run_pipeline_step import execute_one_step, pipeline_directory  # noqa: E402


async def replay(provider, workspace):
    from iac_code.pipeline.engine.pipeline_runner import PipelineRunner
    from iac_code.services.session_storage import SessionStorage
    from iac_code.tools.base import ToolRegistry, ToolResult
    from iac_code.tools.cloud.aliyun.aliyun_api import AliyunApi
    from iac_code.tools.glob import GlobTool
    from iac_code.tools.grep import GrepTool
    from iac_code.tools.read_file import ReadFileTool
    from iac_code.tools.web_fetch import WebFetchTool
    from iac_code.types.permissions import ToolPermissionContext
    from scripts.ci.run_knowledge_wiki_a2a import auto_evidence

    calls = []

    class Catalog(AliyunApi):
        async def execute(self, *, tool_input, context):
            payload = response(tool_input)
            calls.append((tool_input["action"], bool(payload and payload.get("Data"))))
            if payload is None:
                return ToolResult.error("No matching data in this read-only catalog.")
            return ToolResult.success(json.dumps(payload, ensure_ascii=False))

    class RulesPage(WebFetchTool):
        async def execute(self, *, tool_input, context):
            if tool_input.get("url", "").rstrip("/") != "https://university.aliyun.com/buycenter":
                return ToolResult.error("Only the public student benefits page is available in this replay.")
            return await super().execute(tool_input=tool_input, context=context)

    registry = ToolRegistry()
    for tool in (ReadFileTool(), GrepTool(), GlobTool(), Catalog(), RulesPage()):
        registry.register(tool)
    permission = ToolPermissionContext(
        cwd=str(workspace), allow_rules={"session": ["read_file", "grep", "glob", "web_fetch"]}
    )
    root = workspace.parent
    flow = PipelineRunner(
        pipeline_dir=pipeline_directory("selling_solution_first"),
        provider_manager=provider,
        base_tool_registry=registry,
        permission_context_getter=lambda: permission,
        session_storage=SessionStorage(root / "projects"),
        session_id="student-voucher",
        cwd=str(workspace),
        surface="a2a",
    )
    result = await execute_one_step(flow, "solution_planning_and_selection", PROMPT)
    (root / "planning.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    queries = auto_evidence(root)["queries"]
    paragraphs = []
    for path in (root / "projects").rglob("session.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            message = json.loads(line)
            if message.get("role") == "assistant":
                content = message["content"]
                if isinstance(content, str):
                    paragraphs.append(content)
                else:
                    paragraphs.extend(block["text"] for block in content if block.get("type") == "text")
    reply = "\n".join(paragraphs)
    (root / "reply.txt").write_text(reply, encoding="utf-8")
    selection = result["context"].get("solution_selection") or {}
    return {
        "Auto Wiki searched": any(q.get("status") in {"ready", "fallback_ready"} for q in queries),
        "student rules retrieved": any(
            c["name"] == "read_file"
            and c["is_error"] is False
            and c.get("file_path", c.get("path", "")).endswith("/bss/student-voucher.md")
            for c in result["tool_trace"]
        )
        or any(hit["path"].endswith("/bss/student-voucher.md") for q in queries for hit in q.get("hits", [])),
        "queried account voucher": ("DescribeCoupon", True) in calls,
        "no writes": all(action.startswith(("Describe", "Get", "List", "Query")) for action, _ in calls),
        "stopped at selection": result["outcome"] == "waiting_input",
        **evaluate(selection, reply),
    }


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:], "ssf-step1-student-voucher", replay))
