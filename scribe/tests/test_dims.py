"""Dimension annotations: XOP 64, capability bit 8192 (SPEC 13.1)."""
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))
sys.path.insert(0, str(ROOT / "samples" / "gallery"))

from scribe import dims as D  # noqa: E402
from scribe.asm import assemble, disassemble  # noqa: E402
from scribe.builder import Builder  # noqa: E402
from scribe.format import ALL_CAPS, CAPS, as_stream, decode, encode  # noqa: E402
from scribe.render import render_png, surface_to_pil  # noqa: E402

GALLERY = ROOT / "samples" / "gallery"


def _model(items, w=160, h=120, scale=0.5, camera=(0, 90, 0), t=None):
    b = Builder(w, h, bg="white")
    b.wire(1, [[(-100, 0, 0), (100, 0, 0)], [(0, 0, -40), (0, 0, 40)]], "black", 1)
    b.place(2, 1)
    b.camera(*camera)
    b.draw3d(2, w // 2, h // 2, scale, shade=False)
    b.style(stroke="#c00000", tcolor="#c00000", width=1)
    b.dims(*items)
    return b.build()


def _payload(doc):
    c = next(c for c in doc if c.type == "D")
    return next(op for op in c.ops if op[0] == "XOP")[2]


ALL_ITEMS = [
    D.setup(D.MM, D.IN, 2, 3, multiplier=250, freq_khz=145000, no_suffix=True),
    D.lin((-100, 0, 0), (100, 0, 0), ("z", -30), tol=2, prec=1, unit=D.CM),
    D.lin((0, 0, 0), (30, 40, 0), (3, 4, 5), tolpm=(2, 1), ref=True, text="<> max", suffix=True),
    D.lin((0, 0, 0), (10, 0, 0), None),
    D.chain("z", (5, 0, -40), [20, -30, 15], "x", -12, overall=True, prec=0),
    D.radius((0, 0, 0), 12, "y", 90, diameter=True, unit=D.MM),
    D.radius((1, 2, 3), 7, "z", 200),
    D.angle((0, 0, 0), (50, 0, 0), (35, 35, 0), 20, prec=1),
    D.note((10, 20, 30), -15, 22, "feed 50 \u03a9", arrow=True),
    D.note((0, 0, 0), 5, 5, "plain", leader=False),
    D.params([(1, 145000), (2, -12), (8, 3), (18, "DK7ZB"), ("Boom", "20 mm"), (5, 128)], 4, 6, title="T", right=True),
    ("EXT", b"\x01\x02\x03"),
    D.lin((0, 0, 0), (0, 5, 0), ("y", 8)),
]


def test_roundtrip_every_item():
    data = D.encode_items(ALL_ITEMS)
    assert D.decode_items(data) == ALL_ITEMS


@pytest.mark.parametrize("offset", [(), (2, 3), (1, 2, 3, 4), ("x",), ("x", 1, 2), ("w", 2)])
def test_sender_rejects_malformed_lin_offset(offset):
    with pytest.raises(ValueError, match="LIN offset"):
        D.encode_items([D.lin((0, 0, 0), (10, 0, 0), offset)])


def test_unanchored_dimensions_and_param_report_once():
    doc = _model([D.lin((0, 0, 0), (10, 0, 0)), D.params([("Length", "10")], 0, 0)])
    draw = next(c for c in doc if c.type == "D")
    draw.ops = [op for op in draw.ops if op[0] != "M3_DRAW"]
    draw.ops.append(draw.ops[-1])
    info = {}
    render_png(doc, info=info)
    assert info["warnings"].count(D.DIMS_NO_CONTEXT) == 1


def test_points_are_pen_relative_and_compact():
    # LIN a->b with an axis offset: head + 3 + 3 + 1 bytes for small coordinates
    one = D.encode_items([D.lin((0, 0, 0), (10, 0, 0), ("y", 5))])
    assert len(one) == 1 + 3 + 3 + 1
    # the pen carries on from the previous item, so a following point near it stays one byte per axis
    two = D.encode_items([D.lin((0, 0, 0), (10, 0, 0)), D.lin((10, 0, 0), (10, 0, 5))])
    assert len(two) == (1 + 6) + (1 + 3 + 3)


@pytest.mark.parametrize("prec,unit,expect", [
    (0, D.MM, "1034 mm"), (1, D.CM, "103.4 cm"), (3, D.M, "1.034 m"), (2, D.IN, "40.71 in"),
    (2, D.FT, "3.39 ft"), (3, D.LAM, "0.500 \u03bb"),
])
def test_units_and_precision(prec, unit, expect):
    s = D.Setup(D.setup(D.MM, D.MM, 0, freq_khz=145000 if unit == D.LAM else 0))
    length = 1034 if unit != D.LAM else 2067.5 / 2
    assert D.value_text(length, s, {"unit": unit, "prec": prec}) == expect


def test_model_unit_multiplier_and_suffix_flag():
    # model unit = 1/16 in (62.5 mil): 1920 units = 10 ft
    s = D.Setup(D.setup(D.MIL, D.FT, 0, multiplier=6250))
    assert D.value_text(1920, s) == "10 ft"
    assert D.value_text(180, s, {"unit": D.IN, "prec": 2}) == "11.25 in"
    s2 = D.Setup(D.setup(D.MM, D.MM, 0, no_suffix=True))
    assert D.value_text(5, s2) == "5"
    assert D.value_text(5, s2, {"suffix": True}) == "5 mm"      # per-item flag toggles the default


def test_tolerance_reference_and_override():
    s = D.Setup(D.setup())
    assert D.value_text(250, s, {"tol": 2}) == "250 \u00b12 mm"
    assert D.value_text(250, D.Setup(D.setup(precision=1)), {"tol": 25}) == "250.0 \u00b12.5 mm"
    assert D.value_text(250, s, {"tolpm": (2, 1)}) == "250 +2/-1 mm"
    assert D.value_text(250, s, {"ref": True}) == "(250 mm)"
    assert D.value_text(250, s, {"text": "about <>"}) == "about 250 mm"
    assert D.value_text(250, s, {"text": "see note"}) == "see note"


def test_lambda_needs_frequency():
    with_f = D.Setup(D.setup(freq_khz=145000))
    assert D.value_text(516.9, with_f, {"unit": D.LAM, "prec": 3}) == "0.250 \u03bb"
    no_f = D.Setup(D.setup())
    assert D.value_text(516.9, no_f, {"unit": D.LAM}).endswith(" mm")      # cannot express: falls back to mm


def test_labels_are_computed_from_geometry():
    doc = _model([D.setup(), D.lin((0, 0, 0), (3, 4, 12), None),
                  D.radius((0, 0, 0), 6, "y", 0, diameter=True),
                  D.angle((0, 0, 0), (1, 0, 0), (1, 1, 0), 0),
                  D.chain("x", (0, 0, 0), [10, 10, 5], "z", 5, overall=True)])
    labs = [t for _k, t in D.labels(_payload(doc))]
    assert labs == ["13 mm", "\u230012 mm", "45\u00b0", "10 mm", "10 mm", "5 mm", "25 mm"]


def test_param_table_formatting():
    rows = dict(D.labels(D.encode_items([D.params([(1, 145000), (2, 50), (3, -5), (4, 190), (5, 128), (6, 500), (7, 600),
                                                   (8, 0), (15, 18182), (13, 1), ("X", "y")], 0, 0)]))[0][1])
    assert rows["Freq"] == "145 MHz" or rows["Freq"] == "145.0 MHz"
    assert rows["Gain (dBd)" if "Gain (dBd)" in rows else "Gain"] in ("5.0 dBd", "-0.5 dBi")
    assert rows["Feed Z"] == "50 \u03a9" and rows["Element dia"] == "6 mm" and rows["Material"] == "aluminium"
    assert rows["SWR"] == "1.28:1" and rows["Weight"] == "18.2 kg" and rows["Polarization"] == "vertical"
    assert rows["X"] == "y"


def test_stream_sets_cap_and_is_ignorable():
    doc = _model([D.lin((-100, 0, 0), (100, 0, 0))])
    raw = encode(doc, file=True)
    d = decode(raw)
    assert CAPS["dimensions"] == (8192, False) and ALL_CAPS & 8192
    # SPEC 3.1.1: the dimensions bit is advisory, so the default encoder leaves it out and a receiver that
    # predates bit 8192 still accepts the stream under policy "reject"
    assert d.caps == 16 and not d.warnings
    adv = _model([D.lin((-100, 0, 0), (100, 0, 0))])
    adv.advisory_caps = True
    d2 = decode(encode(adv, file=True))
    assert d2.caps == 8192 | 16 and not d2.warnings


def test_assembly_roundtrip_and_comment():
    raw = encode(_model(ALL_ITEMS[:5]), file=True)
    text = disassemble(raw)
    assert "; dims:" in text
    assert as_stream(assemble(text)) == as_stream(raw)


def _ink(surface):
    im = surface_to_pil(surface).convert("RGB")
    return im


def test_old_receiver_renders_model_skips_dims_and_says_so():
    doc_items = [D.lin((-100, 0, 0), (100, 0, 0), ("z", -30))]
    m = _model(doc_items, w=400, h=300)
    m.advisory_caps = True                      # announce the dimensions so the receiver can name what it skipped
    raw = encode(m, file=True)
    new = decode(raw)
    old = decode(raw, policy="best-effort", supported=ALL_CAPS & ~8192)     # a receiver without the capability
    assert old.unsupported == 8192
    assert any("dimensions" in w and "Upgrade recommended" in w for w in old.warnings)
    info = {}
    img_new = _ink(render_png(new, info={}))
    img_old = _ink(render_png(old, info=info))
    assert any("dimensions" in n for n in info["notices"])
    # the model (a black cross) is still there in both, the red dimension graphics only in the new receiver
    def red(im):
        return sum(1 for r, g, b in im.getdata() if r > 180 and g < 20 and b < 20)

    def grey(im):
        return sum(1 for r, g, b in im.getdata() if r == g == b and 60 < r < 200)
    assert grey(img_old) > 100 and grey(img_new) > 100          # the model is drawn either way
    assert red(img_new) > 4 and red(img_old) == 0               # the dimension graphics only where understood


def test_receiver_without_the_op_skips_xop_by_length():
    """A v1 decoder that knows nothing of extension 64 still parses the stream: XOP is length-prefixed."""
    from scribe import format as F
    raw = encode(_model(ALL_ITEMS[:3]), file=True)
    doc = decode(raw)
    ops = next(c for c in doc if c.type == "D").ops
    assert [op[0] for op in ops].count("XOP") == 1 and F.BY_NAME["XOP"][1] == ["u", "bytes"]


def test_unknown_item_kind_stops_reading_without_failing():
    good = D.encode_items([D.lin((0, 0, 0), (10, 0, 0))])
    data = good + bytes([9]) + b"whatever" + D.encode_items([D.lin((0, 0, 0), (99, 0, 0))])
    items = D.decode_items(data)
    assert [i[0] for i in items] == ["LIN", "STOP"]
    info = {}
    render_png(decode(encode(_model([("EXT", b"")]), file=True)), info=info)
    # render of a payload ending in an unknown kind keeps the picture and adds a notice
    b = Builder(80, 60, bg="white")
    b.wire(1, [[(-10, 0, 0), (10, 0, 0)]], "black", 1)
    b.place(2, 1)
    b.camera(0, 90, 0)
    b.draw3d(2, 40, 30, 1)
    b.xop(D.EXT_ID, data)
    raw = encode(b.build(), file=True)
    info = {}
    render_png(decode(raw), info=info)
    assert any("does not know" in n for n in info["notices"])


def test_ext_item_is_skipped_by_length():
    data = D.encode_items([("EXT", b"\xff" * 5), D.lin((0, 0, 0), (7, 0, 0))])
    assert [i[0] for i in D.decode_items(data)] == ["EXT", "LIN"]


def test_dimension_lines_follow_the_projection():
    """Orthographic plan view at scale 0.5: a 200 mm dimension is 100 canvas units long, and it turns with the model."""
    from scribe.render import Interpreter
    doc = decode(encode(_model([D.lin((-100, 0, 0), (100, 0, 0), None)]), file=True))
    it_ = Interpreter(_Probe())
    it_.run(doc)
    xs = [p[0] for seg in it_.be.dim_segs for p in seg[1:]]
    assert max(xs) - min(xs) >= 99 and max(xs) - min(xs) <= 101


class _Probe:
    """Backend that records stroke paths drawn in the dimension colour (red)."""
    def __init__(self):
        self.dim_segs = []
        self.clips = []

    def begin(self, *a, **k): pass
    def finish(self): pass
    def text(self, *a, **k): pass

    def draw(self, segs, fill, stroke, width, st, evenodd, kind=None):
        if stroke and stroke[0] == "solid" and stroke[1][:3] == (192, 0, 0) and not fill:
            self.dim_segs += [s for s in segs if s[0] != "Z"]


def test_gallery_models_have_real_dimensions():
    from scribe.format import decode as dec
    raw = (GALLERY / "model_yagi" / "model_yagi.sbrd").read_bytes()
    doc = dec(raw)
    assert not doc.caps & 8192          # advisory bit left out (SPEC 3.1.1)
    c = next(c for c in doc if c.type == "D")
    pay = next(op for op in c.ops if op[0] == "XOP")
    # inside OBJ: the XOP lives in the same object as its draw
    labs = D.labels(pay[2])
    lins = [t for k, t in labs if k == "LIN"]
    assert lins[:3] == ["1034 \u00b11 mm", "988 \u00b11 mm", "884 \u00b11 mm"]
    chain = [t for k, t in labs if k == "CHAIN"]
    assert chain == ["350 mm", "250 mm", "600 mm"]                      # DK7ZB 50 ohm, 6 mm elements
    assert "650 mm" in lins and "\u23006 mm" in [t for k, t in labs if k == "RAD"]
    # the labelled lengths are the geometry's: the lathe profiles are the same lengths
    lathes = {op[1]: op[5] for op in c.ops if op[0] == "M3_LATHE"}
    assert abs(lathes[2][-1][1] - lathes[2][0][1]) == 1034
    assert abs(lathes[4][-1][1] - lathes[4][0][1]) == 884
    assert 2 * abs(lathes[3][-1][1] - lathes[3][0][1]) + 12 == 988
    params = dict(next(t for k, t in labs if k == "PARAM"))
    assert params["Freq"] == "145.0 MHz" and params["Feed Z"] == "50 \u03a9" and params["Element dia"] == "6 mm"


def test_tower_dimensions_are_rohn_25g():
    raw = (GALLERY / "model_tower" / "model_tower.sbrd").read_bytes()
    c = next(c for c in decode(raw) if c.type == "D")
    pays = [op[2] for op in c.ops if op[0] == "XOP"]
    assert len(pays) == 2                                              # one per M3_DRAW: elevation and detail
    main = D.labels(pays[0])
    assert [t for k, t in main if k == "CHAIN"] == ["10 ft"] * 4 + ["40 ft"]
    det = D.labels(pays[1])
    assert "11.25 in" in [t for k, t in det if k == "LIN"]
    assert "\u23001.25 in" in [t for k, t in det if k == "RAD"]


def test_ground_plane_dimensions():
    raw = (GALLERY / "model_ground_plane" / "model_ground_plane.sbrd").read_bytes()
    c = next(c for c in decode(raw) if c.type == "D")
    labs = D.labels(next(op for op in c.ops if op[0] == "XOP")[2])
    assert [t for k, t in labs if k == "ANG"] == ["45\u00b0"]
    lins = [t for k, t in labs if k == "LIN"]
    assert "478 mm" in lins and "0.231 \u03bb" in lins and any(t.startswith("502 mm") for t in lins)


@pytest.mark.parametrize("name", ["model_yagi", "model_tower", "model_ground_plane"])
def test_drawing_views_exist_and_share_the_dimensions(name):
    d = GALLERY / name
    raw = (d / f"{name}_drawing.sbrd").read_bytes()
    doc = decode(raw)
    assert not doc.caps & 8192 and (d / f"{name}_drawing.png").stat().st_size > 5000
    main = decode((d / f"{name}.sbrd").read_bytes())
    def texts(dd):
        out = []
        for c in dd:
            if c.type == "D":
                for op in c.ops:
                    if op[0] == "XOP":
                        out += [t for k, t in D.labels(op[2]) if k in ("LIN", "CHAIN", "RAD", "ANG")]
        return out
    # the drafting sheet carries the same measured values as the rotating model (order may differ)
    assert sorted(set(texts(doc)) - {"650 mm"}) == sorted(set(texts(main)) - {"650 mm"})
    # camera of the drawing is orthographic
    cam = [op for c in doc if c.type == "D" for op in c.ops if op[0] == "M3_CAMERA"]
    assert cam and all(op[3] == 0 for op in cam)


def test_sizes_are_byte_tight():
    sizes = {n: (GALLERY / n / f"{n}.sbrd").stat().st_size for n in ("model_yagi", "model_tower", "model_ground_plane")}
    assert sizes["model_yagi"] < 700 and sizes["model_tower"] < 900 and sizes["model_ground_plane"] < 600
