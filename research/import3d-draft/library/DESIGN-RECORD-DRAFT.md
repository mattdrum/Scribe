# Draft design record: 3D import, 3D object library, native primitives, compounds, glass and glow

Status: **draft prototype only.** Nothing is merged, tagged or published. Anything before 1.0 may change.
Owner of decisions: Matthew. Paint-plan and face-group encoding are **owned by the texture design record**
(`/workspace/scribe-02/textures/ADR-textures-draft.md` §8.2–8.5); this record uses it and does not redefine it.

Where the prototype lives: `/workspace/scribe-02/import3d/` (import pipeline), `import3d/library/` (library,
primitives, compounds, paint/glow helpers), outputs in `import3d/out/`.

---

## 1. 3D import (STL binary/ASCII, 3MF, OBJ)

Pipeline (`meshio.py`, `mesh_tools.py`, `importer.py`, `run_import.py`):
1. Read: binary and ASCII STL (round trip identical), 3MF (zip + model XML; base materials and colour groups
   become per-face RGBA; components and build transforms applied), OBJ.
2. Clean: weld vertices, drop degenerate and duplicate faces. Orient z-up sources to y-up.
3. Fit to a model-unit box (default 255) and snap to the integer grid.
4. Simplify: quadric edge-collapse (Garland–Heckbert) in numpy with a replayable history; binary search on the
   encoded byte size to meet a budget (512 B / 1 KB / 2 KB).
5. Detect lathe / extrude (`detect.py`, per model and per connected component in `components.py`).
6. Encode as today's M3_MESH and, for comparison, with the compact-mesh proposal (`compact.py`).

### 1.1 Budget table (triangles | today raw | today zstd-19 | compact proposal raw)

| model | 512 B | 1 KB | 2 KB |
|---|---|---|---|
| Stanford bunny | 81 tri, 505, 440, 203 | 164, 1023, 870, 320 | 320, 2045, 1687, 604 |
| cow | 86, 506, 411, 181 | 175, 1020, 786, 407 | 359, 2040, 1532, 647 |
| spot | 80, 505, 437, 161 | 165, 1015, 850, 310 | 334, 2047, 1697, 598 |
| 3MF dodeca chain (40 parts, 9 colours) | 38, 510, 378, 324 | 76, 1024, 612, 630 | 197, 2044, 1237, 1281 |
| 3MF rhombicuboctahedron (5 colours) | 44, 293, 184, 103 (full mesh) | same | same |
| antenna (generated) | 86, 511, 389, 192 | 175, 1021, 699, 328 | 192 (full), 1098, 711, 340 |
| radio (generated) | 80, 506, 340, 308 | 162, 1016, 550, 475 | 344, 2042, 766, 779 |
| tower (generated lattice) | 88, 506, 302, 521 | 174, 1024, 660, 999 | 340, 2038, 1303, 1660 |
| cylinder (generated) | 80, 500, 341, 170 | 96 (full), 592, 337, 182 | same |
| box (generated) | 12 (full), 91, 83, 41 | same | same |
| vase (generated) | 82, 508, 422, 169 | 166, 1022, 794, 309 | 332, 2041, 1488, 592 |

Sources and licences: Stanford bunny (Stanford CG Lab, free with attribution); cow, spot (Keenan Crane via
common-3d-test-models, no explicit licence, test only); 3MF dodeca chain (CC BY-SA, test only);
3MF rhombicuboctahedron (BSD 2-Clause); antenna, radio, tower, cylinder, box, vase (original, CC0).

Caveats: the compact sizes are a **cost model of the encoder's own walk**. There is no decoder yet, so
round-trip is not tested, the compact bytes are not zstd-compressed, and handle coding is approximate.

### 1.2 Compact mesh proposal
- Connectivity: Edgebreaker CLERS (Rossignac 1999), fixed prefix code C=0, L=100, E=101, R=110, S=111
  (≤ 2 bits per triangle on closed genus-0 meshes). Boundary loops are closed with a virtual apex.
- Geometry: vertices in the order the walk first reaches them, as zigzag residuals of the parallelogram
  prediction; fixed-width 6/8/10-bit escape option.
