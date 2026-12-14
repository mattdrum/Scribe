# ADR draft: textures, fill patterns, paint transforms and 3D paints

**Status:** DRAFT for Matthew. Design and prototype only. Nothing is committed, merged or tagged.
**Date:** 2026-12-07
**Owner's go-ahead:** Matthew, "go ahead with 1-4" (items 1–4), plus the steering notes on 3D paints, face groups and paint granularity.
**Spec:** `spec/scribe-1.0.md` §5 (paints: 24 HATCH, 25 PATTERN, 22 LINGRAD, 23 RADGRAD), §13 (Simple 3D, C0–C8).
**Numbering:** `data/opcode-map-0.2.csv` (0.2 full re-sort). This draft **renumbers nothing**. Every new op below is a proposal for a free slot, and the 0.2 plan assigns the final code.
**Freeze rule:** "v1.0 forever". Everything here targets 0.2, which can still change. No existing op's grammar changes except one optional extension inside HATCH, which is compatible because old renderers already treat unknown styles as "background only" (§2.3).

> **Slice 7 (Dec 14, 2026):** TEXTURE with all 127 ids, family T, HATCH 7/8, PFX and CONIC are built; see [v02-13](v02-13-texture-registry.md). M3PAINT, 3D mapping and the painter's tie-break are slice 8.
>
> **Folded into 0.2 (Dec 13, 2026).** This draft is now part of the 0.2 breaking release (ADR D20). It was copied from the 0.2 study folder. Files named in the table below (prototypes, panels) stay in that folder, except `texture-names.txt`, which is here as `data/texture-names-0.2.txt`. Decisions still open are listed in the ADR's open-decisions table.

Files in this folder:

| file | what |
|---|---|
| `texture-names.txt` | published slug list: 51 standards slugs (16 marked Lite) plus the 33 texture slugs used by the 3D catalog and a list of the 14 colour names the catalog uses |
| `contact-sheet.png` | panels 1–5: library textures, tilings at two sizes and three angles, 3D before/after, savings cards, 3D catalog materials |
| `3d-panel.png` | 3D tree and tower: before, textured, smooth, plain |
| `tilings.py`, `render2d.py`, `det.py` | integer prototype of the geometric tilings and the seeded stipple |
| `library.py` | renders any slug (ADR 0017 rows through ADR 0017's generator, new rows in the same format) |
| `proto3d.py`, `render3d_proto.py`, `texsample.py`, `renders3d.py` | 3D projection, painter's-order tie-break, Gouraud, 3D panel |
| `paintplan.py` | three-granularity paint-plan encoder, picks the smallest form |
| `savings/` | three savings cards (map shading, schematic section, form) and `measure.py` |

---

## 0. Summary of the decisions (plain English)

1. **One texture registry.** We use ADR 0017's `TEXTURE` (0x26) and its ids. The slugs in `texture-names.txt` are ADR 0017 ids: existing 1–100, plus new rows in 101–127 (ADR 0017's "reserved core"). Every id here is 1 byte. We do not create a second library.
2. **Free hatch angle** (item 1): two new HATCH styles, 7 (angled lines) and 8 (angled cross), each followed by one angle. HATCH keeps its fixed length because the angle's presence is decided by the style value. Styles 0–6 are byte-identical and cost the same as today (7 B).
3. **Pattern/hatch transform** (item 2): a new skippable op **PFX** on a **paint slot** (per-paint, not per-shape). It gives offset, rotation and scale, plus an "object anchor" flag so one slot follows each shape's own transform. Justification in §3.
4. **Geometric tilings** (item 3): TEXTURE presets (honeycomb 63, checker 101, brick 14, triangle 102, square grid 103, wave 104, zigzag 105, scales 96, diamond 106, basketweave 107), with a new generator family **T** (tiling). They get fg/bg colours through TEXTURE's `colors`, size through `scale`, angle through `angle`. So a tiling costs 5 B by default.
5. **Standard library** (item 4): 51 slugs (target was about 64; 27 ids in 101–127 are all there is in 1 byte). Lite subset = 16 slugs.
6. **Extras** (item 5): seeded stipple = TEXTURE 58 with the seed field (0–1 B extra). Conic (sweep) gradient = new paint op **CONIC** at 0x27: about 10 B for two stops.
7. **3D**: a new skippable op **M3PAINT** sets a *mode* (textured / plain / override), the *projection*, a *smooth* flag and a *paint plan* at three granularities (base, per group, per facet). Every paint is an ordinary paint reference, so library textures and tilings work on 3D faces. Named **face groups** let a library model ship default textures per group and a card override a group with one reference.
8. **Painter's-sort tie-break**: sort by (quantised mean depth, emission index). Both keys are integers, so Python and Rust draw crossing objects the same way.

---

## 1. Where the new ops slot into the 0.2 plan

