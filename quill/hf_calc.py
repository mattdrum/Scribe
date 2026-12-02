"""HF single-block SCRIBE: candidate table, reference modes, plots. Uses capacity.json and
sim_results_*.json (10 % MER crossings). Run after sim.py. Writes hf_tables.md + PNGs."""
import json, glob, math
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

CAP = json.load(open("capacity.json"))
SIM = {}
for f in glob.glob("sim_results_*.json"): SIM.update(json.load(open(f)))
PAY = [48, 200, 500, 1000]; OVH = 12          # 8 B header (version, length, callsign...) + CRC-32
SYNC = 1 / 12; SYNC_DB = 10 * math.log10(1 / (1 - SYNC))
PRACT = 0.5                                     # real sync/freq tracking loss vs genie sim (est.)
USABLE = 2500.0                                 # usable audio passband of a 2.7 kHz SSB filter

def cross10(name):
    if name not in SIM: return None
    pts = sorted(SIM[name])
    for (s0, p0, _), (s1, p1, _) in zip(pts, pts[1:]):
        if p0 >= 0.1 >= p1:
            if p0 == p1: return s0
            l0, l1 = math.log10(max(p0, 1e-3)), math.log10(max(p1, 1e-3))
            return s0 + (math.log10(0.1) - l0) / (l1 - l0) * (s1 - s0)
    return None

def snr_from_ebn0(ebn0, rb): return ebn0 + 10 * math.log10(rb / 2500)
def ebn0_from_snr(snr, rb): return snr - 10 * math.log10(rb / 2500)

def fmt(t):
    if t < 60: return f"{t:.0f} s"
    if t < 3600: return f"{t/60:.1f} min"
    return f"{t/3600:.1f} h"

