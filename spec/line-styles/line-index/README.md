# Line and shape style index (ADR 0016 prototype, widened by ADR v02-12)

Update for 0.2 (ADR v02-12, `docs/adr/v02-reorganization/v02-12-line-styles.md`): `kinds_v02.py` adds the new kinds, and the sheet shows them in new families. The sheet and `index.json` label kinds with their **0.2 kind ids** (`spec/line-styles/catalogue_v02.py`); `adr0016_lstyle_id` keeps the old ADR 0016 selection id for reference. Swatch file names `kindNN_*` keep the prototype numbering. The visual style sheet for Matthew is `../style-sheet/`.

Graphical index of every proposed line kind, end marker, paint option, closed-shape case and
motion frame. Drawn with SCRIBE's own `Builder` and renderer (polylines, polygons, circles, `DASH`,
`MARKERS` for types 1-5). The new kinds are not in the format yet: `lineproto.py` is a small
reference prototype that turns a path or closed outline into ordinary SCRIBE ops.

| file | what |
|---|---|
| `line-index.png` | overview contact sheet (1800 x 3924) |
| `line-index.svg` | the same sheet as SVG (SCRIBE `to_svg`) |
| `swatches/*.svg` | one small SVG per swatch (editor picker tiles): `kindNN_*` (58), `marker{type}_s{size}` (39), tone/gradient/glow/width/alpha (7), `shape_*` (8), `wshape_*` (6) |
| `index.json` | picker manifest: file, section, kind, family, label, LSTYLE id, bytes |
| `lineproto.py`, `kinds.py`, `build_index.py` | prototype geometry, kind registry, index builder |

Rebuild (read-only source clone, writes only here):

    python spec/line-styles/line-index/build_index.py

Prototype notes: coordinates are rounded to integer grid units at a 300 x 64 swatch size, dash arrays are
integers (so closed-shape seams are close, not exact), the along-path gradient is drawn as short solid
segments, and colours are tuned RGB (the registry uses standard-palette paints). Frames show
t = 0, T/4, T/2, 3T/4 of a stated signed speed; the first cell of each row is the static default.

**v02-12 update (tiers, kinds 168 to 197).** art_d.py adds the 30 fence, tree, coin and novelty kinds (ids 168 to 197; 196 kinds in all). Kinds are BUILT-IN (hand-coded in receivers) or RECIPE (data in the bundled library, drawn by one generic engine): recipes.py is the prototype engine, ../recipes/ holds the library entries for 128, 130 and 131 as JSON, and ../recipes/check_recipes.py proves the engine draws the same pixels as the hand-coded art_b.py recipes. catalogue_v02.py has tier(i) and controls(i), which map every kind onto WIDTH, PATTERN SIZE and SPACING (ADR section 0.1). The art_*.py recipes take the stroke width as the module-level WIDTH multiplier (art_b.WIDTH, art_w.WIDTH).
