#!/usr/bin/env python3
"""ADR 0017 section B: PRIM + TFX sheet (prim-index.svg/.png). Text uses the real Hershey stroke fonts (as the SCRIBE renderer does)."""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
from svgkit import *
from charts import PAL, INK, GRID, MUTED, ramp
from HersheyFonts import HersheyFonts
import cairosvg

_hf = HersheyFonts(); _hf.load_default_font("futuram"); _hf.normalize_rendering(1.0)
def hshape(s, size, x, y, anchor="start", spacing=0.0, slant=0.0):
    """stroke segments for text; baseline y, cap height ~ size. Returns list of ((x1,y1),(x2,y2)) and the width"""
    segs = list(_hf.lines_for_text(s)); 
    if not segs: return [], 0
    wx = max(p[0] for sg in segs for p in sg) + .15
    out = []
    # spacing: add per glyph advance; recompute by rendering glyph by glyph
    if spacing:
        segs = []; cur = 0.0
        for ch in s:
            g = list(_hf.lines_for_text(ch)); adv = (max([p[0] for sg in g for p in sg] + [0.4]) + .2)
            for a, b in g: segs.append(((a[0] + cur, a[1]), (b[0] + cur, b[1])))
            cur += adv + spacing
        wx = cur
    k = size / 0.75
    ox = x - (wx * k / 2 if anchor == "middle" else wx * k if anchor == "end" else 0)
    for a, b in segs:
        pts = []
        for p in (a, b):
            py = y - (p[1] - 0.25) * k              # Hershey y is up; baseline at 0.25, cap top at 1.0
            pts.append((ox + p[0] * k + slant * (y - py), py))
        out.append(tuple(pts))
    return out, wx * k
def htext(s, x, y, size=14, col=INK, sw=1.4, anchor="start", **kw):
    segs, w = hshape(s, size, x, y, anchor, **kw)
    d = "".join(f"M{a[0]:.1f},{a[1]:.1f}L{b[0]:.1f},{b[1]:.1f}" for a, b in segs)
    return f'<path d="{d}" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" fill="none"/>', w

W_, H_ = 300, 190
TILES = []
def tile(grp, kind, name, cap, inner): TILES.append((grp, kind, name, cap, inner))
def pol(cx, cy, r, deg): a = math.radians(deg); return cx + r * math.sin(a), cy - r * math.cos(a)
def ttl(s): return text(W_ / 2, 12, s, 10, INK, "middle", "bold")

# ---------------------------------------------------------------- rose / north / scalebar / graticule
def rose():
    o = [ttl("rose: 16 points, degree ring")]; cx, cy, R = 150, 100, 70
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#fff" stroke="{INK}"/><circle cx="{cx}" cy="{cy}" r="{R-10}" fill="none" stroke="{GRID}"/>')
    for a in range(0, 360, 5):
        l = 8 if a % 30 == 0 else 4; x0, y0 = pol(cx, cy, R, a); x1, y1 = pol(cx, cy, R - l, a); o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{INK}" stroke-width=".7"/>')
    for i in range(16):
        a = i * 22.5; l = R - 12 if i % 4 == 0 else R - 22 if i % 2 == 0 else R - 32
        x, y = pol(cx, cy, l, a); xl, yl = pol(cx, cy, 8, a + 90); xr, yr = pol(cx, cy, 8, a - 90)
        o.append(f'<polygon points="{x:.1f},{y:.1f} {cx+xl-cx:.1f},{yl:.1f} {cx},{cy} {xr:.1f},{yr:.1f}" fill="{"#cf222e" if i==0 else "#8c959f"}" fill-opacity=".55"/>' if False else "")
        o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{"#cf222e" if i==0 else "#57606a"}" stroke-width="{1.6 if i%4==0 else .9}"/>')
    for t, a in (("N", 0), ("E", 90), ("S", 180), ("W", 270)):
        x, y = pol(cx, cy, R + 10, a); s, _ = htext(t, x, y + 5, 12, INK, 1.4, "middle"); o.append(s)
    o.append(f'<polygon points="{cx},{cy-48} {cx-5},{cy} {cx+5},{cy}" fill="#cf222e"/><polygon points="{cx},{cy+48} {cx-5},{cy} {cx+5},{cy}" fill="#57606a"/><circle cx="{cx}" cy="{cy}" r="3" fill="#fff" stroke="{INK}"/>')
    return "".join(o)
tile("scale", 3, "rose", "PRIM kind 3 · 6–8 B (hand-drawn 90 B)", rose())
def north_scale():
    o = [ttl("north (4 styles) + scalebar")]
    for i in range(4):
        cx = 45 + i * 70; cy = 55
        if i == 0: o.append(f'<polygon points="{cx},{cy-24} {cx-10},{cy+14} {cx},{cy+7} {cx+10},{cy+14}" fill="{INK}"/>')
        if i == 1:
            for a in range(0, 360, 45): x, y = pol(cx, cy, 24 if a % 90 == 0 else 14, a); o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{INK}" stroke-width="{2 if a%90==0 else 1}"/>')
        if i == 2: o.append(f'<polygon points="{cx},{cy-26} {cx-7},{cy} {cx+7},{cy}" fill="#cf222e"/><polygon points="{cx},{cy+26} {cx-7},{cy} {cx+7},{cy}" fill="#57606a"/>')
        if i == 3: o.append(f'<circle cx="{cx}" cy="{cy}" r="20" fill="#fff" stroke="{INK}" stroke-width="1.4"/>'); s, _ = htext("N", cx, cy + 7, 18, INK, 1.8, "middle"); o.append(s)
        if i < 3: s, _ = htext("N", cx, cy - 28, 10, INK, 1.2, "middle"); o.append(s)
    x0 = 40
    for k in range(4):
        o.append(f'<rect x="{x0+k*50}" y="120" width="50" height="8" fill="{INK if k%2==0 else "#fff"}" stroke="{INK}"/>')
    for k, t in enumerate(["0", "5", "10", "15", "20 km"]): s, _ = htext(t, x0 + k * 50, 142, 9, INK, 1, "middle"); o.append(s)
    o.append(f'<rect x="{x0}" y="148" width="100" height="5" fill="{INK}"/><rect x="{x0+100}" y="148" width="100" height="5" fill="#fff" stroke="{INK}"/>'); s, _ = htext("0       10 mi", x0 + 100, 168, 8, MUTED, 1, "middle"); o.append(s)
    return "".join(o)
