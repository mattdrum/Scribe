#!/usr/bin/env python3
"""Style sheet for ADR v02-12 (0.2 line styles): every line kind once, in its picker group, at 2x zoom
on a gentle curve and a straight run; colour vs mono; the three size controls (width, pattern size, spacing); every end marker.
Prototype drawings (spec/line-styles). Everything is generated as float vector geometry (line-index/art_*.py,
fcanvas.py) and rendered with cairo: the PDF holds real vector paths, gradients and text outlines; the PNGs are
rendered from the same geometry at 4x the 1240 x 1754 sheet units (4960 x 7016 px).

  python3 spec/line-styles/style-sheet/build_style_sheet.py

Writes style-sheet-pageN.png and style-sheet.pdf into this directory.
"""
import sys, io, os
from pathlib import Path
HERE = Path(__file__).resolve().parent
LS = HERE.parent
sys.path.insert(0, str(LS.parents[1] / "scribe")); sys.path.insert(0, str(LS)); sys.path.insert(0, str(LS / "line-index")); sys.path.insert(0, str(HERE))
import cairo
from PIL import Image, ImageChops
from fcanvas import FCanvas, render_png, render_pdf
from art_core import Spine, mono_resolver
import art_all, art_w, art_c
from art_a import S, line_at
import lineproto
from lineproto import ROUND
import catalogue_v02 as cat
import markers_proto as mp

DRAW = cat.load_draw()
PW, PHT = 1240, 1754           # A4 at ~150 dpi in sheet units
M = 50
INK = "#1b1f2a"
Z = 2.0                        # zoom of the kind samples
PNG_SCALE = float(os.environ.get("SHEET_SCALE", "4.0"))
OUT = Path(os.environ.get("SHEET_OUT", str(HERE)))
MONO_LINE = "#1f3a93"
GRID = "#c8cdd6"

def text(c, x, y, s, size=14, col="#222", w=.55, align=0):
    c.style(dash=(), capjoin=1, align=align); c.text(x, y, s, size=size, tcolor=col, width=w)

# ---------------------------------------------------------------------------------------------- samples
SL = 256.0
def curve_sp(): return Spine([((6, 0), (SL * .3, -30), (SL * .7, 30), (SL, 0))])
def straight_sp(): return Spine.line((6, 0), (SL, 0))

def tangent_back(p, at_end):
    if at_end:
        x, y, tx, ty = p.at(p.L - 1e-6); return (-tx, -ty), (x, y)
    x, y, tx, ty = p.at(1e-6); return (tx, ty), (x, y)

def trim(pts, p, dstart, dend):
    out = []; cum = p.cum
    if dstart > 0:
        x, y, *_ = p.at(dstart); out.append((x, y))
    for q, s in zip(pts, cum):
        if s >= dstart and s <= p.L - dend: out.append(q)
    if dend > 0:
        x, y, *_ = p.at(p.L - dend); out.append((x, y))
    return out if len(out) >= 2 else pts

def draw_drafting(b, i, p):
    P = p.pts
    b.style(dash=(), capjoin=ROUND)
    if i == 62:
        b.polyline(P, fill=None, stroke=INK, width=.9)
        d, tip = tangent_back(p, True); mp.draw(b, 1, tip, d, 9)
        d, tip = tangent_back(p, False); mp.draw(b, 1, tip, d, 9)
    elif i == 63:
        q = trim(P, p, 7, 0); b.polyline(q, fill=None, stroke=INK, width=.9)
        b.style(dash=(), capjoin=0)
        b.line(P[0][0], P[0][1] - 9, P[0][0], P[0][1] + 9, fill=None, stroke="#9aa3b2", width=.7)
        b.line(P[-1][0], P[-1][1] - 9, P[-1][0], P[-1][1] + 9, fill=None, stroke="#9aa3b2", width=.7)
    elif i == 64:
        b.polyline(P, fill=None, stroke=INK, width=.9)
        d, tip = tangent_back(p, True); mp.draw(b, 1, tip, d, 9)
    elif i == 61:
        from kinds import fit
        b.style(dash=(), capjoin=0); b.polyline(P, fill=None, stroke=INK, width=2.6, dash=tuple(fit(p, (18, 3, 3, 3, 3, 3))))
        for end in (True, False):
            d, tip = tangent_back(p, end)
            b.style(dash=(), capjoin=ROUND)
            b.line(tip[0], tip[1], tip[0] + d[0] * 12, tip[1] + d[1] * 12, fill=None, stroke=INK, width=1.2)
            px, py = -d[1], d[0]
            t2 = (tip[0] + d[0] * 12, tip[1] + d[1] * 12)
            mp.draw(b, 1, (t2[0] + px * 9, t2[1] + py * 9), (-px, -py), 8)