| proposal | slot | grammar | why there |
|---|---|---|---|
| HATCH styles 7, 8 (angled), 9 (stipple-hatch) | inside 0x24 HATCH | fixed, unchanged length (§2) | style byte has free values; no new opcode |
| **CONIC** | **0x27** paint family | fixed: `u slot, s cx cy, s start, stops` | 0x27 is the next free paint slot after 0x26 TEXTURE |
| new rows in TEXTURE ids 101–127; new family **T** | 0x26 TEXTURE | ADR 0017 wire | ids 101–127 are "reserved core" in ADR 0017 |
| **PFX** paint transform | **0xDA** skippable | `code u len body` | 0xDA is free in "skippable: records and data"; plan rule D3: later additions go to the skippable block |
| **M3PAINT** 3D paint plan | **0xDB** skippable | `code u len body` | 0xDB is free; skippable so old readers skip it and draw the flat 3D paint |
| face-group registry, texture-slug registry | library tables | 0 B on air | append-only, like ADR 0013 library objects |

A decoder that does not know PFX or M3PAINT skips them by length and draws what it would draw today. 3D faces fall back to the model's own solid paint (see §8.6).

---

## 2. Item 1: free hatch angle

### 2.1 Encoding (inside 0x24 HATCH)

Today: `HATCH u slot, b style, u spacing, u width/2, u fg, u bg`, styles 0 horizontal, 1 vertical, 2 "/", 3 "\", 4 cross, 5 diagonal cross, 6 dots. (7 B with the opcode for slots and spacing that fit in 1 B.)

Proposed extra styles:

| style | meaning | extra bytes after `bg` |
|---:|---|---|
| 7 | angled lines | `s angle` |
| 8 | angled cross (lines at `angle` and `angle + 256`) | `s angle` |
| 9 | seeded stipple as a hatch (optional, see §6.1) | `u seed, u density` |

Angle: 1/1024 turn, clockwise on screen, 0 = horizontal lines. The same convention as `ROTATE`, `ARC` and TEXTURE's angle.

The style value tells the decoder whether extra bytes follow, so HATCH stays a fixed-grammar op with a style-dependent tail. This is the same trick LINGRAD already uses with `stops`. Styles 10–127 reserved. 128–255 reserved.

### 2.2 Byte cost (measured varint sizes)

| angle | s bytes | total HATCH |
|---|---:|---:|
| existing styles 0–6 | 0 | **7 B** (unchanged) |
| 15° (43) | 1 | 8 B |
| 30° (85) | 2 | 9 B |
| 45° (128) | 2 | 9 B (or style 2, 7 B) |
| 60° (171) | 2 | 9 B |
| 90° (256) | 2 | 9 B (or style 1, 7 B) |

So 45° and 90° keep using the existing styles at 7 B. The free angle is only paid for when needed.

### 2.3 Old receivers

In the Python renderer an unknown hatch style paints only the background (`{...}.get(style, "")`), so an old receiver shows a flat background-colour shape, not garbage, and the stream still parses because the extra angle byte is only read when the style says so. **Caveat:** an old decoder that does not know styles 7–9 would misread the tail as the next op. Because HATCH is outside the skippable block, a new style is only safe **before 1.0**, which is the case for 0.2. Alternative if Matthew wants zero risk: put angled hatch into PFX rotation instead (§3), which is skippable; cost 4 B more (§3.3).

### 2.4 Render rules (pixel-identical)

- Sample point: pixel centre in canvas grid units, Q16.16 (as ADR 0017 §C.3 "texture space").
- Rotate the point by −angle with the 1024-entry Q15 sine table (`spec/library/sin1024.json`).
- Line coordinate `t = y'` (rotated). Line coverage: `dist(t, k·spacing) · 2 ≤ width`, with `dist` = distance to the nearest multiple of `spacing`, computed by floor-mod.
- Style 8 adds the perpendicular family: `t2 = x'`.
- Spacing and width: as today (grid units; `width/2` field).
- Supersampling is the renderer's choice for anti-aliasing, but the **coverage test at sample centres is normative**, so both renderers agree when both use the same sample grid (for example 4×4).

---

## 3. Item 2: pattern and hatch transform (offset, scale, rotation, anchor)

### 3.1 Decision: **per-paint** (on the paint slot)

`PFX` (proposed 0xDA, skippable):

```
DA PFX = u len
         u slot          paint slot this transform belongs to (HATCH, PATTERN, TEXTURE, gradient)
         b flags
   bit 0  offset present   s ox, s oy     in 1/N grid units (N from CDIV), in the paint's own space
   bit 1  rotation present s angle        1/1024 turn, clockwise
   bit 2  scale present    u sx           scale ×256 (256 = 1:1)
   bit 3  sy present       u sy           else sy = sx
   bit 4  object anchor    the paint is positioned in the user space in effect where the shape is drawn
   bits 5–7 reserved (writer MUST NOT set)
```

