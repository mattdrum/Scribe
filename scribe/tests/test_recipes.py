import copy
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import sys

import pytest
from lxml import etree

from scribe import format as F, libs, linegeom, recipes, render, svgio


@pytest.mark.parametrize("expr,expected", [
    ("-2**2 + 2**3**2 / 4", 124.), ("16**-.25", .5), ("sqrt(9)+max(-1,min(2,4))", 5.),
    ("sel(j, P, S)", 6.), ("abs(j)*P", 3.), ("cos(0)", 1.),
    ("sin(-1.5707963267948966)", -1.), ("sin(.0030679615757712823)", 100.5/32768),
    ("mix(r[0], r[1], .5)", "#203040"), ("alpha(r[1], .5)", "#30405080"),
    ('mix("#000000","#ffffff",.5)', "#808080"),
    ("rand(5,132,0,3)", 0.6534601706080139),
    ("noise(18,146,9,18)", 0.08717929944396019),
])
def test_expression(expr, expected):
    env = dict(j=-.5, P=6, S=16, r=("#102030", "#304050"))
    assert recipes.ev(expr, env) == expected


@pytest.mark.parametrize("expr", ["__import__('math')", "x.y", "[x for x in y]", "r[-1]", "r[.5]",
                                  "r[0]*4", "True", "1e400", "sin(P=3)", "1/0", "sqrt(-1)"])
def test_invalid_expression(expr):
    with pytest.raises(recipes.InvalidRecipe):
        recipes.ev(expr, {"r": ("#112233",)})


RECIPE_COVERAGE = (13, 101, 104, 105, 109, 128, 129, 130, 131, 132, 133, 134, 135, 136, 137,
                   138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150, 152, 153,
                   154, 155, 156, 157, 158, 168, 169, 170, 171, 172, 173, 174, 175, 176, 177,
                   178, 179, 180, 181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 191, 192,
                   193, 194, 195, 196, 197)


def test_library_build():
    root = Path(__file__).resolve().parents[2]
    subprocess.run([sys.executable, root/"tools/build_lineart_library.py", "--check"], check=True)
    lib = recipes.library()
    assert list(lib) == sorted(lib)
    catalogue = json.loads((root / "spec/v02/linekinds.json").read_bytes())
    expected = {row["id"] for row in catalogue if row["tier"] == "recipe"}
    bundled = [entry["kind"] for entry in json.loads(recipes.LIBRARY.read_bytes())]
    assert len(expected) == 65
    assert bundled == sorted(expected)
    assert lib.keys() == expected == set(RECIPE_COVERAGE)
    assert libs.lib_hash(17) == hashlib.sha256(recipes.LIBRARY.read_bytes()).digest()[:4]


def card(kind, fields=None, header=()):
    selection = 16320 if fields is not None else kind
    ops = [("WIDTH", 4), ("STROKE", 5), ("LSTYLE", selection),
           ("MOVE", (8, 30)), ("P_CUBIC", ((28, 12), (72, 48), (96, 30))), ("P_END", 2)]
    doc = F.Doc([F.Chunk("D", ops=ops)])
    doc.grammar = 2
    rows = [("SSTYLE", 1, dict(kind=kind, **fields))] if fields is not None else []
    doc.canvas = dict(w=104, h=64, bg=2, ops=[*header, *rows])
    return F.decode(F.encode(doc), policy="reject")


def rgba(doc, t=0):
    info = {}
    surface = render.render_png(doc, t=t, info=info)
    assert not info["notices"], info
    return bytes(surface.get_data())


def test_minimum_ink_on_white_card():
    fractions = {}
    for kind in RECIPE_COVERAGE:
        # Wire widths are half-grid units. WIDTH 2 renders a one-unit stroke.
        ops = [("WIDTH", 2), ("LSTYLE", kind), ("MOVE", (4, 16)),
               ("P_CUBIC", ((42, 0), (86, 32), (124, 16))), ("P_END", 2)]
        doc = F.Doc([F.Chunk("D", ops=ops)])
        doc.grammar = 2
        doc.canvas = dict(w=128, h=32, bg=2, ops=[])
        info = {}
        surface = render.render_png(F.decode(F.encode(doc)), info=info)
        assert not info["incomplete"] and not info["notices"], (kind, info)
        rgb = render.surface_to_pil(surface).convert("RGB")
        pixels = rgb.load()
        fractions[kind] = sum(765 - sum(pixels[x, y]) > 24 for y in range(32) for x in range(128)) / (128 * 32)
    required = .5 * median(fractions.values())
    for kind in (197, 169, 176):
        assert fractions[kind] >= required, (kind, fractions[kind], required)


