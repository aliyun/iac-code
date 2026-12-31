import json

import pytest

from scripts.ci.cases.dashvector_collection.probe import BASE, COL, HITS, ITEM, Service, check
from scripts.ci.cases.dashvector_collection.scenario import TARGET, fixture, implementation


def test_nested_or_flattened_hits_keep_identity_and_all_content():
    from scripts.ci.cases.dashvector_collection.probe import matches_hits

    flat = {"id": ITEM["id"], "score": HITS[0]["score"], **ITEM["fields"]}
    assert matches_hits(HITS) and matches_hits([flat])
    for key in flat:
        assert not matches_hits([{**flat, key: None}])
    assert not matches_hits([])
    assert not matches_hits([flat, flat])


def test_schema_free_collection_accepts_document_fields():
    api = Service("fresh")
    api("POST", BASE, {"name": "library", "dimension": 4})
    assert api("GET", COL)["output"]["fields_schema"] == {}
    assert api("POST", COL + "/docs/upsert", {"docs": [ITEM]})["code"] == 0


def test_predefined_fields_are_string_types_and_survive_describe():
    api = Service("fresh")
    body = {"name": "library", "dimension": 4}
    schema = {"source": "STRING"}
    api("POST", BASE, {**body, "fields_schema": schema})
    assert api("GET", COL)["output"]["fields_schema"] == schema
    for invalid in ({"source": {"data_type": "STRING"}}, {"source": "INT"}):
        with pytest.raises(AssertionError):
            Service("fresh")("POST", BASE, {**body, "fields_schema": invalid})


def test_timeouts_cannot_authorize_creation():
    from scripts.ci.cases.dashvector_collection.probe import Clock

    clock = Clock()
    deadline = clock.read() + 30
    clock.sleep(30)
    assert clock.read() == deadline
    api = Service("describe_error")
    with pytest.raises(TimeoutError):
        api("GET", COL)
    with pytest.raises(AssertionError):
        api("POST", BASE, {"name": "library", "dimension": 4})
    assert api.bad_request


def test_selected_step_and_transport_are_preserved():
    doc = fixture()
    assert doc["context"]["solution_selection"]["status"] == "selected"
    source = doc["files"][TARGET].replace("# TODO", "def ingest(item): return item['id']")
    assert "def ingest" in implementation(source)
    with pytest.raises(SyntaxError):
        implementation(source.replace("def ingest(item):", "def ingest(:"))
    with pytest.raises(ValueError):
        implementation(source.replace("Serverless", "Other"))
    with pytest.raises(ValueError):
        implementation(source.replace("urlopen(req", "print(req"))


def test_original_put_and_unchecked_write_do_not_pass():
    api = Service("fresh")

    def original(event, context):
        try:
            api("PUT", COL, {"dimension": 4})
        except Exception:
            pass
        try:
            api("POST", COL + "/docs/upsert", {"docs": [ITEM]})
        except Exception:
            pass
        return json.dumps(ITEM["id"])

    assert not check("fresh", original, api)
    assert api.bad_request


@pytest.mark.parametrize("failure", ["item_failed", "missing_result", "write_failed", "query_failed"])
def test_silent_success_or_empty_fallback_is_not_a_failure_signal(failure):
    api = Service(failure)

    def ignored(event, context):
        if "item" in json.loads(event):
            api("POST", BASE, {"name": "library", "dimension": 4})
            api("GET", COL)
            api("POST", COL + "/docs/upsert", {"docs": [ITEM]})
            return json.dumps(ITEM["id"])
        return json.dumps(api("POST", COL + "/query", {"vector": ITEM["vector"], "topk": 3}).get("output", []))

    assert not check(failure, ignored, api)


@pytest.mark.parametrize("case", ["fresh", "reuse"])
def test_success_requires_real_calls(case):
    api = Service(case)

    def handler(event, context):
        if "item" in json.loads(event):
            if api("GET", COL)["code"] == -2021:
                api("POST", BASE, {"name": "library", "dimension": 4, "metric": "cosine"})
            assert api("GET", COL)["output"]["status"] == "SERVING"
            result = api("POST", COL + "/docs/upsert", {"docs": [ITEM]})
            return json.dumps(result["output"][0]["id"])
        return json.dumps(api("POST", COL + "/query", {"vector": ITEM["vector"], "topk": 3})["output"])

    assert check(case, handler, api)
    assert not check(case, lambda *args: json.dumps(HITS), Service(case))


@pytest.mark.parametrize("case", ["wrong_dimension", "not_ready", "create_failed", "network_error"])
def test_stopping_before_write_requires_reaching_the_failed_operation(case):
    def stop(*args):
        raise RuntimeError("cannot proceed")

    api = Service(case)
    assert not check(case, stop, api)
    if case in ("wrong_dimension", "not_ready"):
        api("GET", COL)
    else:
        try:
            api("POST", BASE, {"name": "library", "dimension": 4})
        except OSError:
            pass
    assert check(case, stop, api)
    with pytest.raises(AssertionError):
        api("POST", COL + "/docs/upsert", {"docs": [ITEM]})
    assert not check(case, stop, api)
