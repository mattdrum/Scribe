"""End-marker prototype for ADR v02-12 (style sheet only).

Draws the widened end-marker catalogue at a path end, oriented by the path tangent
(curves and waveforms included). Marker size is independent of stroke width; its default
is 4 x stroke width. m = (ux, uy) points from the line toward the tip direction of travel
at the end (for the start marker, the direction pointing out of the line)."""
import math

INK = "#1b1f2a"

# id -> (name, group)
MARKERS = {
    0: ("none", "basic"),
    1: ("filled arrow", "arrow"), 2: ("open arrow", "arrow"),
    3: ("dot (filled circle)", "shape"), 4: ("bar / tick", "shape"), 5: ("diamond (filled)", "shape"),
    6: ("barb", "arrow"), 7: ("filled barb", "arrow"), 8: ("open square", "shape"), 9: ("filled square", "shape"),
    10: ("tee", "shape"), 11: ("half-arrow left", "arrow"), 12: ("half-arrow right", "arrow"),
    13: ("open diamond", "shape"),
    14: ("double arrow", "arrow"), 15: ("concave / stealth arrow", "arrow"), 16: ("line-only V", "arrow"),
    17: ("open circle", "shape"), 18: ("slash (dimension tick)", "shape"), 19: ("cross / X", "shape"),
    20: ("star (filled)", "shape"), 21: ("star (open)", "shape"),
    22: ("crow's foot / ERD many", "erd"), 23: ("ERD one", "erd"), 24: ("ERD zero-or-one", "erd"),
    25: ("ERD one-or-many", "erd"), 26: ("ERD zero-or-many", "erd"),
    27: ("ground symbol", "electrical"), 28: ("antenna", "electrical"), 29: ("terminal dot", "electrical"),
    30: ("plug", "electrical"), 31: ("socket", "electrical"), 32: ("bracket", "other"), 33: ("flag", "other"),
}
# how far back from the tip the line stops (in units of marker size), so the line does not show through open markers
BACK = {1: .9, 2: .9, 6: 0, 7: .6, 11: .9, 12: .9, 14: .9, 15: .55, 16: 0,
        3: .5, 5: .5, 8: .7, 9: .7, 13: 1.0, 17: .5, 20: .5, 21: .5, 29: .3}

