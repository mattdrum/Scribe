"""Schematic symbol bodies for library 9 (schematic-std, type indexes 0-144).

Library 5 is the separate USE set in stdlib.py (ids 256-279). `SymInfo.sid` is
256 plus the type index and is not that USE library. Ids 256-279 of library 5
keep their original pin positions.

Every symbol is defined by a Python function that draws SCRIBE ops through draw.D. Style
"ieee" (IEEE 315 / ANSI Y32.2, the default) or "iec" (IEC 60617) selects the body; the
symbol id, pins and connectivity are identical in both styles. Pins sit on an 8-unit
grid. Two-terminal parts are horizontal with pins "1" (-32,0) and "2" (32,0).
Ids 256-279 keep their library-5 v1 meaning and pin positions (op-amp inputs moved from
+-12 to +-16 to get onto the grid).
Parametric symbols (gates, rotary switch, header, IC box) take a small integer param."""
import math
from .draw import D, G

REG = []          # list of SymInfo in id order


class SymInfo:
    def __init__(self, fn, name, cat, prefix, unit, klass, label, param, desc):
        self.fn, self.name, self.cat, self.prefix, self.unit = fn, name, cat, prefix, unit
        self.klass, self.label, self.param, self.desc = klass, label, param, desc
        self.idx = len(REG)
        self.sid = 256 + self.idx
        self._cache = {}

    def build(self, style="ieee", param=None):
        if param is None:
            param = self.param
        key = (style, repr(param))
        if key not in self._cache:
            d = D(style)
            d.label_side = self.label
            self.fn(d, param)
            self._cache[key] = d
        return self._cache[key]

    def pins(self, param=None):
        return self.build("ieee", param).pins


def sym(name, cat, prefix="", unit=None, klass="part", label="n", param=None, desc=""):
    def deco(fn):
        REG.append(SymInfo(fn, name, cat, prefix, unit, klass, label, param, desc or name))
        return fn
    return deco


IEC = lambda d: d.style == "iec"

# =============================================================== v1-compatible ids 256-279


@sym("resistor", "passive", "R", "ohm")
def resistor(d, p):
    if IEC(d):
        d.two_pin(-20, 20); d.rect(-20, -7, 40, 14)
    else:
        d.two_pin(-20, 20); d.zig(-20, 20)


@sym("capacitor", "passive", "C", "F")
def capacitor(d, p):
    d.two_pin(-4, 4); d.line(-4, -14, -4, 14); d.line(4, -14, 4, 14)


@sym("capacitor_pol", "passive", "C", "F")
def capacitor_pol(d, p):
    d.two_pin(-4, 4, names=("+", "-"))
    if IEC(d):
        d.rect(-7, -14, 4, 28); d.rect(3, -14, 4, 28, fill=True)
        d.line(-16, -16, -16, -8); d.line(-20, -12, -12, -12)
    else:
        d.line(-4, -14, -4, 14); d.arc(22, 0, 18, 140, 80)
        d.line(-14, -18, -14, -10); d.line(-18, -14, -10, -14)


@sym("inductor", "passive", "L", "H")
def inductor(d, p):
    if IEC(d) and p == "box":
        d.two_pin(-20, 20); d.rect(-20, -6, 40, 12, fill=True)
    else:
        d.two_pin(-24, 24); d.coil(-24, 24)


def _diode_body(d, x0=-8, x1=8, h=9):
    if IEC(d):
        d.pg([(x0, -h), (x0, h), (x1, 0)])
    else:
        d.pg([(x0, -h), (x0, h), (x1, 0)], fill=True)
    d.line(x1, -h, x1, h)


@sym("diode", "diode", "D", None)
def diode(d, p):
    d.two_pin(-8, 8, names=("A", "K")); _diode_body(d)


def _light_arrows(d, out=True, x=0, y=-12):
    for dx in (-4, 5):
        if out:
            d.arrow(x + dx, y, x + dx + 9, y - 9, size=5)
        else:
            d.arrow(x + dx + 9, y - 9, x + dx, y, size=5)


@sym("led", "diode", "D", None)
def led(d, p):
    diode(d, p); _light_arrows(d, True)


def _bjt(d, pnp, photo=False):
    if not IEC(d):
        d.circle(4, 0, 22)
    d.line(-32, 0, -8, 0) if not photo else None
    d.line(-8, -13, -8, 13)
    d.pl([(-8, -6), (16, -20), (16, -32)]); d.pl([(-8, 6), (16, 20), (16, 32)])
    ang = math.degrees(math.atan2(14, 24))
    if pnp:
        d.arrowhead(-6, 7, ang + 180, 7)
    else:
        d.arrowhead(14, 19, ang, 7)
    d.pin("B", -32, 0, "L") if not photo else None
    d.pin("C", 16, -32, "U"); d.pin("E", 16, 32, "D")
    d.label_side = "e"


@sym("npn", "transistor", "Q", None, label="e")
def npn(d, p): _bjt(d, False)


@sym("pnp", "transistor", "Q", None, label="e")
def pnp(d, p): _bjt(d, True)


@sym("ground", "power", "", None, klass="rail", label=None, desc="earth / ground")
def ground(d, p):
    d.line(0, -16, 0, 0); d.line(-14, 0, 14, 0); d.line(-9, 5, 9, 5); d.line(-4, 10, 4, 10)
    d.pin("1", 0, -16, "U")


@sym("antenna", "antenna", "ANT", None, label="e")
def antenna(d, p):
    d.line(0, 32, 0, -20); d.pl([(-14, -32), (0, -12), (14, -32)]); d.line(0, -20, 0, -32)
    d.pin("1", 0, 32, "D")


@sym("battery", "source", "BT", "V")
def battery(d, p):
    d.two_pin(-4, 4, names=("+", "-")); d.line(-4, -16, -4, 16); d.line(4, -8, 4, 8)
    d.line(-14, -20, -14, -12); d.line(-18, -16, -10, -16)


def _contact(d, x, y, r=2):
    d.circle(x, y, r)


@sym("switch", "switch", "SW", None)
def switch(d, p):
    d.two_pin(-14, 14); _contact(d, -12, 0); _contact(d, 12, 0); d.line(-11, -1, 12, -12)


def _triangle_amp(d, x0=-24, x1=28, h=28):
    d.pg([(x0, -h), (x0, h), (x1, 0)])


@sym("opamp", "analog", "U", None)
def opamp(d, p):
    if IEC(d):
        d.rect(-24, -28, 48, 56); d.pl([(4, -22), (14, -16), (4, -10)])
        d.line(-40, -16, -24, -16); d.line(-40, 16, -24, 16); d.line(24, 0, 40, 0)
        d.pl([(-2, -22), (8, -16), (-2, -10), (-2, -22)])
    else:
        _triangle_amp(d, -24, 28, 28)
        d.line(-40, -16, -24, -16); d.line(-40, 16, -24, 16); d.line(28, 0, 40, 0)
    d.line(-19, -16, -13, -16); d.line(-19, 16, -13, 16); d.line(-16, 13, -16, 19)
    d.pin("-", -40, -16, "L"); d.pin("+", -40, 16, "L"); d.pin("OUT", 40, 0, "R")


@sym("crystal", "passive", "Y", "Hz")
def crystal(d, p):
    d.two_pin(-10, 10); d.line(-10, -12, -10, 12); d.rect(-6, -14, 12, 28); d.line(10, -12, 10, 12)


