"""Bundled Natural Earth basemap (public domain). NEB1, shared with the Rust viewer.

The stream never carries these coordinates. MAPVIEW basemap 2 asks for land; the receiver
picks 1:10m, 1:50m or 1:110m from the span of the frame.
"""
from __future__ import annotations

import struct
from pathlib import Path
from .resources import RESOURCE_ROOT
from .receive_io import read_file

ROOT = RESOURCE_ROOT / "scribe"
PATH = ROOT / "lib" / "ne_basemap.neb"

_PACK = None


def load(path=None):
    global _PACK
    if _PACK is None or path:
        _PACK = _parse(read_file(path or PATH, 8 * 1024 * 1024))
    return _PACK


def _parse(b: bytes):
    if b[:4] != b"NEB1":
        raise ValueError("not an NEB1 basemap")
    p = 4
    ver, nscales = b[p], b[p + 1]
    p += 2
    if ver != 1:
        raise ValueError(f"basemap version {ver}")
    scales = []
    for _ in range(nscales):
        sid = b[p]
        span = struct.unpack_from("<f", b, p + 1)[0]
        p += 5
        nlay = b[p]
        p += 1
        layers = []
        for _ in range(nlay):
            kind = b[p]
            p += 1
            count = struct.unpack_from("<I", b, p)[0]
            p += 4
            feats = []
            if kind == 7:
                for _ in range(count):
                    lat, lon = struct.unpack_from("<ii", b, p)
                    p += 8
                    n = b[p]
                    p += 1
                    name = b[p:p + n].decode("utf-8", "replace")
                    p += n
                    feats.append((lat, lon, name))
            else:
                for _ in range(count):
                    n = struct.unpack_from("<H", b, p)[0]
                    p += 2
                    pts = [struct.unpack_from("<ii", b, p + 8 * i) for i in range(n)]
                    p += 8 * n
                    feats.append(pts)
            layers.append((kind, feats))
        scales.append((sid, span, layers))
    return scales


def scale_for(span_deg, pack=None):
    pack = pack or load()
    # finest scale whose max span covers this view; scales are stored finest first
    for sid, max_span, layers in pack:
        if span_deg <= max_span:
            return sid, layers
    return pack[-1][0], pack[-1][2]


def _hits(pts, la0, la1, lo0, lo1):
    for lat, lon in pts:
        if la0 <= lat <= la1 and lo0 <= lon <= lo1:
            return True
    lats = [p[0] for p in pts]
    lons = [p[1] for p in pts]
    return not (max(lats) < la0 or min(lats) > la1 or max(lons) < lo0 or min(lons) > lo1)


# kind -> (closed, fill rgba or None, stroke rgba, width)
STYLE = {
    1: (True, (221, 234, 200, 255), (150, 160, 140, 255), 0.6),
    2: (False, None, (70, 110, 150, 255), 0.8),
    3: (False, None, (70, 70, 70, 255), 0.7),
    4: (False, None, (150, 150, 150, 255), 0.4),
    5: (True, (186, 214, 232, 255), (120, 160, 190, 255), 0.4),
    6: (False, None, (70, 130, 180, 255), 0.6),
}


def draw(it, st, mv):
    """Paint the bundled basemap inside an open map frame. `mv` is the renderer's map tuple."""
    la0, lo0, la1, lo1 = mv[4], mv[5], mv[6], mv[7]
    if mv[8] == 2:
        span = abs(mv[6]) * 2          # aeqd: lat1 is the radius in degrees
    else:
        span = max(abs(la0 - la1), abs(lo0 - lo1))
    _sid, layers = scale_for(span)
    box = (min(la0, la1) * 1e5 - 5e4, max(la0, la1) * 1e5 + 5e4,
           min(lo0, lo1) * 1e5 - 5e4, max(lo0, lo1) * 1e5 + 5e4)
    for kind, feats in layers:
        if kind == 7:
            # Dots use an explicit colour. geomark would follow the current stroke, which is
            # not the same in a filled card and a by-reference expansion of that card.
            if span > 8:
                continue
            from .render import ellipse_segs, tf_segs
            for lat, lon, name in feats:
                if not (box[0] <= lat <= box[1] and box[2] <= lon <= box[3]):
                    continue
                x, y = it.proj(st["map"], lat / 1e5, lon / 1e5)
                it.be.clips = st["clips"]
                it.be.draw(tf_segs(st["m"], ellipse_segs(x, y, 2.2, 2.2)),
                           ("solid", (40, 40, 40, 255)), None, 0, st, False)
                if span < 4 and name:
                    # Card/page units, independent of the map's geographic zoom,
                    # matching the Rust reader (PR #152). Natural Earth only
                    # labels places (cities) here; those read at 6.5 page pixels.
                    size = 6.5
                    it.text(st, x + 5, y + size / 2 - 1, name, talign=0, size=size)
            continue
        closed, fill, stroke, width = STYLE[kind]
        paint = (("solid", fill) if fill else None, ("solid", stroke) if stroke else None)
        ss = dict(st)
        ss["width"] = width
        for pts in feats:
            if not _hits(pts, *box):
                continue
            it.geopath(ss, 1 if closed else 0, (0, pts), paint=paint)
