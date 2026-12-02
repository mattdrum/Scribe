"""Markdown for the README/wiki hero image, from the measured files in samples/hero/."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HERO = ROOT / "samples" / "hero"


def hero_markdown(prefix, include_hex=True):
    """`prefix` is what goes in front of samples/hero/... (a relative path or the raw URL)."""
    sbrd = HERO / "hero.sbrd"
    png = HERO / "hero.png"
    if not (sbrd.exists() and png.exists()):
        return ""
    n, m = sbrd.stat().st_size, png.stat().st_size
    from struct import unpack
    w, h = unpack(">II", png.read_bytes()[16:24])
    lines = [
        f"![SCRIBE hero: a QSL card with a schematic, an imagery-and-contour map, splines, a chart and a table]({prefix}samples/hero/hero.png)",
        "",
        f"*This image is **{n:,} bytes** of SCRIBE ([`hero.sbrd`]({prefix}samples/hero/hero.sbrd), {n - 8:,} bytes on the air). "
        f"PNG render at {w}×{h}: {m / 1000:,.0f} KB, **{m / n:,.0f}× smaller**. "
        "A schematic, a contour map, splines, text, symbols, a chart and a table, all drawn by the receiver.*",
        "",
        "*The aerial imagery under the map and the contour lines come from the receiver's own basemap and elevation data, "
        "not from those bytes (imagery: USDA, USGS The National Map, public domain; contours: SRTM, public domain). "
        "A receiver without them still draws every vector and says so. See Imagery credits below.*",
        "",
    ]
    if include_hex:
        dump = (HERO / "hero.hex").read_text().rstrip("\n")
        lines += [f"<details><summary>The actual {n:,} bytes (hex dump of <code>hero.sbrd</code>)</summary>", "",
                  "```text", dump, "```", "",
                  f"[Disassembly]({prefix}samples/hero/hero.asm) of the same bytes.", "", "</details>", ""]
    return "\n".join(lines)
