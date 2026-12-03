"""Run the real Rattlegram modem (C++ via rg-harness) and SCRIBE-FM v0 through the same channel model."""
import subprocess, json, numpy as np, multiprocessing as mp, sys
sys.path.insert(0, "/workspace/scribe-fm/proto")
import scribefm as m, channel as ch
RG = "/workspace/scribe-fm/rg-harness/rg"
CONFIGS = {"cable": dict(acoustic_coupling=False), "acoustic_close": dict(acoustic_coupling=True, drr_db=20)}
SNRS = [0, 3, 6, 9, 12, 15, 18, 21, 25, 30]
TRIALS = 12

def rg_tx(payload, call="KD2ABC", noise=2):
    r = subprocess.run([RG, "tx", call, str(noise)], input=payload, capture_output=True)
    return np.frombuffer(r.stdout, "<i2").astype(float) / 32768

def rg_rx(y):
    s16 = np.clip(np.round(y * 32767), -32768, 32767).astype("<i2").tobytes()
    r = subprocess.run([RG, "rx"], input=s16, capture_output=True)
    out = []
    for line in r.stdout.decode().splitlines():
        parts = line.split()
        if len(parts) >= 4 and int(parts[2]) >= 0:   # fetch() returns -1 on CRC failure, else bit flips corrected
            out.append(bytes.fromhex(parts[3]))
    return out

def one(a):
    cfg, case, snr, seed = a
    rng = np.random.default_rng(seed)
    if case.startswith("rattlegram"):
        n = {"rattlegram170": 170, "rattlegram128": 128, "rattlegram85": 85}[case]
        pl = bytes(rng.integers(1, 256, n, dtype=np.uint8))
        x = rg_tx(pl)
    else:
        mode = int(case[-1]); pl = bytes(rng.integers(0, 256, 170, dtype=np.uint8))
        x = m.modulate(pl, call="KD2ABC", mode=mode, nsym=None)
    y = ch.fm_channel(x / np.max(np.abs(x)) * 0.9, snr, rng, ppm=float(rng.uniform(-100, 100)),
                      cfo_hz=float(rng.uniform(-2, 2)), **CONFIGS[cfg])
    if case.startswith("rattlegram"):
        ok = any(r[:len(pl)] == pl for r in rg_rx(y))
    else:
        msgs, _ = m.demodulate_signal(y); ok = any(mm["data"] == pl for mm in msgs)
    return cfg, case, snr, ok, len(x) / 8000

if __name__ == "__main__":
    cases = ["rattlegram170", "rattlegram128", "rattlegram85", "scribefm_mode0", "scribefm_mode1", "scribefm_mode2"]
    jobs = [(c, k, s, 5000 + 31 * i + s) for c in CONFIGS for k in cases for s in SNRS for i in range(TRIALS)]
    with mp.Pool(8) as p: res = p.map(one, jobs, chunksize=4)
    agg = {}
    for cfg, case, snr, ok, t in res:
        a = agg.setdefault(cfg, {}).setdefault(case, {}).setdefault(str(snr), [0, 0, 0.0]); a[0] += ok; a[1] += 1; a[2] = t
    json.dump(agg, open("/workspace/scribe-fm/results/rg_compare.json", "w"), indent=1)
    for cfg in agg:
        print(cfg)
        for case in agg[cfg]:
            print("  %-15s air %.2fs " % (case, list(agg[cfg][case].values())[0][2]), " ".join("%2d:%3.0f%%" % (int(s), 100 * v[0] / v[1]) for s, v in agg[cfg][case].items()))