Rules:
- A slot's PFX applies to later uses of that slot until another PFX for the same slot. Scoping by PUSH/POP as for drawing state.
- Default (no PFX): canvas origin, no rotation, scale 1. **Byte-identical to today.**
- **Object anchor** (bit 4): the sample point is transformed back by the inverse of the current user transform (the transform set by groups, `REPEAT`, `USE`) before the paint is evaluated. So one slot drawn inside two rotated groups follows each group's rotation, at **0 extra bytes per shape**.

### 3.2 Why per-paint and not per-shape

| | per-paint (PFX on slot) | per-shape (transform on every FILL/shape) |
|---|---|---|
| shapes sharing a look | 1 PFX for all | 1 transform per shape |
| follow the shape's own rotation | object-anchor flag, 0 B per shape | must repeat the shape's angle in each transform |
| different offsets for different shapes | redefine the slot with a new PFX later in the stream (no need to copy a big PATTERN tile) | natural |
| old readers | skip PFX; draw canvas-anchored | would need a new fill op outside skippable, or another skippable |
| cost for the common case | 4 B + fields, once | 2–6 B × shapes |

Measured anchor behaviour today: a square and a 45°-rotated square filled with the same horizontal HATCH both show horizontal lines, so paints are anchored to the canvas, not to the shape. That confirms the need for an explicit anchor choice.

**Recommendation:** per-paint. The only case where per-shape wins is many shapes with *different* offsets but the *same* tile; slot redefinition covers that without duplicating the tile.

### 3.3 Byte cost

| PFX use | bytes (code + len + slot + flags + fields) |
|---|---|
| object anchor only | 1+1+1+1 = **4 B** |
| rotation only (15°) | **5 B** |
| rotation only (30–90°) | **6 B** |
| offset + rotation + scale | 4 + 2·(1–2) + (1–2) + (1–2) ≈ **7–10 B** |

Angled hatch through PFX instead of style 7: HATCH 7 B + PFX 5–6 B = 12–13 B, versus 8–9 B for style 7. Style 7 is cheaper; PFX is the skippable alternative.

### 3.4 Render rules (pixel-identical)

For a pixel centre `P` (canvas grid units, Q16.16):
1. If object anchor: `P ← M⁻¹ P`, where `M` is the user transform at the point of use. `M` is built from integer translation, rotation (Q15 table) and scale/256. The inverse is computed in Q16.16 with 64-bit intermediates; the division rounds half away from zero.
2. `P ← P − (ox, oy)`.
3. `P ← R(−angle) P` (Q15 table).
4. `P ← (P.x · 256 / sx, P.y · 256 / sy)`, round half away from zero.
5. Evaluate the paint (hatch lines, PATTERN tile repeat, TEXTURE field) at `P`.

PATTERN tiles: tile coordinates wrap with floor-mod, so the tile repeats across the origin in all directions, as today.

---

## 4. Item 3: built-in geometric tilings

### 4.1 Encoding

Tilings are **TEXTURE presets** (0x26) in a new generator family **T (tiling)**. The family is a table of integer rules; each preset is a row.

| id | slug | rule (prototype `tilings.py`) |
|---:|---|---|
| 63 | tile-honeycomb | hex outlines; axial hex rounding (flat-topped), centre-to-vertex S |
| 101 | tile-checker | filled squares, S × S, `(i + j) odd` |
| 14 | tile-brick | running bond, bricks 2S × S, mortar width lw |
| 102 | tile-triangle | equilateral triangle grid, side S (families at 0°, 60°, 120° with exact √3 constants, no angle rounding) |
| 103 | tile-square-grid | lines at 0° and 90°, spacing S |
| 104 | tile-wave | sine rows, pitch S, amplitude S/4 (interpolated Q15 sine table) |
| 105 | tile-zigzag | triangle-wave rows, pitch S, amplitude S/4 |
| 96 | tile-scales | semicircle arcs, radius S/2, staggered rows |
| 106 | tile-diamond | lines at 45° and 135° |
| 107 | tile-basketweave | 2 × 2 blocks of two strips, alternating direction |

Parameters, all existing TEXTURE fields:
- **size** S: TEXTURE `scale` (grid units).
- **angle**: TEXTURE `angle` (1/1024 turn).
- **fg / bg**: TEXTURE `colors` (c1 = fg, c0 = bg).
- **line width**: TEXTURE `amount` (0–255 → lw = amount/255 · S/4); default per row (0.10 · S in the prototype).
- **seed** (stipple): TEXTURE `seed`.

Cost: **5 B** default definition (op, len, slot, preset, mask); +1–2 B per parameter. Each use: `FILL k` 2 B.

### 4.2 Render rules

