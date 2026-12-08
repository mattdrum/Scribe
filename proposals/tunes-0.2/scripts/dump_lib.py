import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import libfile, tune_resolve as R
from fractions import Fraction as Fr
NM={0:'C',1:'C#',2:'D',3:'Eb',4:'E',5:'F',6:'F#',7:'G',8:'Ab',9:'A',10:'Bb',11:'B'}
def nm(p): return NM[p%12]+str(p//12-1)
lib=libfile.parse(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','library','tunes-starter-v1.stlb'),'rb').read())
ids=[int(x) for x in sys.argv[1:]] or list(range(17,102))
for i in ids:
    e=lib['entries'][i]; tpq=e['tpq']
    ev=R.expand_events(R.decode_ops_bytes(e['ops_bytes']))
    bars=list(e['bar_ticks']); end=max([Fr(t+d,tpq) for t,_,d,*_ in ev]+[Fr(bars[-1],tpq)])
    starts=[Fr(b,tpq) for b in bars]
    if starts[-1]<end: starts.append(end)
    out=[]
    for k in range(len(starts)-1):
        a,b=starts[k],starts[k+1]; seg=[]
        for t,p,d,*_ in ev:
            tq=Fr(t,tpq)
            if a<=tq<b: seg.append(nm(p))
        out.append(' '.join(seg))
    print(i,e['title'],'||',' | '.join(out))
