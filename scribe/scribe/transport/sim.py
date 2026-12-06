"""Simulation driver: tables, JSON and plot for the PARTS transport. `python -m scribe.transport sim --help`."""
from __future__ import annotations
import json
import math
import os
import time
import zlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import mc
from .presets import DUTY, LORA, PRESETS, lora_toa, phy_bytes
from .sender import Sender, auto_repair, parse_repair

HERE = Path(__file__).parent
DATA = HERE / "data"
RESULTS = HERE / "results"

SAMPLES = [  # (name, description)
    ("qsl_fields", "QSL, template fields only"),
    ("qsl_template", "QSL template chunk (sent once)"),
    ("qsl_full", "QSL full picture"),
    ("qrp_schematic", "QRP transmitter schematic (netlist)"),
    ("ham_map", "Ham map (azimuthal, FN42)"),
    ("sar_map", "SAR map (waypoints/route/track)"),
    ("tree_anim", "Tree animation (3D + audio)"),
    ("xmas_anim", "Xmas animation + Jingle Bells"),
]
LOSSES = [0.05, 0.10, 0.20, 0.30]
STRATS = ["none", "rep2", "fec25", "fec50", "auto"]


def load(name: str) -> bytes:
    return (DATA / f"{name}.bin").read_bytes()


def geometry(name: str, mtu: str, repair=0) -> dict:
    s = Sender(load(name), mtu, repair=repair, msgid=1)
    pk = s.initial_packets()
    return dict(sample=name, mtu=s.mtu, message_bytes=len(s.data), single=s.single, k=s.k, parity=0 if s.single else s.m0,
                packets=len(pk), bytes_on_link=sum(map(len, pk)), max_pkt=max(map(len, pk)),
                overhead_pct=100.0 * (sum(map(len, pk)) / len(s.data) - 1))


def _m_for(strategy: str, k: int, p: float, single: bool) -> int:
    if strategy == "none":
        return 0
    if strategy == "rep2":
        return 0
    if strategy == "fec25":
        return parse_repair("25%", k)
    if strategy == "fec50":
        return parse_repair("50%", k)
    if strategy == "auto":
        return auto_repair(k, p, 0.99)
    raise KeyError(strategy)


def _cell(args):
    name, mtu, kind, p, strat, trials, seed = args
    g = geometry(name, mtu)
    k, single = g["k"], g["single"]
    if strat.startswith("nack"):
        kind_s, rep = strat.split(":")[0], strat.split(":")[1]
        m0 = parse_repair(rep, k)
        r = mc.run_cell(k, m0, kind, p, kind_s, trials, seed, single=False) if not single else None
        if single:   # a one-packet message cannot be NACKed (the receiver never learns it exists): repeat only
            r = mc.run_cell(1, 0, kind, p, "none", trials, seed, single=True, repeat=m0)
        r.update(k=k, m0=m0)
        return (name, mtu, kind, p, strat), r
    m0 = _m_for(strat, k, p, single)
    if single:
        rep = 1 if strat == "rep2" else m0
        r = mc.run_cell(1, 0, kind, p, "none", trials, seed, single=True, repeat=rep)
        r["m"] = rep
    else:
        r = mc.run_cell(k, m0, kind, p, "rep2" if strat == "rep2" else ("none" if strat == "none" else "fec"),
                        trials, seed)
        r["m"] = m0 if strat not in ("none", "rep2") else (k if strat == "rep2" else 0)
    r["k"] = k
    return (name, mtu, kind, p, strat), r


NACK_STRATS = ["nack-fec:0", "nack-fec:25%", "nack-sr:0"]


def run_tables(trials: int = 3000, mtus=("meshtastic", "meshcore"), workers: int | None = None, seed: int = 1) -> dict:
    jobs = []
    for name, _ in SAMPLES:
        for mtu in mtus:
            for kind in ("random", "burst"):
                for p in LOSSES:
                    for st in STRATS + NACK_STRATS:
                        jobs.append((name, mtu, kind, p, st, trials, seed + zlib.crc32(repr((name, mtu, kind, p, st)).encode()) % 10**6))
    out = {}
    with ProcessPoolExecutor(workers or os.cpu_count()) as ex:
        for key, r in ex.map(_cell, jobs, chunksize=8):
            out["|".join(map(str, key))] = r
    return out


