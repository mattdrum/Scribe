"""Component value coding for the SCHEM record.

numeric value  = m * 10^e, sent as one varint  zz(m) << 5 | (e + 15)   (e in -15..16)
                 1 x 10^e (10k, 100n, 1u, 1M ...) is 1 byte; 2-3 significant digits 2 bytes.
text value     = u k: k > 0 -> entry k-1 of the standard PART table (1 byte for common
                 ham parts), k = 0 -> a tstr follows (STX1 or raw UTF-8).
Unit is implied by the symbol (ohm, F, H, Hz, V, A); the receiver formats it."""
from decimal import Decimal

PREFIX = {-15: "f", -12: "p", -9: "n", -6: "u", -3: "m", 0: "", 3: "k", 6: "M", 9: "G", 12: "T"}
UNIT_SUFFIX = {"ohm": "", "F": "F", "H": "H", "Hz": "Hz", "V": "V", "A": "A", None: ""}

# standard part-number table (library 9 data, append-only within a version)
PARTS = """2N3904 2N3906 2N2222A 2N2907 2N4401 2N4403 BC547 BC557 2N7000 BS170 IRF510 IRF530 BS250
MPF102 J310 2N5457 2N3819 BF998 BF981 3N211 40673 1N4148 1N914 1N4001 1N4007 1N5817 1N5819
1N34A 1N60 BAT41 BAT85 BB112 MV209 1N4733A 1N4742A 1N5408 LM386 NE602 SA612 NE5532 TL072
LM358 LM741 NE555 LM317 7805 7809 7812 78L05 78L09 LM7805 TDA2822 MC1350 CD4066 74HC00
74HC04 74HC74 ATTINY85 ATMEGA328P SI5351 AD9850 12AX7 12AU7 12AT7 6AU6 6BA6 6BE6 6V6 6L6 6146
807 EL84 6C4 6SN7 5Y3 5U4 6X4 1T4 3A4 1N4744A FT37-43 FT50-43 T37-2 T37-6 T50-2 T50-6 T68-2
BN43-202 FT82-43 FT114-43 FT240-43 FT140-43 TO-220 LED RED GRN 50R 8R 1:1 4:1 9:1 49:1
SO-239 BNC SMA PL-259 2N5109 2SC1971 RD16HHF1 RD06HHF1 MRF101 BFR92""".split()
PART_IDX = {p: i for i, p in enumerate(PARTS)}

# common IC pin names (library data). 0 = literal string follows.
PINNAMES = """VCC GND VDD VSS VEE IN OUT IN+ IN- OUT1 OUT2 IN1 IN2 EN CLK D Q /Q R S RST CS SCK SDA SCL
MOSI MISO TX RX ADJ BYP NC OSC OSC1 OSC2 OSCB OSCE INA INB OUTA OUTB GAIN BIAS V+ V- ~ A B C
CT FB SW COMP SS PG LO RF IF AF AGC MUTE""".split()
PIN_IDX = {p: i for i, p in enumerate(PINNAMES)}


def zz(v):
    return (v << 1) ^ (v >> 63)


def unzz(u):
    return (u >> 1) ^ -(u & 1)


def num_split(x):
    """float/str -> (m, e) with m integer without trailing zeros"""
    d = Decimal(str(x)).normalize()
    sign, digits, exp = d.as_tuple()
    m = int("".join(map(str, digits)) or "0")
    if sign:
        m = -m
    while m and m % 10 == 0:
        m //= 10; exp += 1
    return m, exp


SI = {"f": -15, "p": -12, "n": -9, "u": -6, "µ": -6, "m": -3, "k": 3, "K": 3, "M": 6, "G": 9, "R": 0}


def parse_value(t):
    """'4k7' '100n' '2.2u' '7.030M' '47' '1R5' '9V' -> float, or None if not a plain number"""
    s = t.strip().replace("Ω", "").replace("ohm", "")
    for u in ("Hz", "F", "H", "V", "A"):
        if s.endswith(u) and len(s) > len(u):
            s = s[: -len(u)]
            break
    if not s:
        return None
    for i, ch in enumerate(s):
        if ch in SI and i > 0 and s[:i].replace(".", "").lstrip("-").isdigit():
            rest = s[i + 1:]
            if rest and not rest.isdigit():
                return None
            if "." in s[:i] and rest:
                return None
            num = s[:i] + ("." + rest if rest else "")
            return float(Decimal(num) * Decimal(10) ** SI[ch])
    try:
        return float(Decimal(s))
    except Exception:
        return None


def enc_num(w, x):
    enc_me(w, *num_split(x))


def enc_me(w, m, e):
    if not -15 <= e <= 16:          # rescale mantissa into range
        while e > 16:
            m *= 10; e -= 1
        while e < -15:
            m = round(m / 10); e += 1
    w.u(zz(m) << 5 | (e + 15))


def dec_num(r):
    v = r.u()
    m, e = unzz(v >> 5), (v & 31) - 15
    return m, e


def fmt_num(m, e, unit=None, rkm=False):
    """engineering notation: 4.7k, 100nF, 7.03MHz, 9V"""
    if m == 0:
        return "0" + UNIT_SUFFIX.get(unit, "")
    v = Decimal(m) * Decimal(10) ** e
    neg = v < 0
    v = abs(v)
    exp3 = 0
    while v >= 1000 and exp3 < 12:
        v /= 1000; exp3 += 3
    while v < 1 and exp3 > -15:
        v *= 1000; exp3 -= 3
    s = format(v.normalize(), "f")
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    pre = PREFIX[exp3]
    u = UNIT_SUFFIX.get(unit, "")
    if rkm and pre and "." in s:                        # IEC 60062 style: 4k7, 2u2
        s = s.replace(".", pre); pre = ""
    elif rkm and unit == "ohm" and not pre and "." in s:
        s = s.replace(".", "R")
    return ("-" if neg else "") + s + pre + u


def enc_text(w, t):
    if t in PART_IDX:
        w.u(PART_IDX[t] + 1)
    else:
        w.u(0); w.str(t)


def dec_text(r, *, fallback=False):
    k = r.u()
    if fallback and k > len(PARTS):
        return "?"
    return PARTS[k - 1] if k else r.str()


def enc_pinname(w, t):
    if t in PIN_IDX:
        w.u(PIN_IDX[t] + 1)
    else:
        w.u(0); w.str(t)


def dec_pinname(r, *, fallback=False):
    k = r.u()
    if fallback and k > len(PINNAMES):
        return "?"
    return PINNAMES[k - 1] if k else r.str()
