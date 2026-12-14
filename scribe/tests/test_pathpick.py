"""Compact path forms picked by the air trim keep the drawn geometry exactly."""
from pathlib import Path

import pytest

from scribe import format as F, render
from scribe.airtrim import trim_for_air, _BODY
from test_v02_encoder import rust_core  # noqa: F401

SAMPLES = sorted((Path(__file__).resolve().parents[2] / "samples").rglob("*.sbrd"))
CORPUS = sorted((Path(__file__).resolve().parents[2] / "app/web/examples").rglob("*.sbrd"))


def card(ops, w=64, h=64):
    doc = F.Doc([F.Chunk("D", ops=list(ops))])
    doc.grammar = 2
    doc.canvas = dict(w=w, h=h, bg=0, ops=[])
    return doc


def reflect(cp, ctl):
    return (2 * cp[0] - ctl[0], 2 * cp[1] - ctl[1]) if ctl else cp


def geometry(ops):
    """Absolute segments the renderer draws; chain and smooth forms expanded."""
    out, cp, start, lc, lq = [], None, None, None, None
    for op in ops:
        name, arg = op[0], op[1:] and op[1]
        if name == "SHIFT":
            continue
        if name in _BODY:
            out.append((name, op[:-1], geometry(op[-1])))
        elif name == "P_MOVE":
            cp = start = tuple(arg)
            lc = lq = None
            out.append(("M", cp))
        elif name == "P_CLOSE":
            cp, lc, lq = start, None, None
            out.append(("Z",))
        elif name in ("P_LINE", "P_LINES"):
            for p in ([arg] if name == "P_LINE" else arg):
                cp, lc, lq = tuple(p), None, None
                out.append(("L", cp))
        elif name in ("P_CUBIC", "P_CUBICS", "P_SCUBIC", "P_SCUBICS"):
            for s in ([arg] if name in ("P_CUBIC", "P_SCUBIC") else arg):
                if name.startswith("P_S"):
                    c1, c2, e = reflect(cp, lc), tuple(s[0]), tuple(s[1])
                else:
                    c1, c2, e = map(tuple, s)
                out.append(("C", c1, c2, e))
                cp, lc, lq = e, c2, None
        elif name in ("P_QUAD", "P_QUADS", "P_TQUAD", "P_TQUADS"):
            for s in ([arg] if name in ("P_QUAD", "P_TQUAD") else arg):
                if name.endswith("QUAD") and name.startswith("P_T") or name == "P_TQUADS":
                    c, e = reflect(cp, lq), tuple(s)
                else:
                    c, e = tuple(s[0]), tuple(s[1])
                out.append(("Q", c, e))
                cp, lc, lq = e, None, c
        else:
            if name in ("P_END", "P_CATMULL", "P_CATMULL_CL", "P_BSPLINE", "P_BSPLINE_CL"):
                lc = lq = None
                if name != "P_END":
                    cp = tuple(arg[-1])
            else:
                cp = start = lc = lq = None
            out.append(op)
    return out


def chunks_ops(doc):
    return [ch.ops for ch in doc if ch.type in ("D", "S")]


def pixels(doc):
    surface = render.render_png(doc)
    if surface is not None:
        return surface.get_width(), surface.get_height(), bytes(surface.get_data())


def check(doc, drawn=True):
    plain = F.encode(doc)
    out = F.encode(doc, trim=True)
    assert len(out) <= len(plain)
    strict = F.decode(out, policy="reject")
    before = F.decode(plain)
    assert [geometry(o) for o in chunks_ops(strict)] == [geometry(o) for o in chunks_ops(before)]
    if drawn:
        assert pixels(strict) == pixels(before)
    return len(plain), len(out), strict


def forms(doc):
    return [op[0] for ch in doc if ch.type in ("D", "S") for op in ch.ops]


def test_adjacent_lines_merge_into_one_chain():
    pts = [(10 + 2 * i, 10 + (i % 3)) for i in range(8)]
    ops = [("P_MOVE", (8, 8)), *(("P_LINE", p) for p in pts), ("P_END", 0)]
    plain, out, strict = check(card(ops))
    assert out < plain
    assert forms(strict).count("P_LINES") == 1 and "P_LINE" not in forms(strict)


def test_lone_line_after_move_keeps_the_fused_form():
    ops = [("P_MOVE", (8, 8)), ("P_LINE", (30, 30)), ("P_END", 0)]
    plain, out, strict = check(card(ops))
    assert out == plain and forms(strict) == ["P_MOVE", "P_LINE", "P_END"]


def test_cubics_become_smooth_only_when_the_reflection_matches():
    # second cubic starts with the reflection of the first one's c2; third does not
    ops = [("P_MOVE", (5, 30)),
           ("P_CUBIC", ((10, 5), (20, 5), (25, 30))),
           ("P_CUBIC", ((30, 55), (40, 55), (45, 30))),
           ("P_CUBIC", ((50, 2), (55, 9), (60, 30))),
           ("P_END", 0)]
    plain, out, strict = check(card(ops))
    assert out < plain
    names = forms(strict)
    assert any(n.startswith("P_SCUBIC") for n in names)
    assert sum(len(op[1]) if op[0].endswith("S") else 1 for ch in strict for op in ch.ops if op[0].startswith("P_") and op[0][2:6] in ("CUBI", "SCUB")) == 3


def test_first_cubic_after_move_is_smooth_when_c1_is_the_start():
    ops = [("P_MOVE", (5, 30)), ("P_CUBIC", ((5, 30), (20, 5), (25, 30))), ("P_END", 0)]
    plain, out, strict = check(card(ops))
    assert out < plain and forms(strict)[1] == "P_SCUBIC"