- Lattice coordinates `(u, v)` = rotated, scaled canvas point, in units of S, Q16.16 (`render2d.lattice`).
- Line family: perpendicular coordinate `t = (−u·sin θ + v·cos θ) >> 15` with the Q15 table; covered if distance to the nearest family line × 2 ≤ lw.
- Cell families (checker, brick, basketweave): cell index by floor division; coverage by distance to cell borders.
- Honeycomb: cube-coordinate rounding, edge distance `(Q − m) · √3/2`.
- Triangle: the 60° and 120° families use `√3` (Q16 113512) and `2/√3` (Q16 75674) constants, so there is no 1/1024-turn rounding of 60°.
- **Minimum line width:** if lw is under about 1 output pixel, lines can drop out when no pixel centre falls inside them (seen in the first brick and basketweave renders at lw = 0.05·S). Rule: the renderer draws a line at least 1 pixel wide by widening the coverage to `max(lw, 1 px in S units)`, or it uses supersampling. The ADR recommends supersampling (4×4 box filter, round-half-up resolve) as the normative pixel rule so Python and Rust match.

### 4.3 Lite

Lite renders all ten tilings natively if it implements family T (simple integer rules, no noise). If not, it uses the flat average (ADR 0017 §C.6).

---

## 5. Item 4: standard texture library

### 5.1 Slugs (published in `texture-names.txt`)

51 slugs. Categories: 10 tilings, 19 map/terrain (USGS topographic conventions, public domain), 4 SAR sector shadings (common practice, no single standard), stipple, 16 drafting section hatches (ANSI Y14.2M-1979 Table 3 and ISO 128-50 families), crosshatch.

New rows proposed in ADR 0017 ids 101–127: 101 checker, 102 triangle, 103 square-grid, 104 wave, 105 zigzag, 106 diamond, 107 basketweave, 108 scrub, 109 vineyard, 110 mangrove, 111 inundation, 112 mud, 113 cropland, 114 water, 115–118 SAR, 119 aluminum, 120 white-metal, 121 masonry, 122 wood-across, 123 wood-along, 124 glass, 125 liquid, 126 cork, 127 windings. **All 27 free 1-byte ids are used.** Anything more goes to 128+ (2 B id).

Candidate later rows (2 B ids): houndstooth, lava, tailings, intermittent water, salt pans, SAR searched-twice, SAR restricted, sound insulation, section rock, section sand, titanium.

### 5.1a 3D catalog material slugs (steering note, added 2026-12-07)

The 3D model catalog (`import3d/catalog/catalog.json`) gives each face group a default. There are **47 distinct values**: **33 texture slugs** and **14 plain colour names**.

- **All 33 texture slugs are ADR 0017 presets (ids 1–100)**, so each one is listed in `texture-names.txt` under its existing ADR 0017 id. **No new ids were needed**, and 101–127 stay as assigned above.
  - Materials added to the list: bark 6, leaves 44, pine-needles 84, oak 1, walnut 3, end-grain 5, plank-floor 67, galvanized 11, brushed 7, polished 8, mesh 39, chain-link 47, safety-stripes 86, concrete 22, slate 19, stucco 25, limestone-block 72, weave-plain 33, burlap 37, rubber-mat 87, carbon-fiber 38, leather 99, snow 31, water-ripple 40, clouds 62.
  - Aliases of slugs already listed: rock = map-rock 30, sand = map-sand 27, grass = map-grass 43, ice = map-glacier 32.
  - Already listed: map-grass 43, section-glass 124, section-brass 89, section-windings 127.
- **14 colour names are not textures:** silver, black, white, red, gray, navy, yellow, aqua, green, blue, maroon, olive, lime, teal. A face group whose default is a colour gets a plain `COLOR` paint (or a standard palette entry), not a TEXTURE id. They are listed in a separate section of `texture-names.txt`.
- Checked by script: every catalog value resolves to an entry in `texture-names.txt`.
- `concrete` 22 (ADR 0017 surface) and `section-concrete` 93 (drafting section hatch) are different presets and stay separate.

Panel 5 of `contact-sheet.png` shows the 25 material presets.

### 5.2 Lite subset (16)

tilings: tile-honeycomb 63, tile-checker 101, tile-brick 14, tile-square-grid 103.
map: map-woods 53, map-marsh 52, map-sand 27, map-water 114, map-urban 54.
SAR: sar-searched 117.
section: section-general 60, section-steel 88, section-concrete 93, section-earth 92.
other: stipple 58, crosshatch 57.

Lite draws the Lite 16 natively. Other ids: flat average colour (ADR 0017 §C.6). section-steel (88) is in ADR 0017's extended tier; this draft proposes moving it to the core tier (tier flag only, id unchanged).

### 5.3 Visual check

