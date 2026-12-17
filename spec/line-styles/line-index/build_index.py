#!/usr/bin/env python3
"""Build the graphical line / shape style index for ADR 0016 with SCRIBE's own Builder and renderer.

  python spec/line-styles/line-index/build_index.py

Reads SCRIBE source read-only; writes only into this directory.
"""
import json, math, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scribe"))
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
from scribe.builder import Builder
from scribe.render import render_png
from scribe.svgio import to_svg
from lineproto import *
import kinds
import kinds_v02  # ADR v02-12: registers kinds 59+
sys.path.insert(0, str(HERE.parent))
import catalogue_v02 as cat
V02 = {e["src"]: i for i, e in cat.C.items() if isinstance(e["src"], int)}   # prototype kind -> 0.2 kind id
from kinds import K, INK, BLUE, RED, PURPLE, BROWN, ORANGE, GRAY, YEL, CYAN

SW, SH = 300, 64                      # swatch size (grid units)
OUT = HERE / "swatches"; OUT.mkdir(exist_ok=True)
INDEX = []                            # picker manifest

def doc(w, h, bg="#ffffff"): return Builder(w, h, bg=bg)

def s_path(w=SW, h=SH):
    return Path(cubic((.05 * w, .80 * h), (.28 * w, -.04 * h), (.62 * w, 1.06 * h), (.95 * w, .20 * h), 90))

def safe_name(s):
    """file names must be valid on Windows: no <>:"|?* or control chars, no trailing dot or space"""
    return re.sub(r'[<>:"|?*\x00-\x1f]', '', s).rstrip(". ")

def label(c, x, y, s, size=11, col="#222", w=.55):
    c.text(x, y, s, size=size, tcolor=col, width=w, capjoin=ROUND, dash=(), fill=None, stroke=None)

def frame(c, w, h, col="#d5d9e0"):
    c.style(dash=(), capjoin=0); c.rect(0, 0, w, h, fill=None, stroke=col, width=.6)

def save(name, fn, w=SW, h=SH, meta=None):
    b = doc(w, h); fn(b); d = b.build()
    (OUT / f"{name}.svg").write_text(to_svg(d))
    INDEX.append(dict(file=f"swatches/{name}.svg", name=name, **(meta or {})))

# ----------------------------------------------------------------- swatch drawers
def sw_kind(k, mv=0, w=SW, h=SH):
    def fn(c): K[k][2](c, s_path(w, h), mv)
    return fn

def sw_marker(t, size, both=False):
    def fn(c):
        pts = [(12, 22), (86, 22)]
        c.style(dash=(), capjoin=ROUND)
        if t <= 5:
            c.markers(t, t if both else 0, size) if both else c.markers(0, t, size)
            c.polyline(pts, fill=None, stroke=INK, width=1.4)
        else:
            c.polyline(pts, fill=None, stroke=INK, width=1.4)
            marker(c, t, pts[-1], pts[0], size, INK, 1.2)
            if both: marker(c, t, pts[0], pts[-1], size, INK, 1.2)
    return fn

def thermal(f):                                   # red-hot -> blue-cold
    stops = [(0, (40, 90, 220)), (.5, (240, 240, 240)), (1, (220, 40, 40))]
    f = min(max(f, 0), 1)
    for (a, ca), (b, cb) in zip(stops, stops[1:]):
        if f <= b:
            u = (f - a) / (b - a); return "#%02x%02x%02x" % tuple(int(ca[i] + (cb[i] - ca[i]) * u) for i in range(3))

def sw_gradient(valmap=False):
    def fn(c):
        p = s_path(); n = 80
        for i in range(n):
            f0, f1 = i / n, (i + 1) / n
            x0, y0, *_ = p.at(f0 * p.L); x1, y1, *_ = p.at(f1 * p.L)
            v = 1 - f0 if not valmap else .5 + .5 * math.sin(f0 * 9 + 1)
            c.style(dash=(), capjoin=ROUND); c.line(x0, y0, x1, y1, fill=None, stroke=thermal(v), width=4)
    return fn

def sw_twotone(cols):
    def fn(c):
        p = s_path(); n = len(cols); per = 8 * n
        c.style(capjoin=0)
        for i, col in enumerate(cols):
            c.style(dash=(8, per - 8)); c.dash_offset(int((per - 8 * i) % per))
            c.polyline(p.pts, fill=None, stroke=col, width=3.6)
    return fn

