#!/usr/bin/env python3
"""Generate spec/v02/linekinds.json from the prototype catalogue and ADR v02-12."""

import argparse
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "spec/line-styles/catalogue_v02.py"
ADR = ROOT / "docs/adr/v02-reorganization/v02-12-line-styles.md"
OUTPUT = ROOT / "spec/v02/linekinds.json"
ROAD_KINDS = {*range(114, 126), 159}


def width_controls():
    table = ADR.read_text(encoding="utf-8").split("## 6. Catalogue", 1)[1]
    table = table.split("### 6.1", 1)[0]
    widths = {}
    for line in table.splitlines():
        if not line.startswith("|"):
            continue
        fields = [field.strip() for field in line.strip("|").split("|")]
        if fields[0].isdigit():
            width = fields[7].split(";", 1)[0]
            if not width.startswith("WIDTH: "):
                raise ValueError(f"Missing WIDTH control for kind {fields[0]}")
            widths[int(fields[0])] = width.removeprefix("WIDTH: ")
    return widths


def generate():
    source = runpy.run_path(str(SOURCE))
    widths = width_controls()
    kinds = []
    for kind_id, kind in sorted(source["C"].items()):
        _, size, spacing, extra = source["controls"](kind_id)
        params = [
            {"code": code, "name": name, "default": default}
            for code, name, _, default in kind["params"]
        ]
        size_code = size[0] if size else None
        spacing_code = spacing[0] if spacing else None
        extra_codes = [param[0] for param in extra]
        if kind_id in ROAD_KINDS and size_code != "GAP":
            # Road size controls the casing; PS still controls the markings.
            extra_codes[extra_codes.index("GAP")] = size_code
            size_code = "GAP"
        kinds.append({
            "id": kind_id,
            "name": kind["name"],
            "group": kind["group"],
            "also_in": kind["also"],
            "tier": source["tier"](kind_id).replace("built-in", "builtin"),
            "params": params,
            "controls": {
                "width": widths[kind_id],
                "size": size_code,
                "spacing": spacing_code,
                "extra": extra_codes,
            },
            "motion_unit": kind["motion"],
            "default_colour_mode": source["color_default"](kind_id),
            "ds_marker": size_code == "DS",
        })
    return json.dumps(kinds, ensure_ascii=False, indent=2) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check the committed catalogue")
    args = parser.parse_args()
    generated = generate().encode("utf-8")
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != generated:
            parser.exit(1, f"{OUTPUT.relative_to(ROOT)} is out of date\n")
        print("linekinds catalogue up to date")
    else:
        OUTPUT.write_bytes(generated)


if __name__ == "__main__":
    main()
