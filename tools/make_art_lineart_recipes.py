#!/usr/bin/env python3
"""Convert the remaining library-17 reference drawings into parameterized recipes."""
from contextlib import contextmanager, ExitStack
from inspect import signature
import json
import math
import re
from unittest.mock import patch

from make_medium_lineart_recipes import (
    ART, Expr, P, S, GAP, Recorder, Spine, TraceMath, art_a, art_b, art_c, art_d,
    art_all, as_rail, call, catalogue_v02, conditional, maximum, mix,
    rail, random, round_rect, serialize, slots, stripe, trace, tube, unit, variants,
)
from make_simple_lineart_recipes import Palette
import art_core as core

KINDS = (101, 109, 129, 138, 139, 141, 144, 145, 155, 156, 157, 171, 172, 174,
         179, 182, 184, 190, 191, 192, 193, 169, 176, 197)


W = Expr("W")


class ArtPalette(Palette):
    def cyc(self, name, k):
        index = {"bulb": "k+1", "candy": "floor(k/2)"}.get(name)
        self.entry.setdefault("cycles", {})[name] = dict(lib=name, index=index) if index else name
        return slots(name)


class MotifCanvas(Recorder):
    def rect(self, x, y, w, h, r=0, **style):
        self.path(round_rect(x, y, w, h, r), **style)

    @contextmanager
    def clip_rect(self, *args):
        # The link end is constructed separately, with an open cut edge.
        with self.group():
            yield


def tube_layers(d, w, rp, cap=1, layers=9, outline=None):
    return list(tube(d, w, rp, layers, maximum(.28, w*.07) if outline is None else outline, cap))


@contextmanager
def compact_expressions():
    """Intern long intermediate geometry expressions once in topological order."""
    bindings, names = {}, {}
    original = Expr.__str__
    def compact(value):
        source = original(value)
        if len(source) < 65:
            return source
        if source not in names:
            key = f"v{len(names)}"
            names[source] = key
            bindings[key] = source
        return names[source]
    with patch.object(Expr, "__str__", compact):
        yield bindings


def motif(fn, pal, index=0, draws=None, **overrides):
    """Run one lattice iteration of the art, preserving local drawing order."""
    c = MotifCanvas()
    carrier, top = [], []
    def rng(seed, kind, k):
        return (draws[i] if draws and i in draws else random(i)
                for i in range(1, 257))
    def cylinder(c, sp, w, rp, s0=0, s1=None, cap=1, layers=9, light=-1, outline=None, d=0):
        assert (s0, s1, light) == (0, None, -1)
        if fn is art_c.picket_fence:
            w *= W
        (top if c.ops else carrier).extend(tube_layers(d, w, rp, cap, layers, outline))
    def frame(c, sp, shift, rot=0, d=0):
        if shift:
            @contextmanager
            def shifted():
                outer = c.ops
                c.ops = []
                with c.group(translate=(0, d), rotate=rot):
                    yield
                outer.append(dict(group=dict(shift=shift), layers=c.ops))
                c.ops = outer
            return shifted()
        return c.group(translate=(0, d), rotate=rot)
    def ground(c, sp, col="#3a2a18", w=.5, alpha=.5):
        ground_width = w if fn is art_d.coin_stack else w * W
        top.append(rail(0, col, ground_width, 5, alpha))
    patches = dict(units=lambda *args: [(index, 0)], unit_rng=rng, frame=frame,
                   tube_sp=cylinder, ground=ground, R=pal.ramp, PAL=pal, rrect_segs=round_rect)
    patches.update(overrides)
    with patch.dict(fn.__globals__, patches):
        fn(c, Spine(), 0, P, S)
    if carrier:
        pal.entry["carrier"] = carrier
    if top:
        pal.entry["carrier_top"] = top
    return c.ops


