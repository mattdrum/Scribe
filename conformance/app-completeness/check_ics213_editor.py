"""Independent Python decoding of the files authored by browser WASM."""
from pathlib import Path
import json
import subprocess
import sys

from scribe import format as F, forms, refs

HERE = Path(__file__).parent

def verify(wasm):
    cases = json.loads(subprocess.check_output(
        ["node", str(HERE / "check-ics213-editor.mjs"), wasm], text=True,
    ))
    original, reply = (bytes.fromhex(cases[label]) for label in ("original", "reply"))
    for wire, expected in (
        (original, dict(to="North Relay", **{"from": "Field Desk"}, subject="Battery kits",
                        date="2024-02-29", time="1942Z", approved_name="Shift Lead",
                        message="Three mock kits staged.\nConfirm by 20:15 UTC.")),
        (reply, dict(reply="Received.\nExercise only.", replied_name="North Relay",
                     replied_datetime="2024-03-01 0805Z")),
    ):
        doc = F.decode(wire)
        record, = [forms.from_chunk(chunk) for chunk in doc if chunk.type == "x"]
        assert record.values == expected, record.values
        assert F.encode(doc, file=True) == wire
    entry, = refs.refs_of(F.decode(reply))
    assert entry.id == refs.message_id(original) and entry.rel_name == "reply"
    print(f"Python decoded and round-tripped the actual WASM output ({len(original)} B / {len(reply)} B).")

if __name__ == "__main__":
    verify(sys.argv[1])
