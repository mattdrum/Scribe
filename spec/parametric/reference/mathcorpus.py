"""ADR 0017 section G: example corpus, byte-cost model and conformance vectors for the MATH op."""
import io, json, zlib
import mathkit as m
from svgkit import *
import cairosvg
from PIL import Image

# (id, title, group, display, LaTeX) -- all generic physics / radio formulas; no personal data
EX = [
 ("friis", "Friis transmission", "radio", True, r"P_r = P_t G_t G_r \left(\frac{\lambda}{4\pi d}\right)^2"),
 ("dipole468", "Half-wave dipole, 468 / f", "radio", True, r"L_{\mathrm{ft}} = \frac{468}{f_{\mathrm{MHz}}}"),
 ("ohm", "Ohm's law and power", "radio", True, r"V = IR, \quad P = VI = I^2 R = \frac{V^2}{R}"),
 ("radar", "Radar range equation", "radio", True, r"P_r = \frac{P_t G^2 \lambda^2 \sigma}{(4\pi)^3 R^4}"),
 ("maxwell", "Maxwell, differential form (numbered)", "field", True, r"\begin{align}\nabla\cdot\vec{E}&=\frac{\rho}{\varepsilon_0}\\ \nabla\cdot\vec{B}&=0\\ \nabla\times\vec{E}&=-\frac{\partial\vec{B}}{\partial t}\\ \nabla\times\vec{B}&=\mu_0\vec{J}+\mu_0\varepsilon_0\frac{\partial\vec{E}}{\partial t}\end{align}"),
 ("maxwell_int", "Gauss and Faraday, integral form", "field", True, r"\begin{aligned}\oint_{S}\vec{E}\cdot d\vec{A}&=\frac{Q}{\varepsilon_0}\\ \oint_{C}\vec{E}\cdot d\vec{l}&=-\frac{d\Phi_B}{dt}\end{aligned}"),
 ("fourier", "Fourier transform pair", "signal", True, r"\begin{aligned}F(\omega)&=\int_{-\infty}^{\infty}f(t)\,e^{-j\omega t}\,dt\\ f(t)&=\frac{1}{2\pi}\int_{-\infty}^{\infty}F(\omega)\,e^{j\omega t}\,d\omega\end{aligned}"),
 ("smith", "Smith chart: reflection coefficient and VSWR", "radio", True, r"\Gamma=\frac{Z_L-Z_0}{Z_L+Z_0}=\frac{z-1}{z+1},\quad \mathrm{VSWR}=\frac{1+|\Gamma|}{1-|\Gamma|}"),
 ("smith_circle", "Smith chart: constant-r circles", "radio", True, r"\left(u-\frac{r}{1+r}\right)^2+v^2=\left(\frac{1}{1+r}\right)^2"),
 ("sparam", "S-parameters (matrix product)", "radio", True, r"\begin{bmatrix}b_1\\b_2\end{bmatrix}=\begin{bmatrix}S_{11}&S_{12}\\S_{21}&S_{22}\end{bmatrix}\begin{bmatrix}a_1\\a_2\end{bmatrix}"),
 ("det3", "3 x 3 determinant", "algebra", True, r"\det A=\begin{vmatrix}a&b&c\\d&e&f\\g&h&i\end{vmatrix}=a(ei-fh)-b(di-fg)+c(dh-eg)"),
 ("rect", "Piecewise (cases)", "signal", True, r"\mathrm{rect}(t)=\begin{cases}1&|t|<\frac{1}{2}\\ \frac{1}{2}&|t|=\frac{1}{2}\\ 0&\text{otherwise}\end{cases}"),
 ("quad", "Quadratic formula", "algebra", True, r"x=\frac{-b\pm\sqrt{b^2-4ac}}{2a}"),
 ("gauss", "Gaussian integral and Euler", "analysis", True, r"\int_{-\infty}^{\infty}e^{-x^2}\,dx=\sqrt{\pi},\quad e^{j\pi}+1=0"),
 ("shannon", "Shannon capacity", "radio", True, r"C=B\log_{2}\left(1+\frac{S}{N}\right)"),
 ("fspl", "Free-space path loss in dB", "radio", True, r"\mathrm{FSPL}_{\mathrm{dB}}=20\log_{10}d_{\mathrm{km}}+20\log_{10}f_{\mathrm{MHz}}+32.44"),
 ("resonance", "LC resonance and Q", "radio", True, r"f_0=\frac{1}{2\pi\sqrt{LC}},\quad Q=\frac{f_0}{\Delta f}"),
 ("skin", "Skin depth", "field", True, r"\delta=\sqrt{\frac{2}{\omega\mu\sigma}}"),
 ("taylor", "Series and product", "analysis", True, r"e^x=\sum_{n=0}^{\infty}\frac{x^n}{n!},\quad \prod_{k=1}^{n}k=n!"),
 ("noise", "Cascaded noise figure", "radio", True, r"F=F_1+\frac{F_2-1}{G_1}+\frac{F_3-1}{G_1G_2}+\cdots"),
 ("wave", "Wave equation", "field", True, r"\nabla^2\vec{E}-\mu\varepsilon\frac{\partial^2\vec{E}}{\partial t^2}=0"),
 ("stokes", "Stokes' theorem (contour and surface integrals)", "field", True, r"\oint_{\partial S}\vec{F}\cdot d\vec{r}=\iint_S(\nabla\times\vec{F})\cdot d\vec{S}"),
 ("rrad", "Short-dipole radiation resistance", "radio", True, r"R_r=80\pi^2\left(\frac{L}{\lambda}\right)^2"),
 ("array", "Array factor", "radio", True, r"AF=\sum_{n=0}^{N-1}a_n\,e^{jn(kd\cos\theta+\beta)}"),
 ("sinc", "A limit", "analysis", True, r"\lim_{x\to 0}\frac{\sin x}{x}=1"),
 ("binom", "Binomial coefficient", "algebra", True, r"\binom{n}{k}=\frac{n!}{k!\,(n-k)!}"),
 ("brace", "Overbrace with a label", "algebra", True, r"\overset{26}{\overbrace{a+b+\cdots+z}}"),
 ("schrod", "Operator form with accents", "field", True, r"i\hbar\frac{\partial}{\partial t}\Psi=\hat{H}\Psi,\quad \bar{x}=\frac{1}{N}\sum_{i=1}^{N}x_i"),
 ("units", "Quantities with units (Section D)", "units", True, r"d=\qty{12.4}{km},\quad f=\qty{14.074}{MHz},\quad \lambda=\qty*{20}{m}"),
]
EXD = {e[0]: e for e in EX}
REQUIRED = ("friis", "dipole468", "ohm", "radar")

