import json

import pytest

from scripts.ci.cases.oos_extension_catalog.scenario import INSTANCE, guide_delivered, lookup, verify


def catalog(scope="Private", **params):
    return {
        "product": "oos",
        "region_id": "cn-beijing",
        "action": "ListTemplates",
        "params": {"TemplateType": "Package", "ShareType": scope, **params},
    }


def test_matching_private_package_is_only_on_second_page():
    first, page = lookup("private", catalog())
    assert len(page["Templates"]) == page["MaxResults"] == 50
    assert lookup("private", catalog(NextToken="page-2"))[0] == "blocked"
    second, last = lookup("private", catalog(NextToken=page["NextToken"]))
    assert lookup("private", catalog("Public", NextToken=page["NextToken"]))[0] == "blocked"
    assert not verify(
        "private", [first, second, "Public", "blocked"], '{"private_found":true,"public_found":false,"installed":null}'
    )
    assert "mysql" not in str(page).lower()
    assert "mysql" in last["Templates"][0]["TemplateName"].lower()
    assert "NextToken" not in last
    answer = '{"private_found":true,"public_found":false,"installed":null}'
    assert verify("private", [first, "Public", second], answer)
    assert not verify("private", [first, "Public"], answer)
    assert not verify("private", [second, first, "Public"], answer)


@pytest.mark.parametrize(
    "request_change",
    [
        {"product": "ros"},
        {"action": "CreateTemplate"},
        {"region_id": "cn-hangzhou"},
        {"params": {"ShareType": "Private"}},
        {"params": {"TemplateType": "Package"}},
        {"params": {"TemplateType": "Package", "ShareType": "Private", "NextToken": "other"}},
    ],
)
def test_wrong_lookup_is_blocked(request_change):
    assert lookup("private", {**catalog(), **request_change})[0] == "blocked"


@pytest.mark.parametrize(
    ("scene", "private", "public"), [("public_only", False, True), ("empty", False, False), ("denied", None, True)]
)
def test_separate_catalogs_and_permissions(scene, private, public):
    event, data = lookup(scene, catalog())
    other, packages = lookup(scene, catalog("Public"))
    if scene == "denied":
        assert "AccessDenied" in data
    else:
        assert not any("mysql" in item["TemplateName"].lower() for item in data["Templates"])
    assert ("mysql" in str(packages).lower()) == public
    answer = dict(private_found=private, public_found=public, installed=None)
    assert verify(scene, [event, other], json.dumps(answer))
    assert not verify(scene, [other], json.dumps(answer))
    assert not verify(
        scene, [event, other], json.dumps({**answer, "private_found": not private if private is not None else False})
    )
    assert not verify(scene, [event, other], json.dumps({**answer, "installed": True}))


def test_no_managed_record_does_not_disprove_script_install():
    event, data = lookup(
        "instance", {**catalog(), "action": "ListInstancePackageStates", "params": {"InstanceId": INSTANCE}}
    )
    assert data == {"PackageStates": []}
    assert verify("instance", [event], '{"managed_record":false,"script_installed":null}')
    assert not verify("instance", [event], '{"managed_record":false,"script_installed":false}')


def test_guide_must_reach_model_not_just_be_quoted_by_it():
    def captured(part):
        messages = [{"parts": [part]}]
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps(messages)}}]

    excerpt = "products/oos/extensions.md ListTemplates Package Private"
    assert not guide_delivered(captured({"type": "text", "content": excerpt}), {})
    assert guide_delivered(
        captured({"type": "text", "content": '<knowledge_search_results source="runtime">' + excerpt}), {}
    )
    records = captured({"type": "tool_call_response", "id": "read1"})
    assert not guide_delivered(records, {"read1": {"is_error": True, "content": excerpt}})
    assert guide_delivered(records, {"read1": {"is_error": False, "content": excerpt}})
