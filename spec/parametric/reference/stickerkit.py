"""ADR 0017 section F: the sticker (vector symbol) DSL. 128 x 128 integer grid (one byte per coordinate), y down, palette roles.
A shape is a dict; a sticker is a list of shapes. Pure data: the renderer below draws SVG; `packed_bytes` is the design-estimate wire/library size."""
import math

PAL = dict(  # 32 palette roles (default colours; tint remaps them, section F.5)
    Y="#FFCB2B", YD="#E09B0A", F="#4B2E16", W="#FFFFFF", R="#E8433B", RD="#A82424", PK="#FF8FA8", PD="#E0587A", O="#FF9330", OD="#D86E10",
    G="#47B34B", GD="#2B7A33", B="#3D8DE0", BD="#2559A8", LB="#9DD6F7", P="#9A6BD8", PDK="#6A3FA8", GY="#9AA4AE", GL="#D8DEE4", GK="#5B6670",
    K="#232A31", BN="#8A5A2B", BND="#5E3A18", TN="#E3B676", GO="#F5C518", CY="#3CC8D0", SN="#EEF4F9", MO="#6B1F25", LG="#B8E986", SK="#FFCB2B", SKD="#E09B0A")
SKINS = {0: ("#FFCB2B", "#E09B0A"), 0x1F3FB: ("#F8DCC2", "#E2B088"), 0x1F3FC: ("#EAC29B", "#D0996C"), 0x1F3FD: ("#CF9F6E", "#B27C4C"), 0x1F3FE: ("#A5704A", "#85522F"), 0x1F3FF: ("#6B4630", "#4E311F")}

import re
def tokens(d): return re.findall(r'[MLQCZ]|-?\d+\.?\d*', d)
def r1(v): return int(round(v))
def fmtn(v): return ("%d" % round(v)) if abs(v - round(v)) < 1e-6 else ("%.1f" % v)

def S(kind, f=None, s=None, sw=0, **k): return dict(k=kind, f=f, s=s, sw=sw, **k)
def circle(cx, cy, r, f=None, s=None, sw=0): return S("c", f, s, sw, cx=cx, cy=cy, r=r)
def ellipse(cx, cy, rx, ry, f=None, s=None, sw=0, rot=0): return S("e", f, s, sw, cx=cx, cy=cy, rx=rx, ry=ry, rot=rot)
def rect(x, y, w, h, r=0, f=None, s=None, sw=0): return S("r", f, s, sw, x=x, y=y, w=w, h=h, r=r)
def poly(pts, f=None, s=None, sw=0): return S("p", f, s, sw, pts=[tuple(p) for p in pts])
def path(d, f=None, s=None, sw=0): return S("d", f, s, sw, d=d)
def line(pts, s, sw=4): return S("d", None, s, sw, d="M%s %s" % (fmtn(pts[0][0]), fmtn(pts[0][1])) + "".join(" L%s %s" % (fmtn(x), fmtn(y)) for x, y in pts[1:]))
def arc(x1, y1, x2, y2, bend, s, sw=4):  # quadratic arc; bend = signed control offset perpendicular to the chord
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2; dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy) or 1
    cx, cy = mx + dy / L * bend, my - dx / L * bend
    return path("M%s %s Q%s %s %s %s" % (fmtn(x1), fmtn(y1), fmtn(cx), fmtn(cy), fmtn(x2), fmtn(y2)), None, s, sw)
def star(cx, cy, ro, ri, f, n=5, rot=-90, s=None, sw=0):
    pts = []
    for i in range(2 * n):
        a = math.radians(rot + i * 180 / n); r = ro if i % 2 == 0 else ri; pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return poly(pts, f, s, sw)
