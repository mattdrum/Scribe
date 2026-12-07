"""Compound library objects: storage in the library file, card cost (reference), inline cost (flattened M3_* ops),
and the editor 'explode compound' action (compound -> ordinary inline ops).

Library-file compound body (proposed), per part:
    b flags         bits 0-1 kind: 0 library entry, 1 native primitive, 2 nested compound
                    bit 2 nparams byte follows (else 0 params); bit 3 rotation present (else 0,0,0)
                    bit 4 scale present (else 256); bit 5 per-part paint-override list follows
    u ref           entry id / primitive kind / compound id
    [u nparams, nparams x u]
    3s position     delta from the previous part (zigzag varint)
    [3s rotation]   1/1024 turn
    [u scale/256]
    [override list] u n, n x (u group, u paint)      (paint-plan group form of the texture record)
"""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-02/import3d")
sys.path.insert(0, "/workspace/scribe-02/import3d/library")
from scribe_ops import ops_bytes, zsize
import libcost as LC
import registry as RG
import compounds as CP


def u(v):
    return LC.u_len(v)


def zz(v):
    return (v << 1) ^ (v >> 63) if v < 0 else v << 1


def compound_lib_bytes(parts, ids):
    n = u(len(parts))
    prev = [0, 0, 0]
    detail = []
    for p in parts:
        start = n
        n += 1                                   # flags
        n += u(ids[p.ref])                       # ref
        if p.params:
            n += u(len(p.params)) + sum(u(x) for x in p.params)
        for k in range(3):
            n += u(zz(p.pos[k] - prev[k]))
        prev = list(p.pos)
        if any(p.rot):
            n += sum(u(zz(a)) for a in p.rot)
        if p.scale != 256:
            n += u(p.scale)
        if p.overrides:
            n += u(len(p.overrides)) + 2 * len(p.overrides)
        detail.append((p.label or str(p.ref), n - start))
    return n, detail


class Ids:
    """renumber 3D ids of a list of ops by an offset, avoiding collisions when flattening several parts"""
    def __init__(self):
        self.next = 1


def shift_ops(ops, root, idmap):
    out = []
    for o in ops:
        o = list(o)
        if o[0] in ("M3_LATHE", "M3_EXTRUDE", "M3_MESH", "M3_WIRE"):
            o[1] = idmap(o[1])
        elif o[0] in ("M3_PLACE", "M3_REPEAT"):
            o[1] = idmap(o[1]); o[2] = idmap(o[2])
        out.append(tuple(o))
    return out, idmap(root)


def explode(parts, comps=None, depth=0):
    """editor 'explode compound': return ordinary M3_* ops (geometry + M3_PLACE) equivalent to the compound"""
    comps = comps or RG.compounds()
    if depth > 4:
        raise ValueError("compound nesting deeper than 4")
    ids = Ids()
    mapping = {}

    def idmap(i):
        if i not in mapping:
            mapping[i] = ids.next; ids.next += 1
        return mapping[i]
    ops = []
    root = ids.next; ids.next += 1          # new group holding the parts
    for p in parts:
        if p.kind == 1:
            continue                        # native primitives are not existing ops (M3_PRIM proposal); counted apart
        if isinstance(p.ref, str) and p.ref in comps:
            sub_ops, sub_root = explode(comps[p.ref], comps, depth + 1)
            sub_ops, sub_root = shift_ops(sub_ops, sub_root, idmap)
        else:
            e = RG.get_entry(p.ref)
            sub_ops, sub_root = shift_ops(e.ops, e.root, idmap)
        ops += sub_ops
        rx, ry, rz = p.rot
        ops.append(("M3_PLACE", root, sub_root, *p.pos, rx, ry, rz, p.scale, 0, 0))
    return ops, root


def native_prim_inline(parts):
    """bytes for native primitive parts when flattened inline as M3_PRIM ops plus placements"""
    import prim_cost as PC
    n = 0
    for p in parts:
        if p.kind == 1:
            n += PC.prim_bytes(p.ref, p.params)
            n += len(ops_bytes([("M3_PLACE", 1, 2, *p.pos, *p.rot, p.scale, 0, 0)]))
    return n


if __name__ == "__main__":
    reg = RG.registry()
    ids = {slug: i + 1 for i, slug in enumerate(sorted(reg))}
    ids["wheel"] = 8
    print(f"{'compound':20s} {'parts':>5s} {'library body':>12s} {'card ref':>8s} {'inline flattened':>16s} {'inline zstd':>11s}")
    for name, parts in RG.compounds().items():
        lib, detail = compound_lib_bytes(parts, ids)
        ops, root = explode(parts)
        ib = len(ops_bytes(ops)) + native_prim_inline(parts)
        iz = zsize(ops_bytes(ops))
        ref = LC.ref_bytes(200 + len(name), 0)
        print(f"{name:20s} {len(parts):5d} {lib:12d} {ref:8d} {ib:16d} {iz:11d}")
        print("     parts:", ", ".join(f"{d[0]} {d[1]}B" for d in detail))


def tower_repeat_lib_bytes(sections, ids):
    """tower series stored as one repeated part: flags(repeat) u ref, 3s step, u count"""
    return 1 + 1 + u(ids["tower-section"]) + 3 + u(sections)


def parts_geometry_bytes():
    """library-file size of the part entries used by the compounds (their geometry recipes)"""
    out = {}
    for slug in ["pcb", "ic-dip", "led-5mm", "resistor-axial", "capacitor-electrolytic-radial",
                 "capacitor-ceramic-disc", "battery-coin", "switch-slide", "car-body", "car-windows",
                 "tower-section"]:
        e = RG.get_entry(slug)
        out[slug] = LC.inline_bytes(e)[0]
    return out