class Design:
    def __init__(s, key, name, M, rs, rate, slot, bw, kind="BICM", coherent=False, pilot=0.0,
                 sim_awgn=None, sim_fade=None, fade_extra=0.5, note=""):
        s.__dict__.update(locals()); del s.__dict__["s"]
        bps = 1 if coherent else int(math.log2(M))
        ovh = (1 - pilot) if coherent else (1 - SYNC)
        s.rb = rs * bps * rate * ovh
        s.nch = int(USABLE // slot)
        # sensitivity at 10 % MER, K = 2048 bits (256 B tier); sim (genie sync) or model
        if sim_awgn and cross10(sim_awgn) is not None:
            s.awgn = cross10(sim_awgn); s.awgn_src = "sim"
        else:
            tag = f"awgn {M}FSK r{rate:.2f} {kind}"
            s.awgn = snr_from_ebn0(CAP[tag] + 0.9 + SYNC_DB, s.rb); s.awgn_src = "model"
        if sim_fade and cross10(sim_fade) is not None:
            s.fade = cross10(sim_fade); s.fade_src = "sim"
        else:
            d = CAP[f"rayleigh {M}FSK r{rate:.2f} {kind}"] - CAP[f"awgn {M}FSK r{rate:.2f} {kind}"]
            s.fade = s.awgn + d + fade_extra; s.fade_src = "model"
    def airtime(s, L):
        K = (L + OVH) * 8
        return 1.0 + K / s.rb       # 1 s start guard / ramp + whole block

D = [
    Design("H1", "H1 8-GFSK 6.25 Bd r1/2 (JS8-width)", 8, 6.25, 1/2, 62.5, 50,
           sim_awgn="H1 8FSK r1/2 K2048 AWGN", sim_fade="H1 8FSK r1/2 K2048 2-path 1Hz/2ms"),
    Design("H2", "H2 16-GFSK 6.25 Bd r1/3 (recommended, robust)", 16, 6.25, 1/3, 156.25, 100,
           sim_awgn="H2 16FSK r1/3 K2048 AWGN", sim_fade="H2 16FSK r1/3 K2048 2-path 1Hz/2ms"),
    Design("H2f", "H2 16-GFSK 6.25 Bd r1/2 (recommended, fast)", 16, 6.25, 1/2, 156.25, 100,
           sim_awgn="H2 16FSK r1/2 K2048 AWGN"),
    Design("H3", "H3 32-GFSK 7.8125 Bd r1/2", 32, 7.8125, 1/2, 312.5, 250,
           sim_awgn="H3 32FSK r1/2 K2048 AWGN", sim_fade="H3 32FSK r1/2 K2048 2-path 1Hz/2ms"),
    Design("H4", "H4 64-FSK 9.375 Bd GF(64) LDPC r1/2", 64, 9.375, 1/2, 625, 600, kind="CM"),
    Design("H5", "H5 coherent BPSK 31.25 Bd r1/4, 20 % pilots", 2, 31.25, 1/4, 62.5, 40, coherent=True, pilot=0.2,
           sim_awgn="H5 BPSK r1/4 K2048 AWGN", sim_fade="H5 BPSK r1/4 K2048 2-path 1Hz/2ms"),
]

# Reference modes: published thresholds; binary payload carriage per frame is an estimate.
REF = [  # name, BW Hz, threshold dB, bytes/frame, frame period s (wall), source
    ("FT8", 50, -21.0, 9, 15, "https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html (Table 7)"),
    ("JS8 Normal (claimed -24)", 50, -24.0, 12, 15, "https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html"),
    ("JS8 Fast", 80, -20.0, 12, 10, "JS8Call guide"),
    ("JS8 40 (Turbo)", 160, -18.0, 12, 6, "JS8Call guide"),
    ("Q65-60A", 108, -27.6, 9, 60, "WSJT-X Table 7"),
    ("Q65-30A", 217, -24.8, 9, 30, "WSJT-X Table 7"),
    ("Olivia 8/250", 250, -14.0, 1.1, 1, "https://www.w1hkj.org/modes/olivia.htm (base64 payload, 1.46 char/s)"),
    ("Olivia 32/1000", 1000, -12.0, 3.05 * 0.75, 1, "w1hkj Olivia table (24 wpm, base64)"),
    ("VARA HF 500 (ARQ; N5TW chart: ~1.0-1.4 KB/min still at -5 dB, chart ends there)", 500, -5.0, 20, 1, "[wlsim] p.12 chart; sigidwiki VARA_HF; +12 s connect"),
]
def ref_air(bpf, per, L): return math.ceil(L / bpf) * per if per > 1 else (L / bpf + (12 if bpf > 50 else 0))

out = []; P = out.append
P("| Design | Occupied BW | Slot | Sub-channels per 2.7 kHz SSB | Symbol rate | Net rate | Eb/N0 @10% MER (AWGN) | SNR2500 @10% MER AWGN | 2-path Rayleigh 1 Hz/2 ms | " + " | ".join(f"{p} B" for p in PAY) + " |")
P("| --- " * (9 + len(PAY)) + "|")
for d in D:
    eb = ebn0_from_snr(d.awgn, d.rb)
    P(f"| {d.name} | {d.bw} Hz | {d.slot:g} Hz | {d.nch} | {d.rs:g} Bd | {d.rb:.2f} b/s ({d.rb/8:.2f} B/s) | {eb:.1f} dB | "
      f"{d.awgn:.1f} dB ({d.awgn_src}) | {d.fade:.1f} dB ({d.fade_src}) | " + " | ".join(fmt(d.airtime(p)) for p in PAY) + " |")
P("")
P(f"Sensitivity is for a K = 2048-bit block (256 B tier) with genie sync; add ~{PRACT} dB for real sync/tracking. "
  "Airtime = 1 s ramp + (payload + 12 B) x 8 / net rate (LDPC shortening, so no tier padding).")
P("")
P("| Reference mode | BW | Threshold (2500 Hz) | Implied Eb/N0 (wall-clock rate) | Net binary rate (est.) | " + " | ".join(f"{p} B" for p in PAY) + " | source |")
P("| --- " * (5 + len(PAY) + 1) + "|")
for n, bw, th, bpf, per, src in REF:
    rate = bpf / per * 8
    eb = "<= 3.4 dB (chart floor, ARQ)" if "VARA" in n else f"{ebn0_from_snr(th, rate):.1f} dB"
    P(f"| {n} | {bw} Hz | {th:g} dB | {eb} | {rate/8:.2f} B/s | " +
      " | ".join(fmt(ref_air(bpf, per, p)) for p in PAY) + f" | {src} |")

class Fast:
    def __init__(s, key, name, rb, bw, slot, pre, simname, extra=""):
        s.key, s.name, s.rb, s.bw, s.slot, s.pre, s.sim, s.extra = key, name, rb, bw, slot, pre, simname, extra
        s.nch = int(USABLE // slot)
        s.s = {c: cross10(f"{simname} {c} K8096") for c in ("awgn", "0.5Hz", "1Hz", "2.5Hz")}
    def airtime(s, L): return s.pre + (L + OVH) * 8 / s.rb
FAST = [
    Fast("F1", "F1 noncoherent 4-FSK 110 Bd, r0.68", 110 * 2 * 0.68 * 11 / 12, "440 Hz", 500, 1.0, "F1"),
    Fast("F2", "F2 8-carrier coherent QPSK 40 Bd/car, pilots 1/5, r0.275", 8 * 40 * 0.8 * 2 * 0.275, "400 Hz", 450, 2.0, "F2"),
    Fast("F3", "F3 4-carrier coherent QPSK 80 Bd/car, pilots 1/8, r0.25", 4 * 80 * 0.875 * 2 * 0.25, "400 Hz", 450, 2.0, "F3"),
]
def f1(x): return "n/a" if x is None else f"{x:.1f}"
F = []; Q = F.append
Q("| Design | BW | Sub-ch. per 2.7 kHz | Net rate | Eb/N0 AWGN | SNR2500 @10% MER: AWGN | 0.5 Hz | 1 Hz | 2.5 Hz | " + " | ".join(f"{p} B" for p in PAY) + " |")
Q("| --- " * (9 + len(PAY)) + "|")
for f in FAST:
    eb = ebn0_from_snr(f.s["awgn"], f.rb) if f.s["awgn"] is not None else float("nan")
    Q(f"| {f.name} | {f.bw} | {f.nch} | {f.rb:.0f} b/s ({f.rb/8:.1f} B/s) | {eb:.1f} dB | {f1(f.s['awgn'])} dB | {f1(f.s['0.5Hz'])} dB | {f1(f.s['1Hz'])} dB | {f1(f.s['2.5Hz'])} dB | " + " | ".join(fmt(f.airtime(p)) for p in PAY) + " |")
open("fast_tables.md", "w").write("\n".join(F) + "\n"); print("\n".join(F))
open("hf_tables.md", "w").write("\n".join(out) + "\n")
print("\n".join(out))

# ---- plot 1: sensitivity vs airtime for 200 B and 1000 B (HF + refs + VHF weak-signal)
fig, ax = plt.subplots(figsize=(10, 6.5))
for L, mk in ((200, "o"), (1000, "s")):
    for d in D:
        ax.scatter(d.airtime(L), d.awgn, marker=mk, s=60, color="C0" if d.key.startswith("H2") else "C1")
        ax.annotate(f"{d.key} {L}B", (d.airtime(L), d.awgn), fontsize=7, xytext=(4, 3), textcoords="offset points")
        ax.plot([d.airtime(L)] * 2, [d.awgn, d.fade], color="gray", lw=0.8)
    for n, bw, th, bpf, per, src in REF:
        ax.scatter(ref_air(bpf, per, L), th, marker=mk, s=40, color="C3", alpha=0.7)
        ax.annotate(f"{n.split(' (')[0]} {L}B", (ref_air(bpf, per, L), th), fontsize=6, color="C3", xytext=(4, -8), textcoords="offset points")
for f in FAST:
    for L, mk in ((200, "o"), (1000, "s")):
        if f.s["awgn"] is None: continue
        ax.scatter(f.airtime(L), f.s["awgn"], marker=mk, s=70, color="C4", edgecolor="k")
        ax.annotate(f"{f.key} {L}B", (f.airtime(L), f.s["awgn"]), fontsize=7, color="C4", xytext=(4, 3), textcoords="offset points")
        if f.s["1Hz"] is not None: ax.plot([f.airtime(L)] * 2, [f.s["awgn"], f.s["1Hz"]], color="C4", lw=0.8, alpha=0.6)
# VHF/UHF weak-signal / B rows (from vhf_calc) for context
for n, th, t200, t1000 in (("B2 tropo (VHF)", -10.3, 22, 101), ("B2 EME-A (VHF)", -20.0, 210, 948)):
    ax.scatter([t200, t1000], [th, th], marker="^", color="C2"); ax.annotate(n, (t1000, th), fontsize=7, color="C2")
ax.set_xscale("log"); ax.set_xlabel("airtime, seconds (log)  - circles 200 B, squares 1000 B")
ax.set_ylabel("SNR in 2500 Hz for 10 % message error (dB, lower is better)")
ax.set_title("SCRIBE / QUILL-HF single-block modes: sensitivity vs airtime (gray bar = AWGN to 2-path Rayleigh 1 Hz/2 ms)")
ax.axhline(-20, ls=":", color="k", lw=0.8); ax.grid(alpha=0.3); ax.invert_yaxis()
fig.tight_layout(); fig.savefig("plot_sensitivity_vs_airtime.png", dpi=130)

# ---- plot 2: sim curves
fig, ax = plt.subplots(figsize=(10, 6))
for i, (name, pts) in enumerate(sorted(SIM.items())):
    pts = sorted(pts); x = [p[0] for p in pts]; y = [max(p[1], 1e-3) for p in pts]
    ax.semilogy(x, y, marker="o", ms=3, label=name, ls="-" if "AWGN" in name else "--",
                color=plt.cm.tab20(i % 20))
ax.axhline(0.1, color="k", lw=0.8, ls=":"); ax.set_ylim(1e-3, 1.1)
ax.set_xlabel("SNR in 2500 Hz (dB)"); ax.set_ylabel("message error rate (200 msgs/pt; 0 plotted at 1e-3)")
ax.set_title("QUILL-HF simulated message error rate, IRA-LDPC single block, genie sync")
ax.legend(fontsize=7, ncol=2); ax.grid(alpha=0.3, which="both")
fig.tight_layout(); fig.savefig("plot_sim_mer.png", dpi=130)
json.dump({d.key: dict(rb=d.rb, awgn=d.awgn, fade=d.fade, nch=d.nch, air={p: d.airtime(p) for p in PAY}) for d in D},
          open("hf_designs.json", "w"), indent=1)

# ---- plot 3: fast-level sim curves ; plot 4: sensitivity vs net rate (frontier)
fig, ax = plt.subplots(figsize=(10, 6))
cols = {"F1": "C1", "F2": "C2", "F3": "C4"}
for name, pts in sorted(SIM.items()):
    if not name.startswith("F"): continue
    k = name.split()[0]; ch = name.split()[1]
    pts = sorted(pts); ax.semilogy([p[0] for p in pts], [max(p[1], 1e-3) for p in pts], marker="o", ms=3, color=cols[k],
        ls={"awgn": "-", "0.5Hz": ":", "1Hz": "--", "2.5Hz": "-."}[ch], label=name.replace(" K8096", ""))
ax.axhline(0.1, color="k", lw=0.8, ls=":"); ax.set_ylim(1e-3, 1.1); ax.grid(alpha=0.3, which="both")
ax.set_xlabel("SNR in 2500 Hz (dB)"); ax.set_ylabel("message error rate (150-300 msgs/pt)")
ax.set_title("QUILL-HF FAST candidates, K = 8096 bits (1 KB), AWGN and 2-path Rayleigh (2 ms)"); ax.legend(fontsize=7, ncol=2)
fig.tight_layout(); fig.savefig("plot_fast_mer.png", dpi=130)

fig, ax = plt.subplots(figsize=(9, 6))
R = np.logspace(0.5, 3.2, 100); ax.plot(R, -1.59 + 10 * np.log10(R / 2500), "k--", lw=1, label="Shannon (Eb/N0 = -1.59 dB)")
for d in D:
    ax.scatter(d.rb, d.awgn, color="C0"); ax.annotate(d.key, (d.rb, d.awgn), fontsize=8, xytext=(3, 3), textcoords="offset points")
for f in FAST:
    if f.s["awgn"] is None: continue
    ax.scatter(f.rb, f.s["awgn"], color="C4", edgecolor="k", s=70); ax.annotate(f.key, (f.rb, f.s["awgn"]), fontsize=8, xytext=(3, 3), textcoords="offset points")
    ax.scatter(f.rb, f.s["1Hz"], color="C4", marker="x"); 
for n, bw, th, bpf, per, src in REF:
    rate = bpf / per * 8; ax.scatter(rate, th, color="C3", alpha=0.6, s=25); ax.annotate(n.split(" (")[0], (rate, th), fontsize=6, color="C3", xytext=(3, -8), textcoords="offset points")
ax.set_xscale("log"); ax.invert_yaxis(); ax.grid(alpha=0.3); ax.legend(fontsize=8)
ax.set_xlabel("net rate b/s (log)"); ax.set_ylabel("SNR in 2500 Hz, 10 % MER (AWGN; x = fading 1 Hz)")
ax.set_title("Sensitivity vs net rate; blue = QUILL-HF robust/alt, purple = FAST, red = existing modes")
fig.tight_layout(); fig.savefig("plot_frontier.png", dpi=130)
