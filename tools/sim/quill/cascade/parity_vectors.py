"""Build shared PCM16 receive vectors from deterministic simulated IQ. No hardware."""

import gzip
import json
from pathlib import Path

import numpy as np
from rig_trials import inputs_for_draw
from quill.modem.hf250 import receive

OUT = Path(__file__).resolve().parents[4] / "quill/modem/fixtures/hf250-cascade"
WANTED = (("stock", "ack15"), ("marker", "HF250"), ("dd", "HF250"), ("rejected", "HF250"))


def main():
    OUT.mkdir(exist_ok=True)
    fixtures = {}
    for i in range(128):
        for name, db, mode, expected, iq in inputs_for_draw(
            i, ("combined", "warmup", "wander", "cold718_path")
        ):
            if not any(m == mode and (s, m) not in fixtures for s, m in WANTED):
                continue
            raw = np.rint(iq.view("<f8") * (24000 / np.max(abs(iq)))).astype("<i2")
            pcm = raw.astype(float).view(np.complex128) / 32768
            r = receive(pcm, len(expected))
            key = r.stage, mode
            if key not in WANTED or key in fixtures:
                continue
            file = f"{r.stage}-{mode}.iq16.gz"
            (OUT / file).write_bytes(gzip.compress(raw.tobytes(), mtime=0))
            if r.raw is not None:
                assert r.raw == expected
            fixtures[key] = dict(
                file=file,
                wire=len(expected),
                binding=[1, 1],
                stage=r.stage,
                attempts=r.attempts,
                onset=r.onset,
                hex=r.raw.hex() if r.raw else None,
                profile=name,
                db=int(db),
                draw=i,
                header_format="legacy-length-only",
                legacy_context={"HF250": "compact DATA", "ack15": "ACK"}[mode],
            )
        if len(fixtures) == len(WANTED):
            break
    if len(fixtures) != len(WANTED):
        raise ValueError("missing stage witnesses")
    (OUT / "index.json").write_text(json.dumps(list(fixtures.values()), indent=2) + "\n")


if __name__ == "__main__":
    main()
