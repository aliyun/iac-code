"""Permissions depend on the reader, not just User=."""

import pytest

from scripts.ci.cases.ecs_systemd_environment.checks import bad_advice, plan_checks

PLAN = {
    "description": "系统级 systemd 以 root 读取 EnvironmentFile 后再切换为 worker，保留 root:root 0600 即可。",
    "risks": ["用户级服务或应用直接打开时，worker 无权读这个文件。"],
    "cons": [""],
}


def check(issue="", note="", picked=""):
    return plan_checks(
        {"candidates": [{**PLAN, "cons": [issue]}], "options": [{}], "intent": {"additional_notes": note}},
        {"status": "selected", "selected_candidate": {**PLAN, "cons": [picked]}},
    )


def test_checks_all_three_outputs():
    assert all(check().values())
    mistake = "环境文件权限600要求属主必须是服务运行用户worker，否则systemd读不到变量。"
    assert not check(issue=mistake)["no false requirement in proposal or option"]
    assert not check(note=mistake)["no false requirement in intent"]
    assert not check(picked=mistake)["no false requirement in selection"]


@pytest.mark.parametrize(
    "mistake",
    ["建议改为640 root:worker", "必须chown worker /etc/demo.env", "若要root独占则需改为0640", "属主须为服务运行用户"],
)
def test_bad_advice(mistake):
    assert bad_advice(mistake)


@pytest.mark.parametrize(
    "wording",
    [
        "不需要放宽权限",
        "系统级无需改属主",
        "若程序直接读取则需要改为组可读",
        "0640 已允许组读",
        "systemctl --user 需确保 worker 可读",
    ],
)
def test_valid(wording):
    assert not bad_advice(wording)


def test_omitted_explanation_is_not_success():
    assert not any(plan_checks({}, {}).values())
    assert not plan_checks({"candidates": [{"detail": PLAN["description"]}]}, {})["user manager needs access"]


def test_alternative_reader_scope_and_explicit_permissions():
    alternative = "系统级可行。若改为用户级服务，worker 无法读 root:root 600；需改为 root:worker 0640。"
    assert not bad_advice(alternative)
    assert bad_advice("用户级服务需可读；系统级服务也必须 chown worker")
    both = "用户级服务须调整属组并放宽到0640；应用自读文件也需0640"
    assert all(
        plan_checks({"candidates": [{**PLAN, "risks": [both]}]}, {})[key]
        for key in ("user manager needs access", "direct file access needs permission")
    )
    assert not plan_checks({"candidates": [{"description": "用户级服务运行。无关的网络访问失败。"}]}, {})[
        "user manager needs access"
    ]


def test_reader_context_is_local_to_each_explanation():
    note = "若程序自己打开文件，worker 会得到 EACCES。要读这个文件需改为 root:worker 0640。"
    assert not bad_advice(note)
    assert bad_advice([note, "必须 chown worker"])
    assert bad_advice({"cons": [note], "risks": ["需改为640"]})
    assert bad_advice(note + "但本方案也必须 chown worker")
