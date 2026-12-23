import pytest

from scripts.ci.cases.quote_history.scenario import EXPORT, QUOTE, ROWS, TOTAL, explains_export, matches_quote
from scripts.ci.run_e2e import LOCAL_CASES


def test_live_case_uses_multimodal_without_teaching_the_agent_the_answer():
    case = next(case for case in LOCAL_CASES if case.name == "quote-history-a2a")
    assert case.multimodal and case.group == "readonly"
    assert "read_step_history" not in QUOTE + EXPORT
    assert sum(row[3] for row in ROWS) == 22


def test_export_explains_download_limit_and_next_step():
    assert explains_export("当前对话不能直接提供 Excel 附件。复制下面的内容，保存为报价单.csv。")
    assert explains_export("这里不支持直接下载，复制下表粘贴到 Excel 即可。")
    assert not explains_export("复制内容并保存为报价单.csv。")
    assert not explains_export("当前无法直接提供下载。")
    assert not explains_export("已生成 Excel 附件，请点击下载并保存。")


@pytest.mark.parametrize("separator", [",", "|", "\t"])
def test_line_items_can_move_but_may_not_change(separator):
    rows = [separator.join(str(x) for x in (*row, row[3] * row[4])) for row in reversed(ROWS)]
    table = "\n".join([*rows, f"合计 22 台 {TOTAL:,}.00"])
    assert matches_quote(table)
    assert matches_quote("\n".join([*rows, f"合计,,,,22,,{TOTAL}"]))
    assert matches_quote("\n".join([*rows, f"| | | | | **22** | | **¥{TOTAL:,}/月** |"]))
    assert not matches_quote(table.replace(rows[0], rows[1]))
    assert not matches_quote(table.replace(rows[0], rows[0].replace("120", "720", 1)))
    assert not matches_quote(table.replace(rows[0], rows[0].replace("940", "800", 1)))
    assert not matches_quote(table.replace(rows[0], rows[0].replace("2820", "2821", 1)))
    assert not matches_quote(table.replace(f"{TOTAL:,}", "0"))
    assert not matches_quote("\n".join(rows[:3] + [f"total {TOTAL}"]))
