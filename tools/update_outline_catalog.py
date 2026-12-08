#!/usr/bin/env python3
"""Refresh scribe/fonts/outline-packs/catalog.json.

- All 48 families are bundled (Matthew: "No optional packs. Include it all.").
- Style groups (core, text, display, script, specialty) are directory groupings only.
- Families with an OFL Reserved Font Name get display_name "SCRIBE <Name>".
- Each family lists the subset characters it lacks (drawn with the Hershey fallback).
- Ids are never changed here.
"""
from __future__ import annotations

import json
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "scribe/fonts/outline-v1"
PACKS = ROOT / "scribe/fonts/outline-packs"
CATALOG = PACKS / "catalog.json"

RFN = {
    "script": "Dancing Script", "lora": "Lora", "merriweather": "Merriweather",
    "source-sans-3": "Source Sans 3", "source-code-pro": "Source Code Pro", "comfortaa": "Comfortaa",
    "lobster": "Lobster", "allerta-stencil": "Allerta Stencil", "press-start-2p": "Press Start 2P",
    "orbitron": "Orbitron",
}
# Catalog display names where the "SCRIBE <Name>" form would still contain the RFN.
# Adobe's OFL for Source Sans 3 and Source Code Pro reserves "Source".
DERIVED_DISPLAY = {
    "source-sans-3": "SCRIBE Sans", "source-code-pro": "SCRIBE Code",
    "lora": "SCRIBE Serif", "merriweather": "SCRIBE Book", "comfortaa": "SCRIBE Round",
    "lobster": "SCRIBE Script", "script": "SCRIBE Hand", "allerta-stencil": "SCRIBE Stencil",
    "press-start-2p": "SCRIBE Pixel", "orbitron": "SCRIBE Tech",
}
CORE_FAMS = [("sans", "Noto Sans", "sans", 20), ("serif", "Noto Serif", "serif", 24),
             ("mono", "Noto Sans Mono", "mono", 28), ("script", "Dancing Script", "script", 32),
             ("condensed", "Noto Sans Condensed", "condensed", 36)]


def missing(base: Path, files: list[str], want: list[int]) -> list[str]:
    miss: set[int] = set()
    for f in files:
        cm = TTFont(base / f).getBestCmap()
        miss.update(u for u in want if u not in cm and u != 0x00)
    return [f"U+{u:04X}" + (f" {chr(u)}" if chr(u).isprintable() and u > 0x20 else "") for u in sorted(miss)]


def main() -> int:
    cat = json.loads(CATALOG.read_text())
    core_man = json.loads((CORE / "manifest.json").read_text())
    want = [int(u[2:], 16) for u in core_man["subset"]["unicodes"]]
    files_by_family: dict[str, tuple[Path, list[str]]] = {}
    for base, man in [(CORE, core_man)] + [(PACKS / p, json.loads((PACKS / p / "manifest.json").read_text()))
                                          for p in ("text", "display", "script", "specialty")]:
        for r in man["faces"]:
            files_by_family.setdefault(r["family"], (base, []))[1].append(r["file"])

    core_fb = {int(k): int(v) for k, v in core_man.get("fallback_hershey", {}).items()}
    styles = ("regular", "bold", "italic", "bolditalic")
    core_rows = []
    for key, label, group, b in CORE_FAMS:
        core_rows.append({"label": label, "key": key, "group": group, "set": "core", "base": b,
                          "ids": {s: b + i for i, s in enumerate(styles)},
                          "license": "OFL-1.1",
                          "hershey_fallback": {s: core_fb.get(b + i, 0) for i, s in enumerate(styles)}})
    fams = core_rows + [f for f in cat["families"] if f["key"] not in {c[0] for c in CORE_FAMS}
                        or f.get("base", 0) >= 40]
    fams.sort(key=lambda f: f["base"])
    for f in fams:
        f["set"] = f.pop("pack", f.get("set", "core"))
        f["bundled"] = True
        if f["key"] in RFN:
            f["display_name"] = DERIVED_DISPLAY[f["key"]]
            f["reserved_font_name_renamed"] = True
        else:
            f["display_name"] = f["label"]
        base, files = files_by_family[f["key"]]
        f["missing_glyphs"] = missing(base, files, want)

    groups = []
    for g in cat.get("packs", cat.get("style_groups", [])):
        g = dict(g)
        g.pop("bundled", None)
        g["bundled"] = True
        groups.append(g)
    core_ids = [20, 39]
    if not any(g["id"] == "core" for g in groups):
        groups.insert(0, {"id": "core", "description": "Original five families (ids 20-39).",
                          "dir": "../outline-v1", "families": 5,
                          "files": len(core_man["faces"]), "ids": core_ids, "bundled": True})

    out = {
        "library": {"id": 11, "name": "outline-fonts", "version": 1,
                    "bundled": "all 48 families ship with every full receiver; Lite receivers ship Hershey only"},
        "id_scheme": cat["id_scheme"],
        "style_groups": groups,
        "families": fams,
    }
    CATALOG.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
    print(f"{len(fams)} families; renamed: " + ", ".join(f["display_name"] for f in fams if f.get("reserved_font_name_renamed")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
