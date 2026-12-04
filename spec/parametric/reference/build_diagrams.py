#!/usr/bin/env python3
"""ADR 0017 sections H and I: diagram-index.svg/png, diagram-vectors.json, access-vectors.json, graph-costs.json, index-diagrams.json."""
import json, sys, io, textwrap
from pathlib import Path
import numpy as np
from PIL import Image
HERE = Path(__file__).parent; sys.path.insert(0, str(HERE))
import graphkit as gk, diagramcorpus as dc, accesskit as ak, mathkit as mk, mathcorpus as mc
from svgkit import *
import cairosvg
INK = "#1b2430"; BLUE = "#2a6fdb"; GREY = "#8a94a6"; RED = "#d9534f"; AMB = "#e0a030"; GRN = "#2e9d6a"
W = 2400; MX = 40
costs = {e[0]: dc.cost(e[0]) for e in dc.EXAMPLES}
vec = dc.vectors(); pavv = dc.pav_vectors()
descs = {e[0]: gk.describe(e[2], gk.layout(e[2])) for e in dc.EXAMPLES}
CHART = dict(kind="line", title="Net check-ins per week", xlabel="week", ylabel="check-ins", series=[("2026", [12, 15, 14, 18, 22, 21, 25, 24])], x0=1, dx=1, dp=0)
chart_desc = ak.describe_chart(CHART)
(HERE / "diagram-vectors.json").write_text(json.dumps(dict(
    note="ADR 0017 section H conformance vectors. payload = the GRAPH op body (hex); geometry = integer FU: nodes [cx, cy, w, h], routes (polyline points), label anchors, bounds; description = generated text (Section I). pav = the isotonic-fit helper vectors.",
    constants=dict(GAPX=gk.GAPX, GAPY=gk.GAPY, PAD=gk.PAD, LINE=gk.LINE, DUMMY_GAP=gk.DUMMY_GAP, SIN64=gk.SIN64, COS64=gk.COS64), pav=pavv, vectors=vec), indent=0, ensure_ascii=False))
okc = ak.OKABE_ITO
acc = dict(
    switches={str(k): dict(name=v[0], values=v[1], default=v[2]) for k, v in ak.SWITCHES.items()}, roles={str(k): v for k, v in ak.ROLES.items()},
    alt_op=[dict(text=t, role=r, order=o, hex=ak.alt_op(t, r, o).hex(), bytes=len(ak.alt_op(t, r, o))) for t, r, o in (("", 4, None), ("Dipole, 10 m", 0, None), ("Dipole, 10 m", 3, 2), ("", 0, 1))],
    reading_order=dict(elems=[[0, None, 0], [1, 1, 0], [2, None, 4], [3, 0, 0], [4, None, 0]], result=ak.reading_order([(0, None, 0), (1, 1, 0), (2, None, 4), (3, 0, 0), (4, None, 0)])),
    chart_description=dict(dataset=CHART, text=chart_desc),
    math_spoken=[dict(id=e, latex=mc.EXD[e][4], text=mk.say(mc.parsed(e)[0])) for e in ("friis", "dipole468", "ohm", "radar", "smith", "quad")],
    diagram_descriptions=descs,
    palettes=dict(okabe_ito=okc, default_series=ak.DEFAULT_SERIES, high_contrast_series=ak.HC_SERIES,
                  deuteranopia_delta=dict(default_green_red=round(ak.delta(ak.simulate("#2e9d6a"), ak.simulate("#d9534f")), 1), okabe_blue_vermillion=round(ak.delta(ak.simulate("#0072B2"), ak.simulate("#D55E00")), 1)),
                  contrast_on_white=dict(default_ink=round(ak.contrast("#1b2430", "#ffffff"), 2), default_series_min=round(min(ak.contrast(c, "#ffffff") for c in ak.DEFAULT_SERIES[:6]), 2), okabe_min=round(min(ak.contrast(c, "#ffffff") for c in okc[1:] if c != "#F0E442"), 2))))
