"""Cost of a library reference versus inline geometry, for the starter 3D object library."""
from __future__ import annotations
import sys, json
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
from scribe_ops import ops_bytes, zsize
import recipes as R, recipes_more as M, recipes_comp as C


def u_len(v):
    n = 1
    while v >= 128:
        v >>= 7; n += 1
    return n


def renumber(ops, mapping):
    out = []
    for o in ops:
        o = list(o)
        if o[0] in ("M3_LATHE", "M3_EXTRUDE", "M3_MESH", "M3_WIRE"):
            o[1] = mapping.setdefault(o[1], len(mapping) + 1)
        elif o[0] in ("M3_PLACE", "M3_REPEAT"):
            o[1] = mapping.setdefault(o[1], len(mapping) + 1)
            o[2] = mapping.setdefault(o[2], len(mapping) + 1)
        out.append(tuple(o))
    return out


def inline_bytes(e):
    ops = renumber(e.ops, {})
    b = ops_bytes(ops)
    return len(b), zsize(b)


def ref_bytes(entry_id, nparams=0, mode_bits=True):
    """proposed M3_USE3D: op(1) [len] u entry_id, b flags(mode/params count), nparams x u"""
    body = u_len(entry_id) + (1 if mode_bits else 0) + nparams
    return 1 + u_len(body) + body


def all_entries():
    es = [f() for f in R.STARTER]
    for f in M.MORE:
        es.append(f())
    return es


if __name__ == "__main__":
    rows = []
    tot_lib = 0
    for i, e in enumerate(all_entries(), 1):
        ib, iz = inline_bytes(e)
        rb = ref_bytes(i, len(e.params))
        rows.append((i, e.slug, e.category, ib, iz, rb, e.fallback))
        tot_lib += ib
    print(f"{'id':>3} {'slug':24s} {'inline':>7} {'inl zstd':>8} {'ref':>4}")
    for r in rows:
        print(f"{r[0]:3d} {r[1]:24s} {r[3]:7d} {r[4]:8d} {r[5]:4d}")
    print("entries", len(rows), "library total (inline sum)", tot_lib)
