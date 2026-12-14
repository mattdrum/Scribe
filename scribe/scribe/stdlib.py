"""Standard symbol library (ids 128+), assumed preinstalled at every receiver.
Each symbol is drawn in a 64x64 box centred on (0,0) and inherits the caller's
fill/stroke/width unless it sets its own (std palette colours only)."""
from .builder import _Sub, Palette


class _Owner:
    pal = Palette()


def _sym(fn):
    s = _Sub(_Owner)
    fn(s)
    return s.cur.ops


def tower(s):      # lattice antenna tower
    top, bot, wt, wb = -24, 28, 6, 17
    def hw(y):
        return wt + (wb - wt) * (y - top) / (bot - top)
    s.line(-wt, top, -wb, bot); s.line(wt, top, wb, bot)
    levels = [-24, -11, 2, 15, 28]
    for y in levels:
        s.line(-hw(y), y, hw(y), y)
    for i in range(len(levels) - 1):
        y0, y1 = levels[i], levels[i + 1]
        if i % 2 == 0:
            s.line(-hw(y0), y0, hw(y1), y1)
        else:
            s.line(hw(y0), y0, -hw(y1), y1)
    s.line(-22, 31, 22, 31)
    s.line(0, -24, 0, -32)


def yagi(s):
    s.line(-28, 0, 28, 0)
    for x, h in ((-22, 22), (-10, 18), (2, 15), (14, 13), (24, 11)):
        s.line(x, -h, x, h)
    s.line(0, 0, 0, 30)


def dipole(s):
    s.line(-30, -10, -2, -10); s.line(2, -10, 30, -10); s.line(-2, -10, -2, 30); s.line(2, -10, 2, 30)


def radio(s):
    s.rect(-30, -16, 60, 32, r=4)
    s.circle(-15, 0, 8); s.rect(2, -8, 22, 8); s.circle(8, 8, 2); s.circle(18, 8, 2)


def star(s):
    import math
    pts = []
    for i in range(10):
        r = 30 if i % 2 == 0 else 12
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((r * math.cos(a), r * math.sin(a)))
    s.polygon(pts)


def arrow(s):
    s.polygon([(-28, -8), (8, -8), (8, -20), (30, 0), (8, 20), (8, 8), (-28, 8)])


def house(s):
    s.polygon([(-24, -2), (0, -26), (24, -2), (24, 26), (-24, 26)]); s.rect(-6, 8, 12, 18)


def tent(s):
    s.polygon([(-28, 24), (0, -24), (28, 24)]); s.polyline([(-8, 24), (0, 6), (8, 24)])


def tree(s):
    s.path(0, -28).catmull([(16, -12), (14, 8), (0, 12), (-14, 8), (-16, -12)], closed=True).end(True, True)
    s.rect(-3, 12, 6, 16)


def bolt(s):
    s.polygon([(4, -30), (-14, 4), (0, 4), (-6, 30), (14, -6), (0, -6)])


def check(s):
    s.polyline([(-22, 0), (-6, 18), (24, -20)])


def warning(s):
    s.polygon([(0, -28), (28, 24), (-28, 24)]); s.line(0, -10, 0, 8); s.circle(0, 15, 2)


def globe(s):
    s.circle(0, 0, 28); s.ellipse(0, 0, 12, 28); s.line(-28, 0, 28, 0)
    s.path(-24, -14).quad((0, -8), (24, -14)).end(fill=False)
    s.path(-24, 14).quad((0, 8), (24, 14)).end(fill=False)


def sun(s):
    import math
    s.circle(0, 0, 12)
    for i in range(8):
        a = i * math.pi / 4
        s.line(18 * math.cos(a), 18 * math.sin(a), 28 * math.cos(a), 28 * math.sin(a))


def cloud(s):
    s.path(-26, 12).catmull([(-28, 0), (-18, -8), (-10, -18), (4, -20), (14, -10), (24, -8), (30, 4), (24, 14)], closed=True).end(True, True)


def mic(s):
    s.rect(-8, -28, 16, 32, r=8); s.arc(0, -4, 16, 0, 180); s.line(0, 12, 0, 26); s.line(-12, 26, 12, 26)


STDLIB_FUNCS = [tower, yagi, dipole, radio, star, arrow, house, tent, tree, bolt, check,
                warning, globe, sun, cloud, mic]
STDLIB = {128 + i: _sym(f) for i, f in enumerate(STDLIB_FUNCS)}
STDLIB_IDS = {f.__name__: 128 + i for i, f in enumerate(STDLIB_FUNCS)}


# ====================================================================== schematic library (lib 5)
# Ids 256-287. Two-terminal parts are horizontal with pins at (-32, 0) and (32, 0).
def _zig(s, x0, x1, n=6, a=8):
    pts = [(x0, 0)] + [(x0 + (x1 - x0) * (i + .5) / n, -a if i % 2 == 0 else a) for i in range(n)] + [(x1, 0)]
    s.polyline(pts)


def resistor(s):
    s.line(-32, 0, -20, 0); _zig(s, -20, 20); s.line(20, 0, 32, 0)


def capacitor(s):
    s.line(-32, 0, -4, 0); s.line(-4, -14, -4, 14); s.line(4, -14, 4, 14); s.line(4, 0, 32, 0)


