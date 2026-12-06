"""Sample-level QUILL-HF fast-level simulation with real acquisition and tracking.
Usage: python sim_real.py <mode F3|F2|GM> <scenario> <nframes> [snr list]  (see SCEN)."""
import numpy as np, sys, os, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from ldpc import decode
from sim_fast import code_for, K
from quill_phy import FS, PRE_LEN, HDR_S, MC, GMSK, gen_preamble, channel, pa
import quill_rx as R

PRE = gen_preamble()
MODES = {"F3": dict(kind="mc", Nc=4, rs=80.0, sp=100.0, P=8, rate=0.25),
         "F2": dict(kind="mc", Nc=8, rs=40.0, sp=50.0, P=5, rate=0.275),
         "GM": dict(kind="gm", rate=0.32, BT=0.3), "GM25": dict(kind="gm", rate=0.32, BT=0.25),
         "GM20": dict(kind="gm", rate=0.32, BT=0.2)}

class Mode:
    def __init__(s, name, seed=7):
        p = MODES[name]; s.name, s.p = name, p
        s.code = code_for(p["rate"]); n = s.code.n
        rng = np.random.default_rng(seed)
        if p["kind"] == "mc":
            s.mc = MC(p["Nc"], p["rs"], p["sp"], p["P"])
            nd = int(np.ceil(n / 2)); s.ndc = int(np.ceil(nd / p["Nc"])); s.nbits = 2 * s.ndc * p["Nc"]
            s.lay = s.mc.layout(s.ndc); s.Sh = int(round(HDR_S * p["rs"]))
            s.data_off = PRE_LEN + s.Sh * s.mc.sps
        else:
            s.gm = GMSK(BT=p["BT"]); s.nbits = n
            s.lay = s.gm.layout(n); s.nhdr = int(round(HDR_S * s.gm.rb))
        s.perm = rng.permutation(s.nbits)
    def tx(s, rng):
        u = rng.integers(0, 2, K).astype(np.uint8)
        return u, s.tx_bits(u, rng)

    def tx_bits(s, u, rng, *, gmsk_header=None):
        """Modulate a caller-supplied K-bit information block."""
        u = np.asarray(u)
        if u.shape != (K,) or not np.all((u == 0) | (u == 1)):
            raise ValueError(f"expected {K} binary information bits")
        u = u.astype(np.uint8, copy=False)
        c = np.concatenate([s.code.encode(u), np.zeros(s.nbits - s.code.n, np.uint8)])[s.perm]
        if s.p["kind"] == "mc":
            if gmsk_header is not None:
                raise ValueError("GMSK header requires a GMSK mode")
            S, pil, dat = s.lay; Nc = s.mc.Nc
            ci = c.reshape(Nc, s.ndc, 2)
            X = np.ones((Nc, S), complex); X[:, dat] = ((1 - 2.0 * ci[..., 0]) + 1j * (1 - 2.0 * ci[..., 1])) / np.sqrt(2)
            H = (np.sign(rng.normal(size=(Nc, s.Sh))) + 1j * np.sign(rng.normal(size=(Nc, s.Sh)))) / np.sqrt(2)
            x = s.mc.modulate(np.concatenate([H, X], 1))
        else:
            N, pil, dat, nb = s.lay
            d = np.zeros(N); d[pil] = np.tile(s.gm.pilot, nb)
            d[dat] = 1 - 2.0 * c
            if gmsk_header is None:
                gmsk_header = 1 - 2.0 * rng.integers(0, 2, s.nhdr)
            else:
                gmsk_header = np.asarray(gmsk_header)
                if (gmsk_header.shape != (s.nhdr,) or np.iscomplexobj(gmsk_header)
                        or not np.all((gmsk_header == 1) | (gmsk_header == -1))):
                    raise ValueError("expected one real +/-1 symbol per header position")
            d = np.concatenate([gmsk_header, d])
            x = s.gm.modulate(d)
        return np.concatenate([PRE, x])
    def rx(s, y, tau, f, nlead, track=True):
        if s.p["kind"] == "mc":
            llr, info = R.rx_mc(y, s.mc, s.lay, tau, f, nlead, s.data_off, track)
            L = llr.reshape(-1)
        else:
            L, info = R.rx_gmsk(y, s.gm, s.lay, tau, f, nlead, PRE_LEN, s.nhdr, track)
        Ld = np.empty(s.nbits); Ld[s.perm] = L
        return Ld[: s.code.n]

