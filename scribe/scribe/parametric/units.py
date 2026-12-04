"""ADR 0017 section D prototype: unit registry, exact conversions (Fractions), number/date localisation, rounding.
Everything here is rational/integer arithmetic; no floats are used for values."""
from fractions import Fraction as Fr
import math

PI = Fr(3141592653589793, 10**15)                 # 'pi-v1': the normative rational pi (16 digits)
C = 299792458                                      # m/s, exact
LB = Fr(45359237, 10**8); G0 = Fr(980665, 10**5)   # lb (kg) and g0 (m/s^2), exact
INCH = Fr(254, 10000); FOOT = Fr(3048, 10000); MILE = FOOT * 5280; NMI = Fr(1852)

# dimension -> canonical (wire-reference) unit used for the exact conversion table
CANON = dict(LEN="m", TIME="s", FREQ="Hz", SPEED="m/s", PRESS="Pa", TEMP="K", ANGLE="deg", POWER="W", LEVEL="dBm", GAIN="dBi",
             VOLT="V", CURR="A", RES="Ω", CAP="F", IND="H", COND="S", CHARGE="C", ENERGY="J", FIELD="T", RATIO="1",
             REL="dB", ABSD="Gy", EQD="Sv", DOSERATE="Sv/h", ACT="Bq", EXPO="C/kg", ILLUM="lx", RAIN="mm/h",
             SWR="SWR", SFI="SFI", COUNT="QSO", CD="cd", LM="lm", WL="m")

