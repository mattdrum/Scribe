"""Rebuild the ADR 0013 receiver vectors from fictional semantic inputs."""
import argparse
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    if parser.parse_args().check:
        if OUT.read_text() != vectors():
            sys.exit("Regenerate fallback-vectors.json")
    else:
        OUT.write_text(vectors())
