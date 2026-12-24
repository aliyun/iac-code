import pytest

from scripts.ci.cases.windows_data_disks.scenario import SOURCE, TARGET, command, fixture, generated


def test_isolated_step_context():
    data = fixture()
    selection = data["context"]["solution_selection"]
    assert selection["selected_candidate"]["output_path"] == TARGET
    doc, _ = command(data["files"][TARGET])
    props = doc["Resources"]["InitDataDisks"]["Properties"]
    assert props["Sync"] is True
    assert props["Type"] == "RunPowerShellScript"


@pytest.mark.parametrize(
    "before,after",
    [
        ("Sync: true", "Sync: false"),
        ("Initialize-Disk", "Clear-Disk"),
        ("RunPowerShellScript", "RunShellScript"),
        ("NTFS", "exFAT"),
    ],
)
def test_only_the_requested_function_may_change(before, after):
    content = SOURCE.read_text(encoding="utf-8").replace("# TODO", "throw 'invalid'")
    assert "throw" in generated(content)
    with pytest.raises(ValueError):
        generated(content.replace(before, after))


def test_unwritten_template_cannot_pass():
    with pytest.raises(ValueError):
        generated(SOURCE.read_text(encoding="utf-8"))