# (id, symbol, name, dim, factor(canon = v*factor + off), off, default decimals, SI-prefixable, note)
U = []
def u(i, sym, name, dim, f=1, off=0, dp=0, pref=False, note=""): U.append(dict(id=i, sym=sym, name=name, dim=dim, f=Fr(f), off=Fr(off), dp=dp, pref=pref, note=note))
# --- frozen from section A.5 (ids 1-25)
u(1, "Hz", "hertz", "FREQ", 1, 0, 0, True); u(2, "W", "watt", "POWER", 1, 0, 1, True); u(3, "V", "volt", "VOLT", 1, 0, 1, True); u(4, "A", "ampere", "CURR", 1, 0, 1, True)
u(5, "Ω", "ohm", "RES", 1, 0, 1, True); u(6, "dB", "decibel", "REL", 1, 0, 1, False); u(7, "dBm", "decibel-milliwatt", "LEVEL", 1, 0, 1, False)
u(8, "dBi", "decibel isotropic", "GAIN", 1, 0, 1, False); u(9, "%", "percent", "RATIO", Fr(1, 100), 0, 0, False)
u(10, "°C", "degree Celsius", "TEMP", 1, Fr(27315, 100), 1, False); u(11, "m", "metre", "LEN", 1, 0, 0, True); u(12, "km", "kilometre", "LEN", 1000, 0, 1, False, "alias of m + k")
u(13, "s", "second", "TIME", 1, 0, 0, True); u(14, "min", "minute", "TIME", 60, 0, 0, False); u(15, "kt", "knot", "SPEED", Fr(1852, 3600), 0, 0, False)
u(16, "SWR", "standing-wave ratio", "SWR", 1, 0, 2, False, "shown n:1"); u(17, "hPa", "hectopascal", "PRESS", 100, 0, 1, False, "alias of Pa + h")
u(18, "mm", "millimetre", "LEN", Fr(1, 1000), 0, 1, False, "alias of m + m"); u(19, "SFI", "solar flux unit", "SFI", 1, 0, 0, False, "10⁻²² W m⁻² Hz⁻¹")
u(20, "nT", "nanotesla", "FIELD", Fr(1, 10**9), 0, 0, False, "alias of T + n"); u(21, "QSO", "contact", "COUNT", 1, 0, 0, False)
u(22, "kHz", "kilohertz", "FREQ", 1000, 0, 1, False, "alias of Hz + k"); u(23, "MHz", "megahertz", "FREQ", 10**6, 0, 3, False, "alias of Hz + M")
u(24, "dBc", "decibel relative to carrier", "REL", 1, 0, 1, False, "label only; never converted to dB"); u(25, "°", "degree (angle)", "ANGLE", 1, 0, 0, False)
# --- new in this ADR
u(26, "GHz", "gigahertz", "FREQ", 10**9, 0, 3, False, "alias of Hz + G"); u(27, "mW", "milliwatt", "POWER", Fr(1, 1000), 0, 0, False, "alias of W + m"); u(28, "kW", "kilowatt", "POWER", 1000, 0, 2, False, "alias of W + k")
u(29, "dBd", "decibel dipole", "GAIN", 1, Fr(43, 20), 1, False, "dBi = dBd + 2.15 (convention)"); u(30, "dBW", "decibel-watt", "LEVEL", 1, 30, 1, False, "dBm = dBW + 30")
u(31, "dBµV", "decibel-microvolt (50 Ω)", "LEVEL", 1, -107, 1, False, "dBm = dBµV − 107 (50 Ω convention)")
u(32, "S", "S-unit, HF", "LEVEL", 6, -127, 0, False, "S9 = −73 dBm, 6 dB per S-unit (IARU Region 1, below 30 MHz)")
u(33, "S(V)", "S-unit, VHF and up", "LEVEL", 6, -147, 0, False, "S9 = −93 dBm (IARU Region 1, above 30 MHz)")
u(34, "ppm", "parts per million", "RATIO", Fr(1, 10**6), 0, 1, False); u(35, "ppb", "parts per billion", "RATIO", Fr(1, 10**9), 0, 1, False)
u(36, "K", "kelvin", "TEMP", 1, 0, 1, False); u(37, "°F", "degree Fahrenheit", "TEMP", Fr(5, 9), Fr(45967, 100) * Fr(5, 9), 1, False)
u(38, "cm", "centimetre", "LEN", Fr(1, 100), 0, 1, False, "alias of m + c"); u(39, "in", "inch", "LEN", INCH, 0, 2, False); u(40, "ft", "foot", "LEN", FOOT, 0, 0, False)
u(41, "yd", "yard", "LEN", FOOT * 3, 0, 0, False); u(42, "mi", "statute mile", "LEN", MILE, 0, 1, False); u(43, "nmi", "nautical mile", "LEN", NMI, 0, 1, False, "symbol NM on charts; `nm` is nanometre")
u(44, "fm", "fathom", "LEN", FOOT * 6, 0, 1, False); u(45, "FL", "flight level (100 ft)", "LEN", FOOT * 100, 0, 0, False, "display only, 3 digits: FL100")
u(46, "m(λ)", "metre, wavelength designation", "WL", 1, 0, 1, False, "kind-locked: never converts, never prefix-scaled; prints m (§D.6)")
u(47, "m/s", "metre per second", "SPEED", 1, 0, 1, False); u(48, "km/h", "kilometre per hour", "SPEED", Fr(5, 18), 0, 0, False); u(49, "mph", "mile per hour", "SPEED", MILE / 3600, 0, 0, False)
u(50, "ft/min", "foot per minute", "SPEED", FOOT / 60, 0, 0, False); u(51, "ft/s", "foot per second", "SPEED", FOOT, 0, 1, False)
u(52, "Pa", "pascal", "PRESS", 1, 0, 0, True); u(53, "kPa", "kilopascal", "PRESS", 1000, 0, 2, False, "alias of Pa + k"); u(54, "inHg", "inch of mercury (conventional)", "PRESS", Fr(3386389, 1000), 0, 2, False, "1 inHg = 3386.389 Pa")
u(55, "mmHg", "millimetre of mercury", "PRESS", Fr(133322387415, 10**9), 0, 1, False); u(56, "psi", "pound-force per square inch", "PRESS", LB * G0 / INCH ** 2, 0, 2, False)
u(57, "atm", "standard atmosphere", "PRESS", 101325, 0, 3, False); u(58, "mbar", "millibar", "PRESS", 100, 0, 1, False, "same factor as hPa; label only")
u(59, "rad", "radian", "ANGLE", 180 / PI, 0, 3, True, "uses pi-v1"); u(60, "′", "arcminute", "ANGLE", Fr(1, 60), 0, 1, False); u(61, "″", "arcsecond", "ANGLE", Fr(1, 3600), 0, 0, False)
u(62, "mil", "angular mil (NATO, 6400 per circle)", "ANGLE", Fr(360, 6400), 0, 0, False)
u(63, "h", "hour", "TIME", 3600, 0, 1, False); u(64, "d", "day", "TIME", 86400, 0, 2, False); u(65, "ms", "millisecond", "TIME", Fr(1, 1000), 0, 0, False, "alias of s + m")
u(66, "F", "farad", "CAP", 1, 0, 1, True); u(67, "H", "henry", "IND", 1, 0, 1, True); u(68, "S", "siemens", "COND", 1, 0, 1, True, "symbol clashes with S-unit: the id decides")
u(69, "C", "coulomb", "CHARGE", 1, 0, 1, True); u(70, "J", "joule", "ENERGY", 1, 0, 1, True); u(71, "Wh", "watt-hour", "ENERGY", 3600, 0, 1, True); u(72, "Ah", "ampere-hour", "CHARGE", 3600, 0, 1, True)
u(73, "T", "tesla", "FIELD", 1, 0, 1, True); u(74, "G", "gauss", "FIELD", Fr(1, 10000), 0, 2, False)
u(75, "Gy", "gray", "ABSD", 1, 0, 2, True); u(76, "rad(D)", "rad (absorbed dose)", "ABSD", Fr(1, 100), 0, 1, False, "symbol `rad`; not the angle unit"); u(77, "Sv", "sievert", "EQD", 1, 0, 2, True)
u(78, "rem", "rem", "EQD", Fr(1, 100), 0, 1, False); u(79, "Sv/h", "sievert per hour", "DOSERATE", 1, 0, 2, True); u(80, "rem/h", "rem per hour", "DOSERATE", Fr(1, 100), 0, 1, True)
u(81, "Bq", "becquerel", "ACT", 1, 0, 0, True); u(82, "Ci", "curie", "ACT", 37 * 10**9, 0, 3, True); u(83, "R", "roentgen", "EXPO", Fr(258, 10**6), 0, 2, True)
u(84, "lx", "lux", "ILLUM", 1, 0, 0, True); u(85, "fc", "foot-candle", "ILLUM", 1 / FOOT ** 2 if False else Fr(1) / FOOT ** 2, 0, 1, False)
u(86, "cd", "candela", "CD", 1, 0, 0, True); u(87, "lm", "lumen", "LM", 1, 0, 0, True)
u(88, "mm/h", "millimetre per hour", "RAIN", 1, 0, 1, False); u(89, "in/h", "inch per hour", "RAIN", Fr(254, 10), 0, 2, False)
BY_ID = {x["id"]: x for x in U}; BY_SYM = {}
for x in U: BY_SYM.setdefault(x["sym"], x)