tile("scale", 1, "north + scalebar", "kinds 2 and 1 · dual-unit option", north_scale())
def graticule():
    o = [ttl("graticule: polar · log-log · Cartesian · dot grid")]
    o.append(f'<g transform="translate(8,24)" stroke="{GRID}" fill="none" stroke-width=".7">')
    cx, cy = 34, 40
    for r in (10, 20, 30): o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}"/>')
    for a in range(0, 360, 30): x, y = pol(cx, cy, 30, a); o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}"/>')
    o.append('</g>')
    o.append(f'<g transform="translate(80,24)" stroke="{GRID}" fill="none" stroke-width=".7"><rect width="66" height="66" stroke="#8c959f"/>')
    for d in range(3):
        for m in range(1, 10):
            p = 22 * (d + math.log10(m)); o.append(f'<line x1="{p:.1f}" y1="0" x2="{p:.1f}" y2="66"/><line x1="0" y1="{p:.1f}" x2="66" y2="{p:.1f}"/>')
    o.append('</g>')
    o.append(f'<g transform="translate(160,24)" stroke="{GRID}" stroke-width=".7"><rect width="66" height="66" fill="none" stroke="#8c959f"/>')
    for i in range(1, 10): o.append(f'<line x1="{i*6.6}" y1="0" x2="{i*6.6}" y2="66"/><line x1="0" y1="{i*6.6}" x2="66" y2="{i*6.6}"/>')
    o.append('</g>')
    o.append(f'<g transform="translate(236,24)" fill="{MUTED}">' + "".join(f'<circle cx="{4+i*7}" cy="{4+j*7}" r=".9"/>' for i in range(9) for j in range(9)) + "</g>")
    for x, t in ((42, "polar"), (113, "log-log"), (193, "Cartesian"), (265, "dot grid")): s, _ = htext(t, x, 108, 9, MUTED, 1, "middle"); o.append(s)
    # semi-log x and isometric
    o.append(f'<g transform="translate(40,120)" stroke="{GRID}" stroke-width=".6" fill="none"><rect width="80" height="52" stroke="#8c959f"/>')
    for d in range(3):
        for m in range(1, 10): p = 80 / 3 * (d + math.log10(m)); o.append(f'<line x1="{p:.1f}" y1="0" x2="{p:.1f}" y2="52"/>')
    for i in range(1, 6): o.append(f'<line x1="0" y1="{i*52/6:.1f}" x2="80" y2="{i*52/6:.1f}"/>')
    o.append('</g>')
    o.append(f'<clipPath id="iso"><rect x="0" y="0" width="80" height="52"/></clipPath><g transform="translate(180,120)" stroke="{GRID}" stroke-width=".6" clip-path="url(#iso)"><rect width="80" height="52" fill="none" stroke="#8c959f"/>')
    for i in range(-3, 9): o.append(f'<line x1="{i*14}" y1="0" x2="{i*14+30}" y2="52"/><line x1="{i*14+30}" y1="0" x2="{i*14}" y2="52"/>')
    o.append('</g>')
    for x, t in ((80, "semi-log x"), (225, "isometric")): s, _ = htext(t, x, 186, 9, MUTED, 1, "middle"); o.append(s)
    return "".join(o)
tile("scale", 4, "graticule", "kind 4 · ADR 0016 styles for the lines", graticule())

# ---------------------------------------------------------------- gauges
def arc_gauge(title, vmin, vmax, val, ticks, labels, zones=(), unit="", sweep=(-60, 60), cx=150, cy=140, R=95):
    o = [ttl(title)]
    def ang(v): return sweep[0] + (sweep[1] - sweep[0]) * (v - vmin) / (vmax - vmin)
    def arc(v0, v1, r, col, w):
        x0, y0 = pol(cx, cy, r, ang(v0)); x1, y1 = pol(cx, cy, r, ang(v1)); big = 1 if ang(v1) - ang(v0) > 180 else 0
        return f'<path d="M{x0:.1f},{y0:.1f} A{r},{r} 0 {big} 1 {x1:.1f},{y1:.1f}" fill="none" stroke="{col}" stroke-width="{w}"/>'
    o.append(f'<rect x="20" y="22" width="260" height="140" rx="6" fill="#fffdf0" stroke="#c9c19a"/>')
    o.append(arc(vmin, vmax, R, INK, 1.2))
    for z0, z1, col in zones: o.append(arc(z0, z1, R - 5, col, 6))
    for v in ticks:
        x0, y0 = pol(cx, cy, R, ang(v)); x1, y1 = pol(cx, cy, R + 7, ang(v)); o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{INK}" stroke-width="1.2"/>')
    for v, lb in labels:
        x, y = pol(cx, cy, R + 15, ang(v)); s, _ = htext(lb, x, y + 3, 9, INK, 1, "middle"); o.append(s)
    x, y = pol(cx, cy, R - 8, ang(val)); o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="#cf222e" stroke-width="1.6"/><circle cx="{cx}" cy="{cy}" r="4" fill="{INK}"/>')
    s, _ = htext(unit, cx, 156, 10, INK, 1.1, "middle"); o.append(s); return "".join(o)
