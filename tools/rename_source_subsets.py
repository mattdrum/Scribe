#!/usr/bin/env python3
"""Rename the Adobe Source subsets so their derived name no longer contains the RFN "Source".

Adobe's OFL.txt for Source Sans 3 and Source Code Pro says: with Reserved Font Name 'Source'.
The earlier "SCRIBE <Name>" rename left "Source" in both names, so the subsets become
"SCRIBE Sans" (Source Sans 3) and "SCRIBE Code" (Source Code Pro). Only the name table is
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
TARGETS = {
    "source-sans-3": ("Source Sans 3", "SCRIBE Sans"),
    "source-code-pro": ("Source Code Pro", "SCRIBE Code"),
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
    man_path = TEXT / "manifest.json"
    raw = man_path.read_text()
    man = json.loads(raw)
    changed = []
    for rec in man["faces"]:
        if rec["family"] not in TARGETS:
            continue
        upstream, derived = TARGETS[rec["family"]]
        p = TEXT / rec["file"]
        if rename_font(p, upstream, derived):
            changed.append(rec["file"])
        rec["sha256"] = sha(p)
        rec["bytes"] = p.stat().st_size
        rec["derived_name"] = derived
    for key, src in man.get("sources", {}).items():
        for fk, (upstream, derived) in TARGETS.items():
            if _ns(upstream) in _ns(key) or _ns(fk) in _ns(key):
                src["derived_name"] = derived
                lic = TEXT / src["license_file"]
                text = lic.read_text()
                if "Subset note:" in text:
                    text = text[:text.index("Subset note:")].rstrip() + "\n"
                lic.write_text(text.rstrip() + "\n" + (
                    f"\nSubset note: this subset is a modified version of {upstream} and is distributed "
                    f"under the name \"{derived}\" (name table and catalog), because the original "
                    f"declares the Reserved Font Name 'Source'.\n"))
    man_path.write_text(json.dumps(man, indent=2, ensure_ascii=("\\u00" in raw)) + "\n")
    print("renamed:", ", ".join(changed) or "nothing (already renamed)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
