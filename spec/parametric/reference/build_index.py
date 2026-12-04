#!/usr/bin/env python3
"""Rebuild the whole ADR 0017 visual index: textures, charts, PRIM + TFX, units, the emoji shortcut table, the SCRIBE stickers, math notation, diagrams and accessibility, and the merged index.json for the editor picker.

    /workspace/scribe-alpha-venv/bin/python build_index.py        (needs numpy, Pillow, cairosvg, Hershey-Fonts)

Outputs (this folder): texture-index.png/.svg, chart-index.png/.svg, prim-index.png/.svg, units-index.png/.svg, emoji-table-index.png/.svg, symbol-index.png/.svg, math-index.png/.svg, diagram-index.png/.svg,
swatches/*.svg, textures-v1.json, units-v1.json, vectors-units.json, emoji-table-v1.json, emoji-table-vectors.json, stickers-v1.json, stickers-vectors.json, index.json (+ index-*.json parts).
"""
import json, subprocess, sys
from pathlib import Path
HERE = Path(__file__).parent
for script in ("build_textures.py", "build_charts.py", "build_prim.py", "build_units.py", "build_emoji.py", "build_stickers.py", "build_math.py", "build_diagrams.py"):
    print("==", script); subprocess.run([sys.executable, str(HERE / script)], check=True, cwd=HERE)
parts = []
for f in ("index-textures.json", "index-charts.json", "index-prim.json", "index-units.json", "index-emoji.json", "index-symbols.json", "index-math.json", "index-diagrams.json"):
    parts += json.loads((HERE / f).read_text())
(HERE / "index.json").write_text(json.dumps(dict(
    adr="0017", note="entries for the editor picker; swatch files are relative to this folder. Texture swatches show the default look (96-128 px); "
    "chart and prim tiles are 300 px wide drawings; units rows have no per-row file (the whole registry is units-index.svg); emoji entries (the lexicon shortcut table) all point to emoji-table-index.svg; symbol entries (SCRIBE stickers, ids 1024-1216) point to a 128 px swatch SVG each",
    counts={k: sum(1 for p in parts if p["section"] == k) for k in ("texture", "chart", "prim", "tfx", "units", "emoji", "symbol", "math", "diagram")}, entries=parts), indent=1, ensure_ascii=False))
print("index.json", len(parts), "entries")
