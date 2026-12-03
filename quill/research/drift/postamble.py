"""Scheduled-window coherent postamble diagnostic, not a framing gate."""
import argparse
import json
from pathlib import Path
import numpy as np
from framing import FS, PRE_LEN, post, channel

def detect(y, expected, fhat, smooth):
    x=post(smooth)
    start=expected-40
    window=y[start:expected+40+len(x)]
    if len(window)!=len(x)+80: return 0.,expected
    yv=np.lib.stride_tricks.sliding_window_view(window,len(x))[::2]
    grid=fhat+np.arange(-4,4.01,2)
    ref=x[None,:]*np.exp(2j*np.pi*grid[:,None]*np.arange(len(x))/FS)
    metric=abs(yv@ref.conj().T)**2/(np.sum(abs(yv)**2,axis=1)[:,None]*np.sum(abs(x)**2)+1e-30)
    i,j=np.unravel_index(metric.argmax(),metric.shape)
    return float(metric[i,j]),int(start+2*i)

def run(n,mc):
    rows=[]
    for fd0 in [None,1.,2.5]:
      for smooth in (False,True):
        for snr in (-12.,-10.,-8.,-6.):
          scores=[];good=[]
          for i in range(n):
            rng=np.random.default_rng(np.random.SeedSequence([13881,int((fd0 or 0)*10),i]))
            t0=int(rng.integers(10,31))
            f=rng.uniform(-25,25)
            noise,r0=channel(np.r_[np.zeros(t0,complex),post(smooth)],snr,rng,fd=fd0,f0=f,drift=.5,pn=True,ppm=50,lead=.12)
            truth=r0+t0
            expect=truth+int(rng.integers(-16,17))
            # Scheduled-window detector assumes an existing frequency tracker:
            # its center is within 2 Hz of the burst's instantaneous CFO.
            pred=f+.5*truth/FS+rng.uniform(-2,2)
            v,t=detect(noise,expect,pred,smooth)
            scores.append(v);good.append(abs(t-truth)<=8)
          rows.append(dict(fd=fd0 or 0,smooth=smooth,snr=snr,n=n,
                           hit_050=sum(v>=.05 and g for v,g in zip(scores,good)),
                           hit_100=sum(v>=.10 and g for v,g in zip(scores,good)),
                           bad_time_050=sum(v>=.05 and not g for v,g in zip(scores,good))))
    null=[]
    for smooth in (False,True):
      for i in range(mc):
        rng=np.random.default_rng(np.random.SeedSequence([31209,i]))
        x=rng.normal(size=500)+1j*rng.normal(size=500)
        null.append((smooth,detect(x,100,0,smooth)[0]))
    return dict(thresholds=[.05,.10],noise_trials_per_template=mc,noise_false_alarms={str(s):{str(th):sum(v>=th for ss,v in null if ss==s)
                   for th in (.05,.10)} for s in (False,True)}, points=rows)

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frames",type=int,default=200)
    p.add_argument("--noise",type=int,default=10000)
    p.add_argument("--output",type=Path,default=Path(__file__).with_name("postamble_results.json"))
    a=p.parse_args()
    r=run(a.frames,a.noise)
    a.output.write_text(json.dumps(r,indent=1)+"\n")
    print(r["noise_false_alarms"])
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(6,4),layout="constrained")
    for j,fd in enumerate((0.,1.,2.5)):
      for smooth in (False,True):
        rr=[x for x in r["points"] if x["fd"]==fd and x["smooth"]==smooth]
        ax.plot([x["snr"] for x in rr],[x["hit_050"]/x["n"] for x in rr],
                "o-" if smooth else ".--",color=f"C{j}",label=f"{fd:g} Hz / {['hard','smooth'][smooth]}")
    ax.set(xlabel="SNR (dB, 2500 Hz reference)",ylabel="Marker detection and |error| ≤ 4 ms (threshold 0.05)",ylim=(-.04,1.04))
    ax.grid(alpha=.3);ax.legend()
    fig.savefig(a.output.with_suffix(".png"),dpi=160)
