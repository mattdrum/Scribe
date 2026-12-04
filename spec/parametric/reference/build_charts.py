#!/usr/bin/env python3
"""ADR 0017 section A: chart index sheet (fictional / W1AW data). Output: chart-index.svg/.png + tiles in swatches/."""
import json, math, sys
from pathlib import Path
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
from charts import *
from svgkit import *

TW, TH = 300, 206
TILES = []   # (key, id, name, group, caption, inner svg)
def tile(group, tid, name, cap, inner, defs=""): TILES.append((group, tid, name, cap, inner, defs))

hrs = list(range(0, 24, 2))
# ---------------------------------------------------------------- chart kinds
def k_line():
    p = Plot(TW, TH, "line: MUF vs UTC hour (W1AW area, fictional)", ("lin", 0, 24), ("lin", 5, 30), xfmt=lambda v: f"{int(v):02d}Z",
             xticks=[0, 4, 8, 12, 16, 20, 24], xtitle="UTC", ytitle="MHz", minor=False)
    muf = [11, 10, 9, 9, 10, 14, 20, 24, 26, 27, 26, 24, 22, 19, 17, 17, 18, 19, 16, 14, 13, 12, 12, 11]
    p.line(range(24), muf, PAL[0]); p.line(range(24), [m - 5 for m in muf], PAL[1], dash="3 2"); p.legend([("MUF", PAL[0]), ("FOT", PAL[1])]); return p.svg()
tile("kinds", 1, "line", "kind 0 · tmpl 1", k_line())

def cols(group, stacked=False, pct=False, horiz=False):
    cats = ["20m", "40m", "15m", "80m", "10m"]; a = [34, 28, 17, 12, 7]; b = [21, 30, 11, 9, 4]; c = [9, 12, 6, 5, 2]
    if pct:
        tot = [x + y + z for x, y, z in zip(a, b, c)]; a, b, c = [[round(100 * v / t) for v, t in zip(s, tot)] for s in (a, b, c)]
    top = 100 if pct else (max(x + y + z for x, y, z in zip(a, b, c)) if stacked else 40)
    hi = 100 if pct else nice_range(0, top)[1]
    ttl = {"": "column: clustered", "s": "column: stacked", "p": "column: 100 % stacked"}[("p" if pct else "s" if stacked else "")]
    if horiz: ttl = "bar: horizontal (column + flag)"
    p = Plot(TW, TH, ttl, ("lin", 0, 5) if not horiz else ("lin", 0, hi), ("lin", 0, hi) if not horiz else ("lin", 0, 5),
             xfmt=(lambda v: "") if not horiz else si, yfmt=si if not horiz else (lambda v: ""), ytitle="QSOs" if not horiz else "", xtitle="")
    n = 5; 
    if not horiz:
        gw = (p.x1 - p.x0) / n
        for i in range(n):
            p.o.append(text(p.x0 + (i + .5) * gw, p.y1 + 10, cats[i], 7.5, MUTED, "middle"))
            if stacked or pct:
                y0 = 0
                for s, col in zip((a, b, c), PAL):
                    h = s[i]; p.o.append(f'<rect x="{p.x0+i*gw+gw*.2:.1f}" y="{p.Y(y0+h):.1f}" width="{gw*.6:.1f}" height="{p.Y(y0)-p.Y(y0+h):.1f}" fill="{col}"/>'); y0 += h
            else:
                for j, (s, col) in enumerate(zip((a, b, c), PAL)):
                    bw = gw * .7 / 3; p.o.append(f'<rect x="{p.x0+i*gw+gw*.15+j*bw:.1f}" y="{p.Y(s[i]):.1f}" width="{bw-1:.1f}" height="{p.Y(0)-p.Y(s[i]):.1f}" fill="{col}"/>')
    else:
        gh = (p.y1 - p.y0) / n
        for i in range(n):
            p.o.append(text(p.x0 - 3, p.y0 + (i + .5) * gh + 2.5, cats[i], 7.5, MUTED, "end"))
            for j, (s, col) in enumerate(zip((a, b, c), PAL)):
                bh = gh * .7 / 3; p.o.append(f'<rect x="{p.x0}" y="{p.y0+i*gh+gh*.15+j*bh:.1f}" width="{p.X(s[i])-p.x0:.1f}" height="{bh-1:.1f}" fill="{col}"/>')
    p.legend([("SSB", PAL[0]), ("CW", PAL[1]), ("FT8", PAL[2])], x=p.x1 - 110, y=19); return p.svg()
tile("kinds", 2, "column clustered", "kind 1 · tmpl 2", cols("k"))
tile("kinds", 2, "column stacked", "kind 1 · group 1", cols("k", stacked=True))
tile("kinds", 2, "column 100 %", "kind 1 · group 2", cols("k", pct=True))
tile("kinds", 3, "bar (horizontal)", "kind 1 + horiz flag · tmpl 3", cols("k", horiz=True))

def k_area():
    p = Plot(TW, TH, "area", ("lin", 0, 12), ("lin", 0, 60), xticks=[0, 3, 6, 9, 12], yticks=[0, 20, 40, 60], xtitle="month", ytitle="QSOs")
    d = [8, 12, 18, 25, 31, 36, 33, 40, 44, 47, 52, 58]; p.line(range(1, 13), d, PAL[0], area=True)
    p.line(range(1, 13), [x * .6 for x in d], PAL[1], area=True); return p.svg()
tile("kinds", 4, "area", "kind 2 · tmpl 4", k_area())

def k_scatter():
    p = Plot(TW, TH, "scatter + trend (least squares)", ("lin", 0, 100), ("lin", 0, 60), xtitle="distance, 100 km", ytitle="SNR dB", xticks=[0, 20, 40, 60, 80, 100])
    xs = [8 + 9 * i for i in range(11)]; ys = [50 - .38 * x + (hasher(i * 7 + 3) - .5) * 14 for i, x in enumerate(xs)]
    n = len(xs); mx = sum(xs) / n; my = sum(ys) / n; m = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs); b = my - m * mx
    p.dots(xs, ys, PAL[0], 2.6); p.line([0, 100], [b, b + 100 * m], PAL[4], 1.1, dash="4 2"); p.o.append(text(p.x1 - 3, p.y0 + 10, "y = −0.38x + 50", 7.5, PAL[4], "end")); return p.svg()
tile("kinds", 5, "scatter + trend", "kind 3 · tmpl 5", k_scatter())