@pytest.mark.parametrize("kind", RECIPE_COVERAGE)
def test_recipe_card(kind):
    doc = card(kind)
    assert doc.canvas["ops"] == [("REQLIB", 17, 1, libs.lib_hash(17))]
    assert rgba(doc) != rgba(card(0))
    svg = etree.fromstring(svgio.to_svg(doc).encode())
    assert len(svg.xpath("//*[local-name()='path']")) > 8
    if kind == 128:
        assert svg.xpath("//*[local-name()='radialGradient' and @fx != @cx]")


@pytest.mark.parametrize("problem", ["missing", "too new", "invalid shape", "invalid expression"])
def test_recipe_fallback(monkeypatch, problem):
    fields = {"markers": dict(start_type=1, end_type=4, mflags=3, start_size=10, end_size=12)}
    doc = card(128, fields)
    plain = card(210, fields)  # unknown kind uses the native cubic with the same markers
    assert doc.canvas["ops"][-1] == ("REQLIB", 17, 1, libs.lib_hash(17))
    lib = copy.deepcopy(recipes.library())
    if problem == "missing":
        del lib[128]
    elif problem == "too new":
        lib[128]["v"] = 2
    else:
        last = lib[128]["units"][0]["layers"][-1]
        last["shape" if problem == "invalid shape" else "r"] = "unavailable"
    monkeypatch.setattr(recipes, "library", lambda: lib)
    info = {}
    # Inspect pixels beneath the on-canvas notice, including both markers.
    monkeypatch.setattr(render.Interpreter, "notices_banner", lambda self, messages: True)
    surface = render.render_png(doc, info=info)
    assert bytes(surface.get_data()) == rgba(plain)
    assert len(info["notices"]) == 1
    assert "Library mismatch: line-art" in info["notices"][0]
    assert "Recipe 128" in info["notices"][0]


def test_sender_pin_preserved():
    pin = ("REQLIB", 17, 42, b"abcd")
    doc = card(128, header=[pin])
    assert doc.canvas["ops"] == [pin]
    info = {}
    render.render_png(doc, info=info)
    assert any("line-art v42 required" in n for n in info["notices"])


def test_stable_motion_colour_and_seed():
    sp = linegeom.Spine.polyline([(0, 20), (128, 20)])
    lights = recipes.library()[128]
    def stops(seconds):
        paths = recipes.draw_recipe(sp, lights, {"motion": 128}, seconds=seconds)
        return [(fill[2][4], fill[1][-1][0][1]) for _, fill, _, _, _ in paths
                if fill and fill[0] == "affine" and fill[1][0] == "focal"][::2]
    still, moved = stops(0), stops(40)
    # Forty periods = eight full bulb cycles.
    assert still == moved and len(still) == 8
    # At one period, the same bulb appears one slot farther along.
    shifted = stops(1)
    assert [x for x, _ in shifted] == [x for x, _ in still]
    assert [col for _, col in shifted[1:]] == [col for _, col in still[:-1]]
    assert rgba(card(128, {"params": {"CM": True}})) != rgba(card(128))
    assert rgba(card(130, {"params": {"SD": 9}})) != rgba(card(130))
    assert rgba(card(131, {"motion": 64}), t=1) != rgba(card(131))

def test_unreadable_bundle_and_entry_isolation(tmp_path, monkeypatch):
    entries = copy.deepcopy(list(recipes.library().values()))
    path = tmp_path / "bundle.json"
    monkeypatch.setattr(recipes, "LIBRARY", path)
    read = recipes.library.__wrapped__
    assert read() == {} and libs.local_version(17) is None
    path.write_text("[")
    assert read() == {}
    bad = next(e for e in entries if e["kind"] == 128)
    bad["units"][0]["layers"][-1]["r"] = "missing_name"
    path.write_text(json.dumps([None, *entries]))
    assert read().keys() == {e["kind"] for e in entries if e["kind"] != 128}


@pytest.mark.parametrize("kind", RECIPE_COVERAGE)
def test_closed_recipe_wraps_corners(kind):
    paths = recipes.draw_recipe(linegeom.rect(0, 0, 32, 16), recipes.library()[kind],
                                {"closed": [5, 3], "motion": -32}, seconds=25)
    assert len(paths) > 5


def test_palette_alpha_and_group_transform():
    # Exercise group rotation independently of the angle of the spine.
    rec = dict(recipes.library()[128], carrier=[], units=[{"layers": [
        {"group": {"rotate": 90, "translate": [0, 2]}, "layers": [
            {"shape": "line", "x1": 0, "y1": 0, "x2": 3, "y2": 0,
             "stroke": "wire[1]", "alpha": .5}
        ]}
    ]}])
    sp = linegeom.Spine.polyline([(0, 0), (16, 0)])
    path, = recipes.draw_recipe(sp, rec, palette={"wire_green.shade": (4, 8, 16)}, line=(0, 0, 0, 128))
    segs, _, stroke, _, _ = path
    assert stroke == ("solid", (4, 8, 16, 64))
    assert segs == [("M", (8., 2.)), ("L", (8., 5.))]