smeter = arc_gauge("gauge preset 1: S-meter", 0, 15, 8.5, range(0, 16), [(1, "1"), (3, "3"), (5, "5"), (7, "7"), (9, "9"), (11, "+20"), (13, "+40"), (15, "+60")],
                   zones=((0, 9, "#2da44e"), (9, 15, "#cf222e")), unit="S  (value 8.5)", sweep=(-55, 55), cy=142, R=100)
tile("gauge", 5, "S-meter", "gauge preset 1 · 8–10 B (hand-drawn 92 B)", smeter)
tile("gauge", 5, "SWR meter", "gauge preset 2", arc_gauge("gauge preset 2: SWR", 1, 4, 1.7, [1, 1.5, 2, 2.5, 3, 4], [(1, "1"), (1.5, "1.5"), (2, "2"), (3, "3"), (4, "∞")], zones=((1, 1.5, "#2da44e"), (1.5, 2, "#d29922"), (2, 4, "#cf222e")), unit="SWR", sweep=(-50, 50), cy=142, R=100))
tile("gauge", 5, "power meter", "gauge preset 3", arc_gauge("gauge preset 3: power", 0, 100, 62, range(0, 101, 10), [(0, "0"), (25, "25"), (50, "50"), (75, "75"), (100, "100")], zones=((80, 100, "#cf222e"),), unit="W", sweep=(-50, 50), cy=142, R=100))
tile("gauge", 5, "tuning meter", "gauge preset 8 · zero-centre", arc_gauge("gauge preset 8: zero-centre tuning", -50, 50, -12, range(-50, 51, 10), [(-50, "−50"), (0, "0"), (50, "+50")], zones=((-5, 5, "#2da44e"),), unit="Hz offset", sweep=(-50, 50), cy=142, R=100))
def rotator():
    o = [ttl("gauge preset 9: rotator azimuth (round dial)")]; cx, cy, R = 150, 102, 70
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R+10}" fill="#f6f8fa" stroke="{INK}"/><circle cx="{cx}" cy="{cy}" r="{R}" fill="#fff" stroke="{INK}"/>')
    for a in range(0, 360, 10):
        x0, y0 = pol(cx, cy, R, a); x1, y1 = pol(cx, cy, R - (9 if a % 30 == 0 else 5), a); o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{INK}"/>')
    for a, t in ((0, "N"), (90, "E"), (180, "S"), (270, "W"), (45, "NE"), (135, "SE"), (225, "SW"), (315, "NW")):
        x, y = pol(cx, cy, R - 20, a); s, _ = htext(t, x, y + 4, 9, INK, 1, "middle"); o.append(s)
    x, y = pol(cx, cy, R - 6, 312); x2, y2 = pol(cx, cy, 14, 132); o.append(f'<line x1="{x2:.1f}" y1="{y2:.1f}" x2="{x:.1f}" y2="{y:.1f}" stroke="#cf222e" stroke-width="2.4"/><circle cx="{cx}" cy="{cy}" r="4" fill="{INK}"/>')
    s, _ = htext("312 deg (NW)", cx, 184, 11, INK, 1.2, "middle"); o.append(s); return "".join(o)
tile("gauge", 5, "rotator azimuth", "gauge preset 9", rotator())

# ---------------------------------------------------------------- clocks
def clock(mode):
    o = [ttl({0: "clock 0: analog 12 h", 1: "clock 1: analog 24 h UTC", 2: "clock 2: 7-segment digital"}[mode])]; cx, cy, R = 150, 100, 70
    h, m, sec = 14, 32, 40
    if mode in (0, 1):
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#fff" stroke="{INK}" stroke-width="1.6"/>')
        n = 12 if mode == 0 else 24
        for i in range(60): x0, y0 = pol(cx, cy, R, i * 6); x1, y1 = pol(cx, cy, R - (8 if i % 5 == 0 else 3), i * 6); o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{INK}" stroke-width="{1.4 if i%5==0 else .5}"/>')
        for i in range(n if mode == 0 else 8):
            lab = str(12 if (mode == 0 and i == 0) else i) if mode == 0 else f"{i*3:02d}"; a = i * 360 / (n if mode == 0 else 8)
            x, y = pol(cx, cy, R - 18, a); s, _ = htext(lab, x, y + 4, 10, INK, 1.1, "middle"); o.append(s)
        ha = (h % 12) * 30 + m / 2 if mode == 0 else (h * 15 + m / 4)
        for a, r_, w in ((ha, R * .5, 3.2), (m * 6 + sec / 10, R * .75, 2.2)):
            x, y = pol(cx, cy, r_, a); o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{INK}" stroke-width="{w}" stroke-linecap="round"/>')
        x, y = pol(cx, cy, R * .82, sec * 6); o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="#cf222e" stroke-width="1"/><circle cx="{cx}" cy="{cy}" r="3" fill="#cf222e"/>')
        if mode == 1: s, _ = htext("UTC", cx, cy + 34, 9, PAL[0], 1.1, "middle"); o.append(s)
    else:
        seg = {0: "abcdef", 1: "bc", 2: "abdeg", 3: "abcdg", 4: "bcfg", 5: "acdfg", 6: "acdefg", 7: "abc", 8: "abcdefg", 9: "abcdfg"}
        def digit(d, x, y, w=26, hh=46, t=5):
            r = []; on = seg[d]
            P = {"a": (x + t, y, w - 2 * t, t), "g": (x + t, y + hh / 2 - t / 2, w - 2 * t, t), "d": (x + t, y + hh - t, w - 2 * t, t),
                 "f": (x, y + t, t, hh / 2 - t * 1.2), "b": (x + w - t, y + t, t, hh / 2 - t * 1.2), "e": (x, y + hh / 2 + t * .2, t, hh / 2 - t * 1.2), "c": (x + w - t, y + hh / 2 + t * .2, t, hh / 2 - t * 1.2)}
            for k, (a, b, c, d2) in P.items(): r.append(f'<rect x="{a:.1f}" y="{b:.1f}" width="{c:.1f}" height="{d2:.1f}" rx="1.5" fill="{"#e5484d" if k in on else "#3a1f22"}"/>')
            return "".join(r)
        o.append(f'<rect x="30" y="50" width="240" height="90" rx="8" fill="#16181d"/>')
        for i, d in enumerate((1, 4, 3, 2)): o.append(digit(d, 52 + i * 42 + (14 if i >= 2 else 0), 72))
        o.append('<circle cx="146" cy="85" r="3" fill="#e5484d"/><circle cx="146" cy="107" r="3" fill="#e5484d"/>' if False else '<circle cx="150" cy="88" r="3" fill="#e5484d"/><circle cx="150" cy="108" r="3" fill="#e5484d"/>')
        s, _ = htext("14:32Z", 150, 165, 12, INK, 1.2, "middle"); o.append(s)
    return "".join(o)
