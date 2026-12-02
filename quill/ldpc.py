"""Irregular repeat-accumulate (IRA) LDPC codes with DVB-S2-style degree profiles
(systematic info nodes of degree 3 plus a high-degree fraction, dual-diagonal accumulator
parity). Greedy 4-cycle-avoiding construction, linear-time encoder, numba layered
sum-product (BP) decoder. Any K (bits) and rate 1/4..2/3."""
import numpy as np
from numba import njit

PROFILES = {  # rate -> (high degree, fraction of info nodes with it); rest degree 3 (DVB-S2 tables)
    0.25: (8, 0.4), 1/3: (8, 0.4), 0.5: (8, 0.4), 2/3: (13, 1/12)}

class IRA:
    def __init__(self, k, rate, seed=0):
        n = int(round(k / rate)); m = n - k
        key = min(PROFILES, key=lambda r: abs(r - rate))
        dh, fh = PROFILES[key]
        rng = np.random.default_rng(seed)
        deg = np.full(k, 3); deg[: int(round(fh * k))] = dh
        rng.shuffle(deg)
        nb = [set() for _ in range(m)]          # check -> info vars
        cdeg = np.zeros(m, np.int64)
        for v in np.argsort(-deg, kind="stable"):  # place high-degree nodes first
            chosen = []
            for _ in range(deg[v]):
                order = np.lexsort((rng.random(m), cdeg))
                for c in order[: min(m, 400)]:
                    if c in chosen or any(abs(c - x) <= 1 for x in chosen):
                        continue
                    if any(nb[c] & nb[x] for x in chosen):  # would close a 4-cycle
                        continue
                    break
                chosen.append(int(c)); cdeg[c] += 1
            for c in chosen: nb[c].add(int(v))
        lists = [sorted(s) for s in nb]
        dmax = max(len(l) for l in lists) + 2
        H = -np.ones((m, dmax), np.int64)
        for c, l in enumerate(lists):
            row = l + [k + c] + ([k + c - 1] if c > 0 else [])
            H[c, : len(row)] = row
        self.k, self.n, self.m, self.H = k, n, m, H
        self.info_rows = [np.array(l, np.int64) for l in lists]

    def encode(self, u):
        s = np.array([u[r].sum() & 1 for r in self.info_rows], np.uint8)
        p = np.bitwise_xor.accumulate(s)
        return np.concatenate([u, p]).astype(np.uint8)

@njit(cache=True, inline="always")
def boxplus(a, b):
    s = 1.0 if (a >= 0) == (b >= 0) else -1.0
    return s * min(abs(a), abs(b)) + np.log1p(np.exp(-abs(a + b))) - np.log1p(np.exp(-abs(a - b)))

@njit(cache=True)
def decode(H, llr, maxit=60):
    m, dmax = H.shape; n = llr.size
    L = llr.copy(); R = np.zeros((m, dmax))
    hard = np.zeros(n, np.uint8)
    q = np.empty(dmax); fw = np.empty(dmax); bw = np.empty(dmax)
    for it in range(maxit):
        for c in range(m):
            d = 0
            for j in range(dmax):
                v = H[c, j]
                if v < 0: break
                q[j] = L[v] - R[c, j]; d += 1
            fw[0] = q[0]
            for j in range(1, d): fw[j] = boxplus(fw[j - 1], q[j])
            bw[d - 1] = q[d - 1]
            for j in range(d - 2, -1, -1): bw[j] = boxplus(bw[j + 1], q[j])
            for j in range(d):
                if j == 0: e = bw[1]
                elif j == d - 1: e = fw[d - 2]
                else: e = boxplus(fw[j - 1], bw[j + 1])
                e = min(max(e, -25.0), 25.0)
                R[c, j] = e; L[H[c, j]] = q[j] + e
        for v in range(n): hard[v] = 1 if L[v] < 0 else 0
        ok = True
        for c in range(m):
            x = 0
            for j in range(dmax):
                v = H[c, j]
                if v < 0: break
                x ^= hard[v]
            if x: ok = False; break
        if ok: return hard, it + 1, True
    return hard, maxit, False
