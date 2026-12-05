"""Measure the actual short, padded 250-baud fragment bursts."""
import csv
from pathlib import Path
import sys

import numpy as np

from flutter import CHUNK, FS, encode, flutter_burst, fragments, normal_burst
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"bandwidth"))
from measure import spectral_sections, widths
from no_net import Heartbeat


def main():
    with open("flutter_spectrum.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(("seed", "frame", "content", "mode", "window", "obw99_hz", "mean26_hz",
                    "outside500_db", "worst_slice_db", "duration_s"))
        for frame in range(27):
            rng = np.random.default_rng([7301, frame])
            body = rng.bytes(CHUNK) if frame < 24 else bytes([(0, 255, 170)[frame-24]])*CHUNK
            coded = encode(fragments(body, (1, 1, frame))[0])
            hb = Heartbeat(f"N{frame}SIM", "FN31", frame, bool(frame%2),
                           report=(frame, -8) if frame%2 else None).pack()
            for name, y in (("normal", normal_burst(coded)), ("flutter", flutter_burst(coded)),
                            ("heartbeat", normal_burst(encode(hb, len(hb)), len(hb)))):
                # Only the full result is used; the internal section cuts do not affect it.
                for n in (256, 512):
                    for part, psd, worst in spectral_sections(y, np.array([len(y)//4, len(y)//2, 3*len(y)//4]), n):
                        if part == "full":
                            obw, _, _, _, mean, outside = widths(psd)
                            content = "heartbeat" if name == "heartbeat" else ("random" if frame<24 else f"{body[0]:02x}")
                            w.writerow((7301, frame, content, name,
                                        n, *(round(v, 4) for v in (obw, mean, outside, worst, len(y)/FS))))


if __name__ == "__main__":
    main()
