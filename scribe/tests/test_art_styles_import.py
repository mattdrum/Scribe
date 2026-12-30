"""Verify bundled by-reference assets without requiring the external Art Studio checkout."""
import hashlib
import json
import re
from pathlib import Path

import pytest

from scribe.art_template import render_template
from scribe.format import decode


LIBRARY = Path(__file__).resolve().parents[2] / "spec/library/art-styles"
SLUGS = """
01 02 06 09 14 17 20 21 29 computer-terminal classic-pc dot-matrix modern-sdr
vintage-pickup classic-cruiser island-dxpedition pota-activation sota-summit
boatanchor-shack yagi-sunset field-day-ops eme-moonbounce maritime-mobile veteran-radio
sstv-testcard sstv-smpte sstv-world-dx sstv-iss-ariss sstv-reticle sstv-station-info
christmas-shack new-years-dx july-fourth thanksgiving-harvest halloween-cw easter-spring
memorial-day urban-rooftop highway-mobile green-pcb
""".split()
CATALOG = json.loads((LIBRARY / "catalog-v1.json").read_bytes())
TEMPLATE_IDS = dict(cq=40, exchange=46, closing=51, qsl=27, station=215)
DEMO = re.compile(r"K2XYZ|W1AW|FN31PR|DEMO STATION|US-0000|W0X/XX-000", re.I)
ALTERNATE = dict(call="N0CALL", their_call="K1ABC", grid="EM76ab", name="RIVERBEND LAB",
                 park="US-9999", summit="W4X/XX-999", freq="7.074", band="40m", mode="CW",
                 rst_s="599", rst_r="579", date="2026-11-28", utc="14:32", power="50",
                 rig="IC-705", ant="EFHW", greeting="73", message="TNX QSO")
SLOTS = {row["name"] for row in json.loads(
    (LIBRARY.parent / "slot-registry-v1.json").read_bytes())["slots"]} | {"ant"}


def verified_bytes(record, path):
    assert record["path"] == path
    data = (LIBRARY / path).read_bytes()
    assert len(data) == record["bytes"], path
    assert hashlib.sha256(data).hexdigest() == record["sha256"], path
    return data


def test_catalog():
    assert CATALOG["format"] == "scribe-art-style-library"
    assert (CATALOG["version"], CATALOG["lib_version"]) == (1, 2)
    assert CATALOG["style_count"] == 40
    assert [s["slug"] for s in CATALOG["styles"]] == SLUGS
    views = [v for s in CATALOG["styles"] for v in s["views"]]
    assert len(views) == CATALOG["asset_count"] == 680
    assert sum(v["animated"] for v in views) == 60
    assert len({(v["style_id"], v["template_id"], v["animated"], v["art_variant"])
                for v in views}) == 680
    assert (LIBRARY / "catalog-v1.json").stat().st_size < 512 * 1024
    dual = set("""
        boatanchor-shack christmas-shack classic-cruiser easter-spring eme-moonbounce
        field-day-ops halloween-cw highway-mobile island-dxpedition july-fourth maritime-mobile
        memorial-day new-years-dx pota-activation sota-summit sstv-iss-ariss sstv-world-dx
        thanksgiving-harvest urban-rooftop veteran-radio vintage-pickup yagi-sunset
    """.split())
    for style in CATALOG["styles"]:
        palettes = style["palettes"]
        assert [p["variant"] for p in palettes] == ([0, 1] if style["slug"] in dual else [0])
        assert all(p["id"] and p["label"] for p in palettes)
        if style["slug"] == "field-day-ops":
            assert palettes[1] == dict(variant=1, id="summer-field-day", label="Field Day Night")
    catalog_text = (LIBRARY / "catalog-v1.json").read_text()
    for dropped in ("midnight-shack", "emcomm-alert", "blue-hour-camp", "alpenglow-dusk", "twilight-aurora"):
        assert dropped not in catalog_text
    paths = {"catalog-v1.json"} | {s["field_map"]["path"] for s in CATALOG["styles"]}
    paths.update(v["path"] for v in views)
    assert paths == {p.relative_to(LIBRARY).as_posix() for p in LIBRARY.rglob("*") if p.is_file()}


