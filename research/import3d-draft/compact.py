"""PROPOSED compact mesh encoding for SCRIBE (draft only, not in the format).

Connectivity: Edgebreaker CLERS (Rossignac 1999) on a corner table, one symbol per triangle, fixed
prefix code  C = 0, L = 100, E = 101, R = 110, S = 111  (guaranteed <= 2 bits/triangle on average for
a closed genus-0 mesh; an entropy coder or zstd does better on the long runs).
Geometry: vertices are written once, in the order the walk first reaches them (a 'C' triangle creates
the vertex, so no index is ever sent), as zigzag residuals of the parallelogram prediction
c.v = c.p.v + c.n.v - c.o.v (delta from the previous written vertex for the three vertices of a
component's first triangle).
Holes: every boundary loop is closed with a virtual apex vertex before the walk, so open surfaces
cost about 2 bits per boundary edge more.  Handles (genus > 0): each costs two uleb indices.

`measure_compact` costs this scheme exactly from the walk (the walk is the encoder).  The decoder is
the standard Edgebreaker zipper (Rossignac, Safonova, Szymczak 2001) and is not built in the
prototype; connectivity round-trip is therefore ASSERTED BY THE LITERATURE, NOT BY THIS PROTOTYPE.
The vertex stream is verified by rebuilding positions from the residuals (see tests in report)."""
from __future__ import annotations
import math
import numpy as np


def zz(v):
    return (v << 1) ^ (v >> 63) if v < 0 else v << 1


def leb_bytes(v):
    n = 1
    while v >= 128:
        v >>= 7; n += 1
    return n


def _ekey(a, b):
    return (a, b) if a < b else (b, a)


def split_nonmanifold(v, faces):
    """duplicate vertices so every edge has <= 2 faces and every vertex link is one fan."""
    v = np.array(v, dtype=np.float64)
    faces = [list(map(int, t)) for t in faces]
    for _ in range(500):
        changed = False
        em = {}
        for fi, t in enumerate(faces):
            for k in range(3):
                em.setdefault(_ekey(t[k], t[(k + 1) % 3]), []).append(fi)
        for key, lst in em.items():
            if len(lst) > 2:
                x, y = key
                for fi in lst[2:]:
                    n0 = len(v)
                    v = np.vstack([v, v[[x, y]]])
                    faces[fi] = [n0 if a == x else (n0 + 1 if a == y else a) for a in faces[fi]]
                changed = True
                break
        if changed:
            continue
        vf = {}
        for fi, t in enumerate(faces):
            for x in t:
                vf.setdefault(x, []).append(fi)
        for x, fl in vf.items():
            if len(fl) < 2:
                continue
            adj = {fi: set() for fi in fl}
            byedge = {}
            for fi in fl:
                t = faces[fi]
                for y in t:
                    if y != x:
                        byedge.setdefault(y, []).append(fi)
            for y, lst in byedge.items():
                for a in lst:
                    for b in lst:
                        if a != b:
                            adj[a].add(b)
            seen, comps = set(), []
            for fi in fl:
                if fi in seen:
                    continue
                st, comp = [fi], []
                seen.add(fi)
                while st:
                    g = st.pop(); comp.append(g)
                    for h in adj[g]:
                        if h not in seen:
                            seen.add(h); st.append(h)
                comps.append(comp)
            if len(comps) > 1:
                for comp in comps[1:]:
                    nid = len(v)
                    v = np.vstack([v, v[x][None]])
                    for fi in comp:
                        faces[fi] = [nid if a == x else a for a in faces[fi]]
                changed = True
        if not changed:
            break
    return v, [tuple(t) for t in faces]


def orient_consistent(faces):
    faces = [list(map(int, t)) for t in faces]
    em = {}
    for fi, t in enumerate(faces):
        for k in range(3):
            em.setdefault(_ekey(t[k], t[(k + 1) % 3]), []).append(fi)
    flip = [None] * len(faces)
    for s in range(len(faces)):
        if flip[s] is not None:
            continue
        flip[s] = False
        st = [s]
        while st:
            fi = st.pop()
            t = faces[fi][::-1] if flip[fi] else faces[fi]
            dirs = {(t[k], t[(k + 1) % 3]) for k in range(3)}
            for k in range(3):
                for fj in em[_ekey(t[k], t[(k + 1) % 3])]:
                    if fj == fi or flip[fj] is not None:
                        continue
                    u = faces[fj]
                    same = any((u[m], u[(m + 1) % 3]) in dirs for m in range(3))
                    flip[fj] = (not flip[fi]) if same else flip[fi]
                    st.append(fj)
    out = [tuple(faces[i][::-1]) if flip[i] else tuple(faces[i]) for i in range(len(faces))]
    cnt = {}
    for t in out:
        for k in range(3):
            e = (t[k], t[(k + 1) % 3])
            cnt[e] = cnt.get(e, 0) + 1
    return out, all(c == 1 for c in cnt.values())


def close_holes(faces, nv):
    """add a virtual apex per boundary loop.  returns faces, number of apexes, boundary edge count"""
    faces = [tuple(t) for t in faces]
    d = {}
    for t in faces:
        for k in range(3):
            d[(t[k], t[(k + 1) % 3])] = True
    bnd = [(a, b) for (a, b) in d if (b, a) not in d]          # directed boundary edges (a->b)
    if not bnd:
        return faces, 0, 0
    nxt = {}
    for a, b in bnd:
        nxt.setdefault(a, []).append(b)
    seen = set()
    nap = 0
    out = list(faces)
    for a, b in bnd:
        if (a, b) in seen:
            continue
        apex = nv + nap
        nap += 1
        cur = (a, b)
        while cur not in seen:
            seen.add(cur)
            x, y = cur
            out.append((y, x, apex))          # opposite direction to the existing face
            ny = nxt.get(y, [None])
            cur = (y, ny[0]) if ny[0] is not None else cur
            if cur[1] is None:
                break
    return out, nap, len(bnd)


