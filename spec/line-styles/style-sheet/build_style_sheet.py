#!/usr/bin/env python3
"""Style sheet for ADR v02-11 (0.2 line styles): every line kind by picker group, width vs
pattern-size comparisons, and every end marker. Prototype drawings (spec/line-styles).

  python3 spec/line-styles/style-sheet/build_style_sheet.py

Writes style-sheet-pageN.png and style-sheet.pdf into this directory.
"""
import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
LS = HERE.parent
sys.path.insert(0, str(LS.parents[1] / "scribe")); sys.path.insert(0, str(LS)); sys.path.insert(0, str(LS / "line-index")); sys.path.insert(0, str(HERE))
from scribe.builder import Builder
from scribe.render import render_png
from lineproto import *
import catalogue_v02 as cat
import markers_proto as mp

DRAW = cat.load_draw()
PW, PH = 1240, 1754            # A4 at ~150 dpi in canvas units (scaled 2x on output)
M = 50
INK = "#1b1f2a"

def text(b, x, y, s, size=14, col="#222", w=.55):
    b.style(dash=(), capjoin=ROUND)
    b.text(x, y, s, size=size, tcolor=col, width=w)

def scurve(w, h):
    return Path(cubic((.04 * w, .78 * h), (.30 * w, -.02 * h), (.62 * w, 1.02 * h), (.96 * w, .22 * h), 80))

def straight(w, h):
    return Path([(0.04 * w, h / 2), (0.96 * w, h / 2)])

class Pages:
    def __init__(self):
        self.pages = []; self.b = None; self.y = 0; self.n = 0
    def new(self, title, sub=None):
        self.b = Builder(PW, PH, bg="#ffffff"); self.n += 1; self.pages.append(self.b)
        text(self.b, M, 60, title, 28, "#111", .9)
        if sub: text(self.b, M, 88, sub, 14, "#444")
        text(self.b, PW - 140, PH - 24, f"page {self.n}", 12, "#888")
        self.y = 84 + 18 * getattr(self, 'sublines', 0) + 16
    def need(self, h, title):
        if self.y + h > PH - 50: self.new(title + " (continued)")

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

