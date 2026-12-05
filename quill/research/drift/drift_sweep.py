"""Paired-seed QUILL F4 drift sweep; no changes to baseline modem."""
import argparse
import json
import sys
from pathlib import Path
import numpy as np
from scipy.signal import resample_poly

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1] / "real"), str(HERE.parents[1])]
from quill_phy import FS, PRE_LEN, channel, rrc
from sim_real import Mode, R, decode, K

def pilot_estimate(y, mode, tau, fhat):
    """Estimate linear residual carrier drift without unwrapping noisy phase."""
    gm = mode.gm
    n = np.arange(len(y))
    t = (n - tau) / FS
    z = np.convolve(y * np.exp(-2j*np.pi*fhat*t), rrc(.5, gm.sps, 6), "same")
    z = resample_poly(z, 4, 1)
    zz = np.arange(len(z)) / 4
    _, _, _, nb = mode.lay
    core = np.arange(2, gm.npil-2)
    k = mode.nhdr + (np.arange(nb) * gm.blk)[:, None] + core
    pos = tau + PRE_LEN + 1 + k * gm.sps
    match = (1j)**(-(k % 4)) * gm.pilot[core]
    # Compute pilot observations at candidate delays. Never use TX truth
    # or hard data decisions.
    shifts = np.arange(-3*gm.sps, 3*gm.sps+1)
    p = np.array([((np.interp(pos+sh, zz, z.real) + 1j*np.interp(pos+sh, zz, z.imag)) * match).mean(1)
                  for sh in shifts])
    # Sum adjacent correlations across delays to reduce sensitivity to changing
    # timing; equalize by a robust cap so one fade peak cannot dominate the fit.
    c = np.sum(p[:, 1:] * p[:, :-1].conj(), axis=0)
    cap = np.percentile(np.abs(c), 95)
    c *= np.minimum(1, cap / np.maximum(np.abs(c), 1e-12))
    tp = (pos.mean(1)-tau) / FS
    d = gm.blk / gm.rb
    tm = (tp[1:] + tp[:-1]) / 2
    tc = tm.mean()
    slopes = np.linspace(-1.25, 1.25, 251)
    phases = np.exp(-2j*np.pi*d*slopes[:, None]*(tm-tc))
    score = phases @ c
    j = int(np.argmax(np.abs(score)))
    a = slopes[j]
    if 0 < j < len(slopes)-1:
        v = abs(score[j-1:j+2])
        curvature = v[0]-2*v[1]+v[2]
        if curvature < 0:
            a += .005 * (v[0]-v[2])/curvature
    fcenter = np.angle(np.sum(c * np.exp(-2j*np.pi*d*a*(tm-tc))))/(2*np.pi*d)
    f = (fcenter-a*tc+0.5/d) % (1/d) - 0.5/d
    quality = float(abs(score[j])/max(1e-12,np.sum(abs(c))))
    return f, a, quality

def apply_drift(y, tau, f, a):
    t = (np.arange(len(y)) - tau) / FS
    return y * np.exp(-2j*np.pi*(f*t + .5*a*t*t))

def good(mode, y, u, tau, fh):
    L = mode.rx(y, tau, fh, tau)
    hard, _, ok = decode(mode.code.H, np.clip(L,-30,30), 60)
    return bool(ok and np.array_equal(hard[:K], u))

def sweep(args):
    mode = Mode("GM25")
    out = []
    for ch_i, fd in enumerate(args.fd):
      for a in args.rates:
       for si, snr in enumerate(args.snr):
        row = dict(fd=fd, drift=a, snr=snr, n=args.frames, acq=0,
                   baseline_ok=0, chirp_ok=0, chirp_only_ok=0, baseline_only_ok=0, slope_errors=[], est_quality=[])
        for i in range(args.frames):
            rng = np.random.default_rng(np.random.SeedSequence([args.seed, ch_i,si,i]))
            u,x = mode.tx(rng)
            f0 = rng.uniform(-25,25)
            y,n0 = channel(x,snr,rng,fd=fd,f0=f0,drift=a,pn=True,ppm=50)
            met,tau,fh = R.acquire(y)
            acq = met >= 2.15 and abs(tau-n0)<=8 and abs(fh-f0-a*(n0/FS+.56))<2
            if not acq:
                continue
            row["acq"] += 1
            f,ah,q = pilot_estimate(y,mode,tau,fh)
            row["slope_errors"].append(float(ah-a)); row["est_quality"].append(q)
            b0 = good(mode,y,u,tau,fh)
            b1 = good(mode,apply_drift(y,tau,f,ah),u,tau,fh)
            row["baseline_ok"] += b0; row["chirp_ok"] += b1
            row["chirp_only_ok"] += b1 and not b0
            row["baseline_only_ok"] += b0 and not b1
        out.append(row)
        print({k:v for k,v in row.items() if not isinstance(v,list)},flush=True)
        args.output.write_text(json.dumps(dict(seed=args.seed,points=out),indent=1)+"\n")
    return out

def plot(points,path):
    import matplotlib.pyplot as plt
    channels = sorted({p["fd"] for p in points})
    fig,axs = plt.subplots(1,len(channels),squeeze=False,figsize=(5*len(channels),4),layout="constrained")
    for ax,fd in zip(axs[0],channels):
        for j,a in enumerate(sorted({p["drift"] for p in points if p["fd"]==fd})):
            rows=sorted((p for p in points if p["fd"]==fd and p["drift"]==a),key=lambda p:p["snr"])
            for lab,key,style in [("baseline","baseline_ok","o--"),("chirp","chirp_ok","s-")]:
                ax.plot([r["snr"] for r in rows],[1-r[key]/r["n"] for r in rows],style,color=f"C{j}",label=f"{a:g} Hz/s {lab}")
        ax.axhline(.10,c="gray",lw=.7)
        ax.set(xlabel="SNR (dB, 2500 Hz reference)",ylabel="Message error rate",title="AWGN" if fd==0 else f"Baseline {fd:g} Hz fading")
        ax.grid(alpha=.3); ax.legend(fontsize=8)
    fig.savefig(path,dpi=160)

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frames",type=int,default=80)
    p.add_argument("--seed",type=int,default=73311)
    p.add_argument("--fd",type=float,nargs="+",default=[0,1])
    p.add_argument("--rates",type=float,nargs="+",default=[.1,.5])
    p.add_argument("--snr",type=float,nargs="+",default=[-10.5,-10,-9.5,-8.5,-8,-7.5,-7])
    p.add_argument("--output",type=Path,default=HERE/"drift_results.json")
    p.add_argument("--plot-only",action="store_true")
    args=p.parse_args()
    pts=json.loads(args.output.read_text())["points"] if args.plot_only else sweep(args)
    plot(pts,args.output.with_suffix(".png"))