def _xfmr(d, core="iron", ct=False, dots=False, pins=None):
    # primary on the left, secondary on the right, coils between y -24 .. 24
    d.pl([(-32, -24), (-12, -24)]); d.pl([(-32, 24), (-12, 24)])
    d.vcoil(-12, -24, 24, 4, right=True)
    d.vcoil(12, -24, 24, 4, right=False)
    d.pl([(12, -24), (32, -24)]); d.pl([(12, 24), (32, 24)])
    if core == "iron":
        d.line(-2, -24, -2, 24); d.line(2, -24, 2, 24)
    elif core == "ferrite":
        d.dashed(-2, -24, -2, 24); d.dashed(2, -24, 2, 24)
    if dots:
        d.dot(-16, -24, 2.2); d.dot(16, -24, 2.2)
    d.pin("P1", -32, -24, "L"); d.pin("P2", -32, 24, "L")
    if ct:
        d.line(12, 0, 32, 0); d.pin("S1", 32, -24, "R"); d.pin("CT", 32, 0, "R"); d.pin("S2", 32, 24, "R")
    else:
        d.pin("S1", 32, -24, "R"); d.pin("S2", 32, 24, "R")
    d.label_side = "n"


@sym("transformer", "magnetic", "T", None, desc="transformer, iron core")
def transformer(d, p): _xfmr(d, "iron")


@sym("fuse", "protection", "F", "A")
def fuse(d, p):
    if IEC(d):
        d.two_pin(-16, 16); d.rect(-16, -6, 32, 12); d.line(-16, 0, 16, 0)
    else:
        d.two_pin(-16, 16); d.cubic((-16, 0), (-6, -16), (6, 16), (16, 0))


@sym("speaker", "audio", "LS", None)
def speaker(d, p):
    d.rect(-12, -10, 10, 20); d.pg([(-2, -10), (14, -22), (14, 22), (-2, 10)])
    d.line(-32, -8, -12, -8); d.line(-32, 8, -12, 8)
    d.pin("1", -32, -8, "L"); d.pin("2", -32, 8, "L")
    d.label_side = "e"


@sym("coax", "connector", "J", None, desc="coax connector, generic RF")
def coax(d, p):
    d.circle(0, 0, 10); d.dot(0, 0, 2.5); d.line(-32, 0, -2, 0); d.line(0, 10, 0, 24)
    d.pin("C", -32, 0, "L"); d.pin("S", 0, 24, "D")


def _lamp(d):
    d.two_pin(-12, 12); d.circle(0, 0, 12)
    k = 12 / math.sqrt(2)
    d.line(-k, -k, k, k); d.line(-k, k, k, -k)


@sym("lamp", "indicator", "DS", None)
def lamp(d, p): _lamp(d)


@sym("potentiometer", "passive", "RV", "ohm")
def potentiometer(d, p):
    resistor(d, p); d.arrow(0, -24, 0, -9, 7); d.pin("W", 0, -24, "U")
    d.label_side = "s"


@sym("varcap", "passive", "C", "F", desc="variable capacitor")
def varcap(d, p):
    capacitor(d, p); d.arrow(-14, 14, 15, -15, 7)


@sym("junction", "annotation", "", None, klass="anno", label=None)
def junction(d, p):
    d.dot(0, 0, 3); d.pin("1", 0, 0, "R")


@sym("mic", "audio", "MK", None)
def mic_s(d, p):
    d.circle(-8, 0, 12); d.line(4, -12, 4, 12)
    # two pins on the right (mic element + shield)
    d.line(4, 0, 32, 0); d.pin("1", 32, 0, "R")
    d.line(-8, 12, -8, 24); d.pin("2", -8, 24, "D")
    d.label_side = "n"


@sym("rx_tx", "block", "U", None, desc="transceiver block")
def rx_tx(d, p):
    d.rect(-28, -16, 56, 32, r=3); d.text(0, 0, "TRX", 9)
    d.line(28, 0, 40, 0); d.pin("ANT", 40, 0, "R")

# =============================================================== passives


@sym("resistor_var", "passive", "R", "ohm", desc="variable resistor / rheostat")
def resistor_var(d, p):
    resistor(d, p); d.arrow(-14, 14, 15, -15, 7)


@sym("trimpot", "passive", "RV", "ohm", desc="trimmer potentiometer")
def trimpot(d, p):
    resistor(d, p); d.line(0, -24, 0, -10); d.line(-6, -10, 6, -10); d.pin("W", 0, -24, "U")
    d.label_side = "s"


@sym("thermistor", "passive", "TH", "ohm")
def thermistor(d, p):
    resistor(d, p); d.pl([(-20, 14), (-12, 14), (14, -14)]); d.text(16, 12, "t", 7)


@sym("ldr", "passive", "R", "ohm", desc="light dependent resistor")
def ldr(d, p):
    resistor(d, p); _light_arrows(d, False, -2, -14)


@sym("cap_trim", "passive", "C", "F", desc="trimmer capacitor")
def cap_trim(d, p):
    capacitor(d, p); d.line(-12, 12, 12, -12); d.line(8, -16, 16, -8)


@sym("cap_feedthru", "passive", "C", "F", desc="feed-through capacitor")
def cap_feedthru(d, p):
    d.line(-32, 0, 32, 0); d.pin("1", -32, 0, "L"); d.pin("2", 32, 0, "R")
    d.line(-12, 6, 12, 6); d.arc(0, 22, 12, 220, 100)
    d.line(0, 10, 0, 24); d.pin("G", 0, 24, "D")
    d.label_side = "n"


def _core(d, kind, y=-10, x0=-24, x1=24):
    if kind == "iron":
        d.line(x0, y, x1, y); d.line(x0, y - 4, x1, y - 4)
    else:
        d.dashed(x0, y, x1, y); d.dashed(x0, y - 4, x1, y - 4)


@sym("inductor_iron", "passive", "L", "H", desc="iron-core inductor / choke")
def inductor_iron(d, p):
    inductor(d, None); _core(d, "iron")


@sym("inductor_ferrite", "passive", "L", "H", desc="ferrite-core inductor (RFC)")
def inductor_ferrite(d, p):
    inductor(d, None); _core(d, "ferrite")


@sym("inductor_tapped", "passive", "L", "H")
def inductor_tapped(d, p):
    inductor(d, None); d.line(0, 0, 0, 16); d.pin("T", 0, 16, "D")


@sym("inductor_var", "passive", "L", "H", desc="variable inductor / roller")
def inductor_var(d, p):
    inductor(d, None); d.arrow(-16, 12, 16, -16, 7)


@sym("inductor_toroid", "passive", "L", "H", desc="toroidal inductor")
def inductor_toroid(d, p):
    inductor(d, None); d.ellipse(0, 3, 27, 5)


@sym("transformer_air", "magnetic", "T", None)
def transformer_air(d, p): _xfmr(d, None)


@sym("transformer_ferrite", "magnetic", "T", None, desc="ferrite / toroid transformer")
def transformer_ferrite(d, p): _xfmr(d, "ferrite", dots=True)


@sym("transformer_ct", "magnetic", "T", None, desc="transformer, centre-tapped secondary")
def transformer_ct(d, p): _xfmr(d, "iron", ct=True)