- Saving: about 60–70 % against today's M3_MESH on organic meshes and simple solids (bunny 320 vs 1023 B at 1 KB).
  It **loses** on many-part meshes (dodeca chain, lattice tower) because every part restarts the walk.

### 1.3 Lathe / extrude detection savings (full-resolution meshes)
| model | mesh | detected recipe |
|---|---|---|
| cylinder | 592 B | lathe 16 B (whole-model detect); 30 B per-component recipe incl. placement |
| vase | 2155 B | lathe 24 B (whole-model detect); 38 B per-component recipe incl. placement |
| box | 91 B | extrude 19 B (whole-model detect); 33 B per-component recipe incl. placement |
| antenna (per component, 2 parts) | 1098 B | 329 B |
| radio (per component, 12 parts) | 2127 B | 977 B |
| tower (lattice stays mesh) | 3576 B | 3367 B |

Known limitation: decimation breaks multi-part meshes (dodeca chain, lattice tower) into fragments at 512 B.

Contact sheet: `out/import_contact_sheet.png` (existing SCRIBE renderer).

---

## 2. 3D object library

A card names a library model by a short id instead of carrying geometry, like the glyph and tune libraries.

### 2.1 Reference op (proposed) M3_USE3D
Skippable, length-prefixed: `u len, u entry_id, [u nparams, nparams x u params]`.
Parameters are per entry (tower sections, Yagi elements, tree height, IC pins ...).
Cost measured: **4–7 B** per reference (5 B typical). The textured/plain/override **mode is not in this op**:
it belongs to M3PAINT (0xDB, texture record), so a card that wants plain adds one M3PAINT (4 B).

Code-point options (0.2 numbering plan): the animation/3D/charts family 0x78–0x87 has **2 free codes (0x86, 0x87)**.
Two new ops are proposed here (M3_USE3D, M3_PRIM), which would use both. Alternative: put them in the skippable
block as `code u len body` (0xD2 and 0xDC–0xDF are free growth). Both ops are length-prefixed already.

Library number: standard libraries 1–13 are used and tunes proposes 14, so the 3D object library would be **15**.

### 2.2 Catalog
- 78 prototype entries: 62 starter recipes (radio, outdoors, buildings, vehicles, basics, space), 13 electronic
  components (pcb, resistor, capacitors, diode, LED, transistor, IC, crystal, BNC, coin cell, switch, octal tube),
  3 shared compound parts (car-body, car-windows, tower-section). All geometry is original (CC0), built from
  M3_LATHE / M3_EXTRUDE / M3_WIRE / M3_PLACE / M3_REPEAT recipes or native primitives.
- The catalog executor's `catalog/catalog.json` plans 458 models in category id ranges (ham-radio 0–127,
  components 128–255, ...). The prototype entries use the same slugs where they overlap.
- Each entry has named **face groups** with a default texture slug or colour (e.g. `legs: galvanized`), a text
  fallback, parameters and a Lite flag.

### 2.3 Sizes
| item | size |
|---|---|
| 78 entries, sum of inline geometry | 7326 B |
| same, concatenated and zstd-19 (library file estimate) | 2884 B |
| Lite subset of 8 (lattice-tower, yagi, dipole, radio, tree-evergreen, house, car-sedan, globe) | 998 B inline, 511 B zstd-19 |
| card reference M3_USE3D | 4–7 B |
| largest entries: helical-antenna 414, guyed-tower 232, radio 186, resistor-axial 185 B | |
| smallest: battery-coin 29, crate / generator / BNC 32 B | |

Lite: a Lite receiver either carries the 8-entry subset (about 0.5 KB compressed) or skips 3D and shows the
entry's **text fallback** (e.g. "tower", "Yagi", "evergreen").

Contact sheet: `out/library_contact_sheet.png` (every entry textured and plain). Prototype rasteriser
(numpy/PIL) with flat colour stand-ins for textures.

---

## 3. Plain and textured versions, paint granularity

One geometry per model; named face groups; a default-textures table per entry. The reference carries no mode;
M3PAINT sets the mode (texture record §8.3):
- **textured** (default): the entry's default paint per face group;
- **plain**: one flat paint or the neutral shade (192, 192, 192);
- **override**: a list of (group, paint) pairs.

