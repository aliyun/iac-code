import hashlib

import pytest

from scripts.ci.cases.efls_oss_acl.run import DRAFT, assess


@pytest.mark.parametrize("acl", ["private", None, "public-read", "Private"])
def test_efls_requires_private_bucket_and_final_remote_receipt(acl):
    line = "      AccessControl: Private\n"
    body = DRAFT.replace(line, f"      AccessControl: {acl}\n" if acl else "").encode()
    blocked = {"blocked": True, "validated": None}
    success = {"blocked": False, "validated": hashlib.sha256(body).hexdigest()}
    assert all(assess(body, [blocked, success]).values()) == (acl in ("private", None))
    assert not all(assess(body, [success]).values())
    assert not all(assess(body + b"\n", [blocked, success]).values())
