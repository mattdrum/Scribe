#!/usr/bin/env python3
"""Convert the medium reference motifs to parameterized library-17 entries."""
from contextlib import contextmanager, ExitStack
from inspect import signature
import json
import math
import re
from unittest.mock import patch

import cairo

from make_simple_lineart_recipes import (
    ART, Expr, P, S, GAP, R1, R2, R3, R4, Canvas, Palette, TraceMath,
    art_all, art_a, art_b, art_c, art_d, catalogue_v02, conditional,
    maximum, rail, serialize, slots, trace, trig, tube, unit, variants,
)

KINDS = (132, 133, 134, 136, 140, 142, 146, 149, 150, 152, 170,
         173, 175, 177, 178, 180, 181, 186, 187, 194, 195, 196)


def call(name, *args):
    encoded = [json.dumps(arg) if isinstance(arg, str) and arg.startswith("#") else str(arg) for arg in args]
    return Expr(f"{name}({','.join(encoded)})")


def mix(a, b, t):
    return call("mix", a, b, t)


def derived(colour):
    return (mix(colour, "#000000", .58), mix(colour, "#000000", .30), colour,
            mix(colour, "#ffffff", .35), mix(colour, "#ffffff", .80))


def random(draw, index="k", kind="KIND"):
    if index == "k" and kind == "KIND" and isinstance(draw, int) and 1 <= draw <= 4:
        return (R1, R2, R3, R4)[draw-1]
    return call("rand", "SD", kind, index, draw)


def round_rect(x, y, w, h, r):
    if r:
        if isinstance(r, Expr) or isinstance(w, Expr) or isinstance(h, Expr):
            r = call("min", r, w/2, h/2)
        else:
            r = min(r, w/2, h/2)
    from fcanvas import rrect_segs
    # The reference constructor has already been supplied its clamped radius.
    with patch.dict(rrect_segs.__globals__, {"min": lambda radius, *_: radius}):
        return rrect_segs(x, y, w, h, r)


class Recorder(Canvas):
    def style(self, **style):
        assert style.pop("dash", ()) == ()
        super().style(**style)

    def text(self, x, y, value, *, size, tcolor, width, align):
        # Convert the reference glyph at authoring time. The runtime needs only paths.
        assert width == .2 and align == 1
        ctx = cairo.Context(cairo.RecordingSurface(cairo.CONTENT_COLOR_ALPHA, None))
        ctx.select_font_face("DejaVu Sans")
        ctx.set_font_size(100)
        ctx.set_font_options(self._unhinted_font())
        advance = ctx.text_extents(value).x_advance
        ctx.move_to(-advance/2, 0)
        ctx.text_path(value)
        commands = "MLCZ"
        path = [(commands[cmd], *((x + size*(coords[i]/72), y + size*(coords[i+1]/72))
                                  for i in range(0, len(coords), 2)))
                for cmd, coords in ctx.copy_path()]
        with self.group():
            self.path(path, fill=tcolor, stroke=None)

    @staticmethod
    def _unhinted_font():
        options = cairo.FontOptions()
        options.set_hint_style(cairo.HINT_STYLE_NONE)
        options.set_hint_metrics(cairo.HINT_METRICS_OFF)
        return options


class MediumPalette(Palette):
    def cyc(self, name, k):
        index = {"bulb": "k+2", "note": "floor(k/2)", "pebble": "floor(6*r3)"}.get(name)
        self.entry.setdefault("cycles", {})[name] = dict(lib=name, index=index) if index else name
        return slots(name)

    def accent(self, colour):
        assert colour == "#d8262c"
        self.entry.setdefault("ramps", {})["candy_red"] = dict(lib="candy_red", accent=True)
        return slots("candy_red")


def group(layers, **fields):
    return dict(group={}, layers=layers, **fields)


def ordered(layers):
    return group(layers, sort=True)


def as_rail(specs):
    return [dict(shape="rail", **{key: value for key, value in spec.items() if key != "type"})
            for spec in specs]


def stripe(every, dx, d0, d1, width, fill, alpha=1):
    return dict(type="stripe", every=every, dx=dx, d0=d0, d1=d1, w=width,
                fill=fill, alpha=alpha)


