"""Collect sample-level results: thresholds, degradation tables, acquisition, PA; plots + markdown."""
import numpy as np, json, glob, os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = {}
for f in glob.glob("results/*.json"):
    d = json.load(open(f))
    if isinstance(d, dict) and "res" in d: R[(d["mode"], d["scen"])] = d["res"]
def thr(res, target=0.1):
    s = np.array([r["snr"] for r in res]); m = np.array([r["mer"] for r in res]); n = res[0]["n"]
    o = np.argsort(s); s, m = s[o], m[o]
    lm = np.log10(np.maximum(m, 0.5 / n))
    for i in range(len(s) - 1, 0, -1):          # last crossing from above
        if m[i - 1] > target >= m[i]:
            a, b = lm[i - 1], lm[i]
            return float(s[i - 1] + (np.log10(target) - a) / (b - a) * (s[i] - s[i - 1]))
    return float("nan")
T = {k: thr(v) for k, v in R.items()}
SYM = {"F3": (-10.3, -8.8, -8.2), "F2": (-9.7, -8.1, -7.4)}   # earlier symbol-level genie results
NAMES = {"F3": "F3 4x80 Bd QPSK", "F2": "F2 8x40 Bd QPSK", "GM25": "F4 GMSK 500 b/s BT0.25", "GM20": "F4' GMSK 500 b/s BT0.2"}
L = []
L.append("### Real acquisition and tracking (threshold = SNR2500 at 10 % MER, acquisition failures counted as errors)\n")
L.append("| Mode | Channel | Symbol-level genie (earlier) | Sample-level genie sync | Real rx, rig impairments | Loss vs genie |")
L.append("| --- | --- | --- | --- | --- | --- |")
for m in ["F3", "F2", "GM25", "GM20"]:
    for j, ch in enumerate(["awgn", "1Hz", "2.5Hz"]):
        a = T.get((m, f"ideal_{ch}"), np.nan); b = T.get((m, f"rig_{ch}"), np.nan)
        s = f"{SYM[m][j]:.1f}" if m in SYM else "-"
        L.append(f"| {NAMES[m]} | {ch} | {s} | {a:.1f} | {b:.1f} | {b-a:+.1f} |")
L.append("\nRig impairments: initial offset uniform ±25 Hz, drift 0.1 Hz/s, TCXO-less phase noise (Wiener, -60 dBc/Hz at 10 Hz, plus 0.02 Hz/√s random-walk frequency), 50 ppm sample-clock error.\n")
L.append("### Drift sweep (rig impairments, drift varied)\n")
L.append("| Mode | Channel | 0.05 Hz/s | 0.1 Hz/s | 0.2 Hz/s | 0.5 Hz/s |")
L.append("| --- | --- | --- | --- | --- | --- |")
for m in ["F3", "GM25", "GM20"]:
    for ch in ["awgn", "1Hz"]:
        v = [T.get((m, f"drift{d}_{ch}"), np.nan) for d in (0.05,)] + [T.get((m, f"rig_{ch}"), np.nan)] + \
            [T.get((m, f"drift{d}_{ch}"), np.nan) for d in (0.2, 0.5)]
        L.append(f"| {NAMES[m]} | {ch} | " + " | ".join(f"{x:.1f}" for x in v) + " |")
# ---- acquisition
noise = np.array(json.load(open("results/acq_noise_0.json")))
THR = float(np.ceil(noise.max() * 20) / 20 + 0.05)
pfa_emp = float(np.mean(noise > THR))
ACQ = {}
for w in ["awgn", "1.0", "2.5"]:
    d = json.load(open(f"results/acq_pd_{w}.json"))
    ACQ[w] = (np.array([float(k) for k in d]), np.array([np.mean([o[0] > THR and o[1] for o in v]) for v in d.values()]))
def pd_at(w, snr): s, p = ACQ[w]; return float(np.interp(snr, s, p))
L.append(f"\n### Preamble acquisition\n\nDetector threshold {THR:.2f} (normalised Costas metric); 0 of {len(noise)} noise-only 3 s search windows exceeded it, so Pfa < {1/len(noise):.0e} per window (< 1 false alarm per {len(noise)*3/3600:.0f} h of monitoring per slot). Pd counts only detections with timing within ±4 ms and frequency within 2 Hz.\n")
L.append("| SNR2500 | " + " | ".join(f"{s:.0f}" for s in ACQ["awgn"][0]) + " |")
L.append("| --- " * (len(ACQ["awgn"][0]) + 1) + "|")
for w, nm in [("awgn", "Pd AWGN"), ("1.0", "Pd 1 Hz"), ("2.5", "Pd 2.5 Hz")]:
    L.append(f"| {nm} | " + " | ".join(f"{p:.3f}" for p in ACQ[w][1]) + " |")
