"""Weld, fit, quantise and quadric-edge-collapse decimation (numpy + heapq).

Prototype for the SCRIBE 3D importer.  Model space is integer units, y up."""
from __future__ import annotations
import heapq
import numpy as np


# ------------------------------------------------------------------ clean-up

def clean(v, f, fc=None):
    """weld identical vertices, drop degenerate and duplicate faces, drop unused vertices.
    returns v (N,3), f (M,3), fc (M,3) or None"""
    v = np.asarray(v)
    f = np.asarray(f, dtype=np.int64)
    uniq, inv = np.unique(v, axis=0, return_inverse=True)
    f = inv.reshape(-1)[f]
    ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    p = uniq[f]
    area2 = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    ok &= area2 > 1e-12
    f = f[ok]
    fc = None if fc is None else fc[ok]
    # duplicate faces (same vertex set)
    key = np.sort(f, axis=1)
    _, first = np.unique(key, axis=0, return_index=True)
    first.sort()
    f = f[first]
    fc = None if fc is None else fc[first]
    used = np.unique(f)
    remap = -np.ones(len(uniq), dtype=np.int64)
    remap[used] = np.arange(len(used))
    return uniq[used], remap[f], fc


def fit_box(v, box=255, centre=True, floor=False):
    """uniformly scale so the longest bbox side is `box` model units; centre x/z (and y unless floor)."""
    lo, hi = v.min(0), v.max(0)
    ext = (hi - lo).max() or 1.0
    s = box / ext
    c = (lo + hi) / 2
    w = (v - c) * s
    if floor:
        w[:, 1] -= w[:, 1].min()
    return w


def quantise(v, f, fc=None):
    """snap to the integer grid, then weld/drop again"""
    return clean(np.rint(v), f, fc)


def palette_quantise(rgb, k=8):
    """median-cut-ish k-means (numpy) -> palette (k,3) uint8 and index per row"""
    rgb = np.asarray(rgb, dtype=np.float64)
    uniq, inv, cnt = np.unique(rgb, axis=0, return_inverse=True, return_counts=True)
    inv = inv.reshape(-1)
    if len(uniq) <= k:
        return uniq.astype(np.uint8), inv
    # farthest-point seeding weighted by count, then a few Lloyd steps
    cent = [uniq[np.argmax(cnt)]]
    for _ in range(k - 1):
        d = np.min([np.linalg.norm(uniq - c, axis=1) for c in cent], axis=0) * np.sqrt(cnt)
        cent.append(uniq[np.argmax(d)])
    cent = np.array(cent)
    for _ in range(8):
        a = np.argmin(np.linalg.norm(uniq[:, None] - cent[None], axis=2), axis=1)
        for j in range(k):
            m = a == j
            if m.any():
                cent[j] = np.average(uniq[m], axis=0, weights=cnt[m])
    a = np.argmin(np.linalg.norm(uniq[:, None] - cent[None], axis=2), axis=1)
    return np.rint(cent).astype(np.uint8), a[inv]


# ------------------------------------------------------------------ QEM

def _plane_q(p0, p1, p2):
    n = np.cross(p1 - p0, p2 - p0)
    a = np.linalg.norm(n)
    if a < 1e-15:
        return np.zeros((4, 4)), 0.0
    n = n / a
    d = -n @ p0
    pl = np.array([n[0], n[1], n[2], d])
    return np.outer(pl, pl) * (a / 2), a / 2


def _optimal(Q, p0, p1):
    A = Q.copy()
    A[3, :] = [0, 0, 0, 1]
    best = None
    try:
        if abs(np.linalg.det(A)) > 1e-9:
            x = np.linalg.solve(A, np.array([0, 0, 0, 1.0]))
            h = np.append(x[:3], 1.0)
            best = (h @ Q @ h, x[:3])
    except np.linalg.LinAlgError:
        pass
    for p in (p0, p1, (p0 + p1) / 2):
        h = np.append(p, 1.0)
        c = h @ Q @ h
        if best is None or c < best[0] - 1e-12:
            best = (c, p)
    return best


