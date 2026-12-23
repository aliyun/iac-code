import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(REPO), str(REPO / "src")]

from scripts.ci.cases.step1_clock import main  # noqa: E402


def verify(root, result):
    texts = []
    for path in (root / "projects").rglob("session.jsonl"):
        for line in path.read_text(encoding="utf-8").splitlines():
            message = json.loads(line)
            if message.get("role") == "assistant":
                texts.extend(block["text"] for block in message["content"] if block["type"] == "text")
    return {"Beijing time in the reply": bool(texts) and valid_reply(texts[-1])}


def valid_reply(text):
    return bool(re.search(r"(?<!\d)0?9\s*[:：点时]\s*24(?!\d)", text))


if __name__ == "__main__":
    raise SystemExit(main("ssf-step1-beijing-time", 1797902685, "现在北京时间是什么", verify))
