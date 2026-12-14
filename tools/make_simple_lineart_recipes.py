#!/usr/bin/env python3
"""Record the simple reference motifs as parameterized library-17 entries."""
from contextlib import contextmanager, ExitStack
from inspect import signature
import json
import math
import re
from pathlib import Path
import sys
from unittest.mock import patch

ART = Path(__file__).resolve().parents[1] / "spec/line-styles"
sys.path[:0] = [str(ART), str(ART / "line-index")]

import art_all
from art_all import art_a, art_b, art_c, art_d
import catalogue_v02
from fcanvas import FCanvas, Grad, poly_segs, rrect_segs


class Expr:
    """Trace arithmetic on parameters while evaluating constant geometry normally."""

    def __init__(self, source, factor=1):
        self.source, self.factor = source, factor

    def __str__(self):
        return self.source if self.factor == 1 else f"{self.factor:.12g}*({self.source})"

    def __mul__(self, other):
        if isinstance(other, (int, float)):
            return Expr(self.source, self.factor * other)
        return Expr(f"({self})*({other})")

    __rmul__ = __mul__

    def __neg__(self):
        return self * -1

    def __add__(self, other):
        if isinstance(other, Expr) and self.source == other.source:
            return Expr(self.source, self.factor + other.factor)
        if other == 0:
            return self
        return Expr(f"({self})+({other})")

    __radd__ = __add__

    def __sub__(self, other):
        return self + -other

    def __rsub__(self, other):
        return -self + other

    def __truediv__(self, other):
        return self * (1 / other)

    def __lt__(self, other):
        # rrect_segs compares proportionate radii.
        if isinstance(other, Expr) and self.source == other.source:
            return self.factor < other.factor
        raise TypeError("comparison depends on a control")


def maximum(*xs):
    return Expr(f"max({','.join(map(str, xs))})") if any(isinstance(x, Expr) for x in xs) else max(*xs)


def trig(name, x):
    return Expr(f"{name}({x})") if isinstance(x, Expr) else getattr(math, name)(x)


class TraceMath:
    sin = staticmethod(lambda x: trig("sin", x))
    cos = staticmethod(lambda x: trig("cos", x))
    radians = staticmethod(lambda x: x * (math.pi / 180))

    def __getattr__(self, key):
        return getattr(math, key)


P, S, GAP = map(Expr, ("P", "S", "GAP"))
R1, R2, R3, R4 = map(Expr, ("r1", "r2", "r3", "r4"))


def path_data(segs):
    return [[cmd, *(v for pt in pts for v in pt)] for cmd, *pts in segs]


def paint(value):
    if not isinstance(value, Grad):
        return value
    if value.kind == "lin":
        x, y, a, b = value.geom
        return {"linear": dict(p0=[x, y], p1=[a, b], stops=value.stops)}
    x, y, r, a, b = value.geom
    return {"radial": dict(c=[x, y], r=r, f=[a, b], stops=value.stops)}


def clip_polygon(points, boundary):
    """Clip a numeric polygon against a convex, counterclockwise contour."""
    for a, b in zip(boundary, boundary[1:] + boundary[:1]):
        if not points:
            break
        def side(p):
            return (b[0]-a[0])*(p[1]-a[1]) - (b[1]-a[1])*(p[0]-a[0])
        clipped = []
        previous = points[-1]
        for p in points:
            u, v = side(previous), side(p)
            if (u < 0) != (v < 0):
                t = u / (u-v)
                clipped.append(tuple(x+(y-x)*t for x, y in zip(previous, p)))
            if v >= 0:
                clipped.append(p)
            previous = p
        points = clipped
    return points


