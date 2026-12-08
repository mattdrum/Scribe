#!/usr/bin/env python3
"""Rename the subsets of the ten OFL Reserved Font Name families to names without the RFN.

The earlier "SCRIBE <Name>" rename left each RFN inside the shipped name. Matthew's naming
call (7 Dec 2026) gives each a SCRIBE-only name, e.g. "SCRIBE Sans" (Source Sans 3),
"SCRIBE Serif" (Lora) and "SCRIBE Hand" (Dancing Script). Only the name table is
rewritten (nameIDs 1, 3, 4, 6, 16, 18, 21, 22, 25). File names, FONT ids and glyph data are
unchanged. Manifest pins and derived_name, and the subset note in each licence file, are
updated. Idempotent.

Also reports, for all ten RFN families, whether the derived name still contains its RFN
as written in the family's own OFL.txt.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
TEXT = ROOT / "scribe/fonts/outline-packs/text"

# family key -> (upstream name, new derived name)
# family key -> (upstream name, new derived name, directory, RFN as written in OFL.txt, credit)
_V1 = ROOT / "scribe/fonts/outline-v1"
_P = ROOT / "scribe/fonts/outline-packs"
TARGETS = {
    "source-sans-3": ("Source Sans 3", "SCRIBE Sans", _P / "text", "Source", "Adobe"),
    "source-code-pro": ("Source Code Pro", "SCRIBE Code", _P / "text", "Source", "Adobe (Paul D. Hunt, Teo Tuominen)"),
    "lora": ("Lora", "SCRIBE Serif", _P / "text", "Lora", "The Lora Project Authors (Cyreal; Olga Karpushina, Alexei Vanyashin)"),
    "merriweather": ("Merriweather", "SCRIBE Book", _P / "text", "Merriweather", "The Merriweather Project Authors (Eben Sorkin)"),
    "comfortaa": ("Comfortaa", "SCRIBE Round", _P / "display", "Comfortaa", "The Comfortaa Project Authors (Johan Aakerlund)"),
    "lobster": ("Lobster", "SCRIBE Script", _P / "script", "Lobster", "The Lobster Project Authors (Impallari Type)"),
    "script": ("Dancing Script", "SCRIBE Hand", _V1, "Dancing Script", "The Dancing Script Project Authors (Pablo Impallari)"),
    "allerta-stencil": ("Allerta Stencil", "SCRIBE Stencil", _P / "specialty", "Allerta", "Matt McInerney"),
    "press-start-2p": ("Press Start 2P", "SCRIBE Pixel", _P / "specialty", "Press Start 2P", "The Press Start 2P Project Authors (CodeMan38)"),
    "orbitron": ("Orbitron", "SCRIBE Tech", _P / "specialty", "Orbitron", "The Orbitron Project Authors (Matt McInerney, The League of Moveable Type)"),
}
NAME_IDS = {1, 3, 4, 6, 16, 18, 21, 22, 25}
SEPS = " -_.,;:/()"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _ns(s: str) -> str:
    return "".join(ch for ch in s if ch.isalnum()).lower()


def _find(text: str, needle: str):
    pos = [i for i, ch in enumerate(text) if ch.isalnum()]
    compact = "".join(text[i].lower() for i in pos)
    n = _ns(needle)
    at = compact.find(n)
    return None if at < 0 else (pos[at], pos[at + len(n) - 1] + 1)


def retarget(text: str, upstream: str, derived: str, ps: bool) -> str:
    if _ns(derived) in _ns(text) and _ns(upstream) not in _ns(text):
        return text
    span = _find(text, "SCRIBE " + upstream)
    if span is None:
        span = _find(text, upstream)
        if span is None:
            return text
        head = text[:span[0]].rstrip(SEPS)
        if head.lower().endswith("scribe"):
            span = (len(head) - len("scribe"), span[1])
    repl = "".join(ch for ch in derived if ch.isalnum()) if ps else derived
    return text[:span[0]] + repl + text[span[1]:]


def rename_font(path: Path, upstream: str, derived: str) -> bool:
    font = TTFont(path, recalcTimestamp=False)
    changed = False
    for rec in font["name"].names:
        if rec.nameID not in NAME_IDS:
            continue
        try:
            text = rec.toUnicode()
        except UnicodeDecodeError:
            continue
        new = retarget(text, upstream, derived, rec.nameID == 6)
        if new != text:
            rec.string = new
            changed = True
    if changed:
        font.save(path)
    font.close()
    return changed


def main() -> int:
    changed = []
    for d in sorted({t[2] for t in TARGETS.values()}):
        man_path = d / "manifest.json"
        raw = man_path.read_text()
        man = json.loads(raw)
        here = {k: v for k, v in TARGETS.items() if v[2] == d}
        for rec in man["faces"]:
            if rec["family"] not in here:
                continue
            upstream, derived = here[rec["family"]][:2]
            p = d / rec["file"]
            if rename_font(p, upstream, derived):
                changed.append(rec["file"])
            rec["sha256"] = sha(p)
            rec["bytes"] = p.stat().st_size
            rec["derived_name"] = derived
        for key, src in man.get("sources", {}).items():
            for fk, (upstream, derived, _, rfn, credit) in sorted(here.items(), key=lambda kv: -len(_ns(kv[1][0]))):
                if _ns(upstream) in _ns(key) or _ns(fk) in _ns(key):
                    src["derived_name"] = derived
                    lic = d / src["license_file"]
                    text = lic.read_text()
                    if "Subset note:" in text:
                        text = text[:text.index("Subset note:")].rstrip() + "\n"
                    lic.write_text(text.rstrip() + "\n" + (
                        f"\nSubset note: {derived} is based on {upstream} by {credit}. This subset is a "
                        f"modified version of {upstream} and is distributed under the name \"{derived}\" "
                        f"(name table and catalog), because the original declares the Reserved Font Name "
                        f"'{rfn}'.\n"))
                    break
        man_path.write_text(json.dumps(man, indent=2, ensure_ascii=("\\u00" in raw)) + "\n")
    print("renamed:", ", ".join(changed) or "nothing (already renamed)")
    bad = [k for k, t in TARGETS.items() if _ns(t[3]) in _ns(t[1])]
    for k, (up, der, _, rfn, _) in TARGETS.items():
        print(f"  {up:18} RFN={rfn!r:18} derived={der!r:16} {'CONTAINS RFN' if k in bad else 'ok'}")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
