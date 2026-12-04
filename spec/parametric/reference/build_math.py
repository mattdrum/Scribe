#!/usr/bin/env python3
"""ADR 0017 section G: math-index.svg/png, math-glyphs-v1.json, math-vectors.json, index-math.json."""
import json, sys, zlib, textwrap
from pathlib import Path
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import mathkit as m, mathcorpus as mc
from svgkit import *
import cairosvg
FONTM = "DejaVu Sans Mono, Liberation Mono, monospace"
INK = "#1b2430"; BLUE = "#2a6fdb"; GREY = "#8a94a6"; RED = "#d9534f"; AMB = "#e0a030"; GRN = "#2e9d6a"
BARS = [("MATH op", "op_bytes", BLUE), ("text in a TEXT op", "text_op_bytes", GREY), ("LaTeX string", "latex_bytes", "#6b7a90"), ("hand-drawn strokes", "strokes_bytes", RED), ("1-bit PNG", "png_bytes", AMB)]

# ----------------------------------------------------------------------------- data
rows = {e[0]: mc.cost_row(e[0]) for e in mc.EX}
vecs = mc.vectors()
glyph_bytes = b"".join(m.pack_glyph(s[0]) for s in m.SYMS) + b"".join(m.pack_glyph(ord(c)) for c in m.ASCII_MATH)
LIB = dict(glyphs=len(m.SYMS) + len(m.ASCII_MATH), packed=len(glyph_bytes), deflated=len(zlib.compress(glyph_bytes, 9)))
(HERE / "math-vectors.json").write_text(json.dumps(dict(
    note="ADR 0017 section G conformance vectors. For each: LaTeX source -> prefix-token payload (hex) -> linear text; layout = integer box metrics in sfu (1/16 FU) and a SHA-256 (first 16 hex) of the stroke list, for display style (D) and inline style (T). QTY vectors use the default viewer (no conversion).",
    layout="TeX-like box model, section G.4-G.6; metrics from math-glyphs-v1 and the spec's Hershey fonts 5-9 and 12; every number is an integer", vectors=vecs), indent=0, ensure_ascii=False))