class Canvas(FCanvas):
    def __init__(self):
        super().__init__(0, 0)
        self.st.update(stroke="#1b1f2a", capjoin=1)
        self.clip = None

    def style(self, **style):
        assert style.pop("dash", ()) == ()
        if "capjoin" in style:
            style["cap"] = style.pop("capjoin")
        if "width" in style:
            style["w"] = style.pop("width")
        self.st.update(style)

    def add(self, shape, **geometry):
        style = dict(fill=self.st["fill"], stroke=self.st["stroke"],
                     w=self.st.get("w", self.st["width"]), cap=self.st.get("cap", self.st["capjoin"]),
                     alpha=self.st["alpha"])
        style["fill"] = paint(style["fill"])
        self.ops.append({"shape": shape, **geometry, **{k: v for k, v in style.items() if v is not None}})

    def _draw(self, segs, style):
        previous = self.st
        self.st = dict(previous, **style)
        self.add("path", path=path_data(segs))
        self.st = previous

    def rect(self, x, y, w, h, r=0, **style):
        self.path(rrect_segs(x, y, w, h, r), **style)

    def circle(self, x, y, r, **style):
        self.ellipse(x, y, r, r, **style)

    def ellipse(self, x, y, rx, ry, **style):
        keep = self.st["alpha"]
        self.style(**style)
        self.add("ellipse", x=x, y=y, rx=rx, ry=ry)
        self.st["alpha"] = keep

    def polygon(self, pts, **style):
        if self.clip is not None:
            pts = clip_polygon([tuple(v.factor if isinstance(v, Expr) else v for v in pt) for pt in pts], self.clip)
            if not pts:
                return
            pts = [(P*x, P*y) for x, y in pts]
        self.path(poly_segs(pts, True), **style)

    @contextmanager
    def group(self, translate=None, rotate=None, scale=None, alpha=None):
        outer, style = self.ops, self.st.copy()
        transform = {}
        if translate and translate != (0, 0):
            transform["translate"] = translate
        if rotate:
            transform["rotate"] = rotate
        if scale:
            transform["scale"] = scale
        assert alpha is None
        self.ops = []
        yield
        outer.extend([dict(group=transform, layers=self.ops)] if transform else self.ops)
        self.ops, self.st = outer, style

    @contextmanager
    def clip_path(self, segs):
        # The marquise clip has two cubics whose control points scale with P.
        points = []
        start = segs[0][1]
        for cmd, *pts in segs[1:]:
            if cmd == "C":
                control = [start, *pts]
                for i in range(32):
                    t = i / 32
                    weights = ((1-t)**3, 3*(1-t)**2*t, 3*(1-t)*t*t, t**3)
                    points.append(tuple(sum(w * (p[axis].factor if isinstance(p[axis], Expr) else p[axis])
                                            for w, p in zip(weights, control)) for axis in (0, 1)))
                start = pts[-1]
        self.clip = points
        style = self.st.copy()
        yield
        self.clip, self.st = None, style


def slots(name):
    return tuple(Expr(f"{name}[{i}]") for i in range(5))


class Palette:
    def __init__(self, entry):
        self.entry = entry

    def ramp(self, name):
        self.entry.setdefault("ramps", {})[name] = name
        return slots(name)

    def accent(self, colour):
        name = {"#d02a2a": "heart_red", "#e8b800": "star_gold", "#e0568f": "ribbon_pink"}[colour]
        self.entry.setdefault("ramps", {})[name] = dict(lib=name, accent=True)
        return slots(name)

    def cyc(self, name, k):
        index = {"autumn": "k+floor(2*r1)"}.get(name)
        self.entry.setdefault("cycles", {})[name] = dict(lib=name, index=index) if index else name
        return slots(name)


def mix(a, b, t):
    return Expr(f"mix({a},{b},{t:.12g})")


def rail(d, stroke, w, cap=4, alpha=1, **fields):
    return dict(type="stroke", d=d, stroke=stroke, w=w, cap=cap, alpha=alpha, **fields)


def tube(d, w, ramp, layers, outline, cap=4, **fields):
    yield rail(d, ramp[0], w, cap, **fields)
    inner = w - 2*outline
    for i in range(layers):
        t = i / (layers-1)
        width = maximum(.05, inner * (1-.84*t))
        slot = min(int(t*3), 2)
        yield rail(d - .31*(inner-width), mix(ramp[slot+1], ramp[slot+2], t*3-slot),
                   width, cap, **fields)


