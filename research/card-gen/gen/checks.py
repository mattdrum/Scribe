"""Machine audit for SCRIBE V1 cards (checks.py v2).

Structural audits on DECODED documents — catches the failure classes that cost fix rounds in
benchmark rounds 1-2 without any vision pass:

- state_hygiene : effective stroke width / tsize at every TEXT/TABLE op. A motif line drawn with
                  width=12 leaks into later text (glyphs stroke at current width, render.py L958)
                  and table grids — the round-2 n7/n8 smear. Tables without explicit size= inherit
                  DEFAULT_STATE tsize=20 — the round-2 overflow.
- table_fit     : every cell string measured with hershey.place() against its column width at the
                  effective font/tsize of the TABLE op (catches R1's header-list footgun residue too).
- edges         : shape/text/table bboxes must sit >=8 px inside the canvas; canvas size is read
                  from the decoded doc, never assumed.
- overlap       : partial intersection between a TABLE/TEXT bbox and a filled panel shape — the
                  round-2 n3 table-over-waterfall collision.
- dims          : every XOP-64 payload must fully decode (P1 desync) and be preceded by M3_DRAW (P2).

Usage:
  .venv-scribe/bin/python research/card-gen/gen/checks.py            # audit gen/out/*.sbrd
  .venv-scribe/bin/python research/card-gen/gen/checks.py a.sbrd ... # audit specific files
Exit code 0 = all pass, 1 = failures. `audit_doc(data)` is importable for generator loops.

The legacy class B/C interaction checks (forms/TPLREF/links/pages/animation) remain at the bottom,
run via: .venv-scribe/bin/python research/card-gen/gen/checks.py --interactions
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from scribe.format import DEFAULT_STATE, decode
from scribe import hershey
# Affine helpers MUST match scribe/render.py (mul/apply/IDENT at L18-28): column vectors,
# M = a*b applies b first. Importing keeps checks and renderer from drifting apart.
from scribe.render import mul as _mmul, apply as _mapply, IDENT as _MIDENT

STATE_OPS = {"FILL": "fill", "STROKE": "stroke", "WIDTH": "width", "FONT": "font",
             "TSIZE": "tsize", "TALIGN": "talign", "TCOLOR": "tcolor", "DASH": "dash",
             "CAPJOIN": "capjoin", "SHIFT": "shift", "ALPHA": "alpha"}

# Transform ops (render.py L1195-1205). Content inside group(translate/rotate/scale) only has
# meaning in canvas space after the transform is applied — auditing raw coordinates both produced
# false edge flags and hid real collisions (blind-test b4/b6/b8; see BLIND_TEST.md §4).
XFORM_OPS = {"TRANSLATE", "SCALE", "ROTATE", "MATRIX"}


def _tbb(m, pts):
    """Axis-aligned canvas-space bbox of local points under matrix m."""
    tp = [_mapply(m, p) for p in pts]
    xs = [p[0] for p in tp]; ys = [p[1] for p in tp]
    return (min(xs), min(ys), max(xs), max(ys))


def _circle_pts(cx, cy, r, n=16):
    import math as _m
    return [(cx + r * _m.cos(2 * _m.pi * i / n), cy + r * _m.sin(2 * _m.pi * i / n)) for i in range(n)]


def _ellipse_pts(cx, cy, rx, ry, n=16):
    import math as _m
    return [(cx + rx * _m.cos(2 * _m.pi * i / n), cy + ry * _m.sin(2 * _m.pi * i / n)) for i in range(n)]

MARGIN = 8          # required px from every canvas edge
TEXT_WIDTH_FAIL = 10   # stream WIDTH units (half-px): >=5px glyph stroke = motif-level smear
TEXT_WIDTH_WARN = 4    # >2px glyph stroke: chunky, should be reset for body text
TABLE_TSIZE_WARN = 14
SMALL_DECO_AREA = 900  # px^2 — sub-margin distance on small decorations is a warning, not a failure


def _bbox_intersect(a, b):
    ax0, ay0, ax1, ay1 = a; bx0, by0, bx1, by1 = b
    ix = max(0.0, min(ax1, bx1) - max(ax0, bx0))
    iy = max(0.0, min(ay1, by1) - max(ay0, by0))
    return ix * iy


def _text_w(s, font_id, tsize):
    if not s:
        return 0.0
    _, w = hershey.place(font_id, str(s), 0, 0, tsize, 0)
    return float(w)


def audit_doc(data):
    """Audit one encoded .sbrd document (bytes). Returns {'failures': [...], 'warnings': [...]}."""
    d = decode(data)
    fails, warns = [], []

    # canvas size from the doc itself
    W = H = None
    for c in d:
        if getattr(c, "w", None) and getattr(c, "h", None):
            W, H = int(c.w), int(c.h)
            break
    if not (W and H):
        return {"failures": ["cannot determine canvas size from doc"], "warnings": []}

    st = dict(DEFAULT_STATE)
    shapes = []   # (kind, bbox, filled?) for panel/shape ops — bboxes in CANVAS space
    tables = []   # (bbox, op_index)
    texts = []    # (bbox, center, op_index)
    m3_draw_seen = False
    op_i = 0
    m = _MIDENT       # cumulative group transform (render.py st["m"])
    mt_stack = []     # PUSH/POP stack

    for c in d:
        if getattr(c, "type", None) not in ("D",):
            continue
        for op in (c.ops or []):
            name = op[0]
            if name in STATE_OPS:
                st[STATE_OPS[name]] = op[1]
            elif name == "PUSH":
                mt_stack.append(m)
            elif name == "POP":
                if mt_stack:
                    m = mt_stack.pop()
            elif name == "TRANSLATE":
                # render.py L1027-1028 (a = op[1:]) + L1195-1205, same composition order
                m = _mmul(m, (1, 0, 0, 1, op[1], op[2]))
            elif name == "SCALE":
                m = _mmul(m, (op[1] / 256, 0, 0, op[2] / 256, 0, 0))
            elif name == "ROTATE":
                import math as _math
                t = op[1] / 1024 * 2 * _math.pi
                cc, ss = _math.cos(t), _math.sin(t)
                m = _mmul(m, (cc, ss, -ss, cc, 0, 0))
            elif name == "MATRIX":
                a = op[1:]
                m = _mmul(m, (a[0] / 1024, a[1] / 1024, a[2] / 1024, a[3] / 1024, a[4], a[5]))
            # OBJ/OBJ_END: animation-driven pivot transform (render.py L1216-1237); static audit
            # uses base position — positional tracks are out of scope for a single-frame check.
            elif name == "M3_DRAW":
                m3_draw_seen = True
            elif name == "XOP" and len(op) > 1 and op[1] == 64:
                from scribe import dims as _dims
                try:
                    items = _dims.decode_items(op[2])
                    if not m3_draw_seen:
                        fails.append(f"dims XOP-64 at op {op_i} has no preceding M3_DRAW (renders blank, GAPS P2)")
                    if any(i and i[0] == "STOP" for i in items):
                        fails.append(f"dims XOP-64 at op {op_i} desyncs mid-stream — malformed item "
                                     f"(e.g. 2-tuple offset); receiver stops at unknown kind (GAPS P1)")
                except Exception as e:  # undecodable payload
                    fails.append(f"dims XOP-64 at op {op_i} does not decode ({e!r}) — malformed item? (GAPS P1)")
            elif name == "RECT":
                _n, (x, y), w, h = op
                filled = st["fill"] != 0
                bb = _tbb(m, [(x, y), (x + w, y), (x, y + h), (x + w, y + h)])
                shapes.append(("rect", bb, filled))
            elif name == "RRECT":
                _n, (x, y), w, h, _r = op
                filled = st["fill"] != 0
                bb = _tbb(m, [(x, y), (x + w, y), (x, y + h), (x + w, y + h)])
                shapes.append(("rrect", bb, filled))
            elif name == "CIRCLE":
                _n, (cx, cy), r = op
                filled = st["fill"] != 0
                shapes.append(("circle", _tbb(m, _circle_pts(cx, cy, r)), filled))
            elif name == "ELLIPSE":
                _n, (cx, cy), rx, ry = op
                filled = st["fill"] != 0
                shapes.append(("ellipse", _tbb(m, _ellipse_pts(cx, cy, rx, ry)), filled))
            elif name in ("POLYLINE", "POLYGON"):
                pts = [p for p in op[1] if isinstance(p, (tuple, list))]
                if pts:
                    shapes.append((name.lower(), _tbb(m, [(p[0], p[1]) for p in pts]), st["fill"] != 0))
            elif name == "TABLE":
                (x, y), (flags, colw, rowh, cells) = op[1], op[2]
                tw, th = sum(colw), rowh * len(cells)
                # NOTE: cell-fit below measures at unit scale — a scaled group would need the
                # effective tsize multiplied by mscale(m); no such card exists in the corpus yet.
                tables.append((_tbb(m, [(x, y), (x + tw, y), (x, y + th), (x + tw, y + th)]), op_i))
                # state hygiene at the table: glyph/grid stroke width and tsize
                if st["width"] >= TEXT_WIDTH_FAIL:
                    fails.append(f"TABLE at ({x},{y}) inherits WIDTH={st['width']} (stream) — "
                                 f"motif stroke leaks into grid/text; reset style(width=1..2) before it")
                elif st["width"] > TEXT_WIDTH_WARN:
                    warns.append(f"TABLE at ({x},{y}) inherits WIDTH={st['width']} — chunky grid strokes; "
                                 f"reset style(width=1..2) before it")
                if st["tsize"] > TABLE_TSIZE_WARN:
                    warns.append(f"TABLE at ({x},{y}) uses tsize={st['tsize']} — pass explicit size=")
                # cell fit vs column widths at the effective font/tsize
                for ri, row in enumerate(cells):
                    for ci, cell in enumerate(row):
                        if ci >= len(colw) or not isinstance(cell, str):
                            continue
                        cw = _text_w(cell, st["font"], st["tsize"])
                        if cw > colw[ci]:
                            fails.append(f"TABLE at ({x},{y}) cell r{ri}c{ci} {cell!r}: text "
                                         f"{cw:.0f}px overflows column {colw[ci]}px (tsize={st['tsize']}, font={st['font']})")
                        elif cw > colw[ci] - 3:
                            warns.append(f"TABLE at ({x},{y}) cell r{ri}c{ci} {cell!r}: text "
                                         f"{cw:.0f}px nearly fills column {colw[ci]}px (tight)")
            elif name == "TEXT":
                (x, y), s = op[1], op[2]
                if st["width"] >= TEXT_WIDTH_FAIL:
                    fails.append(f"TEXT at ({x},{y}) {s[:18]!r} inherits WIDTH={st['width']} — "
                                 f"glyphs stroke at current width (smear); reset style(width=1..2) before it")
                elif st["width"] > TEXT_WIDTH_WARN:
                    warns.append(f"TEXT at ({x},{y}) {s[:18]!r} inherits WIDTH={st['width']} — chunky glyphs; "
                                 f"reset style(width=1..2) before it")
                tw = _text_w(s, st["font"], st["tsize"])
                th = max(st["tsize"] * 0.75, 4)
                # x is the LEFT edge for align=l, CENTER for c, RIGHT for r (TALIGN state)
                if st.get("talign") == 1:
                    lx, rx = x - tw / 2, x + tw / 2
                elif st.get("talign") == 2:
                    lx, rx = x - tw, x
                else:
                    lx, rx = x, x + tw
                # canvas-space bbox via the group transform (corner transform is conservative for
                # rotated text — slightly overestimates, which errs toward flagging)
                bb = _tbb(m, [(lx, y - th * 0.8), (rx, y - th * 0.8), (lx, y + th * 0.2), (rx, y + th * 0.2)])
                ctr = _mapply(m, ((lx + rx) / 2, y))
                texts.append((bb, ctr, op_i))
            elif name == "ARC":
                _n, (cx, cy), r = op[0], op[1], op[2]
                shapes.append(("arc", _tbb(m, _circle_pts(cx, cy, r)), st["fill"] != 0))
            op_i += 1

    # edges: content (tables/texts) must sit >=MARGIN px inside; shapes may bleed along an axis only
    # if they span it fully (full-width bands, full-height sidebars); near-full-canvas rects are
    # backgrounds and exempt. Canvas size comes from the decoded doc, never assumed.
    def check_edges(kind, bbox, is_content=True):
        x0, y0, x1, y1 = bbox
        if x1 > W or y1 > H or x0 < 0 or y0 < 0:
            fails.append(f"{kind} bbox {tuple(round(v) for v in bbox)} is outside the {W}x{H} canvas")
            return
        area = max(1.0, (x1 - x0) * (y1 - y0))
        if not is_content and area >= 0.90 * W * H:
            return  # full-bleed background
        span_x = (x1 - x0) >= 0.995 * W
        span_y = (y1 - y0) >= 0.995 * H
        if is_content:
            for edge, dist in (("left", x0), ("top", y0), ("right", W - x1), ("bottom", H - y1)):
                if dist < MARGIN:
                    fails.append(f"{kind} bbox {tuple(round(v) for v in bbox)} is {round(dist, 1)}px "
                                 f"from the {edge} edge (<{MARGIN})")
        else:
            for edge, dist, spans in (("left", x0, span_x), ("right", W - x1, span_x),
                                      ("top", y0, span_y), ("bottom", H - y1, span_y)):
                if dist < MARGIN and not spans:
                    msg = (f"{kind} bbox {tuple(round(v) for v in bbox)} is {round(dist, 1)}px "
                           f"from the {edge} edge (<{MARGIN}) without spanning that axis")
                    (warns if area < SMALL_DECO_AREA else fails).append(msg)

    for kind, bb, _f in shapes:
        check_edges(kind, bb, is_content=False)
    for (bb, i) in tables:
        check_edges(f"TABLE@op{i}", bb)
    for (bb, ctr, i) in texts:
        check_edges(f"TEXT@op{i}", bb)

    # overlap: table vs filled panel shapes — flag partial intersection only; ignore tiny decorative
    # dots (<25 px^2) and trivial grazes (<16 px^2 of intersection)
    for (tbb, ti) in tables:
        tab_area = max(1.0, (tbb[2] - tbb[0]) * (tbb[3] - tbb[1]))
        for kind, sbb, filled in shapes:
            if not filled or kind in ("arc", "polyline"):
                continue
            s_area = max(1.0, (sbb[2] - sbb[0]) * (sbb[3] - sbb[1]))
            inter = _bbox_intersect(tbb, sbb)
            if s_area < 25 or inter < 16:
                continue
            if 0 < inter < 0.95 * tab_area:   # full containment = deliberate panel behind table
                fails.append(f"TABLE@op{ti} bbox {tuple(round(v) for v in tbb)} partially overlaps "
                             f"filled {kind} {tuple(round(v) for v in sbb)} ({inter:.0f}px^2)")
    # text vs filled shapes: center outside but bboxes intersect = collision (center inside = label on panel, fine)
    for (tbb, ctr, ti) in texts:
        for kind, sbb, filled in shapes:
            if not filled or kind == "arc":
                continue
            if max(1.0, (sbb[2] - sbb[0]) * (sbb[3] - sbb[1])) < 25:
                continue
            if _bbox_intersect(tbb, sbb) > 0 and not (sbb[0] <= ctr[0] <= sbb[2] and sbb[1] <= ctr[1] <= sbb[3]):
                warns.append(f"TEXT@op{ti} bbox {tuple(round(v) for v in tbb)} crosses filled {kind} "
                             f"{tuple(round(v) for v in sbb)} (center outside)")

    return {"failures": fails, "warnings": warns}


def audit_files(paths):
    report = {}
    n_fail = 0
    for p in sorted(paths):
        with open(p, "rb") as f:
            data = f.read()
        r = audit_doc(data)
        report[os.path.basename(p)] = {"bytes": len(data), **r}
        if r["failures"]:
            n_fail += 1
    return report, n_fail


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--interactions" in args:
        run_interactions()
        sys.exit(0)
    if not args:
        here = os.path.dirname(os.path.abspath(__file__))
        args = glob.glob(os.path.join(here, "out", "*.sbrd"))
    report, n_fail = audit_files(args)
    print(json.dumps(report, indent=1))
    bad = [k for k, v in report.items() if v["failures"]]
    print(f"\n{len(report)} files audited: {len(report) - len(bad)} clean, {len(bad)} with failures")
    sys.exit(1 if n_fail else 0)


# ---------------------------------------------------------------- legacy interaction checks
def run_interactions():
    """Class B/C functional evidence (forms/TPLREF/links/pages/animation) from round-1 cards."""
    import os as _os, sys as _sys
    _sys.path.insert(0, _os.path.dirname(os.path.abspath(__file__)))
    from scribe.format import encode, as_file
    from scribe.render import render_png
    from scribe import forms, templates
    from cards import CARDS

    out = {"forms": {}, "tplref": {}, "links": {}, "pages": {}, "animation": {}}
    for pid in ("b2", "b3", "b5", "c3"):
        doc = CARDS[pid]()
        data = as_file(encode(doc))
        d2 = decode(data)
        recs = [forms.from_chunk(c) for c in d2 if getattr(c, "ext_id", None) == forms.EXT_ID]
        r0 = recs[0]
        out["forms"][pid] = {"form": r0.form, "n_values": len(r0.values),
                             "sample": {k: v for k, v in list(r0.values.items())[:3]}, "box": r0.box}
    for pid in ("c1", "c6"):
        doc = CARDS[pid]()
        data = as_file(encode(doc))
        refs = [c for c in decode(data) if getattr(c, "ext_id", None) == 67]
        out["tplref"][pid] = {"n_ext67": len(refs), "bytes": len(data)}
    for pid in ("c4", "c7"):
        doc = CARDS[pid]()
        info = {}
        render_png(decode(as_file(encode(doc))), info=info)
        out["links"][pid] = {"n_links": len(info.get("links", [])),
                             "targets": [l if isinstance(l, str) else getattr(l, "target", l) for l in info.get("links", [])][:4]}
    doc = CARDS["c5"]()
    info = {}
    render_png(decode(as_file(encode(doc))), info=info)
    out["pages"]["c5"] = {"n_pages": info.get("pages")}
    for pid in ("c5", "c8"):
        doc = CARDS[pid]()
        info = {}
        render_png(decode(as_file(encode(doc))), info=info)
        out["animation"][pid] = {"incomplete": info.get("incomplete"), "warnings": info.get("warnings", [])[:3]}
    print(json.dumps(out, indent=1, default=str))
