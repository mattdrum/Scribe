"""Pinned cross-language safe reference and proposal fixtures."""
import json
from pathlib import Path

import pytest

from scribe import refs
from scribe.records import verify_stream

VECTORS = json.loads((Path(__file__).resolve().parents[2] / "conformance" /
                      "security" / "reference-parity.json").read_text())["vectors"]


@pytest.mark.parametrize("v", VECTORS, ids=lambda v: v["name"])
def test_receipt_reference_and_proposal_parity(v):
    data = bytes.fromhex(v["hex"])
    if v["digest"] is None:
        with pytest.raises(refs.MessageIntegrityError):
            refs.parse_message(data, transfer_complete=v["transfer_complete"])
        return
    store = refs.Store()
    original = store.add(bytes.fromhex(VECTORS[0]["hex"]))
    value = store.add(data)
    assert (value.digest.hex(), value.id.hex()) == (v["digest"], v["id4"])
    assert refs.encode_entries([refs.Ref("reply", value.id)]).hex() == "00" + v["id4"]
    assert refs.encode_entries([refs.Ref("annotate", value.id)]).hex() == "40" + v["id4"]
    assert [(r.rel, r.id.hex()) for r in value.refs] == [
        (r["relation"], r["target"]) for r in v["entries"]]
    if v["verify_test_signature"]:
        assert verify_stream(data, {}) == [("N0SIM", True)]
    for r in v["entries"]:
        assert r.get("proposal", False) == (r["relation"] == refs.REL["supersede"])
    assert store.head(original) == (original, False)
    assert not refs.correction_valid(original, value)
