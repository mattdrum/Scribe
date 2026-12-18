"""V1 compatibility samples for the proposed library 5 and 10 update (#195)."""
import hashlib
import itertools
import json
from pathlib import Path

import pytest

from scribe import format as F, libs
from scribe.render import render_png, surface_to_pil


ROOT = Path(__file__).resolve().parents[2]
BASELINE = json.loads((ROOT / "conformance/app/v1-symbols.json").read_text())
SYMBOLS = [276, 277, 544, 545, 547, 555]


def test_v1_library_pins_and_numbering():
    for lid, digest in [(5, "8fc6ef9f"), (10, "e76b2226")]:
        assert libs.LIBSETS[1][lid] == 1
        assert libs.lib_hash(lid).hex() == digest
    entries = json.loads((ROOT / "spec/v02/use-legacy-remap-0.2.json").read_text())
    crosswalk = {e["legacy_id"]: e["new_global"] for e in entries}
    assert [crosswalk[s] for s in (277, 544, 547, 555)] == [7061, 5129, 3210, 1564]


def test_v1_symbols_across_headers():
    expected = set(itertools.product(("light", "dark"), (1, 2), (0, 1)))
    renders = {}
    for case in BASELINE["cards"]:
        theme = case["theme"]
        wire = bytes.fromhex(case["hex"])
        doc = F.decode(wire, policy="reject")
        grammar = getattr(doc, "grammar", 1)
        assert (grammar, doc.libset) == (case["grammar"], case["libset"])
        expected.remove((theme, grammar, doc.libset))
        assert not doc.warnings and not doc.undecodable
        assert not libs.check_libset(doc)
        if doc.libset == 0:
            assert doc.libs == tuple((i, 1, libs.lib_hash(i)[:2]) for i in (1, 3, 5, 10))
        assert F.encode(doc, file=True) == wire
        ops = [op for chunk in doc for op in chunk.ops]
        assert [op[1] for op in ops if op[0] == "USE"] == SYMBOLS
        assert [op[6] for op in ops if op[0] == "WPT"] == [32, 33, 35, 43]

        image = surface_to_pil(render_png(doc)).convert("RGB")
        assert image.size == (900, 320)
        for p in BASELINE["pixels"]:
            assert bytes(image.getpixel((p["x"], p["y"]))).hex() == p[theme], p["label"]
        digest = hashlib.sha256(image.tobytes()).hexdigest()
        assert renders.setdefault(theme, digest) == digest
    assert not expected


FALLBACKS = json.loads((ROOT / "conformance/app/v1-symbol-fallbacks.json").read_text())


@pytest.mark.parametrize("pins", FALLBACKS)
def test_v1_only_reader_reports_unknown_version_or_wrong_prefix(pins):
    replacements = {lid: (lid, version, bytes.fromhex(prefix)) for lid, version, prefix in pins}
    for case in BASELINE["cards"]:
        if case["libset"] != 0:
            continue
        original = bytes.fromhex(case["hex"])
        doc = F.decode(original, policy="reject")
        doc.libs = tuple(replacements.get(entry[0], entry) for entry in doc.libs)
        wire = F.encode(doc, file=True)
        reopened = F.decode(wire, policy="reject")
        assert not reopened.undecodable
        assert tuple(reopened.libs) == doc.libs
        assert F.encode(reopened, file=True) == wire
        assert len(reopened.warnings) == len(pins)
        for lid, version, _ in pins:
            reason = "v99 required" if version == 99 else "hash differs"
            assert any(libs.lib_name(lid) in w and reason in w for w in reopened.warnings)
        assert [(c.type, c.ops) for c in reopened] == [(c.type, c.ops) for c in doc]
        assert not F.decode(original, policy="reject").warnings