def airtime_table() -> list[dict]:
    rows = []
    cases = [("meshtastic", "LongFast"), ("meshtastic", "MediumFast"), ("meshcore", "MC-US/CA"), ("meshcore", "MC-EU-Narrow")]
    for name, desc in SAMPLES:
        for link, lp in cases:
            for rep in (0, "25%"):
                s = Sender(load(name), link, repair=rep, msgid=1)
                pk = s.initial_packets()
                ap = [lora_toa(phy_bytes(link, len(x)), LORA[lp]) for x in pk]
                tot = sum(ap)
                rows.append(dict(sample=name, link=link, lora=lp, repair=str(rep), packets=len(pk), airtime_s=tot,
                                 per_packet_s=tot / len(pk), min_wall_10pct_s=tot / 0.10, min_wall_5pct_s=tot / 0.05,
                                 min_wall_1pct_s=tot / 0.01))
    return rows


def run_endtoend(trials: int = 60) -> list[dict]:
    from .endtoend import session
    rows = []
    for name in ("qsl_full", "sar_map", "tree_anim"):
        d = load(name)
        for lora in ("LongFast", "MediumFast"):
            for duty_name, duty in (("none", 1.0), ("10%", 0.10), ("1%", 0.01)):
                if duty < 1.0 and lora == "MediumFast" and name != "sar_map":
                    continue
                for kind in ("random", "burst"):
                    for rep in (0, "25%"):
                        rs = [session(d, lora=lora, repair=rep, kind=kind, p=0.2, seed=i, duty=duty,
                                      horizon=60000.0) for i in range(trials)]
                        ts = sorted(r["time"] for r in rs if r["ok"])
                        rows.append(dict(sample=name, lora=lora, duty=duty_name, loss=kind, repair=str(rep),
                                         trials=trials, delivered=sum(r["ok"] for r in rs) / trials,
                                         t_median=ts[len(ts) // 2] if ts else None,
                                         t_p90=ts[int(0.9 * (len(ts) - 1))] if ts else None,
                                         data_pkts=sum(r["data_pkts"] for r in rs) / trials,
                                         ctl_pkts=sum(r["ctl_pkts"] for r in rs) / trials,
                                         airtime_s=sum(r["airtime_sender"] for r in rs) / trials))
    return rows


def plot(path: Path, trials: int = 4000):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    ps = [i / 100 for i in range(0, 41, 2)]
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), sharey=True)
    for col, name in enumerate(("sar_map", "tree_anim")):
        g = geometry(name, "meshtastic")
        k = g["k"]
        for row, kind in enumerate(("random", "burst")):
            ax = axes[row][col]
            series = [("no repair", "none"), ("send all twice", "rep2"), ("FEC +25%", "fec25"), ("FEC +50%", "fec50"),
                      ("FEC auto (99%)", "auto")]
            for label, st in series:
                ys = []
                for p in ps:
                    if p == 0:
                        ys.append(1.0)
                        continue
                    m = _m_for(st, k, p, False)
                    r = mc.run_cell(k, m, kind, p, "rep2" if st == "rep2" else ("none" if st == "none" else "fec"),
                                    trials, 7)
                    ys.append(r["delivered"])
                ax.plot([100 * p for p in ps], ys, marker="o", ms=3, ls="--" if st == "rep2" else "-", label=label)
            ys = [1.0 if p == 0 else mc.run_cell(k, 0, kind, p, "nack-fec", trials, 7)["delivered"] for p in ps]
            ax.plot([100 * p for p in ps], ys, color="k", lw=2, label="NACK repair (up to 4 requests)")
            ax.set_title(f"{name}: k={k} fragments @ {g['mtu']} B MTU, {kind} loss")
            ax.set_xlabel("packet loss rate (%)")
            ax.grid(alpha=0.3)
            ax.set_ylim(-0.02, 1.02)
            if col == 0:
                ax.set_ylabel("probability the whole message is delivered")
    axes[0][0].legend(fontsize=8, loc="lower left")
    fig.suptitle("SCRIBE PARTS: delivery probability vs packet loss (Monte Carlo, %d trials/point; burst = Gilbert, mean burst 3 packets)" % trials, fontsize=10)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


# ---------------------------------------------------------------------------------------------- markdown
def pct(x):
    return f"{100 * x:.0f}%" if x < 0.995 or x == 1 else f"{100 * x:.1f}%"


