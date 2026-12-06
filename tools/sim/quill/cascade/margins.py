"""Model-only frequency headroom, retaining the same two oscillators and once-only tuning."""

import csv
import sys
import numpy as np
from profiles import PROFILES, errors

if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        "profile age_s p95_abs_offset_hz max_abs_offset_hz p95_abs_slope_hz_s max_abs_slope_hz_s in_nominal_15hz of".split()
    )
    for profile in PROFILES:
        for slot in (0.0, 19.116, 120.0, 481.0, 1800.0):
            offsets = []
            rates = []
            for i in range(256):
                seed = np.random.SeedSequence([735113, i]).spawn(5)[3]
                f = errors(np.array([0.0, 0.1]), profile, np.random.default_rng(seed), False, slot)
                offsets.append(abs(f[0]))
                rates.append(abs(f[1] - f[0]) / 0.1)
            writer.writerow(
                [
                    profile,
                    slot,
                    *[
                        round(x, 5)
                        for x in (
                            np.percentile(offsets, 95),
                            max(offsets),
                            np.percentile(rates, 95),
                            max(rates),
                        )
                    ],
                    sum(v <= 15 for v in offsets),
                    256,
                ]
            )
