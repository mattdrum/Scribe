#!/usr/bin/env python3
"""Build the 43 further bundled outline families (FONT ids 40-211, blocks of four).

All of them are bundled with every full receiver (Matthew: "No optional packs. Include it all.").
The style-group directories are a build convenience only.

The bundled core (scribe/fonts/outline-v1/, ids 20-39) is built by
tools/build_outline_fonts.py and is NOT touched here, so its pins stay put.

Each optional pack is a directory under scribe/fonts/outline-packs/<pack>/ with
its own manifest.json listing families, the four style ids of each family,
per-file SHA-256 pins, the SHA-256 of each source, and the licence of each
source. scribe/fonts/outline-packs/catalog.json indexes the packs and is the
append-only id registry (ids are never reused; new families are appended after
the last block).

Sources are the Google Fonts copies under /usr/share/fonts/truetype/sand-box/google.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[1]
CORE = ROOT / "scribe/fonts/outline-v1"
OUT = ROOT / "scribe/fonts/outline-packs"
SRC = Path("/usr/share/fonts/truetype/sand-box/google")
# Full Apache 2.0 text, if the build box has the Debian common-licenses copy.
APACHE_TEXT = Path("/usr/share/common-licenses/Apache-2.0")

# Same subset as the core (copied from the core manifest so the two stay identical).
CORE_MANIFEST = json.loads((CORE / "manifest.json").read_text())
UNICODES = [int(u[2:], 16) for u in CORE_MANIFEST["subset"]["unicodes"]]

# Hershey faces used when an outline face is missing: (regular, bold, italic, bold italic)
H_SANS = (0, 1, 0, 1)
H_SERIF = (5, 6, 7, 8)
H_SCRIPT = (9, 10, 9, 10)

# Packs. Each family: (label, key, style group, source files by style, licence, hershey fallback)
# source files: dict style -> (relative path, axes or None). Styles: R B I BI.
# A missing style is an alias (see ALIAS_ORDER).
G = SRC


def var(path, **axes):
    return (path, axes or None)


def stat(path):
    return (path, None)


FAMILIES = [
    # ---- pack "text": extra reading faces (sans, serif, mono) ---------------
    ("text", "Inter", "inter", "sans", "OFL-1.1", H_SANS, {
        "R": var("Inter/Inter-VariableFont_opsz,wght.ttf", wght=400, opsz=14),
        "B": var("Inter/Inter-VariableFont_opsz,wght.ttf", wght=700, opsz=14),
        "I": var("Inter/Inter-Italic-VariableFont_opsz,wght.ttf", wght=400, opsz=14),
        "BI": var("Inter/Inter-Italic-VariableFont_opsz,wght.ttf", wght=700, opsz=14)}),
    ("text", "Roboto", "roboto", "sans", "OFL-1.1", H_SANS, {
        "R": var("Roboto/Roboto-VariableFont_wdth,wght.ttf", wght=400, wdth=100),
        "B": var("Roboto/Roboto-VariableFont_wdth,wght.ttf", wght=700, wdth=100),
        "I": var("Roboto/Roboto-Italic-VariableFont_wdth,wght.ttf", wght=400, wdth=100),
        "BI": var("Roboto/Roboto-Italic-VariableFont_wdth,wght.ttf", wght=700, wdth=100)}),
    ("text", "Source Sans 3", "source-sans-3", "sans", "OFL-1.1", H_SANS, {
        "R": var("Source Sans 3/SourceSans3-VariableFont_wght.ttf", wght=400),
        "B": var("Source Sans 3/SourceSans3-VariableFont_wght.ttf", wght=700),
        "I": var("Source Sans 3/SourceSans3-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("Source Sans 3/SourceSans3-Italic-VariableFont_wght.ttf", wght=700)}),
    ("text", "IBM Plex Sans", "ibm-plex-sans", "sans", "OFL-1.1", H_SANS, {
        "R": var("IBM Plex Sans/IBMPlexSans-VariableFont_wdth,wght.ttf", wght=400, wdth=100),
        "B": var("IBM Plex Sans/IBMPlexSans-VariableFont_wdth,wght.ttf", wght=700, wdth=100),
        "I": var("IBM Plex Sans/IBMPlexSans-Italic-VariableFont_wdth,wght.ttf", wght=400, wdth=100),
        "BI": var("IBM Plex Sans/IBMPlexSans-Italic-VariableFont_wdth,wght.ttf", wght=700, wdth=100)}),
    ("text", "Atkinson Hyperlegible", "atkinson-hyperlegible", "sans", "OFL-1.1", H_SANS, {
        "R": stat("Atkinson Hyperlegible/AtkinsonHyperlegible-Regular.ttf"),
        "B": stat("Atkinson Hyperlegible/AtkinsonHyperlegible-Bold.ttf"),
        "I": stat("Atkinson Hyperlegible/AtkinsonHyperlegible-Italic.ttf"),
        "BI": stat("Atkinson Hyperlegible/AtkinsonHyperlegible-BoldItalic.ttf")}),
    ("text", "Libre Baskerville", "libre-baskerville", "serif", "OFL-1.1", H_SERIF, {
        "R": var("Libre Baskerville/LibreBaskerville-VariableFont_wght.ttf", wght=400),
        "B": var("Libre Baskerville/LibreBaskerville-VariableFont_wght.ttf", wght=700),
        "I": var("Libre Baskerville/LibreBaskerville-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("Libre Baskerville/LibreBaskerville-Italic-VariableFont_wght.ttf", wght=700)}),
    ("text", "Lora", "lora", "serif", "OFL-1.1", H_SERIF, {
        "R": var("Lora/Lora-VariableFont_wght.ttf", wght=400),
        "B": var("Lora/Lora-VariableFont_wght.ttf", wght=700),
        "I": var("Lora/Lora-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("Lora/Lora-Italic-VariableFont_wght.ttf", wght=700)}),
    ("text", "Merriweather", "merriweather", "serif", "OFL-1.1", H_SERIF, {
        "R": var("Merriweather/Merriweather-VariableFont_opsz,wdth,wght.ttf", wght=400, wdth=100, opsz=18),
        "B": var("Merriweather/Merriweather-VariableFont_opsz,wdth,wght.ttf", wght=700, wdth=100, opsz=18),
        "I": var("Merriweather/Merriweather-Italic-VariableFont_opsz,wdth,wght.ttf", wght=400, wdth=100, opsz=18),
        "BI": var("Merriweather/Merriweather-Italic-VariableFont_opsz,wdth,wght.ttf", wght=700, wdth=100, opsz=18)}),
    ("text", "EB Garamond", "eb-garamond", "serif", "OFL-1.1", H_SERIF, {
        "R": var("EB Garamond/EBGaramond-VariableFont_wght.ttf", wght=400),
        "B": var("EB Garamond/EBGaramond-VariableFont_wght.ttf", wght=700),
        "I": var("EB Garamond/EBGaramond-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("EB Garamond/EBGaramond-Italic-VariableFont_wght.ttf", wght=700)}),
    ("text", "JetBrains Mono", "jetbrains-mono", "mono", "OFL-1.1", H_SANS, {
        "R": var("JetBrains Mono/JetBrainsMono-VariableFont_wght.ttf", wght=400),
        "B": var("JetBrains Mono/JetBrainsMono-VariableFont_wght.ttf", wght=700),
        "I": var("JetBrains Mono/JetBrainsMono-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("JetBrains Mono/JetBrainsMono-Italic-VariableFont_wght.ttf", wght=700)}),
    ("text", "IBM Plex Mono", "ibm-plex-mono", "mono", "OFL-1.1", H_SANS, {
        "R": stat("IBM Plex Mono/IBMPlexMono-Regular.ttf"),
        "B": stat("IBM Plex Mono/IBMPlexMono-Bold.ttf"),
        "I": stat("IBM Plex Mono/IBMPlexMono-Italic.ttf"),
        "BI": stat("IBM Plex Mono/IBMPlexMono-BoldItalic.ttf")}),
    ("text", "Source Code Pro", "source-code-pro", "mono", "OFL-1.1", H_SANS, {
        "R": var("Source Code Pro/SourceCodePro-VariableFont_wght.ttf", wght=400),
        "B": var("Source Code Pro/SourceCodePro-VariableFont_wght.ttf", wght=700),
        "I": var("Source Code Pro/SourceCodePro-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("Source Code Pro/SourceCodePro-Italic-VariableFont_wght.ttf", wght=700)}),
    ("text", "Roboto Mono", "roboto-mono", "mono", "OFL-1.1", H_SANS, {
        "R": var("Roboto Mono/RobotoMono-VariableFont_wght.ttf", wght=400),
        "B": var("Roboto Mono/RobotoMono-VariableFont_wght.ttf", wght=700),
        "I": var("Roboto Mono/RobotoMono-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("Roboto Mono/RobotoMono-Italic-VariableFont_wght.ttf", wght=700)}),
    # ---- pack "display": condensed, slab, rounded, display ----------------
    ("display", "Roboto Condensed", "roboto-condensed", "condensed", "Apache-2.0", H_SANS, {
        "R": var("Roboto Condensed/RobotoCondensed-VariableFont_wght.ttf", wght=400),
        "B": var("Roboto Condensed/RobotoCondensed-VariableFont_wght.ttf", wght=700),
        "I": var("Roboto Condensed/RobotoCondensed-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("Roboto Condensed/RobotoCondensed-Italic-VariableFont_wght.ttf", wght=700)}),
    ("display", "Barlow Condensed", "barlow-condensed", "condensed", "OFL-1.1", H_SANS, {
        "R": stat("Barlow Condensed/BarlowCondensed-Regular.ttf"),
        "B": stat("Barlow Condensed/BarlowCondensed-Bold.ttf"),
        "I": stat("Barlow Condensed/BarlowCondensed-Italic.ttf"),
        "BI": stat("Barlow Condensed/BarlowCondensed-BoldItalic.ttf")}),
    ("display", "Oswald", "oswald", "condensed", "OFL-1.1", H_SANS, {
        "R": var("Oswald/Oswald-VariableFont_wght.ttf", wght=400),
        "B": var("Oswald/Oswald-VariableFont_wght.ttf", wght=700)}),
    ("display", "Roboto Slab", "roboto-slab", "slab", "Apache-2.0", H_SERIF, {
        "R": var("Roboto Slab/RobotoSlab-VariableFont_wght.ttf", wght=400),
        "B": var("Roboto Slab/RobotoSlab-VariableFont_wght.ttf", wght=700)}),
    ("display", "Zilla Slab", "zilla-slab", "slab", "OFL-1.1", H_SERIF, {
        "R": stat("Zilla Slab/ZillaSlab-Regular.ttf"),
        "B": stat("Zilla Slab/ZillaSlab-Bold.ttf"),
        "I": stat("Zilla Slab/ZillaSlab-Italic.ttf"),
        "BI": stat("Zilla Slab/ZillaSlab-BoldItalic.ttf")}),
    ("display", "Bitter", "bitter", "slab", "OFL-1.1", H_SERIF, {
        "R": var("Bitter/Bitter-VariableFont_wght.ttf", wght=400),
        "B": var("Bitter/Bitter-VariableFont_wght.ttf", wght=700),
        "I": var("Bitter/Bitter-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("Bitter/Bitter-Italic-VariableFont_wght.ttf", wght=700)}),
    ("display", "Nunito", "nunito", "rounded", "OFL-1.1", H_SANS, {
        "R": var("Nunito/Nunito-VariableFont_wght.ttf", wght=400),
        "B": var("Nunito/Nunito-VariableFont_wght.ttf", wght=700),
        "I": var("Nunito/Nunito-Italic-VariableFont_wght.ttf", wght=400),
        "BI": var("Nunito/Nunito-Italic-VariableFont_wght.ttf", wght=700)}),
    ("display", "Comfortaa", "comfortaa", "rounded", "OFL-1.1", H_SANS, {
        "R": var("Comfortaa/Comfortaa-VariableFont_wght.ttf", wght=400),
        "B": var("Comfortaa/Comfortaa-VariableFont_wght.ttf", wght=700)}),
    ("display", "Fredoka", "fredoka", "rounded", "OFL-1.1", H_SANS, {
        "R": var("Fredoka/Fredoka-VariableFont_wdth,wght.ttf", wght=400, wdth=100),
        "B": var("Fredoka/Fredoka-VariableFont_wdth,wght.ttf", wght=700, wdth=100)}),
    ("display", "Bebas Neue", "bebas-neue", "display", "OFL-1.1", H_SANS, {
        "R": stat("Bebas Neue/BebasNeue-Regular.ttf")}),
    ("display", "Anton", "anton", "display", "OFL-1.1", H_SANS, {
        "R": stat("Anton/Anton-Regular.ttf")}),
    ("display", "Cinzel", "cinzel", "display", "OFL-1.1", H_SERIF, {
        "R": var("Cinzel/Cinzel-VariableFont_wght.ttf", wght=400),
        "B": var("Cinzel/Cinzel-VariableFont_wght.ttf", wght=700)}),
    ("display", "Staatliches", "staatliches", "display", "OFL-1.1", H_SANS, {
        "R": stat("Staatliches/Staatliches-Regular.ttf")}),
    # ---- pack "script": script and handwriting -----------------------------
    ("script", "Pacifico", "pacifico", "script", "OFL-1.1", H_SCRIPT, {
        "R": stat("Pacifico/Pacifico-Regular.ttf")}),
    ("script", "Great Vibes", "great-vibes", "script", "OFL-1.1", H_SCRIPT, {
        "R": stat("Great Vibes/GreatVibes-Regular.ttf")}),
    ("script", "Lobster", "lobster", "script", "OFL-1.1", H_SCRIPT, {
        "R": stat("Lobster/Lobster-Regular.ttf")}),
    ("script", "Caveat", "caveat", "handwriting", "OFL-1.1", H_SCRIPT, {
        "R": var("Caveat/Caveat-VariableFont_wght.ttf", wght=400),
        "B": var("Caveat/Caveat-VariableFont_wght.ttf", wght=700)}),
    ("script", "Patrick Hand", "patrick-hand", "handwriting", "OFL-1.1", H_SCRIPT, {
        "R": stat("Patrick Hand/PatrickHand-Regular.ttf")}),
    ("script", "Kalam", "kalam", "handwriting", "OFL-1.1", H_SCRIPT, {
        "R": stat("Kalam/Kalam-Regular.ttf"),
        "B": stat("Kalam/Kalam-Bold.ttf")}),
    # ---- pack "specialty": stencil, typewriter, retro/pixel, technical -----
    ("specialty", "Allerta Stencil", "allerta-stencil", "stencil", "OFL-1.1", H_SANS, {
        "R": stat("Allerta Stencil/AllertaStencil-Regular.ttf")}),
    ("specialty", "Black Ops One", "black-ops-one", "stencil", "OFL-1.1", H_SANS, {
        "R": stat("Black Ops One/BlackOpsOne-Regular.ttf")}),
    ("specialty", "Courier Prime", "courier-prime", "typewriter", "OFL-1.1", H_SANS, {
        "R": stat("Courier Prime/CourierPrime-Regular.ttf"),
        "B": stat("Courier Prime/CourierPrime-Bold.ttf"),
        "I": stat("Courier Prime/CourierPrime-Italic.ttf"),
        "BI": stat("Courier Prime/CourierPrime-BoldItalic.ttf")}),
    ("specialty", "Special Elite", "special-elite", "typewriter", "Apache-2.0", H_SANS, {
        "R": stat("Special Elite/SpecialElite-Regular.ttf")}),
    ("specialty", "Press Start 2P", "press-start-2p", "retro-pixel", "OFL-1.1", H_SANS, {
        "R": stat("Press Start 2P/PressStart2P-Regular.ttf")}),
    ("specialty", "VT323", "vt323", "retro-pixel", "OFL-1.1", H_SANS, {
        "R": stat("VT323/VT323-Regular.ttf")}),
    ("specialty", "Pixelify Sans", "pixelify-sans", "retro-pixel", "OFL-1.1", H_SANS, {
        "R": var("Pixelify Sans/PixelifySans-VariableFont_wght.ttf", wght=400),
        "B": var("Pixelify Sans/PixelifySans-VariableFont_wght.ttf", wght=700)}),
    ("specialty", "B612", "b612", "technical", "OFL-1.1", H_SANS, {
        "R": stat("B612/B612-Regular.ttf"),
        "B": stat("B612/B612-Bold.ttf"),
        "I": stat("B612/B612-Italic.ttf"),
        "BI": stat("B612/B612-BoldItalic.ttf")}),
    ("specialty", "Orbitron", "orbitron", "technical", "OFL-1.1", H_SANS, {
        "R": var("Orbitron/Orbitron-VariableFont_wght.ttf", wght=400),
        "B": var("Orbitron/Orbitron-VariableFont_wght.ttf", wght=700)}),
    ("specialty", "Rajdhani", "rajdhani", "technical", "OFL-1.1", H_SANS, {
        "R": stat("Rajdhani/Rajdhani-Regular.ttf"),
        "B": stat("Rajdhani/Rajdhani-Bold.ttf")}),
    ("specialty", "Chakra Petch", "chakra-petch", "technical", "OFL-1.1", H_SANS, {
        "R": stat("Chakra Petch/ChakraPetch-Regular.ttf"),
        "B": stat("Chakra Petch/ChakraPetch-Bold.ttf"),
        "I": stat("Chakra Petch/ChakraPetch-Italic.ttf"),
        "BI": stat("Chakra Petch/ChakraPetch-BoldItalic.ttf")}),
]

PACK_INFO = {
    "text": "Extra reading faces: sans, serif and monospace.",
    "display": "Condensed, slab, rounded and display faces for titles and banners.",
    "script": "Script and handwriting faces.",
    "specialty": "Stencil, typewriter, retro/pixel and technical/label faces.",
}

STYLE_NAMES = {"R": "Regular", "B": "Bold", "I": "Italic", "BI": "Bold Italic"}
STYLE_OFFSET = {"R": 0, "B": 1, "I": 2, "BI": 3}
# When a style has no source, alias to the first available of these.
ALIAS_ORDER = {"R": ["R"], "B": ["B", "R"], "I": ["I", "R"], "BI": ["BI", "B", "I", "R"]}

FIRST_PACK_ID = 40
BLOCK = 4


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def license_of(font: TTFont) -> tuple[str, str, str]:
    n = {r.nameID: r.toUnicode() for r in font["name"].names}
    lic = n.get(13, "")
    url = n.get(14, "")
    if "Apache" in lic or "apache.org" in url:
        kind = "Apache-2.0"
    elif "Open Font License" in lic or "openfontlicense" in url:
        kind = "OFL-1.1"
    else:
        kind = "UNKNOWN"
    rfn = ""
    m = re.search(r"Reserved Font Name[s]?\s*(.*)", n.get(0, ""), re.S)
    if m:
        rfn = m.group(1).strip().split("\n")[0].strip()
    return kind, n.get(0, "").replace("\n", " ").strip(), rfn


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
    unicodes = set(UNICODES) | {0}
    s = subset.Subsetter(options=options)
    s.populate(unicodes=unicodes)
    s.subset(font)
    font.flavor = None
    dest.parent.mkdir(parents=True, exist_ok=True)
    font.save(dest)
    font.close()


def cap_height(path: Path) -> tuple[int, int, int, str]:
    f = TTFont(path)
    upem = int(f["head"].unitsPerEm)
    cap = int(getattr(f["OS/2"], "sCapHeight", 0) or 0)
    how = "OS/2 sCapHeight"
    gs = f.getGlyphSet()
    cm = f.getBestCmap() or {}
    bounds = None
    if ord("H") in cm:
        bp = BoundsPen(gs)
        gs[cm[ord("H")]].draw(bp)
        bounds = bp.bounds
    if bounds and (cap <= 0 or abs(bounds[3] - cap) > 0.15 * cap):
        cap = int(round(bounds[3]))
        how = "top of glyph H (OS/2 sCapHeight missing or inconsistent)"
    f.close()
    return cap, upem, len(TTFont(path, lazy=True).getGlyphOrder()), how


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    packs: dict[str, dict] = {}
    catalog_fams = []
    next_id = FIRST_PACK_ID
    problems = []
    for pack, label, key, group, lic, hershey, styles in FAMILIES:
        base = next_id
        next_id += BLOCK
        pdir = OUT / pack
        pdir.mkdir(parents=True, exist_ok=True)
        pk = packs.setdefault(pack, {"sources": {}, "faces": [], "aliases": {}, "families": [], "licenses": {}})
        ids = {s: base + STYLE_OFFSET[s] for s in "R B I BI".split()}
        made = {}
        for s in ("R", "B", "I", "BI"):
            if s not in styles:
                continue
            rel, axes = styles[s]
            src = G / rel
            if not src.is_file():
                problems.append(f"missing source {src}")
                continue
            font = TTFont(src, lazy=False)
            kind, copyright_, rfn = license_of(font)
            if kind != lic:
                problems.append(f"{label}: licence in name table {kind} != declared {lic}")
            src_key = Path(rel).stem
            if src_key not in pk["sources"]:
                names = {r.nameID: r.toUnicode() for r in font["name"].names}
                lic_file = f"licenses/{'OFL' if lic == 'OFL-1.1' else 'Apache-2.0'}-{key}.txt"
                pk["sources"][src_key] = {
                    "distribution": names.get(5, "") + " (" + Path(rel).name + ")",
                    "origin": "Google Fonts package",
                    "sha256": sha256(src),
                    "unique_name": names.get(3, ""),
                    "version": names.get(5, ""),
                    "bytes": src.stat().st_size,
                    "license": lic,
                    "license_file": lic_file,
                    "copyright": copyright_,
                    "reserved_font_name": rfn or None,
                }
                write_license(font, pdir / lic_file, lic, copyright_)
                pk["licenses"][src_key] = lic_file
            if axes and "fvar" in font:
                font = instantiateVariableFont(font, axes, overlap=True, updateFontNames=True)
            suffix = {"R": "Regular", "B": "Bold", "I": "Italic", "BI": "BoldItalic"}[s]
            fname = f"{''.join(w if any(c.isupper() for c in w[1:]) else w.capitalize() for w in label.split())}-{suffix}.ttf"
            dest = pdir / fname
            subset_font(font, dest)
            cap, upem, ng, how = cap_height(dest)
            rec = {
                "id": ids[s], "family": key, "style": STYLE_NAMES[s], "file": fname,
                "source": src_key, "axes": axes or {}, "sha256": sha256(dest),
                "bytes": dest.stat().st_size, "units_per_em": upem, "cap_height": cap,
                "cap_height_source": how, "glyphs": ng, "license": lic,
            }
            pk["faces"].append(rec)
            made[s] = ids[s]
            print(f"{ids[s]:3d} {pack:9s} {fname:34s} {rec['bytes']:6d} B cap={cap} ({how[:3]}) glyphs={ng}")
        aliases = {}
        for s in ("R", "B", "I", "BI"):
            if s in made:
                continue
            for cand in ALIAS_ORDER[s]:
                if cand in made:
                    aliases[ids[s]] = made[cand]
                    break
        pk["aliases"].update({str(k): v for k, v in aliases.items()})
        fam_rec = {"label": label, "key": key, "group": group, "pack": pack, "base": base,
                   "ids": {"regular": ids["R"], "bold": ids["B"], "italic": ids["I"], "bolditalic": ids["BI"]},
                   "license": lic,
                   "hershey_fallback": {"regular": hershey[0], "bold": hershey[1], "italic": hershey[2], "bolditalic": hershey[3]}}
        pk["families"].append(fam_rec)
        catalog_fams.append(fam_rec)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1

    catalog = {
        "id_scheme": {
            "block": BLOCK,
            "style_offsets": {"regular": 0, "bold": 1, "italic": 2, "bolditalic": 3},
            "hershey": "0-19 (library 1)",
            "outline": "20 and up, blocks of four, append-only",
            "bundled_core": "20-39 (5 families, scribe/fonts/outline-v1/)",
            "one_byte_font_ids": "0-127 (FONT is a ULEB; one byte covers 0-127)",
            "two_byte_from": 128,
            "next_free": next_id,
        },
        "core": {"pack": "core", "bundled": True, "dir": "../outline-v1", "ids": [20, 39]},
        "packs": [],
        "families": catalog_fams,
    }
    for pack, pk in packs.items():
        ids = [f["base"] for f in pk["families"]]
        man = {
            "pack": {"id": pack, "bundled": True, "description": PACK_INFO[pack],
                     "ids": [min(ids), max(ids) + 3]},
            "subset": CORE_MANIFEST["subset"],
            "sources": pk["sources"],
            "families": pk["families"],
            "faces": pk["faces"],
            "aliases": pk["aliases"],
            "rebuild": "python tools/build_outline_font_packs.py",
        }
        (OUT / pack / "manifest.json").write_text(json.dumps(man, indent=2, ensure_ascii=False) + "\n")
        total = sum(r["bytes"] for r in pk["faces"])
        catalog["packs"].append({"id": pack, "bundled": True, "description": PACK_INFO[pack],
                                 "dir": pack, "families": len(pk["families"]), "files": len(pk["faces"]),
                                 "ids": [min(ids), max(ids) + 3], "font_bytes": total})
    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=2, ensure_ascii=False) + "\n")
    for p in catalog["packs"]:
        print(p)
    print("next free id", next_id)
    return 0


def write_license(font: TTFont, dest: Path, lic: str, copyright_: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    n = {r.nameID: r.toUnicode() for r in font["name"].names}
    text = n.get(13, "")
    if lic == "OFL-1.1":
        # The name-table licence string is often abbreviated; use the full OFL text
        # from the core's Noto licence file, prefixed by this family's copyright.
        full = (CORE / "licenses/OFL-Noto.txt").read_text()
        body = full.split("\n", 1)[1]
        dest.write_text(copyright_ + "\n" + body)
    else:
        full = APACHE_TEXT.read_text() if APACHE_TEXT.is_file() else (text or "Licensed under the Apache License, Version 2.0.")
        dest.write_text(copyright_ + "\n\n" + full.lstrip())


if __name__ == "__main__":
    raise SystemExit(main())