def links(fn, pal, paper):
    # Both references use two clockwise subpaths with even-odd fill. Reverse
    # the inner stadium to encode the hole using the engine's winding rule.
    face = motif(fn, pal)
    path = face[0]["path"]
    split = next(i for i, cmd in enumerate(path[1:], 1) if cmd[0] == "M")
    inner = path[split:-1]
    rev = [["M", *inner[-1][-2:]]]
    for cmd, prev in zip(reversed(inner[1:]), reversed(inner[:-1])):
        rev.append([cmd[0], *cmd[3:5], *cmd[1:3], *prev[-2:]] if cmd[0] == "C" else ["L", *prev[-2:]])
    face[0]["path"] = path[:split] + rev + [["Z"]]
    bar, tip = motif(fn, pal, 1)
    # Slice the left end of the stadium on its two straight edges.
    width, height, cut = (S*1.8, P*.3, P*.39) if paper else (S*1.05+1.6, P*.62*.34+.6, 2.4)
    radius = height/2
    cut_x = -width/2 + cut
    # Draw just the clipped arc and straight sides, leaving the cut edge
    # unstroked. The cubic tangent factor is (4/3)*tan(sweep/4).
    cap_env = {"radius": radius, "cx": -width/2+radius,
               "arcX": call("min", 0, cut-radius), "arcY": "sqrt(max(0,radius*radius-arcX*arcX))",
               "z": "radius-arcX", "bend": "(4/3)*arcY/max(.000001,z+sqrt(2*radius*z))"}
    cap = [["M", cut_x, "arcY"], ["L", "cx+arcX", "arcY"],
           ["C", "cx+arcX-bend*arcY", "arcY+bend*arcX", "cx-radius", "bend*radius", "cx-radius", 0],
           ["C", "cx-radius", "-bend*radius", "cx+arcX-bend*arcY", "-arcY-bend*arcX", "cx+arcX", "-arcY"],
           ["L", cut_x, "-arcY"]]
    redraw = [dict(tip, path=cap+[["Z"]], stroke=None), dict(tip, path=cap, fill=None)]
    odd = "mod(k,2)"
    if paper:
        return [unit([conditional([bar], odd)]), unit([conditional(face, "1-mod(k,2)")]),
                unit([dict(conditional(redraw, odd), let=cap_env)])]
    return [unit([conditional(face, "1-mod(k,2)"), conditional([bar], odd)]),
            unit([dict(conditional(redraw, odd), let=cap_env)])]


def bamboo(pal):
    rp = pal.ramp("bamboo")
    leaf = pal.ramp("leaf")
    pal.entry["carrier"] = tube_layers(0, P, rp, 0)
    pal.entry["carrier"][0]["w"] = P + .56*(W-1)
    result = []
    for d in (-.28, .12, .33):
        result.append(unit(as_rail([rail(P*d, rp[0], .16, 4, .22, start=0, end=5)]),
                           **{"from": -(d*40 % 12), "advance": 12}))
    joints = [dict(shape="spine_line", pts=[(s, 0, -P*h), (s, 0, P*h)], stroke=rp[i], w=w, alpha=a, cap=5)
              for s, h, i, w, a in ((0, .56, 0, 1.55, 1), (0, .56, 3, .95, 1),
                                      (-.6, .46, 4, .25, .8), (.9, .5, 1, .3, .7))]
    def leaves(c):
        side = Expr("1-2*mod(floor(k/2),2)")
        c.line(0, side*P*.5, 1.4, side*P*.95, stroke=rp[0], width=.6, capjoin=1)
        for i, angle in enumerate((-30, 8, 46), 1):
            length = P*(1.15+.35*random(i, "k+1000"))
            art_b.draw_leaf(c, 1.4, side*P*.95, (80+angle)*side, length, length*.15, leaf, 2)
    return result+[unit(joints), unit([conditional(trace(leaves), "1-mod(k,2)")])]


def ornaments(fn, pal):
    pal.ramp("steel")
    pal.entry["carrier"] = [dict(type="sag", depth=S*.12, w=.5*W, ramp="steel")]
    def one(i):
        layers = motif(fn, pal, draws={1: (i+.5)/3}, sag_wire=lambda *args: None)
        if i == 1:
            # Trim the stripe at the bauble's circular side walls.
            layers[-2]["path"] = [["M", -.496*P, P*1.42-.013*P],
                                  ["C", -.165*P, P*1.553, .165*P, P*1.553, .496*P, P*1.42-.013*P]]
        return layers
    return [unit(variants(3, "floor(3*r1)", one))]


