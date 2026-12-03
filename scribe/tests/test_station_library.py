"""Frozen equipment IDs, receiver-side metadata and private symbol precedence."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scribe"))

from scribe import libs, station
from scribe.builder import Builder
from scribe.render import render_png, surface_to_pil


def test_equipment_coverage_and_cross_references():
    catalog = station.pack()["catalog"]
    equipment = json.loads((ROOT / "spec/equipment/equipment-dict-v1.json").read_text())
    expected = {(c["cat"], e["id"]) for c in equipment["categories"].values() for e in c["entries"]}
    actual = [tuple(row["equipment"]) for row in catalog.values() if "equipment" in row]
    assert len(actual) == len(expected) == 1994
    assert set(actual) == expected
    for key, row in catalog.items():
        sid = int(key)
        if row.get("legacy"):
            assert sid in (16384, 16385, 16386)
        else:
            assert station.symbol(sid)
            if "equipment" in row:
                cat, entry = row["equipment"]
                assert sid == 32768 + 16 * entry + cat
        if "mate" in row:
            assert catalog[str(row["mate"])]["mate"] == sid
        if "related" in row:
            assert str(row["related"]) in catalog
    assert catalog["700"]["facts"]["MPN"] == "83-1SP"
    assert any(url.endswith("#page=11") for url in catalog["690"]["links"].values())


def test_station_symbol_requires_exact_pin_and_respects_private_definition():
    def render(pin, private=False):
        doc = Builder(96, 64, bg="white")
        doc.hdr_ops.append(("REQLIB", 16, 1, pin))
        if private:
            doc.symbol(32771).style(fill="lime", stroke=None).rect(-8, -8, 16, 16)
        doc.use(32771, 48, 32, 1)
        return surface_to_pil(render_png(doc.build())).convert("RGB")

    pin = libs.lib_hash(16)
    assert pin.hex() == "6db123db"
    assert render(pin).tobytes() != render(b"oops").tobytes()
    assert render(pin, private=True).getpixel((48,32)) == (0,255,0)
