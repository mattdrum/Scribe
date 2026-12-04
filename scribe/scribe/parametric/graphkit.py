"""ADR 0017 section H: GRAPH op (6E): node/edge encoding, exact deterministic layouts (layered, tree, grid, circle, explicit), SVG rendering, text fallback.
Layout arithmetic is integer, in font units (FU, cap height 21); only node sizes enter the layout, so drawing a shape inside its box is decoder-defined."""
import math
from fractions import Fraction as Fr
from . import mathkit as mk
from .mathkit import uv, sv, _uv, _sv

# ------------------------------------------------------------------ registries
SHAPES = {0: "process", 1: "terminator", 2: "decision", 3: "data (I/O)", 4: "database", 5: "document", 6: "subroutine", 7: "manual input", 8: "connector", 9: "ICS box", 10: "preparation", 11: "note", 12: "cloud",
          13: "state", 14: "initial state", 15: "final state", 16: "radio", 17: "antenna", 18: "amplifier", 19: "mixer", 20: "filter", 21: "oscillator", 22: "switch", 23: "speaker", 24: "microphone",
          25: "computer", 26: "router / switch", 27: "person", 28: "power supply", 29: "ground", 30: "dish antenna", 31: "library shape (ext id)"}
SYMBOL_SHAPES = set(range(16, 31)) | {14, 15}          # fixed-size glyph shapes; the label sits below the symbol
ALGOS = {0: "layered", 1: "tree", 2: "grid", 3: "explicit", 4: "circle"}
DIRS = {0: "TB", 1: "LR", 2: "BT", 3: "RL"}
ROUTES = {0: "orthogonal", 1: "straight", 2: "curved"}
TEMPLATES = {0: dict(name="none"),
  1: dict(name="flowchart", algo=0, dir=0, route=0, shape=0, arrow=True, lstyle=0),
  2: dict(name="ICS org chart", algo=1, dir=0, route=0, shape=9, arrow=False, lstyle=0),
  3: dict(name="net topology", algo=4, dir=0, route=1, shape=25, arrow=False, lstyle=0),
  4: dict(name="station block diagram", algo=0, dir=1, route=0, shape=0, arrow=True, lstyle=102),
  5: dict(name="signal chain", algo=0, dir=1, route=0, shape=0, arrow=True, lstyle=0),
  6: dict(name="state machine", algo=0, dir=1, route=0, shape=13, arrow=True, lstyle=0)}
LSTYLE_NAMES = {0: "solid", 64: "long dash", 65: "short dash", 66: "dot", 86: "power line", 102: "coax"}
GAPX = 24; GAPY = 40; PAD = 10; LINE = 24; DUMMY_GAP = 16
SIN64 = [round(math.sin(2 * math.pi * k / 64) * 4096) for k in range(64)]; COS64 = [round(math.cos(2 * math.pi * k / 64) * 4096) for k in range(64)]

def char_w(c):
    """advance in FU of one label character: Hershey Times roman for ASCII, library-12 glyph for math symbols, else 20 FU (the decoder draws it with a system font inside that advance)"""
    if c == " ": return 8
    if 0x21 <= ord(c) <= 0x7E: return mk.hg("timesr", c)[1] // mk.FU
    return mk.sym_glyph(ord(c))[1] // mk.FU if ord(c) in mk.SYM_BY_CP else 20
