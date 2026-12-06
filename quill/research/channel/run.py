"""Reproduce F.1487 F4 spot checks without editing existing QUILL modules."""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'real'))
from sim_real import Mode, K, PRE_LEN, FS, decode
import quill_rx as R
from watterson import PRESETS, transmit
from long_eq import pulse, decode_llr

def decode_result(mode, u, L):
    hard, _it, ok = decode(mode.code.H,np.clip(L,-30,30),60)
    err = int(np.count_nonzero(hard[:K] != u))
    return int(bool(ok) and err==0), err

def _noise(seed):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=int(3*FS)+PRE_LEN+100)+1j*rng.normal(size=int(3*FS)+PRE_LEN+100)
    return R.acquire(x)[0]

def test(unit):
    cond,snr,i,seed,threshold = unit
    preset = PRESETS.get(cond)
    rng = np.random.default_rng(np.random.SeedSequence((seed, list(PRESETS).index(cond)+1 if preset else 0,i)))
    mode = _MODES.setdefault('GM25', Mode('GM25')) if 'GM25' not in _MODES else _MODES['GM25']
    u,x = mode.tx(rng)
    lead = rng.uniform(.8,2.4)
    f0 = rng.uniform(-25,25)
    y,n0,g,ds = transmit(x,FS,snr,preset,rng,lead=lead,f0=f0)
    clean_n = int(.65*FS)
    metric,tau,fh = R.acquire(y)
    pick = int(min(abs(tau-n0-d) for d in ds)<=mode.gm.sps and abs(fh-f0)<2)
    observed = int(metric>=threshold)
    blind_ok,blind_err = decode_result(mode,u,mode.rx(y,tau,fh,clean_n)) if observed else (0,K)
    base_ok,base_err = decode_result(mode,u,mode.rx(y,n0,f0,clean_n))
    pilot_ok=pilot_err=oracle_ok=oracle_err=''
    if cond in ('mid_nvis','high_moderate','high_disturbed','mid_disturbed'):
        if ds not in _BASIS: _BASIS[ds] = pulse(mode.gm,ds)
        args = y,mode,n0,f0,clean_n,PRE_LEN,preset,_BASIS[ds]
        pilot_ok,pilot_err=decode_result(mode,u,decode_llr(*args))
        oracle_ok,oracle_err=decode_result(mode,u,decode_llr(*args,oracle=g))
    return [cond,snr,i,round(metric,5),observed,pick,round((tau-n0)/FS*1000,4),round(fh-f0,4),blind_ok,blind_err,base_ok,base_err,pilot_ok,pilot_err,oracle_ok,oracle_err]

_MODES={}
_BASIS={}
COLS='condition snr_db trial metric triggered acq_close timing_error_ms cfo_error_hz blind_ok blind_errors baseline_ok baseline_errors pilot_ok pilot_errors oracle_ok oracle_errors'.split()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--frames',type=int,default=10)
    p.add_argument('--snr',default='-10,-8,-6,-2,4,12')
    p.add_argument('--cond',default='awgn,'+','.join(PRESETS))
    p.add_argument('--jobs',type=int,default=4)
    p.add_argument('--seed',type=int,default=1847)
    p.add_argument('--noise-trials',type=int,default=256)
    p.add_argument('--out',default='spots.csv')
    a=p.parse_args()
    with ProcessPoolExecutor(a.jobs) as ex:
        metrics = list(ex.map(_noise, range(a.seed+10000,a.seed+10000+a.noise_trials),chunksize=2))
        # Training quantile, split sample by index. Validation estimates are
        # coarse; this is not a field false-alarm certification.
        train,holdout=metrics[::2],metrics[1::2]
        threshold=float(np.quantile(train,.98,method='higher'))
        print(f'threshold={threshold:.4f}; independent noise holdout {sum(v>=threshold for v in holdout)}/{len(holdout)}',flush=True)
        with open(a.out,'w',newline='') as f:
            wr=csv.writer(f, lineterminator="\n"); wr.writerow(COLS)
            units=[(cond,float(snr),i,a.seed,threshold) for snr in a.snr.split(',') for i in range(a.frames) for cond in a.cond.split(',')]
            for row in ex.map(test,units,chunksize=1):
                wr.writerow(row)
                f.flush()

if __name__=='__main__': main()
