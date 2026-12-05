from scribe import format as F
from scribe.render import render_png


def _draw(ops, *, before=()):
    doc = F.Doc()
    doc.append(F.Chunk("H", w=96, h=64))
    doc.extend(before)
    doc.append(F.Chunk("D", ops=ops))
    info = {}
    surface = render_png(doc, info=info)
    return bytes(surface.get_data())[surface.get_stride() * 30:], info


def test_degenerate_map_omits_only_the_map_and_leaves_siblings():
    sibling = ("LINE", (28, 50))
    style = ("STROKE", 1)
    broken_map = ("MAPVIEW", (0, 0), 40, 25, 2_000_000, 0, 2_000_000, 900_000, 0, 17)
    expected, _ = _draw([style, sibling])
    actual, info = _draw([style, broken_map, sibling])
    assert actual == expected
    assert "Map with an invalid extent is not drawn." in info["incomplete"]


def test_invalid_cairo_dash_is_solid_and_keeps_siblings():
    ops = [("STROKE", 1), ("MOVE", (4, 35)), ("LINE", (18, 35)), ("LINE", (18, 48))]
    expected, _ = _draw(ops)
    actual, _ = _draw([("DASH", (0, 0)), *ops])
    assert actual == expected


def test_singular_unicode_object_does_not_poison_cairo():
    ops = [("STROKE", 1), ("MOVE", (4, 42)), ("LINE", (18, 42))]
    expected, _ = _draw(ops)
    actual, info = _draw([("PUSH",), ("SCALE", 0, 256), ("TEXT", (5, 5), "漢"), ("POP",), *ops])
    assert actual == expected
    assert "Text with an invalid drawing transform is not drawn." in info["incomplete"]


def test_missing_template_does_not_abort_later_draw_chunks():
    ops = [("STROKE", 1), ("MOVE", (4, 42)), ("LINE", (18, 42))]
    expected, _ = _draw(ops)
    actual, info = _draw(ops, before=[F.Chunk("F", tid=37, tcrc=0, values=[])])
    assert actual == expected
    assert "Form template is missing or does not match; this form is not drawn." in info["incomplete"]
