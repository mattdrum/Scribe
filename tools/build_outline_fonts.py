#!/usr/bin/env python3
"""Instantiate and subset the V1 outline-font table (library 11, FONT ids 20-39).

Reads the official-variable sources listed in the manifest recipe (local copies
or downloaded files), writes static Latin+symbol subsets, SHA-256 pins, and
OFL licence files into scribe/fonts/outline-v1/. Re-run after changing the
subset or the source versions. The generated TTFs are the pinned receiver
assets; the variable sources are not checked in.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "scribe/fonts/outline-v1"

# Source variable fonts (Google Fonts / Noto packages already on the build box).
# SHA-256 of each source is recorded in the manifest so a rebuild can be audited.
SOURCES = {
    "NotoSans": "/usr/share/fonts/truetype/sand-box/google/Noto Sans/NotoSans-VariableFont_wdth,wght.ttf",
    "NotoSans-Italic": "/usr/share/fonts/truetype/sand-box/google/Noto Sans/NotoSans-Italic-VariableFont_wdth,wght.ttf",
    "NotoSerif": "/usr/share/fonts/truetype/sand-box/google/Noto Serif/NotoSerif-VariableFont_wdth,wght.ttf",
    "NotoSerif-Italic": "/usr/share/fonts/truetype/sand-box/google/Noto Serif/NotoSerif-Italic-VariableFont_wdth,wght.ttf",
    "NotoSansMono": "/usr/share/fonts/truetype/sand-box/google/Noto Sans Mono/NotoSansMono-VariableFont_wdth,wght.ttf",
    "DancingScript": "/usr/share/fonts/truetype/sand-box/google/Dancing Script/DancingScript-VariableFont_wght.ttf",
}

# Unicode coverage for the V1 Latin+symbols subset. Ham callsigns, punctuation,
# the SPEC §13.1 symbols ° ± ⌀ Ω λ, and common typographic extras. Not a CJK set.
UNICODES = []
UNICODES += list(range(0x20, 0x7F))
UNICODES += list(range(0xA0, 0x100))
UNICODES += [0x131, 0x152, 0x153, 0x160, 0x161, 0x178, 0x17D, 0x17E]
UNICODES += [0x2C6, 0x2DA, 0x2DC]
UNICODES += list(range(0x2010, 0x2016)) + list(range(0x2018, 0x201F))
UNICODES += [0x2020, 0x2021, 0x2022, 0x2026, 0x2030, 0x2032, 0x2033, 0x2044]
UNICODES += [0x20AC, 0x2122, 0x2126, 0x2190, 0x2191, 0x2192, 0x2193]
UNICODES += [0x2202, 0x2206, 0x2212, 0x2248, 0x2260, 0x2264, 0x2265, 0x2300]
UNICODES += [0x03A9, 0x03BB, 0x03C0]

# (font id, family key, style name, source key, axes, filename)
# Italic/bold-italic of Mono and Script alias in the runtime table; they are
# not written as duplicate files.
FACES = [
    (20, "sans", "Regular", "NotoSans", {"wght": 400, "wdth": 100}, "NotoSans-Regular.ttf"),
    (21, "sans", "Bold", "NotoSans", {"wght": 700, "wdth": 100}, "NotoSans-Bold.ttf"),
    (22, "sans", "Italic", "NotoSans-Italic", {"wght": 400, "wdth": 100}, "NotoSans-Italic.ttf"),
    (23, "sans", "Bold Italic", "NotoSans-Italic", {"wght": 700, "wdth": 100}, "NotoSans-BoldItalic.ttf"),
    (24, "serif", "Regular", "NotoSerif", {"wght": 400, "wdth": 100}, "NotoSerif-Regular.ttf"),
    (25, "serif", "Bold", "NotoSerif", {"wght": 700, "wdth": 100}, "NotoSerif-Bold.ttf"),
    (26, "serif", "Italic", "NotoSerif-Italic", {"wght": 400, "wdth": 100}, "NotoSerif-Italic.ttf"),
    (27, "serif", "Bold Italic", "NotoSerif-Italic", {"wght": 700, "wdth": 100}, "NotoSerif-BoldItalic.ttf"),
    (28, "mono", "Regular", "NotoSansMono", {"wght": 400, "wdth": 100}, "NotoSansMono-Regular.ttf"),
    (29, "mono", "Bold", "NotoSansMono", {"wght": 700, "wdth": 100}, "NotoSansMono-Bold.ttf"),
    (36, "condensed", "Regular", "NotoSans", {"wght": 400, "wdth": 75}, "NotoSansCondensed-Regular.ttf"),
    (37, "condensed", "Bold", "NotoSans", {"wght": 700, "wdth": 75}, "NotoSansCondensed-Bold.ttf"),
    (38, "condensed", "Italic", "NotoSans-Italic", {"wght": 400, "wdth": 75}, "NotoSansCondensed-Italic.ttf"),
    (39, "condensed", "Bold Italic", "NotoSans-Italic", {"wght": 700, "wdth": 75}, "NotoSansCondensed-BoldItalic.ttf"),
    (32, "script", "Regular", "DancingScript", {"wght": 400}, "DancingScript-Regular.ttf"),
    (33, "script", "Bold", "DancingScript", {"wght": 700}, "DancingScript-Bold.ttf"),
]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def instantiate(src: Path, axes: dict) -> TTFont:
    font = TTFont(src, lazy=False)
    if "fvar" in font:
        font = instantiateVariableFont(font, axes, overlap=True, updateFontNames=True)
    return font


def subset_font(font: TTFont, dest: Path) -> None:
    options = subset.Options(
        layout_features=["kern", "mark", "mkmk", "ccmp", "locl"],
        hinting=False,
        recommended_glyphs=True,
        notdef_outline=True,
        recalc_bounds=True,
        recalc_timestamp=False,
        drop_tables=["DSIG", "FFTM"],
    )
    # Keep pair kerning; drop ligatures so a string's width is advances + kern
    # only, which is easier to test and is independent of the shaper.
    unicodes = set(UNICODES)
    unicodes.add(0x0000)
    subsetter = subset.Subsetter(options=options)
    subsetter.populate(unicodes=unicodes)
    subsetter.subset(font)
    font.flavor = None
    dest.parent.mkdir(parents=True, exist_ok=True)
    font.save(dest)
    font.close()


def main() -> int:
    missing = [k for k, p in SOURCES.items() if not Path(p).is_file()]
    if missing:
        print("missing source fonts:", ", ".join(missing), file=sys.stderr)
        return 1
    OUT.mkdir(parents=True, exist_ok=True)
    sources = {}
    for key, path in SOURCES.items():
        p = Path(path)
        font = TTFont(p)
        names = {r.nameID: r.toUnicode() for r in font["name"].names if r.langID in (0, 1033) and r.nameID in (3, 5)}
        font.close()
        sources[key] = {
            "distribution": names.get(5, key) + " (" + key + ")",
            "origin": "Google Fonts variable source used to instantiate this table",
            "sha256": sha256(p),
            "unique_name": names.get(3, ""),
            "version": names.get(5, ""),
            "bytes": p.stat().st_size,
        }

    faces = []
    for fid, family, style, src_key, axes, filename in FACES:
        dest = OUT / filename
        font = instantiate(Path(SOURCES[src_key]), axes)
        subset_font(font, dest)
        os2_font = TTFont(dest)
        cap = int(getattr(os2_font["OS/2"], "sCapHeight", 0) or 0)
        upem = int(os2_font["head"].unitsPerEm)
        nglyphs = len(os2_font.getGlyphOrder())
        os2_font.close()
        rec = {
            "id": fid,
            "family": family,
            "style": style,
            "file": filename,
            "source": src_key,
            "axes": axes,
            "sha256": sha256(dest),
            "bytes": dest.stat().st_size,
            "units_per_em": upem,
            "cap_height": cap,
            "glyphs": nglyphs,
            "license": "OFL-1.1",
        }
        faces.append(rec)
        print(f"{fid:2d} {filename:32s} {rec['bytes']:6d} B  {rec['sha256'][:16]}…  cap={cap} glyphs={nglyphs}")

    # Aliases: no italic exists for Noto Sans Mono or Dancing Script.
    aliases = {
        30: 28,  # mono italic → mono regular
        31: 29,  # mono bold italic → mono bold
        34: 32,  # script italic → script regular
        35: 33,  # script bold italic → script bold
    }

    manifest = {
        "library": {
            "id": 11,
            "name": "outline-fonts",
            "version": 1,
            "provisional": True,
            "description": "Pinned open-licensed outline fonts for FONT ids 20-39. Fonts 0-19 remain Hershey (library 1).",
        },
        "subset": {
            "script": "Latin plus punctuation and the SPEC symbols ° ± ⌀ Ω λ and a short maths/currency set",
            "unicodes": [f"U+{u:04X}" for u in UNICODES],
            "layout_features": ["kern", "mark", "mkmk", "ccmp", "locl"],
            "ligatures": "dropped, so width = glyph advances + pair kerning",
            "hinting": "stripped",
        },
        "sources": sources,
        "faces": faces,
        "aliases": {str(k): v for k, v in aliases.items()},
        "fallback_hershey": {
            "20": 0, "21": 1, "22": 0, "23": 1,
            "24": 5, "25": 6, "26": 7, "27": 8,
            "28": 0, "29": 1, "30": 0, "31": 1,
            "32": 9, "33": 10, "34": 9, "35": 10,
            "36": 0, "37": 1, "38": 0, "39": 1,
        },
        "rebuild": "python tools/build_outline_fonts.py",
    }
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print("wrote", OUT / "manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
