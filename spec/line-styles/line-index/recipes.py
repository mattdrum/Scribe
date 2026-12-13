"""Prototype of the generic RECIPE ENGINE (ADR v02-12 section 6.4).

Recipe-tier kinds are DATA (spec/line-styles/recipes/*.json, the stand-in for the bundled symbol library). This one engine draws
any of them; adding a recipe kind needs a library entry, not receiver code. Proof kinds: 128 Christmas lights, 130 bricks,
131 rope with knots. Engine primitives (coded once): expressions, paints, layer shapes, carriers sag / band / edges / rope3,
the named detour curve "overhand", rigid and warped (band-cell) placement, seeded jitter.

  draw_recipe(canvas, spine, recipe_dict, mv=0, W=1.0, **controls)    controls: PS (pattern size), PP (spacing), SD, ...
"""
import ast, json, math
import pathlib
from art_core import *
from art_a import S, line_at, rope
import art_b
from art_b import units, knotted_spine, sag_wire

LIB = pathlib.Path(__file__).resolve().parent.parent / "recipes"
FUNCS = dict(abs=abs, min=min, max=max, sin=math.sin, cos=math.cos, sqrt=math.sqrt, mix=mix,
             sel=lambda x, a, b: a if x < 0 else b,                      # sel(x, a, b): a when x < 0, else b
             alpha=lambda col, a: col[:7] + "%02x" % int(max(0.0, min(1.0, a)) * 255 + .5))
_OK = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Call, ast.Name, ast.Constant, ast.Subscript, ast.Load, ast.Add, ast.Sub,
       ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd)
_code = {}
def ev(e, env):
    """expression grammar: numbers, names, + - * / **, unary -, ( ), name[n], and the calls abs min max sin cos sqrt mix sel alpha"""
    if not isinstance(e, str) or e.startswith("#"): return e
    if e not in _code:
        t = ast.parse(e, mode="eval")
        for n in ast.walk(t):
            if not isinstance(n, _OK) or (isinstance(n, ast.Call) and not (isinstance(n.func, ast.Name) and n.func.id in FUNCS)):
                raise ValueError("expression not allowed: " + e)
        _code[e] = compile(t, "<recipe>", "eval")
    return eval(_code[e], {"__builtins__": {}}, {**FUNCS, **env})

def paint(c, v, env, cell=None):
    if v is None: return None
    if isinstance(v, str): return ev(v, env)
    stops = lambda g: [(ev(t, env), ev(col, env)) for t, col in g["stops"]]
    if "radial" in v:
        g = v["radial"]; cx, cy = ev(g["c"][0], env), ev(g["c"][1], env); f = g.get("f")
        return c.radgrad(cx, cy, ev(g["r"], env), stops(g), fx=ev(f[0], env) if f else None, fy=ev(f[1], env) if f else None)
    if "linear" in v:
        g = v["linear"]; (x1, y1), (x2, y2) = [[ev(q, env) for q in p] for p in (g["p0"], g["p1"])]
        return c.lingrad(x1, y1, x2, y2, stops(g))
    if "across" in v:                         # across a warped cell, from its first edge to its last
        return c.lingrad(*cell[0], *cell[1], stops(v["across"]))
    raise ValueError("paint")

def segs_of(path, env):
    out = []
    for q in path:
        v = [ev(x, env) for x in q[1:]]; pts = [(v[i], v[i + 1]) for i in range(0, len(v), 2)]
        out.append((q[0], *pts))
    return out

def draw_layers(c, layers, env, sp=None, cell=None):
    for L in layers:
        if "group" in L:
            g = L["group"]
            with c.group(translate=[ev(x, env) for x in g["translate"]] if "translate" in g else None, rotate=ev(g.get("rotate"), env)):
                draw_layers(c, L["layers"], env, sp, cell)
            continue
        sh = L["shape"]; a = lambda key: ev(L[key], env)
        st = dict(fill=paint(c, L.get("fill"), env, cell), stroke=ev(L["stroke"], env) if L.get("stroke") else None,
                  width=ev(L.get("w", 1), env), capjoin=L.get("cap", 1 if sh in ("line", "polyline") else 5))
        if "alpha" in L: st["alpha"] = a("alpha")
        if sh == "circle": c.circle(a("x"), a("y"), a("r"), **st)
        elif sh == "ellipse": c.ellipse(a("x"), a("y"), a("rx"), a("ry"), **st)
        elif sh == "rect": c.rect(a("x"), a("y"), a("w2"), a("h"), ev(L.get("r", 0), env), **st)
        elif sh == "line": st["fill"] = None; c.line(a("x1"), a("y1"), a("x2"), a("y2"), **st)
        elif sh == "polyline": st["fill"] = None; c.polyline([(ev(p[0], env), ev(p[1], env)) for p in L["pts"]], **st)
        elif sh == "path": c.path(segs_of(L["path"], env), **st)
        elif sh == "cell": c.path(cell[2], **st)                                           # the warped brick outline
        elif sh == "cell_edge":                                                            # a line along the cell, offset d from its first edge
            S(c, offset_curve(sp, cell[3] + a("d"), cell[4] + a("in"), cell[5] - a("in")), st["stroke"], st["width"], 0, alpha=st.get("alpha", 1.0))
        elif sh == "speckle":
            for _ in range(int(a("n"))):
                x, y = sp.pt(cell[4] + next(cell[6]) * (cell[5] - cell[4]), cell[3] + next(cell[6]) * (cell[7] - cell[3]))
                c.circle(x, y, a("r"), fill=st["fill"], stroke=None, alpha=st.get("alpha", 1.0))
        else: raise ValueError("shape " + sh)

