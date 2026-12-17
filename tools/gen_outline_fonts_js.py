#!/usr/bin/env python3
"""Regenerate the family table in web/outline-fonts.js from the core manifest and the pack catalog.

The picker is hand-maintained outside OUTLINE_FAMILIES and OUTLINE_SAMPLES.
Use the reference renderer to generate small SVG samples of the pinned faces.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "web/outline-fonts.js"
CATALOG = ROOT / "scribe/fonts/outline-packs/catalog.json"



def rows() -> list[dict]:
    cat = json.loads(CATALOG.read_text())
    out = []
    for f in cat["families"]:
        out.append({"key": f["key"], "label": f.get("display_name", f["label"]), "group": f["group"],
                    "set": f.get("set", "core"), "license": f["license"], "regular": f["ids"]["regular"]})
    return out


def sample(fid: int) -> str:
    from scribe import outline

    face = outline.resolve(fid)
    if face is None:
        raise ValueError(f"Missing pinned font {fid}")
    # Tenths of a pixel, with a common baseline and room for descenders.
    segs, _, missing, other = outline.layout_run(face, "Aa 123", 40, 220, 155, 0)
    if missing or other or not segs:
        raise ValueError(f"Incomplete preview for font {fid}")
    return "".join(cmd + " ".join(str(round(n)) for xy in points for n in xy)
                   for cmd, *points in segs)


def main() -> int:
    sys.path.insert(0, str(ROOT / "scribe"))
    lines = []
    for r in rows():
        b = r["regular"]
        lines.append(f'  {{key: "{r["key"]}", label: "{r["label"]}", group: "{r["group"]}", set: "{r["set"]}", '
                     f'license: "{r["license"]}", regular: {b}, bold: {b + 1}, italic: {b + 2}, bolditalic: {b + 3}}},')
    src = JS.read_text()
    new = re.sub(r"(export const OUTLINE_FAMILIES = \[\n).*?(\n\];)",
                 lambda m: m.group(1) + "\n".join(lines) + m.group(2), src, flags=re.S)
    cat = json.loads(CATALOG.read_text())
    new = re.sub(r"export const NEXT_FREE_ID = \d+;", f"export const NEXT_FREE_ID = {cat['id_scheme']['next_free']};", new)
    samples = [f'  {fid}: "{sample(fid)}",' for fid in (r["regular"] for r in rows())]
    new = re.sub(r"(const OUTLINE_SAMPLES = \{\n).*?(\n\};)",
                 lambda m: m.group(1) + "\n".join(samples) + m.group(2), new, flags=re.S)
    JS.write_text(new)
    print(f"wrote {len(lines)} families to {JS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