def fmt_t(s):
    if s is None:
        return "-"
    if s < 10:
        return f"{s:.1f} s"
    if s < 90:
        return f"{s:.0f} s"
    if s < 5400:
        return f"{s / 60:.1f} min"
    return f"{s / 3600:.1f} h"


def markdown(res: dict, geo: list, air: list, e2e: list | None, trials: int) -> str:
    L = []
    L.append("# SCRIBE PARTS: simulation results\n")
    L.append(f"Generated by `python -m scribe.transport sim` ({trials} Monte Carlo trials per cell). Loss models: "
             "**random** = independent per-packet loss; **burst** = Gilbert two-state, bad state drops everything, mean burst "
             "3 packets, same long-run loss rate. Delivery = whole message reassembled bit-exact. 'k' = data fragments.\n")
    L.append("Strategies: **none** = no repair, no feedback; **rep2** = send every fragment twice (second pass later); "
             "**FEC25 / FEC50** = k x 25% / 50% Reed-Solomon parity sent up front; **auto** = parity sized for 99% delivery at "
             "the true loss rate assuming independent losses (what a sender that tracks its link would do). No feedback in any of these.\n")
    L.append("Reading the burst tables: packets sent back to back share a burst, so parity that follows the data directly protects less than "
             "it does under random loss ('rep2' wins there only because its second pass is sent later and sees a fresh channel state). "
             "Spacing packets further apart than a burst lasts (any duty-cycle pacing does this, or interleaving repair later) moves the numbers toward the random table. "
             "For bursty links size `auto` for a higher assumed loss.\n")
    for mtu in ("meshtastic", "meshcore"):
        L.append(f"\n## Packets and overhead, MTU preset `{mtu}` ({PRESETS[mtu].mtu} B)\n")
        L.append("| sample | message B | packets (k) | header overhead | with FEC25 packets | FEC25 total overhead | with FEC50 packets | FEC50 total overhead |")
        L.append("|---|---|---|---|---|---|---|---|")
        for name, desc in SAMPLES:
            g0 = geometry(name, mtu, 0)
            g25 = geometry(name, mtu, "25%")
            g50 = geometry(name, mtu, "50%")
            L.append(f"| {name} | {g0['message_bytes']} | {g0['k']} | {g0['overhead_pct']:.1f}% ({g0['bytes_on_link'] - g0['message_bytes']} B) | "
                     f"{g25['packets']} | {g25['overhead_pct']:.0f}% | {g50['packets']} | {g50['overhead_pct']:.0f}% |")
        for kind in ("random", "burst"):
            L.append(f"\n### Delivery probability without repair requests, {kind} loss, `{mtu}`\n")
            L.append("| sample (k) | loss | none | rep2 | FEC25 | FEC50 | auto (parity m) |")
            L.append("|---|---|---|---|---|---|---|")
            for name, desc in SAMPLES:
                for p in LOSSES:
                    row = []
                    for st in STRATS:
                        r = res[f"{name}|{mtu}|{kind}|{p}|{st}"]
                        row.append(pct(r["delivered"]) + (f" (+{r['m']})" if st == "auto" else ""))
                    k = res[f"{name}|{mtu}|{kind}|{p}|none"]["k"]
                    L.append(f"| {name} ({k}) | {int(p * 100)}% | " + " | ".join(row) + " |")
        for kind in ("random", "burst"):
            L.append(f"\n### With NACK repair requests (up to 4 per message), {kind} loss, `{mtu}`\n")
            L.append("`NACK+FEC` = receiver asks for N more, sender answers with fresh parity; `FEC25+NACK` = 25% up front, then the same; "
                     "`NACK+SR` = receiver sends a bitmap, sender re-sends exactly the missing fragments. "
                     "rounds = repair rounds actually used; extra = data packets beyond k; ctl = NACKs sent (incl. lost ones); "
                     "P(<=r) = delivered after at most r repair rounds.\n")
            L.append("| sample (k) | loss | mode | delivered | mean rounds | mean extra pkts | mean total/k | mean NACKs | P(<=0) | P(<=1) | P(<=2) | P(<=3) |")
            L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
            for name, desc in SAMPLES:
                for p in (0.10, 0.20, 0.30):
                    for st, label in (("nack-fec:0", "NACK+FEC"), ("nack-fec:25%", "FEC25+NACK"), ("nack-sr:0", "NACK+SR")):
                        r = res[f"{name}|{mtu}|{kind}|{p}|{st}"]
                        k = r["k"]
                        if "mean_rounds" not in r:
                            L.append(f"| {name} ({k}) | {int(p * 100)}% | {label} | single packet: repeat only: {pct(r['delivered'])} | - | - | - | - | - | - | - | - |")
                            continue
                        pb = r["p_by_round"]
                        L.append(f"| {name} ({k}) | {int(p * 100)}% | {label} | {pct(r['delivered'])} | {r['mean_rounds']:.2f} | "
                                 f"{r['mean_data_pkts'] - k:.2f} | {r['mean_data_pkts'] / k:.2f} | {r['mean_ctl_pkts']:.2f} | "
                                 f"{pct(pb[0])} | {pct(pb[1])} | {pct(pb[2])} | {pct(pb[3])} |")
    L.append("\n## Airtime (LoRa time-on-air, Semtech AN1200.13, as Meshtastic's RadioInterface::getPacketTime)\n")
    L.append("Meshtastic PHY payload = 16 B mesh header + 8 B Data framing + our packet; MeshCore PHY payload = 2 B header/path + 3 B (hash, MAC) + AES-padded "
             "(3 + our packet), zero-hop path. Preamble 16 symbols, explicit header, CRC on. LongFast = SF11/250 kHz/CR4-5, MediumFast = SF9/250/CR4-5 "
             "(meshtastic.org radio settings). 'wall' columns are the minimum time to send the whole message if the transmitter must stay within a duty cycle "
             "(airtime / duty): 10% = EU 869.4-869.65 MHz (ERC 70-03 h1.7, Meshtastic EU_868), 5% = what Meshtastic firmware allows 'polite' traffic "
             "(50% of 10%), 1% = EU 868.0-868.6 MHz (h1.5). US 902-928 MHz has no duty cycle.\n")
    L.append("| sample | link / preset | FEC | packets | per packet | airtime | wall @10% | wall @5% | wall @1% |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in air:
        L.append(f"| {r['sample']} | {r['link']} {r['lora']} | {r['repair']} | {r['packets']} | {r['per_packet_s']:.2f} s | {fmt_t(r['airtime_s'])} | "
                 f"{fmt_t(r['min_wall_10pct_s'])} | {fmt_t(r['min_wall_5pct_s'])} | {fmt_t(r['min_wall_1pct_s'])} |")
    if e2e:
        L.append("\n## End-to-end runs with the real Sender/Receiver (20% loss, NACK enabled, Meshtastic framing)\n")
        L.append("Real packets, real Reed-Solomon, real receiver timers; the sender paces transmissions by airtime/duty; 1 s hop delay. "
                 "NACKs travel back over a link with the same average loss. 'burst' here is a time-based Gilbert channel whose bad periods average 10 s, "
                 "so duty-cycle spacing decorrelates it. The receiver is told the duty cycle (it sets its idle timers and its message time-to-live: a sender limited to 1% sends "
                 "a 1.7 s packet only every 170 s, and a NACK before that would be premature). time = until the message is reassembled at the receiver.\n")
        L.append("| sample | preset | duty | loss | FEC up front | runs | delivered | median time | p90 time | data pkts | NACKs sent | sender airtime |")
        L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
        for r in e2e:
            L.append(f"| {r['sample']} | {r['lora']} | {r['duty']} | {r['loss']} | {r['repair']} | {r['trials']} | {pct(r['delivered'])} | "
                     f"{fmt_t(r['t_median'])} | {fmt_t(r['t_p90'])} | {r['data_pkts']:.1f} | {r['ctl_pkts']:.2f} | {fmt_t(r['airtime_s'])} |")
    return "\n".join(L) + "\n"


def main(trials=3000, e2e_trials=60, out=RESULTS, quick=False):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    res = run_tables(trials)
    geo = [geometry(n, m, r) for n, _ in SAMPLES for m in ("meshtastic", "meshcore") for r in (0, "25%", "50%")]
    air = airtime_table()
    e2e = run_endtoend(e2e_trials) if e2e_trials else None
    (out / "sim_results.json").write_text(json.dumps(dict(trials=trials, cells=res, geometry=geo, airtime=air, endtoend=e2e), indent=1))
    (out / "SIM_REPORT.md").write_text(markdown(res, geo, air, e2e, trials))
    plot(out / "delivery_vs_loss.png", trials=max(1000, trials))
    print(f"wrote {out} in {time.time() - t0:.0f} s")