def kind_grid(pg, ids, cols=3, title=""):
    cw = (PW - 2 * M) / cols; ch = 118
    b = pg.b
    row_y = pg.y
    for j, i in enumerate(ids):
        if j % cols == 0:
            if row_y + ch > PH - 50:
                pg.new(title + " (continued)"); b = pg.b; row_y = pg.y
        y = row_y
        if j % cols == cols - 1 or j == len(ids) - 1:
            row_y = row_y + ch
            pg.y = row_y
        x = M + (j % cols) * cw
        b.style(dash=(), capjoin=0); b.rect(x + 3, y, cw - 10, ch - 8, fill=None, stroke="#c8cdd6", width=.8)
        with b.group(translate=(x + 12, y + 4)):
            try:
                if i in (61, 62, 63, 64): draw_drafting(b, i, scurve(cw - 30, 72))
                else: DRAW(i)(b, scurve(cw - 30, 72), 0)
            except Exception as e:
                text(b, 10, 40, f"draw error: {e}", 10, "red")
        also = ", ".join(cat.C[i]["also"])
        nm = f"{i}  {cat.C[i]['name']}"
        text(b, x + 12, y + 92, nm, 15 if len(nm) <= 26 else 12, "#111", .7)
        if also: text(b, x + 12, y + 106, f"also in: {also}", 10, "#777")
    pg.y += ((len(ids) + cols - 1) // cols) * ch + 16

def tangent_back(p, at_end):
    """unit vector from the endpoint pointing back into the line"""
    if at_end:
        x, y, tx, ty = p.at(p.L - 1e-6); return (-tx, -ty), (x, y)
    x, y, tx, ty = p.at(1e-6); return (tx, ty), (x, y)

def trim(pts, p, dstart, dend):
    """drop the parts of the polyline within dstart / dend of the ends (arc length)"""
    out = []; cum = p.cum
    if dstart > 0:
        x, y, *_ = p.at(dstart); out.append((x, y))
    for q, s in zip(pts, cum):
        if s >= dstart and s <= p.L - dend: out.append(q)
    if dend > 0:
        x, y, *_ = p.at(p.L - dend); out.append((x, y))
    return out if len(out) >= 2 else pts

def marker_cell(b, t, path_pts, w, h, size, both=True):
    p = Path(path_pts)
    lw = 1.4
    ds = mp.back_off(t, size); de = mp.back_off(t, size)
    pts = trim(p.pts, p, ds, de)
    b.style(dash=(), capjoin=ROUND); b.polyline(pts, fill=None, stroke=INK, width=lw)
    d, tip = tangent_back(p, True); mp.draw(b, t, tip, d, size)
    if both:
        d, tip = tangent_back(p, False); mp.draw(b, t, tip, d, size)

import pathlib
IMG_DIR = pathlib.Path("/tmp/ls-kind-imgs")
CMP_PAGE = []
CMP_INDEX = []
img_jobs = []

def render_kind_images():
    """render each kind alone, colour and mono (mono = shades of the line colour #1f3a93)"""
    from PIL import Image
    IMG_DIR.mkdir(exist_ok=True)
    D = cat.load_draw()
    w, h = 300, 80
    for i in sorted(cat.C):
        b = Builder(w, h, bg="#ffffff")
        try: D(i)(b, scurve(w, h), 0)
        except Exception as e: print("render fail", i, e)
        render_png(b.build(), str(IMG_DIR / f"k{i}.png"), scale=2.0)
        im = Image.open(IMG_DIR / f"k{i}.png").convert("RGB")
        g = im.convert("L")
        base = (31, 58, 147)
        out = Image.new("RGB", im.size)
        px = g.load(); op = out.load()
        for yy in range(im.size[1]):
            for xx in range(im.size[0]):
                v = px[xx, yy] / 255
                if v > 0.97: op[xx, yy] = (255, 255, 255); continue
                t = 0.35 + 0.65 * (1 - v)          # darker pixels -> stronger line colour
                if v > 0.8:   # light detail -> tint toward white
                    f = (v - 0.8) / 0.2
                    op[xx, yy] = tuple(int(c + (255 - c) * (0.45 + 0.55 * f)) for c in base)
                else:
                    op[xx, yy] = tuple(int(c * (0.55 + 0.45 * (1 - v))) for c in base)
        out.save(IMG_DIR / f"k{i}_mono.png")

def build():
    render_kind_images()
    pg = Pages()
    # ---- kinds by group
    first = True
    for g in cat.GROUPS:
        ids = cat.group_members(g)
        rows = (len(ids) + 2) // 3
        if first:
            pg.new("SCRIBE 0.2 line styles: style sheet (ADR v02-11)",
                   "Every kind at default parameters, by picker group, drawn in colour mode. Kind ids 0-125 and 128-167.")
            first = False
        elif g == "Fun":
            pg.new("SCRIBE 0.2 line styles: Fun", "Fun (seasonal / novelty) kinds at default parameters. Ids 128 and up.")
        else:
            pg.need(40 + rows * 118, "SCRIBE 0.2 line styles")
        text(pg.b, M, pg.y + 22, f"{g}" + ("  (default-open group)" if g == "General" else ""), 20, "#111", .8)
        pg.y += 36
        kind_grid(pg, ids, title=g)

    # ---- colour mode
    CMP_PAGE.append(None); CMP_INDEX.append(len(pg.pages))
    pg.new("Colour mode: mono vs colour", "Mono: stroke line colour, with tints and shades. Colour: the kind's natural palette.")
    mono_kinds = [128, 130, 129, 157, 160, 163, 109, 25]
    colw = (PW - 2 * M) / 2
    rh = 150
    for j, i in enumerate(mono_kinds):
        x = M + (j % 2) * colw; y = pg.y + (j // 2) * rh
        b = pg.b
        dflt = cat.color_default(i)
        text(b, x + 6, y + 16, f"{i}  {cat.C[i]['name']}", 15, "#111", .7)
        for r, mode in enumerate(("colour", "mono")):
            xx = x + 6 + r * (colw / 2 - 6)
            b.style(dash=(), capjoin=0); b.rect(xx, y + 24, colw / 2 - 16, 116, fill=None, stroke="#c8cdd6", width=.8)
            img_jobs.append((i, mode, xx + 8, y + 28, colw / 2 - 32, 84))
            text(b, xx + 8, y + 134, mode + (" (default)" if dflt == ("color" if mode == "colour" else "mono") else ""), 12, "#444")
    pg.y += 4 * rh

    # ---- width vs pattern size
    pg.new("Width vs pattern size", "Stroke width is always separate from pattern size. Left: width varies. Right: pattern size varies.")
    demos = [
        (3, "dotted: dot diameter", lambda c, p, d: kv_dot(c, p, d)),
        (1, "long dash: dash length", None),
        (9, "sine: amplitude", None),
        (13, "beads: bead diameter", None),
        (47, "coil: coil diameter", None),
    ]
    rowh = 150
    for r, (i, lab, _) in enumerate(demos):
        y = pg.y + r * rowh
        text(pg.b, M, y + 18, f"{i} {cat.C[i]['name']}", 16, "#111", .7)
        for col in range(2):
            for j in range(3):
                x = M + col * 580 + j * 190; yy = y + 28
                b = pg.b
                b.style(dash=(), capjoin=0); b.rect(x, yy, 182, 100, fill=None, stroke="#c8cdd6", width=.8)
                with b.group(translate=(x + 6, yy + 4)):
                    draw_variant(b, i, col, j, 170, 70)
                cap = (["width 1", "width 2", "width 4"][j] + ", pattern default") if col == 0 else ("width 2, " + ["pattern x0.6", "pattern default", "pattern x1.6"][j])
                text(b, x + 6, yy + 94, cap, 10, "#444")
        text(pg.b, M + 4, y + 26 - 2, "", 10)
    pg.y += len(demos) * rowh + 10

    # ---- end markers
    pg.new("End markers", "Each marker at the end only and at both ends, on a straight line and on a curve; tangent-aligned.")
    ids = sorted(mp.MARKERS)
    cols = 2; cw = (PW - 2 * M) / cols; ch = 104
    title_done = False
    for j, t in enumerate(ids):
        if pg.y + ch > PH - 50:
            pg.new("End markers (continued)")
        x = M + (j % cols) * cw; y = pg.y
        b = pg.b
        b.style(dash=(), capjoin=0); b.rect(x + 3, y, cw - 10, ch - 8, fill=None, stroke="#c8cdd6", width=.8)
        name, grp = mp.MARKERS[t]
        text(b, x + 10, y + 20, f"{t}  {name}", 14, "#111", .7)
        cells = [("straight, end", straight(120, 50).pts, False), ("straight, both", straight(120, 50).pts, True),
                 ("curve, end", scurve(120, 50).pts, False), ("curve, both", scurve(120, 50).pts, True)]
        for q, (lab, pts, both) in enumerate(cells):
            cx = x + 10 + q * 140
            with b.group(translate=(cx, y + 26)):
                marker_cell(b, t, [(px * 1.05, py * 0.8) for px, py in pts], 120, 50, 12, both)
            text(b, cx + 4, y + 88, lab, 10, "#666")
        if j % cols == cols - 1 or j == ids[-1]:
            pg.y += ch
    # marker size vs width
    pg.need(200, "End markers")
    pg.y += 20
    text(pg.b, M, pg.y + 20, "Marker size is separate from stroke width (default size = 4 x width)", 18, "#111", .8)
    pg.y += 34
    for j, (lw, ms, lab) in enumerate([(1, 4, "width 1, default size 4"), (3, 12, "width 3, default size 12"), (3, 6, "width 3, size 6"), (1, 14, "width 1, size 14")]):
        x = M + j * 285
        b = pg.b
        b.style(dash=(), capjoin=0); b.rect(x, pg.y, 275, 80, fill=None, stroke="#c8cdd6", width=.8)
        p = Path([(x + 20, pg.y + 40), (x + 250, pg.y + 40)])
        d = mp.back_off(1, ms)
        b.style(dash=(), capjoin=ROUND); b.polyline([(x + 20 + d, pg.y + 40), (x + 250 - d, pg.y + 40)], fill=None, stroke=INK, width=lw)
        mp.draw(b, 1, (x + 250, pg.y + 40), (-1, 0), ms); mp.draw(b, 1, (x + 20, pg.y + 40), (1, 0), ms)
        text(b, x + 8, pg.y + 74, lab, 11, "#444")
    pg.y += 100

    outs = []
    from PIL import Image
    for n, b in enumerate(pg.pages, 1):
        f = HERE / f"style-sheet-page{n}.png"
        render_png(b.build(), str(f), scale=2.0); outs.append(f)
    if img_jobs:
        CMP_PAGE[0] = outs[CMP_INDEX[0]]
        page = Image.open(CMP_PAGE[0]).convert("RGB")
        for i, mode, x, y, w, hgt in img_jobs:
            src = Image.open(IMG_DIR / (f"k{i}.png" if mode == "colour" else f"k{i}_mono.png")).convert("RGB")
            src = src.resize((int(w * 2), int(hgt * 2)))
            page.paste(src, (int(x * 2), int(y * 2)))
        page.save(CMP_PAGE[0])
    from PIL import Image
    ims = [Image.open(f).convert("RGB") for f in outs]
    ims[0].save(HERE / "style-sheet.pdf", save_all=True, append_images=ims[1:], resolution=150)
    print(len(outs), "pages")

from kinds_v02 import *
from kinds import fit, line as _line

def kv_dot(c, p, d):
    pass

def draw_variant(b, i, col, j, w, h):
    """col 0: widths 1,2,4 with default pattern; col 1: width 2 with pattern scale 0.6, 1, 1.6"""
    p = scurve(w, h)
    width = [1, 2, 4][j] if col == 0 else 2
    s = 1 if col == 0 else [0.6, 1, 1.6][j]
    from kinds import INK as K_INK, deco, rails, wavedraw
    if i == 3:   # dots as circles: diameter is the pattern size, independent of WIDTH
        d = 2.6 * s
        pos, _ = p.positions(6 * s + d)
        b.style(dash=(), capjoin=ROUND)
        for q in pos:
            x, y, *_ = p.at(q); b.circle(x, y, d / 2, fill=K_INK, stroke=K_INK, width=.3)
    elif i == 1:
        _line(b, p, K_INK, width, fit(p, (14 * s, 6 * s)), 0, cap=0)
    elif i == 9:
        wavedraw(b, p, "sine", K_INK, width, 0, amp=4 * s, wl=14)
    elif i == 13:
        _line(b, p, K_INK, width); deco(b, p, "circle", 5 * s, 9 * s if s <= 1 else 9 * s, "C", 0, K_INK, 1.0)
    elif i == 47:
        import math
        from kinds import custom_wave
        custom_wave(b, p, lambda u: math.sqrt(max(0, 1 - (2 * u - 1) ** 2)), 5 * s, 10 * s, K_INK, width, 1, 0)

if __name__ == "__main__":
    build()