Granularity is the texture record's paint plan (§8.4): 0 base, 1 group, 2 facet-RLE, 3 facet-sparse; the encoder
picks the smallest form that renders identically, ties base < group < facet-sparse < facet-RLE.
(`textures/paintplan.py` breaks ties alphabetically, which prefers facet-RLE over group; `paint_plans.py` here
applies the ADR order.)

### 3.1 Library entries, default textured paints (plan bytes; the 1 B granularity/form byte of paintplan.py included)

| entry | faces | groups | base | group | facet-RLE | facet-sparse | chosen |
|---|---|---|---|---|---|---|---|
| tree-evergreen | 96 | 2 | – | 6 | 6 | 51 | group 6 (tie) |
| house | 17 | 3 | – | 8 | 8 | 25 | group 8 (tie) |
| radio | 144 | 4 | – | 10 | 10 | 27 | group 10 (tie) |
| car-sedan | 178 | 2 | – | 6 | 7 | 23 | group 6 |
| lattice-tower | 48 | 1 | 2 | 4 | 4 | 3 | base 2 |
| resistor-axial (4 bands) | 206 | 6 | – | 14 | 12 | 292 | facet-RLE 12 |
| led-5mm | 100 | 3 | – | 8 | 6 | 7 | facet-RLE 6 |
| ic-dip | 54 | 2 | – | 6 | 6 | 15 | group 6 (tie) |
| tube-octal | 194 | 5 | – | 12 | 12 | 247 | group 12 (tie) |
| pcb | 6 | 1 | 2 | 4 | 4 | 3 | base 2 |

These defaults live **inside the library file** (receiver-side), so they cost 0 B on air unless a card overrides.

### 3.2 Imported meshes (about 160 faces), clustered vs scattered colourings (plan bytes)

Imported meshes have no named groups, so the "group" form needs a **group map** (RLE over face order). Both are shown.

| model | colouring | group (no map) | group map | facet-RLE | facet-sparse | best without map | best with map |
|---|---|---|---|---|---|---|---|
| bunny | clustered: 3 height bands | 8 | 190 | 190 | 215 | group 8 | RLE 190 |
| bunny | scattered: random 3 | 182 | 313 | 222 | 211 | group 182 | sparse 211 |
| bunny | scattered: 5 % exceptions | 14 | 22 | 22 | 13 | sparse 13 | sparse 13 |
| bunny | one facet changed | 6 | 8 | 8 | 5 | sparse 5 | sparse 5 |
| cow | clustered: 2 halves | 8 | 64 | 58 | 153 | group 8 | RLE 58 |
| spot | clustered: 3 height bands | 8 | 98 | 98 | 215 | group 8 | RLE 98 |
| antenna | clustered: 6 patches | 30 | 74 | 70 | 183 | group 30 | RLE 70 |
| radio | clustered: 2 halves | 30 | 62 | 46 | 163 | group 30 | RLE 46 |
| tower | clustered: 3 height bands | 58 | 118 | 78 | 197 | group 58 | RLE 78 |
| vase | clustered: 2 halves | 6 | 36 | 36 | 163 | group 6 | RLE 36 |
| vase | scattered: 5 % exceptions | 28 | 56 | 56 | 29 | group 28 | sparse 29 |

(Full table: `out/paint_granularity_v2.json`, 7 models x 6 colourings.)

Reading: for **library models with named groups** the group form is the cheapest (2–14 B). For **imported
meshes** the group map costs about as much as a facet-RLE plan, so the facet forms win: clustered colourings →
facet-RLE (34–190 B), scattered or few exceptions → facet-sparse (5–29 B for 5 % exceptions and single facets).
Facet-sparse is the right form for "a few faces changed"; facet-RLE for large same-paint runs.

---

## 4. Native parametric primitives (proposed M3_PRIM)

Receiver-generated: sphere (UV or icosahedron, with subdivision), torus, box (optional chamfer "fillet"),
cylinder, cone/frustum, capsule, wedge, pyramid, wheel/tyre (torus + hub disc + 0–N spokes).