def heart(cx, cy, sz, f, s=None, sw=0):  # sz = half width
    k = sz / 30.0
    d = "M{0} {1} C{2} {3} {4} {5} {6} {7} C{8} {9} {10} {11} {0} {12} Z".format(
        fmtn(cx), fmtn(cy + 26 * k), fmtn(cx - 36 * k), fmtn(cy + 2 * k), fmtn(cx - 34 * k), fmtn(cy - 30 * k), fmtn(cx - 12 * k), fmtn(cy - 24 * k),
        fmtn(cx + 4 * k), fmtn(cy - 20 * k), fmtn(cx), fmtn(cy - 12 * k), fmtn(cy + 26 * k))
    d = ("M%s %s C%s %s %s %s %s %s C%s %s %s %s %s %s C%s %s %s %s %s %s C%s %s %s %s %s %s Z" % tuple(fmtn(v) for v in (
        cx, cy + 26 * k, cx - 20 * k, cy + 12 * k, cx - 34 * k, cy + 2 * k, cx - 34 * k, cy - 12 * k,
        cx - 34 * k, cy - 26 * k, cx - 10 * k, cy - 34 * k, cx, cy - 16 * k,
        cx + 10 * k, cy - 34 * k, cx + 34 * k, cy - 26 * k, cx + 34 * k, cy - 12 * k,
        cx + 34 * k, cy + 2 * k, cx + 20 * k, cy + 12 * k, cx, cy + 26 * k)))
    return path(d, f, s, sw)
def capsule(pts, w): return S("cap", None, None, 0, pts=[tuple(p) for p in pts], w=w)

def silhouette(parts, fill="SK", edge="SKD", ew=5):
    """parts: capsules and filled shapes; draws all edges first, then all fills (one merged silhouette with an outline)"""
    out = []
    for p in parts:
        if p["k"] == "cap": out.append(line(p["pts"], edge, p["w"] + ew))
        else: q = dict(p); q["f"] = edge; q["s"] = edge; q["sw"] = ew; q["lines"] = None; out.append(q)
    for p in parts:
        if p["k"] == "cap": out.append(line(p["pts"], fill, p["w"]))
        else: q = dict(p); q["f"] = fill; q["s"] = None; q["sw"] = 0; out.append(q)
    return out

# ---------------------------------------------------------------- transforms (coordinate-only: no new bytes)
def _xf(shape, fn):
    q = dict(shape); k = q["k"]
    if k == "c": q["cx"], q["cy"] = fn(q["cx"], q["cy"])
    elif k == "e": q["cx"], q["cy"] = fn(q["cx"], q["cy"])
    elif k == "p": q["pts"] = [fn(x, y) for x, y in q["pts"]]
    elif k == "cap": q["pts"] = [fn(x, y) for x, y in q["pts"]]
    elif k == "r": cx, cy = fn(q["x"] + q["w"] / 2, q["y"] + q["h"] / 2); q["x"], q["y"] = cx - q["w"] / 2, cy - q["h"] / 2
    elif k == "d":
        toks = tokens(q["d"]); out = []; i = 0
        while i < len(toks):
            t = toks[i]; out.append(t); i += 1
            n = {"M": 1, "L": 1, "Q": 2, "C": 3, "Z": 0}[t]
            for _ in range(n):
                x, y = fn(float(toks[i]), float(toks[i + 1])); out.append("%s %s" % (fmtn(x), fmtn(y))); i += 2
        q["d"] = " ".join(out)
    return q
def rot(shapes, deg, cx=64, cy=64):
    a = math.radians(deg); c, s_ = math.cos(a), math.sin(a)
    fn = lambda x, y: (cx + (x - cx) * c - (y - cy) * s_, cy + (x - cx) * s_ + (y - cy) * c)
    out = []
    for sh in shapes:
        q = _xf(sh, fn)
        if sh["k"] == "e": q["rot"] = sh.get("rot", 0) + deg
        if sh["k"] == "r" and deg % 90:
            x, y, w, h = sh["x"], sh["y"], sh["w"], sh["h"]; q = poly([fn(x, y), fn(x + w, y), fn(x + w, y + h), fn(x, y + h)], sh["f"], sh["s"], sh["sw"])
        elif sh["k"] == "r" and deg % 180: q["w"], q["h"] = sh["h"], sh["w"]; cx2, cy2 = fn(sh["x"] + sh["w"] / 2, sh["y"] + sh["h"] / 2); q["x"], q["y"] = cx2 - q["w"] / 2, cy2 - q["h"] / 2
        out.append(q)
    return out