def bunting(pal):
    rp = pal.cyc("flag", 0)
    # Supports on every fourth flag, including partial spans at open ends.
    def sag(var):
        i = f"floor(({var}-origin)/(4*period))"
        a = f"max(0,origin+4*period*{i})"
        b = f"min(L,origin+4*period*({i}+1))"
        return f"P*.88*({var}-{a})*({b}-{var})/max(.000001,({b}-{a})**2)"
    pal.entry["carrier"] = [rail(sag("t"), "#3b3f48", .6*W, 5)]
    w, h = P*.52, P*.86
    def flag(c):
        path = [("M", (-w/2, 0)), ("L", (w/2, 0)), ("C", (w*.38, h*.35), (w*.12, h*.75), (0, h)),
                ("C", (-w*.12, h*.75), (-w*.38, h*.35), (-w/2, 0)), ("Z",)]
        g = c.lingrad(-w/2, 0, w/2, h*.7, [(0, rp[3]), (.55, rp[2]), (1, rp[1])])
        c.path(path, fill=g, stroke=rp[0], width=.26, capjoin=5)
        c.line(-w*.35, h*.08, w*.35, h*.08, stroke=rp[0], width=.3)
        c.path([("M", (-w*.1, h*.2)), ("C", (-w*.05, h*.45), (0, h*.6), (0, h*.8))],
               fill=None, stroke=rp[4], width=.25, alpha=.35)
        c.line(-w*.46, .35, w*.46, .35, stroke=rp[4], width=.2, alpha=.5)
    return [unit(trace(flag), offset=sag("s"))]


def quilt(pal):
    pal.entry["ramps"] = {"quilt": dict(lib="quilt", accent=True)}
    purple, yellow = slots("quilt"), core.ramp_from("#eac66b")
    dark, paper = pal.ramp("dark"), pal.ramp("paper")
    bands, dots, stitches = [], [], []
    for row, (side, rp, colour) in enumerate(((-1, yellow, "#b5532f"), (1, purple, "#e7dcff"))):
        edge = side*.78*P
        bands.extend([dict(type="band", d0=0, d1=edge, fill=rp[2]), rail(edge, rp[1], .5, 4, .7)])
        key = "k+5000" if row else "k"
        dots.append(unit([dict(shape="circle", x=0, y=0, r=.36, fill=colour, alpha=.7)],
                         advance=2.4, until="2.4*floor(L/2.4)", shift=random(1, key)*Expr("L")-Expr("s"),
                         offset=(.12+.76*random(2, key))*edge))
        layers = [dict(shape="spine_line", pts=[(sign*S*.36, x, edge*.5+y) for sign in (-1, 1)],
                       stroke=col, w=w, alpha=a, cap=5)
                  for x, y, col, w, a in ((.2, .3, dark[1], 1, .3), (0, 0, "#3b2a55" if row else "#6b3a1d", .8, 1),
                                      (-.1, -.15, "#ffffff", .22, .55))]
        stitches.append(unit(layers, phase=row*.5))
    pal.entry["carrier"] = bands+[rail(0, dark[2], .7*W, 4, .4), rail(.5, paper[4], .3*W, 4, .6)]
    return dots+stitches


def zipper(pal):
    st, dk = pal.ramp("steel"), pal.ramp("dark")
    carrier, units = [], []
    for side in (-1, 1):
        carrier += [rail(side*.33*P, dk[2], .34*P+.4*(W-1)), rail(side*.33*P, dk[3], .34*P-.4)]
        units.append(unit(as_rail([rail(side*(P/2-.6), dk[1], .3, 4, .8, start=0, end=.9)]), advance=1.8))
        for opened in (False, True):
            tip = side*(P*.16-P*.17) if opened else -side*.05*P
            a = side*(P*.16-.1)
            y0, y1 = call("min", a, tip), call("max", a, tip)
            layers = [dict(shape="rect", x=-S*.42, y=y0, w2=S*.84, h=y1-y0, r=S*.22,
                           fill=st[2], stroke=st[0], w=.22),
                      dict(shape="rect", x=-S*.3, y=y0+.15, w2=S*.22, h=maximum(.1, y1-y0-.3), r=S*.1,
                           fill=st[4], alpha=.85)]
            parity = "mod(k,2)" if side < 0 else "(1-mod(k,2))"
            units.append(unit([conditional(layers, "sel(.22*L-s,1,0)" if opened else f"sel(.22*L-s,0,{parity})")]))
    pal.entry["carrier"] = carrier
    def slider(c):
        grad = c.lingrad(0, -P*.4, 0, P*.4, [(0, st[4]), (.5, st[2]), (1, st[1])])
        c.polygon([(-S*1.1, -P*.38), (S, -P*.26), (S, P*.26), (-S*1.1, P*.38)],
                  fill=grad, stroke=st[0], width=.3, capjoin=5)
        for x, y, w, h, r, fill, stroke, sw in ((-S*.45, -P*.13, S*1.6, P*.26, P*.1, dk[2], dk[0], .2),
                                          (-S*2.4, -P*.1, S*1.9, P*.2, P*.09, grad, st[0], .26)):
            c.path(round_rect(x, y, w, h, r), fill=fill, stroke=stroke, width=sw)
        c.circle(-S*2, 0, P*.05, fill=dk[2], stroke=None)
    return units+[unit(trace(slider), at=".22*L")]


