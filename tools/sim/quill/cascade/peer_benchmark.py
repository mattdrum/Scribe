"""File-only cost of first contact, predicted reception and a complete nine-lane idle scan."""

import argparse
import csv
import resource
import sys
import time

from rig_trials import FS, np, packet_for, synthesize
from quill.modem.hf250 import PeerCarrier, receive
from quill.modem.capture import WIDE_RATE
from quill.modem.lanes import scan


def measure(action, platform, count, output):
    write = csv.writer(output, lineterminator="\n")
    write.writerow("platform action mode draw capture_s cpu_ms wall_ms peak_kib accepted".split())
    for mode in (("idle",) if action.startswith("idle") else ("HF250", "ack15")):
        for i in range(-1, count):
            rng = np.random.default_rng([71354, i+1])
            if mode == "idle":
                duration = 26
                n = WIDE_RATE * duration
                iq = (rng.standard_normal(n) + 1j*rng.standard_normal(n)) * 0.035
                kwargs = (dict(scheduled_lanes={4: 124}, peer=PeerCarrier())
                          if action == "idle-grant" else {})
                def run():
                    return bool(scan(iq, 0, **kwargs))
            else:
                packet = packet_for(mode, rng)
                iq = np.pad(synthesize(mode, packet), (FS, FS // 2))
                duration = len(iq) / FS
                offset = (1 if i % 2 else -1) * rng.uniform(350, 400)
                iq *= np.exp(2j*np.pi*offset*np.arange(len(iq))/FS)
                iq += np.sqrt(FS/(2*2500*10**(-0.6))) * (rng.standard_normal(len(iq))
                                                          + 1j*rng.standard_normal(len(iq)))
                peer = PeerCarrier()
                if action == "predicted":
                    if receive(iq, len(packet), peer=peer).raw != packet:
                        raise RuntimeError("benchmark primer failed to bind peer")
                def run():
                    return receive(iq, len(packet), peer=peer, time_s=25.688).raw == packet
            start_cpu, start_wall = time.process_time_ns(), time.perf_counter_ns()
            accepted = run()
            cpu = (time.process_time_ns() - start_cpu) / 1e6
            wall = (time.perf_counter_ns() - start_wall) / 1e6
            if i >= 0:
                write.writerow((platform, action, mode, i, duration, round(cpu, 3), round(wall, 3),
                                resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, int(accepted)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("first", "predicted", "idle", "idle-grant"))
    p.add_argument("--platform", required=True)
    p.add_argument("--draws", type=int, default=16)
    a = p.parse_args()
    measure(a.action, a.platform, a.draws, sys.stdout)
