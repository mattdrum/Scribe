"""Glow / shading-flag list (PROPOSED), aligned with the texture record's paint plan
(/workspace/scribe-02/textures/ADR-textures-draft.md §8.2 M3PAINT, §8.4).

Transparency (glass) needs no new encoding: a face paint is an ordinary paint slot and COLORA (0x21) already
carries alpha; the existing Python renderer blends it on 3D faces (verified, see design record).

Glow (unshaded: heater glow, lit LED) is a per-face SHADING attribute, not a colour.  Proposal: an optional
flags list at the END of the M3PAINT body, after the paint plan and the optional group map.  M3PAINT is
length-prefixed, so the list is present exactly when bytes remain inside `len`.  No head bit is needed (all
8 head bits are assigned in the texture draft).

    [flags list]  b fhead
                    bits 0-1  granularity: 0 base (whole object), 1 group, 2 facet-RLE, 3 facet-sparse
                    bits 2-7  reserved (0)
                  body, same shapes as the paint plan but the value is a flag byte instead of a paint:
                    0 base         : b flags                      bit0 glow (unshaded), bit1 no face edges
                    1 group        : u n, n x (u group, b flags)
                    2 facet-RLE    : u nruns, nruns x (u run_len, b flags)
                    3 facet-sparse : b base_flags, u n, n x (u face_index_delta, b flags)
Old receivers skip the whole M3PAINT op by length, so nothing breaks; a receiver that knows M3PAINT but not the
flags list must ignore trailing bytes (rule to state in the texture record).
Library defaults: a library entry may list glow groups in its metadata (receiver-side), 0 B on air."""
from __future__ import annotations
import sys
sys.path.insert(0, "/workspace/scribe-ui/scribe")
from scribe import format as F

GLOW = 1
NO_EDGES = 2


def u_len(v):
    w = F.W(); w.u(v); return len(w.b)


def enc_flags(face_flags, face_groups):
    """smallest flags list for per-face flag bytes; returns (form, bytes)"""
    from collections import defaultdict, Counter
    cands = {}
    if len(set(face_flags)) == 1:
        cands["base"] = bytes([0]) + bytes([face_flags[0]])
    gp = defaultdict(set)
    for fl, g in zip(face_flags, face_groups):
        gp[g].add(fl)
    if all(len(s) == 1 for s in gp.values()):
        listed = [(g, next(iter(s))) for g, s in sorted(gp.items()) if next(iter(s)) != 0]
        b = bytes([1]) + _u(len(listed))
        for g, fl in listed:
            b += _u(g) + bytes([fl])
        cands["group"] = b
    runs = []
    for fl in face_flags:
        if runs and runs[-1][1] == fl:
            runs[-1][0] += 1
        else:
            runs.append([1, fl])
    b = bytes([2]) + _u(len(runs))
    for n, fl in runs:
        b += _u(n) + bytes([fl])
    cands["facet-rle"] = b
    base = Counter(face_flags).most_common(1)[0][0]
    exc = [(i, fl) for i, fl in enumerate(face_flags) if fl != base]
    b = bytes([3, base]) + _u(len(exc))
    prev = 0
    for i, fl in exc:
        b += _u(i - prev) + bytes([fl]); prev = i
    cands["facet-sparse"] = b
    tie = {"base": 0, "group": 1, "facet-sparse": 2, "facet-rle": 3}
    best = min(cands.items(), key=lambda kv: (len(kv[1]), tie[kv[0]]))
    return best, {k: len(v) for k, v in cands.items()}


def _u(v):
    w = F.W(); w.u(v); return bytes(w.b)


if __name__ == "__main__":
    sys.path.insert(0, "/workspace/scribe-02/import3d")
    sys.path.insert(0, "/workspace/scribe-02/import3d/library")
    import scene as S, registry as RG
    for slug, glow_groups in (("tube-octal", {"heater"}), ("led-5mm", {"lens"})):
        e = RG.get_entry(slug)
        pr = S.entry_parts(e)
        fl = [GLOW if p["group"] in glow_groups else 0 for p in pr if p["kind"] in ("f", "l")]
        gm = {}
        fg = [gm.setdefault(p["group"], len(gm)) for p in pr if p["kind"] in ("f", "l")]
        best, sizes = enc_flags(fl, fg)
        print(slug, len(fl), "faces;", "glow faces", sum(1 for x in fl if x), "; sizes", sizes, "; chosen", best[0], len(best[1]))