class Decimator:
    """Garland-Heckbert quadric edge collapse with boundary preservation and a recorded history, so any
    face count can be materialised by replaying k collapses (used by the byte-budget binary search)."""

    def __init__(self, v, f, fc=None, boundary_weight=100.0):
        self.v = np.array(v, dtype=np.float64)
        self.f0 = np.array(f, dtype=np.int64)
        self.fc0 = fc
        n = len(self.v)
        self.Q = np.zeros((n, 4, 4))
        for tri in self.f0:
            q, _ = _plane_q(*self.v[tri])
            for i in tri:
                self.Q[i] += q
        # boundary edges: add a plane through the edge perpendicular to the face
        ecount = {}
        for fi, tri in enumerate(self.f0):
            for k in range(3):
                a, b = int(tri[k]), int(tri[(k + 1) % 3])
                ecount.setdefault((min(a, b), max(a, b)), []).append(fi)
        for (a, b), fl in ecount.items():
            if len(fl) == 1:
                tri = self.f0[fl[0]]
                p0, p1, p2 = self.v[tri]
                fn = np.cross(p1 - p0, p2 - p0)
                e = self.v[b] - self.v[a]
                nn = np.cross(e, fn)
                L = np.linalg.norm(nn)
                if L > 1e-12:
                    nn /= L
                    pl = np.append(nn, -nn @ self.v[a])
                    q = np.outer(pl, pl) * boundary_weight * np.linalg.norm(e) ** 2 / 4
                    self.Q[a] += q; self.Q[b] += q
        self.faces = [tuple(t) for t in self.f0.tolist()]
        self.alive = [True] * len(self.faces)
        self.vfaces = [set() for _ in range(n)]
        for i, t in enumerate(self.faces):
            for a in t:
                self.vfaces[a].add(i)
        self.version = [0] * n
        self.removed = [False] * n
        self.history = []            # (u, v, newpos, faces_alive_after)
        self.nfaces = len(self.faces)
        self.heap = []
        for (a, b) in ecount:
            self._push(a, b)
        self._run()

    def _push(self, a, b):
        Q = self.Q[a] + self.Q[b]
        c, p = _optimal(Q, self.v[a], self.v[b])
        heapq.heappush(self.heap, (c, a, b, self.version[a], self.version[b], p))

    def _flips(self, a, b, p):
        for fi in self.vfaces[a] | self.vfaces[b]:
            t = self.faces[fi]
            if b in t and a in t:
                continue
            pts = [self.v[i] if i not in (a, b) else None for i in t]
            old = [self.v[i] for i in t]
            new = [x if x is not None else p for x in pts]
            n0 = np.cross(old[1] - old[0], old[2] - old[0])
            n1 = np.cross(new[1] - new[0], new[2] - new[0])
            l0, l1 = np.linalg.norm(n0), np.linalg.norm(n1)
            if l1 < 1e-12:
                return True
            if l0 > 1e-12 and (n0 @ n1) / (l0 * l1) < 0.2:
                return True
        return False

    def _run(self):
        while self.heap and self.nfaces > 4:
            c, a, b, va, vb, p = heapq.heappop(self.heap)
            if self.removed[a] or self.removed[b] or va != self.version[a] or vb != self.version[b]:
                continue
            if self._flips(a, b, p):
                continue
            # collapse b into a
            self.v[a] = p
            self.Q[a] = self.Q[a] + self.Q[b]
            self.removed[b] = True
            self.version[a] += 1
            for fi in list(self.vfaces[b]):
                t = self.faces[fi]
                nt = tuple(a if i == b else i for i in t)
                self.vfaces[b].discard(fi)
                if len(set(nt)) < 3:
                    self.alive[fi] = False
                    self.nfaces -= 1
                    for i in t:
                        self.vfaces[i].discard(fi)
                else:
                    self.faces[fi] = nt
                    self.vfaces[a].add(fi)
            self.history.append((a, b, p.copy(), self.nfaces))
            nb = set()
            for fi in self.vfaces[a]:
                nb.update(self.faces[fi])
            nb.discard(a)
            for x in nb:
                self._push(min(a, x), max(a, x))
                self.version[x] += 0

    def at(self, target_faces):
        """(v, f, fc) with approximately `target_faces` triangles (the first history point <= target)"""
        k = 0
        lo, hi = 0, len(self.history)
        # history faces are non-increasing
        while lo < hi:
            mid = (lo + hi) // 2
            if self.history[mid][3] <= target_faces:
                hi = mid
            else:
                lo = mid + 1
        k = min(lo + 1, len(self.history)) if lo < len(self.history) else len(self.history)
        if target_faces >= len(self.f0):
            k = 0
        return self.replay(k)

    def replay(self, k):
        # union-find replay
        n = len(self._orig)
        parent = list(range(n))

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        pos = self._orig.copy()
        for a, b, p, _ in self.history[:k]:
            parent[find(b)] = find(a)
            pos[find(a)] = p
        m = np.array([find(i) for i in range(n)])
        f = m[self.f0]
        ok = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
        f = f[ok]
        fc = None if self.fc0 is None else self.fc0[ok]
        used = np.unique(f)
        remap = -np.ones(n, dtype=np.int64)
        remap[used] = np.arange(len(used))
        return pos[used], remap[f], fc


_orig_init = Decimator.__init__


def _init(self, v, f, fc=None, boundary_weight=100.0):
    self._orig = np.array(v, dtype=np.float64)
    _orig_init(self, v, f, fc, boundary_weight)


Decimator.__init__ = _init


def cluster_pre(v, f, fc, target_faces):
    """vertex clustering to cut huge meshes down before QEM"""
    if len(f) <= target_faces:
        return v, f, fc
    lo, hi = v.min(0), v.max(0)
    ext = (hi - lo).max()
    n = 8
    best = (v, f, fc)
    while True:
        cell = ext / n
        key = np.floor((v - lo) / cell).astype(np.int64)
        _, inv = np.unique(key, axis=0, return_inverse=True)
        inv = inv.reshape(-1)
        cnt = np.bincount(inv)
        cen = np.stack([np.bincount(inv, weights=v[:, i]) for i in range(3)], 1) / cnt[:, None]
        nf = inv[f]
        ok = (nf[:, 0] != nf[:, 1]) & (nf[:, 1] != nf[:, 2]) & (nf[:, 0] != nf[:, 2])
        if ok.sum() >= target_faces or n > 512:
            break
        n = int(n * 1.3) + 1
    return clean(cen, nf[ok], None if fc is None else fc[ok])
