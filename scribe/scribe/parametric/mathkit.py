"""ADR 0017 section G: math notation. Tree model, byte encoding (prefix token tree), LaTeX subset import/export, TeX-like integer box layout with the Hershey
math font, SVG rendering, linear-text fallback and spoken text. All layout arithmetic is integer, in sfu = 1/16 font unit (FU); cap height = 21 FU."""
import math, hashlib, re, json
from fractions import Fraction as Fr
from HersheyFonts import HersheyFonts

FU = 16
_F = {}
def _font(name):
    if name not in _F:
        h = HersheyFonts(); h.load_default_font(name); _F[name] = h.all_glyphs
    return _F[name]
def hg(font, ch):
    """Hershey glyph -> (strokes, advance) in sfu, baseline-up, x from the left side bearing"""
    g = _font(font)[ch]; ls = g._HersheyGlyph__left_side; rs = g._HersheyGlyph__right_side
    return [[((x - ls) * FU, (9 - y) * FU) for x, y in st] for st in g.strokes], (rs - ls) * FU
def ell(cx, cy, rx, ry, n=16, a0=0.0, a1=360.0):
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n); out.append((round(cx * FU + rx * FU * math.cos(a)), round(cy * FU + ry * FU * math.sin(a))))
    return out
def L(*pts): return [(round(x * FU), round(y * FU)) for x, y in pts]
def xf(strokes, f): return [[f(p) for p in s] for s in strokes]
def rot180(strokes, cx, cy): return xf(strokes, lambda p: (round(2 * cx * FU - p[0]), round(2 * cy * FU - p[1])))
def shift_s(strokes, dx, dy): return xf(strokes, lambda p: (p[0] + round(dx * FU), p[1] + round(dy * FU)))

AXIS = 9 * FU; XH = 14 * FU; CAP = 21 * FU
G_ = lambda c: ("font", "greek", c); M_ = lambda c: ("font", "mathlow", c); B_ = lambda k: ("build", k)
# (codepoint, LaTeX name, class, spoken name, glyph source) -- the order is the SYM1 token index 0x80+i (library row math-glyphs-v1)
SYMS = [
 (0x3B1, "alpha", "ord", "alpha", G_("a")), (0x3B2, "beta", "ord", "beta", G_("b")), (0x3B3, "gamma", "ord", "gamma", G_("g")), (0x3B4, "delta", "ord", "delta", G_("d")),
 (0x3B5, "epsilon", "ord", "epsilon", G_("e")), (0x3B6, "zeta", "ord", "zeta", G_("z")), (0x3B7, "eta", "ord", "eta", G_("h")), (0x3B8, "theta", "ord", "theta", B_("theta")),
 (0x3B9, "iota", "ord", "iota", G_("i")), (0x3BA, "kappa", "ord", "kappa", G_("k")), (0x3BB, "lambda", "ord", "lambda", G_("l")), (0x3BC, "mu", "ord", "mu", G_("m")),
 (0x3BD, "nu", "ord", "nu", G_("n")), (0x3BE, "xi", "ord", "xi", G_("x")), (0x3BF, "omicron", "ord", "omicron", G_("o")), (0x3C0, "pi", "ord", "pi", G_("p")),
 (0x3C1, "rho", "ord", "rho", G_("r")), (0x3C3, "sigma", "ord", "sigma", G_("s")), (0x3C4, "tau", "ord", "tau", G_("t")), (0x3C5, "upsilon", "ord", "upsilon", G_("u")),
 (0x3C6, "phi", "ord", "phi", G_("f")), (0x3C7, "chi", "ord", "chi", G_("c")), (0x3C8, "psi", "ord", "psi", G_("y")), (0x3C9, "omega", "ord", "omega", G_("w")),
 (0x3D1, "vartheta", "ord", "theta", G_("q")),
 (0x393, "Gamma", "ord", "capital gamma", G_("G")), (0x394, "Delta", "ord", "capital delta", G_("D")), (0x398, "Theta", "ord", "capital theta", G_("Q")), (0x39B, "Lambda", "ord", "capital lambda", G_("L")),
 (0x39E, "Xi", "ord", "capital xi", G_("X")), (0x3A0, "Pi", "ord", "capital pi", G_("P")), (0x3A3, "Sigma", "ord", "capital sigma", G_("S")), (0x3A5, "Upsilon", "ord", "capital upsilon", G_("U")),
 (0x3A6, "Phi", "ord", "capital phi", G_("F")), (0x3A8, "Psi", "ord", "capital psi", G_("Y")), (0x3A9, "Omega", "ord", "capital omega", G_("W")),
 (0xB1, "pm", "bin", "plus or minus", M_("!")), (0x2213, "mp", "bin", "minus or plus", M_('"')), (0xD7, "times", "bin", "times", M_("#")), (0xF7, "div", "bin", "divided by", M_("x")),
 (0x22C5, "cdot", "bin", "dot", M_("$")), (0x2217, "ast", "bin", "star", M_("*")), (0x2218, "circ", "bin", "composed with", B_("circ")), (0x2295, "oplus", "bin", "circled plus", B_("oplus")),
 (0x2297, "otimes", "bin", "circled times", B_("otimes")), (0x2227, "wedge", "bin", "and", B_("wedge")), (0x2228, "vee", "bin", "or", B_("vee")), (0x2229, "cap", "bin", "intersect", M_("g")),
 (0x222A, "cup", "bin", "union", M_("e")), (0xAC, "neg", "ord", "not", B_("neg")),
 (0x2264, "leq", "rel", "less than or equal to", M_("&")), (0x2265, "geq", "rel", "greater than or equal to", M_("'")), (0x2260, "neq", "rel", "not equal to", M_("?")),
 (0x2248, "approx", "rel", "approximately equal to", B_("approx")), (0x2261, "equiv", "rel", "identical to", M_("@")), (0x223C, "sim", "rel", "similar to", G_("~")),
 (0x221D, "propto", "rel", "proportional to", M_("^")), (0x226A, "ll", "rel", "much less than", B_("ll")), (0x226B, "gg", "rel", "much greater than", B_("gg")),
 (0x2208, "in", "rel", "in", M_("h")), (0x2209, "notin", "rel", "not in", B_("notin")), (0x2282, "subset", "rel", "subset of", M_("d")), (0x2283, "supset", "rel", "superset of", M_("f")),
 (0x2286, "subseteq", "rel", "subset of or equal to", B_("subseteq")), (0x2287, "supseteq", "rel", "superset of or equal to", B_("supseteq")),
 (0x2225, "parallel", "rel", "parallel to", M_("y")), (0x22A5, "perp", "rel", "perpendicular to", M_("z")), (0x2220, "angle", "ord", "angle", M_("|")), (0x2234, "therefore", "rel", "therefore", M_("~")),
 (0x2192, "to", "rel", "tends to", M_("i")), (0x2190, "leftarrow", "rel", "left arrow", M_("k")), (0x2194, "leftrightarrow", "rel", "left right arrow", B_("lrarrow")),
 (0x21D2, "Rightarrow", "rel", "implies", B_("Rightarrow")), (0x21D0, "Leftarrow", "rel", "is implied by", B_("Leftarrow")), (0x21D4, "Leftrightarrow", "rel", "if and only if", B_("Leftrightarrow")),
 (0x21A6, "mapsto", "rel", "maps to", B_("mapsto")), (0x2191, "uparrow", "rel", "up arrow", M_("j")), (0x2193, "downarrow", "rel", "down arrow", M_("l")),
 (0x221E, "infty", "ord", "infinity", M_("_")), (0x2202, "partial", "ord", "partial", M_("m")), (0x2207, "nabla", "ord", "nabla", M_("n")), (0x2200, "forall", "ord", "for all", B_("forall")),
 (0x2203, "exists", "ord", "there exists", M_("v")), (0x2205, "emptyset", "ord", "empty set", B_("emptyset")), (0x2032, "prime", "ord", "prime", B_("prime")), (0x2033, "dprime", "ord", "double prime", B_("dprime")),
 (0x210F, "hbar", "ord", "h bar", B_("hbar")), (0x2113, "ell", "ord", "script l", B_("ell")), (0x2135, "aleph", "ord", "aleph", M_("w")), (0x211C, "Rfrak", "ord", "real part", B_("Re")),
 (0x2111, "Ifrak", "ord", "imaginary part", B_("Im")), (0xB0, "degree", "ord", "degrees", M_("`")), (0x2026, "ldots", "ord", "dot dot dot", B_("ldots")), (0x22EF, "cdots", "ord", "dot dot dot", B_("cdots")),
 (0x22EE, "vdots", "ord", "vertical dots", B_("vdots")), (0x22F1, "ddots", "ord", "diagonal dots", B_("ddots")), (0x2223, "mid", "rel", "divides", B_("mid")),
 (0x2211, "sum", "op", "sum", M_(";")), (0x220F, "prod", "op", "product", M_(":")), (0x222B, "int", "op", "integral", M_("p")), (0x222E, "oint", "op", "contour integral", B_("oint")),
 (0x222C, "iint", "op", "double integral", B_("iint")), (0x222D, "iiint", "op", "triple integral", B_("iiint")), (0x22C3, "bigcup", "op", "union", B_("bigcup")), (0x22C2, "bigcap", "op", "intersection", B_("bigcap")),
]
assert len(SYMS) <= 128, len(SYMS)
SYM_BY_CP = {s[0]: (i, s) for i, s in enumerate(SYMS)}
LATEX_NAMES = {s[1]: s[0] for s in SYMS}
LATEX_NAMES.update({"le": 0x2264, "ge": 0x2265, "ne": 0x2260, "rightarrow": 0x2192, "gets": 0x2190, "dots": 0x2026, "varphi": 0x3C6, "varepsilon": 0x3B5, "lnot": 0xAC, "land": 0x2227, "lor": 0x2228, "infinity": 0x221E})
CP_NAME = {}
for s_ in SYMS: CP_NAME.setdefault(s_[0], s_[1])

