"""Reference rendering of the map records and drawing ops (see maps.py).

The functions take the interpreter `it` and the graphics state `st`; geometry is projected with the
current MAPVIEW (`st["map"]`). Labels use the Hershey font with a white halo so they stay legible
over any basemap; with MOPT collision avoidance on they pick the free position around the anchor
that overlaps the fewest labels already placed."""
from __future__ import annotations

import datetime as _dt
import math

from . import hershey, mapsyms
from . import maps as M
from . import magnetic as MAG
from . import layers as LAY
from .render import tf_segs, ellipse_segs, rrect_segs, mscale, mul

INK = (30, 30, 30, 255)
GRAYLINE = (110, 110, 110, 255)
DEG = "°"


# ------------------------------------------------------------------ state helpers
def _opt(st):
    o = st.get("mapopt")
    if o is None:
        o = st["mapopt"] = dict(collide=False, halo=True, units=0, fmt=0, sphere=False, magnetic=False, date=None, datum=0)
        M.use_earth()                       # every D chunk starts from the default figure: WGS84 ellipsoid
    return o


def _labels(st, mv):
    lab = st.get("maplabels")
    if lab is None or lab[0] != id(mv):
        lab = st["maplabels"] = [id(mv), []]
    return lab[1]


def _view(it, st):
    mv = st.get("map")
    if mv is None:
        w = "map op without MAPVIEW ignored"
        if w not in it.warnings:
            it.warnings.append(w)
    return mv


def collect(it, op):
    """r-chunk records -> it.geo"""
    n = op[0]
    if n in ("WPT", "ROUTE", "GTRACK", "AREA"):
        norm, pr = M.normalize_record(op)       # records at any precision are drawn from default-unit values
        it.geo[n][op[1]] = norm
        if not hasattr(it, "geo_prec"):
            it.geo_prec = {}
        it.geo_prec[(n, op[1])] = pr


def _px(mv, lat, lon):
    return M.project_aeqd(mv, lat, lon) if mv[8] == 2 else _proj(mv, lat, lon)


def _proj(mv, lat, lon):
    x, y, w, h, la0, lo0, la1, lo1, proj = mv
    px = x + (lon - lo0) / (lo1 - lo0) * w
    if proj == 1:
        mr = lambda la: math.log(math.tan(math.pi / 4 + math.radians(max(-85.05, min(85.05, la))) / 2))
        py = y + (mr(la0) - mr(lat)) / (mr(la0) - mr(la1)) * h
    else:
        py = y + (la0 - lat) / (la0 - la1) * h
    return (px, py)


def _inside(mv, p, margin=0):
    x, y, w, h = mv[:4]
    if mv[8] == 2:
        r = min(w, h) / 2 - margin
        return math.hypot(p[0] - (x + w / 2), p[1] - (y + h / 2)) <= r
    return x + margin <= p[0] <= x + w - margin and y + margin <= p[1] <= y + h - margin


def _units_km(st):
    return M.UNIT_KM[_opt(st)["units"]], M.UNIT_NAME[_opt(st)["units"]]


def _fmt_dist(d_km, st):
    u, name = _units_km(st)
    v = d_km / u
    return f"{v:.2f} {name}" if v < 10 else f"{v:.1f} {name}" if v < 100 else f"{v:,.0f} {name}"


# ------------------------------------------------------------------ low-level drawing
def _draw(it, st, segs, fill=None, stroke=None, width=1.0, evenodd=False, dash=(), cap=5):
    if not it.draw_work(st, len(segs) + len(dash)):
        return
    m = st["m"]
    s2 = dict(st)
    s2["capjoin"], s2["dash"] = cap, dash
    it.be.clips = st["clips"]
    it.be.draw(tf_segs(m, segs), fill, stroke, width * mscale(m), s2, evenodd)


def _solid(c):
    return ("solid", c) if c else None


def _poly(pts, closed=False):
    segs = [("M", pts[0])] + [("L", p) for p in pts[1:]]
    return segs + ([("Z",)] if closed else [])


def _layout(s, size):
    parts = s.split(DEG)
    ws = [hershey.advance_width(0, p, size) if p else 0 for p in parts]
    gap = size * 0.5
    return parts, ws, gap, sum(ws) + gap * (len(parts) - 1)


def text_width(s, size):
    return _layout(s, size)[3]


def put_text(it, st, x, y, s, size, color=INK, align=0, halo=True):
    """Hershey text with a '°' glyph drawn as a ring; returns the rect it covers."""
    if not it.spend(len(s) * 8):
        return None
    from . import textlayout
    textlayout.charge_strokes(0, s, it.budget.fuel.charge)
    parts, ws, gap, W = _layout(s, size)
    x0 = x - (0 if align == 0 else W / 2 if align == 1 else W)
    segs, rings, cx = [], [], x0
    for i, p in enumerate(parts):
        if p:
            for ln in hershey.place(0, p, cx, y, size, 0)[0]:
                segs.append(("M", ln[0]))
                segs += [("L", q) for q in ln[1:]] or [("L", ln[0])]
        cx += ws[i]
        if i < len(parts) - 1:
            rings.append((cx + gap * 0.5, y - size * 0.8, size * 0.15))
            cx += gap
    for (rx, ry, rr) in rings:
        segs += ellipse_segs(rx, ry, rr, rr)
    if not it.draw_work(st, len(segs), 2 if halo and _opt(st)["halo"] else 1):
        return None
    m = st["m"]
    ts = dict(st)
    ts["capjoin"], ts["dash"] = 1 | (1 << 2), ()
    w = max(0.45, size * 0.075) * mscale(m)
    it.be.clips = st["clips"]
    d = tf_segs(m, segs)
    if halo and _opt(st)["halo"]:
        it.be.text(d, ("solid", (255, 255, 255, 225)), w * 3.6, ts, m=m)
    it.be.text(d, ("solid", color), w, ts, m=m)
    return (x0, y - size, x0 + W, y + size * 0.25)


_POS = {"E": (1, 0), "NE": (1, -1), "SE": (1, 1), "N": (0, -1), "S": (0, 1), "W": (-1, 0), "NW": (-1, -1),
        "SW": (-1, 1), "C": (0, 0)}