def corner_table(faces):
    vt = [x for t in faces for x in t]
    n = len(vt)
    o = [-1] * n
    em = {}
    for c in range(n):
        nx = c - c % 3 + (c + 1) % 3
        pv = c - c % 3 + (c + 2) % 3
        em.setdefault((vt[nx], vt[pv]), []).append(c)       # edge opposite c, as directed nx->pv
    for (a, b), cs in em.items():
        twin = em.get((b, a))
        if twin:
            o[cs[0]] = twin[0]
    return vt, o


def nx_(c):
    return c - c % 3 + (c + 1) % 3


def pv_(c):
    return c - c % 3 + (c + 2) % 3


def eb_walk(vt, o, nfaces):
    """Edgebreaker walk over all components.  returns (clers, vertex_order, parallelogram sources,
    handles, components, comp_start_vertices)"""
    vis = [False] * nfaces
    vseen = {}
    order = []
    clers = []
    pred = {}                # vertex -> (p, n, opp) vertices used for the parallelogram
    handles = 0
    comps = 0
    starts = []

    def mark_v(x):
        if x not in vseen:
            vseen[x] = len(order)
            order.append(x)

    def walk(c):
        nonlocal handles
        stack = []
        while True:
            if c < 0 or vis[c // 3]:
                handles += 1                       # reached an already visited triangle
                if not stack:
                    return
                c = stack.pop()
                continue
            vis[c // 3] = True
            r, l = o[nx_(c)], o[pv_(c)]
            vtx = vt[c]
            if vtx not in vseen:
                clers.append("C")
                pred[vtx] = (vt[pv_(c)], vt[nx_(c)], vt[o[c]] if o[c] >= 0 else None)
                mark_v(vtx)
                c = r
                continue
            rv = r < 0 or vis[r // 3]
            lv = l < 0 or vis[l // 3]
            if rv and lv:
                clers.append("E")
                if not stack:
                    return
                c = stack.pop()
            elif rv:
                clers.append("R"); c = l
            elif lv:
                clers.append("L"); c = r
            else:
                clers.append("S"); stack.append(l); c = r

    for s in range(nfaces):
        if vis[s]:
            continue
        comps += 1
        c0 = 3 * s
        vis[s] = True
        for k in (c0, c0 + 1, c0 + 2):
            starts.append(vt[k])
            mark_v(vt[k])
        # start: Compress(c.o); pick the corner with a real opposite
        cc = next((k for k in (c0, c0 + 1, c0 + 2) if o[k] >= 0), None)
        if cc is not None:
            walk(o[cc])
    return "".join(clers), order, pred, handles, comps, starts


CODE_BITS = {"C": 1, "L": 3, "E": 3, "R": 3, "S": 3}


def measure_compact(v, faces):
    """cost of the proposal for integer vertices v (N,3) and triangles."""
    v = np.rint(np.asarray(v)).astype(np.int64)
    nv0 = len(v)
    v2, f2 = split_nonmanifold(v, faces)
    v2 = np.rint(v2).astype(np.int64)
    f2, orient_ok = orient_consistent(f2)
    nv1 = len(v2)
    f3, napex, nbnd = close_holes(f2, nv1)
    vt, o = corner_table(f3)
    clers, order, pred, handles, comps, starts = eb_walk(vt, o, len(f3))
    # vertex stream (apexes are virtual: not written)
    real = [x for x in order if x < nv1]
    deltas = []
    last = np.zeros(3, dtype=np.int64)
    startset = set(starts)
    pos = {}
    for x in real:
        p = pred.get(x)
        base = last
        if x not in startset and p is not None and all(q is not None and q < nv1 for q in p):
            base = v2[p[0]] + v2[p[1]] - v2[p[2]]
        deltas.append([int(v2[x][k] - base[k]) for k in range(3)])
        last = v2[x]
    leb = sum(8 * leb_bytes(zz(c)) for d in deltas for c in d)
    fixed = {}
    for w in (6, 8, 10):
        lim = 1 << (w - 1)
        fixed[w] = sum((w if zz(c) < lim else w + 8 * leb_bytes(zz(c))) for d in deltas for c in d)
    vb = min([leb] + list(fixed.values()))
    cbits = sum(CODE_BITS[c] for c in clers)
    # handles: two indices into the vertex/triangle sequence
    lg = max(1, math.ceil(math.log2(max(2, len(f3)))))
    hbits = handles * 2 * lg
    # component starts beyond the first cost nothing extra here (3 vertices already in the stream)
    head = 8 + 8 * leb_bytes(len(real))
    total = head + cbits + hbits + vb
    nclers = len(clers)
    cnt = {k: clers.count(k) for k in "CLERS"}
    H = 0.0
    for k, nk in cnt.items():
        if nk:
            p = nk / nclers
            H -= p * math.log2(p)
    return {"bytes": (total + 7) // 8, "conn_bits": cbits, "vert_bits": vb, "vert_leb_bits": leb,
            "fixed": fixed, "handles": handles, "comps": comps, "apex": napex, "bnd_edges": nbnd,
            "clers": cnt, "clers_entropy_bits_per_tri": H, "nv_written": len(real),
            "vertex_deltas": deltas, "split_added": nv1 - nv0, "orient_ok": orient_ok,
            "entropy_conn_bits": H * nclers}
