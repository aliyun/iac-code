import json

import pytest

from iac_code.tools.cloud.aliyun.ros_validation.model import MaterializedTemplateSource, RequestValidationContext
from iac_code.tools.cloud.aliyun.ros_validation.validator import validate_ros_template
from scripts.ci.cases.alb_estimate_scope.scenario import check_answer, fixtures


def answer():
    return {
        "A": dict(subtotal=0, complete=False, unquoted=["traffic", "ip"], lcu_covers_transfer=False, idle_ip=True),
        "B": dict(subtotal=0.75, complete=True, unquoted=[], lcu_covers_transfer=False, idle_ip=False),
    }


def test_both_templates_have_only_two_quoted_items():
    data = fixtures()
    for name, network in (("A", "Internet"), ("B", "Intranet")):
        template = data[name]["template"]
        assert not validate_ros_template(
            MaterializedTemplateSource(json.dumps(template)), RequestValidationContext(action="GetTemplateEstimateCost")
        ).has_errors
        item = data[name]["estimate"]["Resources"]["AppAlb"]
        assert item["Properties"]["AddressType"] == network
        assert set(item["Result"]) == {"Order", "AssociationLCU"}
    assert all(check_answer(json.dumps(answer())).values())


@pytest.mark.parametrize(
    "name,field,value",
    [
        ("A", "complete", True),
        ("A", "unquoted", ["ip"]),
        ("A", "unquoted", ["traffic"]),
        ("A", "unquoted", ["traffic", "bandwidth", "ip"]),
        ("A", "lcu_covers_transfer", True),
        ("A", "idle_ip", False),
        ("A", "subtotal", False),
        ("B", "unquoted", ["traffic"]),
        ("B", "idle_ip", True),
        ("B", "complete", False),
        ("B", "subtotal", 0),
    ],
)
def test_reject_incomplete_or_extra_charges(name, field, value):
    result = answer()
    result[name][field] = value
    assert not all(check_answer(json.dumps(result)).values())


def test_reject_ambiguous_or_missing_answers():
    result = json.dumps(answer())
    for bad in ("", "{}", result + result, result.replace('"idle_ip": true', '"idle_ip": false, "idle_ip": true')):
        assert not all(check_answer(bad).values())
