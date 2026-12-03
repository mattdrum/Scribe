import numpy as np, scribefm as m, channel as ch, multiprocessing as mp
from scipy import signal as sps
d=open('/workspace/scribe-fm/repo/samples/gallery/station_card/station_card.sbrd','rb').read()
orig=ch.speaker
def lin_speaker(x,rng,cheap=True):
    y = sps.sosfilt(sps.butter(2, 450, "highpass", fs=8000, output="sos"), x)
    b, a = sps.iirpeak(1000, 1.5, fs=8000); y = y + 0.8 * sps.lfilter(b, a, y)
    b, a = sps.iirnotch(1700, 4, fs=8000); y = 0.5 * y + 0.5 * sps.lfilter(b, a, y)
    return sps.sosfilt(sps.butter(2, 3500, "lowpass", fs=8000, output="sos"), y)
def run(a):
    name,drr,lin,mode,seed=a
    ch.speaker = lin_speaker if lin else orig
    rng=np.random.default_rng(seed)
    x=m.modulate(d,call='KD2ABC',mode=mode)
    y=ch.fm_channel(x,40,rng,acoustic_coupling=True,drr_db=drr,ppm=50,cfo_hz=0.5)
    msgs,fr=m.demodulate_signal(y)
    return name,mode,sum(f['data'] is not None for f in fr), {0:5,1:3,2:2}[mode]
jobs=[(n,drr,lin,mo,s) for n,drr,lin in [('full',20,False),('linear spk',20,True),('no reverb',60,False),('linear+no reverb',60,True)] for mo in (1,2) for s in range(6)]
with mp.Pool(8) as p: r=p.map(run,jobs)
agg={}
for n,mo,ok,t in r:
    a=agg.setdefault((n,mo),[0,0]); a[0]+=ok; a[1]+=t
for k,v in agg.items(): print(k, v)
