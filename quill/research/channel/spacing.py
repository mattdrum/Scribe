"""Paired weak-heartbeat / +30 dB adjacent-station receiver stress experiment."""
import argparse
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from functools import partial

import numpy as np
from numba import njit
from scipy.signal import fftconvolve, resample_poly

from flutter import FS, encode, normal_burst
from heartbeat_rx import receive
from lane_bank import FRONT, RATE, isolate
from no_net import Heartbeat
from watterson import PRESETS, transmit


@njit
def agc_adc(samples, attack_s=.005, release_s=.250, power=1.):
    # Wideband detector, 0.20 full-scale RMS target and signed 10-bit I/Q.
    attack = np.exp(-1/(attack_s*RATE))
    release = np.exp(-1/(release_s*RATE))
    result = np.empty_like(samples)
    restored = np.empty_like(samples)
    for i, sample in enumerate(samples):
        instantaneous = abs(sample)**2
        coefficient = attack if instantaneous > power else release
        power = coefficient*power + (1-coefficient)*instantaneous
        amplitude = .20 / np.sqrt(max(power, 1e-9))
        real = np.rint(min(1., max(-1., sample.real*amplitude))*511)/511
        imag = np.rint(min(1., max(-1., sample.imag*amplitude))*511)/511
        result[i] = real + 1j*imag
        restored[i] = result[i] / amplitude
    return result, restored


def station(hb, preset, rng):
    packet = hb.pack_compact()
    burst = normal_burst(encode(packet,len(packet)),len(packet))
    # Draw the same path, start and oscillator offsets for both spacings.
    lead = rng.uniform(.8, 1.2)
    faded, _, _, _ = transmit(burst, FS, np.inf, preset, rng, lead=lead,
                              f0=rng.uniform(-10,10), tail=.5)
    up = resample_poly(faded, 4, 1, window=("kaiser", 9))
    return np.pad(up, (0, int(9*RATE)-len(up)))


def run_trial(task, *, slow=False):
    seed, trial, profile = task
    rng = np.random.default_rng([seed, trial, int(profile=="mid_disturbed")])
    word = Heartbeat("N0SIM","FN31",trial%256,True)
    weak = station(word, PRESETS[profile], rng)
    strong = station(Heartbeat("N1SIM","FN20",trial%256), PRESETS[profile], rng)
    t = np.arange(len(weak))/RATE
    # -4 dB unfaded mean wanted SNR in 2,500 Hz.
    noise = (rng.normal(size=len(t))+1j*rng.normal(size=len(t)))*np.sqrt(RATE/(2*2500*10**(-.4)))
    # Common interferer waveforms fill the remaining lanes, one extra at 250 Hz.
    peers = [station(Heartbeat(f"N{j+2}SIM","FN20",trial%256), PRESETS[profile], rng)
             for j in range(8)]
    rows = []
    for spacing, lanes in ((250,10),(300,9)):
        if slow and spacing != 300:
            continue
        centers = spacing*(np.arange(lanes)-(lanes-1)/2)
        # Alternate low edge, interior, high edge and interior victims.
        k = (0, lanes//2-1, lanes-1, lanes//2)[trial%4]
        direction = 1 if trial%4 < 2 else -1
        center, neighbor = centers[k], centers[k+direction]
        wanted = fftconvolve(weak*np.exp(2j*np.pi*center*t), FRONT, mode="same")
        blocker = fftconvolve(strong*np.exp(2j*np.pi*neighbor*t), FRONT, mode="same")
        background = fftconvolve(noise, FRONT, mode="same")
        mix = wanted + background + 10**1.5*blocker
        leak = np.sum(abs(isolate(blocker,center))**2)
        reject = 10*np.log10(np.sum(abs(isolate(blocker,neighbor))**2)/leak)
        # Pre-AGC limiter, reference voltage 1 = unfaded wanted RMS.
        limit = 16.
        hot = np.clip(mix.real,-limit,limit)+1j*np.clip(mix.imag,-limit,limit)
        clipped = np.mean((abs(mix.real)>limit)|(abs(mix.imag)>limit))
        raw, restored = agc_adc(mix)
        hot_raw, hot_restored = agc_adc(hot)
        others = [c for c in centers if c not in (center, neighbor)]
        other_rf = sum(peer*np.exp(2j*np.pi*c*t) for peer,c in zip(peers, others))
        loaded = mix + fftconvolve(other_rf, FRONT, mode="same")
        if slow:
            # Same ADC and decoder. Compare quiet-start AGC with gain that
            # starts at the manual-gain reference before any packet arrives.
            for name, initial_power in (("slow_quiet", 1.), ("slow_headroom", (.2*128)**2)):
                samples, _ = agc_adc(loaded, 2., 10., initial_power)
                full_scale = np.mean((abs(samples.real)==1) | (abs(samples.imag)==1))
                got = receive(isolate(samples,center))
                rows.append((seed,trial,profile,spacing,k,int(trial%2==0),name,int(got==word),
                             round(reject,3),round(full_scale,7)))
            continue
        _, loaded_readback = agc_adc(loaded)
        loaded_hot = np.clip(loaded.real,-limit,limit)+1j*np.clip(loaded.imag,-limit,limit)
        _, loaded_overload = agc_adc(loaded_hot)
        loaded_clip = np.mean((abs(loaded.real)>limit)|(abs(loaded.imag)>limit))
        # Manual gain, signed 10-bit ADC, 12 dB of peak headroom above
        # the unfaded +30 dB blocker RMS (128 / 31.62).
        scale = 128.
        fixed = scale/511 * (np.rint(np.clip(loaded.real/scale,-1,1)*511)
                             + 1j*np.rint(np.clip(loaded.imag/scale,-1,1)*511))
        fixed_clip = np.mean((abs(loaded.real)>scale)|(abs(loaded.imag)>scale))
        fractions = {"overload":clipped, "overload_readback":clipped,
                     "loaded_overload":loaded_clip, "loaded_fixed":fixed_clip}
        for mode, signal in (("isolated", wanted+background), ("linear", mix),
                             ("agc_adc",raw), ("overload",hot_raw),
                             ("gain_readback",restored), ("overload_readback",hot_restored),
                             ("loaded_readback",loaded_readback), ("loaded_overload",loaded_overload),
                             ("loaded_fixed",fixed)):
            got = receive(isolate(signal, center))
            rows.append((seed,trial,profile,spacing,k,int(trial%2==0),mode,int(got==word),
                         round(reject,3), round(fractions.get(mode,0.),5)))
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seed",type=int,default=7501)
    p.add_argument("--trials",type=int,default=48)
    p.add_argument("--output",type=Path,default=Path("spacing.csv"))
    p.add_argument("--slow-agc",action="store_true")
    a = p.parse_args()
    if a.slow_agc and a.output == Path("spacing.csv"):
        a.output = Path("slow_agc.csv")
    with a.output.open("w",newline="") as f, ProcessPoolExecutor(4) as pool:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(("seed","trial","profile","spacing","lane","edge","receiver","exact","adj_rejection_db","adc_rail_fraction" if a.slow_agc else "clip_fraction"))
        for rows in pool.map(partial(run_trial,slow=a.slow_agc), ((a.seed,i,profile) for i in range(a.trials)
                                        for profile in ("mid_moderate","mid_disturbed"))):
            w.writerows(rows)
