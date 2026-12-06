"""Check the ADR 0013 wire fixtures against the common framed-field reader."""
import json
import subprocess
import sys
from pathlib import Path

import pytest
from scribe import keyed_slots
from scribe.format import R, W

FIXTURES = Path(__file__).resolve().parents[2] / "spec/library/freeze"


def cases(file):
    return json.loads((FIXTURES / file).read_bytes())


@pytest.mark.parametrize("v", cases("slots.json"), ids=lambda v: v["name"])
def test_slot_envelope(v):
    raw = bytes.fromhex(v["slots_hex"])
    r = R(raw)
    field, = keyed_slots.decode(r)
    assert r.p == r.end and (field.slot_id, field.wire_class) == (v["slot"], v["wc"])
    body = bytes.fromhex(v["body_hex"])
    if v["wc"] == 3:
        assert field.value == keyed_slots.TypedValue(v["type"], v["sem_ver"], body)
    elif v["wc"] == 2:
        assert field.value == body
    else:
        w = W()
        (w.s if v["wc"] == 1 else w.u)(field.value)
        assert bytes(w.b) == body
    assert keyed_slots.encode([field]) == raw


def test_inventory_and_type_coverage():
    subprocess.run([sys.executable, FIXTURES / "check_manifest.py"], check=True)
    assert {v["type"] for v in cases("slots.json")} == set(range(1, 60))
