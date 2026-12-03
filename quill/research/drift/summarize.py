"""Print measured F4 frame counts, 10%-MER grid/Jitter, and matched-pair test."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.stats import binomtest

HERE=Path(__file__).resolve().parent
def crossing(rs,key,target=.10):
    # First crossing in ascending SNR. Do not extrapolate or claim monotonicity.
    for lo,hi in zip(rs,rs[1:]):
        e0=1-lo[key]/lo["n"]
        e1=1-hi[key]/hi["n"]
        if e0>target>=e1:
            return lo["snr"]+(hi["snr"]-lo["snr"])*(e0-target)/(e0-e1)
    return None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("files",nargs="*",type=Path,default=[HERE/"drift_awgn.json",HERE/"drift_fading.json"])
    a=p.parse_args()
    for f in a.files:
        rows=json.loads(f.read_text())["points"]
        for rate in sorted({r["drift"] for r in rows}):
            rs=sorted((r for r in rows if r["drift"]==rate),key=lambda r:r["snr"])
            print(f"Channel Doppler parameter {rs[0]['fd']} Hz; drift {rate} Hz/s")
            for r in rs:
                b,c=r["baseline_only_ok"],r["chirp_only_ok"]
                p=binomtest(c,b+c).pvalue if b+c else 1.
                med=np.median(np.abs(r["slope_errors"])) if r["slope_errors"] else np.nan
                print(f"  {r['snr']:>5.1f} dB: baseline {r['baseline_ok']:2}/{r['n']}, chirp {r['chirp_ok']:2}/{r['n']},"
                      f" baseline-only {b}, chirp-only {c}, exact paired p={p:.3f}, median |slope error| {med:.4f} Hz/s")
            for key in ("baseline_ok","chirp_ok"):
                x=crossing(rs,key)
                print(f"  {key} 10% MER crossing: " + (f"{x:.2f} dB (linear interpolation)" if x is not None else "not bracketed"))
if __name__=="__main__": main()