# alias rows: id -> (base unit id, fixed prefix factor); informative (the factor table above already includes them)
ALIASES = {12: (11, "k"), 18: (11, "m"), 22: (1, "k"), 23: (1, "M"), 26: (1, "G"), 27: (2, "m"), 28: (2, "k"), 17: (52, "h"), 20: (73, "n"), 38: (11, "c"), 53: (52, "k"), 65: (13, "m")}

# ---------------------------------------------------------------- conversion
def convert(v, from_id, to_id):
    """exact: v is an int/Fraction in `from` units; returns Fraction in `to` units. Wavelength (WL) has no conversions."""
    a, b = BY_ID[from_id], BY_ID[to_id]
    if a["dim"] != b["dim"]: raise ValueError("dimension mismatch %s -> %s" % (a["sym"], b["sym"]))
    if a["dim"] == "WL" and from_id != to_id: raise ValueError("wavelength never converts")
    canon = Fr(v) * a["f"] + a["off"]
    return (canon - b["off"]) / b["f"]

def rha(x, dp=0):
    """round half away from zero to dp decimals; returns an integer count of 10^-dp units"""
    x = Fr(x) * 10 ** dp; n = abs(x)
    q = (2 * n.numerator + n.denominator) // (2 * n.denominator)
    return -q if x < 0 else q

# ---------------------------------------------------------------- number format
LOCALES = {  # switch 13
    1: dict(tag="en", dec=".", grp=",", style="3", dsep="/"),
    2: dict(tag="de", dec=",", grp=".", style="3", dsep="."),
    3: dict(tag="fr", dec=",", grp="\u202f", style="3", dsep="/"),
    4: dict(tag="ch", dec=".", grp="\u2019", style="3", dsep="."),
    5: dict(tag="in", dec=".", grp=",", style="3;2", dsep="/"),
    6: dict(tag="plain", dec=".", grp="", style="3", dsep="-"),
    7: dict(tag="plainc", dec=",", grp="", style="3", dsep="/"),
}
MINUS = "\u2212"
def group(intpart, grp, style):
    if not grp or len(intpart) < 4: return intpart
    if style == "3;2":
        head, tail = intpart[:-3], intpart[-3:]; parts = []
        while len(head) > 2: parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        return grp.join(parts + [tail])
    parts = []
    while len(intpart) > 3: parts.insert(0, intpart[-3:]); intpart = intpart[:-3]
    return grp.join([intpart] + parts)
