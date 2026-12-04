# 0016. Stroke styles: line kinds, decorated lines, waveforms, shape outlines, motion

**Status:** Proposed (draft by Sparky for Matthew's review; Codex implements after acceptance)
**Spec:** §4–§5 stroke state (`STROKE`, `WIDTH`, `DASH`, `DASHOFF`, `CAPJOIN`, `MARKERS`, `ALPHA`), §9 core/extension table, new ops `SSTYLE`, `LSTYLE`, `ALPHA_SET`, animation property 9
**Related:** ADR 0009 (render limits), ADR 0010 (existing streams stay at style 0), ADR 0013 (compact presence-mask records; hard rule: no growth versus alpha for existing content), ADR 0015 (coordinate divisor; `CDIV` is opcode `05`, so this ADR uses `06`, `07`, `1D`)
**Reference prototype and graphical index:** `spec/line-styles/line-index/` (Appendix A). Matthew's list was "not exhaustive"; this revision adds the extra kinds below.
**Does not change:** shipped card artwork, the compiled v1 template pack, or `quill/`.

All example data is fictional or a famous public call: W1AW, N0CALL, K4XYZ. No personal station data is used.

---

## 1. Context and problem

SCRIBE has a sticky stroke state (§3 principle 3): width, dash, caps, joins, markers and paint are set once and used by whatever strokes next. Matthew wants named line types (ladder line, wire colour codes), decorated lines (weather fronts, railroad, fences), end arrowheads, parametric waveforms, gradients along a line, and optional motion. He also wants every one of these to be a **modifier for shapes**: a cold-front circle, a beaded rectangle, a hatched polygon, a two-tone dashed rounded rectangle. Brand work added three gaps: absolute alpha, a soft glow, and a width that varies along a path.

Two design rules run through the whole ADR:

1. **Static by default.** Every style draws a still picture unless a style carries an explicit, signed speed. Speed 0 (the default, 0 B) means static (§8).
2. **0 B when default.** Style 0 is today's stroke. Nothing in this ADR may make any existing stream, card or vector larger.

### 1.1 Already have

| feature | where (`spec/scribe-1.0.md`) | what it does today | gap |
|---|---|---|---|
| Sticky stroke state | §3 principle 3 (36); `D` default state (137) | fill none, stroke black, `WIDTH` 1; each `D` chunk resets | no reusable named style; no table in `H` |
| `STROKE` / `FILL` | ops `11` / `10` (363–364) | paint reference (0 none, *k* = palette slot *k*−1) | — |
| `WIDTH` | op `12` (351, 365) | constant, half-units | no width profile |
| `CAPJOIN` | op `17` (370) | butt/round/square caps; miter/round/bevel joins | — |
| `DASH` / `DASHOFF` | ops `18` / `1C` (371, 375; core §9 line 503) | custom dash array; static phase | no presets, no two-tone gaps, no closed-shape fit, no motion |
| `MARKERS` | op `1B` (374; core 504) | start and end, one size, types 0 none … 5 diamond, **open strokes only** | no barb, square, tee, half-arrow; no per-end size |
| `ALPHA` | op `1A` (373) | **multiplies** current opacity | no absolute set |
| `COLORA` | op `21` (381) | palette slot with its own alpha | does not fix multiplicative alpha |
| Canvas gradients | `LINGRAD` / `RADGRAD` `22`–`23` (78, 382–383, stops 73) | a gradient is a paint; stops are **canvas coordinates** | no along-path gradient |
| Elevation ramp | `MTRACK` b1 (833) | blue→green→yellow→red on a recorded track | not general |
| Open path ops | `LINE` `31`, `POLYLINE` `32`, cubic/quad/Catmull/B-spline `43`–`4E`, `P_END` bit 1 (387–414) | all use the current stroke state, markers on open paths | — (inheriting state is the right model) |
| Closed shapes | `POLYGON` `33`, `RECT`/`RRECT`/`CIRCLE`/`ELLIPSE` `34`–`37`, `PIE` `39`, `ARC` `38` (388–395) | honour `STROKE`, `WIDTH`, `DASH`, `CAPJOIN` | no named kinds; dash phase restarts and leaves a partial dash at the seam |
| `TABLE` borders | op `62` (417) | "grid lines use the stroke paint" | not specified that width/dash must apply |
| Map lines | §15.3 (826) | usual state for `GEOPATH`, `MROUTE`, `MTRACK`, `MAREA`, `MLINE`, `MRAY`, `MRINGS` | `MGRID` has its own dashed flag (839); `MLINE`/`MRAY`/`MROUTE` have their own arrow flags |
| SCHEM | §16 (956–1019) | expands to ordinary ops; reference expander forces `STROKE 1`, round caps, computed width, no dash | no way to style wires or part outlines |
| Animation | `TRACK` props 0–5, 6–8 (439–452) | tx, ty, rotation, scale, opacity, visible; cycle bit | no dash-phase or wave-phase property |
| Blur / filters | §9 (501, 516) | soft/alpha mask reserved as extension 1; filters deliberately outside the core | no bounded glow |
| `PUSH` / `POP` | (355, 425–426) | saves the whole state | — |

What is *not* missing: dashing an arbitrary path (`DASH`), different heads on each end of an open line (`MARKERS`), or a canvas-space gradient stroke (`LINGRAD`).

---

## 2. Decision summary

1. **One reusable stroke-style record** (`SSTYLE`, in `H`) selected by a sticky `LSTYLE` with a one-byte id. Style 0 = today's stroke, never written.
2. **Id layout** so built-in ids cost 1 B: ids **1–63** are rows of this stream's `H` style table; ids **64–127** are built-in kinds 1–64 (`id = 63 + kind`); kinds 65 and up (ids 128 and up) cost 2 B. This ADR defines **58 built-in kinds** in seven families (§4), up from the 7 of the first draft.
3. **Pattern along path** (§5): any glyph or `USE` symbol repeated at a spacing, on one or both sides, with alternation. Weather fronts, beads, railroad, fences and similar kinds are presets of it.
4. **Waveform kinds** (§6): sine, square, triangle, sawtooth, pulse, damped sine, AM, FM, chirp, seeded noise, with amplitude, wavelength or cycles, phase, duty, damping, modulation and seed. Defaults cost 0 B.
5. **Every kind styles closed outlines** (§7): rect, rounded rect, circle, ellipse, polygon, closed path, `PIE`, `TABLE` borders, map areas, SCHEM part outlines. Closed-path rules (even distribution, corners, side, start, direction) are normative.
6. **Motion is opt-in** (§8): one signed `speed` field. 0 = static (default, 0 B). Units: grid units/s for dashes and patterns, cycles/s for waveforms and periodic geometry. A still receiver freezes at phase 0 and loses nothing.
7. **Paint options** (§9, §10): two-tone and multi-tone, along-path gradient, value-mapped colour, glow, width profile, `ALPHA_SET`, and eight new end markers (types 6–13) with per-end size.
8. **Fallback and budget** (§12–§13): unknown style, kind or unit draws the base dash or a solid line. Existing content does not grow. The editor shows the graphical index as a visual picker (§14, Appendix A).

---

## 3. Style table and selection

| code | op | args | where |
|---|---|---|---|
| `06` | `SSTYLE` | `u id` (1–63), `u mask`, fields | `H` chunk (and leading ops of a `T` chunk) |
| `07` | `LSTYLE` | `u id` | drawing; sticky; saved by `PUSH`/`POP` |
| `1D` | `ALPHA_SET` | `b opacity` | drawing; sets current alpha to the byte |

`LSTYLE 0` and an omitted `LSTYLE` are the default; encoders MUST NOT write `LSTYLE 0`. Ids 64–127 name built-in kinds 1–64 exactly as in §4 (no table row needed). A table row may extend a built-in (set `kind` plus overrides). Ids 128–16383 are built-in kinds 65+ (2 B) or reserved library styles.

### 3.1 `SSTYLE` record

`mask` is unsigned LEB128, one bit per field, fields present in bit order. Frequent fields sit in bits 0–6 so the mask is 1 B in the common case.

| bit | field | encoding |
|---:|---|---|
| 0 | `kind` | `u` built-in kind (§4); absent = 0 solid |
| 1 | `dash` | `u n`, n × `u` grid units. Overrides the kind's own dash |
| 2 | `tones` | `u n`, n × `u paint`. Paints cycled along dashes, units or stripes; `n=1` paints only the gaps |
| 3 | `markers` | `b start`, `b end` (bit 7 of `end`: `u size_end` follows), `u size` |
| 4 | `pattern` | `b unit`, `u size` (half-units), `u spacing` (half-units), `b flags`, then `u symbol` if unit 31, `u n` if alt = every-N (§5) |
| 5 | `motion` | `s speed` (§8). Absent = 0 = static |
| 6 | `wave` | `u wmask`, then present values (§6) |
| 7 | `pathgrad` | `stops` (as `LINGRAD`, line 73), offsets along the path length |
| 8 | `valmap` | `u source`, `stops` (§10) |
| 9 | `glow` | `u radius` (half-units), `[u paint]` |
| 10 | `profile` | `u n`, n × (`b offset`, `u width` half-units) |
| 11 | `capjoin` | `b`, same as `CAPJOIN` |
| 12 | `pattern2` | second unit for alternation: `b unit`, `[u symbol]` |
| 13 | `ac` | `u half_period_ticks` (10 ms ticks): the sign of `speed` reverses every half period |
| 14 | `geometry` | `u gap` (half-units), `[u pitch]`: rail gap and rung pitch for ladder, double, triple, coax |
| 15 | `closed` | `b cflags`, `[u start]` (§7.4) |

Bits above 15 are reserved; a writer MUST NOT set them. A reader that meets an unknown bit stops reading the fields of that row, keeps the ones it understood, and draws the rest per §12. Rows are limited to 63 per stream.

---

## 4. Built-in kinds (registry ids 1–58; 59–64 reserved in the 1 B range)

Neutral kinds use the current `STROKE`. Coloured kinds name a standard-palette default (overridable by `tones`). Spacing, size and gap defaults are in grid units at `WIDTH 2`; kinds scale with `WIDTH` as noted. "Speed unit" is §8.

| id | kind | definition | speed unit |
|---:|---|---|---|
| **Basic and engineering** | | | |
| 1 | long dash | `DASH 14,6` | u/s |
| 2 | short dash | `DASH 7,5` | u/s |
| 3 | dot | `DASH 1,6`, round caps | u/s |
| 4 | dash-dot | `DASH 14,5,1,5` | u/s |
| 5 | dash-dot-dot (**boundary**) | `DASH 14,5,1,5,1,5` | u/s |
| 6 | ladder line | two rails (gap 7) plus rungs (pitch 8) that follow bends | u/s (rungs) |
| 7 | double line | two rails, gap 4.5 | — |
| 8 | triple line | three rails, gap 7 | — |
| 9 | centre line | `DASH 22,4,5,4` | u/s |
| 10 | phantom line | `DASH 22,4,5,4,5,4` | u/s |
| 11 | hidden line | `DASH 4,3` | u/s |
| 12 | hazard tape | two-tone stripes yellow/black, width 5, butt caps (incident perimeter) | u/s |
| **Pattern along path: marks** | | | |
| 13 | beads | filled circles, size 5, spacing 9, centred | u/s |
| 14 | diamonds | filled diamonds, size 7, spacing 13, centred | u/s |
| 15 | chevrons | open chevrons pointing along travel, size 7, spacing 11 | u/s |
| 16 | arrows along line | filled arrowheads pointing along travel, size 8, spacing 20 (routes, evacuation, flow) | u/s |
| 17 | ticks | perpendicular ticks, one side (outside), size 5, spacing 6 | u/s |
| 18 | hatching | slanted ticks, one side (outside), size 7, spacing 5 | u/s |
| 19 | crosses | plus marks, size 6, spacing 13 (survey, section) | u/s |
| **Infrastructure and map** | | | |
| 20 | railroad | line plus cross-ties (centred ticks, size 9, spacing 7) | u/s |
| 21 | fence (x) | line plus x marks, size 5, spacing 10 | u/s |
| 22 | fence (o) | line plus open circles, size 5, spacing 10 | u/s |
| 23 | power line | line plus pole ticks and dots, spacing 24 | u/s |
| 24 | pipeline | double line (gap 5) plus joints (centred ticks, spacing 26) | u/s |
| 25 | road (cased) | double line (gap 8) plus centre dash `8,6` | u/s |
| 26 | tunnel | double line with dashed rails `6,4` | u/s |
| 27 | wall | double line (gap 5) plus slanted hatch between, spacing 5 | u/s |
| 28 | levee / embankment | line, ticks outside (spacing 5), parallel thin line at 5 | u/s |
| 29 | cliff / escarpment | line plus alternating long and short hachures outside (9 / 4.5, spacing 12) | u/s |
| 30 | contour (intermediate) | thin solid, default maroon | — |
| 31 | contour (index) | thick solid (about 2.5 × the intermediate), maroon | — |
| **Weather** | | | |
| 32 | cold front | line plus filled blue triangles on the side of motion, size 9, spacing 17 | u/s |
| 33 | warm front | line plus filled red semicircles, size 9, spacing 17 | u/s |
| 34 | occluded front | purple line plus alternating triangle and semicircle on the same side, spacing 15 | u/s |
| 35 | stationary front | alternating blue triangles on one side and red semicircles on the **opposite** side; line alternates red/blue | u/s |
| 36 | trough | long dash `13,6`, maroon | u/s |
| 37 | dry line | scallop (small filled semicircles, size 7, spacing 11), maroon | u/s |
| 38 | squall line | red `DASH 14,5,2,5,2,5`, width 2.4 | u/s |
| **Cables and buses** | | | |
| 39 | coax | two rails (gap 5.5) plus centre conductor | — |
| 40 | twisted pair | two sines 180° apart, two-tone | cyc/s |
| 41 | shielded cable | centre line enclosed by dashed rails (gap 8) | u/s |
| 42 | bus (with slash) | thick line plus slash ticks, spacing 28 | u/s |
| 43 | harness bundle | three rails plus band ticks, spacing 30 | u/s |
| 44 | fibre | thin outer rails plus an inner dashed "light" line | u/s |
| **Springs, coils, loops** | | | |
| 45 | zigzag | triangle wave, sharp corners | cyc/s |
| 46 | spring | clipped (trapezoid) zigzag | cyc/s |
| 47 | coil (inductor humps) | semicircular humps on one side | cyc/s |
| 48 | loops | prolate cycloid loops (a coiled cord) | cyc/s |
| **Waveforms (§6)** | | | |
| 49 | sine | | cyc/s |
| 50 | square | duty 50% | cyc/s |
| 51 | triangle | | cyc/s |
| 52 | sawtooth | rising ramp, vertical fall | cyc/s |
| 53 | pulse | unipolar, duty 25% | cyc/s |
| 54 | damped sine | decaying amplitude | cyc/s |
| 55 | AM | carrier plus cosine envelope | cyc/s |
| 56 | FM | phase-modulated carrier | cyc/s |
| 57 | chirp | wavelength changes along the path | cyc/s |
| 58 | noise | seeded value noise | cyc/s |

**Semantic aliases.** "Boundary" is kind 5. Trail is kind 3, county line is kind 4. Editors list them under both names.

**Why these.** Ham radio: ladder line, coax, twisted pair, shielded, bus, harness, fibre, AM/FM/chirp/sine/square, power line, towers' guy and fence symbols. Schematics: inductor coil, spring, bus slash, wire dashes, centre and phantom lines. Maps and EmComm: boundary, railroad, road, tunnel, pipeline, levee, cliff, contour index, incident perimeter tape, evacuation arrows. Weather: the fronts, trough, dry line and squall line of a surface analysis chart.

**Weather front convention (normative for kinds 32–35, 37).** Decorations sit on the side toward which the front moves, and point that way. For an open path the default side is **left of travel**; the encoder reverses the path or sets side = right to flip it. For a closed shape the default side is **outside**. Stationary fronts put triangles on the left and semicircles on the right.

---

## 5. Pattern along path

A unit (a small glyph) is repeated along the path centreline. It is the mechanism behind kinds 13–29, 32–35, 37, 42–43 and is available to any style row through field 4.

```
pattern = b unit, u size, u spacing, b flags, [u symbol], [u n]
flags   = bits 0–2 side:  0 left, 1 right, 2 both, 3 alternate sides, 4 centred on the path,
                          5 outside, 6 inside, 7 reserved (= outside)
          bits 3–4 alt:   0 none, 1 alternate unit / pattern2, 2 alternate paint (tones[0], tones[1]),
                          3 every N-th unit uses pattern2 (u n follows)
          bit 5   upright (do not rotate with the tangent)
          bit 6   outline instead of fill
```

`size` and `spacing` are in half grid units (so 1 B up to 63.5 units).

**Units (`b unit`):** 0 none, 1 circle, 2 open circle, 3 triangle, 4 open triangle, 5 semicircle, 6 open semicircle, 7 diamond, 8 square, 9 open square, 10 chevron, 11 filled arrow, 12 tick (one side), 13 tick (centred), 14 slash, 15 hatch (slanted tick), 16 x, 17 plus, 18 tee, 19–30 reserved, **31 `USE` symbol**.

**Unit frame.** Origin on the path point, +x along travel, +y toward the decorated side. Triangles, semicircles and ticks stand on the path with the apex toward the side; centred units straddle it. "Both" mirrors the unit; "alternate sides" flips every unit.

**USE-symbol escape (unit 31).** `u symbol` is a `SYMDEF` id of this stream (0–127) or a library symbol (≥128). The symbol is authored in a 16-unit box with its origin on the path, +x along travel, and its apex toward **−y (screen up)**, which is the left side of a rightward path; the renderer mirrors it for right-side placement. It is scaled by `size/16` (the same arithmetic as `USE`'s `scale16`). The symbol inherits the current stroke and fill unless its body sets its own; `alt = paint` supplies the paints. A custom glyph drawn in the card can therefore be the repeat unit: 8 B once, 2 B per use (§11).

**Placement** follows §7.3 (even distribution, corner snap). Units are placed on the base kind's centreline, not on a wave crest.

---

## 6. Waveform kinds

A waveform kind displaces the centreline along its left normal by `amp · f(phase)`. It follows any path, including the outline of any shape (§7), and keeps the base `WIDTH`, caps and joins (square, pulse and sawtooth use miter joins so their edges stay vertical).

`wmask` is LEB128; values follow in bit order. Defaults cost 0 B.

| bit | param | unit | default | meaning |
|---:|---|---|---|---|
| 0 | `amp` | half-units | 8 (4 units) | peak displacement |
| 1 | `wavelength` | half-units | 28 (14 units) | one cycle along the path |
| 2 | `cycles` | `u` | — | exact cycles over the whole path; overrides `wavelength` |
| 3 | `phase` | 1/256 cycle | 0 | starting phase |
| 4 | `duty` | 0–255 | 128 (pulse kind default 64) | square and pulse high fraction |
| 5 | `damping` | 1/16 e-fold per cycle | 0 (damped sine default 22) | amplitude × exp(−damping/16 · cycles) |
| 6 | `depth` | 0–255 | 191 | AM depth (÷255); FM index in 1/16 rad (default 64 = 4); chirp end/start wavelength ratio in 1/16 (default 64 = 4×) |
| 7 | `modcycles` | 1/8 cycle | AM 20, FM 12 | modulator cycles over the whole path |
| 8 | `seed` | `u` | 1 | noise seed |

**Definitions** (φ = cycles along the path + phase; f = φ mod 1): sine `sin 2πφ`; square `+1` if f < duty else `−1`; triangle `1 − 4|((f + ¼) mod 1) − ½|`; sawtooth `2f − 1`; pulse `+1` if f < duty else `0` (unipolar, drawn toward the left side); damped `sin 2πφ · e^(−d·cycles·u)`; AM `sin 2πφ · (1 − depth(½ + ½ cos 2π m u))` with u = position 0–1 and m = modcycles; FM `sin(2πφ + index · sin 2π m u)`; chirp phase `cycles · (u + k u²/2)/(1 + k/2)` with k = ratio − 1.

**Noise (normative PRNG).** xorshift32: `x ^= x << 13; x ^= x >> 17; x ^= x << 5` (32-bit), seed 0 is treated as 1. Knot values are `q = out >> 24`, `v = (q − 127.5)/127.5`, one knot per half wavelength, linearly interpolated. Known answer for seed 7: outputs `1892583, 470389255, 3882205507, 3069989445`; seed 0 (= 1): `270369, 67634689, 2647435461`.

**Combination.** Waveforms take flow (§8: phase speed in cycles/s), two-tone (the dash array cycles along the wave's own arclength), `pathgrad` and `valmap` (offsets along the **centreline**), glow and `profile` (the profile scales `amp`). Patterns on a waveform style sit on the centreline.

**Bytes.** Kind 49 with defaults: `LSTYLE 112` (`07 70`), 2 B. A custom sine (amp 6, wavelength 20 units): one `SSTYLE` row of 6 B (id, mask `0x41`, kind, `wmask`, amp, wavelength) once, then 2 B per use.

---

## 7. Shapes: every kind styles closed outlines

Line styles are modifiers for shapes. Every `LSTYLE` kind, including patterns, waveforms, ladder and two-tone, applies to the **outline** of: `RECT`, `RRECT`, `CIRCLE`, `ELLIPSE`, `POLYGON`, closed paths (`P_CLOSE`, closed Catmull-Rom and B-spline), `PIE`, `TABLE` borders, `MAPVIEW` areas (`MAREA`, closed `GEOPATH`, `MRINGS`, the map frame) and SCHEM part outlines. Fill is unchanged. `ARC` and open paths follow §7.1 as open outlines.

### 7.1 Which outline

| op | outline | start | travel |
|---|---|---|---|
| `RECT`, `RRECT` | the rectangle (for `RRECT`, the arcs are part of it) | top edge, after the corner arc for `RRECT` (top-left corner for `RECT`) | clockwise on screen |
| `CIRCLE`, `ELLIPSE` | the curve | east point (angle 0) | clockwise on screen (increasing angle) |
| `POLYGON`, closed path | the vertex ring | first vertex as drawn | clockwise on screen: a counter-clockwise ring is reversed about its start vertex |
| `PIE` | centre → arc start → arc → centre | the centre | as drawn |
| `ARC`, open paths | the stroke itself (open) | first point | as drawn |
| `TABLE` | outer frame as a `RECT`; each inner rule as an open segment | frame: top-left; rules: left→right, top→bottom, in row then column order | frame clockwise; rules forward |
| `MAREA`, closed `GEOPATH` | the projected ring | first record vertex | clockwise on screen after projection |
| `MRINGS` | each circle | east | clockwise |
| `MAPVIEW` frame | the frame rectangle (circle for projection 2) | top-left / east | clockwise |
| SCHEM part | the closed body outline in symbol space | per symbol definition | clockwise; text, pins and junction dots are not styled |

A compound path with several subpaths treats each subpath as its own ring. "Outside" always means away from that ring's own interior; hole rings are not special-cased.

### 7.2 Side

For a closed ring in the normalised (clockwise) direction, **left of travel is outside** and right is inside. Sides 5 (outside) and 6 (inside) are therefore independent of how the sender ordered the vertices; sides 0 (left) and 1 (right) are relative to the travel direction and flip if `cflags.reverse` is set.

### 7.3 Distribution, corners, seams

1. **Even distribution on closed rings.** With perimeter L and nominal spacing σ: `n = max(1, round(L/σ))`, units at `s_k = start + (k + ½)·L/n`. The spacing is adjusted so the pattern closes with no short gap at the seam. `cflags.nofit` keeps σ exact.
2. **Open paths.** `n = floor(L/σ)` units at `s_k = o + kσ` with `o = (L − (n−1)σ)/2`, so the pattern is centred. If L < σ but L ≥ size, one unit is centred.
3. **Dash and rung fit.** For the built-in kinds and for a style's `dash`, closed rings scale the period by `L/(n·period)`, `n = max(1, round(L/period))`, so no partial dash is left at the seam. Open paths start the pattern at the first point (as `DASH` does today). The plain `DASH` op, with no `LSTYLE`, is unchanged.
4. **Corner snap.** A unit whose footprint (±size/2) would straddle a vertex that turns more than 20° is moved along the path to the nearest position that clears the vertex. Units never fold over a corner. On a smooth curve (flattened at the renderer's tolerance) a unit uses the local tangent.
5. **Rails (ladder, double, triple, coax, pipeline, road, wall, fibre).** Parallel offset curves with miter joins limited to 3 × the offset, beyond which the join is bevelled. The inner side of a tight corner is clipped so offset curves never loop. Rungs and cross-ticks are never placed in a clipped zone. A circle or ellipse gets concentric offsets.
6. **Waveforms on rings.** The cycle count is `n = max(1, round(L/λ))`, so the wave closes on its first sample. Phase 0 is at the start point. The displacement uses the mitred offset normal at corners (no kink).
7. **Markers and AC.** End markers are ignored on closed rings (there are no ends). A flow speed on a ring runs around the ring; `ac` reverses it.

### 7.4 `closed` field

`cflags`: bit 0 reverse direction; bit 1 `nofit` (exact spacing); bit 2 start offset follows (`u`, grid units along the ring, moves the start point). Absent = defaults above, 0 B.

### 7.5 `TABLE`, map and SCHEM specifics

- **`TABLE`:** the style applies to the frame and the rules. Rules ignore end markers and flow. A one-sided pattern on a rule uses the left of its travel: up for a horizontal rule (left to right), east for a vertical rule (top to bottom). Ladder, double and triple fall back to **double** on the frame and **solid** on inner rules (no room between cells). Header shading and zebra rows are unchanged.
- **Map areas:** pattern spacing is measured in canvas units on the projected outline. `MGRID` b1 (dashed) is honoured only when `LSTYLE` is 0; otherwise the style wins.
- **SCHEM:** the style current at the `SCHEM` op applies to wires, nets and part body outlines. Pins, text and junction dots stay as they are. An option bit in the SCHEM extension list (bit 5) restricts the style to wires; see open question 3.

---

## 8. Motion: static by default, explicit signed speed

All styles are static. Motion exists only when a style row carries `motion` (field 5): one zig-zag signed varint `speed`.

- **`speed = 0` (default, field omitted): static.** 0 B.
- **Sign** is direction along the path: positive = toward the path end (closed shapes: clockwise on screen), negative = toward the start. `cflags.reverse` flips the travel direction and therefore the meaning of the sign.
- **Magnitude** is in **1/8 unit per second**, where the unit depends on the kind (last column of §4):
  - **u/s** kinds (dashes, patterns, rungs, hazard tape, cable decorations): grid units per second along the path. `+24` = 3 grid units/s; 1 B covers ±7.9 u/s.
  - **cyc/s** kinds (waveforms 49–58, zigzag, spring, coil, loops, twisted pair): cycles per second of phase. `+8` = 1 cycle/s; 1 B covers ±7.9 cycles/s.
- **Phase** at playback time t (seconds, 0 at first display) is `phase0 + speed/8 · t`. `phase0` is the static phase (the wave `phase`, or dash offset 0).
- **AC (`ac` field).** The sign of `speed` reverses every `half_period_ticks` × 10 ms. A static render shows phase 0 with **both** end markers (or double-headed arrows) when the style has markers, so direction is not lost.
- **`TRACK` property 9 (`dash-phase`)** keys phase directly, in 1/8 unit (or cycle), for non-constant motion. If both a track and a `speed` exist, the track wins. A track is itself an explicit opt-in.
- **Applies to every kind:** dashes (`DASHOFF` advances), pattern units (placement shifts, wrapping at spacing; closed rings wrap seamlessly), rungs, waveform phase, and styles combined with gradients or two-tone (the tones and gradient travel with the dash or the wave; a gradient stays fixed in path space unless `valmap` says otherwise).

**Static fallback (normative).** A decoder with animation off or unimplemented, a still export, or a print draws phase 0: everything is present, nothing is omitted. No capability bit is set (bit 4, animation, is must-understand and would reject still receivers). Animation never changes the byte stream's meaning; it is display only, at most 30 frames per second.

---

## 9. End markers

Existing `MARKERS` types 0–5 are unchanged. New types (append-only): **6** barb (open V), **7** filled barb, **8** open square, **9** filled square, **10** tee (perpendicular bar at the tip), **11** half-arrow left, **12** half-arrow right, **13** filled diamond (type 5 stays as is). The style `markers` field gives a size per end (`u size`, optional `u size_end`); the standalone `MARKERS` op keeps one size and stays valid. Markers apply to open paths only. Map ops with their own arrow flag (`MLINE` b4, `MRAY` b4, `MROUTE` b2) keep it as a shortcut for type 1; a style with markers overrides it. The graphical index shows every type at three sizes, at one end and at both.

---

## 10. Paint along the line, glow, width, alpha

- **Two-tone and multi-tone (`tones`).** Paints are cycled through the dash array (or dots, pattern units, stripes). `n = 1` paints only the gaps; `n = 2` is the wire colour code (red/black, brown/white); longer lists are multi-stripe. Kind 12 (hazard tape) and kind 40 (twisted pair) are presets.
- **`pathgrad`.** Stops at offsets 0–255 along the **centreline length**, not canvas coordinates. Red-hot to blue-cold on a lead is four stops. A gradient paint used as a fill falls back to its first stop.
- **`valmap`.** `source`: 0 none, 1 elevation (the `MTRACK` b1 ramp), 2 a `DATASET` series id (`u` follows), 3 per-vertex values packed after the path (reserved; absent = 0). Stops name the colours. Without values the field is ignored and `pathgrad` or the solid stroke is used.
- **Glow.** An extra half-width `radius` (half-units, at most 64) drawn under the stroke in `paint` (default: the stroke paint at alpha 80). A renderer draws at most two understroke passes and never needs a blur or offscreen layer. Extension 1 and the blur reservation in §9 stay for a heavier effect.
- **Width profile.** Offsets 0–255 along the path, widths in half-units, linearly interpolated; `n = 0` means the current `WIDTH`. A script stroke that swells is three stops. Waveforms scale `amp` by the profile.
- **`ALPHA_SET`.** Sets current opacity to the byte. `ALPHA` stays multiplicative. Use `ALPHA_SET`, a `PUSH`/`POP` group or `COLORA` when the next paint must be opaque again.

---

## 11. Bytes and the hard rule

The sizes per selection include the opcode. Row sizes below are row bodies and exclude the framing of the shared style table.

**Hard rule.** No existing stream, shipped card, starter vector or alpha TPLREF may grow. Style 0 is implicit. CI compares against `8baf77d` (and the PR #43 compact budgets for template payloads). A saving on a new diagram cannot offset a regression on an old one. Plain `DASH`, `MARKERS` and `ALPHA` are unchanged and remain the cheapest form for what they already express.

| case | today | this ADR |
|---|---|---|
| Any current card or vector | unchanged | **0 B** extra |
| Built-in kind (cold front, railroad, sine, ladder, coax …) | not expressible, or tens of ops | `LSTYLE 95` etc.: **2 B** |
| W1AW feedline as two rails + `REPEAT` rungs | 40+ B of geometry | one centreline + `LSTYLE 69`: path + **2 B** |
| Cold-front circle (circle op + style) | circle + ~16 triangle polygons | `CIRCLE` + `LSTYLE 95`: **+2 B** |
| Two-tone dashed rounded rectangle | two outlines | row: id 1, mask `0x05`, kind 2, tones 2 + 2 paints = **6 B** once, **2 B** per use |
| Marching dash, 3 u/s | not expressible | row: id 1, mask `0x21`, kind 1, speed 48 = **4 B** once |
| Custom sine, amp 6, λ 20 | not expressible | **6 B** once |
| Custom `USE` glyph as repeat unit | repeated `USE` ops | row: id 1 (1), mask `0x10` (1), unit 31 + size + spacing + flags + symbol (5) = **8 B** once, **2 B** per use |
| Red→blue gradient, 4 stops | a straight-path `LINGRAD` | **9 B** once, 2 B per use |

Counting opcode 07, kinds 65–16320 cost 3 B per selection. A table row costs 2 B per selection for up to 63 distinct styles in a picture.

---

## 12. Forward fallback

- **Unknown style id, kind or table field:** the line draws as the style's **base dash if it has one, otherwise a solid line** in the current `STROKE` and `WIDTH`. The stream is not rejected.
- **Unknown pattern unit** or a missing `USE` symbol: no decoration; the base line (and its dash) is drawn.
- **Unknown waveform kind or parameter bit:** the centreline is drawn (solid, or with the base dash); unknown bits are ignored.
- **Unknown marker type:** that end has no marker; the other end and the line are kept.
- **`motion` unknown or animation off:** static (§8).
- **`ALPHA_SET` unknown:** alpha is left unchanged; a sender who needs opaque output on old receivers uses a `PUSH`/`POP` group.
- None of this is must-understand; no capability bit is set by default. A line that loses its rungs or its flags is still a line.

**ADR 0009 additions** (stop drawing and show a notice; never reject):

| limit | value |
|---|---|
| dash array `n`; tone paints | 16; 8 |
| width-profile, gradient and valmap stops | 16 each |
| pattern units per path / per picture | 1,000 / 20,000 (each also counts toward the 100,000-shape budget) |
| `USE`-symbol unit body | 256 ops; expansion counts toward the 5,000,000 op budget |
| waveform samples per path; cycles per path | 20,000; 2,000; at least 8 samples per cycle |
| noise knots | 4,096 |
| rungs or rail samples per path | 1,000 |
| glow passes; radius | 2; 64 half-units |
| `SSTYLE` rows per stream | 63 |
| animated styles active in one picture | 64 |
| animation frame rate; animated vertices per frame | 30 fps; 50,000 |
| `|speed|` | 2,047 (1/8 unit per second) |

---

## 13. Conformance vectors

Python and Rust MUST agree byte for byte, and pixel for pixel at a stated size at t = 0 (static). Paths: `spec/vectors/lstyle/`, `conformance/valid/lstyle_*`, `conformance/invalid/lstyle_*`.

| id | what it checks |
|---|---|
| `lstyle_absent`, `lstyle_zero_omitted`, `lstyle_budget` | no op for style 0; every shipped card and vector byte-identical; PR #43 ceilings hold |
| `lstyle_kinds_1_58` | one S-curve per kind, still frame, checked against the index swatches |
| `lstyle_pattern_sides` | sides 0–6 and alternation on one path; both sides; alternate paint; every-N |
| `lstyle_use_symbol` | unit 31 with an in-stream `SYMDEF` and a library symbol; mirrored on the right side; missing symbol falls back to the base line |
| `lstyle_front_convention` | kinds 32–35, 37 on an open path (left) and on a circle (outside); stationary front opposite sides |
| `lstyle_closed_rect`, `_rrect`, `_circle`, `_ellipse`, `_polygon_cw_ccw`, `_path`, `_pie` | start point, direction, even distribution (`n`, seam), corner snap, outside/inside; a CCW polygon reverses about its start vertex |
| `lstyle_closed_dash_fit` | closed rect dash closes without a partial dash; open path starts at the first point; plain `DASH` unchanged |
| `lstyle_rails_corners` | ladder, double, triple on a rect and a polygon: miter limit, clipped inner corner, no rung in the clip |
| `lstyle_table_map_schem` | `TABLE` frame double + dashed rules, no markers on rules; `MAREA` ticks inside; `MRINGS`; SCHEM part outline and wires, pins unstyled |
| `lstyle_wave_kinds` | sample tables for kinds 49–58 with default and custom parameters; closed rings close on the first sample |
| `lstyle_noise_prng` | the xorshift32 known answers in §6 |
| `lstyle_markers_6_13` | each type, three sizes, one and both ends; types 0–5 match `MARKERS` |
| `lstyle_tones_grad_valmap` | two-tone, three-tone, gaps-only, `pathgrad` along a bend (a `LINGRAD` control does not match), `valmap` elevation |
| `lstyle_glow_profile_alpha` | glow understrokes, 3-stop taper, `ALPHA` vs `ALPHA_SET` |
| `lstyle_motion_default_static` | no `motion` field = static; byte-identical to the same row with speed 0 omitted |
| `lstyle_motion_frames` | marching dash +24, chevrons +24, sine +8, sine on a circle +8, cold front −16: frames at t = 0, T/4, T/2, 3T/4 (checked PNGs); sign and unit per kind |
| `lstyle_motion_ac` | `ac` reversal; the static frame shows both end markers |
| `lstyle_motion_track` | `TRACK` property 9 overrides `speed` |
| `lstyle_unknown` | kind 200, an unknown unit, an unknown row bit: base dash or solid, not rejected |
| `lstyle_limits` | each ADR 0009 limit above produces the notice, not a reject |
| `lstyle_index_complete` | CI: every registry kind, marker type and optional field has a swatch in the index; the committed index regenerates byte-identically |

---

## 14. Editor: the graphical index is the picker

The editor MUST present the graphical index (Appendix A) as a **visual picker**, not a text list.

- Tiles are the per-swatch SVGs (`swatches/*.svg`), grouped in the sheet's order: basic, marks, infrastructure and map, weather, cables, springs and coils, waveforms; then end markers (type × size, one end and both), paint (two-tone, gradient, value map, glow, width profile, alpha), shapes and waveforms on shapes.
- Each tile shows the kind id, name, `LSTYLE` id and byte cost. Selecting a tile sets `LSTYLE` for the selection; editing parameters (spacing, size, side, amplitude, wavelength, duty, damping, modulation, seed, tones, gradient stops, markers, closed-shape flags) creates a style row and shows its added bytes.
- A **preview target** toggle applies the tile to an open line, a rectangle, a circle and a polygon so closed-shape behaviour is visible before it is chosen.
- Motion has one control: a signed **speed** field and a play/pause button. Speed 0 (the default) is shown as "static". The preview animates only when speed is non-zero and the user presses play.
- Tiles are generated from the reference geometry and are never transmitted. CI fails if a kind has no tile.

---

## 15. Consequences

- Antenna, schematic, map, EmComm and weather drawings name a line type once and reuse it for 2 B, including ladder line that follows bends and weather fronts that close around a circle.
- Existing cards do not grow; older decoders still draw a solid or already-dashed line.
- Closed shapes get the same styles as lines, with defined start, direction, side, spacing and corner rules, so two renderers draw the same picture.
- Motion is opt-in, signed, bounded and always has a static rendering.

## 16. Alternatives considered

- **A style byte on every shape opcode.** Breaks existing ops and adds a byte when default. Sticky state is the format's rule.
- **Only extend `DASH`.** Cannot express ladder, patterns, waveforms, two-tone, gradients, motion.
- **Ladder or fronts as library symbols plus `REPEAT`.** Rungs and triangles do not follow bends or close around a circle; a receiver-generated pattern on the centreline does.
- **Must-understand capability.** Would reject pictures on still receivers; the fallback is a solid line.
- **Gaussian glow in the core.** Contradicts §9's filter reservation; two understrokes are the bounded stand-in.
- **Per-kind opcodes (one op per front, per wave).** Dozens of ops; one table and a kind number are smaller and extensible.
- **Motion on by default for flow kinds.** Rejected by Matthew: all styles are static unless a signed speed is given.

---

## 17. Open questions for Matthew

1. **Id layout.** Built-in kinds 1–64 with one-byte ids (64–127) with table rows at ids 1–63 (recommended), versus all built-ins at 2 B with 1 B reserved for table rows. The recommended layout keeps both the common built-ins and up to 63 custom styles at 2 B per use.
2. **Speed resolution.** 1/8 unit (or cycle) per second, zig-zag varint, ±7.9 in 1 B (recommended), versus 1/16 for slower flows (1 B tops out at ±3.9).
3. **SCHEM scope.** `LSTYLE` applies to wires and part outlines, with an option bit to restrict it to wires (recommended), versus wires only in v1.

---

## 18. Release notes line

Line and shape styles: a reusable stroke style, chosen with a 1-byte id (style 0, today's stroke, costs nothing), adds 58 built-in kinds: long and short dash, dot, dash-dot, ladder, double and triple lines; beads, diamonds, chevrons, arrows, ticks and hatching; railroad, fences, power line, pipeline, road, wall, levee, cliff and contours; cold, warm, occluded and stationary fronts, trough, dry line and squall line; coax, twisted pair, shielded cable, bus, harness and fibre; zigzag, spring, coil and loops; and sine, square, triangle, sawtooth, pulse, damped, AM, FM, chirp and noise waveforms. Any glyph or symbol can repeat along a line. Every style also outlines closed shapes (rectangles, circles, polygons, table borders, map areas, schematic parts). Two-tone, along-path gradients, glow, variable width and eight new arrowheads are included. Everything is static unless a style gives an explicit signed speed. Unknown styles draw as a solid line. Existing cards do not grow.

---

## Appendix A. Graphical index (reference prototype)

Location: `spec/line-styles/line-index/` (`README.md` there lists the files).

| artifact | content |
|---|---|
| `line-index.png`, `line-index.svg` | overview contact sheet, 1800 × 3924: the seven kind families (58 swatches), end markers (types 1–13 × sizes 6/10/14, one end and both), paint options (two-tone, three-tone, gradient, value map, glow, width profile, `ALPHA_SET`, AC static fallback), a **shape row** (cold-front circle, beaded rectangle, hatched polygon, two-tone dashed rounded rectangle, ladder ellipse, `TABLE` border, map area, SCHEM part outline), a **waveform-on-shape row** (sine on a circle, square on a rectangle, sawtooth on a hexagon, noise on a polygon, AM on an ellipse, FM on a rounded rectangle), and **animation frame strips** (marching dash, chevrons, sine, sine on a circle, AC arrows, cold front on a circle) with a static first cell and frames at t = 0, T/4, T/2, 3T/4 |
| `swatches/*.svg` | 118 small SVGs for the picker tiles |
| `index.json` | manifest: file, section, kind, family, label, `LSTYLE` id, bytes |
| `lineproto.py`, `kinds.py`, `build_index.py` | prototype geometry (path sampling, offsets, pattern placement, corner snap, waveforms), the registry of §4, and the builder |

Built with SCRIBE's own `Builder` and `render_png` / `to_svg` (read-only clone). Where an op exists the prototype uses it (`DASH`, `DASHOFF`, `MARKERS` for types 1–5, polylines, polygons, circles, `COLORA`); the new kinds are generated from those primitives, so the index shows what the proposed receiver behaviour looks like and doubles as a reference for the vectors.

Prototype limits: integer grid coordinates at a 300 × 64 swatch (a real implementation can use ADR 0015's divisor), integer dash arrays (closed-shape seams are close, not exact), the along-path gradient is drawn as short solid segments, colours are tuned RGB rather than the registry's standard-palette paints, and animation is shown as frames, not played.