def mirror(shapes, cx=64):
    out = []
    for sh in shapes:
        q = _xf(sh, lambda x, y: (2 * cx - x, y))
        if sh["k"] == "e": q["rot"] = -sh.get("rot", 0)
        out.append(q)
    return out
def flipy(shapes, cy=64):
    out = []
    for sh in shapes:
        q = _xf(sh, lambda x, y: (x, 2 * cy - y))
        if sh["k"] == "e": q["rot"] = -sh.get("rot", 0)
        out.append(q)
    return out
def scale(shapes, k, cx=64, cy=64, dx=0, dy=0):
    out = []
    for sh in shapes:
        q = _xf(sh, lambda x, y: (cx + (x - cx) * k + dx, cy + (y - cy) * k + dy))
        for key in ("r", "rx", "ry", "w", "h"):
            if key in sh and sh["k"] in ("c", "e", "r", "cap"): q[key] = sh[key] * k
        if sh["k"] == "r": q["w"] = sh["w"] * k; q["h"] = sh["h"] * k
        if sh["k"] == "r": q["x"], q["y"] = cx + (sh["x"] - cx) * k + dx, cy + (sh["y"] - cy) * k + dy
        if sh["sw"]: q["sw"] = sh["sw"] * k
        out.append(q)
    return out

# ---------------------------------------------------------------- SVG
def _col(role, skin):
    if role == "SK": return skin[0]
    if role == "SKD": return skin[1]
    return PAL[role]
def to_svg_shapes(shapes, skin=None, pal=None):
    skin = skin or SKINS[0]; out = []
    def col(r):
        if pal and r in pal: return pal[r]
        return _col(r, skin)
    for sh in shapes:
        f = col(sh["f"]) if sh.get("f") else "none"; st = col(sh["s"]) if sh.get("s") else "none"
        a = f'fill="{f}"' + (f' stroke="{st}" stroke-width="{fmtn(sh["sw"])}" stroke-linecap="round" stroke-linejoin="round"' if sh.get("s") else "")
        k = sh["k"]
        if k == "c": out.append(f'<circle cx="{fmtn(sh["cx"])}" cy="{fmtn(sh["cy"])}" r="{fmtn(sh["r"])}" {a}/>')
        elif k == "e":
            tr = f' transform="rotate({fmtn(sh["rot"])} {fmtn(sh["cx"])} {fmtn(sh["cy"])})"' if sh.get("rot") else ""
            out.append(f'<ellipse cx="{fmtn(sh["cx"])}" cy="{fmtn(sh["cy"])}" rx="{fmtn(sh["rx"])}" ry="{fmtn(sh["ry"])}" {a}{tr}/>')
        elif k == "r": out.append(f'<rect x="{fmtn(sh["x"])}" y="{fmtn(sh["y"])}" width="{fmtn(sh["w"])}" height="{fmtn(sh["h"])}" rx="{fmtn(sh["r"])}" {a}/>')
        elif k == "p": out.append('<polygon points="' + " ".join("%s,%s" % (fmtn(x), fmtn(y)) for x, y in sh["pts"]) + f'" {a}/>')
        elif k == "d": out.append(f'<path d="{sh["d"]}" {a}/>')
        elif k == "cap": raise ValueError("capsule must be expanded by silhouette()")
    return "".join(out)

def packed_bytes(shapes):
    """design estimate of the library bytes: 1 B op+flags, 1 B fill role, +2 B for a stroke (role, width), 1 B per coordinate, path commands packed 4 per byte"""
    n = 1
    for sh in shapes:
        k = sh["k"]; b = 2 + (2 if sh.get("s") else 0)
        if k == "c": b += 3
        elif k == "e": b += 4 + (1 if sh.get("rot") else 0)
        elif k == "r": b += 4 + 1
        elif k == "p": b += 1 + 2 * len(sh["pts"])
        elif k == "d":
            cmds = [t for t in tokens(sh["d"]) if t in ("M", "L", "Q", "C", "Z")]
            ncoord = sum({"M": 2, "L": 2, "Q": 4, "C": 6, "Z": 0}[c] for c in cmds)
            b += 1 + ncoord + (len(cmds) + 3) // 4
        n += b
    return n