class Spine:
    """Symbolic unit-local frame for reference commands."""
    L = Expr("L")
    def at(self, _distance):
        return 0, 0, 1, 0

    def pt(self, _distance, offset=0):
        return 0, offset


def convert(kind):
    fn = art_all.recipe(catalogue_v02, kind)
    controls = {k: p.default for k, p in signature(fn).parameters.items() if k in ("PS", "PP", "GAP", "SD")}
    entry = dict(v=1, kind=kind, name=catalogue_v02.C[kind]["name"], tier="recipe", controls=controls)
    pal = MediumPalette(entry)

    if kind == 133:
        red, paper = pal.accent("#d8262c"), pal.ramp("paper")
        d = P/2-.3
        entry["carrier"] = [rail(0, paper[0], P), rail(0, paper[3], P-.6),
                            stripe(S, 1.8*d, -d, d, .48*S, red[2])]
        # The stripe begins .27 units after the reference centre at the clipped edge.
        entry["carrier"][2]["shift"] = .27
        entry["carrier_top"] = [rail(.28*P, red[0], .34*P, 5, .28),
                                rail(-.22*P, paper[4], .16*P, 5, .7)]
        entry["carrier_top"] += [rail(side*(P/2-.1), red[0], .22, 5, .45) for side in (-1, 1)]
    elif kind == 146:
        green, leaf, wood = (pal.ramp(name) for name in ("green", "leaf", "wood"))
        entry["carrier"] = list(tube(Expr("1.5*noise(SD,KIND,t,18)"), 1,
                                     (*wood[:2], *green[2:]), 4, .2, cap=5))
        side = Expr("1-2*mod(k,2)")
        length = P*(.85+.3*R1)
        leaves = trace(art_b.draw_leaf, 0, 0, side*(62+14*R2), length, length*.27, leaf, 3)
        pts = []
        for i in range(0, 40, 2):
            t = i/39
            r = P*.3*(1-t)+.15
            a = side*(1.2+t*7)
            pts.append((-math.cos(1.57)*t*P*.4+r*trig("cos", a)*.6,
                        side*math.sin(1.57)*t*P*.4+r*trig("sin", a)*.6))
        tendril = trace(lambda c: art_a.S(c, art_d.smooth_open(pts), green[1], .35))
        entry["units"] = [unit(leaves + [conditional(tendril, "sel(abs(mod(k,3)-1)-.5,1,0)")],
                               offset="1.5*noise(SD,KIND,s,18)")]
    elif kind == 150:
        mud = pal.ramp("mud")
        entry["carrier"], entry["units"] = [], []
        for side in (-1, 1):
            d = side*GAP/2
            strokes = [rail(d, mud[2], P*1.9, 4, .2)]
            strokes += [rail(d+edge*P*.95, mud[1], .3, 4, .45) for edge in (-1, 1)]
            entry["carrier"].extend(strokes)
            def tread(c):
                draw = random(1, "k+9000" if side > 0 else "k")
                for edge in (-1, 1):
                    a, b = (-S*.22, edge*P*.9), (S*.2, edge*.12)
                    art_a.S(c, [("M", a), ("L", b)], mud[0], S*.38, 0, alpha=.65+.2*draw)
                    art_a.S(c, [("M", (a[0]-.12, a[1]-.12)), ("L", (b[0]-.12, b[1]-.12))], mud[3], .2, 0, alpha=.5)
            entry["units"].append(unit(trace(tread), offset=d))
    elif kind == 152:
        note = pal.cyc("note", 0)
        layers = trace(art_c.note, note, P*.9)
        beam = dict(shape="spine_line", pts=[[a, P*.189, -P*.855] for a in (0, "period")],
                    stroke=note[0], w=P*.12, cap=4, when="next_visible")
        entry["units"] = [unit([conditional(layers, "mod(k,2)")]),
                          unit([conditional(layers+[beam], "1-mod(k,2)")])]
    elif kind == 170:
        steel = pal.ramp("steel")
        strokes = [dict(type="band", d0=-P, d1=0, fill=steel[3], alpha=.10)]
        for direction in (1, -1):
            start, end = (0, -P) if direction > 0 else (-P, 0)
            strokes += [stripe(P/3.6, P, start, end, w, steel[i], alpha)
                        for w, i, alpha in ((.62, 1, 1), (.3, 3, .9))]
        entry["carrier"] = strokes + list(tube(-P, P*.09, steel, 6, maximum(.28, P*.0063), cap=1))
        def post(c):
            art_d._post(c, 0, P+1.2, P*.11, steel, "round")
            art_d.blob(c, 0, -P-1, P*.075, steel)
        entry["units"] = [unit(trace(post))]
    elif kind == 173:
        leaf = pal.ramp("leaf")
        entry["carrier"] = [dict(type="band", d0=-P+1.2, d1=0, fill=leaf[0])]
        entry["units"] = []
        for pass_, (rad, dy) in enumerate(((1., 0), (.85, -.15), (.7, -.28), (.45, -.5))):
            layers = []
            for q in range(2 if pass_ == 3 else 3):
                r1, r2, r3 = (random(3*q+i, f"k*4+{pass_}") for i in (1, 2, 3))
                d = -(P*.1+r1*(P*.9-S)) - S*.5 - (S*.2 if pass_ == 3 else 0)
                offset = maximum(-P+S*.55, call("min", -S*.5, d)) + dy*S*1.2
                radius = S*(.5+.4*r2)*rad*1.3
                layer = dict(shape="circle", x=0, y=0, r=radius, fill=leaf[pass_], w=.2)
                if pass_ == 0:
                    layer["stroke"] = leaf[0]
                layers.append(dict(group=dict(rot="fixed", offset=offset, shift=(r3-.5)*S), layers=[layer]))
            entry["units"].append(unit(layers))
        glint = dict(shape="ellipse", x=0, y=0, rx=.45, ry=.25, fill=leaf[4], alpha=.55)
        entry["units"].append(unit([glint], every=S*3.4, rot="fixed", offset=-P*(.3+.6*random(1, kind=1730))))
        entry["carrier_top"] = [rail(0, leaf[0], .5, 5, .6)]
    elif kind == 187:
        entry["units"] = [pebbles(pal)]
    elif kind == 194:
        entry["units"] = arrows(pal)
        entry["carrier_top"] = [rail(0, "#3a2a18", .3, 5, .25)]
    else:
        entry["units"] = record(kind, fn, entry, pal)
    return entry