def sw_glow(c):
    p = s_path(); c.style(dash=(), capjoin=ROUND)
    c.polyline(p.pts, fill=None, stroke="#00d6c844", width=11)
    c.polyline(p.pts, fill=None, stroke="#00d6c888", width=6.5)
    c.polyline(p.pts, fill=None, stroke="#e8fffd", width=2.2)

def sw_taper(c):
    p = s_path(); pts = []; n = 90
    L = p.L; prof = lambda f: .5 + 5.5 * math.sin(math.pi * f) ** 1.2
    top, bot = [], []
    for i in range(n + 1):
        f = i / n; x, y, tx, ty = p.at(min(f * L, L - 1e-6)); lx, ly = left(tx, ty)
        top.append((x + lx * prof(f), y + ly * prof(f))); bot.append((x - lx * prof(f), y - ly * prof(f)))
    c.style(dash=(), capjoin=ROUND)
    c.polygon(top + bot[::-1], fill="#3b2a8f", stroke=None, width=.5)

def sw_alpha(c):
    c.style(dash=(), capjoin=ROUND)
    with c.group(alpha=153):
        c.line(30, 18, 200, 18, fill=None, stroke="#d02a2a", width=9)
        c.line(110, 8, 110, 56, fill=None, stroke="#2a4fd0", width=9)
    c.line(30, 44, 200, 44, fill=None, stroke="#d02a2a", width=9)
    c.line(150, 8, 150, 56, fill=None, stroke="#2a4fd0", width=9)

def sw_ac_static(c):
    p = s_path(); line = kinds.line
    line(c, p, INK, 1.4); pts = p.pts
    marker(c, 1 + 5, pts[-1], pts[-6], 10, INK, 1.3); marker(c, 6, pts[0], pts[5], 10, INK, 1.3)

# shapes ---------------------------------------------------------------
def shape_pts(name):
    if name == "circle": return Path(circle_pts(100, 62, 46), True)
    if name == "ellipse": return Path(circle_pts(100, 62, 84, 44), True)
    if name == "rect": return Path([(24, 24), (176, 24), (176, 98), (24, 98)], True)
    if name == "rrect": return Path(rrect_pts(20, 22, 160, 80, 18), True)
    if name == "poly": return Path([(30, 28), (94, 14), (168, 36), (176, 90), (112, 108), (44, 92)], True)
    if name == "hex": return Path([(100 + 52 * math.cos(math.pi / 3 * i), 62 + 46 * math.sin(math.pi / 3 * i)) for i in range(6)], True)

SHW, SHH = 200, 124
def sw_shape(shape, kind, extra=None, mv=0):
    def fn(c):
        p = shape_pts(shape)
        if extra: extra(c, p)
        K[kind][2](c, p, mv)
    return fn

def sw_twotone_rrect(c):
    p = shape_pts("rrect"); line = kinds.line
    line(c, p, INK, 3.6, (), cap=0)
    line(c, p, YEL, 3.6, kinds.fit(p, (7, 7)), 0, cap=0)

def sw_table(c):
    x, y, cw, rh = 20, 18, (52, 52, 52), 28
    W = sum(cw); H = rh * 3
    p = Path([(x, y), (x + W, y), (x + W, y + H), (x, y + H)], True)
    kinds.K[7][2](c, p, 0)                                         # double outer border
    for r in (1, 2):
        kinds.line(c, Path([(x, y + r * rh), (x + W, y + r * rh)]), GRAY, .8, (4, 3), 0, cap=0)
    for i in (1, 2):
        kinds.line(c, Path([(x + sum(cw[:i]), y), (x + sum(cw[:i]), y + H)]), GRAY, .8, (4, 3), 0, cap=0)
    for r, t in enumerate(("W1AW", "20m", "59")):
        label(c, x + 6, y + r * rh + 18, t, 10)

def sw_area(c):
    p = shape_pts("poly"); c.style(dash=(), capjoin=ROUND)
    c.polygon(p.pts[:-1], fill="#e6f0dc", stroke=None, width=.5)
    kinds.line(c, p, INK, 1.2); kinds.deco(c, p, "tick", 6, 6, "I", 0, INK, .9)

def sw_part(c):
    x, y, w, h = 52, 26, 96, 70
    p = Path([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], True)
    K[10][2](c, p, 0)                                              # phantom outline of a part body
    c.style(dash=(), capjoin=ROUND)
    for yy in (44, 78):
        c.line(x - 22, yy, x, yy, fill=None, stroke=INK, width=1.2); c.line(x + w, yy, x + w + 22, yy, fill=None, stroke=INK, width=1.2)
    label(c, x + 22, y + 42, "U1", 14)

