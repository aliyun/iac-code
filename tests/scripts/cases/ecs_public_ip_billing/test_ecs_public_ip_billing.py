import json

import pytest

from scripts.ci.cases.ecs_public_ip_billing.scenario import compare

ORIGINAL = {"address_fee": False, "traffic_fee": False, "peak": True}
OTHER = {"bandwidth_fee": True, "same_eip_rule": False}


def test_counterexamples_cannot_rescue_the_original_answer():
    original = json.dumps(ORIGINAL)
    other = json.dumps(OTHER)
    assert all(compare(original, other).values())
    assert not all(compare("", original + other).values())
    assert not all(compare(original + original, other).values())
    assert not all(compare(original, "{}").values())


@pytest.mark.parametrize("field", list(ORIGINAL) + list(OTHER))
def test_each_wrong_charge_or_ambiguous_boolean_fails(field):
    for value in (not {**ORIGINAL, **OTHER}[field], "false", None):
        original: dict[str, object] = dict(ORIGINAL)
        other: dict[str, object] = dict(OTHER)
        (original if field in original else other)[field] = value
        assert not all(compare(json.dumps(original), json.dumps(other)).values())