tile("clock", 6, "analog 12 h", "clock style 0 · time = 14:32 UTC minutes", clock(0))
tile("clock", 6, "analog 24 h UTC", "clock style 1", clock(1))
tile("clock", 6, "7-segment", "clock style 2", clock(2))

# ---------------------------------------------------------------- weather
def wx():
    o = [ttl("wxsym: oktas, present weather, wind barbs")]
    for i in range(9):
        cx = 24 + i * 31; cy = 40; o.append(f'<circle cx="{cx}" cy="{cy}" r="10" fill="#fff" stroke="{INK}" stroke-width="1.2"/>')
        if i == 8: o.append(f'<circle cx="{cx}" cy="{cy}" r="10" fill="{INK}"/>')
        elif i in (1, 2, 3, 4, 5, 6, 7):
            a = i / 8 * 360; x0, y0 = pol(cx, cy, 10, 0); x1, y1 = pol(cx, cy, 10, a); big = 1 if a > 180 else 0
            if i == 2: o.append(f'<path d="M{cx},{cy} L{cx},{cy-10} A10,10 0 0 1 {cx+10},{cy} Z" fill="{INK}"/>')
            elif i == 4: o.append(f'<path d="M{cx},{cy} L{cx},{cy-10} A10,10 0 0 1 {cx},{cy+10} Z" fill="{INK}"/>')
            elif i == 6: o.append(f'<path d="M{cx},{cy} L{cx},{cy-10} A10,10 0 1 1 {cx-10},{cy} Z" fill="{INK}"/>')
            elif i == 1: o.append(f'<line x1="{cx}" y1="{cy-10}" x2="{cx}" y2="{cy+10}" stroke="{INK}" stroke-width="2"/>')
            elif i == 3: o.append(f'<path d="M{cx},{cy} L{cx},{cy-10} A10,10 0 0 1 {cx+10},{cy} Z M{cx},{cy+10} L{cx},{cy} L{cx+10},{cy} A10,10 0 0 1 {cx},{cy+10}Z" fill="{INK}"/>')
            elif i == 5: o.append(f'<path d="M{cx},{cy} L{cx},{cy-10} A10,10 0 1 1 {cx},{cy+10} Z" fill="{INK}" /><path d="M{cx},{cy-10} A10,10 0 0 1 {cx+10},{cy} L{cx},{cy}Z" fill="{INK}"/>')
            elif i == 7: o.append(f'<path d="M{cx},{cy-10} A10,10 0 1 1 {cx-1},{cy-10} Z" fill="{INK}"/><circle cx="{cx+1}" cy="{cy-3}" r="2.5" fill="#fff"/>')
        s, _ = htext(f"{i}/8" if i < 8 else "8/8", cx, cy + 24, 8, MUTED, 1, "middle"); o.append(s)
    # present weather glyphs: drizzle, rain, snow, thunderstorm, fog, haze
    gx = [35, 85, 135, 185, 235]
    def dots(cx, cy, n, col=PAL[0]): return "".join(f'<circle cx="{cx+(i-(n-1)/2)*9}" cy="{cy}" r="2.4" fill="{col}"/>' for i in range(n))
    o.append(dots(gx[0], 100, 2) + dots(gx[1], 100, 3, PAL[0]) )
    o.append(f'<g transform="translate({gx[2]},100)" stroke="{PAL[0]}" stroke-width="1.6"><line x1="-7" y1="0" x2="7" y2="0"/><line x1="0" y1="-7" x2="0" y2="7"/><line x1="-5" y1="-5" x2="5" y2="5"/><line x1="-5" y1="5" x2="5" y2="-5"/></g>')
    o.append(f'<path d="M{gx[3]-8},92 L{gx[3]+2},100 L{gx[3]-4},100 L{gx[3]+6},110" fill="none" stroke="#cf222e" stroke-width="2.2"/>')
    o.append(f'<g stroke="{MUTED}" stroke-width="1.6"><line x1="{gx[4]-10}" y1="94" x2="{gx[4]+10}" y2="94"/><line x1="{gx[4]-10}" y1="100" x2="{gx[4]+10}" y2="100"/><line x1="{gx[4]-10}" y1="106" x2="{gx[4]+10}" y2="106"/></g>')
    for x, t in zip(gx, ("drizzle", "rain", "snow", "thunder", "fog")): s, _ = htext(t, x, 126, 8, MUTED, 1, "middle"); o.append(s)
    # wind barbs 5, 15 (half+full), 50 kt (pennant)
    for k, (bx, kt) in enumerate(((60, 5), (150, 25), (240, 65))):
        o.append(f'<line x1="{bx}" y1="176" x2="{bx}" y2="140" stroke="{INK}" stroke-width="1.4"/><circle cx="{bx}" cy="176" r="2" fill="{INK}"/>')
        y = 140; rem = kt
        while rem >= 50: o.append(f'<polygon points="{bx},{y} {bx+12},{y+3} {bx},{y+6}" fill="{INK}"/>'); y += 7; rem -= 50
        while rem >= 10: o.append(f'<line x1="{bx}" y1="{y}" x2="{bx+12}" y2="{y-4}" stroke="{INK}" stroke-width="1.4"/>'); y += 5; rem -= 10
        if rem >= 5: o.append(f'<line x1="{bx}" y1="{y+(0 if y>140 else 4)}" x2="{bx+6}" y2="{y-2+(0 if y>140 else 4)}" stroke="{INK}" stroke-width="1.4"/>')
        s, _ = htext(f"{kt} kt", bx + 22, 160, 9, MUTED, 1); o.append(s)
    return "".join(o)
