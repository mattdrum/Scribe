"""ADR 0017 section I: roles, reading order, generated descriptions (0 B) and palette switches."""
import math
ROLES = {0: "auto (by element kind)", 1: "figure", 2: "chart", 3: "diagram", 4: "decorative (skipped)", 5: "heading", 6: "label", 7: "equation", 8: "map", 9: "table", 10: "control", 11: "note", 12: "legend", 13: "image", 14: "list"}
AUTO_ROLE = {"TEXT": "label", "CHART": "chart", "CHARTX": "chart", "GRAPH": "diagram", "MATH": "equation", "PRIM": "figure", "USE": "image", "SPRITE": "image", "TEXTURE": "decorative"}
def uv(v):
    out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        if v: out.append(b | 0x80)
        else: out.append(b); return bytes(out)
def alt_op(text="", role=0, order=None):
    """6F ALT = u len; b role (bit 7 = an order byte follows); [b order]; u n, text. Cost = 1 + len + 1 (+1) + (1 + n)"""
    t = text.encode(); body = bytes([role | (0x80 if order is not None else 0)]) + (bytes([order]) if order is not None else b"") + uv(len(t)) + t
    return bytes([0x6F]) + uv(len(body)) + body
def reading_order(elems):
    """elems = [(draw_index, order or None, role)]; decorative skipped; elements with an explicit order first (ascending, then draw index), the rest in draw order"""
    vis = [e for e in elems if e[2] != 4]
    return [e[0] for e in sorted([e for e in vis if e[1] is not None], key=lambda e: (e[1], e[0]))] + [e[0] for e in vis if e[1] is None]
def fmt(v, dp=1):
    s = f"{v:.{dp}f}"; return s.rstrip("0").rstrip(".") if "." in s else s
def describe_chart(ds):
    """auto description of a line/bar chart from its DATASET (title, axis labels, unit, x0, dx, series); numbers shown with the unit's default decimals (Section D)"""
    kind = ds.get("kind", "line"); s = ["%s chart%s." % (kind.capitalize(), ' titled "%s"' % ds["title"] if ds.get("title") else "")]
    n = max(len(v) for _, v in ds["series"]); x0 = ds.get("x0", 0); dx = ds.get("dx", 1)
    s.append("X axis: %s, from %s to %s." % (ds.get("xlabel", "index"), fmt(x0, ds.get("xdp", 0)), fmt(x0 + dx * (n - 1), ds.get("xdp", 0))))
    s.append("Y axis: %s%s." % (ds.get("ylabel", "value"), (" in " + ds["unit"]) if ds.get("unit") else ""))
    dp = ds.get("dp", 1)
    for name, v in ds["series"]:
        lo = min(range(len(v)), key=lambda i: (v[i], i)); hi = min(range(len(v)), key=lambda i: (-v[i], i)); d = v[-1] - v[0]; span = (max(v) - min(v)) or 1
        trend = "roughly flat" if abs(d) < span * 0.15 else ("rising" if d > 0 else "falling")
        s.append('Series "%s": %d points, starts at %s, ends at %s, minimum %s at %s, maximum %s at %s; overall %s.' % (name, len(v), fmt(v[0], dp), fmt(v[-1], dp), fmt(v[lo], dp), fmt(x0 + dx * lo, ds.get("xdp", 0)), fmt(v[hi], dp), fmt(x0 + dx * hi, ds.get("xdp", 0)), trend))
    return " ".join(s)
# palettes: switch ids start at 20 (ADR 0013 uses 11-19)
SWITCHES = {20: ("high contrast", "0 off · 1 on · 2 follow the operating system", 2), 21: ("color-blind safe palette", "0 off · 1 Okabe-Ito colours plus a pattern or dash on every colour-coded mark", 0), 22: ("show descriptions", "0 off · 1 show the alt text or generated description under each drawing", 0)}
OKABE_ITO = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]
DEFAULT_SERIES = ["#2a6fdb", "#d9534f", "#2e9d6a", "#e0a030", "#8a56c2", "#16a5b8", "#c2528f", "#6b7a90"]
HC_SERIES = ["#000000", "#000000", "#000000", "#000000", "#000000", "#000000", "#000000", "#000000"]      # series told apart by dash and marker, not by colour
def lum(h):
    r, g, b = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True); return (la + 0.05) / (lb + 0.05)
# Machado et al. 2009 deuteranopia (severity 1.0), linear RGB
DEUT = [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]
def simulate(h, m=DEUT):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    o = [max(0, min(1, sum(m[i][j] * lin[j] for j in range(3)))) for i in range(3)]; g = [12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in o]
    return "#%02x%02x%02x" % tuple(round(x * 255) for x in g)
def delta(a, b): return math.dist([int(a[i:i + 2], 16) for i in (1, 3, 5)], [int(b[i:i + 2], 16) for i in (1, 3, 5)])