def draw_one(c, i, sp):
    c.style(dash=(), capjoin=1, alpha=1.0, fill=None, stroke=INK, width=1.0)
    try:
        if i in (61, 62, 63, 64): draw_drafting(c, i, sp)
        elif not art_all.draw_kind(cat, i, c, sp, 0): DRAW(i)(c, sp, 0)
    except Exception as e:
        import traceback; traceback.print_exc()
        text(c, 10, 0, f"draw error {i}: {e}", 9, "red")

_meas = {}
def extent(i, which):
    """vertical extent (top, bottom) of kind i's sample relative to its centreline, in sample units (measured by rendering)"""
    key = (i, which)
    if key in _meas: return _meas[key]
    cv = FCanvas(int(SL + 60), 260, bg="#ffffff")
    with cv.group(translate=(0, 130)): draw_one(cv, i, curve_sp() if which == "c" else straight_sp())
    sf = cairo.ImageSurface(cairo.FORMAT_ARGB32, cv.w, cv.h); ctx = cairo.Context(sf); cv.render(ctx); sf.flush()
    im = Image.frombuffer("RGBA", (cv.w, cv.h), bytes(sf.get_data()), "raw", "BGRA", 0, 1).convert("RGB")
    bb = ImageChops.difference(im, Image.new("RGB", im.size, (255, 255, 255))).getbbox()
    top, bot = (bb[1] - 130 - 2, bb[3] - 130 + 2) if bb else (-6, 6)
    _meas[key] = (min(top, -4), max(bot, 4)); return _meas[key]

def sample(c, i, which, x, y, zoom=Z, mono=None):
    """draw the kind so its sample band starts at y; returns the band height (sheet units)"""
    top, bot = extent(i, which)
    sp = curve_sp() if which == "c" else straight_sp()
    with c.group(translate=(x, y - top * zoom), scale=zoom):
        if mono:
            with c.mono(mono): draw_one(c, i, sp)
        else: draw_one(c, i, sp)
    return (bot - top) * zoom

# ---------------------------------------------------------------------------------------------- pages
class Pages:
    def __init__(self): self.pages = []; self.c = None; self.y = 0; self.n = 0
    def new(self, title=None, sub=None):
        self.c = FCanvas(PW, PHT, bg="#ffffff"); self.n += 1; self.pages.append(self.c)
        text(self.c, M, 34, "SCRIBE 0.2 line styles: style sheet (ADR v02-12)", 12, "#777")
        self.y = 56
        if title:
            text(self.c, M, self.y + 26, title, 28, "#111", .9); self.y += 40
            if sub:
                import textwrap
                for ln in textwrap.wrap(sub, 112):
                    text(self.c, M, self.y + 8, ln, 13, "#444"); self.y += 18
                self.y += 4
        self.y += 10
    def room(self, h): return self.y + h <= PHT - 48

def pstr(i):
    out = []
    for p in cat.C[i]["params"]:
        if p[0] == "BT": continue
        v = p[3]; v = int(v) if float(v) == int(v) else v
        out.append(f"{p[0]} {v}")
    return ", ".join(out)

def cell_height(i): return 34 + (extent(i, "c")[1] - extent(i, "c")[0]) * Z + 8 + (extent(i, "s")[1] - extent(i, "s")[0]) * Z + 10

def kind_cell(pg, i, x, y, w, h):
    c = pg.c
    c.style(dash=(), capjoin=0); c.rect(x, y, w, h, fill=None, stroke=GRID, width=.8)
    nm = f"{i}  {cat.C[i]['name']}"
    text(c, x + 10, y + 19, nm, 15 if len(nm) <= 28 else 12.5, "#111", .7)
    also = ", ".join(cat.C[i]["also"])
    info = pstr(i) + (f"   |   also in: {also}" if also else "")
    text(c, x + 10, y + 32, info, 9.5 if len(info) < 80 else 8.5, "#777")
    text(c, x + w - 8, y + 19, cat.tier(i), 9.5, "#2a6fb0" if cat.tier(i) == "recipe" else "#8a6d1d", align=2)
    yy = y + 38
    yy += sample(c, i, "c", x + 12, yy) + 8
    sample(c, i, "s", x + 12, yy)