tile("wx", 8, "weather symbols", "wxsym 0–5 (WMO 4677 / oktas / barbs) · ~2 KB library row once", wx())
def stn():
    o = [ttl("stnplot: station model")]; cx, cy = 150, 90
    o.append(f'<circle cx="{cx}" cy="{cy}" r="9" fill="#fff" stroke="{INK}" stroke-width="1.4"/><path d="M{cx},{cy-9} A9,9 0 1 1 {cx-9},{cy} L{cx},{cy}Z" fill="{INK}"/>')
    ang = 180; ex, ey = pol(cx, cy, 52, ang)
    o.append(f'<line x1="{cx}" y1="{cy}" x2="{ex:.1f}" y2="{ey:.1f}" stroke="{INK}" stroke-width="1.5"/>')
    for off, ln in ((0, 14), (7, 14), (14, 7)):           # 25 kt = two full feathers + one half
        bx, by = pol(cx, cy, 52 - off, ang); fx, fy = pol(0, 0, ln, 60)
        o.append(f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx+fx:.1f}" y2="{by+fy:.1f}" stroke="{INK}" stroke-width="1.5"/>')
    for t, dx, dy in (("24", 22, -12), ("21", 22, 22), ("132", -38, -12), ("+4", -38, 22), ("10", -50, 5)):
        s_, _ = htext(t, cx + dx, cy + dy, 11, INK, 1.2, "middle"); o.append(s_)
    for i, t in enumerate(("T 24 C, Td 21 C, P 1013.2 hPa", "shown 132, tendency +4, vis 10", "wind 25 kt from 180 deg")): s_, _ = htext(t, 150, 156 + i * 10, 7.5, MUTED, 1, "middle"); o.append(s_)
    return "".join(o)