def _overlap(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return w * h if w > 0 and h > 0 else 0.0


def place_label(it, st, mv, ax, ay, lines, size=None, prefer=("E", "NE", "SE", "N", "S", "W", "NW", "SW"),
                color=None, off=5, align_center=False, skip_if_blocked=False, boxed=False):
    """Draw a (multi-line) label near the anchor; with MOPT collision avoidance pick the free spot.
    skip_if_blocked: with collision avoidance on, draw nothing (return None) when no candidate is free."""
    if not lines:
        return None
    color = color or it.color_of(st["tcolor"])
    size = size or max(6, min(st["tsize"], 14))
    lh = size * 1.25
    if not it.spend(sum(len(s) * 8 + 1 for s in lines)):
        return None
    Wd = max(text_width(s, size) for s in lines)
    Hd = len(lines) * lh
    lb = st.get("lbox") if boxed else None
    if lb is not None and not lb.active:
        lb = None
    if lb is not None:
        from . import lbox as LB
        # the box is the extent for placement; the text sits inside it (ADR 6, map anchoring)
        th = (len(lines) - 1) * lh + size
        g0 = LB.layout([(0.0, 0.0, Wd, th, size, 0)], lb)
        bx0, by0, bx1, by1 = g0["box"]
        mL, mT, mR, mB = -bx0, -by0, bx1 - Wd, by1 - th
        if lb.anchor:
            prefer = (("C", "E", "NE", "N", "NW", "W", "SW", "S", "SE")[lb.anchor - 1],)
        off = max(off, 0.4 * size) if lb.anchor else off
    rects = _labels(st, mv)
    fx, fy, fw, fh = mv[:4]
    best = None
    for pos in prefer:
        if not it.spend(len(rects) + 1):
            return None
        dx, dy = _POS[pos]
        x0 = ax + (off if dx > 0 else -off - Wd if dx < 0 else -Wd / 2)
        y0 = ay + (off / 2 if dy > 0 else -Hd - off / 2 if dy < 0 else -Hd / 2)
        r = (x0, y0, x0 + Wd, y0 + Hd)
        if lb is not None:
            # place the box (not the bare text): its near edge or corner sits `off` from the anchor
            bw, bh = Wd + mL + mR, th + mT + mB
            bx = ax + (off if dx > 0 else -off - bw if dx < 0 else -bw / 2)
            by = ay + (off / 2 if dy > 0 else -bh - off / 2 if dy < 0 else -bh / 2)
            if lb.offset:
                bx += lb.offset[0]
                by += lb.offset[1]
            r = (bx + mL, by + mT, bx + mL + Wd, by + mT + Hd)
            box_r = (bx, by, bx + bw, by + bh)
        else:
            box_r = r
        score = sum(_overlap(box_r, q) for q in rects)
        if mv[8] == 2:            # circular frame: all four corners must be inside the circle
            rr = min(fw, fh) / 2 - 1
            ok = all(math.hypot(qx - (fx + fw / 2), qy - (fy + fh / 2)) <= rr for qx in (r[0], r[2]) for qy in (r[1], r[3]))
        else:
            ok = fx <= r[0] and r[2] <= fx + fw and fy <= r[1] and r[3] <= fy + fh
        if lb is not None:
            rr = box_r
            if mv[8] == 2:
                rad = min(fw, fh) / 2 - 1
                ok = all(math.hypot(qx - (fx + fw / 2), qy - (fy + fh / 2)) <= rad for qx in (rr[0], rr[2]) for qy in (rr[1], rr[3]))
            else:
                ok = fx <= rr[0] and rr[2] <= fx + fw and fy <= rr[1] and rr[3] <= fy + fh
        if not ok:
            score += 1e6 + 1
        if best is None or score < best[0]:
            best = (score, r, box_r if lb is not None else None)
        if not _opt(st)["collide"] or score == 0:
            break
    if skip_if_blocked and _opt(st)["collide"] and best[0] > 0:
        return None
    r = best[1]
    halo = True
    if lb is not None:
        halo = False                              # a boxed label has no map halo (ADR 6.7)
        run = (r[0], r[1], r[0] + Wd, r[1] + th, size, 0)
        moved = bool(lb.offset) or math.hypot(best[2][0] + (best[2][2] - best[2][0]) / 2 - ax,
                                              best[2][1] + (best[2][3] - best[2][1]) / 2 - ay) > (best[2][3] - best[2][1]) * 1.5
        from . import lbox as LB
        g = LB.draw_box(it, st, lb, [run], (ax, ay), target_abs=(ax, ay) if moved and lb.pointer else None)
        ink = LB.ink_paint(it, st, lb)
        if ink is not None:
            color = it.color_of(ink)
        r_box = best[2]
    for i, s in enumerate(lines):
        xx = r[0] + (Wd / 2 if align_center else 0)
        put_text(it, st, xx, r[1] + i * lh + size, s, size, color, 1 if align_center else 0, halo=halo)
    if lb is not None:
        rects.append((r_box[0] - 1, r_box[1] - 1, r_box[2] + 1, r_box[3] + 1))
    else:
        rects.append((r[0] - 1, r[1] - 1, r[2] + 1, r[3] + 1))
    return r


def reserve(st, mv, rect):
    _labels(st, mv).append(rect)


def reserve_polyline(it, st, mv, px, half=3.0, every=7.0):
    """With collision avoidance on, a drawn line becomes an obstacle (a chain of small boxes) so that
    labels placed later keep off it."""
    if not _opt(st)["collide"]:
        return
    rects = _labels(st, mv)
    carry = 0.0
    if not it.spend(len(px)) or not math.isfinite(every) or every <= 0:
        return
    for a, b in zip(px, px[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        if not math.isfinite(d):
            return
        t = carry
        while t <= d:
            if not it.spend():
                return
            f = t / d if d else 0
            x, y = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
            if _inside(mv, (x, y)):
                rects.append((x - half, y - half, x + half, y + half))
            next_t = t + every
            if not next_t > t:
                return
            t = next_t
        carry = t - d


# ------------------------------------------------------------------ symbols
def draw_symbol(it, st, idx, x, y, size):
    body = mapsyms.SYMBOLS.get(mapsyms.SYM_BASE + idx)
    if body is None:
        it.missing_symbol(st, x, y, 16, mapsyms.SYM_BASE + idx)
        return
    sub = dict(st)
    sub["m"] = mul(st["m"], (size / 32, 0, 0, size / 32, x, y))
    sub.update(fill=0, stroke=1, width=5, dash=(), markers=(0, 0, 0), tsize=12, talign=0, tcolor=1,
               capjoin=5, alpha=st["alpha"])
    it.exec_ops(body, sub)


# ------------------------------------------------------------------ records -> handlers
def _invalid_map_date(it):
    notice = "An out-of-range map date was ignored."
    if notice not in it.warnings:
        it.warnings.append(notice)


def _explicit_map_date(it, date):
    if date is not None:
        try:
            return M.from_days(date)
        except (OverflowError, ValueError):
            _invalid_map_date(it)
    return None


def h_mopt(it, st, flags, units, fmt, ext=0, date=None, datum=0):
    o = _opt(st)
    o.update(collide=bool(flags & 1), halo=not flags & 2, units=units if units in M.UNIT_KM else 0, fmt=fmt,
             sphere=bool(ext & 1), magnetic=bool(ext & 2), date=_explicit_map_date(it, date), datum=datum)
    if datum and datum not in M._G.DATUMS:
        it.warnings.append(f"Unknown datum code {datum}: treated as WGS84. Upgrade recommended.")
        o["datum"] = datum = 0
    M.use_earth("sphere" if ext & 1 else "ellipsoid", datum)


def _cu(prec):
    """degrees per coordinate step of a draw op"""
    return M.COORD_UNIT_DEG[M.as_prec(prec).coord]


def _map_date(it, st):
    """the date the declination is computed for: MOPT date, else the newest record time, else the receiver's clock"""
    d = _opt(st).get("date")
    if d:
        return d, "map date"
    ts = [r[5] for r in it.geo["WPT"].values() if r[5]] + [p[3] for t in it.geo["GTRACK"].values()
                                                           for sg in t[4] for p in sg if p[3]]
    if ts:
        try:
            return _dt.datetime.fromtimestamp(max(ts), _dt.timezone.utc).date(), "record date"
        except (OverflowError, OSError, ValueError):
            _invalid_map_date(it)
    return _dt.date.today(), "receiver date"


def _decl_at(it, st, la, lo):
    d, _ = _map_date(it, st)
    f = MAG.field(la, lo, d)
    if f["status"] != "ok" and f["status"] not in it.warnings:
        it.warnings.append("Magnetic model: " + f["status"])
    return f["decl"]


def _rec_earth(it, kind, rid):
    """a record sent with its own datum is measured on that datum's ellipsoid"""
    from contextlib import nullcontext
    pr = getattr(it, "geo_prec", {}).get((kind, rid))
    return M.earth_ctx(datum=pr.datum) if pr is not None and pr.datum else nullcontext()


def _clock(t):
    return _dt.datetime.fromtimestamp(t, _dt.timezone.utc).strftime("%H:%MZ")


def h_mwpt(it, st, wid, flags, size):
    mv = _view(it, st)
    if mv is None:
        return
    ws = it.geo["WPT"]
    items = [w for _, w in sorted(ws.items())] if wid == 0 else ([ws[wid]] if wid in ws else [])
    o = _opt(st)
    placed = []
    for w in items:
        _, _i, la, lo, ele, tm, sym, name, cmt = w
        p = _px(mv, la / 1e5, lo / 1e5)
        if not _inside(mv, p, 2):
            continue
        lbx = st.get("lbox")
        if lbx is None or not lbx.nosym:
            draw_symbol(it, st, sym, p[0], p[1], size)
        top = p[1] - (size * 1.15 if sym == 0 else size / 2)
        reserve(st, mv, (p[0] - size / 2, top, p[0] + size / 2, p[1] + (0 if sym == 0 else size / 2)))
        placed.append((w, p))
    for (w, p) in placed:
        _, _i, la, lo, ele, tm, sym, name, cmt = w
        lines = []
        if flags & 1 and name:
            lines.append(name)
        if flags & 2 and ele is not None:
            lines.append(f"{ele / 10:.0f} m" if o["units"] != 1 else f"{ele / 10 * 3.28084:.0f} ft")
        if flags & 4 and cmt:
            lines.append(cmt)
        if flags & 8 and tm is not None:
            lines.append(_clock(tm))
        if flags & 16:
            lines.append(M.fmt_coord(la / 1e5, lo / 1e5, o["fmt"], getattr(it, "geo_prec", {}).get(("WPT", w[1]), M.PREC_STANDARD).coord))
        ay = p[1] - (size * 0.6 if sym == 0 else 0)
        place_label(it, st, mv, p[0] + size / 2 - 5, ay, lines, boxed=True)


def _route_points(it, rt):
    pts = []
    for item in rt[4]:
        if item[0] == "w":
            w = it.geo["WPT"].get(item[1])
            if w:
                pts.append((w[2] / 1e5, w[3] / 1e5))
        else:
            pts.append((item[1] / 1e5, item[2] / 1e5))
    return pts


def _arrow(it, st, p, q, size, paint):
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    ux, uy = math.cos(ang), math.sin(ang)
    tip = q
    a = (tip[0] - ux * size + -uy * size * .45, tip[1] - uy * size + ux * size * .45)
    b = (tip[0] - ux * size - -uy * size * .45, tip[1] - uy * size - ux * size * .45)
    _draw(it, st, [("M", tip), ("L", a), ("L", b), ("Z",)], paint, paint, 0.6)


def _stroke_paint(it, st):
    pt = it.paint(st["stroke"], st["m"], st["alpha"]) if st["stroke"] else None
    return pt or ("solid", (0, 0, 0, 255))


def h_mroute(it, st, rid, flags):
    with _rec_earth(it, "ROUTE", rid):
        return _h_mroute(it, st, rid, flags)


def _h_mroute(it, st, rid, flags):
    mv = _view(it, st)
    rt = it.geo["ROUTE"].get(rid)
    if mv is None or rt is None:
        return
    pts = _route_points(it, rt)
    if len(pts) < 2:
        return
    line = []
    for a, b in zip(pts, pts[1:]):
        if flags & 32:
            n = max(2, min(96, int(M.dist_km(*a, *b) / 60) + 2))
            seg = M.gc_points(*a, *b, n)
        else:
            seg = [a, b]
        line += [_px(mv, *q) for q in seg][(1 if line else 0):]
    it.shape(st, _poly(line), fill=False, open_=True)
    sp = _stroke_paint(it, st)
    px = [_px(mv, *q) for q in pts]
    if flags & 4 and not st.get("marker_row"):
        for a, b in zip(px, px[1:]):
            mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            ux, uy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(ux, uy) or 1
            _arrow(it, st, (mid[0] - ux / L * 6, mid[1] - uy / L * 6), (mid[0] + ux / L * 4, mid[1] + uy / L * 4), 7, sp)
    if flags & 16:
        for i, p in enumerate(px, 1):
            _draw(it, st, ellipse_segs(p[0], p[1], 6.5, 6.5), ("solid", (255, 255, 255, 255)), sp, 1.0)
            put_text(it, st, p[0], p[1] + 3, str(i), 8, INK, 1, halo=False)
    total = 0.0
    for a, b, pa, pb in zip(pts, pts[1:], px, px[1:]):
        d = M.dist_km(*a, *b)
        total += d
        parts = []
        if flags & 1:
            parts.append(_fmt_dist(d, st))
        if flags & 2:
            parts.append(f"{M.bearing(*a, *b):03.0f}{DEG}")
        if parts:
            mid = ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)
            place_label(it, st, mv, mid[0], mid[1], ["  ".join(parts)], size=max(6, min(st["tsize"], 10)),
                        prefer=("N", "S", "NE", "SW", "NW", "SE", "E", "W"), off=4, align_center=True)
    if flags & 8:
        place_label(it, st, mv, px[-1][0], px[-1][1], ["Total " + _fmt_dist(total, st)],
                    size=max(6, min(st["tsize"], 10)), prefer=("SE", "E", "S", "NE", "W"), color=(120, 20, 20, 255))


_RAMP = [(0, (40, 70, 170)), (0.35, (40, 160, 150)), (0.6, (150, 200, 60)), (0.8, (240, 170, 40)), (1, (215, 40, 40))]


def _ramp(t):
    t = max(0.0, min(1.0, t))
    for (t0, c0), (t1, c1) in zip(_RAMP, _RAMP[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            return tuple(int(c0[i] + (c1[i] - c0[i]) * f) for i in range(3)) + (255,)
    return _RAMP[-1][1] + (255,)


def _hms(sec):
    sec = int(sec)
    return f"{sec // 3600}h{sec % 3600 // 60:02d}m" if sec >= 3600 else f"{sec // 60}m{sec % 60:02d}s"


def h_mtrack(it, st, tid, flags):
    with _rec_earth(it, "GTRACK", tid):
        return _h_mtrack(it, st, tid, flags)


def _h_mtrack(it, st, tid, flags):
    mv = _view(it, st)
    tk = it.geo["GTRACK"].get(tid)
    if mv is None or tk is None:
        return
    has_e = tk[3] & 1
    if not it.spend(len(tk[4]) + sum(len(sg) for sg in tk[4])):
        return
    allp = [p for sg in tk[4] for p in sg]
    if not allp:
        return
    lo_e = min((p[2] for p in allp), default=0) if has_e else 0
    hi_e = max((p[2] for p in allp), default=1) if has_e else 1
    total_km = 0.0
    sp = _stroke_paint(it, st)
    for sg in tk[4]:
        if len(sg) < 2:
            continue
        if not it.spend(len(sg)):
            return
        px = [_px(mv, p[0] / 1e5, p[1] / 1e5) for p in sg]
        if flags & 2 and has_e:
            for i in range(1, len(sg)):
                e = (sg[i][2] + sg[i - 1][2]) / 2
                _draw(it, st, _poly([px[i - 1], px[i]]), None, ("solid", _ramp((e - lo_e) / max(1, hi_e - lo_e))),
                      st["width"] / 2)
        else:
            it.shape(st, _poly(px), fill=False, open_=True)
        if flags & 8:
            u = _units_km(st)[0]
            cum, k, nxt = 0.0, 0, u
            for i in range(1, len(sg)):
                d = M.dist_km(sg[i - 1][0] / 1e5, sg[i - 1][1] / 1e5, sg[i][0] / 1e5, sg[i][1] / 1e5)
                while math.isfinite(d) and cum + d >= nxt and d > 0:
                    if not it.spend():
                        return
                    f = (nxt - cum) / d
                    p = (px[i - 1][0] + (px[i][0] - px[i - 1][0]) * f, px[i - 1][1] + (px[i][1] - px[i - 1][1]) * f)
                    dx, dy = px[i][0] - px[i - 1][0], px[i][1] - px[i - 1][1]
                    L = math.hypot(dx, dy) or 1
                    nx, ny = -dy / L * 4.5, dx / L * 4.5
                    _draw(it, st, [("M", (p[0] - nx, p[1] - ny)), ("L", (p[0] + nx, p[1] + ny))], None, sp, 1.0)
                    k += 1
                    place_label(it, st, mv, p[0] + nx * 1.6, p[1] + ny * 1.6, [str(k)], size=7, prefer=("C",), off=0)
                    next_tick = nxt + u
                    if not next_tick > nxt:
                        return
                    nxt = next_tick
                cum += d
        total_km += M.polyline_km([(p[0] / 1e5, p[1] / 1e5) for p in sg])
    if flags & 1:
        a = _px(mv, allp[0][0] / 1e5, allp[0][1] / 1e5)
        b = _px(mv, allp[-1][0] / 1e5, allp[-1][1] / 1e5)
        _draw(it, st, ellipse_segs(a[0], a[1], 4.5, 4.5), ("solid", (40, 170, 70, 255)), ("solid", (255, 255, 255, 255)), 1.2)
        _draw(it, st, rrect_segs(b[0] - 4, b[1] - 4, 8, 8, 0), ("solid", (215, 40, 40, 255)), ("solid", (255, 255, 255, 255)), 1.2)
    if flags & 4:
        asc = sum(M.track_stats(sg)[1] for sg in tk[4] if sg)
        tms = [p[3] for p in allp if p[3] is not None]
        parts = [tk[2] + ":" if tk[2] else "", _fmt_dist(total_km, st)]
        if has_e:
            parts.append(f"+{asc:.0f} m" if _opt(st)["units"] != 1 else f"+{asc * 3.28084:.0f} ft")
        if tms:
            parts.append(_hms(max(tms) - min(tms)))
        b = _px(mv, allp[-1][0] / 1e5, allp[-1][1] / 1e5)
        place_label(it, st, mv, b[0], b[1], ["  ".join(x for x in parts if x)], size=max(6, min(st["tsize"], 10)),
                    prefer=("E", "SE", "NE", "S", "N", "W"), off=9)


def _in_ring(pt, ring):
    x, y = pt
    c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def h_marea(it, st, aid, flags, rows, cols):
    with _rec_earth(it, "AREA", aid):
        return _h_marea(it, st, aid, flags, rows, cols)


def _h_marea(it, st, aid, flags, rows, cols):
    mv = _view(it, st)
    ar = it.geo["AREA"].get(aid)
    if mv is None or ar is None or not ar[4]:
        return
    if not it.spend(len(ar[4]) + sum(len(r) for r in ar[4])):
        return
    rings = [[(la / 1e5, lo / 1e5) for la, lo in r] for r in ar[4] if len(r) >= 3]
    if not rings:
        return
    pxr = [[_px(mv, *q) for q in r] for r in rings]
    segs = [s for pr in pxr for s in _poly(pr, True)]
    it.shape(st, segs, fill=True, evenodd=len(pxr) > 1)
    cen = (sum(p[0] for p in pxr[0]) / len(pxr[0]), sum(p[1] for p in pxr[0]) / len(pxr[0]))
    size = max(6, min(st["tsize"], 11))
    if rows and cols:
        la_hi, la_lo = max(q[0] for q in rings[0]), min(q[0] for q in rings[0])
        lo_lo, lo_hi = min(q[1] for q in rings[0]), max(q[1] for q in rings[0])
        cs = dict(st)
        if not it.add_clip(cs, _poly(pxr[0], True)):
            return
        gl = dict(cs)
        gl.update(fill=0, dash=(), width=max(1, st["width"] // 2))
        samples = 12
        for i in range(1, cols):
            if not it.spend(samples + 1):
                return
            lon = lo_lo + (lo_hi - lo_lo) * i / cols
            it.shape(gl, _poly([_px(mv, la_hi + (la_lo - la_hi) * k / samples, lon) for k in range(samples + 1)]),
                     fill=False, open_=True)
        for j in range(1, rows):
            if not it.spend(samples + 1):
                return
            lat = la_hi + (la_lo - la_hi) * j / rows
            it.shape(gl, _poly([_px(mv, lat, lo_lo + (lo_hi - lo_lo) * k / samples) for k in range(samples + 1)]),
                     fill=False, open_=True)
        ring_xy = [q[::-1] for q in rings[0]]
        exhausted = False
        for j in range(rows):
            if exhausted:
                break
            for i in range(cols):
                if not it.spend(len(ring_xy) + 1):   # charge each containment scan before running it
                    exhausted = True
                    break
                c = (la_hi + (la_lo - la_hi) * (j + .5) / rows, lo_lo + (lo_hi - lo_lo) * (i + .5) / cols)
                if _in_ring(c[::-1], ring_xy):
                    p = _px(mv, *c)
                    put_text(it, cs, p[0], p[1] + size * 0.35, f"{chr(65 + i)}{j + 1}", size, (60, 60, 60, 255), 1)
    lines = []
    if flags & 1 and ar[2]:
        lines.append(ar[2])
    if flags & 2 or flags & 4:
        u, name = _units_km(st)
        area = M.ring_area_km2(rings[0]) - sum(M.ring_area_km2(r) for r in rings[1:])
        if flags & 2:
            lines.append(f"{area / u ** 2:.1f} sq {name}" if area / u ** 2 < 100 else f"{area / u ** 2:,.0f} sq {name}")
        if flags & 4:
            lines.append("P " + _fmt_dist(M.ring_perimeter_km(rings[0]), st))
    if lines:
        top = min(p[1] for p in pxr[0])
        if rows and cols:
            place_label(it, st, mv, cen[0], top, lines, size=size, prefer=("N", "S", "NE", "NW"), off=3,
                        align_center=True, color=(20, 20, 120, 255))
        else:
            place_label(it, st, mv, cen[0], cen[1], lines, size=size, prefer=("C", "N", "S"), off=0,
                        align_center=True, color=(20, 20, 120, 255))


def h_mrings(it, st, la, lo, step10, count, unit, flags, prec=None):
    mv = _view(it, st)
    step = step10 / 10                     # the wire carries the interval in tenths of a unit
    if mv is None or step <= 0:
        return
    la, lo = la * _cu(prec), lo * _cu(prec)
    uk = M.UNIT_KM.get(unit, 1.0)
    name = M.UNIT_NAME.get(unit, "km")
    for k in range(1, min(count, 1000) + 1):              # SPEC 21: as app/core/src/maps.rs
        r_km = k * step * uk
        if r_km > M._G.HALF_CIRCUMFERENCE_KM - 1 or it.over_budget():
            break
        pts = [_px(mv, *M.dest(la, lo, b, r_km)) for b in range(0, 361, 3)]
        it.shape(st, _poly(pts), fill=False, open_=True)
        if flags & 1:
            for az in (45, 135, 315, 225, 90, 0, 270, 180):
                p = _px(mv, *M.dest(la, lo, az, r_km))
                if _inside(mv, p, 14):
                    if place_label(it, st, mv, p[0], p[1], [f"{k * step:g} {name}"], size=max(6, min(st["tsize"], 9)),
                                   prefer=("C",), off=0, color=(70, 70, 70, 255), skip_if_blocked=True) is not None:
                        break


def _outward_order(px, anchor):
    """Compass candidates ordered by how well they continue the line beyond its end point."""
    k = max(0, len(px) - 4)
    dx, dy = anchor[0] - px[k][0], anchor[1] - px[k][1]
    n = math.hypot(dx, dy) or 1.0
    dx, dy = dx / n, dy / n
    return tuple(sorted(("E", "NE", "SE", "N", "S", "W", "NW", "SW"),
                        key=lambda c: -(_POS[c][0] * dx + _POS[c][1] * dy) / (math.hypot(*_POS[c]))))


def _bearing_text(it, st, brg_true, la, lo, magnetic):
    """'046°' (true) or '052°M' (magnetic: true minus the WMM declination at the point, on the map date)"""
    if magnetic:
        return f"{MAG.true_to_magnetic(brg_true, _decl_at(it, st, la, lo)):03.0f}{DEG}M"
    return f"{brg_true:03.0f}{DEG}"


def _half_length_point(px):
    """Point halfway along the drawn polyline by length (a two-point straight line's middle)."""
    segs = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(px, px[1:])]
    half = sum(segs) / 2
    for (a, b), d in zip(zip(px, px[1:]), segs):
        if half <= d and d > 0:
            t = half / d
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        half -= d
    return px[len(px) // 2]


def _line_label(it, st, mv, pts_px, la1, lo1, la2, lo2, flags, label, end_px=None, rhumb=False):
    """Label, distance and bearing are stacked on separate short lines (a single long line used to run
    back toward a crowded start point) and placed beyond the end point, along the line's direction."""
    lines = []
    if label:
        lines.append(label)
    if flags & 4:
        lines.append(_fmt_dist(M.rhumb(la1, lo1, la2, lo2)[0] if rhumb else M.dist_km(la1, lo1, la2, lo2), st))
    if flags & 8:
        brg = M.rhumb(la1, lo1, la2, lo2)[1] if rhumb else M.bearing(la1, lo1, la2, lo2)
        lines.append(_bearing_text(it, st, brg, la1, lo1, bool(flags & 64) or _opt(st)["magnetic"]))
    if not lines:
        return
    if flags & 32:
        anchor = _half_length_point(pts_px)
        pref = ("N", "S", "NE", "SW")
    else:
        anchor = end_px or pts_px[-1]
        pref = _outward_order(pts_px, anchor)
    place_label(it, st, mv, anchor[0], anchor[1], lines, size=max(6, min(st["tsize"], 10)), prefer=pref, off=6)


def h_mline(it, st, la1, lo1, la2, lo2, flags, label, prec=None):
    mv = _view(it, st)
    if mv is None:
        return
    cu = _cu(prec)
    la1, lo1, la2, lo2 = la1 * cu, lo1 * cu, la2 * cu, lo2 * cu
    mode = flags & 3
    n = max(8, min(180, int(M.dist_km(la1, lo1, la2, lo2) / 80)))
    pts = [(la1, lo1), (la2, lo2)] if mode == 0 else M.gc_points(la1, lo1, la2, lo2, n) if mode == 1 \
        else M.rhumb_points(la1, lo1, la2, lo2, n)
    px = [_px(mv, *q) for q in pts]
    it.shape(st, _poly(px), fill=False, open_=True)
    sp = _stroke_paint(it, st)
    if flags & 16 and len(px) > 1 and not st.get("marker_row"):
        _arrow(it, st, px[-2], px[-1], 8, sp)
    _draw(it, st, ellipse_segs(px[-1][0], px[-1][1], 3, 3), sp, ("solid", (255, 255, 255, 255)), 0.8)
    _line_label(it, st, mv, px, la1, lo1, la2, lo2, flags, label, rhumb=mode == 2)
    reserve_polyline(it, st, mv, px)


def _rhumb_dest(lat, lon, brg, d_km):
    """Point reached after d_km along the rhumb line of constant bearing brg (inverse of Earth.rhumb)."""
    e = M.current_earth()
    a = math.radians(brg)
    s = d_km * 1000.0
    la1 = max(-89.9999, min(89.9999, lat))
    if abs(math.cos(a)) < 1e-12:
        p = math.radians(la1)
        par = e.a * math.cos(p) / math.sqrt(1 - e.e2 * math.sin(p) ** 2)
        return la1, lon + math.degrees(s * math.sin(a) / max(par, 1e-9))
    target = e._merid(la1) + s * math.cos(a)
    lo_b, hi_b = -89.9999, 89.9999
    for _ in range(60):
        mid = (lo_b + hi_b) / 2
        if e._merid(mid) < target:
            lo_b = mid
        else:
            hi_b = mid
    la2 = (lo_b + hi_b) / 2
    dpsi = e._psi(math.radians(la2)) - e._psi(math.radians(la1))
    return la2, lon + math.degrees(dpsi * math.tan(a))


def h_mray(it, st, la, lo, brg10, length, unit, flags, label, prec=None):
    mv = _view(it, st)
    if mv is None:
        return
    la, lo, brg = la * _cu(prec), lo * _cu(prec), brg10 / 10
    mag = bool(flags & 64) or (_opt(st)["magnetic"] and False)
    shown = brg                                     # what the label prints: the bearing as the sender gave it
    if flags & 64:                                  # sender gave a MAGNETIC bearing: draw along the true one
        brg = MAG.magnetic_to_true(brg, _decl_at(it, st, la, lo))
    L = length * M.UNIT_KM.get(unit, 1.0) if length else M._G.HALF_CIRCUMFERENCE_KM - 5
    n = max(16, min(240, int(L / 60)))
    if flags & 1:                                   # b0: great circle
        pts = [M.dest(la, lo, brg, L * i / n) for i in range(n + 1)]
    else:                                           # default: rhumb line (constant bearing)
        # A wrapped endpoint loses the bearing. Keep rectangular projections
        # continuous up to the dateline so no segment cuts back across the map.
        pts = []
        for i in range(n + 1):
            lat, lon = _rhumb_dest(la, lo, brg, L * i / n)
            if mv[8] == 2:
                lon = M._G._wrap(lon)
            elif abs(lon) > 180:
                pts.append((lat, math.copysign(180, lon)))
                break
            pts.append((lat, lon))
    px = [_px(mv, *q) for q in pts]
    it.shape(st, _poly(px), fill=False, open_=True)
    sp = _stroke_paint(it, st)
    last = max((i for i, p in enumerate(px) if _inside(mv, p, 10)), default=0)
    if flags & 16 and last > 0 and not st.get("marker_row"):
        _arrow(it, st, px[last - 1], px[last], 8, sp)
    txt = [label] if label else []
    if flags & 4:
        txt.append(f"{shown:03.0f}{DEG}M" if flags & 64 else _bearing_text(it, st, brg, la, lo, _opt(st)["magnetic"]))
    if txt and last > 0:
        place_label(it, st, mv, px[last][0], px[last][1], txt, size=max(6, min(st["tsize"], 10)),
                    prefer=_outward_order(px[:last + 1], px[last]), off=6)
    reserve_polyline(it, st, mv, px[:last + 1])


def _bounds(mv):
    x, y, w, h, la0, lo0, la1, lo1, proj = mv
    if proj != 2:
        return min(la0, la1), max(la0, la1), min(lo0, lo1), max(lo0, lo1)
    r = la1
    if r >= 90:
        return -90.0, 90.0, -180.0, 180.0
    lat_lo, lat_hi = max(-90.0, la0 - r), min(90.0, la0 + r)
    if lat_hi >= 90 or lat_lo <= -90:
        return lat_lo, lat_hi, -180.0, 180.0
    dl = min(180.0, r / max(0.05, math.cos(math.radians(max(abs(lat_lo), abs(lat_hi))))))
    return lat_lo, lat_hi, lo0 - dl, lo0 + dl


def _frange(a, b, step):
    if not all(map(math.isfinite, (a, b, step))) or step <= 0:
        return
    low, high = a / step - 1e-9, (b + 1e-9) / step
    if not all(map(math.isfinite, (low, high))):
        return
    # Integer indices progress even if a floating-point increment would not.
    # Stop rather than emit duplicate rounded coordinates.
    prev = -math.inf
    for index in range(math.ceil(low), math.floor(high) + 1):
        value = index * step
        if value <= prev or value > b + 1e-9:
            return
        yield value
        prev = value


def h_mgrid(it, st, kind, step, flags):
    mv = _view(it, st)
    if mv is None:
        return
    la_lo, la_hi, lo_lo, lo_hi = _bounds(mv)
    labels_only = bool(flags & 4)           # b2: labels only (draw this pass last so the labels yield to everything else)
    gs = dict(st)
    gs.update(fill=0, stroke=4 if kind == 1 else 3, width=1, dash=(4, 3) if flags & 2 else (), markers=(0, 0, 0))
    if kind == 1:
        dlon, dlat = {1: (20.0, 10.0), 2: (2.0, 1.0), 3: (2 / 24, 1 / 24)}.get(step, (20.0, 10.0))
    else:
        dlon = dlat = max(0.001, step / 100)
    lat_lines, lon_lines = (la_hi - la_lo) / dlat, (lo_hi - lo_lo) / dlon
    if (not all(map(math.isfinite, (lat_lines, lon_lines))) or
            max(lat_lines, lon_lines) > 2000 or lat_lines * lon_lines > 6000):
        it.warnings.append("MGRID too dense for this view; skipped")
        return
    nlat = max(8, int((la_hi - la_lo) / 3))
    nlon = max(8, int((lo_hi - lo_lo) / 3))
    if not labels_only:
        for lon in _frange(lo_lo, lo_hi, dlon):
            if not it.spend(nlat + 1):
                return
            pts = [_px(mv, la_lo + (la_hi - la_lo) * k / nlat, lon) for k in range(nlat + 1)]
            it.shape(gs, _poly(pts), fill=False, open_=True)
        for lat in _frange(la_lo, la_hi, dlat):
            if not it.spend(nlon + 1):
                return
            if abs(lat) >= 90:
                continue
            pts = [_px(mv, lat, lo_lo + (lo_hi - lo_lo) * k / nlon) for k in range(nlon + 1)]
            it.shape(gs, _poly(pts), fill=False, open_=True)
    if not flags & 1 and not labels_only:
        return
    size = max(6, min(st["tsize"], 9))
    color = (90, 90, 90, 255)
    if kind == 1:
        for lon in _frange(lo_lo - dlon, lo_hi, dlon):
            if not it.spend():
                return
            for lat in _frange(la_lo - dlat, la_hi, dlat):
                if not it.spend():
                    return
                cl, co = lat + dlat / 2, lon + dlon / 2
                if not (-90 < cl < 90 and -180 < co < 180):
                    continue
                p = _px(mv, cl, co)
                if not _inside(mv, p, 4):
                    continue
                s = M.to_maidenhead(cl, co, {1: 2, 2: 4, 3: 6}.get(step, 2))
                sw = text_width(s, size)
                p1, p2 = _px(mv, cl, co - dlon / 2), _px(mv, cl, co + dlon / 2)
                if abs(p2[0] - p1[0]) < sw + 3 and math.hypot(p2[0] - p1[0], p2[1] - p1[1]) < sw + 3:
                    continue
                if _opt(st)["collide"]:
                    # grid-square names never fight with anything already drawn: skip the ones that would
                    if place_label(it, st, mv, p[0], p[1], [s], size=size, prefer=("C",), off=0, color=color,
                                   align_center=True, skip_if_blocked=True) is None:
                        continue
                else:
                    put_text(it, st, p[0], p[1] + size * 0.35, s, size, color, 1)
    elif mv[8] != 2:
        dec = max(0, math.ceil(-math.log10(dlat) - 1e-9))
        fx, fy, fw, fh = mv[:4]
        for lat in _frange(la_lo, la_hi, dlat):
            if not it.spend():
                return
            p = _px(mv, lat, lo_lo)
            if fy + 8 < p[1] < fy + fh - 4:
                put_text(it, st, fx + 3, p[1] - 2, f"{abs(lat):.{dec}f}{DEG}{'N' if lat >= 0 else 'S'}", size, color)
        for lon in _frange(lo_lo, lo_hi, dlon):
            if not it.spend():
                return
            p = _px(mv, la_hi, lon)
            if fx + 14 < p[0] < fx + fw - 20:
                put_text(it, st, p[0] + 2, fy + size + 2, f"{abs(lon):.{dec}f}{DEG}{'E' if lon >= 0 else 'W'}", size, color)


def _corner_xy(mv, corner, w, h, margin=18):
    fx, fy, fw, fh = mv[:4]
    if mv[8] == 2:                       # keep boxes inside the circle's bounding square corners
        pass
    x = fx + margin if corner in (0, 2) else fx + fw - margin - w
    y = fy + fh - margin - h if corner in (0, 1) else fy + margin
    return x, y


def _nice(v):
    e = math.floor(math.log10(v))
    for m in (5, 2, 1):
        if m * 10 ** e <= v:
            return m * 10 ** e
    return 10 ** e


def h_mscale(it, st, corner, flags):
    mv = _view(it, st)
    if mv is None:
        return
    uk, name = _units_km(st)
    kpu = M.km_per_unit(mv)
    target = mv[2] * 0.22 * kpu / uk
    nice = _nice(max(target, 1e-6))
    bar = nice * uk / kpu
    size = 8
    bw, bh = bar + 24, 26
    x, y = _corner_xy(mv, corner, bw, bh)
    _draw(it, st, rrect_segs(x, y, bw, bh, 3), ("solid", (255, 255, 255, 210)), ("solid", (120, 120, 120, 255)), 0.5)
    x0, y0 = x + 8, y + 15
    _draw(it, st, rrect_segs(x0, y0, bar / 2, 4, 0), ("solid", (0, 0, 0, 255)), ("solid", (0, 0, 0, 255)), 0.6)
    _draw(it, st, rrect_segs(x0 + bar / 2, y0, bar / 2, 4, 0), ("solid", (255, 255, 255, 255)), ("solid", (0, 0, 0, 255)), 0.6)
    fmt = lambda v: f"{v:g}"
    put_text(it, st, x0, y0 - 3, "0", size, INK, 1, halo=False)
    mid, end = fmt(nice / 2), f"{fmt(nice)} {name}"
    if bar / 2 >= (text_width(mid, size) + text_width(end, size)) / 2 + 4:      # skip the middle tick label if crowded
        put_text(it, st, x0 + bar / 2, y0 - 3, mid, size, INK, 1, halo=False)
    put_text(it, st, x0 + bar, y0 - 3, end, size, INK, 1, halo=False)
    o = _opt(st)
    cap = "sphere R 6371.0088 km" if o["sphere"] else (M._G.DATUMS[o["datum"]][0] + " ellipsoid" if o["datum"] else "")
    if cap:
        put_text(it, st, x0, y + bh + 8, cap, 7, GRAYLINE, 0)
        bh += 10
    reserve(st, mv, (x, y, x + bw, y + bh))


def h_mnorth(it, st, corner, size):
    mv = _view(it, st)
    if mv is None:
        return
    s = max(16, size)
    x, y = _corner_xy(mv, corner, s, s + 12)
    cx, cy = x + s / 2, y + 12 + s / 2
    th = M.north_angle(mv, cx, cy)           # 0 on projections 0 and 1; follows the meridians on projection 2
    ct, sn = math.cos(th), math.sin(th)

    def rot(px, py):
        dx, dy = px - cx, py - cy
        return (cx + dx * ct - dy * sn, cy + dx * sn + dy * ct)
    _draw(it, st, rrect_segs(x - 4, y - 2, s + 8, s + 16, 4), ("solid", (255, 255, 255, 210)), None, 0)
    tip, l, r, mid = rot(cx, cy - s / 2), rot(cx - s / 4, cy + s / 2), rot(cx + s / 4, cy + s / 2), rot(cx, cy + s / 4)
    _draw(it, st, [("M", tip), ("L", l), ("L", mid), ("Z",)], ("solid", (0, 0, 0, 255)), ("solid", (0, 0, 0, 255)), 0.8)
    _draw(it, st, [("M", tip), ("L", r), ("L", mid), ("Z",)], ("solid", (255, 255, 255, 255)), ("solid", (0, 0, 0, 255)), 0.8)
    lx, ly = rot(cx, cy - s / 2 - 6)
    put_text(it, st, lx, ly + 3, "N", 9, INK, 1, halo=False)
    reserve(st, mv, (x - 4, y - 2, x + s + 4, y + s + 14))


def h_mlegend(it, st, corner, entries):
    mv = _view(it, st)
    if mv is None or not entries:
        return
    size = 9
    rowh = 15
    tw = max(text_width(t, size) for _k, _a, t in entries)
    bw, bh = tw + 38, len(entries) * rowh + 8
    x, y = _corner_xy(mv, corner, bw, bh)
    _draw(it, st, rrect_segs(x, y, bw, bh, 4), ("solid", (255, 255, 255, 225)), ("solid", (120, 120, 120, 255)), 0.6)
    for i, (kind, arg, text) in enumerate(entries):
        cy = y + 4 + i * rowh + rowh / 2
        sx = x + 6
        if kind in (0, 4):
            pt = it.paint(arg, st["m"], 255) or ("solid", (0, 0, 0, 255))
            _draw(it, st, [("M", (sx, cy)), ("L", (sx + 20, cy))], None, pt, 1.6, dash=(4, 3) if kind == 4 else ())
        elif kind == 1:
            pt = it.paint(arg, st["m"], 255) or ("solid", (200, 200, 200, 255))
            _draw(it, st, rrect_segs(sx, cy - 5, 20, 10, 0), pt, ("solid", (0, 0, 0, 255)), 0.6)
        elif kind == 2:
            pt = it.paint(arg, st["m"], 255) or ("solid", (0, 0, 0, 255))
            _draw(it, st, ellipse_segs(sx + 10, cy, 4, 4), pt, ("solid", (255, 255, 255, 255)), 0.8)
        else:
            draw_symbol(it, st, arg, sx + 10, cy + (6 if arg == 0 else 0), 13)
        put_text(it, st, sx + 26, cy + size * 0.35, text, size, INK, 0, halo=False)
    reserve(st, mv, (x, y, x + bw, y + bh))


def h_mcoord(it, st, la, lo, fmt, flags, label, prec=None):
    mv = _view(it, st)
    if mv is None:
        return
    la, lo = la * _cu(prec), lo * _cu(prec)
    p = _px(mv, la, lo)
    if not _inside(mv, p, 2):
        return
    if flags & 1:
        sp = _stroke_paint(it, st)
        _draw(it, st, [("M", (p[0] - 5, p[1])), ("L", (p[0] + 5, p[1])), ("M", (p[0], p[1] - 5)), ("L", (p[0], p[1] + 5))],
              None, sp, 1.0)
    f = _opt(st)["fmt"] if fmt == 255 else fmt
    lines = ([label] if label else []) + [M.fmt_coord(la, lo, f, M.as_prec(prec).coord)]
    place_label(it, st, mv, p[0], p[1], lines, size=max(6, min(st["tsize"], 10)))


def h_mtext(it, st, la, lo, flags, text, prec=None):
    mv = _view(it, st)
    if mv is None:
        return
    p = _px(mv, la * _cu(prec), lo * _cu(prec))
    if not _inside(mv, p, 2):
        return
    if flags & 1:
        _draw(it, st, ellipse_segs(p[0], p[1], 2.2, 2.2), _stroke_paint(it, st), None, 0)
    place_label(it, st, mv, p[0], p[1], [text], size=max(6, min(st["tsize"], 12)), boxed=True)


def _star(cx, cy, r):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return [("M", pts[0])] + [("L", q) for q in pts[1:]] + [("Z",)]


def _view_centre(mv):
    x, y, w, h, la0, lo0, la1, lo1, proj = mv
    return (la0, lo0) if proj == 2 else ((la0 + la1) / 2, (lo0 + lo1) / 2)


def h_mdecl(it, st, corner, size, flags, date=None):
    """Declination diagram: true north (star), grid north (only when it differs, i.e. UTM/MGRS maps) and
    magnetic north, with the angles in words. The receiver evaluates WMM2025 for the map centre and date."""
    mv = _view(it, st)
    if mv is None:
        return
    if not flags & 1:                      # spec: MDECL b0 = diagram
        return
    la, lo = _view_centre(mv)
    d = _explicit_map_date(it, date)
    if d is not None:
        src = "map date"
    else:
        d, src = _map_date(it, st)
    f = MAG.field(la, lo, d)
    if f["status"] != "ok" and ("Magnetic model: " + f["status"]) not in it.warnings:
        it.warnings.append("Magnetic model: " + f["status"])
    D = f["decl"]
    o = _opt(st)
    conv = MAG.utm_convergence(la, lo) if o["fmt"] in (3, 4) else 0.0
    s = max(40, size)
    lines = [f"Declination {MAG.fmt_decl(D)}", f"{MAG.WMM_MODEL}  {d.isoformat()}"]
    if abs(f["annual"]) >= 0.005 and flags & 4:
        lines.append(f"change {abs(f['annual']):.2f}\u00b0/yr {'E' if f['annual'] >= 0 else 'W'}")
    if o["fmt"] in (3, 4):
        lines.append(f"grid conv. {conv:+.2f}\u00b0")
    else:
        lines.append("grid N = true N")
    tsz = 8
    tw = max(text_width(t, tsz) for t in lines)
    bw = max(s * 1.6, tw) + 16
    bh = s + 22 + len(lines) * (tsz + 3) + 6
    x, y = _corner_xy(mv, corner, bw, bh)
    _draw(it, st, rrect_segs(x, y, bw, bh, 4), ("solid", (255, 255, 255, 225)), ("solid", (120, 120, 120, 255)), 0.5)
    ox, oy = x + bw / 2, y + 16 + s
    L = s

    def ray(deg_cw, length, col, width=1.2, dash=False):
        a = math.radians(deg_cw)
        return (ox + length * math.sin(a), oy - length * math.cos(a))
    black, blue, red = ("solid", (0, 0, 0, 255)), ("solid", (20, 80, 200, 255)), ("solid", (200, 40, 40, 255))
    # true north: line with a star
    tn = ray(0, L, black)
    _draw(it, st, [("M", (ox, oy)), ("L", tn)], None, black, 1.2)
    _draw(it, st, _star(tn[0], tn[1] - 4, 5), black, black, 0.5)
    put_text(it, st, tn[0] + 8, tn[1] + 1, "TN", 7, INK, 0, halo=False)
    if o["fmt"] in (3, 4):
        gn = ray(conv, L * 0.7, blue)
        _draw(it, st, [("M", (ox, oy)), ("L", gn)], None, blue, 1.0, dash=(3, 2))
        put_text(it, st, gn[0] + (4 if conv >= 0 else -14), gn[1] + 3, "GN", 7, (20, 80, 200, 255), 0, halo=False)
    # magnetic north: harpoon (half arrow head)
    mn = ray(D, L * 0.95, red)
    _draw(it, st, [("M", (ox, oy)), ("L", mn)], None, red, 1.4)
    a = math.radians(D)
    hx, hy = mn[0] - 7 * math.sin(a) + 3 * math.cos(a), mn[1] + 7 * math.cos(a) + 3 * math.sin(a)
    _draw(it, st, [("M", mn), ("L", (hx, hy)), ("L", (mn[0] - 7 * math.sin(a), mn[1] + 7 * math.cos(a))), ("Z",)], red, red, 0.5)
    put_text(it, st, mn[0] + (4 if D >= 0 else -15), mn[1] - 2, "MN", 7, (200, 40, 40, 255), 0, halo=False)
    # arc between TN and MN
    r = L * 0.45
    n = max(4, int(abs(D) / 2) + 2)
    arc = [("M", ray(0, r, black))] + [("L", ray(D * i / n, r, black)) for i in range(1, n + 1)]
    _draw(it, st, arc, None, red, 0.8)
    ty = oy + 12
    for i, t in enumerate(lines):
        put_text(it, st, x + bw / 2, ty + i * (tsz + 3) + tsz - 2, t, tsz, INK if i == 0 else GRAYLINE, 1, halo=False)
    reserve(st, mv, (x, y, x + bw, y + bh))


def _bounds_of(mv):
    return _bounds(mv)


def _nice_step(span):
    raw = span / 5
    e = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 5, 10):
        if raw <= m * e:
            return m * e
    return 10 * e


def _contour_paint(level, idx):
    return ("solid", (150, 95, 45, 255) if idx else (196, 150, 100, 255))


def h_mlayer(it, st, layer, flags, param, area=None):
    """Draw a receiver-side layer by id. No geometry is carried in the stream. If this receiver cannot draw
    it, follow the mismatch policy: grid instead + notice."""
    mv = _view(it, st)
    if mv is None:
        return
    if layer == 10:
        from . import regions
        if not regions.draw(it, st, int(param)):
            msg = regions.notice(int(param))
            if msg not in it.warnings:
                it.warnings.append(msg)
        return
    name, prov, _src = LAY.INFO.get(layer, (f"#{layer}", None, ""))
    bounds = _bounds(mv)
    if area:
        bounds = (min(area[0], area[2]) / 1e5, max(area[0], area[2]) / 1e5, min(area[1], area[3]) / 1e5, max(area[1], area[3]) / 1e5)
    ok, why = LAY.available(layer, bounds, mv[8])
    if not ok:
        msg = (f"Map layer '{name}' is not available on this receiver ({why}): drawing a grid instead. "
               f"Install the layer pack. Upgrade recommended.")
        if msg not in it.warnings:
            it.warnings.append(msg)
        span = min(bounds[1] - bounds[0], bounds[3] - bounds[2])
        step = _nice_step(span) if mv[8] != 2 else 30
        h_mgrid(it, st, 0, max(1, round(step * 100)), 1)
        return
    if prov in ("land", "coast"):
        from .render import land_ops
        land = dict(st)
        land["fill"] = -1
        stroke = ("solid", (150, 160, 140, 255))
        fill = ("solid", (221, 234, 200, 255)) if prov == "land" else None
        for op in land_ops():
            it.geopath(land, *op[1:], paint=(fill, stroke) if fill else (None, ("solid", (70, 110, 150, 255))))
        return
    # contours
    interval = max(1.0, param / 10.0) if param else 20.0
    tile = LAY.find_dem(bounds)
    lines = LAY.contour_lines(bounds, interval, tile)
    index_every = 5
    labels = []
    for level, polys in lines:
        idx = round(level / interval) % index_every == 0
        w = 1.1 if idx else 0.55
        for poly in polys:
            px = []
            for la, lo in poly:
                q = _px(mv, la, lo)
                if not px or abs(q[0] - px[-1][0]) + abs(q[1] - px[-1][1]) >= 0.8:
                    px.append(q)
            if len(px) < 2:
                continue
            _draw(it, st, _poly(px), None, _contour_paint(level, idx), w)
            if idx and flags & 2 and len(px) > 24:
                labels.append((len(px), level, px))
    if flags & 2:
        for n, level, px in sorted(labels, key=lambda t: -t[0])[:14]:
            k = len(px) // 2
            if _inside(mv, px[k], 12):
                place_label(it, st, mv, px[k][0], px[k][1], [f"{level:.0f}"], size=7, prefer=("C",), off=0,
                            color=(120, 70, 20, 255), skip_if_blocked=True)
    it.layer_info = getattr(it, "layer_info", [])
    it.layer_info.append(f"contours {interval:g} m from {tile.source}")


HANDLERS = {"MOPT": h_mopt, "MWPT": h_mwpt, "MROUTE": h_mroute, "MTRACK": h_mtrack, "MAREA": h_marea,
            "MRINGS": h_mrings, "MLINE": h_mline, "MRAY": h_mray, "MGRID": h_mgrid, "MSCALE": h_mscale,
            "MNORTH": h_mnorth, "MLEGEND": h_mlegend, "MCOORD": h_mcoord, "MTEXT": h_mtext,
            "MDECL": h_mdecl, "MLAYER": h_mlayer}


def exec_op(it, st, name, args):
    if st["hidden"]:
        return
    if name in ("MSCALE", "MNORTH", "MLEGEND", "MDECL") and "map_outer" in st:
        # map furniture is not clipped to the (possibly circular) map window, only to what surrounded it
        s2 = dict(st)
        s2["clips"] = st["map_outer"]
        HANDLERS[name](it, s2, *args)
        if "maplabels" in s2:
            st["maplabels"] = s2["maplabels"]
        return
    HANDLERS[name](it, st, *args)
