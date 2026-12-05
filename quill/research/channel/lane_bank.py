"""Simultaneous compact heartbeats in a 2.7 kHz model passband."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import numpy as np
from scipy.signal import fftconvolve, firwin, resample_poly, welch

from flutter import FS, encode, normal_burst
from heartbeat_rx import receive
from no_net import Heartbeat
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"bandwidth"))
from measure import NFFT, widths

RATE = 4*FS
CENTERS = 250*(np.arange(10)-4.5)
FILTER = firwin(1025, 125, fs=RATE, window=("kaiser", 8.))
FRONT = firwin(513, 1350, fs=RATE, window=("kaiser", 8.))


def isolate(x, center):
    n = np.arange(len(x))
    return resample_poly(x*np.exp(-2j*np.pi*center*n/RATE), 1, 4, window=FILTER)


def trial(task):
    seed, i = task
    rng = np.random.default_rng([seed, i])
    count = int(9*RATE)
    time = np.arange(count)/RATE
    transmitted, individual, words, rejection, single_width = [], [], [], [], []
    for lane, center in enumerate(CENTERS):
        hb = Heartbeat(f"N{lane}SIM", "FN31", i, bool(lane%2), report=(i, -8))
        packet = hb.pack_compact()
        base = normal_burst(encode(packet,len(packet)),len(packet))
        up = resample_poly(base, 4, 1, window=("kaiser", 9))
        start = int(rng.uniform(.8,1.2)*RATE)
        carrier = center+rng.uniform(-10,10)
        wave = np.zeros(count, complex)
        wave[start:start+len(up)] = up*np.exp(1j*(rng.uniform(-np.pi,np.pi)+2*np.pi*carrier*time[start:start+len(up)]))
        transmitted.append(wave)
        _, psd = welch(base, fs=FS, nperseg=256, noverlap=192, nfft=NFFT, detrend=False,
                       return_onesided=False)
        single_width.append(widths(np.fft.fftshift(psd))[4])
        # Each station passes through the same receiver front end. Linearity
        # allows summing after this step for all the simultaneous test cases.
        wave = fftconvolve(wave, FRONT, mode="same")
        wanted = np.sum(abs(isolate(wave, center))**2)
        leak = max(np.sum(abs(isolate(wave, center+offset))**2) for offset in (-250,250))
        rejection.append(10*np.log10(wanted/leak))
        individual.append(wave)
        words.append(hb)
    noise = (rng.normal(size=count)+1j*rng.normal(size=count))*np.sqrt(RATE/(2*2500*10**(-.8)))
    noise = fftconvolve(noise, FRONT, mode="same")
    rows = []
    for case in ("isolated","ten_equal","ten_near_far"):
        gains = np.ones(10)
        if case == "ten_near_far":
            gains[::2] = 10**(18/20)
        mix = noise + np.dot(gains, individual)
        lo = hi = ""
        if case != "isolated":
            # Noiseless aggregate prior to the simulated receiver filter.
            _, psd = welch(np.dot(gains, transmitted), fs=RATE, nperseg=1024, noverlap=768,
                           nfft=NFFT, detrend=False, return_onesided=False)
            _, _, low, high, _, _ = widths(np.fft.fftshift(psd))
            lo, hi = round(low*RATE/FS,3), round(high*RATE/FS,3)
        for lane, center in enumerate(CENTERS):
            x = noise+individual[lane] if case == "isolated" else mix
            word = receive(isolate(x,center))
            rows.append((seed,i,case,lane,center,round(20*np.log10(gains[lane])),int(word is not None),
                         int(word == words[lane]),round(rejection[lane],3),len(base)/FS,round(single_width[lane],3),lo,hi))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed", type=int, default=7401)
    p.add_argument("--trials", type=int, default=12)
    p.add_argument("--output", type=Path, default=Path("lane_bank.csv"))
    a = p.parse_args()
    if a.trials < 1:
        p.error("positive trial count required")
    with a.output.open("w",newline="") as f, ProcessPoolExecutor(4) as pool:
        writer = csv.writer(f,lineterminator="\n")
        writer.writerow(("seed","trial","case","lane","center_hz","boost_db","accepted","exact",
                         "adjacent_rejection_db","heartbeat_s","lane_mean26_hz","aggregate_lo_hz","aggregate_hi_hz"))
        for rows in pool.map(trial, [(a.seed,i) for i in range(a.trials)]):
            writer.writerows(rows)