`contact-sheet.png` panel 1 shows all 51 at a period of about 30 px. Two prototype rows were improved after review: map-vineyard (now rows with cross ticks) and map-scrub/mangrove (scattered circles / circle-with-trunk). Known weak rows: map-inundation and map-water are close (both horizontal blue lines); section-liquid uses a zigzag where the ANSI symbol is short horizontal lines at different levels.

---

## 6. Item 5: extras

### 6.1 Seeded stipple

- Preferred: **TEXTURE 58 `stipple`** with `seed` (bit 0). Cost 5 B + 1 B seed = **6 B**. Same dots in every renderer because the seed feeds ADR 0017's integer hash H.
- Alternative in HATCH: style 9 + `u seed, u density` = 9 B. Not recommended; kept only if Matthew wants stipple without TEXTURE.
- Prototype `tilings.stipple`: one candidate dot per S × S cell, present if hash < density, jittered inside the middle half of the cell, radius S/8. Neighbouring cells checked (3 × 3).
- SAR probability-of-area (POA) levels reuse stipple through `amount`.

### 6.2 Conic (sweep) gradient

`0x27 CONIC = u slot, s cx cy, s start, stops`
- `(cx, cy)` centre, canvas grid units.
- `start`: 1/1024 turn, clockwise, 0 = +x axis. The first stop (offset 0) is at `start`; offset 255 is just before `start` again.
- `stops`: as LINGRAD/RADGRAD (`u n`, n × (`b offset`, `u paint`)).

Byte cost: op 1 + slot 1 + cx 1 + cy 1 + start 1–2 + n 1 + 2 B × stops.
Two stops, small coordinates, start 0: **8 B** (start 1 B) … up to 9 B. Typical gauge with 3 stops: about 10–11 B.

Render rules: for pixel centre P, `θ = atan2_1024(P.y − cy, P.x − cx)` in 1/1024 turn, clockwise, using an integer atan2 (a 256-entry table of `atan(k/256)` plus octant reduction, normative table to be published with the vectors). `f = (θ − start) mod 1024`, mapped to 0..255 by `(f · 255 + 512) >> 10`. Colour by linear interpolation between the surrounding stops, integer, round half up. The centre pixel (P = centre) takes the colour of offset 0.

Lite: conic is flattened to its average colour unless Lite implements it. Gauges that need the sweep on Lite should pre-flatten.

---

## 7. Savings measured against today's PATTERN tiles

Three new cards, built with `builder.Builder`, sample data only W1AW / Newington CT / FN31pr (`savings/`). Each card exists in three versions: filled with hand-built **PATTERN** tiles, filled with today's **HATCH** where a hatch gives the look, and **solid** (no pattern definitions). The "proposed" column = solid + 5 B per distinct TEXTURE (op, len, slot, preset, mask). FILL uses are the same in all versions.

| card | PATTERN today (raw / dict / 0.2) | HATCH today | solid | proposed TEXTURE | saving vs PATTERN (raw / dict / 0.2) |
|---|---|---|---|---|---|
| map shading (woods, marsh, pond) | 284 / 257 / 262 | n/a | 161 / 161 / 154 | 176 / 176 / 169 | **−108 / −81 / −93 B** |
| schematic section (steel, concrete) | 239 / 214 / 225 | 156 / 156 / 150 | 138 / 138 / 131 | 148 / 148 / 141 | **−91 / −66 / −84 B** (vs HATCH −8 / −8 / −9 B) |
| form (office-use diagonal, stipple) | 285 / 266 / 276 | 257 / 238 / 251 | 239 / 220 / 233 | 249 / 230 / 243 | **−36 / −36 / −33 B** (vs HATCH −8 / −8 / −8 B) |

"raw" = alpha stream uncompressed; "dict" = alpha with the standard dictionary; "0.2" = 0.2 framing with CRC.

Reading: where a tile has to be drawn by hand (map symbols, paired steel lines, concrete stipple), a 5 B library reference saves 36–108 B. Where today's HATCH already gives the look (form shading), the saving is about 8 B, because HATCH is already 7–9 B.

Limits of this measurement: the "proposed" sizes are arithmetic (solid + 5 B × textures), because the prototype encoder cannot emit op 0x26. The PATTERN tiles are reasonable hand-built tiles, not the smallest possible.

---

## 8. 3D section (spec §13, Simple 3D)

Scope stays: rotating trees, towers, antennas and logos, not CAD.

### 8.1 Today

Drawing a 3D lathe with a HATCH paint gives a flat black solid: `draw3d` uses `color_of`, which returns black for non-solid paints. So 3D texture mapping is new. Existing cards are unaffected because none rely on patterned 3D paints.

### 8.2 M3PAINT (proposed 0xDB, skippable)

