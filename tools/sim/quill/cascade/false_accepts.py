"""Count wrong post-FEC candidates and acceptances on an entire three-pass receive chain."""

from concurrent.futures import ProcessPoolExecutor
import csv
import sys
from unittest.mock import patch

from rig_trials import Draw, FS, np, packet_for, synthesize, waveform
from quill.modem import hf250
from transport import COMPACT, CRC


def count(draw_id):
    payload, fw, rv, ph = np.random.SeedSequence([735109, draw_id]).spawn(4)
    rng = np.random.default_rng(payload)
    packets = [packet_for(m, rng) for m in ("HF250", "ack15")]
    phases = np.random.default_rng(ph).uniform(-np.pi, np.pi, 2)
    n = len(synthesize("HF250", packets[0])) + 2 * FS
    rows = []
    for k, (m, p, seed) in enumerate(zip(("HF250", "ack15"), packets, (fw, rv))):
        # Reset after generating both packets as in the Package E per-mode controls.
        mut = np.random.default_rng(payload)
        for mode in ("HF250", "ack15"):
            packet_for(mode, mut)
        a, b = (COMPACT.size, len(p) - CRC.size) if k == 0 else (len(p) - 6, len(p) - 4)
        sent = p
        while sent == p:
            sent = p[:a] + mut.bytes(b - a) + p[b:]
        draw = Draw(n, seed)
        sig, noise = waveform(draw, synthesize(m, sent), "combined", phases[k])
        candidates = []
        valid = hf250.valid

        def audit(raw, wire, binding):
            ok = valid(raw, wire, binding)
            candidates.append((raw != p, ok))
            return ok

        with patch.object(hf250, "valid", audit):
            out = hf250.receive(sig + noise * np.sqrt(FS / (2500 * 10**0.6)), len(p))
        rows.append(
            (
                draw_id,
                m,
                out.attempts,
                len(candidates),
                sum(w for w, _ in candidates),
                sum(w and ok for w, ok in candidates),
                int(out.raw is not None and out.raw != p),
            )
        )
    return rows


if __name__ == "__main__":
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("draw mode attempts converged wrong wrong_valid wrong_delivered".split())
    with ProcessPoolExecutor(2) as pool:
        for rows in pool.map(count, range(256)):
            w.writerows(rows)
