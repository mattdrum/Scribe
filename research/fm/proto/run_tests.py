import json, sys, time, numpy as np, multiprocessing as mp
sys.path.insert(0, "/workspace/scribe-fm/proto")
import scribefm as m, channel as ch

R = "/workspace/scribe-fm/repo/samples/"
SAMPLES = {
    "station_card": R + "gallery/station_card/station_card.sbrd",
    "ics213": R + "gallery/ics213/ics213.sbrd",
    "qsl_classic_l_ref": R + "starter/templates/classic-l/classic-l.ref.sbrd",
}
CONFIGS = {
    "cable": dict(acoustic_coupling=False),
    "acoustic_close": dict(acoustic_coupling=True, drr_db=20),
    "acoustic_room": dict(acoustic_coupling=True, drr_db=10),
}
SNRS = [0, 3, 6, 9, 12, 15, 18, 21, 25, 30]
TRIALS = 12
CASES = [("mode0", 0, 0), ("mode1", 1, 0), ("mode2", 2, 0), ("mode1+RS1", 1, 1)]

def one(args):
    cfg, case, mode, par, snr, seed = args
    data = open(SAMPLES["station_card"], "rb").read()
    rng = np.random.default_rng(seed)
    x = m.modulate(data, call="KD2ABC", mode=mode, parity=par, msgid=seed & 0x7FF)
    y = ch.fm_channel(x, snr, rng, ppm=float(rng.uniform(-100, 100)), cfo_hz=float(rng.uniform(-2, 2)), **CONFIGS[cfg])
    msgs, fr = m.demodulate_signal(y)
    nfr = sum(1 for f in fr if f["data"] is not None)
    ok = any(mm["data"] == data for mm in msgs)
    k = -(-len(data) // m.payload_capacity(mode, m.DEFAULT_NSYM[mode])) + par
    return cfg, case, snr, ok, nfr, k

if __name__ == "__main__":
    t0 = time.time()
    jobs = [(c, case, mo, par, s, 1000 * i + s * 7 + sum(map(ord, case))) for c in CONFIGS for case, mo, par in CASES
            for s in SNRS for i in range(TRIALS)]
    with mp.Pool(8) as p:
        res = p.map(one, jobs, chunksize=4)
    agg = {}
    for cfg, case, snr, ok, nfr, k in res:
        a = agg.setdefault(cfg, {}).setdefault(case, {}).setdefault(str(snr), [0, 0, 0, 0])
        a[0] += ok; a[1] += 1; a[2] += nfr; a[3] += k
    json.dump(agg, open("/workspace/scribe-fm/results/sweep.json", "w"), indent=1)
    print("elapsed", time.time() - t0)
    for cfg in agg:
        print(cfg)
        for case in agg[cfg]:
            print("  %-10s" % case, " ".join("%2d:%3.0f%%" % (int(s), 100 * v[0] / v[1]) for s, v in agg[cfg][case].items()))
