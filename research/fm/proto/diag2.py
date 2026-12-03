import numpy as np, scribefm as m, channel as ch, multiprocessing as mp
d=open('/workspace/scribe-fm/repo/samples/gallery/station_card/station_card.sbrd','rb').read()
def run(a):
    name,ppm,cfo,ac,seed=a
    rng=np.random.default_rng(seed)
    x=m.modulate(d,call='KD2ABC',mode=2)
    y=ch.fm_channel(x,40,rng,acoustic_coupling=ac,drr_db=20,ppm=ppm,cfo_hz=cfo)
    msgs,fr=m.demodulate_signal(y)
    return name,ac,sum(f['data'] is not None for f in fr),2, [round(f['cfo'],2) for f in fr]
jobs=[(n,p,c,ac,s) for n,p,c in [('mix',-100,2),('mix2',80,-1.5)] for ac in (True,) for s in range(10)]
with mp.Pool(8) as p: r=p.map(run,jobs)
agg={}
for n,ac,ok,t,c in r:
    a=agg.setdefault((n,ac),[0,0,[]]); a[0]+=ok; a[1]+=t; a[2]+=c
for k,v in agg.items(): print(k, v)