def text_w(s): return max((sum(char_w(c) for c in ln) for ln in s.split("\n")), default=0)
def node_size(shape, label):
    lines = label.split("\n") if label else [""]; tw = text_w(label) if label else 0; th = LINE * len(lines)
    if shape in SYMBOL_SHAPES:
        return (max(40, tw + 6), 40 + (th + 4 if label else 0))
    w = max(48, tw + 2 * PAD); h = max(32, th + 12)
    if shape == 2: return (w * 3 // 2, h * 3 // 2)
    if shape == 8: d = max(36, tw + 12); return (d, d)
    if shape in (3, 10, 7): return (w + 16, h)
    if shape == 4: return (w, h + 12)
    if shape == 5: return (w, h + 6)
    if shape == 12: return (w + 20, h + 10)
    if shape == 9: return (max(w, 72), h + 14)
    return (w, h)

# ------------------------------------------------------------------ the graph model and its byte encoding
class Graph:
    def __init__(self, tmpl=0, nodes=(), edges=(), title=None, algo=None, dir=None, route=None, gapx=None, gapy=None, lstyle=None, shape=None, cols=None, hub=False, box=None):
        self.tmpl = tmpl; self.nodes = [dict(n) for n in nodes]; self.edges = [dict(e) for e in edges]; self.title = title; self.algo = algo; self.dir = dir; self.route = route
        self.gapx = gapx; self.gapy = gapy; self.lstyle = lstyle; self.shape = shape; self.cols = cols; self.hub = hub; self.box = box
    def eff(self):
        t = TEMPLATES.get(self.tmpl,TEMPLATES[0])
        return dict(algo=self.algo if self.algo is not None else t.get("algo", 0), dir=self.dir if self.dir is not None else t.get("dir", 0), route=self.route if self.route is not None else t.get("route", 0),
                    shape=self.shape if self.shape is not None else t.get("shape", 0), arrow=t.get("arrow", True), lstyle=self.lstyle if self.lstyle is not None else t.get("lstyle", 0),
                    gapx=self.gapx if self.gapx is not None else GAPX, gapy=self.gapy if self.gapy is not None else GAPY, cols=self.cols, hub=self.hub)
    def node_shape(self, i): n = self.nodes[i]; return n["shape"] if n.get("shape") is not None else self.eff()["shape"]
def estr(s): b = s.encode(); return uv(len(b)) + b
def encode(g):
    mask = 0; body = bytearray()
    if g.box: mask |= 1; body += b"".join(uv(v) for v in g.box)
    lay = (g.algo is not None) or (g.dir is not None) or (g.route is not None) or g.hub
    if lay: mask |= 2; e = g.eff(); body.append(e["algo"] | (e["dir"] << 3) | (e["route"] << 5) | (0x80 if g.hub else 0))
    if g.gapx is not None or g.gapy is not None: mask |= 4; e = g.eff(); body += uv(e["gapx"]) + uv(e["gapy"])
    if g.lstyle is not None: mask |= 8; body += uv(g.lstyle)
    if g.shape is not None: mask |= 16; body.append(g.shape)
    if g.title: mask |= 32; body += estr(g.title)
    if g.cols is not None: mask |= 64; body += uv(g.cols)
    out = bytearray(uv(g.tmpl)); out += uv(mask); out += body; out += uv(len(g.nodes))
    for n in g.nodes:
        sh = n["shape"] if n.get("shape") is not None else g.eff()["shape"]; fl = sh & 31
        if n.get("label"): fl |= 32
        if n.get("pos") is not None: fl |= 64
        if n.get("ext"): fl |= 128
        out.append(fl)
        if n.get("label"): out += estr(n["label"])
        if n.get("pos") is not None: out += sv(n["pos"][0]) + sv(n["pos"][1])
        if n.get("ext"): out += uv(n["ext"])
    out += uv(len(g.edges))
    for e in g.edges:
        fl = e.get("ends", 0) & 3
        if e.get("lstyle") is not None: fl |= 4
        if e.get("marker") is not None: fl |= 8
        if e.get("label"): fl |= 16
        if e.get("near"): fl |= 32
        if e.get("route") is not None: fl |= 64
        out += uv(e["a"]) + uv(e["b"]) + bytes([fl])
        if fl & 4: out += uv(e["lstyle"])
        if fl & 8: out.append(e["marker"])
        if fl & 16: out += estr(e["label"])
        if fl & 64: out.append(e["route"])
    return bytes(out)
def op_size(g, pos_b=0):
    pay = encode(g); body = len(pay); return 1 + len(uv(body)) + body
def decode(b, g0=None):
    p = 0; tmpl, p = _uv(b, p); mask, p = _uv(b, p); g = Graph(tmpl)
    def rstr():
        nonlocal p
        n, p = _uv(b, p)
        if n>256 or n>len(b)-p: raise ValueError("diagram label length")
        s = b[p:p+n].decode()
        p += n
        if s.count("\n")>=6: raise ValueError("diagram label line count")
        return s
    if mask & 1:
        g.box = []
        for _ in range(2): v, p = _uv(b, p); g.box.append(v)
    if mask & 2: x = b[p]; p += 1; g.algo = x & 7; g.dir = (x >> 3) & 3; g.route = (x >> 5) & 3; g.hub = bool(x & 0x80)
    if mask & 4: g.gapx, p = _uv(b, p); g.gapy, p = _uv(b, p)
    if mask & 8: g.lstyle, p = _uv(b, p)
    if mask & 16: g.shape = b[p]; p += 1
    if mask & 32: g.title = rstr()
    if mask & 64: g.cols, p = _uv(b, p)
    n, p = _uv(b, p)
    if n>256: raise ValueError("diagram node count")
    for _ in range(n):
        fl = b[p]; p += 1; nd = dict(shape=fl & 31); 
        if fl & 32: nd["label"] = rstr()
        if fl & 64: x, p = _sv(b, p); y, p = _sv(b, p); nd["pos"] = (x, y)
        if "pos" in nd and max(map(abs,nd["pos"]))>32767: raise ValueError("diagram position")
        if fl & 128: nd["ext"], p = _uv(b, p)
        g.nodes.append(nd)
    m, p = _uv(b, p)
    if m>1024: raise ValueError("diagram edge count")
    for _ in range(m):
        a, p = _uv(b, p); c, p = _uv(b, p); fl = b[p]; p += 1; e = dict(a=a, b=c, ends=fl & 3)
        if max(a,c)>=n: raise ValueError("diagram edge endpoint")
        if fl & 4: e["lstyle"], p = _uv(b, p)
        if fl & 8: e["marker"] = b[p]; p += 1
        if fl & 16: e["label"] = rstr()
        if fl & 32: e["near"] = True
        if fl & 64: e["route"] = b[p]; p += 1
        g.edges.append(e)
    return g

# ------------------------------------------------------------------ exact layouts
def pav(d, s):
    """isotonic fit: positions c_i with c_{i+1} - c_i >= s_i minimising sum (c_i - d_i)^2; pool-adjacent-violators on y_i = c_i - P_i, integer means rounded down"""
    n = len(d); P = [0] * n
    for i in range(1, n): P[i] = P[i - 1] + s[i - 1]
    blocks = []                                                   # [sum, count]
    for i in range(n):
        blocks.append([d[i] - P[i], 1])
        while len(blocks) > 1 and blocks[-2][0] * blocks[-1][1] > blocks[-1][0] * blocks[-2][1]:     # mean(prev) > mean(last), compared without division
            s2, c2 = blocks.pop(); blocks[-1][0] += s2; blocks[-1][1] += c2
    out = []
    for sm, c in blocks: out += [sm // c] * c
    return [out[i] + P[i] for i in range(n)]
def layered(sizes, edges, horiz, gapx, gapy, ports_decision=()):
    """sizes[i] = (a, b): extent across and along the layers. Returns dict(center=[(a, b)], layer=[..], paths=[[(a,b)..]], rev=[bool], crossings, nlayers)."""
    n = len(sizes); out = [[] for _ in range(n)]
    for k, (a, b) in enumerate(edges):
        if a != b: out[a].append((b, k))
    state = [0] * n; rev = [False] * len(edges)
    def dfs(v):
        state[v] = 1
        for w, k in out[v]:
            if state[w] == 0: dfs(w)
            elif state[w] == 1: rev[k] = True
        state[v] = 2
    for v in range(n):
        if state[v] == 0: dfs(v)
    dag = []
    for k, (a, b) in enumerate(edges):
        if a == b: continue
        dag.append((b, a, k) if rev[k] else (a, b, k))
    preds = [[] for _ in range(n)]
    for a, b, k in dag: preds[b].append(a)
    indeg = [len(p) for p in preds]; succ = [[] for _ in range(n)]
    for a, b, k in dag: succ[a].append(b)
    layer = [0] * n; ready = sorted(v for v in range(n) if indeg[v] == 0); done = 0
    while ready:
        v = ready.pop(0); done += 1
        for w in succ[v]:
            layer[w] = max(layer[w], layer[v] + 1); indeg[w] -= 1
            if indeg[w] == 0: ready.append(w); ready.sort()
    nl = max(layer) + 1 if n else 0
    # dummies
    size = list(sizes) + []; lay = list(layer); chain = {}
    for a, b, k in dag:
        prev = a; ch = []
        if len(size)+max(0,layer[b]-layer[a]-1)>4096: raise ValueError("diagram dummy node limit")
        for l in range(layer[a] + 1, layer[b]):
            size.append((0, 0)); lay.append(l); d = len(size) - 1; ch.append(d)
        chain[k] = (a, ch, b)
    V = len(size); adjup = [[] for _ in range(V)]; adjdn = [[] for _ in range(V)]
    for k, (a, ch, b) in chain.items():
        seq = [a] + ch + [b]
        for u, w in zip(seq, seq[1:]): adjdn[u].append(w); adjup[w].append(u)
    layers = [[v for v in range(V) if lay[v] == l] for l in range(nl)]
    pos = [0] * V
    def setpos():
        for L in layers:
            for i, v in enumerate(L): pos[v] = i
    def crossings():
        c = 0
        for l in range(nl - 1):
            es = [(pos[u], pos[w]) for u in layers[l] for w in adjdn[u]]
            for i in range(len(es)):
                for j in range(i + 1, len(es)):
                    if (es[i][0] - es[j][0]) * (es[i][1] - es[j][1]) < 0: c += 1
        return c
    setpos(); best = (crossings(), [list(L) for L in layers])
    for sweep in range(8):
        rng = range(1, nl) if sweep % 2 == 0 else range(nl - 2, -1, -1)
        for l in rng:
            adj = adjup if sweep % 2 == 0 else adjdn
            key = {}
            for v in layers[l]:
                nb = adj[v]; key[v] = (1000 * sum(pos[u] for u in nb) // len(nb) if nb else 1000 * pos[v], pos[v], v)
            layers[l] = sorted(layers[l], key=lambda v: key[v])
            for i, v in enumerate(layers[l]): pos[v] = i
        c = crossings()
        if c < best[0]: best = (c, [list(L) for L in layers])
    layers = best[1]; setpos()
    # coordinates across
    cen = [0] * V
    def sp(L): return [((size[L[i]][0] + size[L[i + 1]][0]) // 2 + (gapx if size[L[i]][0] and size[L[i + 1]][0] else DUMMY_GAP)) for i in range(len(L) - 1)]
    for L in layers:
        x = 0
        for i, v in enumerate(L):
            x += size[v][0] // 2 if i == 0 else 0
            if i: x += sp(L)[i - 1]
            cen[v] = x
    for it in range(8):
        for direction in (0, 1):
            rng = range(1, nl) if direction == 0 else range(nl - 2, -1, -1)
            for l in rng:
                L = layers[l]; adj = adjup if direction == 0 else adjdn
                d = [(sum(cen[u] for u in adj[v]) // len(adj[v])) if adj[v] else cen[v] for v in L]
                for v, c in zip(L, pav(d, sp(L))): cen[v] = c
    lo = min(cen[v] - size[v][0] // 2 for v in range(V)) if V else 0
    for v in range(V): cen[v] -= lo
    Bl = [max((size[v][1] for v in L), default=0) for L in layers]; Y = []; y = 0
    for l in range(nl): Y.append(y + Bl[l] // 2); y += Bl[l] + gapy
    center = [(cen[v], Y[lay[v]]) for v in range(V)]
    return dict(center=center, n=n, size=size, layer=lay, chain=chain, rev=rev, crossings=best[0], nlayers=nl, layers=layers, Y=Y, Bl=Bl)
def tree(sizes, edges, gapx, gapy):
    n = len(sizes); parent = [None] * n; kids = [[] for _ in range(n)]
    def anc(v, u):
        while v is not None:
            if v == u: return True
            v = parent[v]
        return False
    cross = []
    for k, (a, b) in enumerate(edges):
        if a == b or parent[b] is not None or anc(a, b): cross.append(k); continue
        parent[b] = a; kids[a].append(b)
    roots = [v for v in range(n) if parent[v] is None]; width = [0] * n; depth = [0] * n
    def meas(v, d):
        depth[v] = d
        for c in kids[v]: meas(c, d + 1)
        ct = sum(width[c] for c in kids[v]) + gapx * max(0, len(kids[v]) - 1)
        width[v] = max(sizes[v][0], ct)
    for r in roots: meas(r, 0)
    cen = [0] * n
    def put(v, left):
        cen[v] = left + width[v] // 2; ct = sum(width[c] for c in kids[v]) + gapx * max(0, len(kids[v]) - 1); x = left + (width[v] - ct) // 2
        for c in kids[v]: put(c, x); x += width[c] + gapx
    x = 0
    for r in roots: put(r, x); x += width[r] + 2 * gapx
    nl = max(depth) + 1; Bl = [max(sizes[v][1] for v in range(n) if depth[v] == l) for l in range(nl)]; Y = []; y = 0
    for l in range(nl): Y.append(y + Bl[l] // 2); y += Bl[l] + gapy
    return dict(center=[(cen[v], Y[depth[v]]) for v in range(n)], n=n, size=list(sizes), layer=depth, parent=parent, cross=cross, nlayers=nl, Y=Y, Bl=Bl)
def grid(sizes, cols, gapx, gapy, colmajor=False):
    n = len(sizes); cols = cols or max(1, math.isqrt(n - 1) + 1 if n > 1 else 1); rows = (n + cols - 1) // cols
    pos = [((i // rows, i % rows) if colmajor else (i % cols, i // cols)) for i in range(n)]
    nc = max(p[0] for p in pos) + 1; nr = max(p[1] for p in pos) + 1
    cw = [max([sizes[i][0] for i in range(n) if pos[i][0] == c] or [0]) for c in range(nc)]; rh = [max([sizes[i][1] for i in range(n) if pos[i][1] == r] or [0]) for r in range(nr)]
    cx = []; x = 0
    for c in range(nc): cx.append(x + cw[c] // 2); x += cw[c] + gapx
    cy = []; y = 0
    for r in range(nr): cy.append(y + rh[r] // 2); y += rh[r] + gapy
    return dict(center=[(cx[p[0]], cy[p[1]]) for p in pos], n=n, size=list(sizes), cols=cols)
def circle(sizes, gapx, hub):
    n = len(sizes); ring = list(range(1 if hub else 0, n)); m = len(ring); cen = [(0, 0)] * n
    if m == 0: return dict(center=cen, n=n, size=list(sizes))
    mx = [max(s) for s in sizes]; idx = [(64 * i) // m for i in range(m)]
    r = 24
    while True:
        pts = [((r * COS64[(k - 16) % 64] + 2048) >> 12, (r * SIN64[(k - 16) % 64] + 2048) >> 12) for k in idx]
        ok = all(((pts[i][0] - pts[(i + 1) % m][0]) ** 2 + (pts[i][1] - pts[(i + 1) % m][1]) ** 2) >= ((mx[ring[i]] + mx[ring[(i + 1) % m]]) // 2 + gapx) ** 2 for i in range(m)) if m > 1 else True
        if hub: ok = ok and all(pts[i][0] ** 2 + pts[i][1] ** 2 >= ((mx[0] + mx[ring[i]]) // 2 + gapx) ** 2 for i in range(m))
        if ok: break
        r += 4
    for i, v in enumerate(ring): cen[v] = pts[i]
    return dict(center=cen, n=n, size=list(sizes))
def explicit(sizes, poss, gapx, gapy):
    n = len(sizes); cen = [None] * n
    for i, p in enumerate(poss):
        if p is not None: cen[i] = (p[0] * 4, p[1] * 4)
    free = [i for i in range(n) if cen[i] is None]
    if free:
        pin = [i for i in range(n) if cen[i] is not None]; ytop = max([cen[i][1] + sizes[i][1] // 2 for i in pin], default=-gapy) + gapy
        g = grid([sizes[i] for i in free], None, gapx, gapy); xl = min([cen[i][0] - sizes[i][0] // 2 for i in pin], default=0)
        gx = min(c[0] - sizes[free[j]][0] // 2 for j, c in enumerate(g["center"]))
        for j, i in enumerate(free): cen[i] = (g["center"][j][0] - gx + xl + sizes[i][0] // 2 - sizes[i][0] // 2, g["center"][j][1] + ytop + sizes[i][1] // 2 - sizes[i][1] // 2)
    return dict(center=cen, n=n, size=list(sizes))
def clip(c, w, h, to):
    dx = to[0] - c[0]; dy = to[1] - c[1]
    if dx == 0 and dy == 0: return c
    t = min(Fr(w, 2) / abs(dx) if dx else Fr(10 ** 9), Fr(h, 2) / abs(dy) if dy else Fr(10 ** 9))
    return (c[0] + math.floor(dx * t), c[1] + math.floor(dy * t))

# ------------------------------------------------------------------ geometry: layout + ports + routes (all FU integers)
def layout(g):
    e = g.eff(); n = len(g.nodes); gx, gy = e["gapx"], e["gapy"]
    real = [node_size(g.node_shape(i), g.nodes[i].get("label", "")) for i in range(n)]
    horiz = e["dir"] in (1, 3); sizes = [(h, w) if horiz else (w, h) for (w, h) in real]            # (across, along) in the layered frame
    edges = [(ed["a"], ed["b"]) for ed in g.edges]; algo = e["algo"]
    if algo == 0: L = layered(sizes, edges, horiz, gx, gy)
    elif algo == 1: L = tree(sizes, edges, gx, gy)
    elif algo == 2: L = grid(real, e["cols"], gx, gy, colmajor=(e["dir"] == 1)); L["frame"] = "xy"
    elif algo == 3: L = explicit(real, [nd.get("pos") for nd in g.nodes], gx, gy); L["frame"] = "xy"
    elif algo == 4: L = circle(real, gx, e["hub"]); L["frame"] = "xy"
    else: raise ValueError("algo")
    xy = L.get("frame") == "xy"
    # node centres in final (x, y)
    def to_xy(p, W=0, H=0):
        a, b = p
        if e["dir"] == 0: return (a, b)
        if e["dir"] == 1: return (b, a)
        if e["dir"] == 2: return (a, H - b)
        return (W - b, a)
    nodes = []
    if xy: cen = [tuple(c) for c in L["center"][:n]]
    else:
        Hh = max(L["Y"][-1] + L["Bl"][-1] // 2, 0) if L["Y"] else 0
        Wh = max(L["center"][v][0] + L["size"][v][0] // 2 for v in range(len(L["center"]))) if L["center"] else 0
        Wf = Hh if horiz else Hh; cen = [to_xy(L["center"][v], Wh if not horiz else Hh, Hh if not horiz else Wh) for v in range(n)]
        if e["dir"] == 2: cen = [(a, Hh - b) for (a, b) in [(L["center"][v][0], L["center"][v][1]) for v in range(n)]]
        if e["dir"] == 3: cen = [(Hh - L["center"][v][1], L["center"][v][0]) for v in range(n)]
    for i in range(n): nodes.append(dict(cx=cen[i][0], cy=cen[i][1], w=real[i][0], h=real[i][1]))
    # routes
    routes = [None] * len(g.edges); labels = [None] * len(g.edges)
    ports_out = {}; ports_in = {}
    def tf(pt):                                                            # layered-frame (a, b) -> final (x, y)
        a, b = pt
        if e["dir"] == 0: return (a, b)
        if e["dir"] == 1: return (b, a)
        if e["dir"] == 2: return (a, Hh - b)
        return (Hh - b, a)
    if algo in (0, 1):
        cenab = L["center"]; sz = L["size"]; ch = L.get("chain", {})
        outs = {v: [] for v in range(n)}; ins = {v: [] for v in range(n)}
        for k, (a, b) in enumerate(edges):
            if a == b: continue
            if algo == 0 and L["rev"][k]: a, b = b, a
            if algo == 1 and k in L["cross"]: pass
            outs[a].append(k); ins[b].append(k)
        def nxt_a(v, k, out):
            if algo == 0 and k in ch:
                a_, cl, b_ = ch[k]
                seq = [a_] + cl + [b_]; i = seq.index(v) if out else seq.index(v)
                return cenab[seq[i + 1]][0] if out else cenab[seq[i - 1]][0]
            a, b = edges[k]; o = b if out and v == a else a
            if algo == 0 and L["rev"][k]: o = a if v == b else b
            return cenab[o][0]
        portpos = {}
        for v in range(n):
            w, hh = sz[v]; c, Yv = cenab[v]
            for lst, out in ((sorted(outs[v], key=lambda k: (nxt_a(v, k, True), k)), True), (sorted(ins[v], key=lambda k: (nxt_a(v, k, False), k)), False)):
                m = len(lst)
                for j, k in enumerate(lst):
                    if algo == 1: pa = c
                    else: pa = c - w // 2 + (j + 1) * w // (m + 1)
                    side = None
                    if out and g.node_shape(v) == 2 and algo == 0 and m > 1:           # decision: leftmost target leaves the left vertex, rightmost the right vertex, the rest the bottom vertex
                        na = nxt_a(v, k, True); used = {portpos[(v, kk, True)][1] for kk in lst[:j]}
                        side = "l" if na < c - w // 4 and "l" not in used else ("r" if na > c + w // 4 and "r" not in used else "b")
                    if side == "r": pt = (c + w // 2, Yv)
                    elif side == "l": pt = (c - w // 2, Yv)
                    elif side == "b": pt = (c, Yv + hh // 2)
                    else: pt = (pa, Yv + hh // 2) if out else (pa, Yv - hh // 2)
                    portpos[(v, k, out)] = (pt, side)
        for k, (a0, b0) in enumerate(edges):
            if a0 == b0:
                c, Yv = cenab[a0]; w, hh = sz[a0]
                pts = [(c + w // 2, Yv - 6), (c + w // 2 + 16, Yv - 6), (c + w // 2 + 16, Yv + 6), (c + w // 2, Yv + 6)]
                routes[k] = [tf(p) for p in pts]; labels[k] = tf((c + w // 2 + 20, Yv)); continue
            a, b = (b0, a0) if (algo == 0 and L["rev"][k]) else (a0, b0)
            P, side = portpos[(a, k, True)]; Q, _ = portpos[(b, k, False)]
            seq = []
            if algo == 0 and k in ch: seq = [cenab[d] for d in ch[k][1]]
            pts = [P]; cur = P; first = side in ("r", "l")
            for T in seq + [Q]:
                if e["route"] == 0:
                    if first: pts += [(T[0], cur[1]), T]; first = False
                    elif cur[0] == T[0]: pts.append(T)
                    else: mid = (cur[1] + T[1]) // 2; pts += [(cur[0], mid), (T[0], mid), T]
                else: pts.append(T)
                cur = T
            if algo == 0 and L["rev"][k] and a != a0: pts = pts[::-1]
            fp = [tf(p) for p in pts]
            if algo == 1 and k in L["cross"] and e["route"] == 0 and False: pass
            routes[k] = fp
    else:
        for k, (a, b) in enumerate(edges):
            ca = (nodes[a]["cx"], nodes[a]["cy"]); cb = (nodes[b]["cx"], nodes[b]["cy"])
            if a == b:
                routes[k] = [(ca[0] + nodes[a]["w"] // 2, ca[1] - 6), (ca[0] + nodes[a]["w"] // 2 + 16, ca[1] - 6), (ca[0] + nodes[a]["w"] // 2 + 16, ca[1] + 6), (ca[0] + nodes[a]["w"] // 2, ca[1] + 6)]; continue
            if e["route"] == 0 and ca[0] != cb[0] and ca[1] != cb[1]:
                dx = cb[0] - ca[0]; dy = cb[1] - ca[1]
                if abs(dx) >= abs(dy):
                    sx = 1 if dx > 0 else -1; s_ = (ca[0] + sx * nodes[a]["w"] // 2, ca[1]); t_ = (cb[0] - sx * nodes[b]["w"] // 2, cb[1]); xm = (s_[0] + t_[0]) // 2
                    routes[k] = [s_, (xm, s_[1]), (xm, t_[1]), t_]
                else:
                    sy = 1 if dy > 0 else -1; s_ = (ca[0], ca[1] + sy * nodes[a]["h"] // 2); t_ = (cb[0], cb[1] - sy * nodes[b]["h"] // 2); ym = (s_[1] + t_[1]) // 2
                    routes[k] = [s_, (s_[0], ym), (t_[0], ym), t_]
            else: routes[k] = [clip(ca, nodes[a]["w"], nodes[a]["h"], cb), clip(cb, nodes[b]["w"], nodes[b]["h"], ca)]
    # label anchors: midpoint of the longest segment (first on ties)
    for k, pts in enumerate(routes):
        if labels[k] is not None and (edges[k][0] == edges[k][1]): continue
        best = None
        for p, q in zip(pts, pts[1:]):
            ln = abs(p[0] - q[0]) + abs(p[1] - q[1])
            if best is None or ln > best[0]: best = (ln, ((p[0] + q[0]) // 2, (p[1] + q[1]) // 2))
        labels[k] = best[1] if best else pts[0]
    # normalise to origin with a 12 FU margin
    xs = [nd["cx"] - nd["w"] // 2 for nd in nodes] + [p[0] for r in routes for p in r]; ys = [nd["cy"] - nd["h"] // 2 for nd in nodes] + [p[1] for r in routes for p in r]
    x0 = min(xs) - 12; y0 = min(ys) - 12
    for nd in nodes: nd["cx"] -= x0; nd["cy"] -= y0
    routes = [[(x - x0, y - y0) for x, y in r] for r in routes]; labels = [(x - x0, y - y0) for x, y in labels]
    W = max([nd["cx"] + nd["w"] // 2 for nd in nodes] + [p[0] for r in routes for p in r]) + 12; H = max([nd["cy"] + nd["h"] // 2 for nd in nodes] + [p[1] for r in routes for p in r]) + 12
    return dict(nodes=nodes, routes=routes, labels=labels, W=W, H=H, crossings=L.get("crossings"), layers=L.get("nlayers"), algo=algo, eff=e, reversed=[k for k, r in enumerate(L.get("rev", [])) if r])

# ------------------------------------------------------------------ palettes (Section I) and rendering
PALETTES = {
 "default": dict(ink="#1b2430", bg="#ffffff", node="#ffffff", edge="#3d4b5c", yes="#2e9d6a", no="#d9534f", sw=1.0, groups=dict(proc="#e8f0fb", dec="#fdf1d6", term="#e4f4ea", data="#e9e4f6", store="#f3e8e8", sym="#ffffff", band="#c9d8ee", state="#e8f0fb")),
 "hc": dict(ink="#000000", bg="#ffffff", node="#ffffff", edge="#000000", yes="#000000", no="#000000", sw=1.9, groups=dict(proc="#ffffff", dec="#ffffff", term="#ffffff", data="#ffffff", store="#ffffff", sym="#ffffff", band="#d0d0d0", state="#ffffff")),
 "cvd": dict(ink="#1b2430", bg="#ffffff", node="#ffffff", edge="#3d4b5c", yes="#0072B2", no="#D55E00", sw=1.0, groups=dict(proc="#d6e9f7", dec="#fbe6c2", term="#cfeee3", data="#f1d8e6", store="#fbf3b0", sym="#ffffff", band="#a8d0ea", state="#d6e9f7")),
}
GROUP_OF = {0: "proc", 1: "term", 2: "dec", 3: "data", 4: "store", 5: "proc", 6: "proc", 7: "data", 8: "term", 9: "proc", 10: "proc", 11: "store", 12: "store", 13: "state", 14: "sym", 15: "sym"}
def _poly(pts, close=True): return "M" + " L".join("%.1f %.1f" % p for p in pts) + (" Z" if close else "")
def _ell(cx, cy, rx, ry, n=28): return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]
def shape_paths(shape, cx, cy, w, h):
    """list of (points, closed, fill?) in FU for one node; decoders may draw any glyph that fits (cx, cy, w, h)"""
    x0, x1, y0, y1 = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2; out = []
    R = lambda a, b, c, d: [(a, b), (c, b), (c, d), (a, d)]
    if shape in (0, 31): out.append((R(x0, y0, x1, y1), True, True))
    elif shape in (1, 13):
        r = min(h / 2, 14 if shape == 13 else h / 2); pts = []
        for (ccx, ccy, a0) in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
            pts += [(ccx + r * math.cos(math.radians(a0 + 90 * i / 6)), ccy + r * math.sin(math.radians(a0 + 90 * i / 6))) for i in range(7)]
        out.append((pts, True, True))
    elif shape == 2: out.append(([(cx, y0), (x1, cy), (cx, y1), (x0, cy)], True, True))
    elif shape == 3: s = 12; out.append(([(x0 + s, y0), (x1, y0), (x1 - s, y1), (x0, y1)], True, True))
    elif shape == 4:
        ry = 6; out.append(([(x0, y0 + ry)] + [(cx + w / 2 * math.cos(math.pi + math.pi * i / 14), y0 + ry + ry * math.sin(math.pi + math.pi * i / 14)) for i in range(15)] + [(x1, y1 - ry)] + [(cx + w / 2 * math.cos(math.pi * i / 14), y1 - ry + ry * math.sin(math.pi * i / 14)) for i in range(15)], True, True))
        out.append((_ell(cx, y0 + ry, w / 2, ry), True, False))
    elif shape == 5: out.append(([(x0, y0), (x1, y0), (x1, y1 - 6)] + [(x1 - w * i / 16, y1 - 6 + 6 * math.sin(2 * math.pi * i / 16)) for i in range(17)] + [(x0, y1 - 6)], True, True))
    elif shape == 6: out.append((R(x0, y0, x1, y1), True, True)); out.append(([(x0 + 8, y0), (x0 + 8, y1)], False, False)); out.append(([(x1 - 8, y0), (x1 - 8, y1)], False, False))
    elif shape == 7: out.append(([(x0, y0 + 8), (x1, y0), (x1, y1), (x0, y1)], True, True))
    elif shape == 8: out.append((_ell(cx, cy, w / 2, h / 2), True, True))
    elif shape == 9: out.append((R(x0, y0, x1, y1), True, True)); out.append(([(x0, y0 + 14), (x1, y0 + 14)], False, False))
    elif shape == 10: s = 12; out.append(([(x0 + s, y0), (x1 - s, y0), (x1, cy), (x1 - s, y1), (x0 + s, y1), (x0, cy)], True, True))
    elif shape == 11: out.append(([(x0, y0), (x1 - 10, y0), (x1, y0 + 10), (x1, y1), (x0, y1)], True, True)); out.append(([(x1 - 10, y0), (x1 - 10, y0 + 10), (x1, y0 + 10)], False, False))
    elif shape == 12: out.append(([(cx + (w / 2) * (1 + 0.12 * math.sin(7 * t)) * math.cos(t), cy + (h / 2) * (1 + 0.12 * math.sin(7 * t)) * math.sin(t)) for t in [2 * math.pi * i / 56 for i in range(56)]], True, True))
    else:                                                                       # symbol shapes live in a 40 x 40 box at the top of the node box
        sx = cx; sy = y0 + 20; k = 16
        if shape == 14: out.append((_ell(sx, sy, 10, 10), True, "ink"))
        elif shape == 15: out.append((_ell(sx, sy, 14, 14), True, False)); out.append((_ell(sx, sy, 8, 8), True, "ink"))
        elif shape == 16: out.append((R(sx - 20, sy - 10, sx + 20, sy + 12), True, True)); out.append((_ell(sx - 9, sy + 1, 4, 4, 12), True, False)); out.append((_ell(sx + 9, sy + 1, 4, 4, 12), True, False)); out.append(([(sx + 14, sy - 10), (sx + 14, sy - 20)], False, False))
        elif shape == 17: out += [([(sx, sy + 18), (sx, sy - 2)], False, False), ([(sx - 13, sy - 18), (sx, sy - 2), (sx + 13, sy - 18)], False, False), ([(sx - 6, sy + 18), (sx + 6, sy + 18)], False, False)]
        elif shape == 18: out.append(([(sx - 16, sy - 18), (sx + 18, sy), (sx - 16, sy + 18)], True, True))
        elif shape == 19: out += [(_ell(sx, sy, 16, 16), True, True), ([(sx - 11, sy - 11), (sx + 11, sy + 11)], False, False), ([(sx - 11, sy + 11), (sx + 11, sy - 11)], False, False)]
        elif shape == 20: out += [(R(sx - 20, sy - 14, sx + 20, sy + 14), True, True), ([(sx - 14, sy + 6), (sx - 8, sy + 6), (sx - 4, sy - 7), (sx + 4, sy - 7), (sx + 8, sy + 6), (sx + 14, sy + 6)], False, False)]
        elif shape == 21: out += [(_ell(sx, sy, 16, 16), True, True), ([(sx - 10 + i, sy - 7 * math.sin(2 * math.pi * i / 20)) for i in range(21)], False, False)]
        elif shape == 22: out += [(_ell(sx - 16, sy, 3, 3, 10), True, "ink"), (_ell(sx + 16, sy, 3, 3, 10), True, "ink"), ([(sx - 16, sy), (sx + 12, sy - 12)], False, False)]
        elif shape == 23: out += [(R(sx - 14, sy - 6, sx - 4, sy + 6), True, True), ([(sx - 4, sy - 6), (sx + 8, sy - 16), (sx + 8, sy + 16), (sx - 4, sy + 6)], True, True)]
        elif shape == 24: out += [(_ell(sx, sy - 6, 6, 10, 20), True, True), ([(sx - 12, sy), (sx - 12, sy + 6), (sx, sy + 14), (sx + 12, sy + 6), (sx + 12, sy)], False, False), ([(sx, sy + 14), (sx, sy + 20)], False, False)]
        elif shape == 25: out += [(R(sx - 18, sy - 16, sx + 18, sy + 8), True, True), ([(sx - 6, sy + 8), (sx - 8, sy + 16), (sx + 8, sy + 16), (sx + 6, sy + 8)], False, False)]
        elif shape == 26: out += [(R(sx - 20, sy - 12, sx + 20, sy + 12), True, True), ([(sx - 12, sy), (sx + 12, sy)], False, False), ([(sx, sy - 7), (sx, sy + 7)], False, False)]
        elif shape == 27: out += [(_ell(sx, sy - 9, 6, 6, 14), True, True), ([(sx - 14, sy + 18), (sx - 12, sy + 4), (sx + 12, sy + 4), (sx + 14, sy + 18)], True, True)]
        elif shape == 28: out += [(R(sx - 18, sy - 12, sx + 18, sy + 12), True, True), ([(sx - 6, sy - 6), (sx - 6, sy + 6)], False, False), ([(sx + 6, sy - 3), (sx + 6, sy + 3)], False, False), ([(sx - 12, sy), (sx - 18, sy)], False, False)]
        elif shape == 29: out += [([(sx, sy - 14), (sx, sy)], False, False), ([(sx - 14, sy), (sx + 14, sy)], False, False), ([(sx - 9, sy + 7), (sx + 9, sy + 7)], False, False), ([(sx - 4, sy + 14), (sx + 4, sy + 14)], False, False)]
        elif shape == 30: out += [([(sx - 14 * math.sin(t), sy - 4 + 14 * math.cos(t)) for t in [math.pi * i / 12 - math.pi / 2 for i in range(13)]], False, False), ([(sx, sy - 4), (sx + 10, sy - 14)], False, False), ([(sx, sy + 6), (sx, sy + 18)], False, False)]
    return out
def draw_graph(g, G, u=0.6, ox=0.0, oy=0.0, pal="default", marks=False):
    """SVG fragment of the graph at u px per FU with its top-left at (ox, oy)"""
    P = PALETTES[pal] if isinstance(pal, str) else pal; ink = P["ink"]; sw = P["sw"]; out = []
    X = lambda x: ox + x * u; Y = lambda y: oy + y * u
    e = G["eff"]
    for k, ed in enumerate(g.edges):
        pts = G["routes"][k]; ls = ed.get("lstyle") if ed.get("lstyle") is not None else e["lstyle"]
        lab = (ed.get("label") or "").lower(); col = P["edge"]
        if lab in ("yes", "y", "true", "ok"): col = P["yes"]
        elif lab in ("no", "n", "false", "fail"): col = P["no"]
        dash = {64: "14 8", 65: "6 5", 66: "1 6", 86: "20 6 2 6"}.get(ls, "")
        if pal == "cvd" and lab in ("no", "n", "false", "fail") and not dash: dash = "7 5"
        d = None
        if e["route"] == 2 and len(pts) == 2:
            (x1, y1), (x2, y2) = pts; ym = (y1 + y2) / 2
            d = "M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" % (X(x1), Y(y1), X(x1), Y(ym), X(x2), Y(ym), X(x2), Y(y2)) if abs(y2 - y1) >= abs(x2 - x1) else "M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" % (X(x1), Y(y1), X((x1 + x2) / 2), Y(y1), X((x1 + x2) / 2), Y(y2), X(x2), Y(y2))
        else: d = _poly([(X(x), Y(y)) for x, y in pts], False)
        width = (3.4 if ls == 102 else 1.5) * sw * u / 0.6 * 0.6
        out.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{width:.2f}" stroke-linejoin="round" stroke-linecap="{"round" if ls == 66 else "butt"}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")
        if ls == 102: out.append(f'<path d="{d}" fill="none" stroke="{P["bg"]}" stroke-width="{1.2 * u / 0.6 * 0.6:.2f}"/>')
        ends = ed.get("ends", 0)
        heads = []
        if (e["arrow"] and ends in (0, 2)) or ends == 2: heads.append((pts[-1], pts[-2] if len(pts) > 1 else pts[-1]))
        if ends in (2, 3): heads.append((pts[0], pts[1] if len(pts) > 1 else pts[0]))
        if ends == 3 and (e["arrow"] and False): pass
        for tip, frm in heads:
            dx, dy = tip[0] - frm[0], tip[1] - frm[1]; L = math.hypot(dx, dy) or 1; ux, uy = dx / L, dy / L; s = 10
            a = (tip[0] - ux * s - uy * s * .45, tip[1] - uy * s + ux * s * .45); b = (tip[0] - ux * s + uy * s * .45, tip[1] - uy * s - ux * s * .45)
            out.append(f'<path d="{_poly([(X(tip[0]), Y(tip[1])), (X(a[0]), Y(a[1])), (X(b[0]), Y(b[1]))])}" fill="{col}" stroke="{col}" stroke-width="0.8"/>')
        if ed.get("marker") is not None:
            mx, my = pts[len(pts) // 2] if len(pts) > 2 else ((pts[0][0] + pts[-1][0]) / 2, (pts[0][1] + pts[-1][1]) / 2)
            out.append(f'<circle cx="{X(mx):.1f}" cy="{Y(my):.1f}" r="{3.2*u/0.6*0.6:.1f}" fill="{col}"/>')
        if ed.get("label"):
            lx, ly = G["labels"][k]; tb = mk.text_box(ed["label"], 2, "upright"); k2 = u / 16
            out.append(f'<rect x="{X(lx) - tb.w * k2 / 2 - 3:.1f}" y="{Y(ly) - 8 * u * 1.0:.1f}" width="{tb.w * k2 + 6:.1f}" height="{16 * u:.1f}" fill="{P["bg"]}" opacity="0.9"/>')
            out.append(mk.render_items(tb, u * 0.9, X(lx) - tb.w * k2 * 0.9 / 2, Y(ly) + 5 * u, col if lab in ("yes", "no", "y", "n") else ink, weight=sw * 0.9))
    for i, nd in enumerate(G["nodes"]):
        shp = g.node_shape(i); fill = P["groups"].get(GROUP_OF.get(shp, "sym"), "#fff"); lab = g.nodes[i].get("label", "")
        for pts, closed, f in shape_paths(shp, nd["cx"], nd["cy"], nd["w"], nd["h"]):
            fc = (ink if f == "ink" else fill) if f else "none"
            if shp == 9 and f and len(pts) == 4: pass
            out.append(f'<path d="{_poly([(X(x), Y(y)) for x, y in pts], closed)}" fill="{fc}" stroke="{ink}" stroke-width="{1.5 * sw * u / 0.6 * 0.6:.2f}" stroke-linejoin="round" stroke-linecap="round"/>')
        if shp == 9: out.append(f'<rect x="{X(nd["cx"] - nd["w"] / 2) + 0.8:.1f}" y="{Y(nd["cy"] - nd["h"] / 2) + 0.8:.1f}" width="{nd["w"] * u - 1.6:.1f}" height="{14 * u - 1.6:.1f}" fill="{P["groups"]["band"]}" stroke="none"/>')
        if lab:
            lines = lab.split("\n"); sym = shp in SYMBOL_SHAPES
            for j, ln in enumerate(lines):
                tb = mk.text_box(ln, 1, "upright"); k2 = u / 16
                if sym: base = nd["cy"] - nd["h"] / 2 + 40 + 4 + LINE * j + 18
                elif shp == 9: base = nd["cy"] - nd["h"] / 2 + 14 + (nd["h"] - 14) / 2 - LINE * (len(lines) - 1) / 2 + LINE * j + 7
                else: base = nd["cy"] - LINE * (len(lines) - 1) / 2 + LINE * j + 7
                out.append(mk.render_items(tb, u, X(nd["cx"]) - tb.w * k2 / 2, Y(base), ink, weight=sw))
        if marks: out.append(f'<text x="{X(nd["cx"]):.1f}" y="{Y(nd["cy"]-nd["h"]/2)-3:.1f}" font-size="9" font-family="DejaVu Sans" fill="#999" text-anchor="middle">{i}</text>')
    return "".join(out)

# ------------------------------------------------------------------ fallback text and generated description (0 B)
def fallback_text(g, name=None):
    e = g.eff(); nm = TEMPLATES.get(g.tmpl,{"name":"diagram"})["name"] if g.tmpl else "diagram"
    lines = ['%s%s: %d nodes, %d edges' % (nm, ' "%s"' % g.title if g.title else "", len(g.nodes), len(g.edges))]
    for i, n in enumerate(g.nodes): lines.append("[%d] %s (%s)" % (i + 1, (n.get("label") or "").replace("\n", " ") or "-", SHAPES[g.node_shape(i)]))
    for ed in g.edges: lines.append("%d -> %d%s" % (ed["a"] + 1, ed["b"] + 1, (" : " + ed["label"]) if ed.get("label") else ""))
    return "\n".join(lines)
def describe(g, G=None):
    """generated description for assistive tech (Section I): from the node/edge data only, 0 B on the wire"""
    nm = (TEMPLATES.get(g.tmpl,{"name":"diagram"})["name"] if g.tmpl else "diagram"); lab = lambda i: (g.nodes[i].get("label") or "unlabeled %s" % SHAPES[g.node_shape(i)]).replace("\n", " ")
    n = len(g.nodes); m = len(g.edges); s = ["%s%s with %d %s and %d %s." % (nm[0].upper() + nm[1:], ' titled "%s"' % g.title if g.title else "", n, "node" if n == 1 else "nodes", m, "connection" if m == 1 else "connections")]
    ind = [0] * n; outd = [0] * n
    for ed in g.edges:
        if ed["a"] != ed["b"]: outd[ed["a"]] += 1; ind[ed["b"]] += 1
    srcs = [i for i in range(n) if ind[i] == 0]; sinks = [i for i in range(n) if outd[i] == 0]
    if g.eff()["algo"] == 1:
        ch = {}
        for ed in g.edges: ch.setdefault(ed["a"], []).append(ed["b"])
        if srcs: s.append("Top level: " + ", ".join(lab(i) for i in srcs) + ".")
        for v in range(n):
            if v in ch: s.append("%s has %d %s: %s." % (lab(v), len(ch[v]), "direct report" if len(ch[v]) == 1 else "direct reports", ", ".join(lab(c) for c in ch[v])))
        return " ".join(s)
    if srcs and g.eff()["algo"] in (0,): s.append("Starts at " + ", ".join("'%s'" % lab(i) for i in srcs) + ".")
    if sinks and g.eff()["algo"] in (0,): s.append("Ends at " + ", ".join("'%s'" % lab(i) for i in sinks) + ".")
    for v in range(n):
        outs = [ed for ed in g.edges if ed["a"] == v and ed["b"] != v]
        if len(outs) >= 2 or g.node_shape(v) == 2: s.append("'%s' branches: " % lab(v) + "; ".join(("%s: " % ed["label"] if ed.get("label") else "") + "to '%s'" % lab(ed["b"]) for ed in outs) + ".")
    if m <= 14 and g.eff()["algo"] != 4:
        s.append("Connections: " + "; ".join("'%s' to '%s'%s" % (lab(ed["a"]), lab(ed["b"]), (" (%s)" % ed["label"]) if ed.get("label") else "") for ed in g.edges) + ".")
    elif g.eff()["algo"] == 4:
        hub = lab(0) if g.hub else None
        s.append(("Hub '%s' connected to " % hub + ", ".join("'%s'" % lab(i) for i in range(1, n)) + ".") if hub else "Ring of " + ", ".join("'%s'" % lab(i) for i in range(n)) + ".")
    if G is not None and G.get("reversed"): s.append("Contains %d loop%s." % (len(G["reversed"]), "" if len(G["reversed"]) == 1 else "s"))
    return " ".join(s)
