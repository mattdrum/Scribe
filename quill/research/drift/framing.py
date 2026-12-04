"""Experimental F4 synchronization burst, postamble and header simulation."""
import argparse
import binascii
import json
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly

HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parents[1]/"real"),str(HERE.parents[1])]
import quill_rx as rx
from quill_phy import FS, PRE_LEN, PRE_SPS, PRE_TONES, PRE_SPACING, GMSK, channel, gen_preamble, rrc

GM=GMSK(BT=.25)
BLOCK=44
REPS=10

def ramp(m):
    return np.sin(np.linspace(0,np.pi/2,m,endpoint=True))**2

def fsk(tones,sigma_ms=0.):
    f = np.repeat((tones-3)*PRE_SPACING,PRE_SPS)
    if sigma_ms: f=gaussian_filter1d(f, sigma_ms*FS/1000,mode="nearest")
    return np.exp(2j*np.pi*np.cumsum(f)/FS)

def pre(smooth):
    if not smooth: return gen_preamble()
    x = fsk(PRE_TONES,2)
    x[:20] *= ramp(20)
    return x

def post(smooth):
    x = fsk(PRE_TONES[:7][::-1],2 if smooth else 0)
    if smooth: x[-20:] *= ramp(20)[::-1]
    return x

def connect(a,b):
    # Phase alignment removes abrupt transitions; amplitude taper remains.
    # Angle of zero is arbitrary; the junction samples used here are nonzero.
    return np.concatenate([a,b*np.exp(1j*(np.angle(a[-1])-np.angle(b[0])))])

def trellis():
    states=np.arange(64)[:,None]
    reg=(states<<1)|np.arange(2)[None,:]
    gen=(0o171,0o133)
    out=np.stack([np.vectorize(lambda x:int(x).bit_count()%2)(reg&g) for g in gen],axis=-1)
    return reg&63,out