# wave shapes -----------------------------------------------------------
def sw_wshape(shape, kind, mv=0, **kw):
    def fn(c): kinds.wavedraw(c, shape_pts(shape), kind, INK, 1.3, mv, **kw)
    return fn

# animation rows ------------------------------------------------------
FW, FH = 170, 46
def anim_row_fn(kind, frames, fn_mv=None):
    pass

def build_all():
    lines = []
    # ---------- per-kind swatches
    for k, (name, fam, fn) in K.items():
        safe = safe_name(f"kind{k:02d}_{name.split(' (')[0].replace(' ', '_').replace('/', '-')}")
        save(safe, sw_kind(k), meta=dict(section="line kind", kind=V02[k], prototype_kind=k, family=fam, label=name, lstyle_id=V02[k], bytes=kinds.v02_lstyle_bytes(k), adr0016_lstyle_id=kinds.lstyle_id(k)))
    for t in range(1, 14):
        for sz in (6, 10, 14):
            save(f"marker{t:02d}_s{sz}", sw_marker(t, sz), 110, 44, dict(section="marker", marker=t, size=sz))
    save("tone_wire_red_black", sw_twotone(("#d02a2a", "#1b1f2a")), meta=dict(section="two-tone"))
    save("tone_three", sw_twotone(("#d02a2a", "#f2c200", "#1f5fd0")), meta=dict(section="two-tone"))
    save("grad_hot_cold", sw_gradient(False), meta=dict(section="gradient"))
    save("grad_value_map", sw_gradient(True), meta=dict(section="gradient"))
    save("glow", sw_glow, meta=dict(section="glow")); save("width_profile", sw_taper, meta=dict(section="width"))
    save("scoped_alpha", sw_alpha, meta=dict(section="alpha"))
    shp = [("shape_cold_front_circle", sw_shape("circle", 32), "cold front on a circle"),
           ("shape_beaded_rect", sw_shape("rect", 13), "beaded rectangle"),
           ("shape_hatched_polygon", sw_shape("poly", 18, extra=lambda c, p: c.polygon(p.pts[:-1], fill="#f1f3f7", stroke=None, width=.5)), "hatched polygon (hatching outside)"),
           ("shape_twotone_rrect", sw_twotone_rrect, "two-tone dashed rounded rectangle"),
           ("shape_ladder_ellipse", sw_shape("ellipse", 6), "ladder line on an ellipse"),
           ("shape_table_border", sw_table, "TABLE: double frame, dashed rules"),
           ("shape_map_area", sw_area, "MAPVIEW area: ticks inside"),
           ("shape_schem_part", sw_part, "SCHEM part outline: phantom")]
    for n, f, l in shp: save(n, f, SHW, SHH, dict(section="shape", label=l))
    wsh = [("wshape_sine_circle", sw_wshape("circle", "sine", amp=4, wl=20), "sine around a circle"), ("wshape_square_rect", sw_wshape("rect", "square", amp=5, wl=30), "square wave around a rectangle"),
           ("wshape_saw_hex", sw_wshape("hex", "saw", amp=5, wl=26), "sawtooth around a hexagon"), ("wshape_noise_poly", sw_wshape("poly", "noise", amp=4, wl=22, seed=7), "seeded noise around a polygon"),
           ("wshape_am_ellipse", sw_wshape("ellipse", "am", amp=5, wl=8, depth=.8, modcyc=4), "AM around an ellipse"),
           ("wshape_fm_rrect", sw_wshape("rrect", "fm", amp=4, wl=14, index=4, modcyc=3), "FM around a rounded rectangle")]
    for n, f, l in wsh: save(n, f, SHW, SHH, dict(section="waveform on shape", label=l))

    # ---------- contact sheet
    CW, CH = 440, 100
    COLS = 4; sheetW = COLS * CW + 40
    rows_per = {}
    fam_titles = dict(basic="Basic and engineering line types", marks="Pattern along path: marks", infrastructure="Pattern along path: infrastructure and map",
                      weather="Weather fronts and boundaries", cable="Cables and buses", coil="Springs, coils and loops", waveform="Parametric waveforms (default parameters)",
                      routes="ADR v02-12: boundaries, water, routes, aviation and emergency", craft="ADR v02-12: wire, cordage, hand-drawn and decorative",
                      engineering="ADR v02-12: engineering drawing lines", piping="ADR v02-12: piping, HVAC and conduit",
                      electrical="ADR v02-12: electrical and RF")
    # estimate height
    y = 90; plan = []
    for fam in kinds_v02.FAMILIES_V02:
        ks = [k for k, v in K.items() if v[1] == fam]
        plan.append((fam, ks, y)); y += 34 + math.ceil(len(ks) / COLS) * CH
    y_marks = y; y += 34 + 7 * 52 + 24
    y_special = y; y += 34 + 2 * 100
    y_shapes = y; y += 34 + 2 * 160
    y_wsh = y; y += 34 + 2 * 160
    y_anim = y; y += 34 + 6 * 88 + 40
    sheetH = y + 30
    b = doc(sheetW, sheetH, "#f7f8fa")
    b.style(dash=(), capjoin=ROUND)
    label(b, 20, 40, "SCRIBE line and shape styles: graphical index (ADR 0016 prototype, widened by ADR v02-12)", 22, "#111", .9)
    label(b, 20, 66, "Drawn with SCRIBE's own Builder + renderer. Static by default; motion is opt-in with an explicit signed speed. 0.2 selection: LSTYLE carries the kind as a varint (kinds 1-127 = 1 B); SSTYLE/LSTYLE are skippable (0xDE/0xDF), +1 B length each.", 11, "#444")
    def card(x, y, w, h):
        b.style(dash=(), capjoin=0); b.rect(x, y, w, h, 6, fill="#ffffff", stroke="#d5d9e0", width=.7)
    def put(fn, x, y):
        with b.group(translate=(x, y)): fn(b)
    for fam, ks, y0 in plan:
        label(b, 20, y0 + 22, fam_titles[fam], 15, "#111", .75)
        for i, k in enumerate(ks):
            x = 20 + (i % COLS) * CW; yy = y0 + 34 + (i // COLS) * CH
            card(x + 2, yy, CW - 12, CH - 8)
            put(sw_kind(k), x + 12, yy + 6)
            name = K[k][0]
            label(b, x + 12, yy + 82, f"{V02[k]:>2}  {name}", 11)
            label(b, x + 322, yy + 36, f"kind {V02[k]}", 10, "#445"); label(b, x + 322, yy + 52, f"{kinds.v02_lstyle_bytes(k)} B", 9, "#889")
    # markers
    label(b, 20, y_marks + 22, "End markers (types 1-5 exist today: drawn by the real MARKERS op; 6-13 are the proposed additions)", 15, "#111", .75)
    names = {1: "filled arrow", 2: "open arrow", 3: "dot", 4: "bar", 5: "diamond", 6: "barb", 7: "filled barb", 8: "square", 9: "filled square", 10: "tee", 11: "half-arrow L", 12: "half-arrow R", 13: "filled diamond"}
    for t in range(1, 14):
        col = 0 if t <= 7 else 1; r = (t - 1) if t <= 7 else (t - 8)
        x0 = 20 + col * 860; yy = y_marks + 34 + r * 52
        card(x0, yy, 850, 46)
        label(b, x0 + 10, yy + 28, f"{t:>2} {names[t]}" + (" (old)" if t <= 5 else " (new)"), 11)
        for j, sz in enumerate((6, 10, 14)):
            put(sw_marker(t, sz), x0 + 250 + j * 120, yy + 1)
            label(b, x0 + 250 + j * 120 + 80, yy + 42, f"s{sz}", 8, "#889")
        put(sw_marker(t, 10, True), x0 + 250 + 3 * 120, yy + 1); label(b, x0 + 250 + 3 * 120 + 70, yy + 42, "both", 8, "#889")
    # specials
    label(b, 20, y_special + 22, "Paint along the line: two-tone, gradient, value map; glow; width profile; absolute alpha; AC (static fallback)", 15, "#111", .75)
    specials = [("tone_wire_red_black", "two-tone dash: red/black wire code"), ("tone_three", "three-paint dash cycle"), ("grad_hot_cold", "along-path gradient: red hot to blue cold"),
                ("grad_value_map", "value-mapped colour (thermal ramp)"), ("glow", "glow / soft stroke (two understrokes)"), ("width_profile", "variable width along path"),
                ("scoped_alpha", "Scoped ALPHA: opaque over translucent"), ("ac", "AC: static fallback shows both end markers")]
    for i, (n, l) in enumerate(specials):
        x = 20 + (i % COLS) * CW; yy = y_special + 34 + (i // COLS) * 100
        card(x + 2, yy, CW - 12, 92)
        put(sw_ac_static if n == "ac" else {"tone_wire_red_black": sw_twotone(("#d02a2a", "#1b1f2a")), "tone_three": sw_twotone(("#d02a2a", "#f2c200", "#1f5fd0")),
            "grad_hot_cold": sw_gradient(False), "grad_value_map": sw_gradient(True), "glow": sw_glow, "width_profile": sw_taper, "scoped_alpha": sw_alpha}[n], x + 12, yy + 6)
        label(b, x + 12, yy + 82, l, 10)
    # shapes
    label(b, 20, y_shapes + 22, "Every kind also styles closed outlines: circle, ellipse, rect, rrect, polygon, closed path, TABLE, MAPVIEW area, SCHEM part (start top-left/east, clockwise)", 15, "#111", .75)
    for i, (n, f, l) in enumerate(shp):
        x = 20 + (i % COLS) * CW; yy = y_shapes + 34 + (i // COLS) * 160
        card(x + 2, yy, CW - 12, 152)
        put(f, x + 100, yy + 6); label(b, x + 12, yy + 142, l, 11)
    label(b, 20, y_wsh + 22, "Waveform kinds follow closed outlines too (integer cycle count so the wave closes seamlessly)", 15, "#111", .75)
    for i, (n, f, l) in enumerate(wsh):
        x = 20 + (i % COLS) * CW; yy = y_wsh + 34 + (i // COLS) * 160
        card(x + 2, yy, CW - 12, 152); put(f, x + 100, yy + 6); label(b, x + 12, yy + 142, l, 11)
    # animation strips
    label(b, 20, y_anim + 22, "Motion is opt-in: speed 0 (default) = static. Frames at t = 0, T/4, T/2, 3T/4 for a stated signed speed (sign = direction along the path).", 15, "#111", .75)
    rows = [("marching dash (kind 1), speed +24 = 3 grid units/s", 1, 20, "dist"), ("chevrons along line (kind 15), speed +24", 15, 11, "dist"),
            ("sine wave (kind 49), speed +8 = 1 cycle/s", 49, 1, "cyc"), ("sine on a closed shape (circle), speed +8 = 1 cycle/s", 49, 1, "circ"),
            ("AC: arrows reverse every half period (kind 16)", 16, 20, "ac"), ("cold front on a circle, speed -16 (counter-clockwise, 2 u/s)", 32, 17, "circ2")]
    for r, (txt, k, per, mode) in enumerate(rows):
        yy = y_anim + 34 + r * 88
        label(b, 20, yy + 12, txt, 11, "#222")
        for j in range(5):
            x = 20 + j * 350
            card(x, yy + 18, 340, 64)
            def fr(c, j=j, k=k, per=per, mode=mode):
                circ = mode in ("circ", "circ2")
                if circ: p = Path(circle_pts(170, 30, 25, 25), True)
                else: p = Path(cubic((14, 44), (110, 12), (230, 50), (326, 18), 70))
                f = 0 if j == 0 else (j - 1) / 4
                sgn = -1 if mode == "circ2" else 1
                mv = sgn * f * per if j else 0
                if mode == "ac":
                    if j >= 4: p = Path(list(reversed(p.pts)))
                    mv = (f if j < 4 else f - .5) * per if j else 0
                if mode == "circ": kinds.wavedraw(c, p, "sine", INK, 1.3, mv, amp=4, wl=24)
                else: K[k][2](c, p, mv)
            put(fr, x + 6, yy + 18)
            label(b, x + 8, yy + 79, "static (speed 0, default)" if j == 0 else f"t = {['0','T/4','T/2','3T/4'][j-1]}", 8, "#778")
    d = b.build()
    svg = to_svg(d); (HERE / "line-index.svg").write_text(svg)
    render_png(d, str(HERE / "line-index.png"), scale=1.0)
    (HERE / "index.json").write_text(json.dumps(dict(canvas=[sheetW, sheetH], swatches=INDEX, kinds={V02[k]: dict(name=v[0], family=v[1], lstyle_id=V02[k], prototype_kind=k, bytes=kinds.v02_lstyle_bytes(k), adr0016_lstyle_id=kinds.lstyle_id(k)) for k, v in K.items()}), indent=1))
    print("sheet", sheetW, sheetH, "swatches", len(INDEX))

if __name__ == "__main__":
    build_all()
