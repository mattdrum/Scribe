"""Empirical byte-cost probe: one instance of each SCRIBE V1 feature on a bare 640x520 canvas.

Usage: .venv-scribe/bin/python research/card-gen/gen/probe_toolbox.py
Prints: feature | total file bytes | delta vs baseline. All probes are throwaway (not saved).
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", ".."))
from scribe.builder import Builder
from scribe.format import encode, as_file
import scribe.maps as maps

BASE = 640 * 520  # not used; canvas size only


def size_of(build_fn):
    b = Builder(640, 520)
    build_fn(b)
    data = as_file(encode(b.build()))
    return len(data)


PROBES = {}

def probe(name):
    def deco(fn):
        PROBES[name] = fn
        return fn
    return deco


@probe("baseline (empty canvas)")
def _(b): pass

@probe("+ rect")
def _(b): b.rect(10, 10, 50, 30)

@probe("+ rrect rounded")
def _(b): b.rect(10, 10, 50, 30, r=8)

@probe("+ circle")
def _(b): b.circle(40, 25, 20)

@probe("+ ellipse")
def _(b): b.ellipse(40, 25, 30, 15)

@probe("+ arc (90 deg)")
def _(b): b.arc(40, 25, 20, 0, 90)

@probe("+ line")
def _(b): b.line(10, 10, 60, 40)

@probe("+ polyline (6 pts)")
def _(b): b.polyline([(10, 10), (30, 50), (50, 20), (70, 50), (90, 20), (110, 50)])

@probe("+ polygon closed (6 pts)")
def _(b): b.polygon([(10, 10), (30, 50), (50, 20), (70, 50), (90, 20), (110, 50)])

@probe("+ path cubic x2")
def _(b):
    p = b.path(10, 40)
    p.cubic((30, 0), (50, 80), (70, 40))
    p.cubic((90, 0), (110, 80), (130, 40))
    p.end()

@probe("+ path catmull closed (6 pts)")
def _(b):
    p = b.path(20, 20)
    p.catmull([(20, 20), (60, 10), (90, 40), (70, 80), (30, 70)], closed=True)
    p.end()

@probe("+ text 'Hello' tsize=20")
def _(b): b.text(10, 30, "Hello")

@probe("+ text font=scripts size=9")
def _(b): b.text(10, 30, "curved", font=11, size=9)   # FONTS[11] = cursive

@probe("+ texpath on cubic")
def _(b):
    p = b.path(20, 60)
    p.cubic((80, 0), (140, 120), (200, 60))
    p.text("text along path", align="mid")

@probe("+ table 3x2 size=9")
def _(b): b.table(10, 10, [60, 80], 24, [["A", "B"], ["c", "d"], ["e", "f"]], size=9)

@probe("+ field (form slot)")
def _(b): b.field(10, 30, 1)   # fid is an int slot id

@probe("+ lingrad def + filled rect")
def _(b):
    g = b.lingrad(0, 0, 0, 520, [(0.0, "#0b1026"), (1.0, "#4d7cfe")])
    b.rect(10, 10, 300, 200, fill=g)

@probe("+ radgrad def + filled circle")
def _(b):
    g = b.radgrad(80, 60, 50, [(0.0, "#fff"), (1.0, "#ffd166")])
    b.circle(80, 60, 45, fill=g)

@probe("+ hatch def + filled rect")
def _(b):
    h = b.pal.hatch("/", 6, 1, "#2e7d4f", "#ffffff")
    b.rect(10, 10, 120, 80, fill=h)

@probe("+ pattern def + filled rect")
def _(b):
    p = b.pal.pattern(16, 16, [("CIRCLE", (8, 8), 3)])
    b.rect(10, 10, 120, 80, fill=p)

@probe("+ alpha state + rect")
def _(b):
    b.style(alpha=128)
    b.rect(10, 10, 50, 30)

@probe("+ dash state + line")
def _(b):
    b.style(dash=(6, 4))
    b.line(10, 30, 200, 30)

@probe("+ markers arrow on line")
def _(b):
    b.markers(end="arrow", size=8)
    b.line(10, 30, 200, 30)

@probe("+ group transform (translate+rotate) rect")
def _(b):
    with b.group(translate=(50, 50), rotate=45):
        b.rect(0, 0, 60, 30)

@probe("+ symbol def + use x3")
def _(b):
    s = b.symbol(1)   # symbol ids are bare ints (no name table)
    s.polygon([(10, 0), (20, 8), (40, 8), (25, 18), (30, 36), (10, 24), (-10, 36), (5, 18), (-10, 8), (10, 8)],
              fill="#ffd166")
    b.use(1, 20, 20)
    b.use(1, 120, 60, scale=0.5)
    b.use(1, 240, 30, scale=1.5)

@probe("+ repeat x5 (circles)")
def _(b):
    with b.repeat(5, dx=30):
        b.circle(20, 30, 10)

@probe("+ clip rect + shape")
def _(b):
    b.clip_rect(10, 10, 80, 60)
    b.circle(40, 40, 50)

@probe("+ qr (data='test')")
def _(b): b.qr(10, 10, 3, "test")

@probe("+ link rect")
def _(b): b.link(10, 10, 80, 24, "https://example.org")

@probe("+ animation: obj + timeline + track tx")
def _(b):
    with b.obj(1, (50, 50)):   # object ids are bare ints
        b.rect(0, 0, 30, 30)
    b.timeline(3.0)
    b.track(1, "tx", [(0, 0), (3, 200)], ease="smooth")

@probe("+ audio: CW 'CQ' at t=0")
def _(b):
    a = b.audio()
    a.cw(0, "CQ")

@probe("+ mapview + 2 waypoints + route + draw_route (FN31pr)")
def _(b):
    m = maps.MapBuilder(b)
    m.view(20, 60, 400, 300, bounds=(41.55, -72.95, 41.75, -72.65), basemap="land")
    w1 = m.waypoint(41.648, -72.797, name="Newington CT")
    w2 = m.waypoint(41.700, -72.720, name="Summit")
    r = m.route([w1, w2], name="drive")
    m.draw_route(r)

@probe("+ map furniture: rings + scale + north + legend")
def _(b):
    m = maps.MapBuilder(b)
    m.view(20, 60, 400, 300, bounds=(41.55, -72.95, 41.75, -72.65))
    w1 = m.waypoint(41.648, -72.797, name="Newington CT")
    m.rings(41.648, -72.797, 5, 3)
    m.scale()
    m.north()
    m.legend("br", [("dot", b.color("#ff0000"), "base"), ("line", b.color("#00ff00"), "route")])

@probe("+ 3d: extrude + camera + light + draw3d")
def _(b):
    b.extrude(1, [(0, 0), (120, 0), (120, 70), (0, 70)], depth=40)
    b.camera(yaw_deg=30, pitch_deg=20)
    b.light()
    b.draw3d(1, 300, 250, scale=1.5)

@probe("+ image op (2x2 png)")
def _(b):
    import base64
    tiny = base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAIAAAACCAYAAABytg0kAAAAEklEQVR4nGP8z8DwnwEK"
        "oIwWAP5ZB1dYXvGmAAAAAElFTkSuQmCC")
    b.image(10, 10, 20, 20, tiny)

@probe("+ layer_def + ops on pass 1")
def _(b):
    b.layer_def(1, "decor")
    with b.layer(1):
        b.rect(10, 10, 50, 30)

@probe("+ multi-page (2nd page)")
def _(b):
    b.text(10, 30, "page one")
    b.new_page("p2")
    b.text(10, 30, "page two")


if __name__ == "__main__":
    base = size_of(PROBES["baseline (empty canvas)"])
    print(f"{'feature':58s} {'total':>6s} {'delta':>6s}")
    for name in PROBES:
        n = size_of(PROBES[name])
        print(f"{name:58s} {n:6d} {n - base:+6d}")