def _ramps(rec, k=None):
    env = {}
    for name, spec in rec.get("ramps", {}).items():
        lib = spec["lib"] if isinstance(spec, dict) else spec
        env[name] = PAL.accent(PAL.ramp(lib)[2]) if isinstance(spec, dict) and spec.get("accent") else PAL.ramp(lib)
    return env

def draw_recipe(c, sp, rec, mv=0.0, W=1.0, **ov):
    ctl = {**rec["controls"], **ov}; P = ctl.get("PS", 1.0); Sp = ctl.get("PP", 1.0); SD = ctl.get("SD", 0)
    base = {"W": W, "P": P, "S": Sp, **_ramps(rec)}
    for k_, v_ in rec.get("let", {}).items(): base[k_] = ev(v_, base)
    pos = units(sp, Sp, mv) if any(cr["type"] == "sag" for cr in rec.get("carrier", [])) else []
    for cr in rec.get("carrier", []): _carrier(c, sp, rec, cr, base, mv, pos)
    for u in rec.get("units", []):
        every = ev(u.get("every", "S"), base)
        if u.get("space") == "warp": _warp_units(c, sp, rec, u, base, mv, SD, every); continue
        for k, s in units(sp, every, mv):
            env = dict(base, k=k)
            for cy, name in rec.get("cycles", {}).items(): env[cy] = PAL.cyc(name, k)
            with frame(c, sp, s): draw_layers(c, u["layers"], env)
    for cr in rec.get("carrier_top", []): _carrier(c, sp, rec, cr, base, mv, pos)

def _carrier(c, sp, rec, cr, base, mv, pos):
    t = cr["type"]
    if t == "sag":
        r_ = base[cr["ramp"]]; sag_wire(c, sp, [s for _, s in pos], ev(cr["depth"], base), r_[1], ev(cr["w"], base), r_[3])
    elif t == "band": c.path(ribbon(sp, ev(cr["d0"], base), ev(cr["d1"], base)), fill=ev(cr["fill"], base), stroke=None)
    elif t == "edges":
        for d in cr["d"]: S(c, line_at(sp, ev(d, base)), ev(cr["stroke"], base), ev(cr["w"], base), 0)
    elif t == "rope3": _rope3(c, sp, rec, cr, base, mv)
    else: raise ValueError("carrier " + t)

def _warp_units(c, sp, rec, u, base, mv, SD, every):
    rows = u["rows"]; d0, d1 = ev(u["d0"], base), ev(u["d1"], base); g = ev(u["gap"], base); h = (d1 - d0) / rows
    for ci in range(rows):
        b0 = d0 + ci * h + g / 2; b1 = b0 + h - g
        for k in range(-2, int(sp.L / every) + 2):
            sa = k * every + (every * u["stagger"] if ci % 2 else 0) - (mv % every) + g / 2; sb = sa + every - g
            a, b = max(sa, 0.0), min(sb, sp.L)
            if b - a < .6: continue
            rng = unit_rng(SD, rec["kind"], k * rows + ci); j = next(rng) * 2 - 1
            top = offset_curve(sp, b0, a, b); bot = reverse_segs(offset_curve(sp, b1, a, b))
            segs = top + [("L", bot[0][1])] + bot[1:] + [("Z",)]
            m = (a + b) / 2; cell = (sp.pt(m, b0), sp.pt(m, b1), segs, b0, a, b, rng, b1)
            draw_layers(c, u["layers"], dict(base, j=j, k=k), sp, cell)

def _rope3(c, sp, rec, cr, base, mv):
    r = base[cr["ramp"]]; Wd = ev(cr["w"], base); PY = ev(cr["pitch"], base); det = rec.get("detours", [])
    if not det: rope(c, sp, 0, Wd, PY); return
    d = det[0]; assert d["curve"] == "overhand"
    size = ev(d["size"], base); comp, knots = knotted_spine(sp, size, ev(d["every"], base), mv)
    for a, b, evs, fl in knots:                                                  # contact shadow under each knot
        x, y = comp.pt((a + b) / 2, -fl * size * .55)
        c.circle(x + .4, y + .6, size * 1.1, fill=c.radgrad(x + .4, y + .6, size * 1.1, [(0, "#00000040"), (1, "#00000000")]), stroke=None)
    rope(c, comp, 0, Wd, PY)
    for a, b, evs, fl in knots:                                                  # over-crossing pieces redrawn with a cast shadow
        for s_e, over in evs:
            if not over: continue
            S(c, offset_curve(comp, 0, max(a, s_e - Wd * 1.15), min(b, s_e + Wd * 1.15)), "#000000", Wd + 1.0, 1, alpha=.30)
            rope(c, comp, 0, Wd, PY, max(a - 1, s_e - Wd * 1.0), min(b + 1, s_e + Wd * 1.0))

def load(name): return json.loads((LIB / f"{name}.json").read_text())