@pytest.mark.parametrize("index,slug", list(enumerate(SLUGS)), ids=SLUGS)
def test_style(index, slug):
    style = CATALOG["styles"][index]
    assert style["index"] == index
    assert style["category"] and style["name"]
    landscape = 32 + index * 2
    assert (style["landscape_style_id"], style["portrait_style_id"]) == (landscape, landscape + 1)
    field_map = json.loads(verified_bytes(style["field_map"], f"{slug}/field-map.json"))
    assert field_map["slug"] == slug
    views = style["views"]
    assert set(field_map["views"]) == {v["name"] for v in views}
    assert style["has_animation"] == (slug not in ("01", "21", "dot-matrix"))
    static = {f"{stage}-{side}" for stage in TEMPLATE_IDS for side in "LP"}
    if len(style["palettes"]) == 2:
        static |= {name + "-alt" for name in static}
    assert {v["name"] for v in views if not v["animated"]} == static
    animated = {"cq-L-animated"} if style["has_animation"] else set()
    if slug == "computer-terminal":
        animated.add("closing-L-animated")
    if len(style["palettes"]) == 2:
        animated.add("cq-L-twilight-animated" if slug == "july-fourth" else "cq-L-alt-animated")
    assert {v["name"] for v in views if v["animated"]} == animated

    for view in views:
        name = view["name"]
        stage, side, *switches = name.split("-")
        assert view["template_id"] == TEMPLATE_IDS[stage]
        assert view["style_id"] == landscape + (side == "P")
        assert view["orientation"] == ("portrait" if side == "P" else "landscape")
        assert view["art_variant"] == int("alt" in switches or "twilight" in switches)
        report = []
        doc = decode(verified_bytes(view, f"{slug}/{name}.sbrd"), report=report)
        assert report and all(status == "ok" for _, status in report)
        assert not doc.warnings
        assert view["animated"] == any(c.type == "A" for c in doc)
        header = next(c for c in doc if c.type == "H")
        assert (header.w > header.h) == (side == "L")

        texts = {(ci, oi): op[-1] for ci, c in enumerate(doc)
                 for oi, op in enumerate(c.ops) if op[0] == "TEXT"}
        entries = field_map["views"][name]
        assert len({(e["chunk_index"], e["op_index"]) for e in entries}) == len(entries)
        for values in (ALTERNATE, {}):
            rendered = texts.copy()
            for e in entries:
                key = (e["chunk_index"], e["op_index"])
                assert texts[key] == e["demo_text"], (slug, name, key)
                fields = re.findall(r"\{(\w+)(?:\[\d+\])?\}", e["template"])
                assert fields and list(dict.fromkeys(fields)) == e["slots"]
                assert set(fields) <= SLOTS
                rendered[key] = render_template(e["template"], values)
                if not values:
                    assert rendered[key] == ""
            assert not any(DEMO.search(s) for s in rendered.values()), (slug, name)
            combined = " ".join(rendered.values())
            if values:
                assert "N0CALL" in combined, (slug, name)
                if stage in ("qsl", "exchange", "closing") and (slug, stage) != ("02", "closing"):
                    assert "K1ABC" in combined, (slug, name)
            if slug == "29" and stage == "station":
                assert "".join(list(rendered.values())[:5]) == ("N0CAL" if values else "")


@pytest.mark.parametrize("template,values,expected", [
    ("  {call} · {name} · {grid}  ", {"call": "N0CALL", "grid": "EM76ab"}, "N0CALL · EM76ab"),
    ("RST {rst_s} / {rst_r}", {"rst_r": "579"}, "579"),
    ("{freq} MHz · {mode} · {utc} UTC", {"mode": "CW"}, "CW"),
    ("{freq} MHz {mode} ({band})", {"mode": "CW"}, "CW"),
    ("{name} / {call}", {"call": "N0CALL/P"}, "N0CALL/P"),
    ("{their_call} DE {call} & {greeting}", {"their_call": "K1ABC", "greeting": "73"}, "K1ABC 73"),
    ("TO {their_call} DE {call}", {"call": "N0CALL"}, "N0CALL"),
    ("{name} - {call} | {grid} : {band}", {"call": "N0CALL"}, "N0CALL"),
    ("{name}:{call}/{grid}", {"call": "N0CALL"}, "N0CALL"),
    ("{their_call}  de  {call}", {"their_call": "K1ABC", "call": "N0CALL"}, "K1ABC  de  N0CALL"),
])
def test_optional_fields(template, values, expected):
    assert render_template(template, values) == expected


@pytest.mark.parametrize("values", [{"greeting": "73"}, {"call": "N0CALL"}])
def test_partial_fields_across_all_views(values):
    dangling = re.compile(r"^(?:[&·/|:-]|(?:DE|TO)\b)|(?:[&·/|:-]|\b(?:DE|TO))$", re.I)
    view_count = 0
    for style in CATALOG["styles"]:
        field_map = json.loads((LIBRARY / style["field_map"]["path"]).read_bytes())
        for view, entries in field_map["views"].items():
            view_count += 1
            for entry in entries:
                rendered = render_template(entry["template"], values)
                assert not dangling.search(rendered), (style["slug"], view, entry["template"], rendered)
    assert view_count == 680


@pytest.mark.parametrize("view", ["closing-L", "closing-P"])
def test_july_fourth_partial_closing(view):
    field_map = json.loads((LIBRARY / "july-fourth/field-map.json").read_bytes())
    closing = next(entry for entry in field_map["views"][view] if "greeting} DE {call}" in entry["template"])
    assert render_template(closing["template"], {"greeting": "73"}) == "73 · 73"


@pytest.mark.parametrize("slug,view,demo,slots", [
    ("field-day-ops", "exchange-P", "2A FN31 · RST 59 / 59", ["category", "grid", "rst_s", "rst_r"]),
    ("sota-summit", "qsl-L", "SUMMIT W0X/XX-000", ["summit"]),
    ("29", "station-L", "RIG: IC-9700 · 50W · CROSS-YAGI", ["rig", "power", "ant"]),
    ("eme-moonbounce", "qsl-L", "-18 dB / -19 dB", ["snr_s", "snr_r"]),
    ("sstv-testcard", "qsl-L", "26 DEC 2026 · 14:30 UTC", ["date", "utc"]),
    ("boatanchor-shack", "qsl-L", "TUBE TX · 100 W AM", ["rig", "power", "mode"]),
])
def test_fixture_fields(slug, view, demo, slots):
    maps = json.loads((LIBRARY / slug / "field-map.json").read_bytes())["views"]
    matches = [e["slots"] for e in maps[view] if e["demo_text"] == demo]
    assert matches and all(actual == slots for actual in matches)