tile("wx", 9, "station plot", "stnplot · ≈10–14 B with values", stn())
def hazard():
    o = [ttl("hazard: NWS VTEC colors (phenomenon.significance)")]
    H = [("TO.W", "#ff0000"), ("SV.W", "#ffa500"), ("FF.W", "#8b0000"), ("TO.A", "#ffff00"), ("SV.A", "#ffdb58"), ("WS.W", "#ff69b4"), ("HW.W", "#daa520"), ("FW.W", "#ff1493")]
    nm = ["Tornado warn", "T-storm warn", "Flash flood", "Tornado watch", "T-storm watch", "Winter storm", "High wind", "Red flag"]
    for i, ((k, c), n) in enumerate(zip(H, nm)):
        x, y = 12 + (i % 2) * 144, 26 + (i // 2) * 38
        o.append(f'<rect x="{x}" y="{y}" width="30" height="28" fill="{c}" stroke="{INK}"/>' + (f'<path d="M{x},{y+28} L{x+30},{y}" stroke="#000" stroke-opacity=".35" stroke-width="3"/>' if k.endswith("A") else ""))
        s, _ = htext(k, x + 36, y + 11, 10, INK, 1.1); s2, _ = htext(n, x + 36, y + 23, 8, MUTED, 1); o += [s, s2]
    return "".join(o)
tile("wx", 10, "hazard colors", "PRIM hazard · library row hazard-colors-v1", hazard())

# ---------------------------------------------------------------- callout / badge / barcode
def callout():
    o = [ttl("callout: shapes 0–4")]
    for i, sh in enumerate(("rect", "rounded", "ellipse", "cloud", "pill")):
        x = 14 + (i % 3) * 96; y = 26 + (i // 3) * 76; w, h = 82, 40; tx, ty = x + 20, y + h + 20 if False else y + h + 14
        if sh == "rect": p = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#fff8c5" stroke="{INK}"/>'
        if sh == "rounded": p = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" fill="#ddf4ff" stroke="{INK}"/>'
        if sh == "ellipse": p = f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" fill="#dafbe1" stroke="{INK}"/>'
        if sh == "cloud": p = "".join(f'<circle cx="{x+14+k*18}" cy="{y+h/2+(-6 if k%2 else 4)}" r="14" fill="#fff" stroke="{INK}"/>' for k in range(4)) + "".join(f'<circle cx="{x+14+k*18}" cy="{y+h/2+(-6 if k%2 else 4)}" r="13" fill="#fff"/>' for k in range(4))
        if sh == "pill": p = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{h/2}" fill="#ffebe9" stroke="{INK}"/>'
        tail = f'<polygon points="{x+16},{y+h-1} {x+30},{y+h-1} {x+12},{y+h+14}" fill="{"#fff" if sh=="cloud" else "#fff"}" stroke="{INK}"/><line x1="{x+17}" y1="{y+h-1}" x2="{x+29}" y2="{y+h-1}" stroke="#fff" stroke-width="2"/>'
        o.append(p + tail); s, _ = htext(["QSL!", "73 W1AW", "CQ DX", "QRM", "Net 7.250"][i], x + w / 2, y + h / 2 + 4, 10, INK, 1.1, "middle"); o.append(s)
        s, _ = htext(sh, x + w / 2, y + h + 26, 8, MUTED, 1, "middle"); o.append(s)
    return "".join(o)
tile("widget", 11, "callout", "kind 11 · 40–80 B hand-drawn → parametric ≈ 10–14 B", callout())
def badge():
    o = [ttl("badge: role colors (QUILL HF style)")]
    for i, (t, role, col) in enumerate((("QUILL HF", "accent", "#1f6feb"), ("QUILL FM", "accent", "#8250df"), ("ONLINE", "ok", "#2da44e"), ("WARN", "warn", "#d29922"), ("OFFLINE", "bad", "#cf222e"), ("beta", "muted", "#6e7781"))):
        x = 14 + (i % 2) * 144; y = 28 + (i // 2) * 44
        s, w = htext(t, 0, 0, 12, "#fff", 1.5); bw = w + 38
        o.append(f'<rect x="{x}" y="{y}" width="{bw:.1f}" height="26" rx="13" fill="{col}"/><circle cx="{x+13}" cy="{y+13}" r="5" fill="#fff" fill-opacity=".9"/>')
        s, _ = htext(t, x + 26, y + 18, 12, "#fff", 1.5); o.append(s); s2, _ = htext(role, x, y + 38, 8, MUTED, 1); o.append(s2)
    return "".join(o)
tile("widget", 12, "badge", "kind 12 · ≈17 B (hand-drawn ≈130 B)", badge())
BARS = "110100100001110100011010011100110101000110001110100011011011001100100111001101100100111010011001110100111011001110110111011001001110110011100101100011101011"   # Code 128 modules for "W1AW 14.074" (python-barcode, checked)
def barcode():
    o = [ttl("barcode: Code 128 (v1 ships this one)")]; mw = 1.45; x0 = (W_ - len(BARS) * mw) / 2
    o.append('<rect x="14" y="26" width="272" height="110" fill="#fff" stroke="#c4ccd6"/>')
    for i, c in enumerate(BARS):
        if c == "1": o.append(f'<rect x="{x0+i*mw:.2f}" y="38" width="{mw+.05:.2f}" height="72" fill="#000"/>')
    s, _ = htext("W1AW 14.074", 150, 128, 11, INK, 1.2, "middle"); o.append(s)
    s, _ = htext("156 modules incl. start, checksum, stop", 150, 160, 8, MUTED, 1, "middle"); o.append(s)
    return "".join(o)
tile("widget", 13, "barcode", "kind 13 · symbology 1 (ids 2–4 reserved)", barcode())
def level():
    o = [ttl("level: styles 0–5")]
    def lab(x, y, t): s, _ = htext(t, x, y, 8, MUTED, 1, "middle"); return s
    o.append(f'<rect x="14" y="30" width="100" height="12" rx="3" fill="#eaeef2"/><rect x="14" y="30" width="68" height="12" rx="3" fill="{PAL[2]}"/>' + lab(64, 56, "progress 68 %"))
    o.append(f'<rect x="150" y="30" width="46" height="20" rx="3" fill="#fff" stroke="{INK}" stroke-width="1.4"/><rect x="196" y="35" width="4" height="10" fill="{INK}"/><rect x="153" y="33" width="22" height="14" fill="#d29922"/>' + lab(172, 66, "battery 48 %"))
    for i in range(5): o.append(f'<rect x="{235+i*10}" y="{50-i*6}" width="7" height="{4+i*6}" fill="{INK if i<3 else "#d0d7de"}"/>')
    o.append(lab(258, 66, "signal 3/5"))
    for i, c in enumerate(("#2da44e", "#d29922", "#cf222e")): o.append(f'<circle cx="{26+i*28}" cy="100" r="9" fill="{c}" fill-opacity="{1 if i==0 else .25}" stroke="{INK}"/>')
    o.append(lab(54, 122, "LED lamps"))
    o.append(f'<rect x="150" y="82" width="9" height="46" rx="4" fill="#fff" stroke="{INK}"/><rect x="152" y="104" width="5" height="22" fill="#cf222e"/><circle cx="154.5" cy="132" r="7" fill="#cf222e" stroke="{INK}"/>' + lab(154, 150, "thermometer"))
    for i in range(10): o.append(f'<rect x="{196+i*9}" y="100" width="7" height="20" fill="{ramp(i/9) if i<7 else "#e1e4e8"}"/>')
    o.append(lab(240, 135, "segmented 7/10"))
    return "".join(o)
tile("widget", 14, "level", "kind 14 · styles 0–5", level())
def sunmoon():
    o = [ttl("sunmoon: phases + day/night bar")]
    for i in range(8):
        cx = 28 + i * 35; cy = 48; f = i / 8; k = math.cos(2 * math.pi * f); rx = abs(k) * 13; lit = "#f2e9c8"; dark = "#2a2f3a"
        o.append(f'<circle cx="{cx}" cy="{cy}" r="13" fill="{dark}" stroke="#555"/>')
        half = f'M{cx},{cy-13} A13,13 0 0 {1 if f < .5 else 0} {cx},{cy+13} Z'
        if 0 < f < 1 and abs(f - .5) > 0: o.append(f'<path d="{half}" fill="{lit}"/>')
        if f == .5: o.append(f'<circle cx="{cx}" cy="{cy}" r="13" fill="{lit}"/>')
        if f not in (0, .5) and rx > .3:
            side_dark = k > 0                      # crescent: ellipse darkens the lit half; gibbous: ellipse lights the other half
            o.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx:.1f}" ry="13" fill="{dark if side_dark else lit}"/>')
    # day/night bar with sunrise 06:48 / sunset 16:32 local-like UTC 11:48/21:32
    o.append('<rect x="14" y="100" width="272" height="18" fill="#1f2a44"/>')
    sr, ss = 11 + 48 / 60, 21 + 32 / 60
    o.append(f'<rect x="{14+272*sr/24:.1f}" y="100" width="{272*(ss-sr)/24:.1f}" height="18" fill="#ffd866"/>')
    for h in range(0, 25, 6): s, _ = htext(f"{h:02d}Z", 14 + 272 * h / 24, 134, 8, MUTED, 1, "middle"); o.append(s)
    s, _ = htext("rise 11:48Z", 14 + 272 * sr / 24, 150, 8, INK, 1, "middle"); o.append(s)
    s, _ = htext("set 21:32Z", 14 + 272 * ss / 24, 162, 8, INK, 1, "middle"); o.append(s)
    return "".join(o)
tile("widget", 15, "sunmoon", "kind 15 · Meeus short forms", sunmoon())
def misc():
    o = [ttl("ticks · arctext · textbox · legend")]
    cx, cy, R = 62, 82, 40
    for i in range(41):
        a = -120 + i * 6; l = 8 if i % 5 == 0 else 4; x0, y0 = pol(cx, cy, R, a); x1, y1 = pol(cx, cy, R - l, a); o.append(f'<line x1="{x0:.1f}" y1="{y0:.1f}" x2="{x1:.1f}" y2="{y1:.1f}" stroke="{INK}" stroke-width=".9"/>')
    # arctext along arc
    txt = "W1AW  14.074  FT8"; segs = []; r = R + 18
    n = len(txt)
    for k, ch in enumerate(txt):
        a = -50 + k * (100 / (n - 1)); x, y = pol(cx, cy, r, a)
        g, _ = hshape(ch, 10, 0, 0, "start")
        d = ""
        for p, q in g:
            def rot(pt): 
                dx, dy = pt[0] - 3, pt[1] + 0; th = math.radians(a); return x + dx * math.cos(th) - dy * math.sin(th), y + dx * math.sin(th) + dy * math.cos(th)
            u, v = rot(p), rot(q); d += f"M{u[0]:.1f},{u[1]:.1f}L{v[0]:.1f},{v[1]:.1f}"
        o.append(f'<path d="{d}" stroke="{PAL[0]}" stroke-width="1.2" fill="none" stroke-linecap="round"/>')
    o.append(text(62, 150, "ticks (radial) + arctext", 8, MUTED, "middle"))
    o.append(f'<rect x="130" y="28" width="156" height="66" fill="#fff" stroke="{GRID}" stroke-dasharray="2 2"/>')
    words = "Net control: 7.250 MHz at 0100Z. Check in with call and grid.".split(); line = ""; ln = 0; y = 42
    for wd in words:
        t = (line + " " + wd).strip(); _, w = hshape(t, 9, 0, 0)
        if w > 148: s, _ = htext(line, 134, y, 9, INK, 1); o.append(s); y += 13; line = wd
        else: line = t
    s, _ = htext(line, 134, y, 9, INK, 1); o.append(s)
    o.append(text(208, 106, "textbox (greedy wrap, Hershey advances)", 7.5, MUTED, "middle"))
    for i, (nm, c) in enumerate((("FT8", PAL[0]), ("SSB", PAL[1]), ("CW", PAL[2]))):
        o.append(f'<rect x="150" y="{122+i*14}" width="12" height="8" fill="{c}"/>'); s, _ = htext(nm, 168, 130 + i * 14, 9, INK, 1); o.append(s)
    o.append(text(240, 160, "legend (3 entries)", 7.5, MUTED, "middle"))
    return "".join(o)
tile("widget", 16, "ticks · arctext · textbox · legend", "kinds 16, 20, 19, 21", misc())

# ---------------------------------------------------------------- TFX
def tfx(title, lines):
    o = [ttl(title)]
    for i, (label, fn) in enumerate(lines):
        y = 48 + i * 52; o.append(fn(150, y)); s, _ = htext(label, 150, y + 21, 7.5, MUTED, .9, "middle"); o.append(s)
    return "".join(o)
def plain(x, y, **kw): s, _ = htext("W1AW CQ DX", x, y, 22, "#111", 2.0, "middle", **kw); return s
def outline(x, y): a, _ = htext("W1AW CQ DX", x, y, 22, "#1f6feb", 6.0, "middle"); b, _ = htext("W1AW CQ DX", x, y, 22, "#fff", 2.2, "middle"); return a + b
def shadow(x, y): a, _ = htext("W1AW CQ DX", x + 2.5, y + 2.5, 22, "#8c959f", 2.2, "middle"); b, _ = htext("W1AW CQ DX", x, y, 22, "#111", 2.2, "middle"); return a + b
def halo(x, y): a, _ = htext("W1AW CQ DX", x, y, 22, "#ffd866", 7.0, "middle"); b, _ = htext("W1AW CQ DX", x, y, 22, "#1f2a44", 2.0, "middle"); return f'<rect x="20" y="{y-30}" width="260" height="42" fill="#3b6fb0" fill-opacity=".85"/>' + a.replace("#ffd866", "#ffd866") + htext("W1AW CQ DX", x, y, 22, "#1f2a44", 2.0, "middle")[0]
def spacing(x, y): s, _ = htext("W1AW CQ DX", x, y, 22, "#111", 2.0, "middle", spacing=.07); return s
def underline(x, y): s, w = htext("W1AW CQ DX", x, y, 22, "#111", 2.0, "middle"); return s + f'<line x1="{x-w/2:.1f}" x2="{x+w/2:.1f}" y1="{y+5}" y2="{y+5}" stroke="#111" stroke-width="2"/>'
def strike(x, y): s, w = htext("W1AW CQ DX", x, y, 22, "#111", 2.0, "middle"); return s + f'<line x1="{x-w/2:.1f}" x2="{x+w/2:.1f}" y1="{y-8}" y2="{y-8}" stroke="#cf222e" stroke-width="2"/>'
def slant(x, y): s, _ = htext("W1AW CQ DX", x, y, 22, "#111", 2.0, "middle", slant=.25); return s
def combo_fx(x, y):
    a, _ = htext("W1AW CQ DX", x + 2, y + 2, 22, "#8c959f", 6.5, "middle"); b, _ = htext("W1AW CQ DX", x, y, 22, "#cf222e", 6.5, "middle"); c, _ = htext("W1AW CQ DX", x, y, 22, "#fff", 2.2, "middle"); return a + b + c
tile("tfx", 0x1E, "TFX: plain · outline · shadow", "bit 0 outline 5 B · bit 1 shadow", tfx("TFX: plain · outline · shadow", [("no effect (0 B)", plain), ("outline width 3, blue (5 B)", outline), ("shadow dx 2 dy 2 grey (≈ 5 B)", shadow)]))
tile("tfx", 0x1E, "TFX: halo · spacing · line", "bits 2, 3, 4", tfx("TFX: halo · spacing · underline", [("halo r 3 (two-pass, no blur)", halo), ("spacing +1/16 unit per glyph", spacing), ("underline (b = 1)", underline)]))
tile("tfx", 0x1E, "TFX: strike · slant · combined", "bits 4, 5, 0+1", tfx("TFX: strike · slant · outline+shadow", [("strike (b = 2)", strike), ("slant +64/256 shear", slant), ("outline + shadow ≈ 10 B", combo_fx)]))

# ---------------------------------------------------------------- sheet
GR = [("scale", "Scale and grid kinds (B.4 ids 1, 2, 3, 4)"), ("gauge", "Gauges (kind 5, presets 1–9)"), ("clock", "Clocks (kind 6)"), ("wx", "Weather and hazards (kinds 8, 9, 10)"),
      ("widget", "Callout, badge, barcode, level, sunmoon, text kinds (11–16, 19–21)"), ("tfx", "Text effects (1E TFX): drawn here with the Hershey stroke font")]
COLS = 4; PAD = 14; G = 12; W = PAD * 2 + COLS * W_ + (COLS - 1) * G
body = [text(PAD, 32, "ADR 0017 §B  PRIM widgets and TFX text effects", 22, "#111", weight="bold"),
        text(PAD, 52, "Parameters in, stroked geometry out. Text is the Hershey futuram stroke font the spec uses; every colour is a theme/paint slot in the real op.", 12, "#444")]
y = 70; index = []
for gk, gt in GR:
    items = [t for t in TILES if t[0] == gk]
    body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="26" fill="#1d3557"/>' + text(PAD + 8, y + 18, gt, 14, "#fff", weight="bold")); y += 36
    for k, (g, kind, name, cap, inner) in enumerate(items):
        x = PAD + (k % COLS) * (W_ + G); yy = y + (k // COLS) * (H_ + 38)
        box = f'<rect x=".5" y=".5" width="{W_-1}" height="{H_-1}" fill="#fff" stroke="#c4ccd6"/>' + inner
        body.append(f'<g transform="translate({x},{yy})">{box}</g>' + text(x, yy + H_ + 13, name, 11, "#111", weight="bold") + text(x, yy + H_ + 25, cap, 9, "#555"))
        slug = f"prim_{g}_{len(index)+1:02d}_{name.lower().replace(' ','-').replace('·','').replace(':','').replace('--','-').replace('+','plus')}.svg"
        (HERE / "swatches" / slug).write_text(svg_doc(W_, H_, box))
        index.append(dict(file=f"swatches/{slug}", section="prim" if g != "tfx" else "tfx", group=g, kind_id=kind, name=name, note=cap))
    y += ((len(items) + COLS - 1) // COLS) * (H_ + 38) + 8
svg = svg_doc(W, y + 6, "".join(body))
(HERE / "prim-index.svg").write_text(svg); cairosvg.svg2png(bytestring=svg.encode(), write_to=str(HERE / "prim-index.png"))
(HERE / "index-prim.json").write_text(json.dumps(index, indent=1)); print("prim", W, y + 6, len(TILES))
