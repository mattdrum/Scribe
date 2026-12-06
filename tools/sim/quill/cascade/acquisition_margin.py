"""Independent calibration, held-out noise and cold-start signal acquisition metrics."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
import sys
import time

from scipy.signal import resample_poly

from persistent import channel
from rig_trials import FS, np, packet_for, synthesize
from quill.modem.hf250 import PeerCarrier, TRACK_THRESHOLD, WIDE_THRESHOLD, acquisition_peak, pre, receive, rx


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
                state = PeerCarrier() if wide else PeerCarrier(time_s=0, confirmed_rate=True)
                accepted = receive(iq, 124, peer=state).raw is not None
            rows.append((population, i, mode, int(wide), round(metric, 8), int(metric >= threshold),
                         int(accepted) if population == "noise" else ""))
    return rows


def search_cost():
    """CPU for decimation, metric and fine acquisition on identical in-band signals."""
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(("draw", "search", "cpu_ms", "metric", "onset"))
    for i in range(-1, 32):
        rng = np.random.default_rng([71357, i+1])
        iq = np.pad(synthesize("ack15", packet_for("ack15", rng)), (FS, FS//2))
        iq += np.sqrt(FS/(2*2500*10**(-0.6))) * (rng.standard_normal(len(iq))
                                                   + 1j*rng.standard_normal(len(iq)))
        for wide in (False, True):
            t = time.process_time_ns()
            y = resample_poly(iq, 1, 2, window=("kaiser", 9))
            peak = acquisition_peak(y, wide)
            metric, onset, _ = rx.refine_acquisition(y, pre(True), *peak)
            elapsed = (time.process_time_ns() - t) / 1e6
            if i >= 0:
                w.writerow((i, "wide" if wide else "predicted", round(elapsed, 3),
                            round(metric, 6), 2*onset))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs", default=4, type=int)
    p.add_argument("--search-cost", action="store_true")
    a = p.parse_args()
    if a.search_cost:
        search_cost()
        sys.exit(0)
    tasks = [(name, i) for name, count in (("calibration", 256), ("noise", 2048), ("signal", 256))
             for i in range(count)]
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow("population draw mode wide metric threshold_crossing noise_accepted".split())
    with ProcessPoolExecutor(a.jobs) as pool:
        for rows in pool.map(one, tasks, chunksize=8):
            w.writerows(rows)
