"""Same-airtime IRA vs NR LDPC on binary AWGN and sample-level QUILL F4."""
import argparse
import csv
import sys
import time
from pathlib import Path

import numpy as np
from py3gpp import nrCRCEncode, nrCodeBlockSegmentLDPC, nrLDPCEncode, nrRateMatchLDPC
from py3gpp.nrDLSCHInfo import getBGNInfo, getCBSInfo, getZarray
from py3gpp.nrLDPCEncode import _load_basegraph, _encode_thangaraj
from scipy.stats import binomtest

QUILL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(QUILL), str(QUILL / "real")]
from ldpc import IRA, decode
from quill_phy import GMSK, HDR_S, PRE_LEN, channel, gen_preamble
from quill_rx import rx_gmsk

K = 8096
E = round(K / 0.32)
MAXIT = 60


class NR:
    """TS 38.212 §5 LDPC, TB CRC24A, RV0, Qm=1, one layer, no LBRM."""
    def __init__(self, bg=None):
        info = getBGNInfo(K, K / E)
        self.bg = bg or info["BGN"]
        self.cbs = cbs = getCBSInfo(info["B"], self.bg)
        self.c, self.z, self.k = (cbs[key] for key in ("C", "Zc", "K"))
        self.f = self.k - cbs["F"]
        self.bm = _load_basegraph(next(i for i, zz in enumerate(getZarray()) if self.z in zz), self.bg).astype(np.int64)
        z, bm = self.z, self.bm
        self.n = z * bm.shape[1]
        # §5.4.2, RV0: start at zero in the codeword after the first 2Z
        # systematically punctured bits, skip the NULL positions, wrap if needed.
        valid = np.hstack((np.arange(2 * z, self.f), np.arange(self.k, self.n)))
        self.indices = [np.resize(valid, E // self.c + (i >= self.c - E % self.c))
                        for i in range(self.c)]
        self.rows = self.graph()

    def graph(self):
        """Lift H, eliminating checks with unobserved degree-1 parity nodes.

        Marginalizing an unobserved leaf bit makes its check a constant; do
        not eliminate observed or systematic variables, or shared parity bits.
        """
        n, z, bm = self.n, self.z, self.bm
        unobs = np.ones(n, bool)
        unobs[:self.k] = False
        unobs[np.concatenate(self.indices)] = False
        deg = np.repeat(np.sum(bm >= 0, axis=0), z)
        rows = []
        for br in bm:
            cols = np.flatnonzero(br >= 0)
            for j in range(z):
                row = cols * z + (j + br[cols]) % z
                if np.any(unobs[row] & (deg[row] == 1)):
                    continue
                rows.append(row)
        h = np.full((len(rows), max(map(len, rows))), -1, np.int64)
        for i, row in enumerate(rows):
            h[i, :len(row)] = row
        return h

    def segment(self, u):
        return nrCodeBlockSegmentLDPC(nrCRCEncode(u, "24A", 0), self.bg)

    def encode(self, u, verify=False):
        cbs = self.segment(u)
        result = []
        for i, idx in enumerate(self.indices):
            block = _encode_thangaraj(self.bm, self.z, np.maximum(cbs[:, i], 0)).astype(np.uint8)
            if verify:
                for row in self.rows:
                    assert block[row[row >= 0]].sum() % 2 == 0
            result.append(block[idx])
        sent = np.concatenate(result)
        if verify:
            ref = nrRateMatchLDPC(nrLDPCEncode(cbs, self.bg, "thangaraj"), E, 0, "BPSK", 1)
            np.testing.assert_array_equal(sent, ref)
        return sent

    def decode(self, llr, expected, max_iterations=MAXIT):
        idx0 = 0
        estimated = []
        converged = True
        iterations = []
        truth = self.segment(expected)
        for i, idx in enumerate(self.indices):
            l = np.zeros(self.n)
            np.add.at(l, idx, llr[idx0:idx0 + len(idx)])
            l[self.f:self.k] = 50.0
            hard, it, ok = decode(self.rows, l, max_iterations)
            estimated.append(hard[:self.cbs["CBZ"]])
            iterations.append(it)
            # Require all CBs, including TB/CB CRC bits, to remain intact.
            converged &= ok and np.array_equal(hard[:self.f], truth[:self.f, i])
            idx0 += len(idx)
        return bool(converged and np.array_equal(np.concatenate(estimated)[:K], expected)), np.mean(iterations)


class Baseline:
    def __init__(self, cache=None):
        if cache and cache.exists():
            self.h = np.load(cache, allow_pickle=False)
            if self.h.shape[0] != E - K or self.h.dtype != np.int64:
                raise ValueError("wrong graph in IRA cache")
            self.info_rows = [row[(0 <= row) & (row < K)] for row in self.h]
        else:
            code = IRA(K, 0.32, seed=0)
            assert code.n == E
            self.h, self.info_rows = code.H, code.info_rows
            if cache:
                np.save(cache, self.h, allow_pickle=False)

    def encode(self, u, verify=False):
        s = np.array([u[row].sum() & 1 for row in self.info_rows], np.uint8)
        c = np.concatenate([u, np.bitwise_xor.accumulate(s)])
        if verify:
            for row in self.h:
                assert c[row[row >= 0]].sum() % 2 == 0
        return c

    def decode(self, llr, expected, max_iterations=MAXIT):
        hard, it, ok = decode(self.h, llr, max_iterations)
        return bool(ok and np.array_equal(hard[:K], expected)), it


class F4:
    def __init__(self):
        self.gm = GMSK(BT=0.25)
        self.layout = self.gm.layout(E)
        self.nhdr = int(round(HDR_S * self.gm.rb))
        self.perm = np.random.default_rng(7).permutation(E)
        self.pre = gen_preamble()

    def __call__(self, bits, snr, rng, fd):
        n, pil, dat, nb = self.layout
        d = np.zeros(n)
        d[pil] = np.tile(self.gm.pilot, nb)
        d[dat] = 1.0 - 2.0 * bits[self.perm]
        # Keep the baseline's random placeholder header and final padding.
        x = self.gm.modulate(np.r_[1.0 - 2.0 * rng.integers(0, 2, self.nhdr), d])
        y, n0 = channel(np.r_[self.pre, x], snr, rng, fd=fd)
        soft, _ = rx_gmsk(y, self.gm, self.layout, n0, 0.0, n0, PRE_LEN, self.nhdr)
        llr = np.empty_like(soft)
        llr[self.perm] = soft
        return llr


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--models", default="ira,bg1,bg2")
    p.add_argument("--test", action="store_true", help="graph, rate matcher and noiseless round trip")
    p.add_argument("--channel", choices=("awgn", "f4-clean", "f4-1hz"), default="awgn")
    p.add_argument("--snr", default="-1,-0.5,0,0.5,1,1.5")
    p.add_argument("--n", type=int, default=20)
    p.add_argument("--seed", type=int, default=41207)
    p.add_argument("--output", type=Path, default=Path("ldpc-awgn.csv"))
    p.add_argument("--ira-cache", type=Path, help="optional local .npy graph cache")
    a = p.parse_args()
    builders = {"ira": lambda: Baseline(a.ira_cache), "bg1": NR, "bg2": lambda: NR(2)}
    models = {name: builders[name]() for name in a.models.split(",")}
    phy = F4() if a.channel != "awgn" else None
    rng = np.random.default_rng(890)
    u = rng.integers(0, 2, K, dtype=np.uint8)
    for name, m in models.items():
        c = m.encode(u, verify=True)
        assert len(c) == E
        assert m.decode(25.0 - 50.0 * c, u)[0], f"noiseless failure for {name}"
        print(name, "noiseless OK", flush=True)
    if a.test:
        return
    with a.output.open("w", newline="") as f:
        fields = ("channel", "code", "snr_db", "frames", "failures", "fer", "lo95", "hi95", "mean_iterations")
        w = csv.DictWriter(f, fields, lineterminator="\n")
        w.writeheader()
        for point, snr in enumerate(map(float, a.snr.split(","))):
            for name, m in models.items():
                errors, its = 0, []
                t0 = time.perf_counter()
                for j in range(a.n):
                    # Pair the underlying message, noise and fading process across codes.
                    rng = np.random.default_rng([a.seed, point, j])
                    u = rng.integers(0, 2, K, dtype=np.uint8)
                    c = m.encode(u)
                    if phy is None:
                        # Real BPSK: unit coded-symbol energy. Eb excludes pilots
                        # and acquisition overhead; sigma^2 = 1 / (2 R Eb/N0).
                        var = 1 / (2 * (K / E) * 10 ** (snr / 10))
                        llr = 2 * (1.0 - 2.0 * c + rng.normal(0, np.sqrt(var), E)) / var
                    else:
                        llr = phy(c, snr, rng, 1.0 if a.channel == "f4-1hz" else None)
                    ok, it = m.decode(np.clip(llr, -30, 30), u)
                    errors += not ok
                    its.append(it)
                ci = binomtest(errors, a.n).proportion_ci(method="exact")
                w.writerow(dict(channel=a.channel, code=name, snr_db=snr, frames=a.n, failures=errors,
                                fer=errors / a.n, lo95=ci.low, hi95=ci.high, mean_iterations=np.mean(its)))
                f.flush()
                print(a.channel, name, snr, errors, "/", a.n, f"{time.perf_counter()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