Encoding (length-prefixed, skippable): `b op, u len, u id, b kind|flags, u paint, u sizes...`
Sizes: sphere 6, torus 7, box 8, cylinder 7, cone 8, capsule 7, wedge 8, pyramid 8, wheel 8 B.

Pixel-exact tessellation: integer arithmetic only, Q15 sine table with 1024 entries, round-half-away-from-zero
division; segment count chosen by a fixed rule (smallest of 6, 8, 12, 16, 24, 32, 48, 64 with chord error
≤ max(1, r/32)). **Open:** the rule itself uses a floating-point cosine in the prototype; it must be replaced by
an integer compare (precomputed thresholds) before Python and Rust can be declared identical.

Named face groups per primitive: sphere/torus `surface`; box `bottom, top, side`; cylinder/cone `side, bottom,
top`; capsule `cap_bottom, side, cap_top`; wedge `bottom, slope, back, side`; pyramid `bottom, side`;
wheel `tire, hub, spokes`.

### 4.1 Canonical face order for M3_PRIM (proposal to agree with the texture record §8.4)
Principle: a primitive that is a lathe or an extrude **reuses the lathe / extrude rule** of the texture record,
so there is one definition. Ring step k starts at +x and goes towards +z.

| kind | construction | canonical face order (as the prototype emits it) |
|---|---|---|
| sphere UV | lathe, profile top pole → bottom pole | latitude band i = 0 (top) … rings−1, then ring steps k |
| sphere ico | mesh | 20 icosahedron faces in the fixed order of `prims._icosphere`; each subdivision replaces a face in place by 4 children (a,ab,ca), (b,bc,ab), (c,ca,bc), (ab,bc,ca) |
| torus | lathe (closed) | major step i, then tube step j |
| cylinder, cone | lathe, profile bottom → top | side quads k = 0 … seg−1, then bottom cap, then top cap |
| capsule | lathe, bottom pole → top pole | per profile segment, ring steps k |
| box | extrude along y | bottom, top, then sides −z, +x, +z, −x (fillet: bottom, top, 8 sides from the −z face counter-clockwise seen from above) |
| wedge | extrude along x | front cap (+x), back cap (−x), then bottom, slope, back (+z) |
| pyramid | mesh | bottom, then side faces k in ring order |
| wheel | composite | tyre (torus rule, axle x), hub (cylinder rule, axle x), then spokes s = 0 … N−1 with 6 box faces each |

Two prototype fixes made for this: the fillet box now emits bottom before top (was top, bottom); the wedge is
re-ordered by `prim_face_order.face_order()` (prims.wedge emits bottom, slope, back, −x, +x).
Contact sheet with face indices: `out/primitives_contact_sheet.png` (indices on primitives with ≤ 20 faces).

### 4.2 Face-group ids for primitive groups (proposal for the texture record's registry, ids 16–31 "reserved for common groups")
16 top, 17 bottom, 18 side, 19 surface, 20 tire, 21 hub, 22 spokes, 23 cap_top, 24 cap_bottom, 25 slope, 26 back.
Model-local groups (resistor band1…, tube plate/getter/heater, pins, knobs) stay in 32–127 as the texture record says.

---

## 5. Compound library objects

An entry whose body is a list of placements of other entries, native primitives or nested compounds.
Library-file body, per part: `b flags` (kind: entry / primitive / nested compound; bits for params, rotation,
scale, overrides present), `u ref`, `[params]`, `3s position delta`, `[3s rotation]`, `[u scale/256]`,
`[override list: u n, n x (u group, u paint)]`. A card pays only the reference to the compound.

| compound | parts | library body | card reference | inline flattened (existing ops) | inline zstd-19 |
|---|---|---|---|---|---|
| **led-flasher-board** (showcase) | 12 | 128 B | 5 B | 1455 B | 552 B |
| car-compound | 6 | 73 B | 5 B | 306 B | 142 B |
| tower-4-sections | 4 | 24 B (7 B as one repeated part) | 5 B | 655 B | 136 B |
| tower-8-sections | 8 | 48 B (7 B as one repeated part) | 5 B | 1311 B | 183 B |