def record(kind, fn, entry, pal):
    class ShadeDraw(Expr):
        def __gt__(self, other):
            return False

    def one(index=0, tiers=.25):
        c = Recorder()
        carrier, top = [], []
        bindings = {}

        def bind(name, value):
            bindings[name] = value
            return Expr(name)

        def stroke(canvas, segs, col, w, cap=1, dash=(), off=0, alpha=1, join=1):
            if isinstance(segs, list):
                art_a.S(canvas, segs, col, w, cap, dash, off, alpha, join)
            else:
                (top if canvas.ops else carrier).append(rail(segs, col, w, cap | (join << 2), alpha))

        def tube_trace(canvas, sp, w, ramp, s0=0, s1=None, cap=1, layers=9, light=-1, outline=None, d=0):
            assert (s0, s1, light) == (0, None, -1)
            styles = tube(d, w, ramp, layers, maximum(.28, w*.07) if outline is None else outline, cap)
            (top if canvas.ops else carrier).extend(styles)

        def frame(canvas, sp, s, rot=0, d=0):
            return canvas.group(translate=(0, d), rotate=rot)

        def rng(*args):
            draws = [random(i) for i in range(1, 65)]
            if kind == 136:
                draws[3] = 1   # Emit the drip, then gate it with its actual draw.
            elif kind == 142:
                draws[18] = 1
            elif kind == 177:
                draws[2] = 1
            elif kind == 178:
                draws[1] = tiers
            elif kind == 180:
                draws[1] = 1
            elif kind == 181:
                draws[0] = .99
                for i in range(4, 37, 4):
                    draws[i] = ShadeDraw(str(draws[i]))
            return iter(draws)

        def sample_mix(a, b, t):
            if a == "#3f9a45":
                alternate = {"#8aa83a": ("r3", "#2f8a5a"), "#6aa83f": ("r2", "#2a7a50")}[b]
                draw, other = alternate
                b = call("sel", f"{draw}-.5", other, b)
            return mix(a, b, t)

        def canopy(canvas, cx, cy, r, base, rv, n, spread):
            start = 5 if kind == 177 else 4
            groups = [[], [], []]
            rp = derived(bind("foliage", base))
            pts = []
            for q in range(n):
                angle, distance, draw = rv()*6.283, r*spread*rv(), rv()
                x = bind(f"cx{q}", cx+trig("cos", angle)*distance*1.2)
                y = bind(f"cy{q}", cy+trig("sin", angle)*distance*.7-r*.05*q)
                rad = bind(f"cr{q}", r*(.55+.3*draw))
                pts.append((x, y, rad))
            # The reference assigns glint draws to puffs in descending y order.
            for q, (x, y, rad) in enumerate(pts):
                rank = "+".join(f"sel({yy}-{y},0,1)" if i < q else f"sel({y}-{yy},1,0)"
                                for i, (_, yy, _) in enumerate(pts) if i != q)
                first = start + n*3
                draw_index = bind(f"glint{q}", Expr(f"{first}+6*({rank})"))
                shade = trace(lambda c: c.circle(x+rad*.08, y+rad*.1, rad, fill=rp[1], stroke=None))
                def body(c):
                    grad = c.radgrad(x, y, rad, [(0, rp[3]), (.6, rp[2]), (1, rp[1])],
                                     fx=x-rad*.35, fy=y-rad*.4)
                    c.circle(x, y, rad*.96, fill=grad, stroke=rp[0], width=.25)
                def glints(c):
                    for i in range(3):
                        a = random(draw_index+i*2)*6.283
                        d = rad*.5*random(draw_index+i*2+1)
                        c.ellipse(x-rad*.25+trig("cos", a)*d, y-rad*.3+trig("sin", a)*d*.6,
                                  rad*.16, rad*.09, fill=rp[4], stroke=None, alpha=.45)
                for pass_, layers in zip(groups, (shade, trace(body), trace(glints))):
                    pass_.append(group(layers, order=-y))
            canvas.ops.extend(ordered(pass_) for pass_ in groups)
            for _ in range(n*6):
                rv()

        def tone(base, draw, amount=.25):
            return mix(base, call("sel", draw-.5, "#000000", "#ffffff"), call("abs", draw-.5)*amount*2)

        def add_alpha(expr, other):
            return call("alpha", expr, 0) if other == "00" else add(expr, other)

        add = Expr.__add__
        overrides = dict(
            units=lambda *args: [(index, 0)], R=pal.ramp, PAL=pal, frame=frame,
            unit_rng=rng, line_at=lambda spine, d: d, math=TraceMath(), max=maximum,
            fit_curve=lambda offset, *args: offset(Expr("t"))[1], S=stroke, tube_sp=tube_trace,
            rrect_segs=round_rect, mix=sample_mix, tone=tone, ramp_from=derived,
            sorted=lambda items, **kw: list(items), _canopy=canopy,
        )
        with patch.dict(fn.__globals__, overrides), patch.object(Expr, "__add__", add_alpha):
            fn(c, Spine(), 0, PS=P, PP=S)
        if carrier:
            entry["carrier"] = carrier
        if top:
            entry["carrier_top"] = top

        layers = c.ops
        if kind == 136:
            layers[-1]["when"] = "sel(.62-r4,1,0)"
        elif kind == 142:
            lobes, fleck = layers[:-1], layers[-1]
            for layer in lobes:
                layer["order"] = layer["y"]
            fleck["when"] = "sel(.5-rand(SD,KIND,k,19),1,0)"
            layers = [ordered(lobes), fleck]
        elif kind == 181:
            blades = []
            for i, q in enumerate(reversed(range(9))):
                draw = random(5+4*q)
                pair = layers[2*i:2*i+2]
                stops = pair[0]["fill"]["linear"]["stops"]
                stops[0] = (0, call("sel", draw-.5, "grass[2]", "grass[3]"))
                stops[1] = (1, call("sel", draw-.5, "grass[1]", "grass[0]"))
                blades.append(group(pair, order=call("abs", random(2+4*q)-.5)*-1,
                                    when=f"sel({q}-5.5-floor(4*r1),1,0)"))
            layers = [ordered(blades)]
        return [group(layers, let=bindings)] if bindings else layers

    if kind == 132:
        layers = variants(2, "mod(k,2)", one)
        for index, variant in enumerate(layers):
            motif = variant["layers"]
            motif[1]["stroke"] = "sel(mod(k,3)-.5,gold[3],gold[2])"
            # Both parity traces receive the same optional highlight.
            if index == 0:
                highlight = motif[-1]
            else:
                end = motif[0]["path"][-1][-2:]
                highlight = dict(shape="circle", x=end[0], y=end[1], r=.22, fill="gold[4]")
                motif.append(highlight)
            highlight["when"] = "sel(mod(k,5)-.5,1,0)"
    elif kind == 149:
        layers = variants(2, "mod(k,2)", one)
    elif kind == 178:
        layers = variants(2, "floor(2*r2)", lambda i: one(tiers=(i+.5)/2))
    elif kind == 180:
        layers = variants(3, "mod(k,3)", one)
    else:
        layers = one()
    return [unit(layers)]