def k_bubble():
    p = Plot(TW, TH, "bubble (third series = area)", ("lin", 0, 60), ("lin", 0, 40), xtitle="power W", ytitle="range km", xticks=[0, 20, 40, 60], yticks=[0, 10, 20, 30, 40])
    for i, (x, y, z) in enumerate([(5, 6, 3), (15, 14, 8), (25, 22, 12), (40, 27, 20), (50, 35, 30)]):
        p.o.append(f'<circle cx="{p.X(x):.1f}" cy="{p.Y(y):.1f}" r="{math.sqrt(z)*2.4:.1f}" fill="{PAL[i%6]}" fill-opacity=".55" stroke="{PAL[i%6]}"/>')
    return p.svg()
tile("kinds", 15, "bubble", "kind 4 · tmpl 15", k_bubble())

def pie(donut=False, vals=None, labs=None, title="pie", center=None):
    vals = vals or [41, 27, 17, 10, 5]; labs = labs or ["NA", "EU", "AS", "SA", "OC"]
    tot = sum(vals); raw = [100 * v / tot for v in vals]; fl = [int(r) for r in raw]
    rem = 100 - sum(fl)
    for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - fl[i]))[:rem]: fl[i] += 1     # largest remainder
    o = [text(TW / 2, 12, title, 10, INK, "middle", "bold")]
    cx, cy, R = 105, 108, 72; a0 = -math.pi / 2
    for i, v in enumerate(vals):
        a1 = a0 + 2 * math.pi * v / tot; big = 1 if a1 - a0 > math.pi else 0
        x0, y0, x1, y1 = cx + R * math.cos(a0), cy + R * math.sin(a0), cx + R * math.cos(a1), cy + R * math.sin(a1)
        o.append(f'<path d="M{cx},{cy} L{x0:.1f},{y0:.1f} A{R},{R} 0 {big} 1 {x1:.1f},{y1:.1f} Z" fill="{PAL[i%6]}" stroke="#fff" stroke-width="1"/>')
        am = (a0 + a1) / 2; rr = R * (.75 if donut else .62)
        (o.append(text(cx + rr * math.cos(am), cy + rr * math.sin(am) + 3, f"{fl[i]}%", 8, "#fff", "middle", "bold")) if fl[i] >= 6 else None); a0 = a1
    if donut:
        o.append(f'<circle cx="{cx}" cy="{cy}" r="{R*.5}" fill="#fff"/>' + text(cx, cy - 1, center or str(tot), 12, INK, "middle", "bold") + text(cx, cy + 10, "QSOs", 7.5, MUTED, "middle"))
    for i, l in enumerate(labs): o.append(f'<rect x="210" y="{62+i*16}" width="9" height="9" fill="{PAL[i%6]}"/>' + text(224, 70 + i * 16, f"{l}  {vals[i]}", 8.5, INK))
    return "".join(o)
tile("kinds", 6, "pie (largest-remainder %)", "kind 5 · tmpl 6", pie(title="pie: QSOs by continent"))
tile("kinds", 7, "donut (centre total)", "kind 6 · tmpl 7", pie(True, [120, 61, 33, 18], ["FT8", "SSB", "CW", "RTTY"], "donut: QSOs by mode"))

def k_hist():
    p = Plot(TW, TH, "histogram (ceil log2 n + 1 bins)", ("lin", -24, 12), ("lin", 0, 20), xticks=[-24, -18, -12, -6, 0, 6, 12], xtitle="decode SNR dB", ytitle="count")
    vals = [-23 + (hasher(i) + hasher(i + 99) + hasher(i + 5)) * 11 for i in range(60)]
    nb = math.ceil(math.log2(len(vals))) + 1; lo, hi = min(vals), max(vals); w = (hi - lo) / nb
    cnt = [0] * nb
    for v in vals: cnt[min(nb - 1, int((v - lo) / w))] += 1
    for i, c in enumerate(cnt): p.o.append(f'<rect x="{p.X(lo+i*w):.1f}" y="{p.Y(c):.1f}" width="{p.X(lo+w)-p.X(lo)-1:.1f}" height="{p.Y(0)-p.Y(c):.1f}" fill="{PAL[0]}"/>')
    return p.svg()
tile("kinds", 8, "histogram", "kind 7 · tmpl 8", k_hist())

def k_box():
    p = Plot(TW, TH, "box and whisker (R-7 quartiles, 1.5 IQR)", ("lin", 0, 4), ("lin", 0, 60), xfmt=lambda v: "", yticks=[0, 20, 40, 60], ytitle="km/QSO")
    sets = [("160m", [4, 6, 9, 12, 14, 17, 22, 55]), ("40m", [8, 12, 15, 19, 24, 28, 31, 33]), ("20m", [14, 20, 26, 30, 35, 41, 44, 47]), ("10m", [20, 24, 25, 27, 29, 31, 33, 36])]
    for i, (nm, d) in enumerate(sets):
        d = sorted(d); q = lambda f: d[int((len(d) - 1) * f)] + ((len(d) - 1) * f % 1) * (d[min(int((len(d) - 1) * f) + 1, len(d) - 1)] - d[int((len(d) - 1) * f)])
        q1, md, q3 = q(.25), q(.5), q(.75); iqr = q3 - q1
        lo = min(v for v in d if v >= q1 - 1.5 * iqr); hi = max(v for v in d if v <= q3 + 1.5 * iqr); x = i + .5; bw = (p.X(1) - p.X(0)) * .5
        p.o.append(f'<line x1="{p.X(x):.1f}" x2="{p.X(x):.1f}" y1="{p.Y(lo):.1f}" y2="{p.Y(hi):.1f}" stroke="{INK}"/>')
        p.o.append(f'<rect x="{p.X(x)-bw/2:.1f}" y="{p.Y(q3):.1f}" width="{bw:.1f}" height="{p.Y(q1)-p.Y(q3):.1f}" fill="{PAL[i%6]}" fill-opacity=".5" stroke="{INK}"/>')
        p.o.append(f'<line x1="{p.X(x)-bw/2:.1f}" x2="{p.X(x)+bw/2:.1f}" y1="{p.Y(md):.1f}" y2="{p.Y(md):.1f}" stroke="{INK}" stroke-width="1.6"/>')
        for v in d:
            if v < lo or v > hi: p.o.append(f'<circle cx="{p.X(x):.1f}" cy="{p.Y(v):.1f}" r="2" fill="none" stroke="{INK}"/>')
        p.o.append(text(p.X(x), p.y1 + 10, nm, 7.5, MUTED, "middle"))
    return p.svg()