def draw(c, mtype, t, frm_dir, size, col=INK, w=1.0):
    """t: tip point (the path end). frm_dir: unit tangent pointing INTO the line from the tip
    (i.e. backward along the line)."""
    bx, by = frm_dir; px, py = -by, bx
    s = size
    P = lambda a, b: (t[0] + a * bx + b * px, t[1] + a * by + b * py)   # a > 0 goes back into the line
    def pg(pts, fill):
        c.polygon([P(*q) for q in pts], fill=col if fill else None, stroke=col, width=.5 if fill else w, capjoin=1)
    def pl(pts):
        c.polyline([P(*q) for q in pts], fill=None, stroke=col, width=w, capjoin=1)
    def ln(a, b, d, e, ww=None):
        c.line(*P(a, b), *P(d, e), fill=None, stroke=col, width=ww or w, capjoin=1)
    def circ(a, b, r, fill):
        c.circle(*P(a, b), r, fill=col if fill else "#ffffff", stroke=col, width=w)
    st = c.style(dash=(), capjoin=1)
    if mtype == 0: return
    if mtype == 1: pg([(0, 0), (s, .38 * s), (s, -.38 * s)], True)
    elif mtype == 2: pg([(0, 0), (s, .38 * s), (s, -.38 * s)], False)
    elif mtype == 3: circ(.5 * s, 0, .5 * s, True)
    elif mtype == 4: ln(0, -.5 * s, 0, .5 * s, w + .6)
    elif mtype == 5: pg([(0, 0), (.5 * s, .35 * s), (s, 0), (.5 * s, -.35 * s)], True)
    elif mtype == 6: pl([(s, .45 * s), (0, 0), (s, -.45 * s)])
    elif mtype == 7: pg([(0, 0), (s, .45 * s), (.6 * s, 0), (s, -.45 * s)], True)
    elif mtype == 8: pg([(0, -.35 * s), (.7 * s, -.35 * s), (.7 * s, .35 * s), (0, .35 * s)], False)
    elif mtype == 9: pg([(0, -.35 * s), (.7 * s, -.35 * s), (.7 * s, .35 * s), (0, .35 * s)], True)
    elif mtype == 10: ln(0, -.5 * s, 0, .5 * s, w + .5); ln(0, 0, .6 * s, 0)
    elif mtype == 11: pg([(0, 0), (s, .5 * s), (s, 0)], True)
    elif mtype == 12: pg([(0, 0), (s, -.5 * s), (s, 0)], True)
    elif mtype == 13: pg([(0, 0), (.5 * s, .35 * s), (s, 0), (.5 * s, -.35 * s)], False)
    elif mtype == 14:
        pg([(0, 0), (.8 * s, .38 * s), (.8 * s, -.38 * s)], True)
        pg([(.75 * s, 0), (1.55 * s, .38 * s), (1.55 * s, -.38 * s)], True)
    elif mtype == 15: pg([(0, 0), (s, .4 * s), (.55 * s, 0), (s, -.4 * s)], True)
    elif mtype == 16: pl([(s, .45 * s), (0, 0), (s, -.45 * s)])
    elif mtype == 17: circ(.5 * s, 0, .5 * s, False)
    elif mtype == 18: ln(-.4 * s, -.5 * s, .4 * s, .5 * s, w + .4)
    elif mtype == 19: ln(-.35 * s, -.35 * s, .35 * s, .35 * s); ln(-.35 * s, .35 * s, .35 * s, -.35 * s)
    elif mtype in (20, 21):
        pts = []
        for i in range(10):
            r = .5 * s if i % 2 == 0 else .2 * s
            a = math.pi + i * math.pi / 5  # point toward the tip
            pts.append((.5 * s + r * math.cos(a), r * math.sin(a)))
        pg(pts, mtype == 20)
    elif mtype in (22, 23, 24, 25, 26):
        # ERD: tip is at the entity. crow's foot opens toward the entity (tip).
        if mtype in (22, 25, 26):
            pl([(0, .45 * s), (.8 * s, 0)]); pl([(0, -.45 * s), (.8 * s, 0)]); ln(.8 * s, 0, 1.6 * s, 0)   # branches spread toward the endpoint, stem inside the line
        if mtype in (23, 25):
            ln(.55 * s, -.45 * s, .55 * s, .45 * s, w + .3)
        if mtype in (24, 26):
            circ((1.05 if mtype == 26 else .55) * s, 0, .25 * s, False)
        if mtype == 24:
            ln(.95 * s, -.45 * s, .95 * s, .45 * s, w + .3)
    elif mtype == 27:
        ln(0, -.55 * s, 0, .55 * s, w + .3); ln(.3 * s, -.35 * s, .3 * s, .35 * s, w + .3); ln(.6 * s, -.15 * s, .6 * s, .15 * s, w + .3)
    elif mtype == 28:
        pl([(.7 * s, .5 * s), (0, 0), (.7 * s, -.5 * s)])
    elif mtype == 29: circ(0, 0, .3 * s, True)
    elif mtype == 30:  # plug: filled half-round pointing out
        pts = [(.5 * s * (1 - math.cos(math.pi * i / 16)), .5 * s * math.sin(math.pi * i / 16)) for i in range(17)]
        pg([(0, -.5 * s)] + pts + [(0, .5 * s)], True)
    elif mtype == 31:  # socket: open half-round cup
        pts = [(.5 * s * (1 - math.cos(math.pi * i / 16)), .5 * s * math.sin(math.pi * i / 16)) for i in range(17)]
        pl(pts)
    elif mtype == 32: pl([(0, .5 * s), (0, -.5 * s)]); ln(0, .5 * s, .35 * s, .5 * s); ln(0, -.5 * s, .35 * s, -.5 * s)
    elif mtype == 33: ln(0, 0, 0, .9 * s); pg([(0, .9 * s), (.25 * s, .6 * s), (.5 * s, .9 * s), (.25 * s, .3 * s)], True)
    else:
        raise ValueError(mtype)

def back_off(t, size):
    k = BACK.get(t, 0)
    if t == 14: k = 1.55
    return k * size


def default_marker(width, PS=None, GAP=None, DS=None):
    """Default marker size (grid units) when the marker has no explicit size (costs 0 B).
    Pattern size of the line: DS (dash-plus-decoration kinds 77, 90, 92, 96, 98, 99), else PS, else its gap (GAP), else 4 x WIDTH;
    never below 2 x WIDTH; capped at 63.5."""
    PS = DS if DS else PS
    base = PS if PS else (GAP if GAP else 4.0 * width)
    return min(63.5, max(base, 2.0 * width))