(HERE / "access-vectors.json").write_text(json.dumps(acc, indent=1, ensure_ascii=False))
(HERE / "graph-costs.json").write_text(json.dumps([costs[k] for k in costs], indent=1))
index = [dict(file="diagram-index.svg", section="diagram", id=e[0], name=e[1], template=gk.TEMPLATES[e[2].tmpl]["name"], nodes=costs[e[0]]["nodes"], edges=costs[e[0]]["edges"], payload_bytes=costs[e[0]]["payload_bytes"], hand_drawn_bytes=costs[e[0]]["hand_bytes"]) for e in dc.EXAMPLES]
(HERE / "index-diagrams.json").write_text(json.dumps(index, indent=1, ensure_ascii=False))

def card(x, y, w, h, fill="#f7f9fc", stroke="#d5dce6", r=10): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}"/>'
def h2(x, y, s, sub=""): return text(x, y, s, 26, INK, weight="bold") + (text(x, y + 24, sub, 14, "#55616f") if sub else "")
def fitdraw(g, G, x, y, maxw, maxh, umax=1.0, pal="default", **kw):
    u = min(umax, maxw / G["W"], maxh / G["H"]); return gk.draw_graph(g, G, u, x + (maxw - G["W"] * u) / 2, y + (maxh - G["H"] * u) / 2, pal, **kw), G["H"] * u
body = []; y = 0
body.append(f'<rect width="{W}" height="104" fill="#14202e"/>')
body.append(text(MX, 46, "ADR 0017 · Sections H and I · Diagrams and flowcharts: the GRAPH op (6E) with exact layouts · Accessibility: ALT (6F), roles, reading order, palettes", 28, "#fff", weight="bold"))
body.append(text(MX, 80, f"parameters not pictures · 0 B default · deterministic integer layout (layered, tree, grid, circle, explicit) · {len(gk.SHAPES)} node shapes · ADR 0016 line styles and markers on edges · {len(vec)} conformance vectors · node/edge text fallback", 15, "#b9c6d6"))
y = 134
body.append(h2(MX, y, "1 · The six templates, laid out by the reference algorithms (each card is real engine output)", "bytes: GRAPH op (opcode + length + payload + 2 B anchor) vs the node/edge text fallback vs the same drawing as ordinary POLYLINE and TEXT ops. Labels cost the same either way; GRAPH removes the geometry and keeps the diagram editable.")); y += 62
cw = (W - 2 * MX - 20) // 2; order = [("flow", "ics"), ("net", "station"), ("chain", "state")]; DH = [520, 440, 230]
for ri_, row in enumerate(order):
    dh = DH[ri_]; ch = 36 + dh + 78
    for i, eid in enumerate(row):
        e = next(x for x in dc.EXAMPLES if x[0] == eid); g = e[2]; G = gk.layout(g); c = costs[eid]; x = MX + i * (cw + 20)
        body.append(card(x, y, cw, ch)); body.append(text(x + 14, y + 24, e[1], 16, INK, weight="bold"))
        body.append(text(x + cw - 14, y + 24, f"{c['nodes']} nodes · {c['edges']} edges · {gk.ALGOS[G['algo']]} {gk.DIRS[g.eff()['dir']]}", 12.5, "#55616f", "end"))
        s, hh = fitdraw(g, G, x + 14, y + 36, cw - 28, dh); body.append(s)
        yy = y + 36 + dh + 18
        body.append(text(x + 14, yy, f"GRAPH op {c['op_bytes']} B (payload {c['payload_bytes']}) · text fallback {c['text_bytes']} B · hand-drawn polylines {c['hand_bytes']:,} B  ({c['hand_bytes'] / c['op_bytes']:.1f}× larger)", 13, "#33414f", weight="bold"))
        for j, ln in enumerate(textwrap.wrap("generated description (0 B): " + descs[eid], 190)[:3]): body.append(text(x + 14, yy + 20 + j * 16, ln, 12, "#55616f"))
    y += ch + 14
y += 24
# ----------------------------------------------------------------------------- layouts
body.append(h2(MX, y, "2 · One graph, every layout algorithm (same seven nodes and eight edges)", "layered: cycle removal, longest-path layers, dummy nodes, barycentre sweeps, isotonic (PAV) coordinates · tree: subtree slots · grid: row- or column-major · circle: 64-step integer table · explicit: pinned positions")); y += 62
panels = [("layered TB", dict(algo=0, dir=0)), ("layered LR", dict(algo=0, dir=1)), ("layered BT", dict(algo=0, dir=2)), ("layered TB, straight edges", dict(algo=0, dir=0, route=1)),
          ("tree TB (extra edges are cross links)", dict(algo=1)), ("grid, 3 columns", dict(algo=2, cols=3)), ("circle", dict(algo=4)), ("circle with hub (node 0 in the centre)", dict(algo=4, hub=True))]