def build():
    pg = Pages(); CW = (PW - 2 * M - 24) / 2
    pg.new("SCRIBE 0.2 line styles: style sheet",
           "Every kind once, in its picker group, at default parameters, shown 2x on a gentle curve and a straight run. Colour mode. Ids 0-125 and 128-197 (196 kinds). Each cell is tagged built-in or recipe.")
    groups = cat.GROUPS
    for g in groups:
        ids = [i for i in sorted(cat.C) if cat.C[i]["group"] == g]
        if not ids: continue
        hdr = f"{g}  ({len(ids)} kinds)" + ("   (default-open group)" if g == "General" else "")
        started = False; ys = [0, 0]
        for i in ids:
            h = cell_height(i)
            if not started or not (pg.room(h + 0) and (min(ys) + h <= PHT - 48)):
                if not started:
                    if not pg.room(44 + 10 + h): pg.new()
                    text(pg.c, M, pg.y + 24, hdr, 20, "#111", .8); pg.y += 36; ys = [pg.y, pg.y]; started = True
                else:
                    cands = [q for q in (0, 1) if ys[q] + h <= PHT - 48]
                    if not cands:
                        pg.new(); ys = [pg.y, pg.y]
            col = min((q for q in (0, 1) if ys[q] + h <= PHT - 48), key=lambda q: ys[q], default=0)
            kind_cell(pg, i, M + col * (CW + 24), ys[col], CW, h); ys[col] += h + 8
        pg.y = max(ys) + 8
    colour_page(pg); controls_page(pg); marker_pages(pg)
    return pg

def section(pg, title, sub, min_room=520):
    """start a section on the current page when it has room, else on a new page"""
    if PHT - 48 - pg.y < min_room: pg.new(title, sub); return
    import textwrap
    pg.y += 14; text(pg.c, M, pg.y + 24, title, 22, "#111", .85); pg.y += 36
    for ln in textwrap.wrap(sub, 112): text(pg.c, M, pg.y + 8, ln, 13, "#444"); pg.y += 18
    pg.y += 12

def colour_page(pg):
    section(pg, "Colour mode: colour vs mono",
           "Colour: the kind's natural palette. Mono: the same recipe with every colour and gradient stop resolved to the line colour at the same lightness (shade below, tint above).")
    kinds = [128, 130, 131, 133, 157, 160, 163, 177, 185]
    c = pg.c; colw = (PW - 2 * M - 20) / 2
    for i in kinds:
        h = 30 + (extent(i, "c")[1] - extent(i, "c")[0]) * Z + 8
        if not pg.room(h): pg.new("Colour mode: colour vs mono (continued)")
        c = pg.c
        text(pg.c, M, pg.y + 17, f"{i}  {cat.C[i]['name']}", 14, "#111", .7)
        for r, mode in enumerate(("colour", "mono")):
            x = M + r * (colw + 20)
            c.style(dash=(), capjoin=0); c.rect(x, pg.y + 24, colw, h - 28, fill=None, stroke=GRID, width=.8)
            sample(c, i, "c", x + 12, pg.y + 30, mono=(mono_resolver(MONO_LINE) if r else None))
            text(c, x + colw - 8, pg.y + 20, mode, 11, "#777", align=2)
        pg.y += h + 4

