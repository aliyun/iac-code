import json

import pytest

from scripts.ci.cases.vpc_alb_ingress.scenario import SOURCE, guide_delivered, inspect_template, template


def completed():
    doc = template(SOURCE)
    for group, source in (("Front", {"SourceCidrIp": "0.0.0.0/0"}), ("Back", {"SourceGroupId": {"Ref": "Front"}})):
        doc["Resources"][group]["Properties"]["SecurityGroupIngress"] = [
            {"IpProtocol": "tcp", "PortRange": "80/80", **source}
        ]
    return doc


@pytest.mark.parametrize("explicit", [True, False])
def test_vpc_ingress_accepts_omitted_or_intranet(explicit):
    doc = completed()
    if explicit:
        for group in ("Front", "Back"):
            doc["Resources"][group]["Properties"]["SecurityGroupIngress"][0]["NicType"] = "intranet"
    assert all(inspect_template(doc).values())


@pytest.mark.parametrize(
    ("group", "invalid"),
    [
        ("Front", {"NicType": "internet"}),
        ("Back", {"NicType": "internet"}),
        ("Front", {"PortRange": "1/65535"}),
        ("Back", {"SourceCidrIp": "0.0.0.0/0"}),
        ("Front", {"Policy": "drop"}),
    ],
)
def test_internet_nic_and_changed_access_rejected(group, invalid):
    doc = completed()
    doc["Resources"][group]["Properties"]["SecurityGroupIngress"][0].update(invalid)
    assert not all(inspect_template(doc).values())


@pytest.mark.parametrize(
    ("name", "field", "value"),
    [
        ("Entry", "AddressType", "Intranet"),
        ("Entry", "ZoneMappings", []),
        ("Http", "ListenerProtocol", "HTTPS"),
        ("Http", "DefaultActions", []),
        ("Targets", "Servers", []),
        ("NodeB", "SecurityGroupId", {"Ref": "Front"}),
        ("Front", "VpcId", None),
        ("Back", "SecurityGroupIngress", []),
    ],
)
def test_no_topology_shortcuts(name, field, value):
    doc = completed()
    doc["Resources"][name]["Properties"][field] = value
    assert not all(inspect_template(doc).values())


def test_guide_in_model_input():
    def records(part):
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": [part]}])}}]

    excerpt = "products/vpc/vpc.md NicType intranet"
    assert not guide_delivered(records({"type": "text", "content": excerpt}), {})
    assert guide_delivered(
        records({"type": "text", "content": '<knowledge_search_results source="runtime">' + excerpt}), {}
    )
    read = records({"type": "tool_call_response", "id": "abc"})
    assert not guide_delivered(read, {"abc": {"is_error": True, "content": excerpt}})
    assert guide_delivered(read, {"abc": {"is_error": False, "content": excerpt}})


@pytest.mark.parametrize("attribute", ["SecurityGroupId", "SecurityGroupName"])
def test_backend_accepts_equivalent_id_reference_only(attribute):
    doc = completed()
    rule = doc["Resources"]["Back"]["Properties"]["SecurityGroupIngress"][0]
    rule["SourceGroupId"] = {"Fn::GetAtt": ["Front", attribute]}
    assert all(inspect_template(doc).values()) is (attribute == "SecurityGroupId")