def pfa_threshold(ntr=400, seed=11, pfa=(1e-2, 1e-3)):
    rng = np.random.default_rng(seed); m = []
    for _ in range(ntr):
        y = (rng.normal(size=int(3 * FS) + PRE_LEN + 100) + 1j * rng.normal(size=int(3 * FS) + PRE_LEN + 100))
        m.append(R.acquire(y)[0])
    return np.array(m)

def one(mode, snr, rng, sc, thr=None):
    u, x = mode.tx(rng)
    ref = 1.0
    if sc.get("ibo") is not None:
        x, ref = pa(x, sc["ibo"], sc.get("pa", "rapp"))
    f0 = sc.get("f0", 0.0)
    if f0 == "rand": f0 = rng.uniform(-25, 25)
    y, n0 = channel(x, snr, rng, ref_power=ref, fd=sc.get("fd"), f0=f0, drift=sc.get("drift", 0.0),
                    pn=sc.get("pn", False), ppm=sc.get("ppm", 0.0))
    if sc.get("genie"):
        tau, fh, met, acq = n0, f0, np.inf, True
    else:
        met, tau, fh = R.acquire(y)
        acq = abs(tau - n0) <= 8 and abs(fh - (f0 + sc.get("drift", 0.0) * (n0 / FS + 0.56))) < 2.0
        if thr is not None and met < thr: acq = False
    if not acq: return False, met, False
    L = mode.rx(y, tau, fh, n0)
    hard, it, ok = decode(mode.code.H, np.clip(L, -30, 30), 60)
    return bool(ok and not np.any(hard[:K] != u)), met, True

SCEN = {
    "ideal_awgn": dict(genie=True), "ideal_1Hz": dict(genie=True, fd=1.0), "ideal_2.5Hz": dict(genie=True, fd=2.5),
    "acq_awgn": dict(), "acq_1Hz": dict(fd=1.0),
    "rig_awgn": dict(f0="rand", drift=0.1, pn=True, ppm=50),
    "rig_1Hz": dict(f0="rand", drift=0.1, pn=True, ppm=50, fd=1.0),
    "rig_2.5Hz": dict(f0="rand", drift=0.1, pn=True, ppm=50, fd=2.5),
}
for dr in (0.05, 0.2, 0.5):
    SCEN[f"drift{dr}_awgn"] = dict(f0="rand", drift=dr, pn=True, ppm=50)
    SCEN[f"drift{dr}_1Hz"] = dict(f0="rand", drift=dr, pn=True, ppm=50, fd=1.0)

if __name__ == "__main__":
    mname, scn, nf = sys.argv[1], sys.argv[2], int(sys.argv[3])
    snrs = [float(v) for v in sys.argv[4].split(",")]
    sc = dict(SCEN[scn]) if scn in SCEN else json.loads(scn)
    if len(sys.argv) > 5: sc.update(json.loads(sys.argv[5]))
    tag = sys.argv[6] if len(sys.argv) > 6 else scn
    thr = sc.pop("thr", None)
    mode = Mode(mname); rng = np.random.default_rng(abs(hash((mname, tag))) % 2 ** 32)
    out = []; t0 = time.time()
    for snr in snrs:
        ok = 0; acq = 0; mets = []
        for i in range(nf):
            d, met, a = one(mode, snr, rng, sc, thr); ok += d; acq += a; mets.append(float(met))
        out.append(dict(snr=snr, mer=1 - ok / nf, acq_fail=1 - acq / nf, n=nf))
        print(f"{mname} {tag} SNR {snr:+.1f} MER {1-ok/nf:.3f} acqfail {1-acq/nf:.3f} ({time.time()-t0:.0f}s)", flush=True)
        os.makedirs("results", exist_ok=True)   # save after every point (partial results survive)
        json.dump(dict(mode=mname, scen=tag, sc=sc, res=out), open(f"results/{mname}_{tag}.json", "w"))
