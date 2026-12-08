#!/usr/bin/env python3
"""Regenerate the family table in web/outline-fonts.js from the core manifest and the pack catalog.

Only the block between the OUTLINE_FAMILIES markers is rewritten, so the picker
code around it stays hand-maintained.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
JS = ROOT / "web/outline-fonts.js"
CATALOG = ROOT / "scribe/fonts/outline-packs/catalog.json"

CORE = [
    ("sans", "Noto Sans", "sans", 20),
    ("serif", "Noto Serif", "serif", 24),
    ("mono", "Noto Sans Mono", "mono", 28),
    ("script", "Dancing Script", "script", 32),
    ("condensed", "Noto Sans Condensed", "condensed", 36),
]


def rows() -> list[dict]:
    out = [{"key": k, "label": l, "group": g, "pack": "core", "license": "OFL-1.1", "regular": b}
           for k, l, g, b in CORE]
    cat = json.loads(CATALOG.read_text())
    for f in cat["families"]:
        out.append({"key": f["key"], "label": f["label"], "group": f["group"], "pack": f["pack"],
                    "license": f["license"], "regular": f["ids"]["regular"]})
    return out


def main() -> int:
    lines = []
    for r in rows():
        b = r["regular"]
        lines.append(f'  {{key: "{r["key"]}", label: "{r["label"]}", group: "{r["group"]}", pack: "{r["pack"]}", '
                     f'license: "{r["license"]}", regular: {b}, bold: {b + 1}, italic: {b + 2}, bolditalic: {b + 3}}},')
    src = JS.read_text()
    new = re.sub(r"(export const OUTLINE_FAMILIES = \[\n).*?(\n\];)",
                 lambda m: m.group(1) + "\n".join(lines) + m.group(2), src, flags=re.S)
    cat = json.loads(CATALOG.read_text())
    new = re.sub(r"export const NEXT_FREE_ID = \d+;", f"export const NEXT_FREE_ID = {cat['id_scheme']['next_free']};", new)
    JS.write_text(new)
    print(f"wrote {len(lines)} families to {JS}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