def pebbles(pal):
    base = pal.cyc("pebble", 0)[2]
    base = mix(base, call("sel", R4-.5, "#000000", "#ffffff"), call("abs", R4-.5)*.8)
    r, rp = Expr("radius"), derived(Expr("stone"))
    pts = [(math.cos(i*.7854)*r*(1+(random(7+2*i)-.5)*.22),
            math.sin(i*.7854)*r*.72*(1+(random(8+2*i)-.5)*.22)) for i in range(8)]
    def draw(c):
        with c.group(rotate=random(6)*360):
            c.path(art_d.smooth_closed([(x+.25, y+.35) for x, y in pts]),
                   fill="#000000", stroke=None, alpha=.2)
            grad = c.radgrad(-r*.3, -r*.3, r*1.2, [(0, rp[3]), (.55, rp[2]), (1, rp[1])])
            c.path(art_d.smooth_closed(pts), fill=grad, stroke=rp[0], width=.25, capjoin=5)
            for i in range(4):
                c.circle((random(23+2*i)-.5)*r, (random(24+2*i)-.5)*r*.6, .12,
                         fill=rp[0], stroke=None, alpha=.45)
            c.ellipse(-r*.35, -r*.3, r*.28, r*.12, fill=rp[4], stroke=None, alpha=.5)
    return unit(trace(draw), every=S/2, rot="fixed", offset=(R2-.5)*P*.9,
                shift=(random(5)-.5)*S*.4, let={"radius": P*(.35+.4*R1)*.7, "stone": base})