def controls_page(pg):
    pg.new("The three size controls: WIDTH, PATTERN SIZE, SPACING",
           "Three independent controls. WIDTH = thickness of the line (or of the kind's carrier: wire, mortar joint, rope body). PATTERN SIZE = size of each unit "
           "(wave amplitude, dot diameter, brick height, bulb size, knot size). SPACING = the repeat interval (wavelength, 1/frequency, gap between units). "
           "Each row below changes exactly one control; the other two stay at the kind's defaults. A fourth control, MARKER SIZE, is on the marker pages.")
    c = pg.c; ZZ = 1.6; L = 190.0; RH = 96
    def vsp(): return Spine([((4, 0), (L * .3, -10), (L * .7, 10), (L - 4, 0))])
    def dots(c, sp, mv=0, PS=2.0, PP=6.0):
        pos, _ = sp.positions(PP)
        for q in pos:
            px, py, *_ = sp.at(q); c.circle(px, py, PS / 2, fill=INK, stroke=None)
    def sine(c, sp, mv=0, PS=4.0, PP=14.0): art_w.sine(c, sp, mv, PS, PP)
    demos = [(3, dots, "dot diameter", "dot spacing", dict(PS=2.0, PP=6.0), [(.6, 1, 1.8), (.6, 1, 1.8)], None),
             (9, sine, "amplitude", "wavelength", dict(PS=4.0, PP=14.0), [(.6, 1, 1.8), (.6, 1, 1.8)], "art_w"),
             (130, art_all.recipe(cat, 130), "brick height", "brick length", dict(PS=10.0, PP=14.0), [(.6, 1, 1.5), (.6, 1, 1.6)], "art_b"),
             (128, art_all.recipe(cat, 128), "bulb size", "bulb spacing", dict(PS=6.0, PP=16.0), [(.6, 1, 1.5), (.6, 1, 1.6)], "art_b")]
    import art_b
    widths = [1.0, 2.0, 3.0]
    for i, fn, psn, ppn, dflt, (psm, ppm), wmod in demos:
        h = 22 + 3 * RH + 8
        if not pg.room(h): pg.new("The three size controls (continued)")
        c = pg.c
        text(c, M, pg.y + 16, f"{i}  {cat.C[i]['name']}", 15, "#111", .7)
        for row in range(3):
            for j in range(3):
                x = M + j * 372; y = pg.y + 22 + row * RH
                c.style(dash=(), capjoin=0); c.rect(x, y, 362, RH - 4, fill=None, stroke=GRID, width=.8)
                kw = dict(dflt); wv = 1.0
                if row == 0: wv = widths[j]; cap = f"WIDTH {widths[j]:g}" + ("  (dots ignore width)" if i == 3 else "")
                elif row == 1: kw["PS"] = round(dflt["PS"] * psm[j], 2); cap = f"PATTERN SIZE {kw['PS']:g}  ({psn})"
                else: kw["PP"] = round(dflt["PP"] * ppm[j], 2); cap = f"SPACING {kw['PP']:g}  ({ppn})"
                old = (art_w.WIDTH, art_b.WIDTH)
                if wmod == "art_w": art_w.WIDTH = 1.3 * wv
                if wmod == "art_b": art_b.WIDTH = wv
                with c.group(translate=(x + 12, y + 36), scale=ZZ):
                    c.style(dash=(), capjoin=1, alpha=1.0, fill=None, stroke=INK, width=1.0)
                    fn(c, vsp(), 0, **kw)
                art_w.WIDTH, art_b.WIDTH = old
                text(c, x + 8, y + RH - 10, cap, 9.5, "#555")
        pg.y += h

def marker_cell(c, t, pts_fn, size, both):
    p = pts_fn(); P = p.pts
    ds = mp.back_off(t, size); de = mp.back_off(t, size)
    c.style(dash=(), capjoin=1); c.polyline(trim(P, p, ds, de), fill=None, stroke=INK, width=1.4)
    d, tip = tangent_back(p, True); mp.draw(c, t, tip, d, size)
    if both: d, tip = tangent_back(p, False); mp.draw(c, t, tip, d, size)

