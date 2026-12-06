"""Only compare production receipt identities after the independent oracle passes."""
import json
from pathlib import Path
import runpy

from scribe import refs


SEC = Path(__file__).resolve().parents[2] / "conformance" / "security"


def test_production_intake_matches_independent_carried_byte_identities():
    oracle = runpy.run_path(str(SEC / "identity_oracle.py"))
    assert oracle["identity_known_answers"]() == 8
    data = json.loads((SEC / "identity-kat.json").read_text())
    for row in data["vectors"]:
        admitted = refs.parse_message(bytes.fromhex(row["stream_hex"]))
        assert admitted.digest.hex() == row["sha256"], row["name"]