L.append("\nPd at each mode's real operating threshold:\n")
L.append("| Mode | AWGN | 1 Hz | 2.5 Hz |\n| --- | --- | --- | --- |")
for m in ["F3", "F2", "GM25", "GM20"]:
    L.append(f"| {NAMES[m]} | " + " | ".join(f"{pd_at(w, T.get((m, f'rig_{c}'), np.nan)):.3f} @ {T.get((m, f'rig_{c}'), np.nan):.1f} dB"
                                          for w, c in [("awgn", "awgn"), ("1.0", "1Hz"), ("2.5", "2.5Hz")]) + " |")
# ---- PA
pm = json.load(open("results/pa_metrics.json"))
L.append("\n### PA nonlinearity (threshold in SNR referred to PA saturation power Psat = PEP; AWGN/1 Hz with real rx and rig impairments)\n")
L.append("| Signal | PA | IBO | Pavg/Psat | OBW99 | ACPR (adj. 500 Hz) | Mask excess | Thr AWGN (SNR_Psat) | Shift vs linear (avg-power terms) | Thr 1 Hz (SNR_Psat) |")
L.append("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
PA = {}
for m in ["F3", "F2"]:
    lin = T.get((m, "rig_awgn"), np.nan)
    for kind in ["rapp", "clip"]:
        for ibo in [1, 2, 3, 4, 6]:
            v = pm[f"{m}|{kind}|{ibo}"]; t = T.get((m, f"pa_{kind}{ibo}_awgn"), np.nan)
            t1 = T.get((m, f"pa_{kind}{ibo}_1Hz"), np.nan)
            PA[(m, kind, ibo)] = (t, t1, v)
            L.append(f"| {m} | {kind} | {ibo} dB | {v['pavg_pep_db']:.1f} dB | {v['obw99']:.0f} Hz | {v['acpr_db']:.1f} dBc | {v['mask_excess_db']:+.1f} dB | {t:.1f} | {t + v['pavg_pep_db'] - lin:+.1f} dB | " + (f"{t1:.1f}" if t1 == t1 else "-") + " |")
    v = pm[f"{m}|rapp|lin"]
    L.append(f"| {m} | linear (no clip) | - | {v['pavg_pep_db']:.1f} dB (peak) | {v['obw99']:.0f} Hz | {v['acpr_db']:.1f} dBc | 0 | {lin - v['pavg_pep_db']:.1f} | 0 | {T.get((m,'rig_1Hz'),np.nan) - v['pavg_pep_db']:.1f} |")
for g in ["GM25", "GM20"]:
    v = pm[f"{g}|clip|0"]
    L.append(f"| {g} | saturated (CE) | ≤0 | 0.0 dB | {v['obw99']:.0f} Hz | {v['acpr_db']:.1f} dBc | {v['mask_excess_db']:+.1f} dB | {T.get((g,'rig_awgn'),np.nan):.1f} | 0 | {T.get((g,'rig_1Hz'),np.nan):.1f} |")
open("results_tables.md", "w").write("\n".join(L) + "\n")
json.dump({"thr": {f"{k[0]}|{k[1]}": v for k, v in T.items()}, "acq_thr": THR}, open("results/summary.json", "w"), indent=1)
print("\n".join(L))
# ---- plots
cols = {"F3": "C0", "F2": "C1", "GM25": "C2", "GM20": "C3"}
fig, ax = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
for j, ch in enumerate(["awgn", "1Hz", "2.5Hz"]):
    for m in cols:
        for sc, ls in [("ideal", "--"), ("rig", "-")]:
            r = R.get((m, f"{sc}_{ch}"))
            if not r: continue
            s = [x["snr"] for x in r]; e = [max(x["mer"], 1e-3) for x in r]
            ax[j].semilogy(s, e, ls, color=cols[m], marker="o" if sc == "rig" else None, ms=3,
                           label=f"{NAMES[m]} ({'real rx + rig' if sc == 'rig' else 'genie sync'})")
    ax[j].axhline(0.1, color="k", lw=0.5); ax[j].set_title(f"QUILL-HF fast level, {ch}"); ax[j].set_xlabel("SNR in 2500 Hz (avg power) [dB]")
    ax[j].grid(True, which="both", alpha=0.3); ax[j].set_ylim(1e-3, 1.1)
ax[0].set_ylabel("message error rate (1000 B)"); ax[2].legend(fontsize=6.5)
plt.tight_layout(); plt.savefig("../plot_real_mer.png", dpi=110); plt.close()
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
for w, nm in [("awgn", "AWGN"), ("1.0", "2-path 1 Hz"), ("2.5", "2-path 2.5 Hz")]:
    ax[0].plot(ACQ[w][0], ACQ[w][1], "o-", label=nm)
for m in ["F3", "GM25"]:
    ax[0].axvline(T.get((m, "rig_1Hz"), np.nan), ls=":", color=cols[m], label=f"{NAMES[m]} threshold (1 Hz)")
ax[0].set_xlabel("SNR in 2500 Hz [dB]"); ax[0].set_ylabel("Pd (detect + correct t/f)"); ax[0].grid(alpha=0.3); ax[0].legend(fontsize=7)
ax[0].set_title(f"Costas preamble acquisition, Pfa < {1/len(noise):.0e} per 3 s window")
xs = np.sort(noise); ax[1].semilogy(xs, 1 - np.arange(len(xs)) / len(xs)); ax[1].axvline(THR, color="r")
ax[1].set_xlabel("normalised Costas metric (noise only, max over 3 s x ±30 Hz)"); ax[1].set_ylabel("P(max metric > x)"); ax[1].grid(alpha=0.3)
plt.tight_layout(); plt.savefig("../plot_acq.png", dpi=110); plt.close()
fig, ax = plt.subplots(1, 2, figsize=(12, 4.2))
for m, c in [("F3", "C0"), ("F2", "C1")]:
    for kind, ls in [("rapp", "-"), ("clip", "--")]:
        ib = [1, 2, 3, 4, 6]
        ax[0].plot(ib, [PA[(m, kind, i)][0] for i in ib], ls, color=c, marker="o", label=f"{m} {kind}")
        ax[1].plot(ib, [PA[(m, kind, i)][2]["acpr_db"] for i in ib], ls, color=c, marker="o", label=f"{m} {kind}")
    lin = T.get((m, "rig_awgn"), np.nan) - pm[f"{m}|rapp|lin"]["pavg_pep_db"]
    ax[0].axhline(lin, color=c, lw=0.6, ls=":", label=f"{m} linear, PEP at signal peak")
for g, c in [("GM25", "C2"), ("GM20", "C3")]:
    ax[0].axhline(T.get((g, "rig_awgn"), np.nan), color=c, label=f"{NAMES[g]} (CE)")
    ax[1].axhline(pm[f"{g}|clip|0"]["acpr_db"], color=c, label=f"{NAMES[g]} (CE)")
ax[1].axhline(-30, color="k", lw=0.6)
ax[0].set_xlabel("input backoff from saturation, rel. RMS [dB]"); ax[0].set_ylabel("SNR_Psat at 10 % MER, AWGN [dB]"); ax[0].legend(fontsize=7); ax[0].grid(alpha=0.3)
ax[1].set_xlabel("input backoff [dB]"); ax[1].set_ylabel("power in adjacent 500 Hz slot [dBc]"); ax[1].legend(fontsize=7); ax[1].grid(alpha=0.3)
ax[0].set_title("Equal-PEP sensitivity vs PA backoff"); ax[1].set_title("Spectral regrowth")
plt.tight_layout(); plt.savefig("../plot_pa.png", dpi=110); plt.close()
sp = json.load(open("results/pa_spectra.json"))
plt.figure(figsize=(8, 4.5))
for k in ["F3|rapp|lin", "F3|rapp|2", "F3|rapp|4", "F3|clip|4", "GM25|rapp|lin", "GM20|rapp|lin", "PRE|rapp|lin"]:
    if k in sp:
        f, p = sp[k]; kk = k.replace("|rapp|lin", " (linear/CE)").replace("|", " ")
        plt.plot(f, np.convolve(p, np.ones(5) / 5, "same"), lw=0.8, label=kk)
fm = np.linspace(-1000, 1000, 2001); a = np.abs(fm)
plt.plot(fm, np.where(a <= 250, 0, np.where(a <= 300, -20, np.where(a <= 450, -30, -40))), "k", lw=1.2, label="proposed 500 Hz slot mask")
plt.ylim(-80, 5); plt.xlim(-1000, 1000); plt.xlabel("Hz from slot centre"); plt.ylabel("PSD rel. in-band peak [dB]"); plt.legend(fontsize=7); plt.grid(alpha=0.3)
plt.title("Fast-level spectra (PA input backoff in dB)"); plt.tight_layout(); plt.savefig("../plot_pa_spectra.png", dpi=110)