def stonework(pal, wall):
    st = pal.ramp("stone")
    # Ties-to-even rounding in the reference row count.
    ratio = "P/5" if wall else "GAP/(P*.9)"
    rows = f"max(2,round({ratio}))"
    pal.entry["let"] = {"courses": rows, "rh": ("P" if wall else "GAP")+"/courses"}
    index = "1000+row*400+k" if wall else "(k+mod(row,2))*7+row"
    def r(n):
        return random(n, index)
    env = {}
    def bind(name, value):
        env[name] = value
        return Expr(name)
    if wall:
        pal.entry["carrier"] = [dict(type="band", d0=-P, d1=0, fill=st[0])]
        pal.entry["carrier_top"] = [rail(-P, st[1], .5, 4, .5), rail(0, st[0], .6, 4, .5)]
        length = bind("length", S*(.62+.7*r(1)))
        centre = bind("centre", Expr("min(L,max(0,s+length/2))"))
        h = bind("height", Expr("rh")*(.84+.14*r(2)))
        y = bind("top", Expr("-row*rh-(rh-height)/2-height"))
        def point(u, v):
            # The reference samples the spine with clamping even for end stones.
            x = call("min", "L", call("max", 0, Expr("s")+.45*W+(length-.9*W)*u))-centre
            return x, y+h*v
        pts = []
        for i, (u, v) in enumerate(((0, .12), (.5, 0), (1, .1), (1.03, .5), (1, .92), (.5, 1.02), (0, .9), (-.03, .5))):
            j = bind(f"j{i}", (r(3+i)-.5)*.12)
            pts.append(point(u+j, v+j))
        tone = r(11)
        base = bind("base", mix(st[2], call("sel", tone-.5, "#000000", "#ffffff"), call("abs", tone-.5)*.9))
        def draw(c):
            grad = c.lingrad(*point(.5, 0), *point(.5, 1), [(0, mix(base, st[4], .35)), (.55, base), (1, mix(base, st[0], .4))])
            c.path(core.smooth_closed(pts), fill=grad, stroke=st[0], width=.35, capjoin=5)
            c.line(*point(.2, .2), *point(.55, .12), stroke=st[4], width=.35, alpha=.6)
        return [unit(trace(draw), rows="courses", let=env, advance="length", shift="centre-s",
                     **{"from": "-period*rand(SD,KIND,row,1)+mv+phase*period+period*floor(-mv/period-phase)"})]
    pal.entry["carrier"] = [rail(0, st[0], GAP+.6*W), rail(0, mix(st[1], st[0], .35), GAP)]
    w = bind("wStone", S*(.9+.09*r(1))/2)
    h = bind("hStone", Expr("rh")*(.88+.08*r(2))/2)
    pts = []
    for i in range(8):
        jitter = bind(f"j{i}", 1-.18*r(3+i))
        a = i*math.pi/4+.3
        pts.append((w*jitter*(math.cos(a)*1.05), h*jitter*(math.sin(a)*1.05)))
    tone = r(12)
    base = bind("base", mix(st[2], call("sel", tone-.5, st[1], st[3]), call("abs", tone-.5)*.9))
    def draw(c):
        grad = c.radgrad(-w*.35, -h*.45, w*1.3, [(0, mix(base, st[4], .35)), (.6, base), (1, mix(base, st[0], .45))])
        c.path(core.smooth_closed(pts), fill=grad, stroke=st[0], width=.26*W, capjoin=5)
        c.path([("M", (-w*.55, -h*.45)), ("C", (-w*.3, -h*.78), (w*.1, -h*.82), (w*.35, -h*.62))],
               fill=None, stroke=st[4], width=.28, alpha=.6, capjoin=1)
    # On an open spine the extra half-period can introduce an anchor before k=0.
    return [unit(trace(draw), rows="courses", phase="mod(row,2)/2", let=env,
                 offset=Expr("-GAP/2+rh*(row+.5)")+(r(11)-.5)*.4)]


