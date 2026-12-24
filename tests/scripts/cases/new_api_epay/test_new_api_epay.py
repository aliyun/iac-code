import pytest

from scripts.ci.cases.new_api_epay.scenario import NOTIFY, ORDER, assess, simulate


def candidate():
    return {
        "resource_inventory": [
            {"purpose": f"下单 https://pay.example.com{ORDER}"},
            {"recommended_spec": f"充值通知 https://api.example.com{NOTIFY}"},
        ],
        "topology_graph": {
            "nodes": [{"id": "a", "label": "New-API"}, {"id": "b", "label": "BEpusdt"}],
            "edges": [
                {"source": "a", "target": "b", "label": ORDER},
                {"source": "b", "target": "a", "label": "GET " + NOTIFY},
            ],
        },
    }


def test_valid_plan():
    assert all(assess(candidate()).values())


@pytest.mark.parametrize(
    "url",
    [
        "https://pay.example.com/pay/notify",
        "https://pay.example.com" + NOTIFY,
        "https://api.example.com" + NOTIFY + NOTIFY,
        "https://api.example.com/usage-logs",
    ],
)
def test_wrong_notification_receiver_or_path(url):
    d = candidate()
    d["resource_inventory"][1]["recommended_spec"] = url
    assert not assess(d)["notification reaches handler"]


def test_wrong_direction_even_with_valid_merchant_url():
    d = candidate()
    d["topology_graph"]["edges"][1].update(source="a", target="b")
    assert not assess(d)["notification direction"]
    assert not assess(d)["no notification to gateway"]


def test_gateway_method_not_inferred_from_merchant_capabilities():
    d = candidate()
    d["topology_graph"]["edges"][1]["label"] = "POST " + NOTIFY
    assert not assess(d)["gateway sends GET"]


def test_pay_prefix_does_not_own_merchant_callbacks():
    d = candidate()
    d["topology_graph"]["edges"].append({"source": "proxy", "target": "b", "label": "/pay 与回调"})
    assert not assess(d)["no notification to gateway"]


def test_equivalent_proxy_rewrite_requires_correct_upstream():
    key = ("api.example.com", "/pay/order")
    url = "https://api.example.com/pay/order"
    assert simulate(url, rewrites={key: ("gateway", ORDER)}) == "gateway"
    assert simulate(url, rewrites={key: ("merchant", ORDER)}) is None
    assert simulate(url) is None
