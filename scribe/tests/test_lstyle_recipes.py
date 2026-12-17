"""Exact geometry and decoded RGBA vectors for line-art library 17."""
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from scribe import format as F, libs, linegeom, recipes, render
from test_lstyle_kinds_a import points_hash


VECTOR_PATH = Path(__file__).resolve().parents[2] / "spec/vectors/lstyle_recipes.json"
VECTORS = json.loads(VECTOR_PATH.read_bytes())
DEFAULTS = [case for group in VECTORS["groups"].values() for case in group]


def test_default_coverage():
    assert len(DEFAULTS) == 65
    assert {case["kind"] for case in DEFAULTS} == recipes.RECIPE_KINDS
    for group, cases in VECTORS["groups"].items():
        assert all(recipes.KINDS[case["kind"]]["group"] == group for case in cases)
    assert len({case["rgba_sha256"] for case in DEFAULTS}) == 65


def contours(segments):
    points = []
    for op, *coords in segments:
        if op in ("M", "Z"):
            if points:
                yield SimpleNamespace(points=points)
            points = coords
        elif op == "L":
            points.extend(coords)
        else:
            assert op == "C"
            points.extend(linegeom.flatten([(points[-1], *coords)])[1:])
    if points:
        yield SimpleNamespace(points=points)


def measure(doc, seconds, monkeypatch):
    paths = []
    draw = render.CairoBackend.draw

    def record(self, segments, *args, **kwargs):
        paths.append(segments)
        return draw(self, segments, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(render.CairoBackend, "draw", record)
        # Receiver notices are checked separately from the card artwork.
        patch.setattr(render.Interpreter, "notices_banner", lambda self, messages: True)
        info = {}
        surface = render.render_png(doc, t=seconds, info=info)
    assert not info["incomplete"], info
    # The first draw is the opaque canvas background.
    points = points_hash(piece for path in paths[1:] for piece in contours(path))
    rgba = render.surface_to_pil(surface).convert("RGBA").tobytes()
    return points, hashlib.sha256(rgba).hexdigest(), info["notices"]


def replace_library(kind, problem, tmp_path, monkeypatch):
    entry = recipes.library()[kind]
    entries = {
        "missing": [],
        "too_new": [dict(entry, v=entry["v"] + 1)],
        "unparseable": [dict(entry, let={"bad": "("})],
    }[problem]
    path = tmp_path / "lineart-library-17.json"
    path.write_text(json.dumps(entries), encoding="utf-8")
    monkeypatch.setattr(recipes, "LIBRARY", path)
    monkeypatch.setattr(recipes, "library", recipes.library.__wrapped__)
    monkeypatch.setattr(libs, "lib_hash", libs.lib_hash.__wrapped__)
    assert kind not in recipes.library()


@pytest.mark.parametrize("case", [*DEFAULTS, *VECTORS["cases"]], ids=lambda case: case["name"])
def test_recipe_vector(case, tmp_path, monkeypatch):
    kind = case["kind"]
    problem = case.get("library_entry")
    if problem:
        replace_library(kind, problem, tmp_path, monkeypatch)
    doc = F.decode(bytes.fromhex(case["card_hex"]), policy="reject")
    assert not doc.warnings
    fields = case.get("fields")
    width = case.get("width", 2)
    selection = 16320 if fields else kind
    ink = [("STROKE", case["stroke"])] if "stroke" in case else []
    move, cubic, end = VECTORS["shapes"][case["shape"]]
    shape = [(move[0], tuple(move[1])), (cubic[0], tuple(map(tuple, cubic[1]))), tuple(end)]
    assert doc[0].ops == [("WIDTH", width), *ink, ("LSTYLE", selection), *shape]
    pin = ("REQLIB", 17, 1, bytes.fromhex(VECTORS["library_hash"]))
    rows = [("SSTYLE", 1, {"kind": kind, **fields})] if fields else []
    assert doc.canvas["ops"] == [*rows, pin]

    seconds = case.get("seconds", 0)
    points, rgba, notices = measure(doc, seconds, monkeypatch)
    assert points == case["points_sha256"]
    assert rgba == case["rgba_sha256"]
    assert notices == case.get("notices", [])
    if problem:
        # The native stroke must retain the authored colour and width.
        plain = F.Doc([F.Chunk("D", ops=[("WIDTH", width), *ink, ("LSTYLE", 0), *shape])])
        plain.grammar = 2
        plain.canvas = dict(doc.canvas, ops=[])
        assert measure(F.decode(F.encode(plain), policy="reject"), seconds, monkeypatch) == (points, rgba, [])
    elif fields or "width" in case:
        default = next(v for v in DEFAULTS if v["kind"] == kind)
        assert rgba != default["rgba_sha256"]