def wood_grain(pal):
    wd = pal.ramp("wood")
    carrier = [dict(type="band", d0=-P/2, d1=P/2, fill=wd[2]),
             rail(-P*.36, wd[3], P*.3, 4, .45), rail(P*.38, wd[1], P*.28, 4, .4)]
    for i in range(11):
        sample = {"grain": f"P*({i}+.5)/11-P/2", "near": "floor((t-origin)/period+.5)"}
        offsets = []
        for j, delta in enumerate((-1, 0, 1)):
            key = f"near+({delta})"
            sample[f"s{j}"] = f"origin+({key})*period"
            sample[f"dx{j}"] = f"t-s{j}-(rand(SD,KIND,{key},1)-.5)*14"
            sample[f"dy{j}"] = f"grain-(rand(SD,KIND,{key},2)-.5)*P*.45"
            sample[f"kr{j}"] = f"1.4+rand(SD,KIND,{key},3)*1.2"
            exponent = f"((dx{j}/(5*kr{j}))**2+(dy{j}/(2.6*kr{j}))**2)/2"
            # (1+x/256)^-256 approaches exp(-x), using integer powers only.
            sample[f"bend{j}"] = f"sel(s{j},0,sel(L-s{j},0,sel(dy{j},-1,1)*1.6*kr{j}/(1+min(60,{exponent})/256)**256))"
            offsets.append(f"bend{j}")
        d = "+".join(["grain", *offsets, f".35*noise(SD+{i},KIND,t,23)"])
        carrier.append(rail(f"max(-P/2,min(P/2,{d}))", wd[1 if i%3 else 0], .18+.08*(i%3), 5, .55, step=10, sample=sample))
    pal.entry["carrier"] = carrier
    pal.entry["carrier_top"] = [rail(d, wd[slot], w, 4, a) for d, slot, w, a in
                              ((-P/2+.25, 4, .35, .7), (P/2-.2, 0, .5, .7), (-P/2, 0, .5*W, 1), (P/2, 0, .5*W, 1))]
    knots = [dict(shape="ellipse", x=0, y=0, rx=f"kr*{3-.55*q}", ry=f"kr*{1.35-.24*q}",
                fill=wd[0] if q == 3 else None, stroke=wd[0], w=.22, alpha=.8-.1*q) for q in range(4)]
    def nails(c):
        for d in (-.28*P, .28*P):
            c.circle(0, d, .55, fill=c.radgrad(-.2, d-.2, .8, [(0, "#e8ecf1"), (1, "#6b7280")]), stroke=wd[0], width=.15)
    return [unit(knots, let={"kr": "1.4+r3*1.2"}, shift="(r1-.5)*14", offset="(r2-.5)*P*.45"),
            *[unit(trace(nails), at=at) for at in ("min(2.6,L)", "max(0,L-2.6)")]]


def electric(pal):
    st = pal.ramp("steel")
    # The two end spans have virtual supports one period outside the path.
    pal.entry["carrier"] = []
    for hh in (.34, .62, .9):
        sample = {"i": "floor((t-origin)/period)", "a": "origin+i*period", "b": "a+period",
                "left": "sel(a,-period,a)", "right": "sel(L-b,L+period,b)", "f": "(t-left)/(right-left)"}
        d = f"-P*{hh}+P*.14*f*(1-f)"
        pal.entry["carrier"] += [rail(d, st[i], w*W, 5, a, sample=sample, step=6) for i, w, a in ((0, .75, 1), (2, .45, 1), (4, .18, .9))]
    def post(c, k):
        art_d.rr(c, -P*.035, -P-1, P*.07, P+1.5, .15, art_d.hg(c, -P*.035, P*.035, st), st[0], .25)
        for hh in (.34, .62, .9):
            art_d.rr(c, -P*.06, -P*hh-P*.05, P*.12, P*.1, P*.04, "#f5c518", "#8a6a00", .22)
        if k%2 == 0:
            y = -P*1.08
            art_d.rr(c, -P*.2, y-P*.24, P*.4, P*.24, P*.04, "#ffd21f", "#1b1f2a", .3)
            c.polygon([(x*P, y+b*P) for x, b in ((.02, -.22), (-.07, -.09), (-.01, -.09), (-.04, -.02), (.07, -.14), (.01, -.14))],
                      fill="#1b1f2a", stroke=None)
        if k%3 == 0:
            c.polyline([(P*.1, -P*.62), (P*.2, -P*.56), (P*.17, -P*.66), (P*.3, -P*.6)], stroke="#bfe6ff", width=.45)
            c.circle(P*.2, -P*.61, P*.09, fill=c.radgrad(P*.2, -P*.61, P*.09, [(0, "#ffffffcc"), (1, "#7fc8ff00")]), stroke=None)
    pal.entry["carrier_top"] = [rail(0, "#3a2a18", .5, 5, .5)]
    return [unit(variants(6, "mod(k,6)", lambda i:trace(post, i)))]