tile("kinds", 9, "box", "kind 8 · tmpl 9", k_box())

def radar_svg(title="radar"):
    o = [text(TW / 2, 12, title, 10, INK, "middle", "bold")]; cx, cy, R = 150, 112, 70
    ax = ["RX", "TX", "Noise", "Audio", "ATU", "Power"]; d = [[.8, .6, .7, .9, .5, .7], [.5, .8, .4, .6, .9, .5]]
    for k in (.25, .5, .75, 1):
        o.append("<polygon points='" + " ".join(f"{cx+R*k*math.sin(2*math.pi*i/6):.1f},{cy-R*k*math.cos(2*math.pi*i/6):.1f}" for i in range(6)) + f"' fill='none' stroke='{GRID}' stroke-width='.7'/>")
    for i, a in enumerate(ax):
        x, y = cx + R * math.sin(2 * math.pi * i / 6), cy - R * math.cos(2 * math.pi * i / 6)
        o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width=".7"/>' + text(cx + (R + 12) * math.sin(2 * math.pi * i / 6), cy - (R + 9) * math.cos(2 * math.pi * i / 6) + 3, a, 8, MUTED, "middle"))
    for j, s in enumerate(d):
        o.append("<polygon points='" + " ".join(f"{cx+R*v*math.sin(2*math.pi*i/6):.1f},{cy-R*v*math.cos(2*math.pi*i/6):.1f}" for i, v in enumerate(s)) + f"' fill='{PAL[j]}' fill-opacity='.25' stroke='{PAL[j]}' stroke-width='1.3'/>")
    return "".join(o)
tile("kinds", 10, "radar", "kind 9 · tmpl 10", radar_svg("radar: rig comparison"))