def arrows(pal):
    c = Recorder()

    @contextmanager
    def frame(canvas, spine, shift):
        previous = canvas.ops
        canvas.ops = []
        with canvas.group():
            yield
        previous.append(dict(group=dict(shift=shift), layers=canvas.ops))
        canvas.ops = previous

    def shaft(c, sp, w, ramp, start, end, cap, layers, light):
        c.ops.extend(as_rail(tube(0, w, ramp, layers, maximum(.28, w*.07), cap,
                                 start=start, end=end)))

    fn = art_all.recipe(catalogue_v02, 194)
    with patch.dict(fn.__globals__, dict(R=pal.ramp, PAL=pal, units=lambda *args: [(0, 0)],
                                         frame=frame, tube_sp=shaft, ground=lambda *args: None)):
        fn(c, Spine(), 0, P, S)
    return [unit(c.ops)]


if __name__ == "__main__":
    with ExitStack() as stack:
        stack.enter_context(patch.dict(art_d.gloss_sphere.__globals__, dict(max=maximum)))
        for module in (art_b, art_c, art_d):
            stack.enter_context(patch.dict(vars(module), dict(max=maximum, math=TraceMath(), mix=mix)))
        for kind in KINDS:
            entry = convert(kind)
            slug = "".join(c if c.isalnum() else " " for c in entry["name"])
            output = ART / "recipes" / f"{kind}-{'-'.join(slug.split())}.json"
            source = json.dumps(entry, indent=2, default=serialize)
            source = re.sub(r'(?m)^( +)\[\n( +"[MLCZ]"(?:,\n +[^\n]+)*)\n +\]',
                            lambda m: m[1] + "[" + " ".join(line.strip() for line in m[2].splitlines()) + "]", source)
            output.write_text(source + "\n", encoding="utf-8")
