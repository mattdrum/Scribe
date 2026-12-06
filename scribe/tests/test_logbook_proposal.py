"""Known answers for the proposed log body and the accepted template-card codecs."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
sys.path.insert(0, str(ROOT / "tools"))
from alpha_slot_budget import payload_budget
from scribe import compact_slots, keyed_slots, slots, tplref
from scribe.format import R

VECTORS = json.loads((ROOT / "spec/vectors/logbook/proposed.json").read_text())


def test_default_version_positional_body():
    v = VECTORS["positional"]
    body = bytes.fromhex(v["body_hex"])
    assert hashlib.sha256(body).hexdigest() == v["sha256"]
    r = R(body)
    assert r.u() == v["schema"]
    call = r.str()
    packed = keyed_slots.Field(0, 2, r.raw(r.end - r.p))
    fields = compact_slots.unpack(keyed_slots.encode([packed]))
    values, unknown = slots.decode_fields(fields)
    assert not unknown and dict(values, call=call) == v["slots"]
    assert len(body) <= v["alpha_bytes"] == payload_budget(tplref.TplRef(v["schema"], slots=v["slots"]))


def test_log_rows_as_cards():
    for case in VECTORS["cards"]:
        raw = bytes.fromhex(case["hex"])
        ref = tplref.TplRef(case["schema"], slots=case["slots"])
        assert tplref.encode(ref) == raw
        assert tplref.decode(raw).slots == ref.slots
        assert len(raw) <= case["alpha_bytes"] == payload_budget(ref)