def polar(title, el=False, rings=(-10, -20, -30, -40), fn=None, rmin=-40):
    o = [text(TW / 2, 12, title, 10, INK, "middle", "bold")]; cx, cy, R = 150, 114 if not el else 160, 80 if not el else 120
    sweep = range(0, 360, 3) if not el else range(-90, 91, 2)
    for i, rg in enumerate((0,) + tuple(rings)):
        r = R * (rg - rmin) / (0 - rmin)
        if el: o.append(f'<path d="M{cx-r:.1f},{cy} A{r:.1f},{r:.1f} 0 0 1 {cx+r:.1f},{cy}" fill="none" stroke="{GRID}" stroke-width=".7"/>')
        else: o.append(f'<circle cx="{cx}" cy="{cy}" r="{r:.1f}" fill="none" stroke="{GRID}" stroke-width=".7"' + (' stroke-dasharray="3 2"' if False else "") + "/>")
        if rg: o.append(text(cx + 2, cy - r + (8 if not el else 8), f"{rg}", 6.5, MUTED))
    r3 = R * (-3 - rmin) / (0 - rmin)
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{r3:.1f}" fill="none" stroke="{PAL[4]}" stroke-width=".8" stroke-dasharray="3 2"/>' if not el else
             f'<path d="M{cx-r3:.1f},{cy} A{r3:.1f},{r3:.1f} 0 0 1 {cx+r3:.1f},{cy}" fill="none" stroke="{PAL[4]}" stroke-width=".8" stroke-dasharray="3 2"/>')
    if not el:
        for a in range(0, 360, 30):
            x, y = cx + R * math.sin(math.radians(a)), cy - R * math.cos(math.radians(a))
            o.append(f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{GRID}" stroke-width=".5"/>' + text(cx + (R + 9) * math.sin(math.radians(a)), cy - (R + 9) * math.cos(math.radians(a)) + 3, f"{a}°", 7, MUTED, "middle"))
    pts = []
    for a in sweep:
        g = fn(a); g = max(rmin, g); r = R * (g - rmin) / (0 - rmin); th = math.radians(a)
        pts.append((cx + r * math.sin(th), cy - r * math.cos(th)))
    o.append("<polygon points='" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f"' fill='{PAL[0]}' fill-opacity='.2' stroke='{PAL[0]}' stroke-width='1.4'/>" if not el else
             "<polyline points='" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f"' fill='{PAL[0]}' fill-opacity='.2' stroke='{PAL[0]}' stroke-width='1.4'/>")
    if el: o.append(f'<line x1="{cx-R}" x2="{cx+R}" y1="{cy}" y2="{cy}" stroke="{INK}" stroke-width=".8"/>' + text(cx, cy + 12, "horizon", 7, MUTED, "middle"))
    return "".join(o)
yagi = lambda a: 20 * math.log10(max(1e-3, abs(.5 + .5 * math.cos(math.radians(a))) ** 1.6 + .015 * (1 + math.cos(math.radians(3 * a)))))
tile("kinds", 10, "polar (pattern)", "kind 10 (generic polar)", polar("polar: 3-element Yagi azimuth", fn=yagi))

def waterfall():
    p = Plot(TW, TH, "bridge (waterfall): month-over-month QSOs", ("lin", 0, 6), ("lin", 0, 400), xfmt=lambda v: "", yticks=[0, 100, 200, 300, 400])
    items = [("Jan", 220, "t"), ("DX", 90, "u"), ("Contest", 70, "u"), ("Rain", -60, "d"), ("QRM", -40, "d"), ("Dec", 280, "t")]
    run = 0; w = (p.X(1) - p.X(0)) * .62
    for i, (nm, v, k) in enumerate(items):
        if k == "t": a, b, col = 0, v, "#6e7781"; run = v
        else: a, b = run, run + v; col = "#2da44e" if v > 0 else "#cf222e"; run += v
        lo, hi = min(a, b), max(a, b)
        p.o.append(f'<rect x="{p.X(i+.5)-w/2:.1f}" y="{p.Y(hi):.1f}" width="{w:.1f}" height="{p.Y(lo)-p.Y(hi):.1f}" fill="{col}"/>')
        p.o.append(text(p.X(i + .5), p.y1 + 10, nm, 7.5, MUTED, "middle")); p.o.append(text(p.X(i + .5), p.Y(hi) - 2, f"{v:+d}" if k != "t" else str(v), 7.5, INK, "middle"))
    return p.svg()
tile("kinds", 11, "bridge (waterfall)", "kind 11 · tmpl 11", waterfall())

def heatmap_basic():
    p = Plot(TW, TH, "heatmap: calendar-style grid", ("lin", 0, 7), ("lin", 0, 5), xfmt=lambda v: "", yfmt=lambda v: "")
    heat(p, 5, 7, lambda r, c: 1 + 14 * hasher(r * 31 + c * 7 + 5), labels_r=[f"wk {i+1}" for i in range(5)], labels_c=[(i, d) for i, d in enumerate("MTWTFSS")], vmax=15, numbers=True)
    return p.svg()
tile("kinds", 12, "heatmap", "kind 12 · tmpl 12", heatmap_basic())

def spark():
    o = [text(TW / 2, 12, "sparkline (no axes; min / max / last)", 10, INK, "middle", "bold")]
    for r, (nm, d) in enumerate([("RX noise", [4, 5, 3, 6, 8, 5, 4, 9, 7, 6, 8, 5]), ("SFI", [98, 101, 104, 110, 118, 121, 119, 125, 130, 128, 133, 131]), ("Batt V", [13.8, 13.7, 13.7, 13.5, 13.4, 13.3, 13.2, 13.1, 13.1, 12.9, 12.8, 12.7])]):
        y0 = 30 + r * 54; lo, hi = min(d), max(d)
        pts = [(70 + i * (200 / 11), y0 + 36 - 32 * (v - lo) / (hi - lo)) for i, v in enumerate(d)]
        o.append(text(10, y0 + 22, nm, 9, INK) + "<polyline points='" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f"' fill='none' stroke='{PAL[r]}' stroke-width='1.5'/>")
        for i, c in ((d.index(lo), PAL[4]), (d.index(hi), PAL[2]), (11, PAL[0])): o.append(f'<circle cx="{pts[i][0]:.1f}" cy="{pts[i][1]:.1f}" r="2.8" fill="{c}"/>')
        o.append(text(290, y0 + 22, str(d[-1]), 9, INK, "end", "bold"))
    return "".join(o)
tile("kinds", 13, "sparkline", "kind 13 · tmpl 13", spark())

def combo():
    p = Plot(TW, TH, "combo: column + line, secondary axis", ("lin", 0, 6), ("lin", 0, 100), xfmt=lambda v: "", yticks=[0, 25, 50, 75, 100], ytitle="QSOs/h", pad=(40, 24, 40, 28))
    q = [40, 62, 85, 70, 55, 30]; cum = [40, 102, 187, 257, 312, 342]
    w = (p.X(1) - p.X(0)) * .6
    for i, v in enumerate(q):
        p.o.append(f'<rect x="{p.X(i+.5)-w/2:.1f}" y="{p.Y(v):.1f}" width="{w:.1f}" height="{p.Y(0)-p.Y(v):.1f}" fill="{PAL[0]}" fill-opacity=".8"/>' + text(p.X(i + .5), p.y1 + 10, f"{i*4:02d}Z", 7.5, MUTED, "middle"))
    pts = " ".join(f"{p.X(i+.5):.1f},{p.y1-(p.y1-p.y0)*c/400:.1f}" for i, c in enumerate(cum))
    p.o.append(f"<polyline points='{pts}' fill='none' stroke='{PAL[1]}' stroke-width='1.6'/>")
    for k in range(0, 5): p.o.append(text(p.x1 + 3, p.y1 - (p.y1 - p.y0) * k / 4 + 2.7, str(k * 100), 7.5, PAL[1]))
    p.legend([("per hour", PAL[0]), ("cumulative", PAL[1])]); return p.svg()
tile("kinds", 14, "combo (2nd axis)", "kind 14 · tmpl 14", combo())

def spectro(title="spectrogram: 14.074 MHz FT8 slice (fictional)"):
    p = Plot(TW, TH, title, ("lin", 0, 3000), ("lin", 0, 60), xfmt=lambda v: f"{int(v)}", xticks=[0, 500, 1000, 1500, 2000, 2500, 3000], yticks=[0, 15, 30, 45, 60], xtitle="audio Hz", ytitle="s", grid=False)
    def f(r, c):
        v = 0.12 + .12 * hasher(r * 97 + c * 13)
        for k, fc in enumerate((9, 14, 22, 30, 38)):
            if abs(c - fc) < 3 and (r // 15) % 2 == (k % 2) + 0 : v += .75 * (1 - abs(c - fc) / 3) * (.5 + .5 * hasher(r * 5 + k))
        return v
    heat(p, 24, 48, f, kind="seq2", vmax=1.0); p.axes("", ""); return p.svg()
tile("kinds", 15, "spectrogram", "kind 15 · tmpl 24", spectro())

def smith():
    o = [text(TW / 2, 12, "Smith chart, Z0 50 Ω, 3.5–4.0 MHz sweep", 10, INK, "middle", "bold")]
    cx, cy, R = 150, 112, 84
    o.append(f'<defs><clipPath id="sm"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath></defs><circle cx="{cx}" cy="{cy}" r="{R}" fill="#fff" stroke="#8c959f"/>')
    o.append(f'<line x1="{cx-R}" x2="{cx+R}" y1="{cy}" y2="{cy}" stroke="{GRID}"/><g clip-path="url(#sm)" fill="none" stroke="{GRID}" stroke-width=".8">')
    for r in (.2, .5, 1, 2, 5): o.append(f'<circle cx="{cx+R*r/(1+r):.1f}" cy="{cy}" r="{R/(1+r):.1f}"/>')
    for x in (.2, .5, 1, 2, 5):
        for s in (1, -1): o.append(f'<circle cx="{cx+R:.1f}" cy="{cy-s*R/x:.1f}" r="{R/x:.1f}"/>')
    o.append("</g>")
    for r in (.2, .5, 1, 2, 5): o.append(text(cx - R + 2 * R * (r / (1 + r)) - R / (1 + r) * 0 + (-R / (1 + r)) + R / (1 + r) * 0 + 0, cy + 9, "", 1))
    for r in (.2, 1, 5): o.append(text(cx + R * (r - 1) / (r + 1) - 1, cy + 8, f"{r:g}", 6.5, MUTED, "end"))
    pts = []
    for i in range(21):
        t = i / 20; z = complex(.55 + .9 * t * t + .3 * math.sin(6 * t), -1.2 + 2.3 * t)
        g = (z - 1) / (z + 1); pts.append((cx + R * g.real, cy - R * g.imag))
    o.append("<polyline points='" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f"' fill='none' stroke='{PAL[0]}' stroke-width='1.6'/>")
    o.append(f'<circle cx="{pts[0][0]:.1f}" cy="{pts[0][1]:.1f}" r="2.6" fill="{PAL[2]}"/><circle cx="{pts[-1][0]:.1f}" cy="{pts[-1][1]:.1f}" r="2.6" fill="{PAL[4]}"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{R*1/3:.1f}" fill="none" stroke="{PAL[4]}" stroke-width=".8" stroke-dasharray="3 2"/>' + text(cx + R * .36, cy - R * .3, "SWR 2:1", 7, PAL[4]))
    o.append(text(10, 200, "3.500", 7.5, PAL[2]) + text(290, 200, "4.000 MHz", 7.5, PAL[4], "end"))
    return "".join(o)
tile("kinds", 16, "smith", "kind 16 · tmpl 19", smith())

# ---------------------------------------------------------------- axis gallery
def ax_lin():
    p = Plot(TW, TH, "axis: linear, auto ticks (1/2/5 × 10ⁿ)", ("lin", 0, 50), ("lin", 0, 250), minor=False, xtitle="x", ytitle="y")
    p.line(range(0, 51, 5), [3, 9, 20, 41, 66, 88, 120, 155, 187, 221, 247], PAL[0]); return p.svg()
tile("axes", 0, "linear", "AXIS scale 0", ax_lin())
def ax_semi():
    p = Plot(TW, TH, "axis: semi-log (y log10, minors 2–9)", ("lin", 0, 30), ("log", 1, 1000), minor=True, xtitle="MHz", ytitle="ohms")
    p.line(range(0, 31, 2), [900, 480, 260, 150, 85, 45, 28, 16, 11, 7, 5, 3.4, 2.6, 2, 1.7, 1.4], PAL[0]); return p.svg()
tile("axes", 0, "semi-log", "AXIS scale 1 (y)", ax_semi())
def ax_loglog():
    p = Plot(TW, TH, "axis: log-log, decade labels", ("log", 1, 1000), ("log", .01, 100), minor=True, xtitle="kHz", ytitle="loss dB/100 m", xfmt=lambda v: si(v), yfmt=lambda v: ("%g" % v))
    xs = [1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]; p.line(xs, [.011 * x ** .8 + .02 for x in xs], PAL[1]); p.line(xs, [.06 * x ** .55 for x in xs], PAL[0]); return p.svg()
tile("axes", 0, "log-log", "AXIS scale 1 (x and y)", ax_loglog())
def ax_log2():
    p = Plot(TW, TH, "axis: log2 octaves (frequency response)", ("log2", 100, 6400), ("lin", -30, 6), yticks=[-30, -24, -18, -12, -6, 0, 6], xtitle="Hz", ytitle="dB", xfmt=lambda v: f"{int(v)}")
    xs = [100 * 2 ** (i / 4) for i in range(25)]
    def resp(x): return -10 * math.log10(1 + (x / 3000) ** 4) - 10 * math.log10(1 + (200 / x) ** 4) + 3 * math.exp(-(math.log2(x / 800)) ** 2)
    p.line(xs, [resp(x) for x in xs], PAL[2]); return p.svg()
tile("axes", 0, "log2", "AXIS scale 2", ax_log2())
def ax_fmt():
    o = [text(TW / 2, 12, "label formats (ADR 0013 type ids)", 10, INK, "middle", "bold")]
    rows = [("9 freq  (auto prefix)", "14.074 MHz · 7.150 MHz · 850 kHz"), ("4 utc time", "14:32Z · 06:05Z"), ("3 date", "2026-11-28 · 28 Nov"), ("5 band", "160m 80m 40m 20m 10m"),
            ("8 snr", "−12 dB · +3 dB"), ("16 latlon", "41°42′51″N  72°43′40″W (W1AW)"), ("2 grid", "FN31pr"), ("57 percent", "85 %"), ("42 temp", "−4.5 °C"), ("44 pressure", "1013.2 hPa")]
    for i, (a, b) in enumerate(rows):
        y = 30 + i * 17; o.append(f'<rect x="8" y="{y-11}" width="284" height="15" fill="{"#f6f8fa" if i%2==0 else "#fff"}"/>' + text(12, y, a, 8, MUTED) + text(120, y, b, 8.5, INK))
    return "".join(o)
tile("axes", 0, "label formats", "AXIS format", ax_fmt())

# ---------------------------------------------------------------- radio templates
def t_swr():
    f = [3.5 + .025 * i for i in range(21)]; swr = [1 + 2.2 * ((x - 3.82) / .32) ** 2 + .15 * math.sin(14 * x) for x in f]
    p = Plot(TW, TH, "SWR sweep 3.500–4.000 MHz", ("lin", 3.5, 4.0), ("log", 1, 10), xticks=[3.5, 3.6, 3.7, 3.8, 3.9, 4.0], yticks=[1, 1.5, 2, 3, 5, 10], xfmt=lambda v: f"{v:.2f}", yfmt=lambda v: "%g" % v, xtitle="MHz", ytitle="SWR")
    p.hline(2.0, label="2:1"); p.hline(1.5, PAL[1], label="1.5:1"); p.line(f, swr, PAL[0]); return p.svg()
tile("radio", 16, "swr-sweep", "tmpl 16", t_swr())
def t_z():
    f = [3.5 + .025 * i for i in range(21)]; r = [38 + 70 * ((x - 3.55) / .45) ** 2 for x in f]; xr = [-60 + 130 * (x - 3.5) / .5 for x in f]
    p = Plot(TW, TH, "z-sweep: R and X (two axes)", ("lin", 3.5, 4.0), ("lin", -80, 160), xticks=[3.5, 3.6, 3.7, 3.8, 3.9, 4.0], yticks=[-80, -40, 0, 40, 80, 120, 160], xfmt=lambda v: f"{v:.1f}", xtitle="MHz", ytitle="Ω")
    p.hline(0, "#8c959f", "", ""); p.line(f, r, PAL[0]); p.line(f, xr, PAL[1]); p.legend([("R", PAL[0]), ("X", PAL[1])]); return p.svg()
tile("radio", 17, "z-sweep", "tmpl 17", t_z())
def t_rl():
    f = [3.5 + .025 * i for i in range(21)]; swr = [1 + 2.2 * ((x - 3.82) / .32) ** 2 for x in f]
    rl = [-20 * math.log10((s + 1) / (s - 1)) if s > 1.001 else -40 for s in swr]
    p = Plot(TW, TH, "return-loss (inverted, −10 dB mark)", ("lin", 3.5, 4.0), ("lin", -40, 0), yticks=[-40, -30, -20, -10, 0], xticks=[3.5, 3.6, 3.7, 3.8, 3.9, 4.0], xfmt=lambda v: f"{v:.1f}", xtitle="MHz", ytitle="dB")
    p.hline(-10, label="−10 dB"); p.line(f, rl, PAL[0], area=False); return p.svg()
tile("radio", 18, "return-loss", "tmpl 18", t_rl())
tile("radio", 19, "smith (template)", "tmpl 19 · grid + labels generated", smith())
tile("radio", 20, "antenna-az", "tmpl 20", polar("antenna-az: 3-el Yagi, beam 40°, −3 dB dashed", fn=lambda a: yagi(a - 40)))
tile("radio", 21, "antenna-el", "tmpl 21", polar("antenna-el: dipole λ/2 high, elevation 0–90°", el=True,
     fn=lambda a: 20 * math.log10(max(.01, abs(math.sin(math.pi * math.sin(math.radians(90 - abs(a)))))))))

def t_prop():
    bands = ["160", "80", "40", "30", "20", "17", "15", "12", "10"]; peak = [3, 3, 6, 10, 14, 15, 15, 16, 16]; wid = [4.5, 5, 6, 7, 6.5, 6, 5, 4.5, 3.5]
    p = Plot(TW, TH, "prop-heatmap: bands × UTC hour (reliability)", ("lin", 0, 24), ("lin", 0, 9), xfmt=lambda v: "", yfmt=lambda v: "")
    def f(r, c):
        d = min(abs(c + .5 - peak[8 - r]), 24 - abs(c + .5 - peak[8 - r])); return max(0, 100 * math.exp(-(d / wid[8 - r]) ** 2))
    heat(p, 9, 24, f, labels_r=[b + "m" for b in reversed(bands)], labels_c=[(h, f"{h:02d}") for h in range(0, 24, 4)], vmax=100)
    return p.svg()
tile("radio", 22, "prop-heatmap", "tmpl 22 · PACK 4 ≈ 100 B", t_prop())
def t_spec():
    p = Plot(TW, TH, "spectrum (area, dBm)", ("lin", 14.0, 14.35), ("lin", -120, -40), xticks=[14.0, 14.1, 14.2, 14.3], yticks=[-120, -100, -80, -60, -40], xfmt=lambda v: f"{v:.2f}", xtitle="MHz", ytitle="dBm")
    xs = [14.0 + .0035 * i for i in range(101)]; ys = [-108 + 6 * hasher(i) + sum(52 * math.exp(-((x - c) / .003) ** 2) * k for c, k in ((14.074, 1), (14.0745, .6), (14.2, .5), (14.285, .75))) for i, x in enumerate(xs)]
    p.line(xs, ys, PAL[0], area=True); return p.svg()
tile("radio", 23, "spectrum", "tmpl 23", t_spec())
tile("radio", 24, "spectrogram (template)", "tmpl 24 · PACK 4, ramp 1", spectro("spectrogram (waterfall display)"))
def t_solar():
    p = Plot(TW, TH, "solar-flux: SFI, A-index, K-index strip", ("lin", 0, 14), ("lin", 60, 180), xticks=[0, 7, 14], xfmt=lambda v: f"11-{int(14+v):02d}" if v < 14 else "11-28", yticks=[60, 100, 140, 180], ytitle="SFI", pad=(40, 24, 40, 40))
    sfi = [128, 131, 135, 140, 147, 152, 149, 143, 138, 142, 150, 158, 161, 156]; a = [6, 5, 8, 14, 22, 10, 7, 6, 4, 9, 12, 7, 5, 6]
    w = (p.X(1) - p.X(0)) * .5
    for i, v in enumerate(a): p.o.append(f'<rect x="{p.X(i+.5)-w/2:.1f}" y="{p.y1-(p.y1-p.y0)*v/60:.1f}" width="{w:.1f}" height="{(p.y1-p.y0)*v/60:.1f}" fill="{PAL[1]}" fill-opacity=".5"/>')
    p.line([i + .5 for i in range(14)], sfi, PAL[0], 1.6)
    for i in range(14):
        k = [2, 2, 3, 3, 5, 3, 2, 2, 1, 2, 3, 2, 2, 2][i]; p.o.append(f'<rect x="{p.X(i):.1f}" y="{p.y1+16}" width="{p.X(1)-p.X(0)-1:.1f}" height="7" fill="{ramp(k/9)}"/>')
    p.o.append(text(p.x1 + 3, p.y1 + 22, "K", 7.5, MUTED)); p.o.append(text(p.x1 + 3, p.y0 + 8, "A", 7.5, PAL[1])); return p.svg()
tile("radio", 25, "solar-flux", "tmpl 25", t_solar())
def t_k():
    p = Plot(TW, TH, "k-index (green → red)", ("lin", 0, 12), ("lin", 0, 9), yticks=[0, 3, 6, 9], xfmt=lambda v: f"{int(v*3):02d}", xticks=[0, 4, 8, 12], xtitle="UTC hour (3 h)")
    for i, k in enumerate([2, 1, 3, 4, 5, 3, 2, 1, 2, 3, 6, 4]):
        col = "#2da44e" if k < 4 else "#d29922" if k < 5 else "#cf222e"; p.o.append(f'<rect x="{p.X(i)+2:.1f}" y="{p.Y(k):.1f}" width="{p.X(1)-p.X(0)-4:.1f}" height="{p.Y(0)-p.Y(k):.1f}" fill="{col}"/>')
    return p.svg()
tile("radio", 26, "k-index", "tmpl 26", t_k())
tile("radio", 27, "contest-rate", "tmpl 27", combo().replace("combo: column + line, secondary axis", "contest-rate: QSOs/h + cumulative"))
def t_snr():
    p = Plot(TW, TH, "snr-time: decode SNR over UTC time", ("lin", 0, 24), ("lin", -30, 10), xticks=[0, 4, 8, 12, 16, 20, 24], yticks=[-30, -20, -10, 0, 10], xfmt=lambda v: f"{int(v):02d}Z", ytitle="dB")
    p.hline(-20, label="decode threshold"); p.line(range(0, 25), [-18 + 12 * math.sin((i - 8) / 24 * 2 * math.pi * 1.2) + 6 * (hasher(i + 3) - .5) for i in range(25)], PAL[0]); return p.svg()
tile("radio", 28, "snr-time", "tmpl 28", t_snr())
def t_muf():
    return k_line().replace("line: MUF vs UTC hour (W1AW area, fictional)", "muf-curve: MUF vs UTC hour")
tile("radio", 29, "muf-curve", "tmpl 29 · 10 B + 21 B data", t_muf())
def t_tel():
    p = Plot(TW, TH, "telemetry: up to 4 series", ("lin", 0, 60), ("lin", 0, 20), xticks=[0, 15, 30, 45, 60], yticks=[0, 5, 10, 15, 20], xtitle="min", ytitle="V / A")
    xs = range(0, 61, 3); p.line(xs, [13.8 - .02 * x + .1 * math.sin(x) for x in xs], PAL[0]); p.line(xs, [4 + 3 * hasher(x) for x in xs], PAL[1]); p.line(xs, [9 + .05 * x for x in xs], PAL[2]); p.legend([("Vbus", PAL[0]), ("I", PAL[1]), ("T °C/2", PAL[2])]); return p.svg()
tile("radio", 30, "telemetry", "tmpl 30", t_tel())
def t_nf():
    p = Plot(TW, TH, "noise-floor (dBm vs freq)", ("lin", 1, 30), ("lin", -130, -90), xticks=[1, 5, 10, 15, 20, 25, 30], yticks=[-130, -120, -110, -100, -90], xtitle="MHz", ytitle="dBm")
    xs = range(1, 31); p.line(xs, [-92 - 1.3 * x - 3 * hasher(x) for x in xs], PAL[2], area=True); return p.svg()
tile("radio", 31, "noise-floor", "tmpl 31", t_nf())

# ---------------------------------------------------------------- logbook (data = computed DATASET, never the query)
BANDS = ["160", "80", "60", "40", "30", "20", "17", "15", "12", "10"]
def t_band():
    d = [3, 18, 4, 41, 12, 58, 20, 33, 7, 24]
    p = Plot(TW, TH, "log-by-band: W1AW log, QSOs per band", ("lin", 0, 10), ("lin", 0, 60), xfmt=lambda v: "", yticks=[0, 20, 40, 60], ytitle="QSOs"); w = (p.X(1) - p.X(0)) * .7
    for i, v in enumerate(d): p.o.append(f'<rect x="{p.X(i+.5)-w/2:.1f}" y="{p.Y(v):.1f}" width="{w:.1f}" height="{p.Y(0)-p.Y(v):.1f}" fill="{PAL[0]}"/>' + text(p.X(i + .5), p.y1 + 10, BANDS[i], 7, MUTED, "middle") + text(p.X(i + .5), p.Y(v) - 2, str(v), 7, INK, "middle"))
    return p.svg()
tile("logbook", 32, "log-by-band", "tmpl 32 · 29 B total", t_band())
tile("logbook", 33, "log-by-mode", "tmpl 33", pie(True, [120, 61, 33, 18, 6], ["FT8", "SSB", "CW", "RTTY", "FM"], "log-by-mode (donut)"))
def t_hour():
    p = Plot(TW, TH, "log-by-hour (24 UTC hours)", ("lin", 0, 24), ("lin", 0, 30), xticks=[0, 6, 12, 18, 24], yticks=[0, 10, 20, 30], xfmt=lambda v: f"{int(v):02d}", xtitle="UTC", ytitle="QSOs")
    for i in range(24):
        v = 4 + 22 * math.exp(-((i - 14) / 4.5) ** 2) + 6 * math.exp(-((i - 2) / 2.5) ** 2) + 2 * hasher(i); p.o.append(f'<rect x="{p.X(i)+1:.1f}" y="{p.Y(v):.1f}" width="{p.X(1)-p.X(0)-2:.1f}" height="{p.Y(0)-p.Y(v):.1f}" fill="{PAL[2]}"/>')
    return p.svg()
tile("logbook", 34, "log-by-hour", "tmpl 34", t_hour())
def t_day():
    p = Plot(TW, TH, "log-by-day: calendar heat (weeks × weekdays)", ("lin", 0, 7), ("lin", 0, 8), xfmt=lambda v: "", yfmt=lambda v: "")
    heat(p, 8, 7, lambda r, c: 0 if hasher(r * 17 + c) < .2 else 1 + 12 * hasher(r * 5 + c * 11), labels_r=[f"W{45-8+i+1}" for i in range(8)], labels_c=[(i, d) for i, d in enumerate("MTWTFSS")], vmax=13)
    return p.svg()
tile("logbook", 35, "log-by-day", "tmpl 35", t_day())
def t_grid():
    o = [text(TW / 2, 12, "log-grid-map (PRIM gridsq): worked grids", 10, INK, "middle", "bold")]
    x0, y0, cw = 30, 28, 24
    worked = {(c, r) for c in range(10) for r in range(10) if hasher(c * 13 + r * 7 + 1) < .22}; conf = {k for k in worked if hasher(k[0] * 5 + k[1] * 3) < .5}
    o.append(text(x0 - 4, y0 + 8, "", 1))
    for r in range(8):
        for c in range(10):
            col = "#2da44e" if (c, r) in conf else "#a5d6a7" if (c, r) in worked else "#f6f8fa"
            o.append(f'<rect x="{x0+c*cw}" y="{y0+r*22}" width="{cw}" height="22" fill="{col}" stroke="#d0d7de" stroke-width=".6"/>')
    o.append(text(x0 + 4, y0 + 8 * 22 + 12, "FN31", 8, INK) + text(x0 + 80, y0 + 8 * 22 + 12, "■ confirmed", 7.5, "#2da44e") + text(x0 + 150, y0 + 8 * 22 + 12, "■ worked", 7.5, "#7bc67e"))
    return "".join(o)
tile("logbook", 36, "log-grid-map", "tmpl 36 · PRIM gridsq", t_grid())
def tiles_map(title, n, cols_n, lab):
    o = [text(TW / 2, 12, title, 10, INK, "middle", "bold")]; cw = 264 / cols_n; rh = 154 / math.ceil(n / cols_n)
    for i in range(n):
        v = hasher(i * 31 + 9); col = "#2da44e" if v < .35 else "#a5d6a7" if v < .6 else "#f6f8fa"
        x, y = 18 + (i % cols_n) * cw, 26 + (i // cols_n) * rh
        o.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw-1.5:.1f}" height="{rh-1.5:.1f}" fill="{col}" stroke="#d0d7de" stroke-width=".5"/>' + text(x + cw / 2, y + rh / 2 + 3, lab[i], 6, INK, "middle"))
    o.append(text(18, 196, "dark = confirmed · light green = worked · blank = not yet", 7.5, MUTED)); return "".join(o)
dx = ["W1", "K", "VE", "XE", "G", "DL", "F", "I", "JA", "VK", "ZL", "PY", "LU", "ZS", "EA", "OH", "SM", "HB", "OE", "SP", "UA", "BY", "HL", "VU", "5Z", "9A", "OK", "LZ", "YO", "TF"]
tile("logbook", 37, "log-dxcc", "tmpl 37 · PRIM tilemap", tiles_map("log-dxcc: entities worked / confirmed", 30, 10, dx))
st = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY".split()
tile("logbook", 38, "log-was", "tmpl 38 · PRIM tilemap", tiles_map("log-was: 50 states", 50, 10, st))
def t_pota():
    p = Plot(TW, TH, "log-pota: QSOs per activation, valid at 10", ("lin", 0, 8), ("lin", 0, 40), xfmt=lambda v: "", yticks=[0, 10, 20, 30, 40], ytitle="QSOs"); w = (p.X(1) - p.X(0)) * .62
    for i, (nm, v) in enumerate([("K-0001", 14), ("K-0042", 9), ("K-0107", 27), ("K-0214", 33), ("K-0380", 11), ("K-0455", 6), ("K-0512", 19), ("K-0698", 22)]):
        p.o.append(f'<rect x="{p.X(i+.5)-w/2:.1f}" y="{p.Y(v):.1f}" width="{w:.1f}" height="{p.Y(0)-p.Y(v):.1f}" fill="{"#2da44e" if v>=10 else "#8c959f"}"/>' + text(p.X(i + .5), p.y1 + 10, nm[2:], 6.5, MUTED, "middle"))
    p.hline(10, "#cf222e", "3 2", "10 = valid"); return p.svg()
tile("logbook", 39, "log-pota", "tmpl 39", t_pota())
def t_cum():
    p = Plot(TW, TH, "log-cumulative: QSOs by date", ("lin", 0, 30), ("lin", 0, 500), xticks=[0, 10, 20, 30], xfmt=lambda v: f"{int(v)+1:02d} Nov", yticks=[0, 100, 200, 300, 400, 500], ytitle="QSOs")
    s = 0; ys = []
    for i in range(31): s += 4 + 22 * hasher(i * 3 + 1); ys.append(min(s, 495))
    p.line(range(31), ys, PAL[0], area=True); return p.svg()
tile("logbook", 40, "log-cumulative", "tmpl 40", t_cum())
tile("logbook", 41, "log-continents", "tmpl 41", pie(False, [212, 148, 52, 21, 11, 7], ["NA", "EU", "AS", "SA", "OC", "AF"], "log-continents"))
def t_bm():
    modes = ["SSB", "CW", "FT8", "RTTY", "FM"]; p = Plot(TW, TH, "log-band-mode: bands × modes (counts)", ("lin", 0, 5), ("lin", 0, 6), xfmt=lambda v: "", yfmt=lambda v: "")
    bs = ["80", "40", "30", "20", "15", "10"]
    heat(p, 6, 5, lambda r, c: int(60 * hasher(r * 7 + c * 3 + 2) ** 2), labels_r=bs, labels_c=[(i, m) for i, m in enumerate(modes)], vmax=60, numbers=True); return p.svg()
tile("logbook", 42, "log-band-mode", "tmpl 42", t_bm())

# ---------------------------------------------------------------- sheet
GROUPS = [("kinds", "Chart kinds (A.3): 16 kinds, 20 tiles incl. group variants"), ("axes", "Axes and label formats (A.4, A.5): linear · semi-log · log-log · log2 · formats"),
          ("radio", "Radio templates (A.8 16–31): SWR · Z · return loss · Smith · antenna · propagation · spectrum · space weather"),
          ("logbook", "Logbook templates (A.9, 32–42): the dataset is computed from the log and sent; the query never goes on air")]
COLS = 4; PAD = 14; G = 12
W = PAD * 2 + COLS * TW + (COLS - 1) * G
body = [text(PAD, 32, "ADR 0017 §A  CHARTX chart index (fictional / W1AW data)", 22, "#111", weight="bold"),
        text(PAD, 52, "Rendered with the ADR's rules: 1/2/5×10ⁿ nice ticks, decade+minor log axes, half-away-from-zero labels, largest-remainder pie %, R-7 quartiles, UTC-only times.", 12, "#444"),
        text(PAD, 70, "Each tile is the receiver's drawing from a template id plus a small DATASET; every tile is also saved as swatches/chart_*.svg.", 12, "#444")]
y = 88; index = []
defs_all = ""
for gk, gt in GROUPS:
    items = [t for t in TILES if t[0] == gk]
    body.append(f'<rect x="{PAD}" y="{y}" width="{W-2*PAD}" height="26" fill="#1d3557"/>' + text(PAD + 8, y + 18, gt, 14, "#fff", weight="bold")); y += 36
    for k, (g, tid, name, cap, inner, defs) in enumerate(items):
        x = PAD + (k % COLS) * (TW + G); yy = y + (k // COLS) * (TH + 38)
        box = f'<rect x=".5" y=".5" width="{TW-1}" height="{TH-1}" fill="#fff" stroke="#c4ccd6"/>' + inner
        body.append(f'<g transform="translate({x},{yy})">{box}</g>' + text(x, yy + TH + 13, name, 11, "#111", weight="bold") + text(x, yy + TH + 25, cap, 9, "#555"))
        slug = f"chart_{g}_{len(index)+1:02d}_{name.replace(' ','-').replace('(','').replace(')','').replace('%','pct').replace('/','-').replace('+','plus').replace('«','')}.svg"
        (HERE / "swatches" / slug).write_text(svg_doc(TW, TH, box))
        index.append(dict(file=f"swatches/{slug}", section="chart", group=g, template_id=tid, name=name, note=cap))
    y += ((len(items) + COLS - 1) // COLS) * (TH + 38) + 8
H = y + 6
svg = svg_doc(W, H, "".join(body))
(HERE / "chart-index.svg").write_text(svg)
import cairosvg
cairosvg.svg2png(bytestring=svg.encode(), write_to=str(HERE / "chart-index.png"))
(HERE / "index-charts.json").write_text(json.dumps(index, indent=1))
print("charts", W, H, len(TILES), "tiles")