def lattice(pal):
    pp = pal.ramp("paper")
    carrier = [dict(type="band", d0=-P, d1=0, fill="#00000010")]
    for direction in (1, -1):
        d0, d1 = (-.5, -P+.5) if direction == 1 else (-P+.5, -.5)
        for w, c in ((1.5+.85*W, "#534d43"), (1.5, pp[1]), (.42, pp[3])):
            carrier.append(dict(stripe(S, P-1, d0, d1, w, c), shift=.5))
    for d in (-P, -.6):
        carrier += tube_layers(d, 1.65, pp, 0, 5, .45)
    pal.entry["carrier"] = carrier


def ocean(pal):
    sea = pal.ramp("sea")
    pal.entry["let"] = {"wavePitch": "period"}
    pal.entry["carrier"] = []
    for ph, amp, slot, bot in ((.5, .225, 1, .3), (0, .3, 2, 0)):
        q = f"((t-mv)/wavePitch-phase+{ph})"
        d = f"-P*.55-P*{amp}*(sin({math.tau}*{q})+.35*sin({2*math.tau}*{q}+1))"
        pal.entry["carrier"] += [dict(type="ribbon", d0=d, d1=P*bot, step="period/4", gradient=[-P*1.2, P*bot],
                                      stops=[(0, mix(sea[slot], sea[3], .40)), (.45, sea[slot]), (1, mix(sea[slot], sea[0], .68))]),
                                 rail(d, sea[0], 1.15*W, 5, step="period/4"), rail(d, sea[4], .5*W, 5, .95, step="period/4")]
    pal.entry["carrier_top"] = [rail(d+"+.7", sea[3], .55, 5, .8, step="period/4"),
                              rail(P*.3, sea[0], .8, 5)]
    spray = [dict(shape="circle", x=(random(3*i+1)-.5)*2.2, y=-.3-1.4*random(3*i+2), r=.2+.24*random(3*i+3),
                fill=sea[4], alpha=.95) for i in range(4)]
    # Sample the same crest even when the spray lattice is fitted independently.
    offset = d.replace("(t-mv)", "(s-mv)")
    return [unit(spray, every=S/2, rot="fixed", offset=offset)]