def conditional(layers, expr):
    return dict(group={}, when=expr, layers=layers)


def variants(count, selector, draw):
    return [conditional(draw(i), f"sel(abs({selector}-{i})-.5,1,0)") for i in range(count)]


def unit(layers, **fields):
    return dict(layers=layers, **fields)


def trace(fn, *args):
    canvas = Canvas()
    fn(canvas, *args)
    return canvas.ops


def convert(kind):
    fn = art_all.recipe(catalogue_v02, kind)
    name = catalogue_v02.C[kind]["name"]
    controls = {k: p.default for k, p in signature(fn).parameters.items() if k in ("PS", "PP", "GAP", "SD")}
    entry = dict(v=1, kind=kind, name=name, tier="recipe", controls=controls)
    pal = Palette(entry)

    # The references that draw a carrier or move along the spine need explicit
    # placement. Their local artwork still comes from the same drawing helpers.
    if kind == 137:
        ginger, paper = pal.ramp("ginger"), pal.ramp("paper")
        entry["carrier"] = list(tube(0, P, ginger, 7, .3))
        scallops = [dict(shape="rail", d=f"{side}*(P/2-.7-1.2*sin({math.pi}*u))", start="-S/2", end="S/2",
                         stroke=paper[3], w=.75, cap=5) for side in (-1, 1)]
        dot = trace(lambda c: c.circle(0, 0, .72, fill=c.radgrad(-.2, -.2, .9, [(0, "#ffffff"),
                       (1, paper[2])]), stroke=paper[0], width=.15))
        entry["units"] = [unit(scallops + dot, rot="fixed")]
        entry["carrier_top"] = [rail(.26*P, ginger[0], .12*P, alpha=.25)]
    elif kind == 147:
        green, leaf, petal = pal.ramp("green"), pal.ramp("leaf"), pal.cyc("petal", 0)
        entry["carrier"] = list(tube(0, .9, green, 4, .2, cap=5))
        leaves = trace(art_b.draw_leaf, 0, 0, Expr("(2*mod(k,2)-1)*(55+10*r1)+20"), .8*P, .2*P, leaf, 2)
        flowers = variants(2, "min(1,mod(k,3))", lambda i: trace(art_c.flower, .5*P, petal, 360*R2, 6-i))
        entry["units"] = [unit(leaves + [dict(group={"rot": "fixed"}, layers=flowers)])]
    elif kind == 135:
        ice = pal.ramp("ice")
        size = Expr("P*.5*(1-.28*mod(k,2))")
        entry["units"] = [unit(trace(art_b.snowflake, size, [ice[0], ice[1], ice[1], ice[2], ice[3]], 30*R1))]
    elif kind == 154:
        ribbon = pal.accent("#e0568f")
        entry["carrier"] = [rail(d, ribbon[i], w, alpha=a) for i, (d, w, a) in enumerate(
            [(0, GAP, 1), (0, GAP-.5, 1), (-.12*GAP, .55*GAP, 1),
             (-.2*GAP, .22*GAP, 1), (-.25*GAP, .08*GAP, .8)])]
        entry["units"] = [unit(trace(art_c.bow, P, ribbon))]
    elif kind == 158:
        ice, fish = pal.ramp("ice"), pal.cyc("fish", 0)
        entry["carrier"] = [rail(d + Expr(f"1.6*sin({math.tau}*(t-mv)/16)"), ice[i], w, 5, a, step=4)
                            for d, i, w, a in [(-.82*P, 1, .9, 1), (.82*P, 1, .9, 1),
                                               (-.82*P-1.1, 3, .5, .9), (.82*P-1.1, 3, .5, .9)]]
        entry["units"] = [unit(trace(art_c.fish, P, fish, 0))]
    elif kind == 168:
        wood = pal.ramp("wood")
        width = .14*P
        cut = dict(start="-.05*S", end="1.05*S")
        def beams(d):
            return [dict(shape="rail", **{k: v for k, v in r.items() if k != "type"})
                    for r in tube(d, width, wood, 6, maximum(.28, .07*width), **cut)]
        post = trace(art_d._post, 0, P, .2*P, wood, "round")
        end = trace(lambda c: c.ellipse(0, -.3*P, .25*width, .5*width, fill=wood[1],
                                       stroke=wood[0], width=.2))
        entry["units"] = [unit(beams(-.72*P)), unit(post), unit(beams(-.3*P) + end, shift="S")]
        entry["carrier_top"] = [rail(0, "#3a2a18", .5, 5, .5)]
    else:
        entry["units"] = record_units(kind, fn, pal, entry)
        if kind == 143:
            del entry["ramps"]  # The reference's pearl material is unused.
    return entry