```
DB M3PAINT = u len
             u target          3D id (a mesh id from M3_LATHE/EXTRUDE/MESH, or a group id from M3_PLACE/REPEAT)
             b head
   bits 0–1  mode: 0 textured (model defaults), 1 plain (neutral colour, no plan), 2 override, 3 plain with an explicit paint plan
   bits 2–3  granularity: 0 base, 1 group, 2 facet-RLE, 3 facet-sparse
   bits 4–5  projection: 0 inherit, 1 planar, 2 cylindrical, 3 box
   bit  6    smooth (Gouraud) shading
   bit  7    projection parameters follow
   [b proj]  if bit 7:
       bits 0–1 axis: 0 y, 1 x, 2 z
       bit 2 scale present   u scale×256
       bit 3 offset present  s os, s ot (texture-plane units)
       bit 4 rotation present s angle (in the texture plane)
   [paint plan]  present if and only if mode is 2 (override) or 3 (plain with plan), or the op is a library model's defaults block; absent in modes 0 and 1: see §8.4
   [group map]   optional, see §8.5
```

Binding: an M3PAINT applies to its `target` id for later draws. Inside a library model it carries the model's defaults. A card's M3PAINT on the same target overrides it (later wins, as for paint slots).

Costs (framing included): code 1 + len 1 + target 1 + head 1 = **4 B** plus plan and parameters.
- Mode only (textured / plain toggle, mode 0 or 1, no plan): **4 B**.
- Plain with one explicit colour (mode 3, base granularity): 4 + 1 = **5 B** plus the paint's own slot.
- Override one group: 4 + group plan 3 = **7 B**.

### 8.3 Modes

- **textured** (default when a model ships textures): use the model's default paint per face group. A face with no group default uses the object's own paint (the `u paint` of M3_LATHE/EXTRUDE/MESH or the M3_PLACE override).
- **plain** (modes 1 and 3): ignore all textures. Mode 3 carries an explicit paint plan, and the plain paint is the paint that plan gives (a plan can still name several groups). Mode 1 carries no plan: the paint is the model's neutral colour (a library field), else standard grey (192, 192, 192). Lambert (or Gouraud) shading is still applied. Use: printing, e-ink, "show shape only".
- **override**: the plan in this op replaces paints as listed; unlisted groups or faces keep what they had.

Editor behaviour (proposal): a **Plain / Textured** toggle sends mode 1 or 0 (4 B). A paint-bucket click on a face fills that face's **group** (group form, one pair), not one facet, unless the user picks "this facet only".

### 8.4 Paint plan: three granularities (owned by this record)

The object-library design record (0.2 study folder, `import3d/library/`) will reference this encoding. At 17:35 that folder held prototype code only (`prims.py`, `recipes.py`, `recipes_more.py`, `prim_cost.py`) and no design record yet. Its recipes already use named face groups with a default texture slug or colour (for example `legs: galvanized`), and `prims.py` proposes a native primitive op M3_PRIM whose faces carry group names. See §8.5.

Presence rule: the plan body follows the head (and the optional projection bytes) only when mode is 2 or 3 or the op is a library model's defaults block. Otherwise the bytes after the head and projection are the optional group map (§8.5), so a decoder never has to guess. Granularity bits are ignored in modes 0 and 1.

Plan body (granularity from head bits 2–3):

| granularity | body | meaning |
|---|---|---|
| 0 base | `u paint` | one paint for the whole object |
| 1 group | `u n, n × (u group, u paint)` | a paint per face group; unlisted groups keep their current paint |
| 2 facet-RLE | `u nruns, nruns × (u run_len, u paint)` | runs over canonical face order |
| 3 facet-sparse | `u base, u n, n × (u face_index_delta, u paint)` | base paint plus exceptions, deltas from the previous exception |

Every `u paint` is an **ordinary paint reference** (0 none, k = slot k−1). So any paint works: colour, gradient (linear, radial, conic), HATCH, PATTERN, TEXTURE (tilings and library textures), all with the 3D projection of §8.7.

**Encoder rule:** emit the smallest form that renders pixel-identically. The group form is valid only if every face of a group has one paint. Ties: base < group < facet-sparse < facet-RLE.

Measured (`paintplan.py`, plan body only, without the 4 B M3PAINT framing):

| case | faces | base | group | facet-RLE | facet-sparse | chosen |
|---|---:|---:|---:|---:|---:|---|
| tree: trunk + canopy | 102 | – | 6 | 6 | 63 | group or RLE, **6 B** |
| tree: one canopy facet changed | 102 | – | – | 8 | 65 | **RLE 8 B** |
| tree: alternating facets | 102 | – | – | 206 | 105 | **sparse 105 B** |
| tower full: all metal | 132 | 2 | 4 | 5 | 3 | **base 2 B** |
| tower full: one facet changed | 132 | – | – | 9 | 5 | **sparse 5 B** |
| tower full: alternating | 132 | – | – | 267 | 135 | **sparse 135 B** |
| tower detail: all metal | 42 | 2 | 4 | 4 | 3 | **base 2 B** |
| tower detail: one facet changed | 42 | – | – | 8 | 5 | **sparse 5 B** |
| tower detail: alternating | 42 | – | – | 86 | 45 | **sparse 45 B** |