def parsed(eid):
    e = EXD[eid]; root, meta = m.parse_latex(e[4])
    if eid == "units":                                    # lambda is a band designation: kind-locked, never converts (D.6)
        root = m.mk_row([x if not (x[0] == "qty" and m.__dict__["units"].BY_ID[x[3] >> 1]["sym"] == "m") else ("qty", x[1], x[2], x[3] | 1) for x in root[1]]) if False else root
    return root, meta

def op_bytes(root, display=True, numbered=False, size=False, pos_b=2):
    """whole MATH op: 6D, len, flags, P, [size], payload"""
    pay = m.encode(root); body = 1 + pos_b + (1 if size else 0) + len(pay)
    return 1 + len(m.uv(body)) + body, len(pay)
def strokes_bytes(box):
    """the same drawing as plain POLYLINEs with 1-byte coordinates: op 1 + count 1 + 2 per point (a quadratic = 3 points)"""
    return sum(2 + 2 * len(p) for k, p, s in box.items)
def text_op_bytes(s): return 1 + 2 + 1 + len(s.encode())
def png_bytes(box, u=1.5):
    k = u / 16; W = int(box.w * k) + 8; H = int((box.h + box.d) * k) + 8
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="white"/>' + m.render_items(box, u, 4, 4 + box.h * k, "#000") + "</svg>"
    png = cairosvg.svg2png(bytestring=svg.encode()); im = Image.open(io.BytesIO(png)).convert("L").point(lambda v: 0 if v < 128 else 255).convert("1")
    b = io.BytesIO(); im.save(b, "PNG", optimize=True); return len(b.getvalue())

def cost_row(eid, with_png=True):
    e = EXD[eid]; root, meta = parsed(eid); numbered = meta["numbered"]
    box, _ = m.layout_math(root, display=True)
    op, pay = op_bytes(root); lt = len(e[4].encode()); lin = m.lin(root); tb = len(lin.encode())
    return dict(id=eid, title=e[1], latex=e[4], latex_bytes=lt, text=lin, text_bytes=tb, text_op_bytes=text_op_bytes(lin), payload_bytes=pay, op_bytes=op,
                strokes_bytes=strokes_bytes(box), png_bytes=png_bytes(box) if with_png else None, w=box.w, h=box.h, d=box.d, hash=m.box_hash(box)[:16],
                tokens=len(root[1]) if root[0] == "row" else 1, nodes=count_nodes(root))
