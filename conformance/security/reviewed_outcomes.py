"""Summarize only the checked-in fictional admission cases for the Rust parity test."""

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import summarize  # noqa: E402


def reviewed_inputs():
    identity = json.loads((HERE / "identity-kat.json").read_text())
    for case in identity["vectors"]:
        yield bytes.fromhex(case["stream_hex"])
    yield (HERE.parent / "invalid/unknown_critical_chunk.sbrd").read_bytes()
    for name in ("table-admission", "receive-admission"):
        for case in json.loads((HERE / f"{name}.json").read_text()):
            yield bytes.fromhex(case["wire_hex"])


if __name__ == "__main__":
    rows = []
    for wire in reviewed_inputs():
        if len(rows) >= 32 or len(wire) > 512:
            sys.exit("Reviewed input limit exceeded")
        rows.append({"hex": wire.hex(), **summarize(wire)})
    print(json.dumps(rows))
