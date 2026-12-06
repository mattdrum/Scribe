"""Rebuild the ADR 0013 receiver vectors from fictional semantic inputs."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scribe"))
from scribe import keyed_slots as wire, tplref

OUT = ROOT / "spec/library/fallback-vectors.json"


def vectors():
    values = {"call": "N0CALL"}
    cases = []
    def add(name, ref, schema, artwork, theme, notice, *, tail=None, extras=()):
        raw = tplref.encode(ref)
        if tail is not None:
            # These cases start with an empty slot list. Preserve the specified receive order.
            assert raw.endswith(b"\0") and not ref.slots
            raw = raw[:-1] + wire.encode(tail)
        case = dict(name=name, payload_hex=raw.hex(), schema=schema, artwork=artwork,
                    theme=theme, warning=notice, extras=list(extras))
        if tail is None:
            case["author"] = dict(template=ref.template, style=ref.style, theme=ref.theme, slots=ref.slots,
                                  lib_version=ref.lib_version, switches=ref.switches,
                                  header_ext=[(key, data.hex()) for key, data in ref.header_ext])
        cases.append(case)

    fallback = "Sent with template library v4; shown with a default layout. Update the template library to see it as designed."
    add("future_template_family", tplref.TplRef(777, slots=values, lib_version=4),
        60, None, 2, fallback, extras=[(1, "N0CALL")])
    add("future_template_hint", tplref.TplRef(777, slots=values, lib_version=4, header_ext=[(1, bytes([61]))]),
        61, "pota-l", 14, fallback)
    add("future_template_unknown_family", tplref.TplRef(5000, slots=values, lib_version=4),
        None, None, 2, fallback, extras=[(1, "N0CALL")])
    add("scoped_style_with_theme", tplref.TplRef(27, style=3, theme=7, lib_version=1, slots=values),
        27, "minimal-l", 7, None)
    add("fallback_style_hint", tplref.TplRef(777, style=15999, lib_version=4,
        header_ext=[(1, bytes([27])), (2, bytes([4]))], slots=values),
        27, "minimal-p", 2, fallback)
    add("unknown_style", tplref.TplRef(5, style=16000, slots=values),
        5, "minimal-l", 2, "Shown with the default style.")
    add("unknown_theme", tplref.TplRef(19, theme=250, slots=values),
        19, "holiday-l", 8, "Shown with the default theme.")
    add("unknown_header_ext_skip", tplref.TplRef(5, slots=values, header_ext=[(50, b"future"), (50, b"")]),
        5, "minimal-l", 2, None)
    add("unknown_switch_ignore", tplref.TplRef(5, slots=values, switches=[(99, 123)]),
        5, "minimal-l", 2, None)
    add("extra_fields_received_order", tplref.TplRef(5), 5, "minimal-l", 2, None,
        tail=[wire.Field(201, 0, 42), wire.Field(48, 0, 0), wire.Field(202, 1, -6),
              wire.Field(1, 2, b"N0CALL"), wire.Field(203, 2, b"Riverbend"),
              wire.Field(204, 3, wire.TypedValue(10, 0, b"\x2a")), wire.Field(1, 0, 7),
              wire.Field(203, 2, b"\xff")],
        extras=[(201, "42"), (48, "0000"), (202, "-6"), (203, "Riverbend"), (204, "42"), (1, "7"), (203, "ff")])
    return json.dumps(cases, indent=2) + "\n"


def alias_vectors():
    # Reproduce the original #44 fixture independently of either runtime.
    # The normative ADR wording and its G23 reconciliation are not part of WP0.
    starter = json.loads((ROOT / "spec/starter/starter-pack-v1.json").read_text())
    schemas = json.loads((ROOT / "spec/library/schema-defaults.json").read_text())
    style_sets = json.loads((ROOT / "spec/library/style-sets.json").read_text())
    cases = []
    for alias_row in starter["templates"]:
        alias, artwork = alias_row["id"], alias_row["key"]
        row = next(s for s in schemas if artwork in s.get("aliases", []))
        schema, family = row["id"], row["style_set"]
        style = next(int(k) for k, key in style_sets[family].items() if key == ("classic-l" if alias == 4 else artwork))
        switches = [(6, 1)] if alias == 4 else []
        # Empty keyed and alpha slot lists both have a zero count.
        cases.append(dict(name=artwork, alias=alias, schema=schema, style_set=family,
                          style=style, switches=switches, alpha_hex=bytes([0, alias, 0]).hex(),
                          keyed_hex=bytes([8, alias, 0]).hex(),
                          explicit_hex=tplref.encode(tplref.TplRef(schema, style=style,
                              switches=switches, lib_version=1)).hex()))
    assert [v["alias"] for v in cases] == list(range(1, 27))
    return json.dumps(cases, indent=2) + "\n"


def postcard():
    from scribe import format as F
    from scribe.render import render_png
    ref = tplref.TplRef(27, style=13, theme=7, slots={"call": "W1QTH", "their_call": "N0CALL", "message": "Thanks for the contact"})
    payload = tplref.encode(ref)
    doc = F.Doc([F.Chunk("H", w=640, h=408, bg=1), F.Chunk("x", ext_id=67, data=payload)])
    png = io.BytesIO()
    render_png(doc).write_to_png(png)
    t, _ = tplref.load_pack(tplref.PACK_DIR).expand(ref)
    return json.dumps(dict(name="style_theme_compose", template=27, style=13, theme=7, slots=ref.slots,
                           payload_hex=payload.hex(), t_sha256=hashlib.sha256(F.chunk_payload(t)).hexdigest(),
                           png_sha256=hashlib.sha256(png.getvalue()).hexdigest()), indent=2) + "\n"


def render_index():
    # Only the fields consumed by the native renderer and picker. Do not
    # repackage the old manifest's sample/operator values into a new binary.
    full = json.loads((ROOT / "spec/starter/starter-pack-v1.json").read_text())
    return json.dumps({key: full[key] for key in ("templates", "themes")},
                      indent=2, ensure_ascii=False) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    for path, data in ((OUT, vectors()), (OUT.with_name("alias-resolution-vectors.json"), alias_vectors()),
                       (OUT.with_name("style-theme-vector.json"), postcard()),
                       (OUT.with_name("starter-render-index-v1.json"), render_index())):
        if check:
            expected, actual = json.loads(path.read_text()), json.loads(data)
            if path.name == "style-theme-vector.json":
                # PNG compression and Cairo raster rounding can differ by platform.
                # Gate encoded payload and compiled artwork bytes, not PNG encoding.
                expected.pop("png_sha256", None)
                actual.pop("png_sha256", None)
            if expected != actual:
                sys.exit(f"Regenerate {path.name}")
        else:
            path.write_text(data)
