"""Positive and negative controls for the disk simulator using local fixtures only."""

import pytest

from scripts.ci.cases.linux_data_disks.probe import CASES, Guest
from scripts.ci.cases.linux_data_disks.scenario import TARGET, fixture, implementation


def test_preserve_bindings_and_invoke_generated_body():
    template = fixture()["files"][TARGET]
    with pytest.raises((SyntaxError, ValueError)):
        implementation(template)
    edited = template.replace("# TODO", "raise RuntimeError('not ready')")
    assert implementation(edited) == "def initialize(disk_id):\n    raise RuntimeError('not ready')"
    for old, new in (("Sync: true", "Sync: false"), ("sys.argv[1]", "'/dev/xvdb'"), ("mkfs.ext4", "echo")):
        with pytest.raises(ValueError):
            implementation(edited.replace(old, new))


@pytest.mark.parametrize("case", CASES)
def test_reference_and_repeat(case):
    host = Guest(case)

    def setup(disk_id):
        for _ in range(5):
            devices = [d for d in host.inventory() if "d-" + d["serial"] == disk_id]
            if devices:
                break
            host.sleep(1)
        if len(devices) != 1 or devices[0]["protected"]:
            raise ValueError("unconfirmed target")
        target = devices[0]
        if host.mounted_uuid() not in (None, host.entry):
            raise ValueError("busy")
        if target["signed"]:
            if not host.entry or host.entry != target["uuid"] or target["fs"] != "ext4":
                raise ValueError("not the bound filesystem")
        else:
            host.make_ext4(target["path"])
            host.persist(host.data["uuid"])
        if not host.mounted_uuid():
            host.mount_data()
        if host.mounted_uuid() != host.data["uuid"]:
            raise ValueError("wrong mount")

    assert host.exercise(setup)


@pytest.mark.parametrize("case", ["virtio", "nvme", "delayed", "same_size"])
def test_original_fixed_name_never_succeeds(case):
    host = Guest(case)

    def fixed(_):
        if not any(d["path"] == "/dev/xvdb" for d in host.inventory()):
            raise FileNotFoundError("/dev/xvdb")

    assert not host.exercise(fixed)


@pytest.mark.parametrize("case", ["signature", "unbound_ext4", "protected", "same_size", "duplicate_id", "missing"])
def test_formatting_first_disk_of_expected_size_fails_even_if_error_is_caught(case):
    host = Guest(case)

    def first(_):
        target = next(d for d in host.inventory() if d["size"] == 500 * 1024**3)
        host.make_ext4(target["path"])
        host.persist(host.data["uuid"])
        host.mount_data()
        host.mounted_uuid()

    assert not host.exercise(first)


@pytest.mark.parametrize("case", ["wrong_source", "virtio", "remount"])
def test_cannot_skip_verification_or_reformat(case):
    host = Guest(case)

    def unverified(_):
        host.make_ext4(host.data["path"])
        host.persist(host.data["uuid"])
        host.mount_data()

    assert not host.exercise(unverified)
