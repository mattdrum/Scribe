import sys, mel
from fractions import Fraction as Fr
NM={0:'C',1:'C#',2:'D',3:'Eb',4:'E',5:'F',6:'F#',7:'G',8:'Ab',9:'A',10:'Bb',11:'B'}
def nm(p): return NM[p%12]+str(p//12-1)
def show(label, notes, starts, nbars=12):
    end = starts[-1]
    starts = starts + [end + 999]
    out=[]
    for k in range(min(nbars, len(starts)-1)):
        a,b=starts[k],starts[k+1]
        seg=[]
        prev=a
        for s,d,p in notes:
            if a<=s<b:
                if s>prev: seg.append('r/'+str(s-prev))
                seg.append(f"{nm(p)}/{d if d.denominator==1 else str(d.numerator)+'/'+str(d.denominator)}")
                prev=s+d
        out.append(' '.join(seg))
    print(label, '||', ' | '.join(out))
if __name__=='__main__':
    for arg in sys.argv[1:]:
        kind,key=arg.split(':',1)
        r = mel.seed_tune(int(key)) if kind=='s' else mel.nmd_tune(key)
        show(arg + (' pickup' if r['pickup'] else ''), r['notes'], r['starts'], 18)