def marker_pages(pg):
    pg.new("End markers", "Each marker at the end only and at both ends, on a straight line and on a curve; tangent-aligned. Marker size is its own control (default follows the line's pattern size).")
    c = pg.c; ids = sorted(mp.MARKERS); ch = 142; cw = (PW - 2 * M - 20) / 2
    for j, t in enumerate(ids):
        if j % 2 == 0 and not pg.room(ch): pg.new("End markers (continued)"); c = pg.c
        x = M + (j % 2) * (cw + 20); y = pg.y
        c.style(dash=(), capjoin=0); c.rect(x, y, cw, ch - 6, fill=None, stroke=GRID, width=.8)
        name, _ = mp.MARKERS[t]
        text(c, x + 10, y + 19, f"{t}  {name}", 14, "#111", .7)
        cs = Spine.line((0, 0), (100, 0)); 
        cells = [("straight, end", lambda: Spine.line((0, 0), (100, 0)), False), ("straight, both", lambda: Spine.line((0, 0), (100, 0)), True),
                 ("curve, end", lambda: Spine([((0, 14), (30, -22), (70, 40), (100, 6))]), False), ("curve, both", lambda: Spine([((0, 14), (30, -22), (70, 40), (100, 6))]), True)]
        for q, (lab, fn, both) in enumerate(cells):
            cx = x + 12 + q * (cw / 4 - 2)
            with c.group(translate=(cx, y + 56), scale=1.3): marker_cell(c, t, fn, 12, both)
            text(c, cx + 2, y + ch - 16, lab, 10, "#666")
        if j % 2 == 1 or j == len(ids) - 1: pg.y += ch
    if not pg.room(330): pg.new("End markers (continued)"); c = pg.c
    pg.y += 12
    text(c, M, pg.y + 20, "MARKER SIZE: its own control; the default follows the line's PATTERN SIZE (not 4 x width)", 17, "#111", .8); pg.y += 30
    text(c, M, pg.y + 12, "Default marker = max(PATTERN SIZE, 2 x WIDTH). A kind with no pattern size uses its gap (GAP); a plain line uses 4 x WIDTH.", 11, "#444")
    text(c, M, pg.y + 27, "An explicit marker size overrides the default; the default costs 0 B.", 11, "#444"); pg.y += 40
    import art_b
    sine = lambda c, sp, mv=0, PS=4.0, PP=14.0: art_w.sine(c, sp, mv, PS, PP)
    lights = art_all.recipe(cat, 128)
    demos = [("plain, WIDTH 1", None, 1, {}, None), ("plain, WIDTH 3", None, 3, {}, None),
             ("sine, PATTERN SIZE 4", sine, 1.3, dict(PS=4.0, PP=14.0), None), ("sine, PATTERN SIZE 10", sine, 1.3, dict(PS=10.0, PP=24.0), None),
             ("lights, PATTERN SIZE 6", lights, 1, dict(PS=6.0, PP=16.0), None), ("lights, PATTERN SIZE 12", lights, 1, dict(PS=12.0, PP=30.0), None),
             ("sine, PATTERN SIZE 10, explicit size 4", sine, 1.3, dict(PS=10.0, PP=24.0), 4.0), ("plain, WIDTH 1, explicit size 14", None, 1, {}, 14.0)]
    for j, (lab, fn, lw, kw, expl) in enumerate(demos):
        if j % 4 == 0 and j: pg.y += 122
        x = M + (j % 4) * 285; y0 = pg.y
        ms = expl if expl is not None else mp.default_marker(lw if fn is None else 1.0, kw.get("PS"), None)
        c.style(dash=(), capjoin=0); c.rect(x, y0, 275, 112, fill=None, stroke=GRID, width=.8)
        d = mp.back_off(1, ms); ym = y0 + 46
        if fn is None:
            c.style(dash=(), capjoin=1); c.polyline([(x + 20 + d, ym), (x + 250 - d, ym)], fill=None, stroke=INK, width=lw)
        else:
            sp = Spine.line((0, 0), (230 - 2 * d, 0))
            with c.group(translate=(x + 20 + d, ym)):
                c.style(dash=(), capjoin=1, alpha=1.0, fill=None, stroke=INK, width=1.0); fn(c, sp, 0, **kw)
        mp.draw(c, 1, (x + 250, ym), (-1, 0), ms); mp.draw(c, 1, (x + 20, ym), (1, 0), ms)
        text(c, x + 8, y0 + 94, lab, 10, "#444"); text(c, x + 8, y0 + 107, f"marker size {ms:g}", 10, "#888")
    pg.y += 118

def main():
    pg = build(); N = len(pg.pages)
    for n, cv in enumerate(pg.pages, 1): text(cv, PW - M, PHT - 22, f"page {n} of {N}", 11, "#888", align=2)
    for old in OUT.glob("style-sheet-page*.png"): old.unlink()
    for n, cv in enumerate(pg.pages, 1): render_png(cv, OUT / f"style-sheet-page{n}.png", scale=PNG_SCALE)
    render_pdf(pg.pages, OUT / "style-sheet.pdf", page_pt=(595.28, 841.89))
    print(N, "pages")

if __name__ == "__main__":
    main()