(HERE / "math-glyphs-v1.json").write_text(json.dumps(dict(
    library=12, name="math-glyphs-v1", version=1, packed_bytes=LIB["packed"], deflated_bytes=LIB["deflated"], pack="adv u8 (FU), nstrokes u8, per stroke: npts u8, then (x u8, y s8) in quarter-FU",
    ascii_operators=[dict(char=c, packed_bytes=len(m.pack_glyph(ord(c)))) for c in m.ASCII_MATH],
    symbols=[dict(token="%02X" % (0x80 + i), codepoint="U+%04X" % s[0], latex=s[1], cls=s[2], spoken=s[3], source=(s[4][1] + ":" + s[4][2]) if s[4][0] == "font" else "constructed:" + s[4][1],
                  advance_fu=m.sym_glyph(s[0])[1] // 16, packed_bytes=len(m.pack_glyph(s[0]))) for i, s in enumerate(m.SYMS)],
    constants_sfu=dict(FU=16, AXIS=m.AXIS, XH=m.XH, CAP=m.CAP, THETA=m.THETA, SUPDROP=m.SUPDROP, SUBDROP=m.SUBDROP, SUPMIN_D=m.SUPMIN, SUPMIN_T=m.SUPMIN_T, SUPMIN_CR=m.SUPMIN_CR, SUB1=m.SUB1, SUB2=m.SUB2,
                       SUBSUP_GAP=m.SUBSUP_GAP, SCRIPTSP=m.SCRIPTSP, MINH=m.MINH, STRUT_H=m.STRUT_H, STRUT_D=m.STRUT_D, ROWSEP=m.ROWSEP, COLSEP=m.COLSEP, EQSEP=m.EQSEP, ROWSEP_A=m.ROWSEP_A, SCALE=m.SCALE)), indent=1, ensure_ascii=False))
cost_json = dict(examples=[{k: v for k, v in r.items() if k not in ("w", "h", "d")} for r in rows.values()], library=LIB, vectors=len(vecs))
(HERE / "math-costs.json").write_text(json.dumps(cost_json, indent=1, ensure_ascii=False))
index = [dict(file="math-index.svg", section="math", id=e[0], name=e[1], group=e[2], latex=e[4], payload_bytes=rows[e[0]]["payload_bytes"], op_bytes=rows[e[0]]["op_bytes"], latex_bytes=rows[e[0]]["latex_bytes"], hand_drawn_bytes=rows[e[0]]["strokes_bytes"]) for e in mc.EX]
(HERE / "index-math.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))

# ----------------------------------------------------------------------------- sheet helpers
W = 2400; MX = 40
def eq(src, u, x, y, color=INK, display=True, maxw=None, root=None, **kw):
    """draw an equation with its top-left at (x, y); returns (svg, wpx, hpx)"""
    if root is None: root, meta = m.parse_latex(src) if isinstance(src, str) else (src, {})
    box, _ = m.layout_math(root, display=display, **kw); k = u / 16
    if maxw and box.w * k > maxw: u = u * maxw / (box.w * k); k = u / 16
    return m.render_items(box, u, x, y + box.h * k, color), box.w * k, (box.h + box.d) * k, box
def card(x, y, w, h, fill="#f7f9fc", stroke="#d5dce6", r=10): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'
def h2(x, y, s, sub=""): return text(x, y, s, 26, INK, weight="bold") + (text(x, y + 24, sub, 14, "#55616f") if sub else "")
def barlog(v, mx=6000, wmax=330): return max(2, wmax * (2.0 if False else __import__("math").log10(1 + v) / __import__("math").log10(1 + mx)))

body = []; y = 0
# ----------------------------------------------------------------------------- header
body.append(f'<rect width="{W}" height="104" fill="#14202e"/>')
body.append(text(MX, 46, "ADR 0017 · Section G · Math notation: the MATH op (6D), prefix token tree, TeX-like integer layout, Hershey math font", 29, "#fff", weight="bold"))
body.append(text(MX, 80, f"parameters not pictures · 0 B default · no growth against alpha · exact integer layout (1/16 font unit) · library 12 math-glyphs-v1: {LIB['glyphs']} glyphs ({len(m.SYMS)} symbols + 6 ASCII operators), {LIB['packed']:,} B packed ({LIB['deflated']:,} B deflated) · {len(vecs)} conformance vectors · linear-text fallback", 15, "#b9c6d6"))
y = 134
# ----------------------------------------------------------------------------- 1 required cost table + bar chart
body.append(h2(MX, y, "1 · The four required examples: bytes against the alternatives", "MATH op = opcode + length + flags + anchor (2 B) + payload.  TEXT-op = the linear text in an ordinary TEXT op.  strokes = the same drawing as 1-byte-coordinate POLYLINEs.  PNG = 1-bit, 1.5 px per font unit.")); y += 62
cw = (W - 2 * MX - 3 * 20) // 4
for i, eid in enumerate(mc.REQUIRED):
    r = rows[eid]; x = MX + i * (cw + 20)
    body.append(card(x, y, cw, 392))
    body.append(text(x + 14, y + 26, r["title"], 16, INK, weight="bold"))
    s, wpx, hpx, _ = eq(mc.EXD[eid][4], 1.8, x + 14, y + 44, maxw=cw - 28); body.append(s)
    yy = y + 212
    for j, (lab, key, col) in enumerate(BARS):
        v = r[key]; bw = barlog(v, wmax=cw - 190)
        body.append(text(x + 14, yy + 13 + j * 31, lab, 12.5, "#33414f")); body.append(f'<rect x="{x+142}" y="{yy+j*31}" width="{bw:.1f}" height="18" rx="3" fill="{col}"/>')
        body.append(text(x + 142 + bw + 6, yy + 13 + j * 31, f"{v:,} B", 12.5, "#33414f", weight="bold" if key == "op_bytes" else "normal"))
    body.append(text(x + 14, y + 380, f"{r['strokes_bytes'] / r['op_bytes']:.0f}× smaller than hand-drawn · log scale", 12, "#55616f"))
y += 412
tot = {k: sum(rows[e][k] for e in mc.REQUIRED) for k in ("op_bytes", "text_op_bytes", "latex_bytes", "strokes_bytes", "png_bytes")}
body.append(text(MX, y + 14, "all four: MATH op %d B · text TEXT-op %d B · LaTeX %d B · hand-drawn strokes %s B · 1-bit PNG %s B   (the MATH op is the same size as plain text but is real notation: it lays out, scales, reads aloud and converts units)" % (tot["op_bytes"], tot["text_op_bytes"], tot["latex_bytes"], f"{tot['strokes_bytes']:,}", f"{tot['png_bytes']:,}"), 14, "#33414f")); y += 44

# ----------------------------------------------------------------------------- 2 showcase
body.append(h2(MX, y, "2 · Showcase: full math rendered by the reference layout (each card is the real engine output)", "Hershey Times italic, Greek and math-symbol strokes; stretchy delimiters, radicals, accents and rules are parametric strokes; every cost is for the MATH op payload as sent.")); y += 62
order = [["maxwell", "fourier", "smith"], ["smith_circle", "sparam", "det3"], ["maxwell_int", "stokes", "rect"], ["quad", "gauss", "taylor"], ["noise", "array", "fspl"], ["resonance", "skin", "wave"], ["shannon", "rrad", "sinc"], ["binom", "brace", "schrod"]]
cw3 = (W - 2 * MX - 2 * 20) // 3
for row in order:
    cells = []; hmax = 0
    for eid in row:
        e = mc.EXD[eid]; s, wpx, hpx, box = eq(e[4], 2.1, 0, 0, maxw=cw3 - 40); cells.append((eid, hpx)); hmax = max(hmax, hpx)
    ch = 44 + hmax + 24 + 30
    for i, (eid, hpx) in enumerate(cells):
        e = mc.EXD[eid]; r = rows[eid]; x = MX + i * (cw3 + 20)
        body.append(card(x, y, cw3, ch)); body.append(text(x + 14, y + 24, e[1], 15, INK, weight="bold"))
        s, wpx, hp, box = eq(e[4], 2.1, x + 20, y + 40 + (hmax - hpx) / 2, maxw=cw3 - 40); body.append(s)
        body.append(text(x + 14, y + ch - 16, f"MATH payload {r['payload_bytes']} B (op {r['op_bytes']} B) · LaTeX {r['latex_bytes']} B · text {r['text_bytes']} B · strokes {r['strokes_bytes']:,} B", 12.5, "#33414f"))
    y += ch + 14
y += 20

# ----------------------------------------------------------------------------- 3 box model anatomy
body.append(h2(MX, y, "3 · The box model (normative constants, all in 1/16 font unit; shown here in font units)", "baseline 0 · math axis 9 · x-height 14 · cap height 21 · descender −7 · fraction rule θ = 1 · script ratios D,T 1 · S 7/10 · SS 1/2")); y += 60
pw = (W - 2 * MX - 2 * 20) // 3; ph = 330
def hline(x0, x1, yy, lab, col, dash="4 4"):
    return f'<line x1="{x0}" y1="{yy:.1f}" x2="{x1}" y2="{yy:.1f}" stroke="{col}" stroke-dasharray="{dash}" stroke-width="1.2"/>' + text(x1 + 6, yy + 4, lab, 12, col)
# A: metric lines
x = MX; body.append(card(x, y, pw, ph)); body.append(text(x + 14, y + 24, "A · vertical metrics of the Hershey math font", 15, INK, weight="bold"))
u = 5.0; base = y + 220; xx = x + 24
for fu, lab, col in ((21, "cap 21", RED), (14, "x-height 14", AMB), (9, "axis 9", GRN), (0, "baseline 0", INK), (-7, "descender −7", GREY)):
    body.append(hline(xx - 10, x + pw - 150, base - fu * u, lab, col))
root, _ = m.parse_latex(r"Hxg(\int\pm=\Sigma"); box, _ = m.layout_math(root, display=True); body.append(m.render_items(box, u, xx, base, INK))
body.append(text(x + 14, y + ph - 14, "a '+' bar and the '=' pair are centred on 9; '(' runs −7 to 25 (32 FU); big operators are centred on the axis", 12, "#55616f"))
# B: fraction
x = MX + pw + 20; body.append(card(x, y, pw, ph)); body.append(text(x + 14, y + 24, "B · fraction: num / den shifts from the axis", 15, INK, weight="bold"))
u = 4.6; base = y + 190; xx = x + 80
root, _ = m.parse_latex(r"\frac{a+b}{c}"); box, _ = m.layout_math(root, display=True); body.append(m.render_items(box, u, xx, base, INK))
body.append(hline(xx - 70, xx + box.w * u / 16 + 8, base - 9 * u, "axis", GRN))
body.append(text(x + 14, y + ph - 76, "gap = 3 FU (D) or 2 FU (T, S, SS)", 13, "#33414f")); body.append(text(x + 14, y + ph - 58, "numerator baseline  = axis + θ/2 + gap + depth(num)", 13, "#33414f")); body.append(text(x + 14, y + ph - 40, "denominator baseline = axis − θ/2 − gap − height(den)", 13, "#33414f"))
body.append(text(x + 14, y + ph - 14, "width = max(num, den) + 2 × 1 FU null delimiters; the rule is one stroke", 12, "#55616f"))
# C: scripts
x = MX + 2 * (pw + 20); body.append(card(x, y, pw, ph)); body.append(text(x + 14, y + 24, "C · scripts: sup shift p, sub shift q", 15, INK, weight="bold"))
u = 4.6; base = y + 190; xx = x + 80
root, _ = m.parse_latex(r"(a+b)_i^2"); box, _ = m.layout_math(root, display=True); body.append(m.render_items(box, u, xx, base, INK))
body.append(text(x + 14, y + ph - 76, "p ≥ max(h(base) − 4·0.7, 9 D | 8 T | 6 cramped, depth(sup) + 3.5)", 13, "#33414f")); body.append(text(x + 14, y + ph - 58, "q ≥ max(d(base) + 2·0.7, 3 | 5 when both)", 13, "#33414f")); body.append(text(x + 14, y + ph - 40, "both scripts: gap ≥ 3 FU, else q grows and p follows (TeX rule 18e)", 13, "#33414f"))
body.append(text(x + 14, y + ph - 14, "a character base uses u = v = 0; script styles S then SS (7/10, 1/2) via integer rounding", 12, "#55616f"))
y += ph + 40

# ----------------------------------------------------------------------------- 4 symbol table (library 12)
body.append(h2(MX, y, f"4 · Symbol tokens 0x80–0x{0x80 + len(m.SYMS) - 1:X}: the full Greek alphabet, operators, relations, arrows and big operators (library 12, {LIB['packed']:,} B)", "ASCII 0x21–0x7E are themselves; every symbol below is one byte in the payload. Class colour: ord grey · bin blue · rel red · op green. Glyphs are Hershey (public domain) or constructed from strokes.")); y += 60
cols = 15; cwid = (W - 2 * MX - (cols - 1) * 6) // cols; chh = 98; clr = {"ord": GREY, "bin": BLUE, "rel": RED, "op": GRN}
for i, sdef in enumerate(m.SYMS):
    cx = MX + (i % cols) * (cwid + 6); cy = y + (i // cols) * (chh + 6)
    body.append(card(cx, cy, cwid, chh, r=6)); body.append(f'<rect x="{cx}" y="{cy}" width="4" height="{chh}" rx="2" fill="{clr[sdef[2]]}"/>')
    st, a = m.sym_glyph(sdef[0]); b = m.glyph_box(st, a, 1 if sdef[2] != "op" else 1, sdef[2]); k = 2.1 / 16
    cx0 = cx + (cwid - b.w * k) / 2; body.append(m.render_items(b, 2.1, cx0, cy + 50, INK))
    body.append(text(cx + cwid / 2, cy + 74, "%02X · U+%04X" % (0x80 + i, sdef[0]), 10.5, "#33414f", "middle")); body.append(text(cx + cwid / 2, cy + 90, "\\" + sdef[1], 11, "#55616f", "middle"))
y += ((len(m.SYMS) + cols - 1) // cols) * (chh + 6) + 34

# ----------------------------------------------------------------------------- 5 gallery
body.append(h2(MX, y, "5 · Structures: stretchy delimiters, accents, big operators, matrices, cases, styles, spaces", "delimiters grow in steps with the body (rule: height ≥ max(22 FU, 0.901 × 2δ, 2δ − 5 FU), centred on the axis); inline (T) and display (D) styles differ for limits and fractions.")); y += 60
G = [("delimiters ( ) [ ] { } | ‖", r"\left(\frac{a}{b}\right)\left[\frac{a}{b}\right]\left\{\frac{a}{b}\right\}\left|\frac{a}{b}\right|\left\|\frac{a}{b}\right\|", True),
     ("floor ceil angle null", r"\left\lfloor\frac{a}{b}\right\rfloor\left\lceil\frac{a}{b}\right\rceil\left\langle\psi\right\rangle\left.\frac{df}{dx}\right|_{x=0}", True),
     ("grow with the body", r"\left(a\right)\left(\frac{a}{b}\right)\left(\frac{\frac{a}{b}}{\frac{c}{d}}\right)\left\{\begin{matrix}a\\b\\c\\d\\e\end{matrix}\right.", True),
     ("accents", r"\hat{x}\ \bar{x}\ \dot{x}\ \ddot{x}\ \vec{x}\ \tilde{x}\ \check{x}\ \acute{x}\ \grave{x}\ \breve{x}", True),
     ("wide accents", r"\widehat{xyz}\ \widetilde{xyz}\ \overline{AB}\ \underline{AB}\ \overrightarrow{AB}\ \overbrace{a+b}\ \underbrace{a+b}", True),
     ("fonts: bold, roman, calligraphic, fraktur, blackboard", r"\mathbf{F}\ \mathrm{d}x\ \mathcal{L}\ \mathfrak{g}\ \mathbb{R}^n", True),
     ("big operators, display (D)", r"\sum_{i=1}^{n}x_i\ \prod_{k=1}^{n}k\ \int_0^1 f\,dx\ \oint_C\ \iint_S\ \bigcup_i A_i\ \lim_{x\to 0}", True),
     ("big operators, inline (T)", r"\sum_{i=1}^{n}x_i\ \prod_{k=1}^{n}k\ \int_0^1 f\,dx\ \oint_C\ \iint_S\ \bigcup_i A_i\ \lim_{x\to 0}", False),
     ("roots", r"\sqrt{x}\ \sqrt{\frac{a}{b}}\ \sqrt[3]{x}\ \sqrt[n]{a^2+b^2}\ \sqrt{1+\sqrt{1+\sqrt{x}}}", True),
     ("matrices: ( ) [ ] { } | ‖", r"\begin{pmatrix}a&b\\c&d\end{pmatrix}\begin{bmatrix}a&b\\c&d\end{bmatrix}\begin{Bmatrix}a&b\\c&d\end{Bmatrix}\begin{vmatrix}a&b\\c&d\end{vmatrix}\begin{Vmatrix}a&b\\c&d\end{Vmatrix}", True),
     ("matrix with dots", r"\begin{pmatrix}a_{11}&\cdots&a_{1n}\\\vdots&\ddots&\vdots\\a_{m1}&\cdots&a_{mn}\end{pmatrix}", True),
     ("cases", r"\mathrm{sgn}(x)=\begin{cases}1&x>0\\0&x=0\\-1&x<0\end{cases}", True),
     ("aligned and numbered (align)", r"\begin{align}x&=a+b\\y&=\frac{c}{d}\\z&=\sqrt{x^2+y^2}\end{align}", True),
     ("aligned, two column pairs", r"\begin{align}x&=1&y&=2\\z&=3&w&=4\end{align}", True),
     ("spaces: thin medium thick quad, negative", r"a\,b\ \ a\:b\ \ a\;b\ \ a\quad b\ \ a\!b", True),
     ("class spacing: bin, rel, punct, op", r"a+b-c\pm d\ \ a=b\leq c\ \ f(x,y;z)\ \ \sin x\cos y", True),
     ("nested fractions and scripts", r"\frac{1}{1+\frac{1}{1+\frac{1}{x}}}\ \ x^{y^{z}}\ \ x_{i_j}\ \ e^{-j\omega t}", True)]
gw = (W - 2 * MX - 2 * 20) // 3
for r0 in range(0, len(G), 3):
    cells = G[r0:r0 + 3]; hmax = 0
    for lab, src, dsp in cells:
        s, wpx, hpx, box = eq(src, 1.7, 0, 0, display=dsp, maxw=gw - 36); hmax = max(hmax, hpx)
    ch = 36 + hmax + 22
    for i, (lab, src, dsp) in enumerate(cells):
        x = MX + i * (gw + 20); body.append(card(x, y, gw, ch)); body.append(text(x + 12, y + 22, lab, 13.5, INK, weight="bold"))
        s, wpx, hpx, box = eq(src, 1.7, x + 18, y + 34 + (hmax - 0) / 2 - hmax / 2, display=dsp, maxw=gw - 36); body.append(s)
    y += ch + 12
y += 24

# ----------------------------------------------------------------------------- 6 spacing + token map
body.append(h2(MX, y, "6 · Atom classes, inter-atom spacing and the token map", "spacing is a fixed table (TeXbook ch. 18): thin 4 FU, medium 5 FU, thick 7 FU; entries in brackets apply in D and T styles only.")); y += 56
TM = [("00", "empty"), ("21–7E", "that ASCII character (letters italic, digits upright, + − = < > from the math font)"), ("80–E8", "symbol from library 12 (Greek, operators, arrows, ∑ ∫ …)"), ("7F u", "any other Unicode code point, LEB128"),
      ("01 u …", "ROW of n children;  18–1C = ROW of 2–6 (1 B)"), ("02 a b", "FRAC"), ("03 a", "SQRT"), ("04 i a", "ROOT (index, radicand)"), ("05 b e / 06 b e / 07 b lo hi", "SUP / SUB / SUBSUP"), ("08 sym lo hi", "BIGOP (limits above/below in D)"),
      ("09 f lo", "FUNC (sin cos … lim max; 32 names)"), ("0A k a", "ACCENT (hat bar dot ddot vec tilde … overbrace; 17 kinds)"), ("0B lr a", "DELIM, nibbles l r (0 = none); stretchy"), ("0C k r c cells", "MATRIX (6 kinds)  ·  0D n (e c)… CASES"),
      ("0E n (f, n, cells)", "ALIGN rows with flags (bit 0 = numbered)"), ("0F n bytes", "TEXT (upright)  ·  10 k a STYLE  ·  11 k SPACE"), ("12/13 a b", "OVER / UNDER  ·  14 a b BINOM"), ("15 m e u", "QTY mantissa, exponent, unit<<1|lock (Section D)  ·  16 u UNIT  ·  17 n EQREF")]
CL = ["ord", "op", "bin", "rel", "open", "close", "punct", "inner"]; cs = 78; x0 = MX; SH = max(9 * 34 + 54, 52 + len(TM) * 20.5 + 24); body.append(card(x0, y, 9 * cs + 40, SH))
body.append(text(x0 + 14, y + 22, "left ↓  right →", 12.5, "#55616f"))
for j, c in enumerate(CL): body.append(text(x0 + 14 + (j + 1) * cs + cs / 2, y + 44, c, 12.5, INK, "middle", "bold"))
shade = {0: "#ffffff", 1: "#dbe8fb", 2: "#aecbf5", 3: "#7aa7ee"}
for i, a in enumerate(CL):
    body.append(text(x0 + 14, y + 74 + i * 34, a, 12.5, INK, weight="bold"))
    for j, b in enumerate(CL):
        v = m.SPACING.get((a, b), 0); lvl = abs(v); lab = "" if v == 0 else ("(%d)" % {1: 4, 2: 5, 3: 7}[-v] if v < 0 else "%d" % {1: 4, 2: 5, 3: 7}[v])
        body.append(f'<rect x="{x0+14+(j+1)*cs}" y="{y+54+i*34}" width="{cs-3}" height="30" rx="4" fill="{shade[lvl]}" stroke="#d5dce6"/>' + text(x0 + 14 + (j + 1) * cs + cs / 2, y + 74 + i * 34, lab, 13, INK, "middle"))
body.append(text(x0 + 14, y + 9 * 34 + 44, "a bin at the start or end of a row, or next to bin/op/rel/open/punct, becomes ord (so −x has no space)", 12, "#55616f"))
tx = x0 + 9 * cs + 80; tw = W - MX - tx
body.append(card(tx, y, tw, SH)); body.append(text(tx + 14, y + 24, "token map of the payload (one byte unless noted)", 14.5, INK, weight="bold"))
for i, (t, d) in enumerate(TM):
    body.append(text(tx + 14, y + 52 + i * 20.5, t, 11.5, BLUE, extra=f'font-family="{FONTM}"', weight="bold") if False else f'<text x="{tx+14}" y="{y+52+i*20.5:.1f}" font-family="{FONTM}" font-size="11.5" fill="{BLUE}" font-weight="bold">{esc(t)}</text>')
    body.append(text(tx + 250, y + 52 + i * 20.5, d, 12, "#33414f"))
y += SH + 40

# ----------------------------------------------------------------------------- 7 units integration
body.append(h2(MX, y, "7 · Units integration (Section D): QTY converts like a field, with the D.15 indicator and Show original; wavelength stays locked", "d, f and λ are written once; the sender's value is the wire truth. A locked quantity (lock bit, or a wavelength) keeps its written unit for everyone.")); y += 60
import units
def qtyline(viewer):
    m.VIEWER = dict(viewer); root, _ = m.parse_latex(r"d=\qty{12.4}{km},\quad f=\qty{14.074}{MHz},\quad \lambda=\qty*{20}{m},\quad w=\qty{25}{kt}")
    out = []
    for n in root[1]:
        if n[0] == "qty": out.append(m.qty_display(n, viewer, with_info=True))
    return root, out
panels = [("metric viewer (system 1)", dict(system=1, loc=1)), ("US customary viewer (system 2)", dict(system=2, loc=1)), ("same viewer, Show original pressed (conversion reverted)", dict(system=0, loc=1))]
pw3 = (W - 2 * MX - 2 * 20) // 3
for i, (lab, vw) in enumerate(panels):
    x = MX + i * (pw3 + 20); body.append(card(x, y, pw3, 210)); body.append(text(x + 14, y + 24, lab, 15, INK, weight="bold"))
    root, infos = qtyline(vw); box, _ = m.layout_math(root, display=True)
    s, wpx, hpx, _b = eq(None, 1.5, x + 16, y + 50, root=root, maxw=pw3 - 30); body.append(s)
    yy = y + 120
    for (txt, conv, orig), nm in zip(infos, ("d", "f", "λ", "w")):
        body.append(text(x + 16, yy, f"{nm}:  {txt}", 13.5, INK, weight="bold")); 
        if conv:
            body.append(f'<circle cx="{x+175}" cy="{yy-5}" r="8" fill="#fff4d6" stroke="{AMB}"/>' + text(x + 175, yy - 1, "i", 11, "#8a5a00", "middle", "bold") + text(x + 192, yy, f"converted from {orig}  (tap: Show original)", 12, "#8a5a00"))
        else: body.append(text(x + 175, yy, "as sent" if vw["system"] else "no conversion for this viewer", 12, "#55616f"))
        yy += 20
m.VIEWER = dict(system=0, loc=1)
y += 210 + 30

# ----------------------------------------------------------------------------- 8 fallback and spoken
body.append(h2(MX, y, "8 · Fallbacks and accessibility: linear text for receivers without MATH, spoken text for screen readers (Section I)", "a receiver that does not know op 6D draws the linear text carried in the op's fallback TEXT (when the editor adds one) or skips by length; the same tree also generates the spoken form at 0 B.")); y += 62
FB = ["friis", "dipole468", "ohm", "radar", "smith", "fourier", "sparam", "rect"]
FBR = []
for eid in FB:
    root, meta = mc.parsed(eid); s_, wpx, hpx, box = eq(None, 1.2, 0, 0, root=root, maxw=530); FBR.append((eid, root, max(66, hpx + 26), hpx))
tot_h = 32 + sum(r[2] for r in FBR) + 6
body.append(card(MX, y, W - 2 * MX, tot_h)); body.append(text(MX + 14, y + 20, "rendered", 13, INK, weight="bold")); body.append(text(MX + 560, y + 20, "linear text fallback", 13, INK, weight="bold")); body.append(text(MX + 1180, y + 20, "spoken text (generated, 0 B)", 13, INK, weight="bold"))
yy = y + 32
for i, (eid, root, rh_, hp0) in enumerate(FBR):
    s_, wpx, hpx, box = eq(None, 1.2, MX + 14, yy + (rh_ - hp0) / 2, root=root, maxw=530); body.append(s_)
    for j, ln in enumerate(m.lin(root).split("\n")[:4]): body.append(f'<text x="{MX+560}" y="{yy+18+j*16}" font-family="{FONTM}" font-size="12.5" fill="#33414f">{esc(ln[:72])}</text>')
    for j, ln in enumerate(textwrap.wrap(m.say(root), 78)[:4]): body.append(text(MX + 1180, yy + 18 + j * 16, ln, 12.5, "#33414f"))
    if i < len(FBR) - 1: body.append(f'<line x1="{MX+14}" x2="{W-MX-14}" y1="{yy+rh_}" y2="{yy+rh_}" stroke="#e1e6ee"/>')
    yy += rh_
y += tot_h + 36
body.append(text(MX, y, "Hershey stroke data: public domain (Hershey 1967, via the HersheyFonts package). Constructed math glyphs: Apache-2.0 with the rest of the SCRIBE library. Formulas are generic physics and radio; no personal data.", 12.5, "#55616f")); y += 24

svg = svg_doc(W, y, "".join(body))
(HERE / "math-index.svg").write_text(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to=str(HERE / "math-index.png"), scale=1.0)
print("math-index", W, y, "| examples", len(mc.EX), "| vectors", len(vecs), "| library", LIB)