def _build(key):
    c = lambda cx, cy, r, n=16: ell(cx, cy, r, r, n)
    if key == "theta": return [ell(6, 10, 5, 8), L((1, 10), (11, 10))], 14 * FU
    if key == "circ": return [c(5, 9, 2.6, 12)], 10 * FU
    if key == "oplus": return [c(8, 9, 6.5), L((8, 2.5), (8, 15.5)), L((1.5, 9), (14.5, 9))], 16 * FU
    if key == "otimes": return [c(8, 9, 6.5), L((3.4, 4.4), (12.6, 13.6)), L((3.4, 13.6), (12.6, 4.4))], 16 * FU
    if key == "wedge": return [L((1, 3), (6, 15), (11, 3))], 12 * FU
    if key == "vee": return [L((1, 15), (6, 3), (11, 15))], 12 * FU
    if key == "neg": return [L((1, 11), (9, 11), (9, 6))], 11 * FU
    if key == "approx": s, a = hg("greek", "~"); return [shift_s(s, 0, 3.5)[0], shift_s(s, 0, -2.5)[0]], a
    if key in ("ll", "gg"): s, a = hg("mathlow", "<" if key == "ll" else ">"); return [shift_s(s, -4, 0)[0], shift_s(s, 4, 0)[0]], a + 8 * FU
    if key == "notin": s, a = hg("mathlow", "h"); return s + [L((8, 1), (14, 17))], a
    if key in ("subseteq", "supseteq"): s, a = hg("mathlow", "d" if key == "subseteq" else "f"); return s + [L((0, 2.5), (a / FU - 2, 2.5))], a
    if key == "lrarrow": return [L((1, 9), (23, 9)), L((6, 4), (1, 9), (6, 14)), L((18, 4), (23, 9), (18, 14))], 24 * FU
    if key == "Rightarrow": return [L((1, 7), (21, 7)), L((1, 11), (21, 11)), L((15, 3), (21, 9), (15, 15))], 23 * FU
    if key == "Leftarrow": return [L((3, 7), (23, 7)), L((3, 11), (23, 11)), L((9, 3), (3, 9), (9, 15))], 25 * FU
    if key == "Leftrightarrow": return [L((4, 7), (22, 7)), L((4, 11), (22, 11)), L((9, 3), (3, 9), (9, 15)), L((17, 3), (23, 9), (17, 15))], 26 * FU
    if key == "mapsto": return [L((1, 3), (1, 15)), L((1, 9), (21, 9)), L((15, 4), (21, 9), (15, 14))], 23 * FU
    if key == "forall": s, a = hg("greek", "A"); return rot180(s, a / FU / 2, 10.5), a
    if key == "emptyset": return [ell(7, 9, 6, 8), L((1, 15), (13, 3))], 14 * FU
    if key == "prime": return [L((3, 21), (1, 14))], 5 * FU
    if key == "dprime": return [L((3, 21), (1, 14)), L((7, 21), (5, 14))], 9 * FU
    if key == "hbar": s, a = hg("timesi", "h"); return s + [L((1, 16), (8, 18))], a
    if key == "ell": return hg("scripts", "l")
    if key == "Re": return hg("gothiceng", "R")
    if key == "Im": return hg("gothiceng", "I")
    if key == "ldots": return [ell(x, 1, .5, .5, 6) for x in (2, 8, 14)], 16 * FU
    if key == "cdots": return [ell(x, 9, .5, .5, 6) for x in (2, 8, 14)], 16 * FU
    if key == "vdots": return [ell(3, y, .5, .5, 6) for y in (1, 8, 15)], 6 * FU
    if key == "ddots": return [ell(2, 15, .5, .5, 6), ell(8, 9, .5, .5, 6), ell(14, 3, .5, .5, 6)], 16 * FU
    if key == "mid": return [L((2, -3), (2, 18))], 5 * FU
    if key == "oint": s, a = hg("mathlow", "p"); return s + [ell(a / FU / 2, 9, 5, 5, 16)], a
    if key in ("iint", "iiint"):
        s, a = hg("mathlow", "p"); n = 2 if key == "iint" else 3; out = []
        for i in range(n): out.extend(shift_s(s, 8 * i, 0))
        return out, a + 8 * FU * (n - 1)
    if key in ("bigcup", "bigcap"):
        s, a = hg("mathlow", "e" if key == "bigcup" else "g"); return xf(s, lambda p: (p[0] * 3 // 2, p[1] * 3 // 2 - 4 * FU)), a * 3 // 2
    raise KeyError(key)
_GC = {}
def q4(v): return ((v + 2) // 4) * 4                       # library glyph coordinates are whole quarter-FU (4 sfu)
def sym_glyph(cp):
    """library 12 glyph for a code point: ([strokes], advance) in sfu; constructed glyphs are snapped to quarter-FU so they pack in 2 B per point"""
    if cp not in _GC:
        src = SYM_BY_CP[cp][1][4]
        if src[0] == "font": _GC[cp] = hg(src[1], src[2])
        else:
            st, a = _build(src[1]); _GC[cp] = ([[(q4(x), q4(y)) for x, y in s] for s in st], a)
    return _GC[cp]
ASCII_MATH = "+-*=<>"                                       # six ASCII operators drawn from the math font rather than Times: library 12 carries them too
def pack_glyph(cp):
    """wire form of one library glyph: adv(FU) u8, nstrokes u8, per stroke npts u8 + (x u8, y s8) in quarter-FU"""
    st, a = hg("mathlow", chr(cp)) if cp < 0x80 else sym_glyph(cp); out = bytearray([a // FU, len(st)])
    for s in st:
        out.append(len(s))
        for x, y in s: out += bytes([x // 4 & 255, (y // 4) & 255])
    return bytes(out)

# ------------------------------------------------------------------ tree: tuples
EMPTY = ("empty",)
FUNCS = ["sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh", "tanh", "ln", "log", "exp", "lim", "limsup", "liminf", "max", "min", "sup", "inf", "det", "dim", "ker", "deg", "gcd", "arg", "mod", "Pr", "Re", "Im"]
FUNC_IDX = {n: i for i, n in enumerate(FUNCS)}
LIMFUNCS = {"lim", "limsup", "liminf", "max", "min", "sup", "inf", "Pr", "det"}
DELIMS = {0: ".", 1: "(", 2: ")", 3: "[", 4: "]", 5: "{", 6: "}", 7: "|", 8: "‖", 9: "⌊", 10: "⌋", 11: "⌈", 12: "⌉", 13: "⟨", 14: "⟩"}
MATRIX_KINDS = {0: "matrix", 1: "pmatrix", 2: "bmatrix", 3: "Bmatrix", 4: "vmatrix", 5: "Vmatrix"}
MATRIX_DELIM = {0: (0, 0), 1: (1, 2), 2: (3, 4), 3: (5, 6), 4: (7, 7), 5: (8, 8)}
ACCENTS = {1: "hat", 2: "bar", 3: "dot", 4: "ddot", 5: "vec", 6: "tilde", 7: "check", 8: "acute", 9: "grave", 10: "breve", 11: "widehat", 12: "widetilde", 13: "overline", 14: "underline", 15: "overrightarrow", 16: "overbrace", 17: "underbrace"}
STYLES = {1: "mathbf", 2: "mathrm", 3: "mathcal", 4: "mathfrak", 5: "mathbb", 8: "displaystyle", 9: "textstyle", 10: "scriptstyle", 11: "scriptscriptstyle"}
SPACES = {0: ",", 1: ":", 2: ";", 3: "quad", 4: "qquad", 5: "!"}
ACC_BY = {v: k for k, v in ACCENTS.items()}; STY_BY = {v: k for k, v in STYLES.items()}
BIGOPS = {0x2211, 0x220F, 0x222B, 0x222E, 0x222C, 0x222D, 0x22C3, 0x22C2}

def mk_row(items):
    out = []
    for x in items:
        if x[0] == "row": out += x[1]
        elif x != EMPTY: out.append(x)
    return out[0] if len(out) == 1 else (("row", out) if out else EMPTY)

# ------------------------------------------------------------------ byte encoding (G.3): one token = one byte for the common case
T_ROW, T_FRAC, T_SQRT, T_ROOT, T_SUP, T_SUB, T_SUBSUP, T_BIGOP, T_FUNC, T_ACCENT, T_DELIM, T_MATRIX, T_CASES, T_ALIGN, T_TEXT, T_STYLE, T_SPACE, T_OVER, T_UNDER, T_BINOM, T_QTY, T_UNIT, T_EQREF = range(1, 24)
T_ROWN = {2: 0x18, 3: 0x19, 4: 0x1A, 5: 0x1B, 6: 0x1C}; T_ROWN_R = {v: k for k, v in T_ROWN.items()}
T_EMPTY = 0x00; T_ESC = 0x7F
def uv(v):
    out = bytearray()
    while True:
        b = v & 0x7F; v >>= 7
        if v: out.append(b | 0x80)
        else: out.append(b); break
    return bytes(out)
def zz(v): return (v << 1) if v >= 0 else ((-v) << 1) - 1
def sv(v): return uv(zz(v))
def enc(n):
    k = n[0]
    if k == "empty": return bytes([T_EMPTY])
    if k == "c":
        cp = n[1]
        if 0x21 <= cp <= 0x7E: return bytes([cp])
        if cp in SYM_BY_CP: return bytes([0x80 + SYM_BY_CP[cp][0]])
        return bytes([T_ESC]) + uv(cp)
    if k == "row":
        m = len(n[1]); return (bytes([T_ROWN[m]]) if m in T_ROWN else bytes([T_ROW]) + uv(m)) + b"".join(enc(x) for x in n[1])
    if k in ("frac", "root", "sup", "sub", "over", "under", "binom"):
        return bytes([{"frac": T_FRAC, "root": T_ROOT, "sup": T_SUP, "sub": T_SUB, "over": T_OVER, "under": T_UNDER, "binom": T_BINOM}[k]]) + enc(n[1]) + enc(n[2])
    if k == "sqrt": return bytes([T_SQRT]) + enc(n[1])
    if k == "subsup": return bytes([T_SUBSUP]) + enc(n[1]) + enc(n[2]) + enc(n[3])
    if k == "bigop": return bytes([T_BIGOP]) + enc(("c", n[1])) + enc(n[2]) + enc(n[3])
    if k == "func": return bytes([T_FUNC, n[1]]) + enc(n[2])
    if k == "accent": return bytes([T_ACCENT, n[1]]) + enc(n[2])
    if k == "delim": return bytes([T_DELIM, (n[1] << 4) | n[2]]) + enc(n[3])
    if k == "matrix": return bytes([T_MATRIX, n[1]]) + uv(n[2]) + uv(n[3]) + b"".join(enc(x) for x in n[4])
    if k == "cases": return bytes([T_CASES]) + uv(len(n[1])) + b"".join(enc(a) + enc(b) for a, b in n[1])
    if k == "align": return bytes([T_ALIGN]) + uv(len(n[1])) + b"".join(bytes([f]) + uv(len(c)) + b"".join(enc(x) for x in c) for f, c in n[1])
    if k == "text": b = n[1].encode(); return bytes([T_TEXT]) + uv(len(b)) + b
    if k == "style": return bytes([T_STYLE, n[1]]) + enc(n[2])
    if k == "space": return bytes([T_SPACE, n[1]])
    if k == "qty": return bytes([T_QTY]) + sv(n[1]) + sv(n[2]) + uv(n[3])
    if k == "unit": return bytes([T_UNIT]) + uv(n[1])
    if k == "eqref": return bytes([T_EQREF]) + uv(n[1])
    raise ValueError(k)
def encode(root): return b"".join(enc(x) for x in (root[1] if root[0] == "row" else [root]))
def _uv(b, p):
    v = 0; s = 0
    while True:
        if s > 63: raise ValueError("integer too wide")
        x = b[p]; p += 1; v |= (x & 0x7F) << s; s += 7
        if not x & 0x80: return v, p
def _sv(b, p): v, p = _uv(b, p); return -((v + 1) >> 1) if v & 1 else v >> 1, p
def dec(b, p, depth=0, budget=None, styles=0):
    if budget is None:
        budget = [2000]
    if depth >= 24 or budget[0] <= 0:
        raise ValueError("math tree exceeds limits")
    budget[0] -= 1
    t = b[p]; p += 1
    if t == T_EMPTY: return EMPTY, p
    if 0x21 <= t <= 0x7E: return ("c", t), p
    if t >= 0x80: return ("c", SYMS[t - 0x80][0]), p
    if t == T_ESC: cp, p = _uv(b, p); return ("c", cp), p
    def kids(n):
        nonlocal p; out = []
        if n > budget[0]: raise ValueError("too many child nodes")
        for _ in range(n): x, p = dec(b, p, depth+1, budget, styles); out.append(x)
        return out
    if t == T_ROW: m, p = _uv(b, p); return ("row", kids(m)), p
    if t in T_ROWN_R: return ("row", kids(T_ROWN_R[t])), p
    two = {T_FRAC: "frac", T_ROOT: "root", T_SUP: "sup", T_SUB: "sub", T_OVER: "over", T_UNDER: "under", T_BINOM: "binom"}
    if t in two: a, c = kids(2); return (two[t], a, c), p
    if t == T_SQRT: return ("sqrt", kids(1)[0]), p
    if t == T_SUBSUP: a, c, d = kids(3); return ("subsup", a, c, d), p
    if t == T_BIGOP: s_, lo, hi = kids(3); return ("bigop", s_[1], lo, hi), p
    if t == T_FUNC: i = b[p]; p += 1; return ("func", i, kids(1)[0]), p
    if t == T_ACCENT: k = b[p]; p += 1; return ("accent", k, kids(1)[0]), p
    if t == T_DELIM: lr = b[p]; p += 1; return ("delim", lr >> 4, lr & 15, kids(1)[0]), p
    if t == T_MATRIX:
        k = b[p]; p += 1; r, p = _uv(b, p); c, p = _uv(b, p)
        if not (1 <= r <= 16 and 1 <= c <= 16): raise ValueError("matrix dimensions")
        return ("matrix", k, r, c, kids(r * c)), p
    if t == T_CASES:
        m, p = _uv(b, p)
        if not 1 <= m <= 32: raise ValueError("case count")
        return ("cases", [tuple(kids(2)) for _ in range(m)]), p
    if t == T_ALIGN:
        m, p = _uv(b, p); rows = []
        if not 1 <= m <= 32: raise ValueError("align rows")
        for _ in range(m):
            f = b[p]; p += 1; nc, p = _uv(b, p)
            if not 1 <= nc <= 8: raise ValueError("align columns")
            rows.append((f, kids(nc)))
        return ("align", rows), p
    if t == T_TEXT:
        m, p = _uv(b, p)
        if p + m > len(b): raise ValueError("truncated math text")
        return ("text", b[p:p + m].decode()), p + m
    if t == T_STYLE:
        styles += 1
        if styles > 8: raise ValueError("nested math styles")
        k = b[p]; p += 1; return ("style", k, kids(1)[0]), p
    if t == T_SPACE: k = b[p]; p += 1; return ("space", k), p
    if t == T_QTY:
        m, p = _sv(b, p); e, p = _sv(b, p); u, p = _uv(b, p)
        if abs(e)>32: raise ValueError("quantity exponent")
        return ("qty", m, e, u), p
    if t == T_UNIT: u, p = _uv(b, p); return ("unit", u), p
    if t == T_EQREF: u, p = _uv(b, p); return ("eqref", u), p
    raise ValueError("bad tag %02x at %d" % (t, p - 1))
def decode(b):
    if len(b) > 4096: raise ValueError("math payload exceeds 4096 bytes")
    p = 0; out = []; budget = [2000]
    while p < len(b): x, p = dec(b, p, budget=budget); out.append(x)
    return mk_row(out)

# ------------------------------------------------------------------ LaTeX subset import / export (G.9)
TOKRE = re.compile(r"\\[A-Za-z]+\*?|\\.|[{}^_&']|\S")
ENVS = {"matrix": 0, "pmatrix": 1, "bmatrix": 2, "Bmatrix": 3, "vmatrix": 4, "Vmatrix": 5}
LDELIM = {"(": 1, "[": 3, "\\{": 5, "\\lbrace": 5, "|": 7, "\\vert": 7, "\\|": 8, "\\Vert": 8, "\\lfloor": 9, "\\lceil": 11, "\\langle": 13, ".": 0}
RDELIM = {")": 2, "]": 4, "\\}": 6, "\\rbrace": 6, "|": 7, "\\vert": 7, "\\|": 8, "\\Vert": 8, "\\rfloor": 10, "\\rceil": 12, "\\rangle": 14, ".": 0}
LNAME = {1: "(", 3: "[", 5: "\\{", 7: "|", 8: "\\|", 9: "\\lfloor", 11: "\\lceil", 13: "\\langle", 0: "."}
RNAME = {2: ")", 4: "]", 6: "\\}", 7: "|", 8: "\\|", 10: "\\rfloor", 12: "\\rceil", 14: "\\rangle", 0: "."}
NUMBERED_ENVS = {"align", "equation", "gather", "eqnarray"}
class LatexError(ValueError): pass
class Parser:
    def __init__(self, s):
        self.s = s; self.t = [(m.group(), m.start(), m.end()) for m in TOKRE.finditer(s)]; self.i = 0; self.tag = None; self.numbered = False
    def peek(self): return self.t[self.i][0] if self.i < len(self.t) else None
    def nxt(self): x = self.peek(); self.i += 1; return x
    def group(self):
        if self.peek() == "{": self.nxt(); r = self.row(until="}"); self.nxt(); return r
        t = self.nxt()
        return EMPTY if t is None else self.atom_from(t)
    def raw_group(self):
        """the raw source text of a {...} group (for \\text, \\tag, \\qty, \\begin{name})"""
        if self.nxt() != "{": raise LatexError("expected {")
        start = self.t[self.i - 1][2]; depth = 1
        while depth:
            t = self.nxt()
            if t is None: raise LatexError("unbalanced {")
            depth += (t == "{") - (t == "}")
        return self.s[start:self.t[self.i - 1][1]]
    def row(self, until=None, stops=()):
        items = []
        while True:
            t = self.peek()
            if t is None or t == until or t in stops or t in ("\\right", "\\end", "&", "\\\\"): break
            self.nxt()
            if t in ("\\displaystyle", "\\textstyle", "\\scriptstyle", "\\scriptscriptstyle"):
                items.append(("style", STY_BY[t[1:]], self.row(until=until, stops=stops))); break
            items.append(self.scripts(self.atom_from(t)))
        return mk_row(items)
    def scripts(self, base):
        lo = hi = None
        while self.peek() in ("^", "_", "'"):
            t = self.nxt()
            if t == "'": hi = ("c", 0x2032) if hi is None else ("c", 0x2033); continue
            g = self.group()
            if t == "^": hi = g
            else: lo = g
        if lo is None and hi is None: return base
        if base[0] == "bigop": return ("bigop", base[1], lo or EMPTY, hi or EMPTY)
        if base[0] == "func" and FUNCS[base[1]] in LIMFUNCS and base[2] == EMPTY and hi is None: return ("func", base[1], lo)
        if lo is not None and hi is not None: return ("subsup", base, lo, hi)
        return ("sup", base, hi) if hi is not None else ("sub", base, lo)
    def atom_from(self, t):
        if t == "{": r = self.row(until="}"); self.nxt(); return r
        if t[0] != "\\": return ("c", ord(t))
        name = t[1:]
        if name in ("frac", "dfrac", "tfrac"): a = self.group(); return ("frac", a, self.group())
        if name == "binom": a = self.group(); return ("binom", a, self.group())
        if name == "sqrt":
            if self.peek() == "[": self.nxt(); idx = self.row(until="]"); self.nxt(); return ("root", idx, self.group())
            return ("sqrt", self.group())
        if name in ("overset", "stackrel"): a = self.group(); return ("over", a, self.group())
        if name == "underset": a = self.group(); return ("under", a, self.group())
        if name in ACC_BY: return ("accent", ACC_BY[name], self.group())
        if name in STY_BY and name not in ("displaystyle", "textstyle", "scriptstyle", "scriptscriptstyle"): return ("style", STY_BY[name], self.group())
        if name == "boldsymbol": return ("style", 1, self.group())
        if name in ("text", "textrm", "mbox"): return ("text", self.raw_group())
        if name == "tag": self.tag = self.raw_group(); return EMPTY
        if name in ("qty", "qty*"): v = self.raw_group(); return qty_from(v, self.raw_group(), lock=name.endswith("*"))
        if name == "unit": return ("unit", unit_from(self.raw_group()))
        if name == "eqref": return ("eqref", int(self.raw_group()))
        if name == "left":
            l = self.nxt(); body = self.row()
            if self.nxt() != "\\right": raise LatexError("missing \\right")
            r = self.nxt()
            if l not in LDELIM or r not in RDELIM: raise LatexError("unsupported delimiter %r %r" % (l, r))
            return ("delim", LDELIM[l], RDELIM[r], body)
        if name == "begin": return self.env()
        if name in ("quad", "qquad"): return ("space", 3 if name == "quad" else 4)
        if name in (",", ":", ";", "!"): return ("space", {",": 0, ":": 1, ";": 2, "!": 5}[name])
        if name == " ": return ("space", 2)
        if name in FUNC_IDX: return ("func", FUNC_IDX[name], EMPTY)
        if name == "operatorname": return ("style", 2, self.group())
        if name in ("{", "}", "%", "#", "&", "_", "$"): return ("c", ord(name))
        if name in LATEX_NAMES:
            cp = LATEX_NAMES[name]
            return ("bigop", cp, EMPTY, EMPTY) if cp in BIGOPS else ("c", cp)
        raise LatexError("unsupported LaTeX command \\" + name)
    def env(self):
        name = self.raw_group().strip(); star = name.endswith("*"); base = name.rstrip("*")
        rows = self.table()
        if self.nxt() != "\\end": raise LatexError("missing \\end")
        self.raw_group()
        if base in ENVS:
            nc = max(len(r) for r in rows); cells = []
            for r in rows: cells += r + [EMPTY] * (nc - len(r))
            return ("matrix", ENVS[base], len(rows), nc, cells)
        if base == "cases": return ("cases", [(r[0], r[1] if len(r) > 1 else EMPTY) for r in rows])
        if base in ("aligned", "align", "equation", "eqnarray", "gather", "split"):
            num = 1 if (base in NUMBERED_ENVS and not star) else 0
            if num: self.numbered = True
            return ("align", [(num, r) for r in rows])
        raise LatexError("unsupported environment " + name)
    def table(self):
        rows = [[]]
        while True:
            rows[-1].append(self.row(stops=("&", "\\\\"))); t = self.peek()
            if t == "&": self.nxt(); continue
            if t == "\\\\": self.nxt(); rows.append([]); continue
            break
        if rows[-1] == [EMPTY] or not rows[-1]:
            if len(rows) > 1: rows.pop()
        return rows
def unit_from(sym):
    from . import units
    if sym not in units.BY_SYM: raise LatexError("unknown unit " + sym)
    u_ = units.BY_SYM[sym]; return u_["id"] if isinstance(u_, dict) else u_
def qty_from(val, unit, lock=False):
    m, _, e = val.lower().partition("e"); e = int(e or 0)
    if "." in m: a, b = m.split("."); e -= len(b); m = a + b
    return ("qty", int(m), e, (unit_from(unit) << 1) | (1 if lock else 0))
def parse_latex(s):
    p = Parser(s); r = p.row()
    if p.peek() is not None: raise LatexError("unbalanced input at %r" % p.peek())
    return r, dict(tag=p.tag, numbered=p.numbered)
def qty_str(n):
    m, e = n[1], n[2]
    if e >= 0: return str(m * 10 ** e)
    s = str(abs(m)).rjust(-e + 1, "0"); return ("-" if m < 0 else "") + s[:e] + "." + s[e:]
def latex(n):
    k = n[0]; g = lambda x: "{" + latex(x) + "}"
    def arg(x): return latex(x) if x[0] == "c" and 0x21 <= x[1] <= 0x7E and chr(x[1]).isalnum() else "{" + latex(x) + "}"
    if k == "empty": return ""
    if k == "c":
        cp = n[1]
        if cp in CP_NAME and cp >= 0x80: return "\\" + CP_NAME[cp] + " "
        if cp in (0x7B, 0x7D, 0x25, 0x23, 0x26, 0x5F, 0x24): return "\\" + chr(cp)
        if cp >= 0x80: raise LatexError("no LaTeX name for U+%04X" % cp)
        return chr(cp)
    if k == "row":
        out = ""
        for x in n[1]:
            s = latex(x)
            if out and re.search(r"\\[A-Za-z]+$", out) and s[:1].isalpha(): out += " "
            out += s
        return out
    if k == "frac": return "\\frac" + g(n[1]) + g(n[2])
    if k == "binom": return "\\binom" + g(n[1]) + g(n[2])
    if k == "sqrt": return "\\sqrt" + g(n[1])
    if k == "root": return "\\sqrt[" + latex(n[1]) + "]" + g(n[2])
    if k == "sup": return latex(n[1]) + "^" + arg(n[2])
    if k == "sub": return latex(n[1]) + "_" + arg(n[2])
    if k == "subsup": return latex(n[1]) + "_" + arg(n[2]) + "^" + arg(n[3])
    if k == "bigop": return "\\" + CP_NAME[n[1]] + ("_" + arg(n[2]) if n[2] != EMPTY else "") + ("^" + arg(n[3]) if n[3] != EMPTY else "") + " "
    if k == "func": return "\\" + FUNCS[n[1]] + ("_" + arg(n[2]) if n[2] != EMPTY else "") + " "
    if k == "accent": return "\\" + ACCENTS[n[1]] + g(n[2])
    if k == "delim": return "\\left" + LNAME[n[1]] + " " + latex(n[3]) + " \\right" + RNAME[n[2]]
    if k == "matrix":
        nm = MATRIX_KINDS[n[1]]; rows = ["&".join(latex(c) for c in n[4][r * n[3]:(r + 1) * n[3]]) for r in range(n[2])]
        return "\\begin{%s}" % nm + "\\\\".join(rows) + "\\end{%s}" % nm
    if k == "cases": return "\\begin{cases}" + "\\\\".join(latex(a) + "&" + latex(b) for a, b in n[1]) + "\\end{cases}"
    if k == "align":
        env = "align" if n[1] and n[1][0][0] else "aligned"
        return "\\begin{%s}" % env + "\\\\".join("&".join(latex(c) for c in cs) for f, cs in n[1]) + "\\end{%s}" % env
    if k == "text": return "\\text{" + n[1] + "}"
    if k == "style": return ("\\" + STYLES[n[1]] + "{" + latex(n[2]) + "}") if n[1] < 8 else "\\" + STYLES[n[1]] + " " + latex(n[2])
    if k == "space": return "\\" + SPACES[n[1]] + (" " if n[1] in (3, 4) else "")
    if k == "over": return "\\overset" + g(n[1]) + g(n[2])
    if k == "under": return "\\underset" + g(n[1]) + g(n[2])
    if k == "qty":
        from . import units; return "\\qty%s{%s}{%s}" % ("*" if n[3] & 1 else "", qty_str(n), units.BY_ID[n[3] >> 1]["sym"])
    if k == "unit":
        from . import units; return "\\unit{%s}" % units.BY_ID[n[1]]["sym"]
    if k == "eqref": return "\\eqref{%d}" % n[1]
    raise ValueError(k)

# ------------------------------------------------------------------ boxes and layout (G.5-G.8). All integers, sfu.
SCALE = [(1, 1), (1, 1), (7, 10), (1, 2)]               # D, T, S, SS
def sc(v, st): n, d = SCALE[st]; return (2 * v * n + d) // (2 * d)
def mulr(v, r): return (2 * v * r[0] + r[1]) // (2 * r[1])
class Box:
    __slots__ = ("w", "h", "d", "items", "cls", "char")
    def __init__(self, w=0, h=0, d=0, items=None, cls="ord", char=False): self.w, self.h, self.d, self.items, self.cls, self.char = w, h, d, items or [], cls, char
def moved(items, dx, dy): return [(k, tuple((x + dx, y + dy) for x, y in p), s) for k, p, s in items]
def place(parts):
    items = []; w = h = d = 0
    for b, dx, dy in parts:
        items += moved(b.items, dx, dy); w = max(w, dx + b.w); h = max(h, b.h + dy); d = max(d, b.d - dy)
    return items, w, h, d
def poly(strokes, st, k=None):
    f = (lambda v: mulr(sc(v, st), k)) if k else (lambda v: sc(v, st))
    return [("P", tuple((f(x), f(y)) for x, y in s), st) for s in strokes if s]
def glyph_box(strokes, adv, st, cls="ord", k=None, ch=False):
    f = (lambda v: mulr(sc(v, st), k)) if k else (lambda v: sc(v, st)); ys = [p[1] for s in strokes for p in s] or [0]
    return Box(f(adv), max(0, f(max(ys))), max(0, -f(min(ys))), poly(strokes, st, k), cls, ch)
FONT_OF = dict(upright="timesr", italic="timesi", bold="timesrb", cal="scripts", frak="gothiceng", bb="timesr")
def latin_box(ch, st, variant="italic", cls="ord"):
    try: s, a = hg(FONT_OF[variant], ch)
    except KeyError: s, a = hg("timesr", ch)
    if variant == "bb": s = s + shift_s(s, 1.5, 0)           # blackboard bold = the upright glyph struck twice, 1.5 FU apart
    return glyph_box(s, a, st, cls, ch=True)
def hbox(boxes, gaps=None):
    parts = []; x = 0
    for i, b in enumerate(boxes):
        if gaps and gaps[i]: x += gaps[i]
        parts.append((b, x, 0)); x += b.w
    items, w, h, d = place(parts); return Box(x, h, d, items)
def text_box(s, st, variant="upright"):
    boxes = []; gaps = []; sp = 0
    for ch in s:
        if ch == " ": sp += sc(8 * FU, st); continue
        if ord(ch) in SYM_BY_CP: sg, a = sym_glyph(ord(ch)); b = glyph_box(sg, a, st)
        else:
            try: b = latin_box(ch, st, variant)
            except KeyError: continue
        boxes.append(b); gaps.append(sp); sp = 0
    return hbox(boxes, gaps)

SPACING = {("ord", "op"): 1, ("ord", "bin"): -2, ("ord", "rel"): -3, ("ord", "inner"): -1, ("op", "ord"): 1, ("op", "op"): 1, ("op", "rel"): -3, ("op", "inner"): -1,
 ("bin", "ord"): -2, ("bin", "op"): -2, ("bin", "open"): -2, ("bin", "inner"): -2, ("rel", "ord"): -3, ("rel", "op"): -3, ("rel", "open"): -3, ("rel", "inner"): -3,
 ("close", "op"): 1, ("close", "bin"): -2, ("close", "rel"): -3, ("close", "inner"): -1, ("inner", "ord"): -1, ("inner", "op"): 1, ("inner", "bin"): -2, ("inner", "rel"): -3, ("inner", "open"): -1, ("inner", "inner"): -1, ("inner", "punct"): -1}
for c_ in ("ord", "op", "rel", "open", "close", "punct", "inner"): SPACING[("punct", c_)] = -1
SP = {1: 4 * FU, 2: 5 * FU, 3: 7 * FU}
ASCII_CLASS = {}
for c_, k_ in (("+-", "bin"), ("=<>:", "rel"), ("([", "open"), (")]", "close"), (",;", "punct")):
    for ch_ in c_: ASCII_CLASS[ord(ch_)] = k_
def ncls(n):
    k = n[0]
    if k == "c": return ASCII_CLASS.get(n[1]) or (SYM_BY_CP[n[1]][1][2] if n[1] in SYM_BY_CP else "ord")
    if k in ("frac", "delim", "matrix", "cases", "binom"): return "inner"
    if k in ("bigop", "func"): return "op"
    if k in ("sup", "sub", "subsup"): return ncls(n[1])
    if k == "accent": return ncls(n[2])
    if k == "style" and n[1] < 8: return ncls(n[2])
    return "ord"
def spacing(a, b, st):
    v = SPACING.get((a, b), 0)
    return (SP[-v] if st <= 1 else 0) if v < 0 else SP.get(v, 0)

THETA = 1 * FU; NULLD = 1 * FU
SUPDROP = 4 * FU; SUBDROP = 2 * FU; SUPMIN = 9 * FU; SUPMIN_T = 8 * FU; SUPMIN_CR = 6 * FU; SUB1 = 3 * FU; SUB2 = 5 * FU; SCRIPTSP = 1 * FU; SUBSUP_GAP = 3 * FU
STRUT_H = 17 * FU; STRUT_D = 7 * FU; ROWSEP = 3 * FU; COLSEP = 10 * FU; EQSEP = 24 * FU; ROWSEP_A = 6 * FU; MINH = 22 * FU
def ax(st): return sc(AXIS, st)                                    # the math axis at the current style size
def sup_style(st): return 2 if st <= 1 else 3
def frac_style(st): return min(st + 1, 3)

def lay(n, st, cr=False):
    k = n[0]
    if k == "empty": return Box()
    if k == "c": return lay_char(n[1], st)
    if k == "row": return lay_row_nodes(n[1], st, cr)
    if k == "text": return text_box(n[1], st)
    if k == "style": return lay(n[2], n[1] - 8, cr) if n[1] >= 8 else lay_styled(n[2], st, cr, n[1])
    if k == "space": return Box(sc({0: 4, 1: 5, 2: 7, 3: 24, 4: 48, 5: 0}[n[1]] * FU, st), 0, 0)
    if k == "frac": return lay_frac(n, st, cr)
    if k == "binom": return lay_binom(n, st, cr)
    if k in ("sqrt", "root"): return lay_root(n, st, cr)
    if k in ("sup", "sub", "subsup"): return lay_scripts(n, st, cr)
    if k == "bigop": return lay_bigop(n, st, cr)
    if k == "func": return lay_func(n, st, cr)
    if k == "accent": return lay_accent(n, st, cr)
    if k == "delim": return lay_delim(n[1], n[2], lay(n[3], st, cr), st)
    if k == "matrix": return lay_matrix(n, st, cr)
    if k == "cases": return lay_cases(n, st, cr)
    if k == "align": return lay_align(n, st, cr)[0]
    if k in ("over", "under"): return lay_stack(n, st, cr)
    if k == "qty": return text_box(qty_display(n), st)
    if k == "unit": return text_box(unit_display(n), st)
    if k == "eqref": return text_box("(%d)" % n[1], st)
    raise ValueError(k)

VIEWER = dict(system=0, loc=1)
ROLE_OF_DIM = {"LEN": "distance", "SPEED": "speed", "TEMP": "temp", "PRESS": "baro"}
def qty_display(n, viewer=None, with_info=False):
    """QTY: mantissa, exponent, unit<<1|lock. Converted for the viewer exactly like a Section D field of the unit's default role; lock bit (or WL dim) keeps the written unit."""
    from . import units
    v = viewer or VIEWER; uid = n[3] >> 1; lock = bool(n[3] & 1); val = Fr(n[1]) * (Fr(10) ** n[2])
    role = ROLE_OF_DIM.get(units.BY_ID[uid]["dim"])
    r = units.render_info(val, uid, role=role, system=v["system"], loc=v["loc"], lock=lock)
    return r if with_info else r[0]
def unit_display(n):
    from . import units; return units.BY_ID[n[1]]["sym"]
def lay_char(cp, st, variant="italic"):
    if 0x21 <= cp <= 0x7E:
        ch = chr(cp)
        if ch.isalpha(): return latin_box(ch, st, variant, "ord")
        if ch.isdigit(): return latin_box(ch, st, "upright" if variant == "italic" else variant, "ord")
        if ch in "+-*=<>": s, a = hg("mathlow", ch)
        else: s, a = hg("timesr", ch)
        return glyph_box(s, a, st, ncls(("c", cp)), ch=True)
    if cp in SYM_BY_CP: s, a = sym_glyph(cp); return glyph_box(s, a, st, SYM_BY_CP[cp][1][2], ch=True)
    return glyph_box([], 12 * FU, st, "ord", ch=True)                       # unknown code point: blank
def lay_styled(body, st, cr, kind):
    variant = {1: "bold", 2: "upright", 3: "cal", 4: "frak", 5: "bb"}[kind]
    def walk(n):
        if n[0] == "c" and 0x21 <= n[1] <= 0x7E:
            ch = chr(n[1]); return latin_box(ch, st, variant, "ord") if ch.isalnum() else lay_char(n[1], st)
        if n[0] == "row": return rowbox([(walk(x), ncls(x)) for x in n[1]], st)
        return lay(n, st, cr)
    return walk(body)
def rowbox(items, st):
    cls = [c for b, c in items]
    for i, c in enumerate(cls):                                  # TeX rule: a bin at an edge, or next to bin/op/rel/open/punct, becomes ord
        if c == "bin":
            prev = cls[i - 1] if i else None; nxt = cls[i + 1] if i + 1 < len(cls) else None
            if prev in (None, "bin", "op", "rel", "open", "punct") or nxt in (None, "rel", "close", "punct"): cls[i] = "ord"
    gaps = []; prev = None
    for c in cls: gaps.append(spacing(prev, c, st) if prev else 0); prev = c
    r = hbox([b for b, _ in items], gaps); r.cls = "ord"; return r
def lay_row_nodes(nodes, st, cr): return rowbox([(lay(x, st, cr), ncls(x)) for x in nodes], st)

def lay_frac(n, st, cr):
    s2 = frac_style(st); a = lay(n[1], s2, cr); b = lay(n[2], s2, True); c = sc((3 if st == 0 else 2) * FU, st); A = ax(st); th = sc(THETA, st)
    shn = A + th // 2 + c + a.d; shd = b.h + c + th // 2 - A; w = max(a.w, b.w) + 2 * NULLD
    items, _, h, d = place([(a, (w - a.w) // 2, shn), (b, (w - b.w) // 2, -shd)])
    items.append(("P", ((NULLD, A), (w - NULLD, A)), st))
    return Box(w, max(h, A + th), d, items, "inner")
def lay_binom(n, st, cr):
    s2 = frac_style(st); a = lay(n[1], s2, cr); b = lay(n[2], s2, True); c = sc(2 * FU, st); A = ax(st)
    shn = A + c // 2 + a.d; shd = b.h + c // 2 - A; w = max(a.w, b.w) + 2 * NULLD
    items, _, h, d = place([(a, (w - a.w) // 2, shn), (b, (w - b.w) // 2, -shd)])
    return lay_delim(1, 2, Box(w, h, d, items), st)
def lay_root(n, st, cr):
    body = lay(n[-1], st, True); gap = (2 if st == 0 else 1) * FU
    yb = -body.d; yt = body.h + gap + THETA; H = yt - yb; Wr = 5 * FU + H // 6
    pts = [(0, yb + H * 42 // 100), (Wr * 22 // 100, yb + H * 48 // 100), (Wr * 50 // 100, yb), (Wr, yt), (Wr + body.w + 2 * FU, yt)]
    xoff = 0; idx = None
    if n[0] == "root":
        idx = lay(n[1], 3); xoff = max(0, idx.w - Wr // 2 + FU); idy = yb + H * 55 // 100
    items = [("P", tuple((x + xoff, y) for x, y in pts), st)] + moved(body.items, xoff + Wr + FU, 0)
    h = yt
    if idx: items += moved(idx.items, xoff + Wr // 2 - idx.w, idy); h = max(h, idy + idx.h)
    return Box(xoff + Wr + body.w + 2 * FU, h, body.d, items)
def lay_scripts(n, st, cr):
    k = n[0]; base = lay(n[1], st, cr)
    sup = lay(n[-1], sup_style(st), cr) if k in ("sup", "subsup") else None
    sub = lay(n[2], sup_style(st), True) if k in ("sub", "subsup") else None
    return attach_scripts(base, sup, sub, st, cr)
def attach_scripts(base, sup, sub, st, cr, kern=0):
    ss = sup_style(st)
    u = 0 if base.char else base.h - sc(SUPDROP, ss); v = 0 if base.char else base.d + sc(SUBDROP, ss)
    smin = SUPMIN_CR if cr else (SUPMIN if st == 0 else SUPMIN_T); p = q = 0
    if sup is not None and sub is None: p = max(u, smin, sup.d + XH // 4)
    elif sub is not None and sup is None: q = max(v, SUB1, sub.h - XH * 4 // 5)
    elif sup is not None:
        p = max(u, smin, sup.d + XH // 4); q = max(v, SUB2)
        gap = (p - sup.d) - (sub.h - q)
        if gap < SUBSUP_GAP:
            q += SUBSUP_GAP - gap; psi = XH * 4 // 5 - (p - sup.d)
            if psi > 0: p += psi; q -= psi
    parts = [(base, 0, 0)]
    if sup is not None: parts.append((sup, base.w + kern, p))
    if sub is not None: parts.append((sub, base.w, -q))
    items, w, h, d = place(parts)
    return Box(w + SCRIPTSP, h, d, items, base.cls)
def center_on_axis(b, st=1):
    dy = ax(st) - (b.h - b.d) // 2; return Box(b.w, b.h + dy, max(0, b.d - dy), moved(b.items, 0, dy), b.cls)
def lay_bigop(n, st, cr):
    cp = n[1]; s, a = sym_glyph(cp); big = (14, 10) if st == 0 and cp not in (0x22C3, 0x22C2) else None
    b = center_on_axis(glyph_box(s, a, st, "op", big), st)
    lo = lay(n[2], sup_style(st), True) if n[2] != EMPTY else None; hi = lay(n[3], sup_style(st), cr) if n[3] != EMPTY else None
    if lo is None and hi is None: return b
    if st == 0 and cp in (0x2211, 0x220F, 0x22C3, 0x22C2):
        w = max(b.w, lo.w if lo else 0, hi.w if hi else 0); g = 3 * FU; parts = [(b, (w - b.w) // 2, 0)]
        if hi: parts.append((hi, (w - hi.w) // 2, b.h + g + hi.d))
        if lo: parts.append((lo, (w - lo.w) // 2, -(b.d + g + lo.h)))
        items, _, h, d = place(parts); return Box(w, h, d, items, "op")
    kern = 3 * FU if cp in (0x222B, 0x222E, 0x222C, 0x222D) else 0
    base = Box(b.w, b.h, b.d, b.items, "op", False)
    return attach_scripts(base, hi, lo, st, cr, kern)
def lay_func(n, st, cr):
    name = FUNCS[n[1]]; b = text_box(name, st); b.cls = "op"
    if n[2] == EMPTY: return b
    lo = lay(n[2], sup_style(st), True)
    if st == 0 and name in LIMFUNCS:
        w = max(b.w, lo.w); items, _, h, d = place([(b, (w - b.w) // 2, 0), (lo, (w - lo.w) // 2, -(b.d + 3 * FU + lo.h))]); return Box(w, h, d, items, "op")
    return attach_scripts(b, None, lo, st, cr)
def accent_items(kind, w, y, st):
    """accent strokes for a base box w wide whose top (or, for 14/17, bottom) is y; returns (items, extra height)"""
    s = lambda v: sc(round(v * FU), st); cx = w // 2; items = []
    def P(*pts): items.append(("P", tuple(pts), st))
    def Qd(a, b, c): items.append(("Q", (a, b, c), st))
    if kind == 1: P((cx - s(3), y), (cx, y + s(3)), (cx + s(3), y)); return items, s(3)
    if kind == 11: a = max(s(3), w // 6); P((0, y), (cx, y + a), (w, y)); return items, a
    if kind == 7: P((cx - s(3), y + s(3)), (cx, y), (cx + s(3), y + s(3))); return items, s(3)
    if kind == 2: P((cx - s(3), y + s(1)), (cx + s(3), y + s(1))); return items, s(1)
    if kind == 13: P((0, y + s(1)), (w, y + s(1))); return items, s(1)
    if kind == 14: P((0, y), (w, y)); return items, 0
    if kind in (3, 4):
        for dx in ((0,) if kind == 3 else (-s(2), s(2))): items.append(("P", tuple((cx + dx + px * s(1) // FU, y + s(1) + py * s(1) // FU) for px, py in ell(0, 0, .6, .6, 8)), st))
        return items, s(2)
    if kind == 5: P((cx - s(3), y + s(1)), (cx + s(3), y + s(1))); P((cx + s(1.2), y + s(2.5)), (cx + s(3), y + s(1)), (cx + s(1.2), y - s(.5))); return items, s(3)
    if kind == 6: Qd((cx - s(3.5), y), (cx - s(1.5), y + s(4)), (cx, y + s(1.5))); Qd((cx, y + s(1.5)), (cx + s(1.5), y - s(1)), (cx + s(3.5), y + s(3))); return items, s(3)
    if kind == 12: wh = w // 2; Qd((cx - wh, y), (cx - wh // 2, y + s(4)), (cx, y + s(1.5))); Qd((cx, y + s(1.5)), (cx + wh // 2, y - s(1)), (cx + wh, y + s(3))); return items, s(3)
    if kind == 8: P((cx - s(1), y), (cx + s(1.5), y + s(3))); return items, s(3)
    if kind == 9: P((cx + s(1), y), (cx - s(1.5), y + s(3))); return items, s(3)
    if kind == 10: Qd((cx - s(3), y + s(2.5)), (cx, y - s(1.5)), (cx + s(3), y + s(2.5))); return items, s(2.5)
    if kind == 15: P((0, y + s(1.5)), (w, y + s(1.5))); P((w - s(2.5), y + s(3.5)), (w, y + s(1.5)), (w - s(2.5), y - s(.5))); return items, s(3.5)
    if kind in (16, 17):
        sg = 1 if kind == 16 else -1; c = s(3); P((0, y), (c // 2, y + sg * c), (cx - c, y + sg * c), (cx, y + sg * (c + s(2))), (cx + c, y + sg * c), (w - c // 2, y + sg * c), (w, y)); return items, c + s(2)
    raise ValueError(kind)
def lay_accent(n, st, cr):
    b = lay(n[2], st, cr); kind = n[1]; gap = 2 * FU
    if kind in (14, 17):
        items, hh = accent_items(kind, b.w, -b.d - (gap if kind == 17 else FU), st); return Box(b.w, b.h, b.d + (gap if kind == 17 else FU) + hh, b.items + items, b.cls)
    items, hh = accent_items(kind, b.w, b.h + gap, st); return Box(b.w, b.h + gap + hh, b.d, b.items + items, b.cls, b.char)
def lay_stack(n, st, cr):
    a = lay(n[1], sup_style(st), cr); b = lay(n[2], st, cr); w = max(a.w, b.w); g = 2 * FU
    parts = [(b, (w - b.w) // 2, 0), (a, (w - a.w) // 2, b.h + g + a.d)] if n[0] == "over" else [(b, (w - b.w) // 2, 0), (a, (w - a.w) // 2, -(b.d + g + a.h))]
    items, _, h, d = place(parts); return Box(w, h, d, items, b.cls)
def delim_items(code, H, ycen, st):
    """stretchy delimiter strokes, left edge at x=0, height H centred on ycen; returns (items, width). Parametric, no glyph data."""
    s = lambda v: sc(v, st); items = []; yt = ycen + H // 2; yb = ycen - H // 2; ym = ycen
    def P(*pts): items.append(("P", tuple(pts), st))
    def Qd(a, b, c): items.append(("Q", (a, b, c), st))
    if code in (1, 2):
        dp = s(3 * FU) + H // 24; w = dp + s(2 * FU)
        if code == 1: Qd((w - s(FU), yt), (-dp + s(FU), ym), (w - s(FU), yb))
        else: Qd((s(FU), yt), (w + dp - s(FU), ym), (s(FU), yb))
        return items, w
    if code in (3, 4, 9, 10, 11, 12):
        w = s(5 * FU); l = code in (3, 9, 11); xs = s(FU) if l else w - s(FU); xe = w - s(FU) if l else s(FU)
        if code in (3, 4): P((xe, yt), (xs, yt), (xs, yb), (xe, yb))
        elif code in (9, 10): P((xs, yt), (xs, yb), (xe, yb))
        else: P((xe, yt), (xs, yt), (xs, yb))
        return items, w
    if code in (5, 6):
        w = s(6 * FU); f = (lambda v: v) if code == 5 else (lambda v: w - v); xm = w // 2 + s(FU) // 2; k2 = s(2 * FU)
        P((f(w - s(FU)), yt), (f(xm), yt - k2), (f(xm), ym + k2), (f(s(FU)), ym), (f(xm), ym - k2), (f(xm), yb + k2), (f(w - s(FU)), yb)); return items, w
    if code == 7: P((s(2 * FU), yt), (s(2 * FU), yb)); return items, s(4 * FU)
    if code == 8: P((s(2 * FU), yt), (s(2 * FU), yb)); P((s(5 * FU), yt), (s(5 * FU), yb)); return items, s(7 * FU)
    if code in (13, 14):
        w = s(6 * FU)
        if code == 13: P((w - s(FU), yt), (s(FU), ym), (w - s(FU), yb))
        else: P((s(FU), yt), (w - s(FU), ym), (s(FU), yb))
        return items, w
    return items, s(FU) if False else 0                                       # code 0: null delimiter
def delim_height(body, st):
    A = ax(st); delta = max(body.h - A, body.d + A); return max(sc(MINH, st), 2 * delta * 901 // 1000, 2 * delta - 5 * FU)
def lay_delim(l, r, body, st, ycen=None):
    ycen = ax(st) if ycen is None else ycen
    H = delim_height(body, st) if ycen == ax(st) else max(sc(MINH, st), body.h + body.d + 2 * FU)
    li, lw = delim_items(l, H, ycen, st); ri, rw = delim_items(r, H, ycen, st)
    pad = sc(24, st)                                                        # 1.5 FU between a delimiter and its body
    items = li + moved(body.items, lw + pad, 0) + moved(ri, lw + pad + body.w + pad, 0)
    return Box(lw + body.w + rw + 2 * pad, max(body.h, ycen + H // 2), max(body.d, H // 2 - ycen), items, "inner")
def table_box(cells, rows, cols, st, cr, align="c", colsep=COLSEP):
    boxes = [[lay(cells[r * cols + c], st, cr) for c in range(cols)] for r in range(rows)]
    cw = [max(boxes[r][c].w for r in range(rows)) for c in range(cols)]
    rh = [max(STRUT_H, max(boxes[r][c].h for c in range(cols))) for r in range(rows)]; rd = [max(STRUT_D, max(boxes[r][c].d for c in range(cols))) for r in range(rows)]
    Ht = sum(rh) + sum(rd) + (rows - 1) * ROWSEP; top = ax(st) + Ht // 2; bottom = top - Ht
    xs = []; x = 0
    for c in range(cols): xs.append(x); x += cw[c] + colsep
    parts = []; y = top
    for r in range(rows):
        y -= rh[r]
        for c in range(cols): parts.append((boxes[r][c], xs[c] + ((cw[c] - boxes[r][c].w) // 2 if align == "c" else 0), y))
        y -= rd[r] + ROWSEP
    items, _, h, d = place(parts); return Box(x - colsep, top, max(0, -bottom), items, "inner")
def lay_matrix(n, st, cr):
    t = table_box(n[4], n[2], n[3], 1 if st == 0 else st, cr); l, r = MATRIX_DELIM[n[1]]
    if l == 0: return t
    return lay_delim(l, r, t, st)
def lay_cases(n, st, cr):
    cells = []
    for e, c in n[1]: cells += [e, c]
    t = table_box(cells, len(n[1]), 2, 1 if st == 0 else st, cr, align="l", colsep=8 * FU)
    H = delim_height(t, st); A = ax(st); li, lw = delim_items(5, H, A, st)
    return Box(lw + 2 * FU + t.w, max(t.h, A + H // 2), max(t.d, H // 2 - A), li + moved(t.items, lw + 2 * FU, 0), "inner")
def lay_align(n, st, cr, counter=1, width=None, tag=None):
    """aligned equations: columns alternate right/left; pair gap EQSEP; numbered rows (flag bit 0) get (n) at the right edge. Returns (Box, next counter)."""
    rows = n[1]; maxc = max(len(c) for f, c in rows)
    def cell(c, i):
        if i % 2 == 0: return lay(c, st, cr)
        nodes = c[1] if c[0] == "row" else [c]                                # a left-column cell starts with an empty ord atom, so a leading = or + gets its thick/medium space (TeX {}=)
        return rowbox([(Box(), "ord")] + [(lay(x, st, cr), ncls(x)) for x in nodes if x != EMPTY], st)
    boxes = [[cell(c, i) for i, c in enumerate(cs)] for f, cs in rows]
    cw = [max((boxes[r][c].w for r in range(len(rows)) if c < len(boxes[r])), default=0) for c in range(maxc)]
    xs = []; x = 0
    for c in range(maxc): xs.append(x); x += cw[c] + (EQSEP if c % 2 == 1 and c + 1 < maxc else 0)
    W = x; rh = [max(STRUT_H, max((b.h for b in bs), default=0)) for bs in boxes]; rd = [max(STRUT_D, max((b.d for b in bs), default=0)) for bs in boxes]
    anynum = any(f & 1 for f, _ in rows); ctr = counter; nums = {}
    for r, (f, _) in enumerate(rows):
        if f & 1:
            if tag and not nums: nums[r] = tag                       # \tag{..}: a custom label for the first numbered row; the counter does not advance
            else: nums[r] = "(%d)" % ctr; ctr += 1
    nbs = {r: text_box(t, 1) for r, t in nums.items()}; nw = max((b.w for b in nbs.values()), default=0)
    total = width if width is not None else W + (EQSEP + nw if anynum else 0)
    left = (total - W - (nw if anynum else 0)) // 2 if width is not None else 0
    parts = []; y = 0
    for r in range(len(rows)):
        y = -(sum(rd[:r]) + sum(rh[1:r + 1]) + r * ROWSEP_A) if r else 0
        for c, b in enumerate(boxes[r]): parts.append((b, left + xs[c] + (cw[c] - b.w if c % 2 == 0 else 0), y))
        if r in nbs: parts.append((nbs[r], total - nbs[r].w, y))
    items, w, h, d = place(parts); return Box(total, h, d, items, "inner"), ctr
def box_hash(b): return hashlib.sha256(json.dumps([b.w, b.h, b.d, [[k, list(p), s] for k, p, s in b.items]]).encode()).hexdigest()
def layout_math(root, display=True, counter=1, width=None, tag=None):
    """the MATH op: (Box, next equation counter). display=True is style D; a root that is an align (or a row containing one) is laid out as aligned equations."""
    st = 0 if display else 1
    if root[0] == "align": return lay_align(root, st, False, counter, width, tag)
    if tag: return lay_align(("align", [(1, [root])]), st, False, counter, width, tag)
    return lay(root, st), counter

# ------------------------------------------------------------------ SVG
def render_items(b, u=1.0, x0=0.0, y0=0.0, color="#1b2430", weight=1.0):
    """b: Box (sfu, baseline-up); u = px per FU; (x0, y0) = baseline origin in px. Returns an SVG fragment (one path per stroke weight)."""
    k = u / FU; paths = {}; ratio = [1.0, 1.0, 0.85, 0.75]
    for kind, pts, sw in b.items:
        pxs = [(x0 + x * k, y0 - y * k) for x, y in pts]
        d = "M" + " L".join("%.2f %.2f" % p for p in pxs) if kind == "P" else "M%.2f %.2f Q%.2f %.2f %.2f %.2f" % (pxs[0] + pxs[1] + pxs[2])
        paths.setdefault(sw, []).append(d)
    return "".join(f'<path d="{" ".join(ds)}" fill="none" stroke="{color}" stroke-width="{weight * u * 1.15 * ratio[sw]:.2f}" stroke-linecap="round" stroke-linejoin="round"/>' for sw, ds in paths.items())

# ------------------------------------------------------------------ linear-text fallback (G.10)
def _a(x):
    while x[0] == "style" and x[1] < 8: x = x[2]
    return _a2(x)
def _a2(x): return x[0] in ("c", "text", "qty", "unit", "empty") or (x[0] == "func" and x[2] == EMPTY) or (x[0] == "row" and all(y[0] == "c" and y[1] < 0x80 and chr(y[1]).isalnum() for y in x[1]))
def lin(n):
    k = n[0]; w = lambda x: lin(x) if _a(x) or x[0] in ("delim", "matrix", "sup", "sub", "subsup", "frac") and False else (lin(x) if _a(x) or x[0] in ("delim", "matrix") else "(" + lin(x) + ")")
    if k == "empty": return ""
    if k == "c": return chr(n[1])
    if k == "row":
        out = ""
        for i, x in enumerate(n[1]):
            s = lin(x); c = ncls(x)
            if i and out and out[-1].isalnum() and s[:1].isalpha() and (x[0] != "c" or n[1][i - 1][0] != "c"): out += " "
            if c == "rel" or (c == "bin" and 0 < i < len(n[1]) - 1 and x[0] == "c"): out += " " + s + " "
            elif c == "punct": out += s + " "
            elif x[0] in ("bigop", "func") and i + 1 < len(n[1]): out += s + " "
            else: out += s
        return re.sub(r"  +", " ", out).strip()
    if k == "frac": return w(n[1]) + "/" + w(n[2])
    if k == "binom": return "C(" + lin(n[1]) + ", " + lin(n[2]) + ")"
    if k == "sqrt": return "√(" + lin(n[1]) + ")"
    if k == "root": return "root[" + lin(n[1]) + "](" + lin(n[2]) + ")"
    if k == "sup": return w(n[1]) + "^" + w(n[2])
    if k == "sub": return w(n[1]) + "_" + w(n[2])
    if k == "subsup": return w(n[1]) + "_" + w(n[2]) + "^" + w(n[3])
    if k == "bigop": return chr(n[1]) + ("_" + w(n[2]) if n[2] != EMPTY else "") + ("^" + w(n[3]) if n[3] != EMPTY else "")
    if k == "func": return FUNCS[n[1]] + ("_" + w(n[2]) if n[2] != EMPTY else "")
    if k == "accent": return ACCENTS[n[1]] + "(" + lin(n[2]) + ")"
    if k == "delim": return DELIMS[n[1]].replace(".", "") + lin(n[3]) + DELIMS[n[2]].replace(".", "")
    if k == "matrix":
        l, r = MATRIX_DELIM[n[1]]; rows = [", ".join(lin(c) for c in n[4][i * n[3]:(i + 1) * n[3]]) for i in range(n[2])]
        return ("det" if n[1] == 4 else "") + (DELIMS[l] if l else "[") + "; ".join(rows) + (DELIMS[r] if r else "]")
    if k == "cases": return "{ " + "; ".join(lin(a) + (" if " + lin(b) if b != EMPTY else "") for a, b in n[1])
    if k == "align": return "\n".join(" ".join(lin(c) for c in cs) for f, cs in n[1])
    if k == "text": return n[1]
    if k == "style": return lin(n[2])
    if k == "space": return " " if n[1] != 5 else ""
    if k == "over": return lin(n[2]) + "^(" + lin(n[1]) + ")"
    if k == "under": return lin(n[2]) + "_(" + lin(n[1]) + ")"
    if k == "qty": return qty_display(n)
    if k == "unit": return unit_display(n)
    if k == "eqref": return "(%d)" % n[1]
    raise ValueError(k)

# ------------------------------------------------------------------ spoken text (section I)
ORD = {'3': 'cube', '4': 'fourth', '5': 'fifth', '6': 'sixth', 'n': 'n-th', '2': 'square'}
ASCII_SAY = {"+": "plus", "-": "minus", "=": "equals", "*": "times", "/": "divided by", "<": "is less than", ">": "is greater than", "(": "open parenthesis", ")": "close parenthesis", ",": "comma", ".": "point", "!": "factorial", "|": "bar", "[": "open bracket", "]": "close bracket", ":": "colon", ";": "semicolon"}
ACC_SAY = {1: "hat", 2: "bar", 3: "dot", 4: "double dot", 5: "vector", 6: "tilde", 7: "check", 8: "acute", 9: "grave", 10: "breve", 11: "wide hat", 12: "wide tilde", 13: "overline", 14: "underline", 15: "vector", 16: "overbrace", 17: "underbrace"}
OPEN_SAY = {1: "open parenthesis", 3: "open bracket", 5: "open brace", 7: "absolute value of", 8: "norm of", 0: "", 9: "floor of", 11: "ceiling of", 13: "open angle bracket"}
CLOSE_SAY = {2: "close parenthesis", 4: "close bracket", 6: "close brace", 7: "end absolute value", 8: "end norm", 0: "", 10: "end floor", 12: "end ceiling", 14: "close angle bracket"}
def say(n):
    k = n[0]; simple = lambda x: x[0] in ("c", "text", "qty", "unit") or (x[0] == "row" and all(y[0] == "c" for y in x[1]))
    if k == "empty": return ""
    if k == "c": return SYM_BY_CP[n[1]][1][3] if n[1] in SYM_BY_CP else ASCII_SAY.get(chr(n[1]), chr(n[1]))
    if k == "row":
        out = []; run = ""
        for x in n[1]:
            if x[0] == "c" and x[1] < 0x80 and (chr(x[1]).isdigit() or chr(x[1]) == "."): run += chr(x[1]); continue
            if run: out.append(run.replace(".", " point ")); run = ""
            out.append(say(x))
        if run: out.append(run.replace(".", " point "))
        return " ".join(s for s in out if s)
    if k == "frac": return (say(n[1]) + " over " + say(n[2])) if simple(n[1]) and simple(n[2]) else "the fraction " + say(n[1]) + " over " + say(n[2]) + " end fraction"
    if k == "binom": return say(n[1]) + " choose " + say(n[2])
    if k == "sqrt": return "the square root of " + say(n[1]) + ("" if simple(n[1]) else " end root")
    if k == "root": return "the " + ORD.get(say(n[1]), say(n[1]) + "th") + " root of " + say(n[2]) + ("" if simple(n[2]) else " end root")
    if k == "sup":
        e = say(n[2]); return say(n[1]) + (" squared" if e == "2" else " cubed" if e == "3" else (" to the " + e) if simple(n[2]) else " to the power " + e + " end power")
    if k == "sub": return say(n[1]) + " sub " + say(n[2]) + ("" if simple(n[2]) else " end sub")
    if k == "subsup": return say(n[1]) + " sub " + say(n[2]) + " to the " + say(n[3])
    if k == "bigop": return say(("c", n[1])) + (" from " + say(n[2]) if n[2] != EMPTY else "") + (" to " + say(n[3]) if n[3] != EMPTY else "") + " of"
    if k == "func": return FUNCS[n[1]] + (" as " + say(n[2]) if n[2] != EMPTY else "")
    if k == "accent": return (ACC_SAY[n[1]] + " " + say(n[2])) if n[1] in (5, 15) else say(n[2]) + " " + ACC_SAY[n[1]]
    if k == "delim": return (OPEN_SAY[n[1]] + " " + say(n[3]) + " " + CLOSE_SAY[n[2]]).strip()
    if k == "matrix":
        rows = [", ".join(say(c) for c in n[4][i * n[3]:(i + 1) * n[3]]) for i in range(n[2])]
        return ("the determinant of " if n[1] == 4 else "") + "the %d by %d matrix; " % (n[2], n[3]) + "; ".join("row %d: %s" % (i + 1, r) for i, r in enumerate(rows))
    if k == "cases": return "cases: " + "; ".join(say(a) + (" if " + say(b) if b != EMPTY else "") for a, b in n[1])
    if k == "align": return "; ".join("line %d: %s" % (i + 1, " ".join(say(c) for c in cs)) for i, (f, cs) in enumerate(n[1]))
    if k == "text": return n[1]
    if k == "style":
        b = n[2]; cs = b[1] if b[0] == "row" else [b]
        if n[1] == 2 and all(x[0] == "c" and x[1] < 0x80 and chr(x[1]).isalpha() for x in cs): return "".join(chr(x[1]) for x in cs)
        return say(b)
    if k == "space": return ""
    if k == "over": return say(n[2]) + " with " + say(n[1]) + " above"
    if k == "under": return say(n[2]) + " with " + say(n[1]) + " below"
    if k == "qty": return qty_display(n)
    if k == "unit": return unit_display(n)
    if k == "eqref": return "equation %d" % n[1]
    raise ValueError(k)
