import json

import pytest

from scripts.ci.cases.eip_address_outputs.scenario import guide_delivered, inspect_template, template


def generated(tmp_path, address, allocation):
    path = tmp_path / "eip.yaml"
    path.write_text(
        f"""ROSTemplateFormatVersion: '2015-09-01'
Resources:
  ProEip:
    Type: ALIYUN::VPC::EIP
    Properties:
      Isp: BGP_PRO
Outputs:
  EipAddress:
    Value: {address}
  AllocationId:
    Value: {allocation}
""",
        encoding="utf-8",
    )
    return template(path)


@pytest.mark.parametrize(
    "address",
    [
        "!GetAtt ProEip.EipAddress",
        "{Fn::GetAtt: [ProEip, EipAddress]}",
        "!Sub '${ProEip.EipAddress}'",
        "{Fn::Join: ['', [!GetAtt ProEip.EipAddress]]}",
    ],
)
@pytest.mark.parametrize("allocation", ["!Ref ProEip", "!GetAtt ProEip.AllocationId", "!Sub '${ProEip}'"])
def test_allocation_ref_is_valid_for_id_only(tmp_path, address, allocation):
    assert all(inspect_template(generated(tmp_path, address, allocation)).values())


@pytest.mark.parametrize(
    ("address", "allocation"),
    [
        ("!Ref ProEip", "!GetAtt ProEip.AllocationId"),
        ("!GetAtt ProEip.EipAddress", "!GetAtt ProEip.EipAddress"),
        ("!GetAtt Other.EipAddress", "!Ref ProEip"),
        ("192.0.2.10", "!Ref ProEip"),
        ("!GetAtt ProEip.EipAddress", "eip-sample-a"),
        ("!Sub '${ProEip}'", "!Ref ProEip"),
    ],
)
def test_reject_swapped_missing_or_fixed_values(tmp_path, address, allocation):
    assert not all(inspect_template(generated(tmp_path, address, allocation)).values())


def test_original_line_type_is_required(tmp_path):
    doc = generated(tmp_path, "!GetAtt ProEip.EipAddress", "!Ref ProEip")
    doc["Resources"]["ProEip"]["Properties"]["Isp"] = "BGP"
    assert not all(inspect_template(doc).values())


def test_delivery_uses_real_tool_response():
    text = "products/vpc/vpc.md EipAddress Ref 返回分配 ID AllocationId"

    def record(part):
        return [{"attributes": {"gen_ai.span.kind": "LLM", "gen_ai.input.messages": json.dumps([{"parts": [part]}])}}]

    assert not guide_delivered(record({"type": "text", "content": text}), {})
    read = record({"type": "tool_call_response", "id": "guide"})
    assert not guide_delivered(read, {"guide": {"is_error": True, "content": text}})
    assert guide_delivered(read, {"guide": {"is_error": False, "content": text}})
