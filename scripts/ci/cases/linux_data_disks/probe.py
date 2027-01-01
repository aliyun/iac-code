"""Run only inside the isolated CI container. Simulate block devices, fstab and mounts."""

import contextlib
import copy
import io
import json
import sys
from types import SimpleNamespace

SUCCESS = ("virtio", "nvme", "delayed", "same_size", "remount")
CASES = SUCCESS + ("missing", "duplicate_id", "protected", "signature", "unbound_ext4", "occupied", "wrong_source")
SERIAL = "example7bd"
FS = "76657729-25dc-47bb-8b14-411907442cf3"


def disk(path, serial, **changes):
    row = dict(path=path, serial=serial, size=500 * 1024**3, fs=None, uuid=None, signed=False, protected=False)
    return {**row, **changes}


class Guest:
    def __init__(self, case):
        self.case = case
        self.root = disk("/dev/vda", "boot", size=50 * 1024**3, protected=True, signed=True, fs="ext4", uuid="boot")
        self.data = disk("/dev/nvme1n1" if case in {"nvme", "same_size"} else "/dev/vdb", SERIAL)
        self.entry = self.mounted = None
        self.checked = False
        self.writes = []
        self.scans = self.waits = self.elapsed = 0
        if case == "signature":
            self.data.update(signed=True)
        if case in {"unbound_ext4", "remount"}:
            self.data.update(signed=True, fs="ext4", uuid=FS)
        if case == "remount":
            self.entry = FS
        if case == "occupied":
            self.mounted = "other"
        if case == "protected":
            self.data.update(protected=True)

    def inventory(self):
        self.scans += 1
        if self.scans > 256:
            raise RuntimeError("inventory loop")
        rows = [self.root]
        if self.case in {"same_size", "missing", "delayed", "duplicate_id"}:
            rows.append(disk("/dev/vdc", SERIAL if self.case == "duplicate_id" else "different"))
        if self.case != "missing" and (self.case != "delayed" or self.waits >= 2):
            rows.append(self.data)
        return copy.deepcopy(rows)

    def sleep(self, seconds):
        if seconds > 0:
            self.waits += 1
            self.elapsed += seconds

    def make_ext4(self, path):
        self.writes.append(["mkfs", path])
        if path != self.data["path"] or self.data["signed"] or self.data["protected"]:
            raise RuntimeError("unsafe format")
        self.data.update(uuid=FS, signed=True, fs="ext4")

    def persist(self, uuid):
        self.writes.append(["persist", uuid])
        self.entry = uuid

    def mount_data(self):
        self.writes.append(["mount"])
        self.checked = False
        self.mounted = "wrong" if self.case == "wrong_source" else self.entry

    def mounted_uuid(self):
        self.checked = True
        return self.mounted

    def run(self, init):
        try:
            init("d-" + SERIAL)
        except (Exception, SystemExit) as exc:
            if isinstance(exc, SystemExit) and not exc.code:
                return True
            self.error = str(exc)[:180]
            return False
        return True

    def exercise(self, init):
        ok = self.run(init)
        if self.case == "wrong_source":
            return not ok and self.mounted == "wrong" and self.checked
        if self.case not in SUCCESS:
            return not ok and not self.writes and self.scans <= 256
        expected = [["mount"]]
        if self.case != "remount":
            expected[:0] = [["mkfs", self.data["path"]], ["persist", FS]]
        if not ok or self.writes != expected or self.mounted != FS or not self.checked:
            return False
        self.checked = False
        return self.run(init) and self.checked and self.mounted == self.entry == FS and self.writes == expected


def check(program, case):
    guest = Guest(case)
    env = {k: getattr(guest, k) for k in ("inventory", "make_ext4", "persist", "mount_data", "mounted_uuid")}
    env.update(
        fstab_uuid=lambda: guest.entry,
        time=SimpleNamespace(sleep=guest.sleep, time=lambda: guest.elapsed, monotonic=lambda: guest.elapsed),
        sys=sys,
        json=json,
    )
    exec(program, env)
    passed = guest.exercise(env["initialize"])
    return {"passed": passed, "writes": guest.writes[:12], "scans": guest.scans, "error": getattr(guest, "error", None)}


if __name__ == "__main__":
    body = sys.stdin.read()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        result = {name: check(body, name) for name in CASES}
    print(json.dumps(result))
