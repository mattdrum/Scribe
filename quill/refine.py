import sys, json, numpy as np, glob
import sim_fast as sf
from sim import run_mfsk
name, chn = sys.argv[1], sys.argv[2]; nf = int(sys.argv[3])
f = f"sim_results_fast_{name}_{chn}.json"
d = json.load(open(f)); key = list(d)[0]; pts = sorted(d[key])
br = [(a, b) for a, b in zip(pts, pts[1:]) if a[1] > 0.1 >= b[1]]
assert br, "no bracket"
s0, s1 = br[0][0][0], br[0][1][0]
snrs = [round(x, 2) for x in np.arange(s0 + 0.1, s1 - 0.01, 0.1)]
ch = sf.CH[chn]
if name == "F1": r = run_mfsk(4, 110.0, sf.K, 0.68, 1 / 12, snrs, ch, nf, seed=11)
elif name == "F2": r = sf.run_coh(8, 40.0, 5, 0.275, snrs, ch, nf, 50.0, label="F2", seed=11)
else: r = sf.run_coh(4, 80.0, 8, 0.25, snrs, ch, nf, 100.0, label="F3", seed=11)
# never early-stop skipped; merge
allp = {p[0]: list(p) for p in pts}
for p in r: allp[p[0]] = list(p)
d[key] = sorted([list(v) for v in allp.values()]); json.dump(d, open(f, "w"))
print("refined", key, snrs)