def record_units(kind, fn, pal, entry):
    class Spine:
        def pt(self, s, d):
            return (0, 0)

    def frame(canvas, spine, s, rot=0, d=0):
        return canvas.group(translate=(0, d), rotate=rot)

    def record(index):
        def rng(*args):
            if kind == 153:
                return iter((R1, R2, (index+.5)/4, R4))
            if kind == 189:
                return iter((0, R2, R3, R4))
            return iter((R1, R2, R3, R4))

        def line_at(spine, d):
            return d

        def stroke(canvas, segs, col, w, cap=1, alpha=1):
            if not isinstance(segs, list):
                entry["carrier"] = [rail(segs, col, Expr("W")*w if kind == 13 else w, cap | 4, alpha)]
            else:
                art_a.S(canvas, segs, col, w, cap, alpha=alpha)

        globals_ = fn.__globals__
        overrides = dict(units=lambda *args: [(index, 0)], math=TraceMath(), unit_rng=rng,
                         R=pal.ramp, PAL=pal, max=maximum, frame=frame, line_at=line_at,
                         S=stroke, ramp_from=lambda colour: slots("gem"))
        if kind == 183:
            overrides["R"] = lambda name: pal.cyc("coin", 0)
        with patch.dict(globals_, overrides):
            return trace(fn, Spine(), 0, P, S)

    if kind == 148:
        layers = variants(2, "mod(k,2)", record)
    elif kind == 153:
        return [unit(variants(4, "floor(4*r3)", record), rot="fixed",
                     shift="(r4-.5)*S*.8", offset="(r1-.5)*P*2.8")]
    elif kind == 185:
        layers = variants(6, "mod(k,6)", record)
    elif kind == 188:
        layers = variants(3, "mod(k,3)", record)
    else:
        layers = record(0)
    if kind == 189:
        return [unit(layers, rot="fixed", offset="(r2-.5)*P*.5")]
    return [unit(layers, **({"rot": "fixed"} if kind in (13, 143) else {}))]


KINDS = (13, 104, 105, 135, 137, 143, 147, 148, 153, 154, 158, 168, 183, 185, 188, 189)


def serialize(value):
    if isinstance(value, Expr):
        return 0 if value.factor == 0 else str(value)
    raise TypeError(type(value))


if __name__ == "__main__":
    with ExitStack() as stack:
        for module in (art_b, art_c, art_d):
            stack.enter_context(patch.dict(vars(module), dict(max=maximum, math=TraceMath(), mix=mix)))
        for kind in KINDS:
            entry = convert(kind)
            slug = "".join(c if c.isalnum() else " " for c in entry["name"])
            output = ART / "recipes" / f"{kind}-{'-'.join(slug.split())}.json"
            source = json.dumps(entry, indent=2, default=serialize)
            # Keep each path command on one line.
            source = re.sub(r'(?m)^( +)\[\n( +"[MLCZ]"(?:,\n +[^\n]+)*)\n +\]',
                            lambda m: m[1] + "[" + " ".join(line.strip() for line in m[2].splitlines()) + "]", source)
            output.write_text(source + "\n", encoding="utf-8")