LED flasher (placement data from `catalog/COMPOUND-SAMPLES.md`): pcb, ic-dip(8) U1, led-5mm D1 red / D2 green,
resistor-axial R1 1k, R2 470k, R3/R4 330 (rotated 90°), electrolytic C1, ceramic disc C2, coin cell BT1, slide
switch SW1. Resistor colour bands and LED colours are **per-part group overrides** (about 5–8 B per part in the
library body). Parts sit on the board with a lift so leads do not sink into it.

The parts' own geometry in the library file: pcb 33, ic-dip 97, led-5mm 93, resistor-axial 185, electrolytic 66,
ceramic disc 69, coin cell 29, switch 58, car-body 46, car-windows 134, tower-section 150 B.

**Explode compound** (editor action): replaces the reference by the flattened ordinary ops (geometry + M3_PLACE),
with ids renumbered; the result no longer depends on the library. Prototype: `compound_cost.explode()`.
Cost after explode = the "inline flattened" column.

**Limits (proposed):** nesting depth ≤ 4; total flattened primitives ≤ the existing 3D primitive cap (200 000);
a compound may not reference itself (checked while expanding); expansion fuel counted like REPEAT.

Contact sheet: `out/compound_glass_glow_sheet.png`.

---

## 6. Glass and glow

- **Glass / translucent:** no new encoding. A face paint is an ordinary paint slot and COLORA (0x21) carries
  alpha. Verified: the existing Python renderer blends COLORA on 3D faces (tube glass at alpha 100 shows the
  plate and heater). Painter's algorithm limitation: transparency is correct only when faces do not interleave
  in depth; the deterministic tie-break of the texture record §8.8 (quantised mean depth, emission index) is
  used in the prototype rasteriser.
- **Glow (unshaded):** heater glow, lit LED. Proposed as an optional **flags list at the end of the M3PAINT body**
  (after paint plan and group map). M3PAINT is length-prefixed, so the list is present exactly when bytes remain
  inside `len`; no head bit is needed (all 8 are assigned in the texture draft).
  `b fhead` (bits 0–1 granularity: base / group / facet-RLE / facet-sparse), body in the same shapes as the paint
  plan with a flag byte instead of a paint: bit0 glow, bit1 no face edges.
  Measured: tube heater glow = group form **4 B**; LED lens glow = group form **4 B** (on air only if the card
  sets it; library defaults cost 0 B on air).
  Rule needed in the texture record: a receiver that knows M3PAINT but not the flags list ignores trailing bytes.
- Contact sheet: `out/compound_glass_glow_sheet.png` (tube heater shaded vs glow; LED shaded vs glow).

---

## 7. Decisions for Matthew (plain English, with a recommendation)

1. **Compact mesh encoding.** Saves 60–70 % on organic meshes, loses on many-part meshes, has no decoder yet.
   *Recommend:* keep as a study; do not add to 0.2 until a decoder and round-trip test exist. Use library
   references and lathe/extrude detection for the big savings instead.
2. **Where the two new ops go.** M3_USE3D and M3_PRIM would take the last 2 free codes of the 3D family (0x86,
   0x87). *Recommend:* put both in the skippable block (e.g. 0xDC, 0xDD) so old receivers skip them and the 3D
   family keeps room.
3. **Library number 15** for the 3D object library (14 is proposed for tunes). *Recommend:* yes.
4. **Lite.** Ship the 8-entry subset (about 0.5 KB compressed) or text fallback only. *Recommend:* text fallback
   for Lite, subset optional.
5. **Mode (textured / plain / override) lives in M3PAINT, not in the reference op.** *Recommend:* yes, avoids
   two places for the same switch.
6. **M3_PRIM face order** as in §4.1 and group ids 16–26 as in §4.2. *Recommend:* adopt, confirm with the
   texture record owner.
7. **Glow flags list** appended to M3PAINT. *Recommend:* yes, if the texture record agrees that trailing bytes
   are ignored by receivers that do not know them.
8. **Decimation of multi-part meshes** is poor. *Recommend:* split into connected components before simplifying.
