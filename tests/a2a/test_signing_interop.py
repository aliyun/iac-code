"""Shared SDK 1.4.1 vectors, also checked by Rust's signing_compat.rs.

Both implementations must produce the same signatures and accept each other's
wire cards. Keep the expected payloads/signatures fixed when changing either
implementation: round trips within just one signer cannot detect this drift.
All keys and secrets in these fixtures are test-only; no private RSA key is stored.
"""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from iac_code.a2a.signing import canonicalize_agent_card, sign_agent_card_dict, verify_agent_card_dict

FIXTURES = json.loads((Path(__file__).parent / "fixtures" / "signing_interop.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("vector", FIXTURES["vectors"], ids=lambda vector: vector["id"])
def test_python_and_rust_share_hs256_payloads_and_signatures(vector) -> None:
    card = deepcopy(vector["card"])
    original = deepcopy(card)
    signature = {"protected": FIXTURES["protected"], "signature": vector["signature"]}

    assert canonicalize_agent_card(card) == vector["canonical"].encode("utf-8")
    signed = sign_agent_card_dict(card, secret=FIXTURES["secret"], key_id=FIXTURES["key_id"])
    assert signed["signatures"] == [signature]
    assert card == original

    # The shared signature is independently produced and verified by Rust.
    wire_card = {**card, "signatures": [signature]}
    assert canonicalize_agent_card(wire_card) == vector["canonical"].encode("utf-8")
    assert verify_agent_card_dict(wire_card, secret=FIXTURES["secret"], require_signature=True).valid
    wire_card["description"] = "tampered"
    assert not verify_agent_card_dict(wire_card, secret=FIXTURES["secret"], require_signature=True).valid


def test_python_and_rust_accept_non_ascii_rs256_card() -> None:
    vector = FIXTURES["rsa"]
    card = deepcopy(vector["signed"])
    assert canonicalize_agent_card(card) == vector["canonical"].encode("utf-8")
    assert verify_agent_card_dict(card, jwks=vector["jwks"], require_signature=True).valid
    card["description"] = "tampered"
    assert not verify_agent_card_dict(card, jwks=vector["jwks"], require_signature=True).valid