def fmt_number(x, dp, loc=1, grouping=False, sign=False):
    L = LOCALES[loc]; q = rha(x, dp); neg = q < 0; q = abs(q)
    s = str(q).rjust(dp + 1, "0"); ip, fp = (s[:-dp], s[-dp:]) if dp else (s, "")
    if grouping: ip = group(ip, L["grp"], L["style"])
    out = ip + (L["dec"] + fp if dp else "")
    return (MINUS if neg else ("+" if sign and q else "")) + out

PREFIXES = [(-12, "p"), (-9, "n"), (-6, "µ"), (-3, "m"), (0, ""), (3, "k"), (6, "M"), (9, "G"), (12, "T")]
def autoprefix(x, dp):
    """x Fraction in the base unit; returns (scaled Fraction, prefix, exp); chooses so the ROUNDED mantissa is in [1, 1000)"""
    if x == 0: return x, "", 0
    ax = abs(x); e = 0
    # integer decade of ax
    num, den = ax.numerator, ax.denominator
    dec = len(str(num)) - len(str(den))
    if Fr(num, den) < Fr(10) ** dec: dec -= 1
    g = (dec // 3) * 3; g = max(-12, min(12, g))
    for _ in range(2):
        m = x / Fr(10) ** g
        if abs(m) < 1000 and abs(Fr(rha(m, dp), 10 ** dp)) < 1000: break
        g += 3
    return x / Fr(10) ** g, dict(PREFIXES)[g], g

# ---------------------------------------------------------------- unit systems (switch 11): role -> [(unit id, lower threshold in the role's canon unit)]
SYSTEMS = {0: "default", 1: "metric (SI)", 2: "imperial (US customary)", 3: "aviation", 4: "maritime"}
ROLES = {  # role: (dimension, {system: [(unit_id, threshold_in_canon)]})
    "distance": ("LEN", {1: [(11, 0), (12, 1000)], 2: [(40, 0), (42, MILE)], 3: [(43, 0)], 4: [(11, 0), (43, NMI / 10)]}),
    "altitude": ("LEN", {1: [(11, 0)], 2: [(40, 0)], 3: [(40, 0)], 4: [(11, 0)]}),
    "depth": ("LEN", {1: [(11, 0)], 2: [(40, 0)], 3: [(40, 0)], 4: [(11, 0)]}),
    "visibility": ("LEN", {1: [(11, 0), (12, 1000)], 2: [(42, 0)], 3: [(11, 0), (12, 5000)], 4: [(43, 0)]}),
    "speed": ("SPEED", {1: [(48, 0)], 2: [(49, 0)], 3: [(15, 0)], 4: [(15, 0)]}),
    "vspeed": ("SPEED", {1: [(47, 0)], 2: [(50, 0)], 3: [(50, 0)], 4: [(47, 0)]}),
    "temp": ("TEMP", {1: [(10, 0)], 2: [(37, 0)], 3: [(10, 0)], 4: [(10, 0)]}),
    "baro": ("PRESS", {1: [(17, 0)], 2: [(54, 0)], 3: [(17, 0)], 4: [(17, 0)]}),
    "precip": ("LEN", {1: [(18, 0)], 2: [(39, 0)], 3: [(18, 0)], 4: [(18, 0)]}),
    "rainrate": ("RAIN", {1: [(88, 0)], 2: [(89, 0)], 3: [(88, 0)], 4: [(88, 0)]}),
    "absdose": ("ABSD", {1: [(75, 0)], 2: [(76, 0)], 3: [(75, 0)], 4: [(75, 0)]}),
    "dose": ("EQD", {1: [(77, 0)], 2: [(78, 0)], 3: [(77, 0)], 4: [(77, 0)]}),
    "doserate": ("DOSERATE", {1: [(79, 0)], 2: [(80, 0)], 3: [(79, 0)], 4: [(79, 0)]}),
    "activity": ("ACT", {1: [(81, 0)], 2: [(82, 0)], 3: [(81, 0)], 4: [(81, 0)]}),
    "illum": ("ILLUM", {1: [(84, 0)], 2: [(85, 0)], 3: [(84, 0)], 4: [(84, 0)]}),
}
def pick_unit(role, system, wire_unit, wire_value):
    dim, table = ROLES[role]; system = system or 1
    canon = convert(wire_value, wire_unit, [i for i in table[1]][0] and table[1][0][0] if False else table[1][0][0]) if False else None
    base = table[system][0][0]
    # threshold test is done in the role's first-choice metric canon (metres, m/s, ...): use the canonical unit
    cv = Fr(wire_value) * BY_ID[wire_unit]["f"] + BY_ID[wire_unit]["off"]
    chosen = table[system][0][0]
    for uid, thr in table[system]:
        if abs(cv) >= thr: chosen = uid
    return chosen

def render_info(wire_value, wire_unit, role=None, system=0, loc=1, lock=False, unit_override=0, prefix_mode=1, show="sym", grouping=False, dp=None, kind=None):
    """returns (display string, converted?, original string). `kind="wavelength"` (band designations, wavelength fields) locks by kind.
    converted = the shown unit differs from the sent unit. The original is always recomputable from the wire value."""
    w = BY_ID[wire_unit]
    if kind == "wavelength" or w["dim"] == "WL": lock = True
    if lock: tgt = wire_unit
    elif unit_override: tgt = unit_override
    elif role and system: tgt = pick_unit(role, system, wire_unit, wire_value)
    else: tgt = wire_unit
    t = BY_ID[tgt]
    x = convert(wire_value, wire_unit, tgt)
    d = t["dp"] if dp is None else dp
    sym = t["sym"] if show == "sym" else t["name"]
    if tgt == 46: sym = "m" if show == "sym" else "metre"
    orig = original_text(wire_value, wire_unit, loc, show)
    if tgt in (32, 33):                                            # S-unit display rule
        n = rha(x, 0); s = "S%d" % max(0, n) if n <= 9 else "S9+%d dB" % rha(6 * (x - 9), 0)
        return s, tgt != wire_unit, orig
    if prefix_mode == 1 and not lock and t["pref"] and not unit_override and tgt == wire_unit:
        if t["dim"] == "FREQ":
            xs, p, _ = autoprefix(x, 3); dpp = {"": 0, "k": 1, "M": 3, "G": 3, "T": 3}.get(p, 3)
            return fmt_number(xs, dpp, loc, grouping) + " " + p + sym, False, orig
        xs, p, _ = autoprefix(x, d)
        return trim(fmt_number(xs, d, loc, grouping), loc) + " " + p + sym, False, orig
    if lock and tgt == wire_unit:
        d = exact_dp(wire_value) if dp is None else dp                   # locked: the sent decimals
    return fmt_number(x, d, loc, grouping) + " " + sym, tgt != wire_unit, orig

def trim(s, loc):
    """prefix-scaled mantissas drop trailing fractional zeros (1.50 -> 1.5, 3.0 -> 3)"""
    d = LOCALES[loc]["dec"]
    if d in s:
        s = s.rstrip("0"); s = s[:-len(d)] if s.endswith(d) else s
    return s
def render(*a, **k): return render_info(*a, **k)[0]

def exact_dp(x):
    """number of decimals of a finite decimal rational"""
    x = Fr(x)
    for dp in range(0, 13):
        if (x * 10 ** dp).denominator == 1: return dp
    return 12
def original_text(wire_value, wire_unit, loc=1, show="sym"):
    """the value exactly as sent: the wire unit and every wire digit (a metric prefix may be applied, that is not a unit conversion)"""
    t = BY_ID[wire_unit]; x = Fr(wire_value); p = ""
    sym = ("m" if wire_unit == 46 else t["sym"]) if show == "sym" else t["name"]
    if t["pref"] and x != 0 and wire_unit != 46 and show == "sym":
        x, p, _ = autoprefix(x, 0)
    return fmt_number(x, exact_dp(x), loc) + " " + p + sym

# dates and clocks
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
def civil_from_days(z):                 # days since 2020-01-01 -> (y, m, d)  (Hinnant's algorithm, integer only)
    z += 18262 + 719468                 # 2020-01-01 is 18262 days after 1970-01-01
    era = (z if z >= 0 else z - 146096) // 146097; doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365; y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100); mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1; m = mp + 3 if mp < 10 else mp - 9
    return (y + (1 if m <= 2 else 0), m, d)
def fmt_date(days, order=1, loc=1):
    y, m, d = civil_from_days(days); s = LOCALES[loc]["dsep"]
    if order == 1: return "%04d-%02d-%02d" % (y, m, d)
    if order == 2: return "%02d%s%02d%s%04d" % (d, s, m, s, y)
    if order == 3: return "%02d/%02d/%04d" % (m, d, y)
    if order == 4: return "%d %s %04d" % (d, MONTHS[m - 1], y)
def fmt_utc(minutes, h12=False):
    h, m = divmod(minutes % 1440, 60)
    if not h12: return "%02d:%02dZ" % (h, m)
    ap = "AM" if h < 12 else "PM"; hh = h % 12 or 12
    return "%d:%02d %s UTC" % (hh, m, ap)

# ---------------------------------------------------------------- times and zones (section D.7)
def zone_offset(code):
    """zone tag byte -> minutes east of UTC. 0 untagged, 1 UTC (explicit), 2..106 fixed offsets in 15 minute steps from -12:00 to +14:00"""
    if code == 1: return 0
    if 2 <= code <= 106: return (code - 2 - 48) * 15
    raise ValueError("zone code")
def zone_code(offset_min): return 2 + offset_min // 15 + 48
def zone_label(off):
    if off == 0: return "UTC"
    h, m = divmod(abs(off), 60); return "UTC" + ("+" if off > 0 else MINUS) + str(h) + (":%02d" % m if m else "")
def render_time(minutes, date_days=None, tag=0, viewer_off=0, h12=False, lock=False, order=1, loc=1, viewer_label=None):
    """returns (text, converted?). untagged and unlocked -> the viewer's local zone; tagged or locked -> as sent.
    If a date is given it moves with the time; if not, a day shift is shown as (+1d) / (-1d)."""
    def clock(mm, label, z):
        h, m = divmod(mm % 1440, 60)
        if not h12: return "%02d:%02d" % (h, m) + ("Z" if z else " " + label)
        return "%d:%02d %s %s" % (h % 12 or 12, m, "AM" if h < 12 else "PM", "UTC" if z else label)
    if lock or tag:
        off = 0 if (lock and not tag) or tag == 1 else zone_offset(tag)
        t = minutes + off; dd = (date_days or 0) + (t // 1440); z = off == 0
        txt = clock(t, zone_label(off), z)
        if date_days is not None: txt = fmt_date(dd, order, loc) + " " + txt
        elif t // 1440: txt += " (%s1d)" % ("+" if t // 1440 > 0 else MINUS)
        return txt, False
    off = viewer_off; t = minutes + off; shift = t // 1440
    label = viewer_label or zone_label(off)
    txt = clock(t, label, off == 0 and False)
    if off == 0: txt = clock(t, "UTC", True)
    if date_days is not None: txt = fmt_date(date_days + shift, order, loc) + " " + txt
    elif shift: txt += " (%s1d)" % ("+" if shift > 0 else MINUS)
    return txt, off != 0

# log <-> linear power (table pow10-v1): T[i] = round(10^(i/100) * 2^30), i = 0..99 ; dB in tenths
def pow_table():
    # integer-only computation of 10^(i/100) to 12 digits via exact integer root-by-bisection on i-th powers
    out = []
    for i in range(100):
        target = 10 ** (12 * 100)                             # compute floor(10^(i/100) * 10^12) : find x with x^100 <= 10^(1200+... )
        lo, hi = 10 ** 12, 10 ** 13
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if mid ** 100 <= 10 ** (1200) * 10 ** i: lo = mid
            else: hi = mid - 1
        out.append(lo)                                         # 10^(i/100) * 10^12, truncated
    return out
POW = pow_table()
def dbm_to_mw_x1e9(d10):
    """dBm in tenths of dB -> milliwatts x 10^9 as an integer (round half away). 10^(d/100) with d in tenths: decade = d // 100, rest = d mod 100"""
    q, r = divmod(d10, 100); v = POW[r] * 10 ** 9     # x 10^12 * 10^9 / 10^12 -> scale
    num = POW[r]; 
    # mW*1e9 = 10^(q) * POW[r] / 10^12 * 1e9 = POW[r] * 10^(q-3)
    e = q - 3
    return Fr(num) * Fr(10) ** e


def axis_label(value, axis, viewer, changes):
    """Return displayed text and retain the original for a converted quantity."""
    uq = axis.get("unit", 0)
    unit = uq & 127
    if not unit or unit not in BY_ID:
        return str(value)
    role = viewer.get("roles", {}).get(unit)
    system = viewer.get("system", 0)
    locale = viewer.get("locale", 1)
    label, converted, original = render_info(Fr(str(value)), unit, role, system,
                                             locale, lock=bool(uq & 128))
    if converted:
        changes.append({"display": label, "original": original})
    return label
