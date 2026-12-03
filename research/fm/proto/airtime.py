import sys, numpy as np
sys.path.insert(0, "/workspace/scribe-fm/proto")
import scribefm as m, channel as ch
from run_tests import SAMPLES
rows = []
big = bytes(np.random.default_rng(5).integers(0, 256, 2048, dtype=np.uint8))
items = [(k, open(v, "rb").read()) for k, v in SAMPLES.items()] + [("random_2048B", big)]
print("| payload | bytes | mode | frames | airtime s (lead 0.36 s) | net bit/s |")
for name, d in items:
    for mo in (0, 1, 2):
        x = m.modulate(d, call="KD2ABC", mode=mo)
        t = len(x) / m.FS
        msgs, fr = m.demodulate_signal(x)
        assert msgs[0]["data"] == d
        print(f"| {name} | {len(d)} | {mo} {m.MODES[mo][0]} | {len(fr)} | {t:.2f} | {8*len(d)/t:.0f} |")
for mo in (0, 1, 2):
    cap = m.payload_capacity(mo, 8)
    print("mode", mo, "frame payload (nsym=8):", cap, "B, frame airtime", 10 * m.L / m.FS, "s, frame-level net", round(8 * cap / (10 * m.L / m.FS)), "bit/s")