Plus texture definitions if the paints are textures (5 B each, once per slot). Example: tree trunk = bark (6), canopy = leaves (44): 2 × 5 B definitions + 4 B M3PAINT + 6 B group plan = **20 B** on top of the tree model.

Canonical face order (normative, needed for facet forms):
- **Lathe:** for each profile segment in profile order, ring steps k = 0 … segments−1; then bottom cap if present; then top cap if present. (Matches `r3d.lathe`.)
- **Extrude:** front cap, back cap, then side faces in polygon edge order. (Matches `r3d.extrude`.)
- **Mesh:** face-list order in the stream.
- **Instances** (M3_PLACE, M3_REPEAT): depth-first in placement order; a repeated child is visited once per copy in repeat index order. Degenerate faces dropped by the generator (r = 0 quads that collapse) are not counted.

### 8.5 Face groups

A face group is a named set of faces of a 3D object. Library models ship default textures per group; a card overrides a group with one reference (group form, one pair, 2 B in the plan).

Proposed registry (append-only, 1 B ids):

| id | group | id | group |
|---:|---|---:|---|
| 0 | default | 8 | glass |
| 1 | body | 9 | leads |
| 2 | walls | 10 | base |
| 3 | roof | 11 | door |
| 4 | floor | 12 | windows |
| 5 | trunk | 13 | fabric |
| 6 | canopy | 14 | ground |
| 7 | metal | 15 | water |

16–31 reserved for common groups. **32–127 model-local**: the library model defines its own groups in that range (for example resistor `band1`…`band5`, `pins`, `knobs`), with names in the library object's metadata, not on air.

Group map (which face belongs to which group), optional in M3PAINT:
- If absent: the group of a face is the group of its mesh, given by one `(u mesh, u group)` pair, or 0.
- If present: RLE over canonical face order: `u nruns, nruns × (u run_len, u group)`.
The 3D catalog lists `face_groups` per model: 211 distinct group names. The most used are body 203, metal 54, glass 41, case 33, trim 32, fabric 32, windows 24, pins 23, wheels 22, skin 22, knobs 21, base 21, walls 21, roof 21, door 20. The 16 common names above cover the frequent ones; the rest are model-local (32–127).

**Alignment with the object library (open):** `import3d/library/prims.py` names groups per primitive, for example a box has `bottom`, `top`, `side`. Those names need ids in this registry: either common ids 16–31 or model-local ids. The canonical face order for M3_PRIM kinds also has to be fixed by that record together with this one, so facet forms index the same faces in both.

### 8.6 Old receivers and Lite