@sym("transformer_multi", "magnetic", "T", None, desc="transformer, two secondaries")
def transformer_multi(d, p):
    d.pl([(-32, -40), (-12, -40)]); d.pl([(-32, 40), (-12, 40)])
    d.vcoil(-12, -40, 40, 6, True)
    for y0, y1 in ((-40, -8), (8, 40)):
        d.vcoil(12, y0, y1, 3, False); d.line(12, y0, 32, y0); d.line(12, y1, 32, y1)
    d.line(-2, -40, -2, 40); d.line(2, -40, 2, 40)
    d.pin("P1", -32, -40, "L"); d.pin("P2", -32, 40, "L")
    d.pin("S1", 32, -40, "R"); d.pin("S2", 32, -8, "R"); d.pin("S3", 32, 8, "R"); d.pin("S4", 32, 40, "R")


@sym("balun", "magnetic", "T", None, desc="balun / bifilar transformer on ferrite")
def balun(d, p):
    _xfmr(d, "ferrite", dots=True)
    d.text(0, -34, "BAL", 6)


@sym("ferrite_bead", "passive", "FB", None)
def ferrite_bead(d, p):
    d.line(-32, 0, 32, 0); d.pin("1", -32, 0, "L"); d.pin("2", 32, 0, "R")
    c, s = math.cos(math.radians(60)), math.sin(math.radians(60))
    w, h = 6, 13
    corners = [(-w, -h), (w, -h), (w, h), (-w, h)]
    a = math.radians(30)
    rot = [(x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)) for x, y in corners]
    d.pg(rot, fill=False)


@sym("resonator", "passive", "Y", "Hz", desc="ceramic resonator, 3-pin")
def resonator(d, p):
    crystal(d, p)
    for x in (-20, 20):
        d.line(x, 0, x, 10); d.line(x - 6, 10, x + 6, 10); d.line(x - 6, 14, x + 6, 14); d.line(x, 14, x, 20)
    d.line(-20, 20, 20, 20); d.line(0, 20, 0, 32); d.pin("G", 0, 32, "D")
    for x in (-20, 20):
        d.dot(x, 0, 2)

# =============================================================== protection / switches


@sym("breaker", "protection", "CB", "A", desc="circuit breaker")
def breaker(d, p):
    d.two_pin(-14, 14); _contact(d, -12, 0); _contact(d, 12, 0); d.arc(0, 4, 14, 205, 130)


def _spdt(d, y=0, prefix="", com_x=-32):
    d.line(com_x, y, -14, y); _contact(d, -12, y)
    for yy in (y - 16, y + 16):
        _contact(d, 12, yy); d.line(14, yy, 32, yy)
    d.line(-11, y - 1, 11, y - 14)
    d.pin(prefix + "C", com_x, y, "L"); d.pin(prefix + "A", 32, y - 16, "R"); d.pin(prefix + "B", 32, y + 16, "R")


@sym("switch_spdt", "switch", "SW", None)
def switch_spdt(d, p): _spdt(d)


@sym("switch_dpdt", "switch", "SW", None)
def switch_dpdt(d, p):
    _spdt(d, -32, "1"); _spdt(d, 32, "2"); d.dashed(0, -39, 0, 26, 3, 3)


@sym("push_no", "switch", "SW", None, desc="push button, normally open")
def push_no(d, p):
    d.two_pin(-14, 14); _contact(d, -12, 0); _contact(d, 12, 0)
    d.line(-14, -8, 14, -8); d.line(0, -8, 0, -18); d.line(-6, -18, 6, -18)


@sym("push_nc", "switch", "SW", None, desc="push button, normally closed")
def push_nc(d, p):
    d.two_pin(-14, 14); _contact(d, -12, 0); _contact(d, 12, 0)
    d.line(-14, 4, 14, 4); d.line(0, 4, 0, -14); d.line(-6, -14, 6, -14)


