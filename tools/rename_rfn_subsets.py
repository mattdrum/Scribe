#!/usr/bin/env python3
"""Rename the subsets of families that declare an OFL Reserved Font Name to "SCRIBE <Name>".

Subsetting is a modification under the OFL, so the derived files must not use a Reserved
Font Name. Only the name table is rewritten (nameIDs 1, 3, 4, 6, 16, 18, 21, 25 and any
other record that contains the family name as a primary family). File names, FONT ids and
glyph data are unchanged. The SHA-256 pins in the manifests are updated afterwards, and a
note is added to the licence files.

Idempotent: files already renamed are skipped.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "scribe/fonts/outline-v1"
PACKS = ROOT / "scribe/fonts/outline-packs"

# family key -> (display name, RFN families)
RFN_FAMILIES = {
    "script": "Dancing Script",          # core
    "lora": "Lora",
    "merriweather": "Merriweather",
    "source-sans-3": "Source Sans 3",
    "source-code-pro": "Source Code Pro",
    "comfortaa": "Comfortaa",
    "lobster": "Lobster",
    "allerta-stencil": "Allerta Stencil",
    "press-start-2p": "Press Start 2P",
    "orbitron": "Orbitron",
}
NAME_IDS = {1, 3, 4, 6, 16, 18, 21, 25}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


NAME_IDS = {1, 3, 4, 6, 16, 18, 21, 22, 25}


def _nospace(s: str) -> str:
    return "".join(ch for ch in s if ch.isalnum()).lower()


def rename(path: Path, family: str) -> bool:
    """Prefix the family name with "SCRIBE " in every naming record (all platforms).

    Matching ignores spaces, so "SourceSans3Italic" and "Merriweather-Bold18pt" are caught.
    """
    font = TTFont(path, recalcTimestamp=False)
    changed = False
    fam_ns = _nospace(family)
    for rec in font["name"].names:
        if rec.nameID not in NAME_IDS:
            continue
        try:
            text = rec.toUnicode()
        except UnicodeDecodeError:
            continue
        if "scribe" in text.lower():
            continue
        # Find the family inside the record, ignoring spaces in the record.
        positions = [i for i, ch in enumerate(text) if ch.isalnum()]
        compact = "".join(text[i].lower() for i in positions)
        at = compact.find(fam_ns)
        if at < 0:
            continue
        start = positions[at]
        # PostScript names (nameID 6) may not contain spaces.
        prefix = "SCRIBE" if rec.nameID == 6 else "SCRIBE "
        rec.string = text[:start] + prefix + text[start:]
        changed = True
    if changed:
        font.save(path)
    font.close()
    return changed


def _families_in(man: dict) -> set:
    return {r["family"] for r in man.get("faces", [])}


def update_manifest(man_path: Path, base: Path) -> list[str]:
    raw = man_path.read_text()
    man = json.loads(raw)
    ascii_only = "\\u00" in raw
    changed = []
    for rec in man["faces"]:
        if rec["family"] not in RFN_FAMILIES:
            continue
        p = base / rec["file"]
        fam = RFN_FAMILIES[rec["family"]]
        if rename(p, fam):
            changed.append(rec["file"])
        rec["sha256"] = sha(p)
        rec["bytes"] = p.stat().st_size
        rec["derived_name"] = f"SCRIBE {fam}"
    for key, src in man.get("sources", {}).items():
        rfn = src.get("reserved_font_name")
        fam_key = None
        for fk, fam in RFN_FAMILIES.items():
            if fam.split()[0] in key or fam.replace(" ", "") in key:
                fam_key = fk
        if rfn and fam_key and fam_key in _families_in(man):
            src["derived_name"] = f"SCRIBE {RFN_FAMILIES[fam_key]}"
            lic = base / src["license_file"]
            note = (f"\nSubset note: this subset is a modified version of {RFN_FAMILIES[fam_key]} and is "
                    f"distributed under the name \"SCRIBE {RFN_FAMILIES[fam_key]}\" (name table and "
                    f"catalog), because the original declares a Reserved Font Name.\n")
            if lic.is_file() and "Subset note:" not in lic.read_text():
                lic.write_text(lic.read_text().rstrip() + "\n" + note)
    man_path.write_text(json.dumps(man, indent=2, ensure_ascii=ascii_only) + "\n")
    return changed


def main() -> int:
    changed = update_manifest(CORE / "manifest.json", CORE)
    for pack in ("text", "display", "script", "specialty"):
        changed += update_manifest(PACKS / pack / "manifest.json", PACKS / pack)
    print("renamed:", ", ".join(changed) or "nothing (already renamed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