- Old receiver: skips M3PAINT by length; 3D draws as today with the solid paint. No rejection.
- **Lite:** renders a **static frame** of the 3D model (t = 0 of any rotation) with **plain** shading if it has no texture support; if Lite has no 3D at all, it skips the 3D ops and shows the text fallback (the model's name or alt text). Textures on Lite 3D: flat average colour of the texture, then Lambert.

### 8.7 Texture mapping on 3D faces

Projection (per M3PAINT, in the primitive's own local coordinates, so the texture turns with the object):

| projection | (s, t) |
|---|---|
| planar | axis y: (x, −z); axis z: (x, −y); axis x: (z, −y) |
| cylindrical | s = arc length = R_ref · θ, θ = atan2(x, z) around axis y (or the chosen axis); t = −y. R_ref = largest radius of the lathe profile (model units), so the texture size does not change with radius |
| box | pick the axis of the face normal's largest absolute component (ties: x, then y, then z); use the planar rule for that axis |

Then apply projection scale, offset and rotation (same integer order as PFX §3.4).

Cylindrical seam: a face that crosses ±π is unwrapped by adding 2π to negative θ when the face's θ range exceeds π. The texture period around the cylinder should divide the circumference; if it does not, the seam shows, and the encoder should pick a scale that fits (documented, not enforced).

Interpolation: perspective-correct when the camera distance d (M3_CAMERA) is non-zero, affine when d = 0 (orthographic). For each vertex, weight `a_i = λ_i / w_i` with `w_i = (d + z_i)/d` for d ≠ 0 and `w_i = 1` for d = 0 (no division by d); `(s, t) = Σ a_i (s_i, t_i) / Σ a_i`.

Sampling: the normative rule evaluates the texture's integer field `F` at `(s, t)` in Q16.16. (The prototype samples a pre-rasterised tile by nearest lookup; that is prototype-only.)

**Shading combined with paint:**
`out = paint_rgb × shade`, per channel, `shade` in Q8.8, round half up: `(c · shade_q8 + 128) >> 8`.
- Flat: `shade = ambient + (1 − ambient) · max(0, n·L)`, two-sided (normal flipped toward the viewer), as §13.
- **Smooth (Gouraud)**, head bit 6: vertex normal = sum of the normals of faces sharing that vertex **within the same instance**; normalised; flipped toward the viewer; `shade_v` per vertex; interpolated with the same weights as above (perspective-correct for d ≠ 0, affine for d = 0). Vertices are shared when their positions are equal (exact integer model coordinates).
- Wire primitives (M3_WIRE) have no texture; they keep their solid colour.

### 8.8 Deterministic painter's-sort tie-break

Today Python does `out.sort(key=lambda e: -e[4])` (stable) on float mean depths; Rust's sort maps NaN to −∞. Ties and rounding can differ.

Proposed normative rule:
- Mean view depth `z` of each primitive (mean of its vertices' view-space z).
- `depth_q = floor(z · 4096 + 1/2)` (1/4096 model unit; round half up, also for negative z). Computed from the same Q-format view transform in both languages.
- Draw order: sort by **(−depth_q, emission index)** ascending. Emission index = order in which the primitive was produced by flattening (depth-first placement order, then face order).
- Result: far to near; ties broken by emission order, identical in Python and Rust.

### 8.9 3D prototype results

`3d-panel.png` (also panel 3 of the contact sheet):
- Tree (102 faces): before = flat green; textured = trunk bark (6) cylindrical, canopy leaves (44) cylindrical, clearly visible; smooth ≈ textured with slightly softer facet bands; plain = neutral grey.
- Tower detail (42 faces): before = flat grey-blue legs; textured = galvanized (11) on the legs, visible; bracing is M3_WIRE and stays untextured.
- Smooth shading is subtle on these low-poly samples; it matters more on curved lathes with many segments.

---

## 9. Budget and DoS limits (proposed)

| limit | value | on excess |
|---|---|---|
| PFX ops per chunk | 64 | stop applying further PFX; notice |
| M3PAINT ops per chunk | 64 | ignore further; notice |
| paint-plan entries (runs + exceptions) per M3PAINT | 4096 | ignore the plan; use base |
| face groups per object | 128 | ignore extra |
| CONIC stops | 16 | ignore extra stops |
| texture evaluations | ADR 0017 §C.8: 8 000 000 field evaluations per render, shared | flat average |
| 3D textured samples | count ss² samples per face toward the texture evaluation budget | flat average |
| existing budgets | 5 000 000 executed ops, 100 000 shapes, 32 nested bodies | unchanged |

Policy as elsewhere: stop drawing, show a notice, never reject.

**Budget check (run 2026-12-07):** `scripts/budget_check_v02.py` → "alpha tables: 1281 cases, 0 failures", "0.2 tables: 1281 cases, 0 failures". Nothing in the repo was changed, so the 1,281 budgets are unaffected. New features cost bytes only when used.

---

## 10. Decisions for Matthew

1. **Free hatch angle inside HATCH (styles 7/8) or only through PFX?** Recommend styles 7/8 (8–9 B total) because it is cheaper than HATCH + PFX (12–13 B). It is safe only before 1.0.
2. **Per-paint transform (PFX).** Recommend per-paint with an object-anchor flag.
3. **Tilings as TEXTURE presets with a new family T.** Recommend yes: one registry, 5 B.
4. **Library size.** 51 slugs, not about 64, because only 27 one-byte ids (101–127) were free. More rows cost 2 B ids. Recommend accepting 51 now.
5. **section-steel 88 to core tier.** Recommend yes.
6. **Skippable slots 0xDA (PFX) and 0xDB (M3PAINT), paint slot 0x27 (CONIC).** Proposals only; the 0.2 plan assigns them.
7. **3D Lite:** static frame with plain shading, or skip with text fallback if no 3D. Recommend static frame when Lite has 3D.
8. **Face-group registry:** 16 common names + model-local 32–127. Recommend yes; check with the object-library record when it exists.

## 11. Open items

- Normative integer atan2 table for cylindrical projection and conic gradients.
- Vectors: tiling KATs, PFX anchor/rotation, conic, M3PAINT plans, painter's tie-break.
- Rust prototype for pixel comparison (only Python prototype so far).
- Weak library rows: map-inundation vs map-water, section-liquid.
- The object-library design record is not written yet; it should cite §8.4 and §8.5 for the paint-plan and face-group encoding. Its prototype code proposes M3_PRIM; the canonical face order for M3_PRIM kinds is not fixed yet.
- Catalog defaults mix texture slugs and colour names in one field. The encoder needs a rule to tell them apart: look the name up in the texture registry first; if it is not there, treat it as a colour name. Recommend that rule.