def count_nodes(n):
    c = 1
    for x in n[1:]:
        if isinstance(x, tuple) and x and isinstance(x[0], str): c += count_nodes(x)
        elif isinstance(x, list):
            for y in x:
                if isinstance(y, tuple) and y and isinstance(y[0], str): c += count_nodes(y)
                elif isinstance(y, tuple):
                    for z in y: c += count_nodes(z) if isinstance(z, tuple) and z and isinstance(z[0], str) else 0
    return c

# ----------------------------------------------------------------------------- conformance vectors
SYMBOL_CASES = [("sym_" + s[1], "\\" + s[1] + (" x" if s[2] == "op" else "")) for s in m.SYMS if s[1] not in ("Rfrak", "Ifrak")]
STRUCT = [
 ("frac_simple", r"\frac{a}{b}"), ("frac_nested", r"\frac{1}{1+\frac{1}{1+\frac{1}{x}}}"), ("frac_in_script", r"x^{\frac{a}{b}}"), ("frac_unequal", r"\frac{a+b+c+d}{x}"),
 ("sqrt_simple", r"\sqrt{x}"), ("sqrt_tall", r"\sqrt{\frac{a}{b}}"), ("sqrt_nested", r"\sqrt{1+\sqrt{1+\sqrt{x}}}"), ("root3", r"\sqrt[3]{x}"), ("rootn", r"\sqrt[n]{a^2+b^2}"),
 ("sup", r"x^2"), ("sub", r"x_i"), ("subsup", r"x_i^2"), ("sup_sup", r"x^{y^z}"), ("sub_sub", r"x_{i_j}"), ("sup_group", r"e^{-j\omega t}"), ("prime", r"f'(x)+f''(x)"), ("sup_on_group", r"(a+b)^2"),
 ("sup_on_frac_delim", r"\left(\frac{a}{b}\right)^{n}"), ("tall_sup_sub", r"x_{\frac{a}{b}}^{\frac{c}{d}}"), ("cramped", r"\frac{x^2}{y_1^2}"),
 ("sum_limits", r"\sum_{i=1}^{n}x_i"), ("sum_inline_style", r"\textstyle\sum_{i=1}^{n}x_i"), ("prod", r"\prod_{k=1}^{n}k"), ("int_limits", r"\int_{0}^{1}x\,dx"), ("oint", r"\oint_C\vec{F}\cdot d\vec{r}"),
 ("iint", r"\iint_S f\,dS"), ("iiint", r"\iiint_V f\,dV"), ("bigcup", r"\bigcup_{i=1}^{n}A_i"), ("lim", r"\lim_{x\to\infty}f(x)"), ("max", r"\max_{x\in S}f(x)"), ("func_arg", r"\sin^2\theta+\cos^2\theta=1"),
 ("log_base", r"\log_{10}x"), ("det", r"\det\left(A-\lambda I\right)=0"),
 ("hat", r"\hat{x}"), ("bar", r"\bar{x}"), ("dot", r"\dot{x}"), ("ddot", r"\ddot{x}"), ("vec", r"\vec{F}"), ("tilde", r"\tilde{x}"), ("check", r"\check{x}"), ("acute", r"\acute{e}"), ("grave", r"\grave{e}"), ("breve", r"\breve{x}"),
 ("widehat", r"\widehat{xyz}"), ("widetilde", r"\widetilde{xyz}"), ("overline", r"\overline{AB}"), ("underline", r"\underline{AB}"), ("overrightarrow", r"\overrightarrow{AB}"), ("overbrace", r"\overbrace{a+b}"), ("underbrace", r"\underbrace{a+b}"),
 ("delim_paren", r"\left(\frac{a}{b}\right)"), ("delim_bracket", r"\left[\frac{a}{b}\right]"), ("delim_brace", r"\left\{\frac{a}{b}\right\}"), ("delim_abs", r"\left|\frac{a}{b}\right|"), ("delim_norm", r"\left\|\vec{v}\right\|"),
 ("delim_floor", r"\left\lfloor\frac{a}{b}\right\rfloor"), ("delim_ceil", r"\left\lceil\frac{a}{b}\right\rceil"), ("delim_angle", r"\left\langle\psi\right\rangle"), ("delim_null", r"\left.\frac{df}{dx}\right|_{x=0}"),
 ("delim_mixed", r"\left[a,b\right)"),
 ("matrix_plain", r"\begin{matrix}a&b\\c&d\end{matrix}"), ("matrix_p", r"\begin{pmatrix}a&b\\c&d\end{pmatrix}"), ("matrix_b", r"\begin{bmatrix}1&0\\0&1\end{bmatrix}"), ("matrix_B", r"\begin{Bmatrix}a&b\\c&d\end{Bmatrix}"),
 ("matrix_v", r"\begin{vmatrix}a&b\\c&d\end{vmatrix}"), ("matrix_V", r"\begin{Vmatrix}a&b\\c&d\end{Vmatrix}"), ("matrix_3x3", r"\begin{pmatrix}1&2&3\\4&5&6\\7&8&9\end{pmatrix}"), ("matrix_col", r"\begin{pmatrix}x\\y\\z\end{pmatrix}"),
 ("matrix_frac", r"\begin{pmatrix}\frac{a}{b}&c\\d&e\end{pmatrix}"), ("matrix_dots", r"\begin{pmatrix}a_{11}&\cdots&a_{1n}\\\vdots&\ddots&\vdots\\a_{m1}&\cdots&a_{mn}\end{pmatrix}"),
 ("cases2", r"f(x)=\begin{cases}x&x\geq 0\\-x&x<0\end{cases}"), ("cases3", r"\mathrm{sgn}(x)=\begin{cases}1&x>0\\0&x=0\\-1&x<0\end{cases}"),
 ("align2", r"\begin{aligned}a&=b+c\\&=d\end{aligned}"), ("align_num", r"\begin{align}a&=b\\c&=d\end{align}"), ("align_multi", r"\begin{align}x&=1&y&=2\\z&=3&w&=4\end{align}"),
 ("binom", r"\binom{n}{k}"), ("over", r"\overset{def}{=}"), ("under", r"\underset{x}{\max}"),
 ("bold", r"\mathbf{F}=m\mathbf{a}"), ("rm", r"\mathrm{d}x"), ("cal", r"\mathcal{L}\{f\}"), ("frak", r"\mathfrak{g}"), ("bb", r"\mathbb{R}^n"),
 ("text", r"x\text{ if }y>0"), ("space_thin", r"a\,b"), ("space_med", r"a\:b"), ("space_thick", r"a\;b"), ("space_quad", r"a\quad b"), ("space_neg", r"a\!b"),
 ("spacing_ops", r"a+b-c\pm d"), ("spacing_rel", r"a=b\leq c\approx d"), ("spacing_unary", r"-a+(-b)"), ("spacing_punct", r"f(x,y;z)"), ("spacing_op_ord", r"\sin x\cos y"), ("spacing_inner", r"2\left(a\right)3"),
 ("digits", r"0123456789"), ("decimal", r"3.14159"), ("greek_mix", r"\alpha\beta\gamma\Delta\Omega"), ("displaystyle", r"\displaystyle\frac{a}{b}+\scriptstyle\frac{a}{b}"),
 ("dip_468", r"L=\frac{468}{f}"), ("friis_db", r"P_r=P_t+G_t+G_r-L_{fs}"), ("smith", r"\Gamma=\frac{Z_L-Z_0}{Z_L+Z_0}"),
 ("qty_km", r"\qty{12.4}{km}"), ("qty_hz", r"\qty{14.074}{MHz}"), ("unit_only", r"\unit{kHz}"),
]
def vectors():
    out = []
    cases = STRUCT + SYMBOL_CASES + [(e[0], e[4]) for e in EX]
    seen = set()
    for name, src in cases:
        if name in seen: continue
        seen.add(name)
        try: root, meta = m.parse_latex(src)
        except m.LatexError as ex: raise SystemExit("vector %s: %s" % (name, ex))
        pay = m.encode(root); back = m.decode(pay); assert back == root, name
        try: lx = m.latex(root); again, _ = m.parse_latex(lx); assert again == root, ("latex round trip", name, lx)
        except m.LatexError: lx = None
        bd, _ = m.layout_math(root, display=True); bt, _ = m.layout_math(root, display=False)
        out.append(dict(name=name, latex=src, payload=pay.hex(), bytes=len(pay), linear=m.lin(root), latex_canonical=lx,
                        layout_display=dict(w=bd.w, h=bd.h, d=bd.d, strokes=len(bd.items), sha256_16=m.box_hash(bd)[:16]),
                        layout_inline=dict(w=bt.w, h=bt.h, d=bt.d, strokes=len(bt.items), sha256_16=m.box_hash(bt)[:16])))
    return out
if __name__ == "__main__":
    for eid in [e[0] for e in EX]:
        r = cost_row(eid); print("%-13s latex %4d text %4d op %4d strokes %5d png %5d  %s" % (eid, r["latex_bytes"], r["text_bytes"], r["op_bytes"], r["strokes_bytes"], r["png_bytes"], r["text"][:60].replace("\n", "|")))
    v = vectors(); print(len(v), "vectors")