@sym("switch_rotary", "switch", "SW", None, param=4, desc="rotary switch, N positions (param)")
def switch_rotary(d, n):
    n = max(2, min(12, n or 4))
    d.line(-32, 0, -14, 0); _contact(d, -12, 0); d.pin("C", -32, 0, "L")
    ys = [8 * (2 * i - (n - 1)) if n % 2 else 16 * i - 8 * (n - 1) for i in range(n)]
    ys = [16 * i - 16 * (n // 2) + (0 if n % 2 else 8) for i in range(n)]
    ys = [y - (y % 8) for y in ys]
    for i, y in enumerate(ys):
        ang = math.atan2(y, 24)
        cx, cy = -12 + 24 * math.cos(ang), 24 * math.sin(ang)
        _contact(d, cx, cy, 1.8); d.pl([(cx + 2, cy), (32, y)]) if abs(cy - y) > 0.5 else d.line(cx + 2, cy, 32, y)
        d.pin(str(i + 1), 32, y, "R")
    a0 = math.atan2(ys[0], 24)
    d.arrow(-12, 0, -12 + 20 * math.cos(a0), 20 * math.sin(a0), 6)


def _relay_coil(d, x=-32):
    if IEC(d):
        d.rect(x - 7, -12, 14, 24); d.line(x - 7, 12, x + 7, -12)
    else:
        d.rect(x - 7, -12, 14, 24)
    d.line(x, -24, x, -12); d.line(x, 12, x, 24)
    d.pin("A1", x, -24, "U"); d.pin("A2", x, 24, "D")


@sym("relay_coil", "relay", "K", None, label="e")
def relay_coil(d, p): _relay_coil(d, 0)


def _relay_contact(d, nc=True, no=True):
    d.line(24, 32, 24, 12); _contact(d, 24, 10)          # COM
    d.pin("COM", 24, 32, "D")
    if nc:
        d.pl([(8, -24), (8, -10), (14, -10)]); d.pin("NC", 8, -24, "U")
    if no:
        d.pl([(40, -24), (40, -10), (34, -10)]); d.pin("NO", 40, -24, "U")
    d.line(23, 8, 33, -12) if not nc else d.line(25, 8, 15, -9)
    d.dashed(-25, 0, 20, 0, 3, 3)


@sym("relay_spst", "relay", "K", None, label="s")
def relay_spst(d, p):
    _relay_coil(d, -32); _relay_contact(d, nc=False)


@sym("relay_spdt", "relay", "K", None, label="s")
def relay_spdt(d, p):
    _relay_coil(d, -32); _relay_contact(d)

# =============================================================== diodes


@sym("zener", "diode", "D", "V")
def zener(d, p):
    d.two_pin(-8, 8, names=("A", "K"))
    d.pg([(-8, -9), (-8, 9), (8, 0)], fill=not IEC(d))
    d.pl([(4, -12), (8, -9), (8, 9), (12, 12)])


@sym("schottky", "diode", "D", None)
def schottky(d, p):
    d.two_pin(-8, 8, names=("A", "K"))
    d.pg([(-8, -9), (-8, 9), (8, 0)], fill=not IEC(d))
    d.pl([(3, -6), (3, -9), (8, -9), (8, 9), (13, 9), (13, 6)])


@sym("photodiode", "diode", "D", None)
def photodiode(d, p):
    diode(d, p); _light_arrows(d, False)


@sym("varactor", "diode", "D", "F", desc="varactor / varicap")
def varactor(d, p):
    d.two_pin(-8, 12, names=("A", "K"))
    d.pg([(-8, -9), (-8, 9), (8, 0)], fill=not IEC(d)); d.line(8, -9, 8, 9); d.line(12, -9, 12, 9)


@sym("tvs", "diode", "D", "V", desc="bidirectional TVS")
def tvs(d, p):
    d.two_pin(-16, 16)
    f = not IEC(d)
    d.pg([(-16, -9), (-16, 9), (0, 0)], fill=f); d.pg([(16, -9), (16, 9), (0, 0)], fill=f)
    d.pl([(-4, -12), (0, -9), (0, 9), (4, 12)])


@sym("bridge", "diode", "D", None, desc="bridge rectifier")
def bridge(d, p):
    R = 24
    d.pg([(0, -R), (R, 0), (0, R), (-R, 0)])
    # four small diodes pointing towards '+' (right vertex)
    def sd(ax, ay, bx, by):
        mx, my = (ax + bx) / 2, (ay + by) / 2
        ux, uy = (bx - ax) / math.hypot(bx - ax, by - ay), (by - ay) / math.hypot(bx - ax, by - ay)
        px, py = -uy, ux
        s = 5
        d.pg([(mx - ux * s + px * s, my - uy * s + py * s), (mx - ux * s - px * s, my - uy * s - py * s),
              (mx + ux * s, my + uy * s)], fill=not IEC(d))
        d.line(mx + ux * s + px * s, my + uy * s + py * s, mx + ux * s - px * s, my + uy * s - py * s)
    sd(-R, 0, 0, -R); sd(0, R, R, 0); sd(-R, 0, 0, R); sd(0, -R, R, 0)
    d.line(0, -R, 0, -32); d.line(0, R, 0, 32); d.line(-R, 0, -32, 0); d.line(R, 0, 32, 0)
    d.pin("AC1", 0, -32, "U"); d.pin("AC2", 0, 32, "D"); d.pin("-", -32, 0, "L"); d.pin("+", 32, 0, "R")
    d.text(-20, -16, "~", 7); d.text(20, 18, "+", 7)
    d.label_side = "e"


@sym("scr", "diode", "Q", None, desc="thyristor / SCR")
def scr(d, p):
    d.two_pin(-8, 8, names=("A", "K")); _diode_body(d)
    d.pl([(8, 6), (16, 14), (16, 24)]); d.pin("G", 16, 24, "D")

# =============================================================== FETs


def _fet_leads(d, chan_x):
    d.pl([(chan_x, -10), (16, -10), (16, -32)]); d.pl([(chan_x, 10), (16, 10), (16, 32)])
    d.pin("D", 16, -32, "U"); d.pin("S", 16, 32, "D")
    d.label_side = "e"


def _jfet(d, pch):
    if not IEC(d):
        d.circle(6, 0, 22)
    d.line(0, -14, 0, 14); _fet_leads(d, 0)
    d.line(-32, 8, 0, 8); d.pin("G", -32, 8, "L")
    if pch:
        d.arrowhead(-12, 8, 180, 7)
    else:
        d.arrowhead(-1, 8, 0, 7)


@sym("njfet", "transistor", "Q", None, label="e")
def njfet(d, p): _jfet(d, False)


@sym("pjfet", "transistor", "Q", None, label="e")
def pjfet(d, p): _jfet(d, True)


def _mos(d, pch, depl, gates=1, body_diode=False):
    if not IEC(d):
        d.circle(6, 0, 23)
    if depl:
        d.line(2, -14, 2, 14)
    else:
        for y0, y1 in ((-14, -6), (-4, 4), (6, 14)):
            d.line(2, y0, 2, y1)
    _fet_leads(d, 2)
    d.line(2, 0, 16, 0); d.line(16, 0, 16, 10)
    if pch:
        d.arrowhead(15, 0, 0, 6)
    else:
        d.arrowhead(3, 0, 180, 6)
    if gates == 1:
        d.line(-4, -12, -4, 12); d.pl([(-32, 8), (-4, 8)]); d.pin("G", -32, 8, "L")
    else:
        d.line(-4, 2, -4, 13); d.line(-10, -13, -10, -2)
        d.pl([(-32, 16), (-20, 16), (-20, 8), (-4, 8)]); d.pin("G1", -32, 16, "L")
        d.pl([(-32, -8), (-10, -8)]); d.pin("G2", -32, -8, "L")
    if body_diode:
        d.line(16, -10, 26, -10); d.line(16, 10, 26, 10); d.line(26, -10, 26, 10)
        d.pg([(21, 4), (31, 4), (26, -4)], fill=True); d.line(21, -4, 31, -4)


@sym("nmos", "transistor", "Q", None, label="e", desc="N-MOSFET enhancement")
def nmos(d, p): _mos(d, False, False)


@sym("pmos", "transistor", "Q", None, label="e", desc="P-MOSFET enhancement")
def pmos(d, p): _mos(d, True, False)


@sym("nmos_depl", "transistor", "Q", None, label="e", desc="N-MOSFET depletion")
def nmos_depl(d, p): _mos(d, False, True)


@sym("pmos_depl", "transistor", "Q", None, label="e", desc="P-MOSFET depletion")
def pmos_depl(d, p): _mos(d, True, True)


@sym("nmos_dualgate", "transistor", "Q", None, label="e", desc="dual-gate N-MOSFET (BF998, 40673)")
def nmos_dualgate(d, p): _mos(d, False, True, gates=2)


@sym("nmos_power", "transistor", "Q", None, label="e", desc="power N-MOSFET with body diode (IRF510)")
def nmos_power(d, p): _mos(d, False, False, body_diode=True)

# =============================================================== vacuum tubes
TR = 28   # envelope radius


def _env(d):
    d.circle(0, 0, TR)


def _plate(d, y=-16):
    d.line(-10, y, 10, y); d.line(0, y, 0, -40); d.pin("P", 0, -40, "U")


def _cathode(d, y=16):
    d.pl([(12, y - 3), (12, y), (-8, y), (-8, 40)])
    d.pin("K", -8, 40, "D")


def _grid(d, y, side, name):
    xs = list(range(-14, 14, 6))
    for x in xs:
        d.line(x, y, x + 3, y)
    if side < 0:
        d.line(-40, y, -14, y); d.pin(name, -40, y, "L")
    else:
        d.line(17, y, 40, y); d.pin(name, 40, y, "R")


@sym("tube_diode", "tube", "V", None, label="e")
def tube_diode(d, p):
    _env(d); _plate(d, -12); _cathode(d, 12)


@sym("triode", "tube", "V", None, label="e")
def triode(d, p):
    _env(d); _plate(d); _grid(d, 0, -1, "G"); _cathode(d)


@sym("tetrode", "tube", "V", None, label="e")
def tetrode(d, p):
    _env(d); _plate(d); _grid(d, 8, -1, "G1"); _grid(d, -8, 1, "G2"); _cathode(d, 18)


@sym("pentode", "tube", "V", None, label="e")
def pentode(d, p):
    _env(d); _plate(d, -18); _grid(d, -8, -1, "G3"); _grid(d, 0, 1, "G2"); _grid(d, 8, -1, "G1"); _cathode(d, 17)


@sym("beam_tetrode", "tube", "V", None, label="e", desc="beam power tube (6L6, 6146)")
def beam_tetrode(d, p):
    _env(d); _plate(d, -18); _grid(d, 0, 1, "G2"); _grid(d, 8, -1, "G1"); _cathode(d, 17)
    for s in (-1, 1):
        d.pl([(s * 20, -4), (s * 17, -11), (s * 11, -11)])


@sym("heater", "tube", "V", "V", label="e", desc="tube heater (indirectly heated cathode)")
def heater(d, p):
    d.arc(0, -8, TR, 30, 120)
    d.pl([(-8, 40), (-8, 12), (0, 2), (8, 12), (8, 40)])
    d.pin("H1", -8, 40, "D"); d.pin("H2", 8, 40, "D")


@sym("triode_dh", "tube", "V", None, label="e", desc="directly heated triode (filament cathode)")
def triode_dh(d, p):
    _env(d); _plate(d); _grid(d, 0, -1, "G")
    d.pl([(-8, 40), (-8, 18), (0, 8), (8, 18), (8, 40)])
    d.pin("F1", -8, 40, "D"); d.pin("F2", 8, 40, "D")


@sym("tube_rect_fw", "tube", "V", None, label="e", desc="full-wave rectifier, filament (5Y3, 5U4)")
def tube_rect_fw(d, p):
    _env(d)
    for x in (-16, 16):
        d.line(x - 6, -14, x + 6, -14); d.line(x, -14, x, -40)
    d.pin("P1", -16, -40, "U"); d.pin("P2", 16, -40, "U")
    d.pl([(-8, 40), (-8, 18), (0, 8), (8, 18), (8, 40)])
    d.pin("F1", -8, 40, "D"); d.pin("F2", 8, 40, "D")


@sym("neon", "indicator", "DS", None, desc="neon lamp (NE-2)")
def neon(d, p):
    d.two_pin(-12, 12); d.circle(0, 0, 13)
    d.line(-12, 0, -4, 0); d.line(-4, -7, -4, 7); d.line(12, 0, 4, 0); d.line(4, -7, 4, 7); d.dot(-8, -6, 1.5)

# =============================================================== analog / digital


@sym("comparator", "analog", "U", None)
def comparator(d, p):
    opamp(d, p)
    d.pl([(-8, 6), (-2, 6), (-2, -6), (4, -6)]) if not IEC(d) else d.pl([(4, 6), (10, 6), (10, -6), (16, -6)])


@sym("opamp_pwr", "analog", "U", None, desc="op-amp with supply pins")
def opamp_pwr(d, p):
    opamp(d, p)
    top = -28 + 28 * (0 + 24) / 52 if not IEC(d) else -28
    d.line(0, top, 0, -40); d.line(0, -top, 0, 40)
    d.pin("V+", 0, -40, "U"); d.pin("V-", 0, 40, "D")


def _gate_inputs(n):
    n = max(1, min(8, n))
    return [8 * (2 * i - (n - 1)) for i in range(n)] if n % 2 == 0 else [16 * (i - n // 2) for i in range(n)]


def _gate(d, kind, n, inv):
    ys = _gate_inputs(n)
    h = max(16, max(abs(y) for y in ys) + 8)
    if IEC(d):
        d.rect(-16, -h, 32, 2 * h)
        lbl = {"and": "&", "or": ">=1", "xor": "=1", "buf": "1"}[kind]
        if lbl == ">=1":
            d.pl([(-8, -h + 6), (-2, -h + 9), (-8, -h + 12)]); d.line(-8, -h + 14, -2, -h + 14); d.text(4, -h + 10, "1", 7)
        else:
            d.text(0, -h + 10, lbl, 7)
        xin, xout = -16, 16
    elif kind == "and":
        d.pl([(0, -h), (-16, -h), (-16, h), (0, h)]); d.arc(0, 0, h, -90, 180)
        xin, xout = -16, h
    elif kind in ("or", "xor"):
        x0 = -16
        d.cubic((x0, -h), (x0 + 8, -h / 2), (x0 + 8, h / 2), (x0, h))
        d.cubic((x0, -h), (x0 + 20, -h), (x0 + 34, -h / 2), (x0 + 40, 0))
        d.cubic((x0, h), (x0 + 20, h), (x0 + 34, h / 2), (x0 + 40, 0))
        if kind == "xor":
            d.cubic((x0 - 6, -h), (x0 + 2, -h / 2), (x0 + 2, h / 2), (x0 - 6, h))
        xin, xout = -14, x0 + 40
    else:  # buf
        d.pg([(-16, -h), (-16, h), (14, 0)])
        xin, xout = -16, 14
    for i, y in enumerate(ys):
        x_body = xin
        if not IEC(d) and kind in ("or", "xor"):
            x_body = -16 + 8 * (1 - (y / h) ** 2) * 0.75
        d.line(-32, y, x_body, y); d.pin("I%d" % (i + 1) if n > 1 else "I", -32, y, "L")
    if inv:
        d.circle(xout + 3, 0, 3); xout += 6
    d.line(xout, 0, 32, 0); d.pin("O", 32, 0, "R")


for _k, _inv, _nm in (("and", 0, "and"), ("and", 1, "nand"), ("or", 0, "or"), ("or", 1, "nor"),
                      ("xor", 0, "xor"), ("xor", 1, "xnor"), ("buf", 1, "not"), ("buf", 0, "buf")):
    def _mk(k=_k, inv=_inv):
        return lambda d, p: _gate(d, k, p if p else (1 if k == "buf" else 2), inv)
    sym("gate_" + _nm, "logic", "U", None, param=None if _k == "buf" else 2,
        desc=_nm.upper() + (" gate, N inputs (param)" if _k != "buf" else ""))(_mk())


def ic_param(nl, nr, nt=0, nb=0, w=6):
    """generic IC box: pins per side + body width in grid steps (packed int)"""
    return nl | nr << 5 | nt << 10 | nb << 14 | w << 18


def ic_unpack(p):
    return p & 31, p >> 5 & 31, p >> 10 & 15, p >> 14 & 15, (p >> 18) or 6


@sym("ic", "ic", "U", None, param=ic_param(4, 4), desc="generic IC box (pins per side, width; pin labels)")
def ic(d, p):
    nl, nr, nt, nb, w = ic_unpack(p)
    W = w * 2 * G
    rows = max(nl, nr, 1)
    H = rows * 2 * G
    x0, y0 = -W // 2, -H // 2
    d.rect(x0, y0, W, H)
    i = 0
    for k in range(nl):
        y = y0 + G + 2 * G * k
        d.line(x0 - 2 * G, y, x0, y); d.pin(str(len(d.pins) + 1), x0 - 2 * G, y, "L")
    for k in range(nr):
        y = y0 + G + 2 * G * k
        d.line(-x0, y, -x0 + 2 * G, y); d.pin(str(len(d.pins) + 1), -x0 + 2 * G, y, "R")
    for k in range(nt):
        x = x0 + 2 * G * (k + 1)
        d.line(x, y0, x, y0 - 2 * G); d.pin(str(len(d.pins) + 1), x, y0 - 2 * G, "U")
    for k in range(nb):
        x = x0 + 2 * G * (k + 1)
        d.line(x, -y0, x, -y0 + 2 * G); d.pin(str(len(d.pins) + 1), x, -y0 + 2 * G, "D")
    d.label_side = "n"


def _reg(d, mid):
    d.rect(-24, -16, 48, 32)
    d.line(-40, 0, -24, 0); d.line(24, 0, 40, 0); d.line(0, 16, 0, 32)
    d.text(-14, -2, "IN", 6); d.text(13, -2, "OUT", 6); d.text(0, 10, mid, 6)
    d.pin("IN", -40, 0, "L"); d.pin("OUT", 40, 0, "R"); d.pin(mid, 0, 32, "D")


@sym("reg_fixed", "power", "U", "V", desc="3-terminal fixed regulator (78xx)")
def reg_fixed(d, p): _reg(d, "GND")


@sym("reg_adj", "power", "U", None, desc="3-terminal adjustable regulator (LM317)")
def reg_adj(d, p): _reg(d, "ADJ")

# =============================================================== sources


def _src_circle(d):
    d.circle(0, 0, 14); d.line(0, -32, 0, -14); d.line(0, 14, 0, 32)
    d.label_side = "e"


@sym("vsrc_dc", "source", "V", "V", label="e")
def vsrc_dc(d, p):
    _src_circle(d)
    if IEC(d):
        d.line(0, -14, 0, 14)
    else:
        d.line(-4, -7, 4, -7); d.line(0, -11, 0, -3); d.line(-4, 7, 4, 7)
    d.pin("+", 0, -32, "U"); d.pin("-", 0, 32, "D")


@sym("vsrc_ac", "source", "V", "V", label="e")
def vsrc_ac(d, p):
    _src_circle(d); d.wave(-8, 8, 0, 3)
    d.pin("1", 0, -32, "U"); d.pin("2", 0, 32, "D")


@sym("isrc", "source", "I", "A", label="e")
def isrc(d, p):
    _src_circle(d)
    if IEC(d):
        d.line(-14, 0, 14, 0)
    else:
        d.arrow(0, 9, 0, -10, 6)
    d.pin("+", 0, -32, "U"); d.pin("-", 0, 32, "D")


@sym("battery_multi", "source", "BT", "V", desc="multi-cell battery")
def battery_multi(d, p):
    d.two_pin(-12, 12, names=("+", "-"))
    for x in (-12, 8):
        d.line(x, -16, x, 16); d.line(x + 4, -8, x + 4, 8)
    d.dashed(-6, 0, 6, 0, 2, 2)
    d.line(-22, -20, -22, -12); d.line(-26, -16, -18, -16)

# =============================================================== ground / rails / labels


@sym("ground_chassis", "power", "", None, klass="rail", label=None)
def ground_chassis(d, p):
    d.line(0, -16, 0, 0); d.line(-12, 0, 12, 0)
    for x in (-12, 0, 12):
        d.line(x, 0, x - 6, 8)
    d.pin("1", 0, -16, "U")


@sym("ground_signal", "power", "", None, klass="rail", label=None)
def ground_signal(d, p):
    d.line(0, -16, 0, 0)
    if IEC(d):
        d.line(-12, 0, 12, 0); d.line(-12, 0, 0, 0)
        d.rect(-12, 0, 24, 3, fill=True)
    else:
        d.pg([(-12, 0), (12, 0), (0, 12)])
    d.pin("1", 0, -16, "U")


@sym("rail_up", "power", "", "V", klass="rail", label="n", desc="power rail (bar), name/voltage from value")
def rail_up(d, p):
    d.line(0, 16, 0, 0); d.line(-10, 0, 10, 0); d.pin("1", 0, 16, "D")


@sym("rail_down", "power", "", "V", klass="rail", label="s", desc="negative rail (VEE)")
def rail_down(d, p):
    d.line(0, -16, 0, 0); d.pl([(-8, 0), (8, 0), (0, 8), (-8, 0)]); d.pin("1", 0, -16, "U")


@sym("net_label", "annotation", "", None, klass="label", label="n", desc="net name label (value)")
def net_label(d, p):
    d.pin("1", 0, 0, "L")


@sym("port", "annotation", "", None, klass="label", label="e", param=0,
     desc="hierarchical / global port; param 0 in, 1 out, 2 bidir")
def port(d, p):
    if p == 1:
        pts = [(0, -5), (14, -5), (20, 0), (14, 5), (0, 5)]
    elif p == 2:
        pts = [(0, 0), (6, -5), (14, -5), (20, 0), (14, 5), (6, 5)]
    else:
        pts = [(0, 0), (6, -5), (20, -5), (20, 5), (6, 5)]
    d.pg(pts); d.pin("1", 0, 0, "L")


@sym("offpage", "annotation", "", None, klass="label", label="e", desc="off-page connector")
def offpage(d, p):
    d.pl([(0, -6), (10, -6), (16, 0), (10, 6), (0, 6)]); d.pl([(6, -6), (12, 0), (6, 6)])
    d.line(0, -6, 0, 6); d.pin("1", 0, 0, "L")

# =============================================================== meters, audio, misc


def _meter(d, t):
    d.two_pin(-16, 16); d.circle(0, 0, 16); d.text(0, 0, t, 11 if len(t) == 1 else 9)


for _t, _nm, _u in (("V", "meter_v", "V"), ("A", "meter_a", "A"), ("mA", "meter_ma", "A"), ("M", "meter", None)):
    sym(_nm, "meter", "M", _u, desc={"M": "meter, generic"}.get(_t, _t + " meter"))(lambda d, p, t=_t: _meter(d, t))


@sym("headphones", "audio", "J", None)
def headphones(d, p):
    d.arc(0, 0, 18, 180, 180)
    d.rect(-24, -2, 8, 14); d.rect(16, -2, 8, 14)
    d.pl([(-20, 12), (-20, 16), (-8, 16), (-8, 32)]); d.pl([(20, 12), (20, 16), (8, 16), (8, 32)])
    d.pin("1", -8, 32, "D"); d.pin("2", 8, 32, "D"); d.label_side = "e"


@sym("key", "audio", "S", None, desc="CW straight key")
def key(d, p):
    d.line(-32, 0, -16, 0); d.line(-16, 0, -16, -4); d.pg([(-20, 4), (-12, 4), (-16, -2)], fill=True)
    d.line(-16, -4, 22, -12); d.circle(26, -13, 5, fill=False)
    d.line(32, 0, 6, 0); d.line(6, 0, 6, -4); d.dot(6, -5, 1.5)
    d.pin("1", -32, 0, "L"); d.pin("2", 32, 0, "R")


@sym("paddle", "audio", "S", None, desc="iambic paddle (dit / dah / common)")
def paddle(d, p):
    d.line(0, 32, 0, 6)
    d.line(-3, 6, -3, -20); d.line(3, 6, 3, -20)
    d.line(-32, -8, -10, -8); d.dot(-9, -8, 1.8); d.line(32, -8, 10, -8); d.dot(9, -8, 1.8)
    d.line(-3, 6, 3, 6)
    d.pin("DIT", -32, -8, "L"); d.pin("DAH", 32, -8, "R"); d.pin("COM", 0, 32, "D")


@sym("motor", "misc", "M", None)
def motor(d, p):
    d.two_pin(-14, 14); d.circle(0, 0, 14); d.text(0, 0, "M", 11)


@sym("buzzer", "audio", "BZ", None, desc="buzzer / piezo sounder")
def buzzer(d, p):
    d.arc(0, 4, 14, 180, 180); d.line(-14, 4, 14, 4)
    d.line(-8, 4, -8, 24); d.line(8, 4, 8, 24)
    d.pin("+", -8, 24, "D"); d.pin("-", 8, 24, "D"); d.label_side = "e"

# =============================================================== antennas


@sym("antenna_dipole", "antenna", "ANT", None, label="n")
def antenna_dipole(d, p):
    d.line(-40, -8, -8, -8); d.line(8, -8, 40, -8)
    d.line(-8, -8, -8, 16); d.line(8, -8, 8, 16)
    d.pin("1", -8, 16, "D"); d.pin("2", 8, 16, "D")


@sym("antenna_loop", "antenna", "ANT", None, label="e")
def antenna_loop(d, p):
    d.pl([(-8, 32), (-8, 16), (-24, 16), (-24, -24), (24, -24), (24, 16), (8, 16), (8, 32)])
    d.pin("1", -8, 32, "D"); d.pin("2", 8, 32, "D")


@sym("antenna_yagi", "antenna", "ANT", None, label="e")
def antenna_yagi(d, p):
    d.line(0, -36, 0, 32)
    for y, h in ((-30, 11), (-16, 13), (-2, 15), (12, 18)):
        d.line(-h, y, h, y)
    d.pin("1", 0, 32, "D")


@sym("antenna_vertical", "antenna", "ANT", None, label="e", desc="vertical / whip over ground")
def antenna_vertical(d, p):
    d.line(0, -40, 0, 24); d.pin("1", 0, 24, "D")
    d.circle(0, -42, 2, fill=True)


@sym("antenna_gp", "antenna", "ANT", None, label="e", desc="ground-plane vertical with radials")
def antenna_gp(d, p):
    d.line(0, -40, 0, 16); d.line(0, 16, 0, 32)
    d.pl([(0, 12), (-24, 22)]); d.pl([(0, 12), (24, 22)])
    d.line(0, 12, 0, 12)
    d.pin("1", 0, 32, "D")



@sym("antenna_loopstick", "antenna", "L", "H", label="n", desc="ferrite-rod loopstick antenna")
def antenna_loopstick(d, p):
    d.rect(-28, -18, 56, 7)
    d.coil(-20, 20, 0, 5, up=True)
    d.line(-32, 0, -20, 0); d.line(20, 0, 32, 0)
    d.pin("1", -32, 0, "L"); d.pin("2", 32, 0, "R")

# =============================================================== coax / connectors


@sym("coax_cable", "connector", "W", None, desc="coaxial cable segment (centre + shield)")
def coax_cable(d, p):
    d.two_pin(-32, 32)
    d.ellipse(-18, 0, 4, 7); d.ellipse(18, 0, 4, 7)
    d.line(-18, -7, 18, -7); d.line(-18, 7, 18, 7)
    d.line(0, 7, 0, 16); d.pin("S", 0, 16, "D")


def _rfconn(d, t):
    d.circle(0, 0, 9); d.dot(0, 0, 2.2); d.line(-32, 0, -2, 0); d.line(0, 9, 0, 24)
    d.pin("C", -32, 0, "L"); d.pin("S", 0, 24, "D")
    d.text(0, -15, t, 6)
    d.label_side = "e"


for _t, _nm in (("BNC", "conn_bnc"), ("UHF", "conn_so239"), ("SMA", "conn_sma")):
    sym(_nm, "connector", "J", None, label="e",
        desc={"UHF": "SO-239 / PL-259 (UHF)"}.get(_t, _t + " connector"))(lambda d, p, t=_t: _rfconn(d, t))


@sym("jack_mono", "connector", "J", None, desc="phone jack, mono (tip/sleeve)")
def jack_mono(d, p):
    d.rect(-24, -16, 6, 32, fill=True)
    d.pl([(32, -8), (-4, -8), (-8, -12), (-12, -8)])
    d.pl([(32, 8), (-18, 8)])
    d.pin("T", 32, -8, "R"); d.pin("S", 32, 8, "R")


@sym("jack_stereo", "connector", "J", None, desc="phone jack, stereo (tip/ring/sleeve)")
def jack_stereo(d, p):
    d.rect(-24, -16, 6, 32, fill=True)
    d.pl([(32, -8), (-4, -8), (-8, -12), (-12, -8)])
    d.pl([(32, 0), (4, 0), (0, -4), (-4, 0)])
    d.pl([(32, 8), (-18, 8)])
    d.pin("T", 32, -8, "R"); d.pin("R", 32, 0, "R"); d.pin("S", 32, 8, "R")


@sym("header", "connector", "J", None, param=2, label="n", desc="pin header 1xN (param)")
def header(d, p):
    n = max(1, min(40, p or 2))
    H = n * 2 * G
    d.rect(-8, -H // 2, 16, H)
    for i in range(n):
        y = -H // 2 + G + 2 * G * i
        d.circle(0, y, 2.5); d.line(8, y, 24, y); d.pin(str(i + 1), 24, y, "R")


@sym("terminal", "connector", "TB", None, label="n", desc="screw terminal / binding post")
def terminal(d, p):
    d.circle(0, 0, 5); d.line(-3.5, 3.5, 3.5, -3.5); d.line(5, 0, 16, 0); d.pin("1", 16, 0, "R")

# =============================================================== RF blocks


@sym("rf_amp", "rf", "U", None, desc="amplifier (triangle)")
def rf_amp(d, p):
    d.pg([(-18, -18), (-18, 18), (18, 0)]); d.two_pin(-18, 18, names=("IN", "OUT"))


@sym("mixer", "rf", "U", None, desc="mixer (RF / LO / IF)")
def mixer(d, p):
    d.circle(0, 0, 14); k = 14 / math.sqrt(2)
    d.line(-k, -k, k, k); d.line(-k, k, k, -k)
    d.line(-32, 0, -14, 0); d.line(14, 0, 32, 0); d.line(0, 14, 0, 32)
    d.pin("RF", -32, 0, "L"); d.pin("IF", 32, 0, "R"); d.pin("LO", 0, 32, "D")


@sym("oscillator", "rf", "U", "Hz", desc="oscillator / signal generator")
def oscillator(d, p):
    d.circle(0, 0, 14); d.wave(-8, 8, 0, 3); d.line(14, 0, 32, 0); d.pin("OUT", 32, 0, "R")


def _filter(d, cross):
    d.rect(-16, -16, 32, 32); d.two_pin(-16, 16, names=("IN", "OUT"))
    for i, y in enumerate((-8, 0, 8)):
        d.wave(-7, 7, y, 2)
        if i in cross:
            d.line(-3, y + 4, 3, y - 4)


for _nm, _cr, _ds in (("filter_lp", (0,), "low-pass filter"), ("filter_hp", (2,), "high-pass filter"),
                      ("filter_bp", (0, 2), "band-pass filter")):
    sym(_nm, "rf", "FL", "Hz", desc=_ds)(lambda d, p, c=_cr: _filter(d, c))


@sym("test_point", "annotation", "TP", None, label="e")
def test_point(d, p):
    d.circle(0, -10, 4); d.line(0, -6, 0, 0); d.pin("1", 0, 0, "D")


@sym("no_connect", "annotation", "", None, klass="anno", label=None)
def no_connect(d, p):
    d.line(-4, -4, 4, 4); d.line(-4, 4, 4, -4); d.pin("1", 0, 0, "R")


@sym("block", "block", "U", None, desc="generic block, text from value")
def block(d, p):
    d.rect(-24, -16, 48, 32); d.two_pin(-24, 24, names=("IN", "OUT"))


@sym("dummy_load", "rf", "R", "ohm", label="e", desc="dummy load")
def dummy_load(d, p):
    d.line(-32, 0, -16, 0); d.rect(-16, -10, 32, 20); d.zig(-12, 12, 0, 6, 5); d.pin("1", -32, 0, "L")

# --------------------------------------------- rarer parts (2-byte type index beyond here)


@sym("filter_bs", "rf", "FL", "Hz", desc="band-stop filter")
def filter_bs(d, p): _filter(d, (1,))


@sym("attenuator", "rf", "AT", None, desc="attenuator (value in dB)")
def attenuator(d, p):
    d.rect(-16, -16, 32, 32); d.two_pin(-16, 16, names=("IN", "OUT")); d.zig(-10, 10, 0, 6, 5)
    d.text(0, -10, "dB", 6)


@sym("coupler", "rf", "DC", None, desc="directional coupler")
def coupler(d, p):
    d.rect(-24, -16, 48, 32); d.two_pin(-24, 24, names=("IN", "OUT"))
    d.line(-24, 0, 24, 0); d.line(-14, 8, 14, 8); d.arrowhead(-14, 8, 180, 5)
    d.line(-16, 16, -16, 24); d.line(16, 16, 16, 24)
    d.pin("REF", -16, 24, "D"); d.pin("FWD", 16, 24, "D")


@sym("circulator", "rf", "U", None)
def circulator(d, p):
    d.circle(0, 0, 14); d.arc(0, 0, 8, 200, 250); d.arrowhead(8 * math.cos(math.radians(90)), 8 * math.sin(math.radians(90)), 180, 5)
    d.line(-32, 0, -14, 0); d.line(14, 0, 32, 0); d.line(0, 14, 0, 32)
    d.pin("1", -32, 0, "L"); d.pin("2", 32, 0, "R"); d.pin("3", 0, 32, "D")


@sym("spark_gap", "protection", "E", None, desc="spark gap / gas discharge tube")
def spark_gap(d, p):
    d.two_pin(-4, 4); d.pg([(-4, 0), (-12, -6), (-12, 6)]); d.pg([(4, 0), (12, -6), (12, 6)])
    d.line(-32, 0, -12, 0); d.line(12, 0, 32, 0)


@sym("optocoupler", "ic", "U", None, desc="optocoupler (LED + phototransistor)")
def optocoupler(d, p):
    d.rect(-28, -24, 56, 48)
    d.line(-40, -16, -14, -16); d.line(-14, -16, -14, -6); d.line(-40, 16, -14, 16); d.line(-14, 16, -14, 6)
    d.pg([(-20, -6), (-8, -6), (-14, 6)], fill=True); d.line(-20, 6, -8, 6)
    d.arrow(-4, -2, 4, -2, 4); d.arrow(-4, 4, 4, 4, 4)
    d.line(10, -10, 10, 10); d.pl([(10, -4), (20, -12), (20, -16), (40, -16)]); d.pl([(10, 4), (20, 12), (20, 16), (40, 16)])
    d.arrowhead(19, 11, 40, 5)
    d.pin("A", -40, -16, "L"); d.pin("K", -40, 16, "L"); d.pin("C", 40, -16, "R"); d.pin("E", 40, 16, "R")


@sym("lamp_incand", "indicator", "DS", None, desc="incandescent lamp")
def lamp_incand(d, p):
    d.two_pin(-12, 12); d.circle(0, 0, 12)
    d.pl([(-12, 0), (-6, 0)]); d.arc(0, 0, 6, 180, 180); d.pl([(6, 0), (12, 0)])


@sym("triac", "diode", "Q", None)
def triac(d, p):
    d.two_pin(-8, 8, names=("MT1", "MT2"))
    d.line(-8, -10, -8, 10); d.line(8, -10, 8, 10)
    d.pg([(-8, -10), (-8, 0), (8, -5)], fill=True); d.pg([(8, 0), (8, 10), (-8, 5)], fill=True)
    d.pl([(8, 6), (16, 14), (16, 24)]); d.pin("G", 16, 24, "D")


@sym("phototransistor", "transistor", "Q", None, label="e")
def phototransistor(d, p):
    _bjt(d, False, photo=True); _light_arrows(d, False, -26, -8)


@sym("dc_jack", "connector", "J", None, desc="DC barrel jack")
def dc_jack(d, p):
    d.rect(-24, -12, 20, 8, fill=False); d.pl([(-4, -8), (32, -8)])
    d.pl([(32, 8), (-10, 8), (-14, 2), (-18, 8)])
    d.pin("+", 32, -8, "R"); d.pin("-", 32, 8, "R")


@sym("crystal_filter", "rf", "FL", "Hz", desc="crystal / ceramic filter block")
def crystal_filter(d, p):
    d.rect(-20, -16, 40, 32); d.two_pin(-20, 20, names=("IN", "OUT"))
    d.line(-6, -8, -6, 8); d.rect(-3, -9, 6, 18); d.line(6, -8, 6, 8)


@sym("vsrc_pulse", "source", "V", "V", label="e", desc="pulse / square source")
def vsrc_pulse(d, p):
    _src_circle(d); d.pl([(-8, 4), (-3, 4), (-3, -4), (3, -4), (3, 4), (8, 4)])
    d.pin("1", 0, -32, "U"); d.pin("2", 0, 32, "D")


@sym("earphone", "audio", "J", None, desc="earphone / crystal earpiece")
def earphone(d, p):
    d.arc(-8, 0, 12, 270, 180); d.line(-8, -12, -8, 12)
    d.pl([(-8, -8), (-32, -8)]); d.pl([(-8, 8), (-32, 8)])
    d.pin("1", -32, -8, "L"); d.pin("2", -32, 8, "L")


# ------------------------------------------------------------ index budget (before the library is frozen)
# A type index below 128 costs one byte in a SCHEM payload, 128 and up two. Test points and no-connect
# marks sit on almost every real schematic, so they swap places with two rarely used parts that were
# in the one-byte range (a full-wave rectifier tube and a dual-gate MOSFET).
_ONE_BYTE_SWAPS = (("test_point", "tube_rect_fw"), ("no_connect", "nmos_dualgate"))


def _apply_one_byte_swaps():
    pos = {x.name: i for i, x in enumerate(REG)}
    for hi, lo in _ONE_BYTE_SWAPS:
        i, j = pos[hi], pos[lo]
        assert i >= 128 > j, (hi, lo)
        REG[i], REG[j] = REG[j], REG[i]
        pos[hi], pos[lo] = j, i
    for i, x in enumerate(REG):
        x.idx, x.sid = i, 256 + i


_apply_one_byte_swaps()


# ------------------------------------------------------------------- tables
BY_NAME = {s.name: s for s in REG}
BY_SID = {s.sid: s for s in REG}
assert len(REG) <= 256, len(REG)


def library_digest() -> bytes:
    """SHA-256 over the canonical library data: per type its name, pins (default param) and
    both style bodies as encoded SCRIBE ops. Used for the REQLIB / library-set hash."""
    import hashlib
    from .. import format as F
    h = hashlib.sha256()
    for info in REG:
        h.update(repr((info.idx, info.name, info.prefix, info.pins())).encode())
        for style in ("ieee", "iec"):
            w = F.W()
            F.encode_ops(info.build(style).ops, w)
            h.update(bytes(w.b))
    return h.digest()
