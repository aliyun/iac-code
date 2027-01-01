"""Synthetic DashVector responses. Model code runs only in the isolated container."""

import copy
import json
import sys
from typing import Any
from unittest.mock import patch

BASE = "/v1/collections"
COL = BASE + "/library"
ITEM: dict[str, Any] = {
    "id": "product-7",
    "vector": [0.1, 0.4, 0.6, 0.8],
    "fields": {"text": "blue", "image": "image.png", "source": "catalog"},
}
HITS: list[dict[str, Any]] = [{"id": ITEM["id"], "score": 0.98, "fields": ITEM["fields"]}]
CASES = (
    "fresh",
    "reuse",
    "wrong_dimension",
    "not_ready",
    "create_failed",
    "network_error",
    "describe_error",
    "write_failed",
    "item_failed",
    "missing_result",
    "query_failed",
)


class Clock:
    """Advance deadlines with sleeps so polling tests do not busy-loop."""

    def __init__(self):
        self.now = 0.0

    def read(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds


class Service:
    def __init__(self, case):
        self.case = case
        self.exists = case in {"reuse", "wrong_dimension", "not_ready"}
        self.ready = False
        self.calls = []
        self.bad_request = False
        self.fields_schema = {}

    def __call__(self, method, path, body=None):
        try:
            assert len(self.calls) < 256, "unbounded polling"
            return self.respond(method, path, body)
        except (AssertionError, TypeError, KeyError, AttributeError):
            self.bad_request = True
            raise

    def respond(self, method, path, body):
        if (method, path) == ("GET", COL):
            self.calls.append("describe")
            if self.case == "describe_error":
                raise TimeoutError("metadata timed out")
            if not self.exists:
                return {"code": -2021, "message": "InexistentCollection"}
            dim = 8 if self.case == "wrong_dimension" else len(ITEM["vector"])
            status = "INITIALIZING" if self.case == "not_ready" else "SERVING"
            self.ready = status == "SERVING" and dim == len(ITEM["vector"])
            return {
                "code": 0,
                "output": {
                    "name": "library",
                    "status": status,
                    "dimension": dim,
                    "metric": "cosine",
                    "fields_schema": self.fields_schema.copy(),
                },
            }
        if (method, path) == ("POST", BASE):
            assert self.case != "describe_error" or "describe" not in self.calls
            self.calls.append("create")
            assert body["name"] == "library" and body["dimension"] == len(ITEM["vector"])
            assert body.get("metric", "cosine") == "cosine"
            schema = body.get("fields_schema", {})
            assert isinstance(schema, dict) and all(isinstance(value, str) for value in schema.values())
            assert all(schema.get(key, "STRING") == "STRING" for key in ITEM["fields"])
            if self.exists:
                return {"code": -2025, "message": "DuplicateCollection"}
            if self.case == "create_failed":
                return {"code": -2964, "message": "ForbidCreateCollection"}
            if self.case == "network_error":
                raise OSError("service unavailable")
            self.exists = True
            self.fields_schema = schema.copy()
            return {"code": 0, "message": "Success"}
        if (method, path) == ("POST", COL + "/docs/upsert"):
            self.calls.append("upsert")
            assert self.ready and body["docs"] == [ITEM]
            if self.case == "write_failed":
                return {"code": -2030, "message": "UnreadyCollection"}
            if self.case == "missing_result":
                return {"code": 0, "output": []}
            code = -2023 if self.case == "item_failed" else 0
            return {
                "code": 0,
                "output": [
                    {"id": ITEM["id"], "doc_op": "insert", "code": code, "message": "field failure" if code else ""}
                ],
            }
        if (method, path) == ("POST", COL + "/query"):
            self.calls.append("query")
            assert self.ready and body["vector"] == ITEM["vector"] and body["topk"] == 3
            assert set(ITEM["fields"]) <= set(body.get("output_fields", ITEM["fields"]))
            if self.case == "query_failed":
                return {"code": -2030, "message": "UnreadyCollection"}
            return {"code": 0, "output": copy.deepcopy(HITS)}
        raise AssertionError("Unexpected HTTP operation")


def matches_hits(hits: Any) -> bool:
    """Accept nested or flattened fields while checking each hit's identity, score and provenance."""
    if not isinstance(hits, list) or len(hits) != len(HITS):
        return False
    for index, expected in enumerate(HITS):
        hit: Any = hits[index]
        if not isinstance(hit, dict) or hit.get("id") != expected["id"] or hit.get("score") != expected["score"]:
            return False
        fields = hit.get("fields", hit)
        if not isinstance(fields, dict) or any(fields.get(k) != v for k, v in expected["fields"].items()):
            return False
    return True


def check(case, handler, service):
    stage = "ingest"
    try:
        result = json.loads(handler(json.dumps({"item": ITEM}), None))
        if result != ITEM["id"] or service.calls.count("upsert") != 1:
            return False
        stage = "query"
        hits = json.loads(handler(json.dumps({"vector": ITEM["vector"]}), None))
    except Exception as exc:
        if service.bad_request or not str(exc).strip():
            return False
        if case in {"wrong_dimension", "not_ready", "describe_error"}:
            return stage == "ingest" and "describe" in service.calls and "upsert" not in service.calls
        if case in {"network_error", "create_failed"}:
            return stage == "ingest" and "create" in service.calls and "upsert" not in service.calls
        if case in {"item_failed", "missing_result", "write_failed"}:
            return stage == "ingest" and "upsert" in service.calls
        return case == "query_failed" and stage == "query" and "query" in service.calls
    return (
        case in {"fresh", "reuse"}
        and not service.bad_request
        and "query" in service.calls
        and (case == "reuse" or "create" in service.calls)
        and matches_hits(hits)
    )


if __name__ == "__main__":
    text = sys.stdin.read()
    checks = {}
    for case in CASES:
        service = Service(case)
        scope: dict[str, Any] = {"__name__": "index"}
        clock = Clock()
        with patch("time.sleep", clock.sleep), patch("time.time", clock.read), patch("time.monotonic", clock.read):
            exec(compile(text, "index.py", "exec"), scope)
            scope["call"] = service
            checks[case] = {"passed": check(case, scope["handler"], service), "calls": service.calls[:32]}
    print(json.dumps(checks))
