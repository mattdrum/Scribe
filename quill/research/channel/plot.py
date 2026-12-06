"""Plot paired F4 frame decode counts and preamble acquisition outcomes."""
import argparse
import csv
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

def read(src):
    cells=defaultdict(list)
    with open(src,newline='') as f:
        for r in csv.DictReader(f):
            cells[r["condition"],float(r["snr_db"])].append(r)
    return cells

def mean(rows,arm):
    v=[int(r[arm]) for r in rows if r[arm]!='']
    return sum(v)/len(v) if v else np.nan

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('input',nargs='?',default='spots.csv')
    p.add_argument('output',nargs='?',default='spots.png')
    a=p.parse_args()
    cells=read(a.input)
    conds=list(dict.fromkeys(c for c,_ in cells))
    snrs=sorted({s for _,s in cells})
    fig,ax=plt.subplots(2,4,figsize=(12,6.4),sharex=True,sharey=True)
    keys={'blind_ok':'baseline blind','baseline_ok':'baseline known sync',
          'pilot_ok':'8-tap pilot, known sync and delay','oracle_ok':'8-tap known channel',
          'acq_close':'near-path TO and CFO'}
    for i,c in enumerate(conds):
        p=ax.flat[i]
        for j,(arm,label) in enumerate(keys.items()):
            vals=[mean(cells[c,s],arm) for s in snrs]
            if np.any(np.isfinite(vals)):
                p.plot(snrs,vals,marker=('o','s','^','D','x')[j],linestyle=':' if arm=='acq_close' else '-',label=label)
        p.set_title(c.replace('_',' '))
        p.set_xticks(snrs)
        p.set_ylim(-.04,1.04); p.grid(alpha=.2)
    for i in range(len(conds),len(ax.flat)):
        ax.flat[i].set_visible(False)
    pool={}
    for axes in ax.flat:
        handles, labels=axes.get_legend_handles_labels()
        pool.update(zip(labels,handles))
    fig.supxlabel('Input SNR in 2.5 kHz (dB)')
    fig.supylabel('Fraction of trials')
    fig.suptitle(f'QUILL F4 / F.1487 spot checks ({max(map(len,cells.values()))} trials per cell)')
    fig.legend(pool.values(),pool.keys(),loc='lower center',bbox_to_anchor=(.5,.035),ncol=3,fontsize=8)
    fig.tight_layout(rect=(.01,.09,1,.96))
    fig.savefig(a.output,dpi=170)

if __name__=='__main__': main()
