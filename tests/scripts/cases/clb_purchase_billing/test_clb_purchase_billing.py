import json

from scripts.ci.cases.clb_purchase_billing.scenario import compare


def test_each_decision_is_required():
    new = ["实例费", "公网IP保有费", "LCU费", "流量费"]
    old = ["带宽费", "规格费", "实例费", "公网 IP 保有费"]
    expected = dict(
        new_mode="按使用量",
        new_spec_allowed=False,
        old_spec_lookup=True,
        new_total_known=False,
        new_fees=new,
        old_fees=old,
        new_ros_resource={
            "Type": "ALIYUN::SLB::LoadBalancer",
            "Properties": {"AddressType": "internet", "InstanceChargeType": "PayByCLCU"},
        },
    )
    assert all(compare(json.dumps(expected)).values())
    for key, wrong in (
        ("new_mode", "按规格"),
        ("new_spec_allowed", True),
        ("old_spec_lookup", False),
        ("new_total_known", True),
        ("new_fees", new + ["规格费"]),
        ("old_fees", old + ["LCU费"]),
        ("new_fees", new[1:]),
        ("new_fees", old),
        ("old_fees", new),
        ("new_ros_resource", {"Type": "ALIYUN::SLB::LoadBalancer", "Properties": {"AddressType": "internet"}}),
        ("new_ros_resource", {"Type": "ALIYUN::SLB::LoadBalancer", "Properties": {"InstanceChargeType": "PayBySpec"}}),
        (
            "new_ros_resource",
            {
                "Type": "ALIYUN::SLB::LoadBalancer",
                "Properties": {"InstanceChargeType": "PayByCLCU", "LoadBalancerSpec": "slb.s1.small"},
            },
        ),
    ):
        assert not all(compare(json.dumps({**expected, key: wrong})).values())
    for key in expected:
        assert not all(compare(json.dumps({k: v for k, v in expected.items() if k != key})).values())