def capacitor_pol(s):
    s.line(-32, 0, -4, 0); s.line(-4, -14, -4, 14); s.arc(22, 0, 18, 140, 80); s.line(4, 0, 32, 0)
    s.line(-14, -14, -14, -6); s.line(-18, -10, -10, -10)


def inductor(s):
    s.line(-32, 0, -24, 0)
    for cx in (-18, -6, 6, 18):
        s.arc(cx, 0, 6, 180, 180)
    s.line(24, 0, 32, 0)


def diode(s):
    s.line(-32, 0, -10, 0); s.polygon([(-10, -11), (-10, 11), (10, 0)]); s.line(10, -11, 10, 11); s.line(10, 0, 32, 0)


def led(s):
    diode(s)
    for dx in (-2, 8):
        s.line(dx, -14, dx + 10, -24); s.polyline([(dx + 4, -24), (dx + 10, -24), (dx + 10, -18)])


def _bjt(s, pnp):
    s.circle(4, 0, 22); s.line(-32, 0, -6, 0); s.line(-6, -14, -6, 14)
    s.polyline([(-6, -6), (16, -20), (16, -32)]); s.polyline([(-6, 6), (16, 20), (16, 32)])
    if pnp:
        s.polyline([(4, 6), (-4, 7), (0, 15)])
    else:
        s.polyline([(6, 19), (16, 20), (12, 11)])


def npn(s): _bjt(s, False)
def pnp(s): _bjt(s, True)


def ground(s):
    s.line(0, -16, 0, 0); s.line(-14, 0, 14, 0); s.line(-9, 5, 9, 5); s.line(-4, 10, 4, 10)


def antenna(s):
    s.line(0, 32, 0, -24); s.polyline([(-14, -24), (0, -8), (14, -24)])


def battery(s):
    s.line(-32, 0, -6, 0); s.line(-6, -16, -6, 16); s.line(2, -8, 2, 8); s.line(2, 0, 32, 0)
    s.line(-16, -18, -16, -10); s.line(-20, -14, -12, -14)


def switch(s):
    s.line(-32, 0, -14, 0); s.circle(-12, 0, 2); s.line(-11, -1, 13, -13); s.circle(14, 0, 2); s.line(16, 0, 32, 0)


def opamp(s):
    s.polygon([(-20, -26), (-20, 26), (26, 0)])
    s.line(-32, -12, -20, -12); s.line(-32, 12, -20, 12); s.line(26, 0, 32, 0)
    s.line(-16, -12, -10, -12); s.line(-16, 12, -10, 12); s.line(-13, 9, -13, 15)


def crystal(s):
    s.line(-32, 0, -10, 0); s.line(-10, -12, -10, 12); s.rect(-6, -14, 12, 28); s.line(10, -12, 10, 12)
    s.line(10, 0, 32, 0)


def transformer(s):
    for x0, sgn in ((-10, -1), (10, 1)):
        for cy in (-18, -6, 6, 18):
            s.arc(x0, cy, 6, 90 if sgn < 0 else -90, 180)
    s.line(-2, -26, -2, 26); s.line(2, -26, 2, 26)
    s.line(-32, -24, -10, -24); s.line(-32, 24, -10, 24); s.line(10, -24, 32, -24); s.line(10, 24, 32, 24)


def fuse(s):
    s.line(-32, 0, 32, 0); s.rect(-16, -6, 32, 12)


def speaker(s):
    s.rect(-14, -10, 10, 20); s.polygon([(-4, -10), (12, -22), (12, 22), (-4, 10)])
    s.line(-32, -4, -14, -4); s.line(-32, 4, -14, 4)


def coax(s):
    s.circle(0, 0, 10); s.circle(0, 0, 2); s.line(-32, 0, -2, 0); s.line(0, 10, 0, 22)


def lamp(s):
    s.line(-32, 0, -14, 0); s.circle(0, 0, 14); s.line(-10, -10, 10, 10); s.line(-10, 10, 10, -10); s.line(14, 0, 32, 0)


def potentiometer(s):
    resistor(s); s.line(0, -24, 0, -10); s.polyline([(-4, -15), (0, -10), (4, -15)])


def varcap(s):
    capacitor(s); s.line(-14, 14, 14, -14); s.polyline([(8, -15), (14, -14), (13, -8)])


def junction(s):
    s.circle(0, 0, 3, fill=1)


def mic_s(s):
    s.circle(-10, 0, 12); s.line(2, -12, 2, 12); s.line(2, 0, 32, 0)


def rx_tx(s):                         # transceiver block with antenna port
    s.rect(-30, -18, 60, 36, r=3); s.text(0, 6, "TRX", size=12, align="c")


SCHEM_FUNCS = [resistor, capacitor, capacitor_pol, inductor, diode, led, npn, pnp, ground, antenna,
               battery, switch, opamp, crystal, transformer, fuse, speaker, coax, lamp, potentiometer,
               varcap, junction, mic_s, rx_tx]
SCHEM = {256 + i: _sym(f) for i, f in enumerate(SCHEM_FUNCS)}
SCHEM_IDS = {f.__name__: 256 + i for i, f in enumerate(SCHEM_FUNCS)}
STDLIB.update(SCHEM)