pw = (W - 2 * MX - 3 * 16) // 4; ph = 300
for i, (lab, kw) in enumerate(panels):
    g = dc.DEMO(**kw); G = gk.layout(g); x = MX + (i % 4) * (pw + 16); yy = y + (i // 4) * (ph + 16)
    body.append(card(x, yy, pw, ph)); body.append(text(x + 12, yy + 22, lab, 14, INK, weight="bold"))
    s, hh = fitdraw(g, G, x + 10, yy + 32, pw - 20, ph - 70, 1.3); body.append(s)
    body.append(text(x + 12, yy + ph - 12, f"{G['W']} × {G['H']} FU" + (f" · {G['crossings']} crossings · {G['layers']} layers" if G["crossings"] is not None else ""), 12, "#55616f"))
y += 2 * (ph + 16) + 20
# explicit
body.append(card(MX, y, W - 2 * MX, 250))
body.append(text(MX + 12, y + 22, "explicit positions: A, B, C pinned (centres in units of 4 FU), D unpinned and placed by the grid rule beneath them; orthogonal routes use one elbow", 14, INK, weight="bold"))
g = gk.Graph(0, [dict(label="A", pos=(0, 0)), dict(label="B", pos=(40, 0)), dict(label="C", pos=(20, 25)), dict(label="D")], [dc.E(0, 1), dc.E(0, 2), dc.E(1, 2), dc.E(2, 3)], algo=3); G = gk.layout(g)
s, hh = fitdraw(g, G, MX + 20, y + 34, 560, 200, 0.8); body.append(s)
g2 = gk.Graph(0, [dict(label="A", pos=(0, 0)), dict(label="B", pos=(30, 20))], [dc.E(0, 1)], algo=3, route=0); G2 = gk.layout(g2); s, hh = fitdraw(g2, G2, MX + 640, y + 34, 360, 200, 0.8); body.append(s)
g3 = gk.Graph(0, [dict(label="A", pos=(0, 0)), dict(label="B", pos=(30, 20))], [dc.E(0, 1)], algo=3, route=2); G3 = gk.layout(g3); s, hh = fitdraw(g3, G3, MX + 1040, y + 34, 360, 200, 0.8); body.append(s)
body.append(text(MX + 1440, y + 70, "route 0 orthogonal · 1 straight · 2 curved (Bézier with", 13, "#33414f")); body.append(text(MX + 1440, y + 88, "tangents along the layer axis)", 13, "#33414f"))
body.append(text(MX + 1440, y + 120, "mixed pinned and free nodes: the free ones are laid out", 13, "#33414f")); body.append(text(MX + 1440, y + 138, "as a grid below the pinned bounding box", 13, "#33414f"))
y += 250 + 40
# ----------------------------------------------------------------------------- Sugiyama walkthrough
body.append(h2(MX, y, "3 · Layered layout, step by step (flowchart example)", "1 cycle removal (DFS in index order reverses back edges: dashed grey)  2 longest-path layers  3 dummy nodes for long edges  4 eight barycentre sweeps, keep the fewest crossings  5 PAV coordinates  6 ports and orthogonal routes")); y += 62
e = next(x for x in dc.EXAMPLES if x[0] == "flow"); g = e[2]; G = gk.layout(g); u = min(0.95, 720 / G["W"], 590 / G["H"]); ox = MX + 60; oy = y + 10
body.append(card(MX, y, W - 2 * MX, 650))
L = gk.layered([(nd["w"], nd["h"]) for nd in G["nodes"]], [(ed["a"], ed["b"]) for ed in g.edges], False, 24, 40)
for l in range(L["nlayers"]):
    top = L["Y"][l] - L["Bl"][l] // 2 - 20 + 12 - 12; hgt = L["Bl"][l] + 40
    body.append(f'<rect x="{ox-50}" y="{oy+12*u+ (L["Y"][l]-L["Bl"][l]/2)*u - 8:.1f}" width="{G["W"]*u+100:.1f}" height="{L["Bl"][l]*u+16:.1f}" fill="{"#eef3fa" if l % 2 == 0 else "#f9fbfd"}" stroke="#d5dce6" stroke-dasharray="3 4"/>')
    body.append(text(ox - 44, oy + (L["Y"][l] + 12) * u + 5, f"layer {l}", 13, "#55616f"))
body.append(gk.draw_graph(g, G, u, ox, oy + 12 * u * 0, "default"))
tx = MX + 900; ty = y + 40
steps = [("input", "nodes in op order; real node size = text width + 2 × 10 FU padding (decision ×3/2, symbols 40 × 40 + label)"), ("1 cycles", "DFS from node 0, 1, 2 … following edges in edge order; an edge into a node still on the stack is reversed: here %s" % ", ".join("%d→%d" % (g.edges[k]["a"] + 1, g.edges[k]["b"] + 1) for k in G["reversed"])),
         ("2 layers", "layer(v) = 0 for sources, else max over predecessors + 1: %d layers" % G["layers"]), ("3 dummies", "an edge spanning k > 1 layers becomes a chain of k − 1 zero-width dummy nodes (gap 16 FU)"),
         ("4 order", "layer 0 by node index; then 8 sweeps (down, up, …): key = (⌊1000·Σpos/n⌋, pos, id); keep the order with the fewest pairwise crossings (ties: earliest): %d crossings" % G["crossings"]),
         ("5 coordinates", "pack left to right with spacing (a₁+a₂)/2 + 24 FU; then 8 × (down sweep from upper neighbours, up sweep from lower): desired = ⌊mean neighbour centres⌋, solved exactly by pool-adjacent-violators"),
         ("6 routes", "ports spread along the node edge by order of the other end; a decision node sends its leftmost target out of the left vertex, its rightmost out of the right vertex and the rest out of the bottom vertex; segments run vertical, jog at the mid-gap ⌊(y₁+y₂)/2⌋, vertical; labels sit at the midpoint of the longest segment"),
         ("7 frame", "LR swaps axes, BT and RL mirror; the result is moved so the bounding box starts at (12, 12) FU")]
for i, (k, v) in enumerate(steps):
    body.append(text(tx, ty + 70 * 0 + i * 66, k, 14, BLUE, weight="bold"))
    for j, ln in enumerate(textwrap.wrap(v, 105)[:3]): body.append(text(tx + 110, ty + i * 66 + j * 17, ln, 13, "#33414f"))
y += 650 + 40
# ----------------------------------------------------------------------------- shape registry
body.append(h2(MX, y, "4 · Node shapes 0–31 (a 5-bit field; 31 takes a PRIM kind or a library-11 sticker id as an extra field)", "the drawing fits inside the node box; only the box size (a fixed function of shape and label) enters the layout, so shapes may be drawn with any equivalent outline")); y += 60
cols = 8; cwid = (W - 2 * MX - (cols - 1) * 10) // cols; chh = 128
for i in range(32):
    cx = MX + (i % cols) * (cwid + 10); cy = y + (i // cols) * (chh + 10)
    gg = gk.Graph(0, [dict(label="Label" if i not in (14, 15, 31) else "", shape=i)], []); GG = gk.layout(gg)
    body.append(card(cx, cy, cwid, chh, r=6)); u = min(0.9, (cwid - 20) / GG["W"], 80 / GG["H"])
    body.append(gk.draw_graph(gg, GG, u, cx + (cwid - GG["W"] * u) / 2, cy + 8)); body.append(text(cx + 8, cy + chh - 24, f"{i} · {gk.SHAPES[i]}", 12.5, INK, weight="bold")); body.append(text(cx + 8, cy + chh - 8, "box %d × %d FU" % (GG["nodes"][0]["w"], GG["nodes"][0]["h"]), 11, "#55616f"))
y += 4 * (chh + 10) + 30
# ----------------------------------------------------------------------------- edges
body.append(h2(MX, y, "5 · Edges: ADR 0016 line styles, arrow ends, routes", "an edge is 3 B (from, to, flags); a style id adds 1 B, a marker 1 B, a label 1 B + text; the diagram default style comes from the template or the op")); y += 56
body.append(card(MX, y, W - 2 * MX, 230)); sx = MX + 20
for i, (ls, nm) in enumerate(gk.LSTYLE_NAMES.items()):
    gg = gk.Graph(0, [dict(label="", shape=8), dict(label="", shape=8)], [dict(a=0, b=1, lstyle=ls, ends=0)], algo=0, dir=1, lstyle=ls); GG = gk.layout(gg)
    gg.nodes[0]["label"] = ""; xx = sx + (i % 3) * 400; yy = y + 14 + (i // 3) * 54
    body.append(gk.draw_graph(gg, GG, 0.9, xx, yy)); body.append(text(xx + 160, yy + 28, f"style {ls} · {nm}", 13, "#33414f"))
for i, (ends, nm) in enumerate(((0, "template default (arrow at the target)"), (1, "no arrowheads"), (2, "arrowheads at both ends"), (3, "arrowhead at the source"))):
    pass
x2 = MX + 1260
for i, (ends, nm) in enumerate(((1, "ends 1: none"), (2, "ends 2: both"), (3, "ends 3: source"), (0, "ends 0: template default"))):
    gg = gk.Graph(1, [dict(label="", shape=8), dict(label="", shape=8)], [dict(a=0, b=1, ends=ends)], algo=0, dir=1); GG = gk.layout(gg); yy = y + 14 + i * 40
    body.append(gk.draw_graph(gg, GG, 0.9, x2, yy)); body.append(text(x2 + 160, yy + 24, nm, 13, "#33414f"))
body.append(text(MX + 20, y + 200, "routes: 0 orthogonal (jog at the mid-gap), 1 straight (clipped to the node boxes), 2 curved; a self-loop is a 16 FU box on the right; parallel edges between the same pair fan out along the port order", 13, "#55616f"))
y += 230 + 40
# ----------------------------------------------------------------------------- accessibility
body.append(h2(MX, y, "6 · Section I: accessibility (alt text, roles, reading order, generated descriptions, palettes)", "0 B unless alt text is given; high contrast and the colour-blind-safe palette are viewer switches 20 and 21; switch 22 shows the descriptions as captions")); y += 62
fl = next(x for x in dc.EXAMPLES if x[0] == "flow"); gf = fl[2]; Gf = gk.layout(gf)
pwid = (W - 2 * MX - 3 * 16) // 4; ph = 610
def sim(svg_str):
    png = cairosvg.svg2png(bytestring=svg_str.encode(), scale=1.0); im = np.asarray(Image.open(io.BytesIO(png)).convert("RGB")).astype(float) / 255
    lin = np.where(im <= 0.04045, im / 12.92, ((im + 0.055) / 1.055) ** 2.4); o = np.clip(lin @ np.array(ak.DEUT).T, 0, 1)
    out = np.where(o <= 0.0031308, o * 12.92, 1.055 * o ** (1 / 2.4) - 0.055); return (out * 255).round().astype(np.uint8)
u = min(0.5, (pwid - 24) / Gf["W"]); hh_ = Gf["H"] * u
def one(pal): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{int(Gf["W"]*u)+4}" height="{int(Gf["H"]*u)+4}"><rect width="100%" height="100%" fill="white"/>{gk.draw_graph(gf, Gf, u, 2, 2, pal)}</svg>'
pans = [("default palette", "default", False), ("high contrast (switch 20)", "hc", False), ("colour-blind safe (switch 21)", "cvd", False),
        ("default, seen with deuteranopia", "default", True)]
for i, (lab, pal, dsim) in enumerate(pans):
    x = MX + i * (pwid + 16); body.append(card(x, y, pwid, ph)); body.append(text(x + 10, y + 20, lab[:70], 12.5, INK, weight="bold"))
    if len(lab) > 70: body.append(text(x + 10, y + 36, lab[70:], 12.5, INK, weight="bold"))
    if dsim: body.append(f'<image x="{x + 12}" y="{y + 50}" width="{int(Gf["W"]*u)+4}" height="{int(Gf["H"]*u)+4}" xlink:href="{png_uri(sim(one(pal)))}"/>')
    else: body.append(gk.draw_graph(gf, Gf, u, x + 12, y + 52, pal))
    ys = y + 62 + hh_
    if pal == "default" and not dsim: body.append(text(x + 10, ys + 14, f"yes #2e9d6a / no #d9534f: ΔRGB under deuteranopia {ak.delta(ak.simulate('#2e9d6a'), ak.simulate('#d9534f')):.0f}", 12, "#8a2f2b"))
    if pal == "cvd": body.append(text(x + 10, ys + 14, f"yes #0072B2 / no #D55E00: ΔRGB under deuteranopia {ak.delta(ak.simulate('#0072B2'), ak.simulate('#D55E00')):.0f}, plus a dash", 12, "#1c5d3b"))
    if pal == "hc": body.append(text(x + 10, ys + 14, f"ink on white {ak.contrast('#000000', '#ffffff'):.1f}:1 (default ink {ak.contrast('#1b2430', '#ffffff'):.1f}:1)", 12, "#33414f"))
    if dsim: body.append(text(x + 10, ys + 14, "(Machado 2009 matrix, severity 1.0)", 12, "#55616f"))
# swatches
yy = y + ph - 120
body.append(text(MX + 10, yy, "series colours:", 12.5, INK, weight="bold"))
for j, (nm, cols_) in enumerate((("default", ak.DEFAULT_SERIES), ("Okabe-Ito (switch 21)", ak.OKABE_ITO[1:]), ("high contrast", None))):
    xx = MX + 10 + j * 520; body.append(text(xx, yy + 22, nm, 12, "#33414f"))
    if cols_:
        for k, c in enumerate(cols_): body.append(f'<rect x="{xx + k * 46}" y="{yy + 30}" width="40" height="22" rx="3" fill="{c}"/>' + text(xx + k * 46 + 20, yy + 66, "%d" % (k + 1), 11, "#55616f", "middle"))
    else:
        for k, (dsh, mk_) in enumerate((("", "●"), ("8 4", "■"), ("2 3", "▲"), ("10 3 2 3", "◆"), ("4 4", "✚"), ("14 4", "★"))):
            body.append(f'<path d="M{xx + k * 62} {yy + 41} h50" stroke="#000" stroke-width="3" stroke-dasharray="{dsh}" fill="none"/>' + text(xx + k * 62 + 25, yy + 66, mk_, 12, "#000", "middle"))
y += ph + 20
# descriptions
body.append(card(MX, y, W - 2 * MX, 300)); body.append(text(MX + 14, y + 24, "generated descriptions (0 B on the wire; computed from the data already sent, in the viewer's language and units)", 15, INK, weight="bold"))
items = [("chart (DATASET)", chart_desc), ("diagram: station block diagram", descs["station"]), ("diagram: ICS organization chart", descs["ics"]), ("math: Friis (spoken)", mk.say(mc.parsed("friis")[0])), ("math: radar equation (spoken)", mk.say(mc.parsed("radar")[0]))]
yy = y + 50
for lab, t in items:
    body.append(text(MX + 14, yy, lab, 13, BLUE, weight="bold"))
    for j, ln in enumerate(textwrap.wrap(t, 230)[:2]): body.append(text(MX + 250, yy + j * 16, ln, 12.5, "#33414f"))
    yy += 50
y += 300 + 30
# alt cost + reading order
body.append(card(MX, y, W - 2 * MX, 170)); body.append(text(MX + 14, y + 24, "ALT (6F) costs and reading order", 15, INK, weight="bold"))
rows_ = [("no ALT: role and description come from the element kind (CHART → chart, GRAPH → diagram, MATH → equation, TEXT → text)", "0 B"), ("decorative: ALT, role 4, empty text", f"{len(ak.alt_op('', 4))} B"), ("alt text 'Dipole, 10 m'", f"{len(ak.alt_op('Dipole, 10 m'))} B"), ("alt text + role 3 + explicit order 2", f"{len(ak.alt_op('Dipole, 10 m', 3, 2))} B"),
         ("reading order: draw order, except elements with an order number come first in ascending order; decorative elements are skipped", "example 0,1,·,3,4 with orders (–,1,–,0,–) reads 3, 1, 0, 4")]
for i, (a_, b_) in enumerate(rows_): body.append(text(MX + 14, y + 52 + i * 22, a_, 13, "#33414f")); body.append(text(W - MX - 14, y + 52 + i * 22, b_, 13, INK, "end", "bold"))
y += 170 + 30
svg = svg_doc(W, y, "".join(body)); (HERE / "diagram-index.svg").write_text(svg)
cairosvg.svg2png(bytestring=svg.encode(), write_to=str(HERE / "diagram-index.png"), scale=1.0)
print("diagram-index", W, y, "| vectors", len(vec), "| examples", len(dc.EXAMPLES))