def test_quads_and_tquads():
    ops = [("P_MOVE", (5, 30)),
           ("P_QUAD", ((15, 5), (25, 30))),
           ("P_QUAD", ((35, 55), (45, 30))),   # reflection of (15, 5)... of (15,5) about (25,30)? yes
           ("P_QUAD", ((60, 2), (62, 30))),
           ("P_QUAD", ((50, 50), (40, 60))),
           ("P_END", 0)]
    plain, out, strict = check(card(ops))
    assert out < plain


def test_state_breaks_keep_a_smooth_form_explicit():
    # after a line, a cubic with c1 == cp is smooth; after a catmull the state is unknown
    ops = [("P_MOVE", (5, 30)), ("P_LINE", (10, 30)),
           ("P_CUBIC", ((10, 30), (20, 5), (25, 30))),
           ("P_CATMULL", [(30, 20), (35, 40), (40, 20)]),
           ("P_CUBIC", ((40, 20), (50, 5), (55, 30))),
           ("P_CLOSE",), ("P_LINE", (6, 6)), ("P_END", 0)]
    check(card(ops))


def test_smooth_forms_with_unknown_state_stay_as_they_are():
    ops = [("P_CATMULL", [(30, 20), (35, 40), (40, 20)]), ("P_SCUBIC", ((50, 5), (55, 30))), ("P_END", 0)]
    plain, out, strict = check(card(ops))
    assert out == plain


def test_explicit_shift_bodies_and_nested_bodies():
    pts = [(10 + 2 * i, 10 + (i % 3)) for i in range(8)]
    body = [("P_MOVE", (8, 8)), *(("P_LINE", p) for p in pts), ("P_END", 0)]
    doc = F.Doc([F.Chunk("S", ops=[("SYMDEF", 0, body)]),
                 F.Chunk("D", ops=[("SHIFT", 1), ("P_MOVE", (8, 8)), ("P_LINES", [(10, 10), (12, 12)]), ("P_END", 0)])])
    doc.grammar = 2
    doc.canvas = dict(w=64, h=64, bg=0, ops=[])
    check(doc)
    assert any(len(op[2]) < len(body) for ch in trim_for_air(doc) for op in ch.ops if op[0] == "SYMDEF")


def test_explicit_shift_is_left_alone():
    ops = [("SHIFT", 2), ("P_MOVE", (16, 16)), ("P_LINES", [(24, 24), (32, 40)]), ("P_END", 0)]
    doc = card(ops)
    assert [op for op in trim_for_air(doc)[0].ops] == ops


def test_only_move_line_fuses_path_ops():
    from scribe import v02_tables
    fused = [names for names in v02_tables.FUSED.values() if any(n.startswith("P_") for n in names)]
    assert fused == [("P_MOVE", "P_LINE")]


def test_rust_picks_the_same_forms(rust_core):
    decode, encode = rust_core
    docs = [
        card([("P_MOVE", (8, 8)), *(("P_LINE", (10 + 2 * i, 10 + i % 3)) for i in range(8)), ("P_END", 0)]),
        card([("P_MOVE", (5, 30)), ("P_CUBIC", ((10, 5), (20, 5), (25, 30))),
              ("P_CUBIC", ((30, 55), (40, 55), (45, 30))), ("P_CUBIC", ((50, 2), (55, 9), (60, 30))),
              ("P_QUAD", ((15, 5), (25, 30))), ("P_QUAD", ((35, 55), (45, 30))),
              ("P_CLOSE",), ("P_END", 0)]),
        card([("P_MOVE", (16, 16)), ("P_LINES", [(16 + 8 * i, 16 + 8 * (i % 3)) for i in range(1, 9)]),
              ("POLYLINE", [(1, 1), (3, 2), (6, 6)]), ("P_MOVE", (17, 16)),
              ("P_LINES", [(25, 24), (33, 40)]), ("P_END", 0)]),
        card([("SHIFT", 2), ("P_MOVE", (16, 16)), ("P_LINES", [(24, 24), (32, 40)]), ("P_END", 0)]),
        card([("P_MOVE", (5, 5)), ("P_LINE", (20, 20)), ("P_END", 2), ("P_LINE", (30, 30)), ("P_CLOSE",),
              ("P_CUBIC", ((5, 5), (40, 10), (50, 30))), ("P_END", 2)]),
    ]
    for doc in docs:
        assert encode(decode(F.encode(doc)), trim=True) == F.encode(doc, trim=True)


@pytest.mark.parametrize("path", SAMPLES + CORPUS[:80], ids=lambda p: p.name)
def test_shipped_cards_keep_geometry_and_never_grow(path):
    doc = F.decode(path.read_bytes())
    if getattr(doc, "grammar", None) != 2:
        pytest.skip("grammar 1")
    check(doc)


def test_path_after_end_starts_at_the_renderer_point():
    # Codex P2: a path that begins without P_MOVE starts at the point the previous P_END left.
    ops = [("P_MOVE", (5, 5)), ("P_LINE", (20, 20)), ("P_END", 2), ("P_LINE", (30, 30)), ("P_CLOSE",),
           ("P_CUBIC", ((5, 5), (40, 10), (50, 30))), ("P_END", 2)]
    _, _, strict = check(card(ops))
    assert "P_SCUBIC" not in forms(strict) and "P_SCUBICS" not in forms(strict)