NEXT,OUT=trellis()
NST,T=64,38
REG=np.arange(NST)
SRC=np.stack([REG//2,REG//2+32],axis=1)
IN=REG%2
SYMBOLS=1.-2.*OUT[SRC,IN[:,None],:]
PLEN=REPS*(BLOCK-GM.npil)
PERM=np.random.default_rng(8121).permutation(PLEN)
RMAP=np.tile(np.arange(2*T),int(np.ceil(PLEN/(2*T))))[:PLEN][PERM]

def conv_encode(bits):
    s=0; out=[]
    for b in np.r_[bits,np.zeros(6,dtype=np.uint8)]:
        out.extend(OUT[s,b]); s=NEXT[s,b]
    return np.array(out,dtype=np.uint8)

def conv_decode(llr):
    agg=np.zeros(2*T)
    np.add.at(agg,RMAP,llr)
    score=np.full(NST,-np.inf);score[0]=0
    track=[]
    for pair in agg.reshape(-1,2):
        cand=score[SRC]+SYMBOLS@pair
        ix=cand.argmax(1)
        score=cand[REG,ix]
        track.append(SRC[REG,ix])
    res=[]; state=0
    for prv in track[::-1]:
        res.append(IN[state]);state=prv[state]
    return np.array(res[::-1][:32],dtype=np.uint8)

def header_symbols(word,coded):
    raw=word.to_bytes(2,"big")
    crc=binascii.crc_hqx(raw,0xffff).to_bytes(2,"big")
    bits=np.unpackbits(np.frombuffer(raw+crc,dtype=np.uint8))
    if coded:
        data=(1-2.*conv_encode(bits)[RMAP]).reshape(REPS,-1)
    else:
        data=np.tile(np.r_[1-2.*bits,np.ones(BLOCK-GM.npil-len(bits))],(REPS,1))
    sym=np.concatenate([np.tile(GM.pilot,(REPS,1)),data],axis=1).ravel()
    return sym

def header(word,coded):
    return GM.modulate(header_symbols(word,coded))

def hdr_decode(y,tau,fhat,coded):
    sps=GM.sps
    t=(np.arange(len(y))-tau)/FS
    z=np.convolve(y*np.exp(-2j*np.pi*fhat*t),rrc(.5,sps,6),"same")
    n0=tau+PRE_LEN+1
    s2=max(rx.noise_var(z[200:tau-200]),1e-12)
    z=resample_poly(z,4,1)
    zz=np.arange(len(z))/4
    def smp(p): return (np.interp(p,zz,z.real)+1j*np.interp(p,zz,z.imag))/np.sqrt(s2)
    k=np.arange(REPS*BLOCK)
    pidx=np.arange(REPS)[:,None]*BLOCK+np.arange(GM.npil)[None,:]
    core=np.arange(2,GM.npil-2)
    pc=pidx[:,core]
    rot=(1j)**(-(k%4))
    shifts=np.arange(-3*sps,3*sps+1)
    p=np.array([np.abs(np.sum(smp(n0+pc*sps+d)*rot[pc]*GM.pilot[core],axis=1))**2 for d in shifts]).mean(1)
    p=np.maximum(p-np.percentile(p,25),0)
    pk=shifts[np.argmax(np.convolve(p,np.ones(sps+1),"same"))]
    w=np.where(abs(shifts-pk)<=1.5*sps,p,0)
    center=shifts@w/w.sum() if w.sum() else pk
    r=smp(n0+k*sps+center-sps/2)*rot
    e=np.arange(2,GM.npil-1)
    a=GM.pilot
    A=np.stack([a[e+1],a[e],a[e-1],a[e-2]],axis=1)
    G=r[pidx[:,e]]@np.linalg.pinv(A).T
    cov=np.diag(np.linalg.inv(A.T@A))
    gpow=np.maximum(np.mean(abs(G)**2,axis=0)-cov,1e-4)
    centers=pidx[:,GM.npil//2]/GM.rb
    g=np.array([rx.wiener_matrix(k/GM.rb,centers,cov[j]/gpow[j])[0]@G[:,j] for j in range(4)]).T
    o=np.r_[0j,r[:-1]]
    g=np.concatenate([g[:1],g[:-1]])
    la=np.zeros(len(k)); la[pidx.ravel()]=30*np.tile(a,REPS)
    app=rx.bcjr4(o,g,1.,la)
    data=app.reshape(REPS,BLOCK)[:,GM.npil:]
    bits=conv_decode(data.ravel()) if coded else (data[:,:32].sum(0)<0).astype(np.uint8)
    raw=np.packbits(bits).tobytes()
    return int.from_bytes(raw[:2],"big"), binascii.crc_hqx(raw[:2],0xffff)==int.from_bytes(raw[2:],"big")

def run(args):
    rows=[]
    for fd in (0.,1.,2.5):
      for si,snr in enumerate(args.snr):
        for smooth,coded in ((False,False),(True,False),(True,True)):
          # Legacy acquire uses a fixed Costas STFT bank and PRE for its
          # fine correlation. Keep the coarse bank identical; swap template.
          preamble=pre(smooth)
          acq=ok=crcwrong=0
          for i in range(args.frames):
            rng=np.random.default_rng(np.random.SeedSequence([args.seed,int(fd*10),si,i]))
            word=int(rng.integers(0,1<<16));f0=rng.uniform(-25,25)
            data=GM.modulate(1-2.*rng.integers(0,2,1500))
            x=connect(connect(connect(preamble,header(word,coded)),data),post(smooth))
            y,n0=channel(x,snr,rng,fd=fd,f0=f0,drift=.5,pn=True,ppm=50)
            metric,tau,fh=rx.acquire(y, template=preamble)
            if metric < 2.15 or abs(n0-tau)>8 or abs(fh-(f0+.5*(n0/FS+.56)))>=2:
                continue
            acq+=1
            got,valid=hdr_decode(y,tau,fh,coded)
            ok+=got==word and valid
            crcwrong+=valid and got!=word
          row=dict(fd=fd,snr=snr,smooth=smooth,coded=coded,n=args.frames,acq_ok=acq,header_ok=ok,crc_false_accept=crcwrong)
          print(row,flush=True);rows.append(row)
          args.output.write_text(json.dumps(dict(seed=args.seed,points=rows),indent=1)+"\n")
    return rows

def spectrum(signal):
    p=abs(np.fft.fftshift(np.fft.fft(signal,n=16000)))**2
    f=np.fft.fftshift(np.fft.fftfreq(len(p),1/FS))
    return f,p

def plot(rows,path):
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(2,2,figsize=(10,7),layout="constrained")
    spectra={}
    for ax,kind,make in [(axs[0,0],"Preamble",pre),(axs[0,1],"Postamble",post)]:
      for smooth in (False,True):
        x=make(smooth)
        # Do not penalize the interior packet boundary as if it hit silence.
        # Apply identical analysis taper at that boundary on both candidates.
        if kind=="Preamble": x[-200:]*=ramp(200)[::-1]
        else: x[:80]*=ramp(80)
        f,p=spectrum(x)
        c=np.cumsum(p)/p.sum()
        bw=f[np.searchsorted(c,.995)]-f[np.searchsorted(c,.005)]
        oob=p[abs(f)>250].sum()/p.sum()
        label="smoothed" if smooth else "hard"
        spectra[kind.lower()+"_"+label]={"OBW99_Hz":float(bw),"outside_250_dBc":float(10*np.log10(oob))}
        ax.plot(f,10*np.log10(np.maximum(p/p.max(),1e-11)),label=label)
      ax.set(xlim=(-650,650),ylim=(-80,2),xlabel="Baseband frequency (Hz)",ylabel="Relative power (dB)",title=kind+" edge spectrum");ax.legend()
    for ch in sorted({r["fd"] for r in rows}):
      for smooth,coded in ((False,False),(True,False),(True,True)):
        rr=sorted((r for r in rows if r["fd"]==ch and r["smooth"]==smooth and r["coded"]==coded),key=lambda r:r["snr"])
        for ax,k,ttl in [(axs[1,0],"acq_ok","Acquisition probability"),(axs[1,1],"header_ok","Joint acquisition + header success")]:
          ax.plot([r["snr"] for r in rr],[r[k]/r["n"] for r in rr],("s-" if coded else "o:") if smooth else ".--",color=f"C{[0,1,2.5].index(ch)}",
                  label=f'{ch:g} Hz {"conv" if coded else ("smooth" if smooth else "hard")}')
          ax.set(xlabel="SNR (dB, 2500 Hz reference)",title=ttl,ylim=(-.04,1.04));ax.grid(alpha=.25);ax.legend(fontsize=7)
    fig.savefig(path,dpi=160)
    return spectra

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--frames",type=int,default=80)
    p.add_argument("--snr",type=float,nargs="+",default=[-14,-12,-10,-8,-6,-4,-2])
    p.add_argument("--seed",type=int,default=12209)
    p.add_argument("--output",type=Path,default=HERE/"framing_results.json")
    args=p.parse_args()
    rows=run(args)
    spectra=plot(rows,args.output.with_suffix(".png"))
    args.output.write_text(json.dumps(dict(seed=args.seed,points=rows,spectra=spectra),indent=1)+"\n")
