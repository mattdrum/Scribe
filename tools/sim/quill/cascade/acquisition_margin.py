"""Independent calibration, held-out noise and cold-start signal acquisition metrics."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import sys

from scipy.signal import resample_poly

from persistent import channel
from rig_trials import FS, np, packet_for, synthesize
from quill.modem.hf250 import PeerCarrier, TRACK_THRESHOLD, WIDE_THRESHOLD, acquisition_peak, receive


def one(task):
    population, i = task
    seed = {"calibration": 71351, "noise": 71352, "signal": 71353}[population]
    rng = np.random.default_rng([seed, i])
    rows = []
    if population != "signal":
        captures = [("idle", 0, rng.standard_normal(26000) + 1j*rng.standard_normal(26000))]
    else:
        rig, data, ack = np.random.SeedSequence([seed, i]).spawn(3)
        captures = []
        for k, (mode, link) in enumerate(zip(("HF250", "ack15"), (data, ack))):
            packet = packet_for(mode, rng)
            sig, noise = channel(synthesize(mode, packet), "cold718_blind_path", rig, link,
                                 bool(k), 19.116*k, reverse_total=True)
            captures.append((mode, len(packet), sig + np.sqrt(FS / (2500*10**(-0.6))) * noise))
    for mode, wire, iq in captures:
        decimated = resample_poly(iq, 1, 2, window=("kaiser", 9))
        for wide in ((True,) if wire else (False, True)):
            threshold = WIDE_THRESHOLD if wide else TRACK_THRESHOLD
            metric = acquisition_peak(decimated, wide)[0]
            accepted = False
            if metric >= threshold and population == "noise":
                state = PeerCarrier(first_scan_used=not wide)
                accepted = receive(iq, 124, peer=state).raw is not None
            rows.append((population, i, mode, int(wide), round(metric, 8), int(metric >= threshold),
                         int(accepted) if population == "noise" else ""))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", default=4, type=int)
    a = p.parse_args()
    tasks = [(name, i) for name, count in (("calibration", 256), ("noise", 2048), ("signal", 256))
             for i in range(count)]
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("population draw mode wide metric threshold_crossing noise_accepted".split())
    with ProcessPoolExecutor(a.jobs) as pool:
        for rows in pool.map(one, tasks, chunksize=8):
            w.writerows(rows)
