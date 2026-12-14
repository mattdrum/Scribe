"""v02-12 colour-mode vectors and paint checks shared by PNG and SVG."""
import hashlib
import json
from pathlib import Path

import pytest
from lxml import etree

from scribe import format as F, lstyle, lstyle_colour as colour, render, svgio
from scribe.lstyle_kinds_a import BUILTINS
from test_lstyle_kinds_a import points_hash, rgba
from test_lstyle_markers import drawing

VECTOR_FILE = Path(__file__).resolve().parents[2] / "spec/vectors/lstyle_colour.json"
VECTORS = json.loads(VECTOR_FILE.read_bytes())
MONO = {12, 21, 22, 25, 27, *range(30, 39), 70, 75, 77, 78, 93, 94, 95, *range(114, 126)}
COLOUR = {106, 107, 108, 110, 111, 112, 113, 151, *range(159, 168)}


def card(kind, cm=False, *, stroke=17, palette=None):
    fields = {"kind": kind}
    if cm:
        fields["params"] = {"CM": True}
    ops = [("STROKE", stroke), ("WIDTH", 4), ("LSTYLE", 16320),
           ("MOVE", (16, 32)), ("P_CUBIC", ((48, -8), (80, 72), (112, 32))), ("P_END", 2)]
    doc = F.Doc([F.Chunk("D", ops=ops)])
    doc.grammar = 2
    slots = [("COLOR", 16, 42, 109, 177)] if palette is None else palette
    doc.canvas = dict(w=128, h=64, bg=2, ops=[*slots, ("SSTYLE", 1, fields)])
    return doc


def test_vector_coverage():
    assert {case["kind"] for case in VECTORS["kinds"]} == set(BUILTINS)


@pytest.mark.parametrize("case", VECTORS["mono"], ids=lambda case: case["name"])
def test_mono_known_answers(case):
    assert colour.mono(case["source"], case["line"]) == tuple(case["rgba"])


@pytest.mark.parametrize("case", VECTORS["kinds"], ids=lambda case: str(case["kind"]))
def test_cm_vector(case):
    kind = case["kind"]
    default = "mono" if kind in MONO else "colour" if kind in COLOUR else None
    other = "colour" if default == "mono" else "mono" if default == "colour" else None
    card_rasters = []
    for cm, mode, key in ((False, default, "default"), (True, other, "cm")):
        item = case[key]
        doc = F.decode(bytes.fromhex(item["card_hex"]), policy="reject")
        assert not doc.warnings
        fields = doc.canvas["ops"][-1][2]
        assert fields == ({"kind": kind, "params": {"CM": True}} if cm else {"kind": kind})
        assert colour.mode(kind, fields) == mode
        assert points_hash(drawing(doc)) == case["points_sha256"]
        card_rasters.append(hashlib.sha256(rgba(doc)).hexdigest())
        assert card_rasters[-1] == item["rgba_sha256"]
    assert (card_rasters[0] != card_rasters[1]) == (default is not None)


def test_cm_only_extends_params_mask():
    def encoded(params):
        w = F.W()
        lstyle._write_params(w, params)
        return bytes(w.b)

    assert encoded({"PS": 4}) == b"\x01\x04"
    assert encoded({"PS": 4, "CM": True}) == b"\x81\x80\x01\x04"
    assert encoded({"SD": 3, "CM": True}) == b"\x80\x82\x01\x03"
    with pytest.raises(ValueError, match="presence flag"):
        encoded({"CM": False})


def paths(doc, **options):
    root = etree.fromstring(svgio.to_svg(doc, **options).encode())
    return root.xpath("//*[local-name()='path']")


def test_theme_overrides_one_ramp_slot_and_intermediate_layers():
    doc = card(160)
    unthemed = paths(doc)
    palette = {"copper.base": (12, 165, 97)}
    themed = paths(doc, line_palette=palette)
    assert unthemed[0].get("stroke") == themed[0].get("stroke") == "#5e3212"
    assert unthemed[3].get("stroke") == "#c47a35"
    assert themed[3].get("stroke") == "#0ca561"
    assert themed[2].get("stroke") == "#537e40"
    assert bytes(render.render_png(doc).get_data()) != bytes(render.render_png(doc, line_palette=palette).get_data())
    mono = card(160, cm=True)
    assert svgio.to_svg(mono) == svgio.to_svg(mono, line_palette=palette)


def test_colour_accent_follows_authored_stroke():
    doc = card(159, palette=[("COLORA", 16, 42, 109, 177, 192)])
    drawing_paths = paths(doc, line_palette={"road.cartoon.stripe": (255, 0, 0)})
    stripes = [p for p in drawing_paths if p.get("stroke") == "#2a6db1"]
    assert stripes
    assert all(float(p.get("stroke-opacity")) == pytest.approx(192/255, abs=.01) for p in stripes)
    assert any(p.get("fill") == "#505665" for p in drawing_paths)


def test_mono_gradient_remaps_stops_and_preserves_alpha():
    doc = card(93, stroke=19, palette=[
        ("COLORA", 16, 230, 55, 5, 128), ("COLOR", 17, 20, 120, 160),
        ("LINGRAD", 18, 16, 32, 112, 32, [(0, 17), (255, 18)]),
    ])
    root = etree.fromstring(svgio.to_svg(doc).encode())
    stops = root.xpath("//*[local-name()='stop']")
    expected = [colour.mono((42, 111, 214, alpha), line) for alpha, line in
                ((128, (230, 55, 5)), (255, (20, 120, 160)))]
    assert [stop.get("stop-color") for stop in stops] == [svgio.hexc(col) for col in expected]
    assert float(stops[0].get("stop-opacity")) == pytest.approx(128/255, abs=.01)