def convert(kind):
    fn = art_all.recipe(catalogue_v02, kind)
    controls = {k:p.default for k, p in signature(fn).parameters.items() if k in ("PS", "PP", "GAP", "SD")}
    entry = dict(v=1, kind=kind, name=catalogue_v02.C[kind]["name"], tier="recipe", controls=controls)
    pal = ArtPalette(entry)
    def one(index=0, **kw):
        return motif(fn, pal, index, **kw)

    if kind in (101, 141):
        units = links(fn, pal, kind == 141)
    elif kind == 109:
        pal.ramp("rope")
        entry["carrier"] = [dict(type="rope3", w=4.4*W, pitch="period", amplitude="(P-P/1.85)/2", phase="phase", ramp="rope")]
        units = []
    elif kind == 129:
        units = bamboo(pal)
    elif kind == 138:
        units = ornaments(fn, pal)
    elif kind == 139:
        units = bunting(pal)
    elif kind == 144:
        units = quilt(pal)
    elif kind == 145:
        units = [unit(one())]
    elif kind == 155:
        units = zipper(pal)
    elif kind in (156, 172):
        units = stonework(pal, kind == 172)
    elif kind == 157:
        units = wood_grain(pal)
    elif kind == 169:
        units = [unit(one())]
        pp = slots("paper")
        entry["carrier_top"] = [layer for d in (-.88, -.60, -.32) for layer in
                              tube_layers(d*P, 2.52*W, (slots("wood")[0], pp[0], pp[1], pp[2], pp[3]), 0, 6, .43)]
        entry["carrier_top"].append(rail(0, "#3a2a18", .6, 5, .6))
    elif kind == 171:
        post = one(0)
        scroll, regular = one(1)[0], one(2)
        for bars in (post, regular):
            bars[0]["w"] = .2*W
        units = [unit([conditional([scroll], "sel(abs(mod(k,3)-1)-.5,1,0)")]),
               unit([conditional(post, "1-min(1,mod(k,6))"), conditional(regular, "min(1,mod(k,6))")])]
    elif kind == 174:
        units = electric(pal)
    elif kind == 176:
        lattice(pal)
        units = []
    elif kind == 179:
        with compact_expressions() as bindings:
            layers = json.loads(json.dumps(one(), default=serialize))
        units = [unit(layers, let=bindings)]
    elif kind == 182:
        def cactus(i):
            if i%3 == 2:
                return one(i)
            layers = one(i, draws={2:1})
            return layers[:-2]+[conditional(layers[-2:], "sel(.4-r2,1,0)")]
        units = [unit(variants(6, "mod(k,6)", cactus))]
    elif kind == 184:
        def stack(n):
            return one(draws={1:(n+.5)/5}, R=lambda _:pal.cyc("coin", 0))
        units = [unit(variants(5, "floor(r1*5)", stack))]
    elif kind == 190:
        units = [unit(variants(4, "mod(k,4)", one))]
    elif kind == 191:
        units = [unit(variants(2, "mod(k,2)", one))]
    elif kind == 192:
        units = [unit(one(draws={1:0, 2:0}))]
        for half in (0, 1):
            for n in range(1, 7):
                draws = {1: 0, 2: 0}
                draws[half+1] = (n+.5)/7
                layers = one(draws=draws)[5:]
                units[0]["layers"].append(conditional(layers, f"sel(abs(floor(r{half+1}*7)-{n})-.5,1,0)"))
    elif kind == 193:
        units = [unit(variants(12, "mod(k,12)", one))]
    elif kind == 197:
        units = ocean(pal)
    else:
        raise ValueError(f"unsupported kind {kind}")
    if units:
        entry["units"] = units
    return entry


if __name__ == "__main__":
    import sys
    class Math(TraceMath):
        @staticmethod
        def hypot(x, y):
            return call("sqrt", x*x+y*y)
    add = Expr.__add__
    divide = Expr.__truediv__
    def plus(x, y):
        return call("alpha", x, .8) if y == "cc" else add(x, y)
    def div(x, y):
        return Expr(f"({x})/({y})") if isinstance(y, Expr) else divide(x, y)
    def abs_(x):
        return call("abs", x) if isinstance(x, Expr) else abs(x)
    def stroke(c, segs, col, w, cap=1, dash=(), off=0, alpha=1., join=1):
        if dash:
            # The cactus has short pale thorns along each rib.
            (x, y), (x1, y1) = [seg[1] for seg in segs]
            for i in range(1, 11):
                t = i/11
                c.line(x+(x1-x)*t, y+(y1-y)*t, x+(x1-x)*t, y+(y1-y)*t-.25,
                       stroke=col, width=w, alpha=alpha, capjoin=cap)
        else:
            art_a.S(c, segs, col, w, cap, alpha=alpha, join=join)
    with ExitStack() as stack:
        stack.enter_context(patch.object(Expr, "__add__", plus))
        stack.enter_context(patch.object(Expr, "__truediv__", div))
        stack.enter_context(patch.object(Expr, "__abs__", abs_, create=True))
        for mod in (art_b, art_c, art_d, core):
            stack.enter_context(patch.dict(vars(mod), dict(math=Math(), max=maximum, mix=mix,
                                               S=stroke, rrect_segs=round_rect)))
        for kind in (map(int, sys.argv[1:]) if sys.argv[1:] else KINDS):
            entry = convert(kind)
            slug = "-".join(re.findall(r"[^\W_]+", entry["name"]))
            output = ART/"recipes"/f"{kind}-{slug}.json"
            source = json.dumps(entry, indent=2, default=serialize)
            source = re.sub(r'(?m)^( +)\[\n( +"[MLCZ]"(?:,\n +[^\n]+)*)\n +\]',
                          lambda m:m[1]+"["+" ".join(line.strip() for line in m[2].splitlines())+"]", source)
            output.write_text(source+"\n", encoding="utf-8")
