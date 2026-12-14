# v02-12. Line styles, shape outlines, waveforms and end markers for 0.2 (rebased ADR 0016, widened catalogue)

**Status:** DRAFT for Matthew. Slice 7b-1 (Dec 14, 2026) implements the wire format: SSTYLE 0xDE and LSTYLE 0xDF, the 196-kind catalogue table (`spec/v02/linekinds.json`), Python and Rust codecs and vectors (`spec/vectors/lstyle_wire.json`); 7b-2 to 7b-4 draw every kind: the shared engine and 131 built-ins, the 34 end markers and colour modes, and the 65 recipe kinds through one generic recipe engine (`spec/line-styles/recipes/DSL.md`). The line-art recipe library is library id 17 (REQLIB), bundled as `spec/v02/lineart-library-17.json`.
**Source:** ADR 0016 draft and its prototype spec/line-styles/. The draft is included in this tree as [docs/adr/0016-line-styles.md](../0016-line-styles.md) (copied unchanged from origin/docs/proposed-line-styles, PR #48, closed unmerged), so the definitions this ADR inherits by reference are versioned here; where this ADR differs, this ADR wins.
**Rebased onto:** proposed-v02-reorganization.md (D1 to D22: grammar 2, opcode map, skippable block 0xB0 to 0xDF, fused ops, Lite), numbering plan v02-01-numbering-plan.md, Lite profile v02-08-lite-profile.md. Format follows v02-09-textures-and-fill-patterns.md.
**Owner's request (Dec 13, 2026):** "many different line styles for about every purpose, it's cheap", with waveforms and engineering styles covered thoroughly, adjustable pattern parameters, a wider end-marker set, picker groups, and a visual style sheet.
**Number:** v02-10 is custom form data and v02-11 is the on-air trim (PR #254), so this is v02-12.

Style sheet (every kind by picker group and tier, the three size controls demonstrated, every end marker): [spec/line-styles/style-sheet/style-sheet.pdf](../../../spec/line-styles/style-sheet/style-sheet.pdf) and style-sheet-page1.png to style-sheet-page14.png (vector PDF; PNGs rendered at 4960 x 7016).

---

## 0. Summary (plain English)

1. **196 line kinds** (ids 0 to 125 and 128 to 197): ADR 0016's 58, plus solid (kind 0), plus 137 new ones, including roads, a Fun group (fences, trees and shrubs, coins and treasure, and other realistic vector art) and realistic wires. Every kind can also outline closed shapes (rules unchanged from ADR 0016 section 7).
2. **Three size controls, always independent: WIDTH, PATTERN SIZE, SPACING** (plus MARKER SIZE for end markers). WIDTH is the thickness of the line, PATTERN SIZE is the size of each unit, SPACING is the repeat interval (definition table in section 0.1; every kind's row in section 6 maps its parameters onto these names). Changing one never changes the other two.
3. **Defaults cost 0 B.** A built-in kind is one LSTYLE with the kind as a varint. Kinds 0 to 127 cost 1 B of payload. Changed parameters are presence-masked, so an unset parameter costs 0 B.
4. **Codes move into the skippable block:** SSTYLE 0xDE and LSTYLE 0xDF (section 2).
5. **Picker groups** are UI only and never sent: General (default open), Drafting and engineering, Electrical and RF, Waveforms, Maps and boundaries, Weather, Decorative, Hand-drawn, Fun, plus End markers.
6. **End markers widened to 34 types** (0 to 33). Start and end are set independently; marker size is its own control, and its default follows the line's PATTERN SIZE instead of 4 x width (section 7).
7. **Two tiers.** 131 BUILT-IN kinds (dashes, drafting, electrical, waveforms, maps, weather and other procedural geometry) are hand-coded in each receiver. 65 RECIPE kinds (the art-heavy Fun and realistic kinds) are DATA in a bundled library and are drawn by one generic recipe engine, so new recipe kinds ship with library updates and need no receiver code (section 6.4). Kind ids and the wire format are the same for both tiers.
8. **Ids are remapped** from ADR 0016 so General gets the lowest ids (section 4). 0.2 is breaking and ADR 0016 never shipped, so nothing on air changes.

### 0.1 The size controls (definitions)

Four controls, all independent. Each kind's row in section 6 says which of its parameters is which.

| control | wire | what it is | examples | what it never does |
|---|---|---|---|---|
| **WIDTH** | the stroke width (unchanged) | thickness of the line itself, or of the kind's carrier: the wire of a light string, the mortar joint of bricks, the body of a rope, the rails of a fence. Kinds drawn only as units (dots, stars, trees, coins) have no carrier and ignore it | sine line weight; wire thickness of Christmas lights; mortar joint of bricks; rope body | change unit size or spacing |
| **PATTERN SIZE** | PS (DS for the six dash-plus-decoration kinds 77, 90, 92, 96, 98, 99; the kind's GAP where it has no PS) | size of each repeated unit | wave amplitude, dot diameter, dash length, brick height, bulb size, knot size, tree height, coin diameter, coil diameter | change the line thickness or the repeat interval |
| **SPACING** | PP | the repeat interval measured along the line by arc length: wavelength (frequency = 1 / SPACING), bulb pitch, post spacing, brick length, the gap between dashes or dots (the row says which) | wavelength 14 = 1/14 cycle per unit; bulb every 16 units | change unit size or line thickness |
| **MARKER SIZE** | per-end size (section 7) | size of an end marker. Default: follows the line's PATTERN SIZE (max of it and 2 x WIDTH); no pattern size: GAP, else 4 x WIDTH. An explicit size overrides and stays fixed | arrowhead on a big-amplitude wave grows with the wave | follow WIDTH once set |

Extra, kind-specific parameters (phase PH, duty DU, damping DA, seed SD, rail gap GAP, pattern weight WD and the rest of section 5) stay what they are. Worked example, sine (kind 9): WIDTH 1.3 is the line weight; PS 4 is the amplitude (the wave is 8 units tall); PP 14 is the wavelength. Doubling PP halves the frequency and leaves amplitude and weight alone; doubling PS doubles the height and leaves wavelength and weight alone; doubling WIDTH only thickens the line. The style sheet page "The three size controls" shows this for sine (9), dots (3), bricks (130) and Christmas lights (128), one control varied per row.

## 1. What carries over from ADR 0016 unchanged

Unless a section below says otherwise, ADR 0016 applies as written: pattern-along-path units and flags (its section 5), waveform definitions, the noise PRNG and its known answers (section 6), closed-outline rules for every shape, TABLE, map and SCHEM (section 7), motion with signed speed, static by default (section 8), tones, along-path gradient, value map, glow and width profile (section 10), fallback rules and limits (section 12) and the conformance vector list (section 13). Two ADR 0016 rules are **changed**:

- ADR 0016 said pattern defaults are "in grid units at WIDTH 2; kinds scale with WIDTH". **Replaced:** pattern defaults are absolute grid units and never scale with WIDTH (Matthew, Dec 13, 2026).
- ADR 0016's marker types 6 to 13 and marker field are **replaced** by the marker model in section 7.

0.2 has no H chunk: SSTYLE rows go in the canvas header ops (the D4 replacement for H) or at the start of a drawing chunk, before first use.

## 2. Codes: SSTYLE and LSTYLE move to the skippable block

| op | ADR 0016 / plan reservation | 0.2 code (this ADR) | grammar |
|---|---|---|---|
| SSTYLE style row | 0x07 | **0xDE** | skippable: code, u len, body |
| LSTYLE selection | 0x08 | **0xDF** | skippable: code, u len, body |
| CDIV | 0x06 | 0x06 (unchanged) | fixed |

**Decision: move both into the skippable block.** A line style is decoration on top of a line that is still drawn without it. In the skippable block, any receiver that does not implement line styles (a Lite receiver, a minimal viewer, a later receiver that drops them) skips SSTYLE and LSTYLE by len and draws the plain line in the current stroke and width. At 0x07/0x08, which are fixed grammar, a receiver that does not know the code cannot find the next op: the stream is invalid there, and a Lite receiver stops drawing that chunk and shows "needs Full" (Lite profile section 5). Old alpha receivers do not matter, but receivers that skip unknown content still do, and that is what the skippable block is for. D3 also says later additions go into the block's free slots.

**Cost:** +1 B (len) per SSTYLE row and per LSTYLE. A built-in kind selection is **3 B** instead of 2 B. Style 0 (solid) is still never written, so existing cards stay at 0 B extra. 0x07 and 0x08 become free.

## 3. Selection and ids

    LSTYLE  body = u kind      kind 0 = solid (never written); 1-127 built-in (1 B); 128+ see below
    SSTYLE  body = u row (1-63), u mask, fields in bit order

- A built-in kind is selected by its own number. Kinds 1 to 127 cost 3 B per selection (code, len, kind).
- Custom rows: LSTYLE values **16320 to 16382** select rows 1 to 63 (2 B varint), so a custom style costs 4 B per selection. Ids 198 to 16319 are reserved for future kinds (built-in or recipe) (2 B varint, 4 B per selection).
- ADR 0016's layout (table rows at ids 1 to 63, built-ins at 63 + kind) is dropped: it would push kinds above 64 to a 2 B id, and this catalogue has kinds up to 113.

SSTYLE mask bits are as ADR 0016 section 3.1, with these changes: bit 6 wave becomes **params** (section 5) for every kind; bit 4 pattern keeps the unit, flags, symbol and alt count but **drops its size and spacing**, which move to params (PS, PP); bit 3 markers becomes the marker record of section 7. The other bits are unchanged.

## 4. Kind ids and the remap from ADR 0016

General takes ids 0 to 9. The other 0016 kinds keep their 0016 number, except the six below that General displaced or that moved into General. Only six 0016 kinds change number. Ids 114 to 125 are common map roads (1-byte varint). Ids 126 and 127 stay reserved for common additions. Ids 128 to 167 are the Fun kinds and realistic wires (2-byte varint). Ids 168 to 16319 stay reserved for future built-ins.

| ADR 0016 id | name | 0.2 id |
|---:|---|---:|
| 1 | long dash | 1 |
| 2 | short dash | 2 |
| 3 | dotted | 3 |
| 4 | dash-dot | 4 |
| 5 | dash-dot-dot | 5 |
| 7 | double line | 6 (moved) |
| 45 | zigzag | 8 (moved) |
| 49 | sine | 9 (moved) |
| 10 | phantom line | 10 |
| 11 | hidden line | 11 |
| 12 | hazard tape | 12 |
| 13 | beads | 13 |
| 14 | diamonds | 14 |
| 15 | chevrons | 15 |
| 16 | arrows along line | 16 |
| 17 | ticks | 17 |
| 18 | section edge (hatching) | 18 |
| 19 | crosses | 19 |
| 20 | railroad | 20 |
| 21 | fence (x) | 21 |
| 22 | fence (o) | 22 |
| 23 | power line | 23 |
| 24 | pipeline | 24 |
| 25 | road (cased) | 25 |
| 26 | tunnel | 26 |
| 27 | wall | 27 |
| 28 | levee / embankment | 28 |
| 29 | cliff / escarpment | 29 |
| 30 | contour (intermediate) | 30 |
| 31 | contour (index) | 31 |
| 32 | cold front | 32 |
| 33 | warm front | 33 |
| 34 | occluded front | 34 |
| 35 | stationary front | 35 |
| 36 | trough | 36 |
| 37 | dry line | 37 |
| 38 | squall line | 38 |
| 39 | coax | 39 |
| 40 | twisted pair | 40 |
| 41 | shielded cable | 41 |
| 42 | bus (with slash) | 42 |
| 43 | harness bundle | 43 |
| 44 | fibre | 44 |
| 6 | ladder line | 45 (moved) |
| 46 | spring | 46 |
| 47 | coil (inductor) | 47 |
| 48 | loops | 48 |
| 9 | centre line | 49 (moved) |
| 50 | square | 50 |
| 51 | triangle | 51 |
| 52 | sawtooth | 52 |
| 53 | pulse train | 53 |
| 54 | damped sine | 54 |
| 55 | AM | 55 |
| 56 | FM | 56 |
| 57 | chirp / sweep | 57 |
| 58 | noise | 58 |
| 8 | triple line | 59 (moved) |
| - | solid | 0 (new id for the default stroke; still never written) |

## 5. Parameter model and wire encoding

**Rule:** WIDTH, PATTERN SIZE and SPACING are independent (definition table in section 0.1). WIDTH sets the stroke or carrier thickness only. Pattern size, spacing, amplitude, wavelength, dot diameter, coil diameter and unit size are pattern parameters and never change when WIDTH changes; WIDTH never changes when they do. Pattern parameters are absolute grid units (stored in half units, 1 B up to 63.5).

Each kind uses its natural parameters:

| family | natural parameters |
|---|---|
| dashes | dash length (PS), gap (PP); multi-part dashes keep their fixed ratios to the dash length, and a full dash override (mask bit 1) replaces the array |
| dots and circles | diameter (PS), spacing (PP) |
| decorated / unit lines (barbs, ticks, arrows, fronts, symbols) | unit size (PS), spacing (PP) |
| coils, springs, twisted pair, rope | coil diameter (PS), pitch (PP) |
| rails (double, triple, ladder, pipes) | rail gap (GAP), plus pitch or spacing (PP) and cross-piece size (PS) where they apply |
| waveforms | amplitude (PS), wavelength / period (PP), phase (PH), plus duty, damping, depth, modcycles, seed, steps or bits where they apply |
| weight kinds (brush, antenna element) | pattern weight (WD) |

**Encoding.** params = u pmask, then the present values in bit order. Absent = the kind's default, 0 B.

| bit | code | parameter | encoding |
|---:|---|---|---|
| 0 | PS | pattern size: dash length, diameter, unit size, coil diameter, amplitude | u half grid units |
| 1 | PP | pattern period: gap, spacing, pitch, wavelength | u half grid units |
| 2 | GAP | rail gap | u half grid units |
| 3 | PH | phase | u 1/256 cycle (or of the period) |
| 4 | DU | duty (square, pulse, PWM, Gaussian width) | b 0-255 |
| 5 | DA | damping / decay | u 1/16 e-fold per cycle |
| 6 | DP | depth (AM), index (FM) | b |
| 7 | MC | modcycles (AM, FM) | u 1/8 cycle |
| 8 | SD | seed (noise, sketch, chalk, torn, PWM, bit streams) | u |
| 9 | CY | exact cycles over the path (overrides PP) | u |
| 10 | ST | steps per cycle (staircase) | u |
| 11 | BT | bit list (NRZ, Manchester, PWM duty pattern): u n, then ceil(n/8) bytes | bytes |
| 12 | WD | pattern weight (brush, chalk grain, antenna element) | u half grid units |
| 13 | RT | chirp end/start wavelength ratio | u 1/16 |
| 14 | CM | colour mode: selects the mode that is not the kind's default (section 6.1). No value follows the bit | flag only, 0 B of value |
| 15 | DS | decoration size: size of the decoration on a dashed line that also has decorations (kinds 77, 90, 92, 96, 98, 99), so it is independent of the dash length PS | u half grid units |

A parameter a kind does not use is ignored if present. The dotted kind (3) draws circles of diameter PS at spacing PP, not round-cap zero-length dashes, so its dot diameter does not follow WIDTH. The same holds for every dot, bead or circle unit. Wave amplitude, wavelength, phase and duty are adjustable on every waveform; size and spacing (or the kind's equivalent pair) are adjustable on every kind.

**Examples.** Kind 9 sine, defaults: DF 01 09 = 3 B. Sine with amplitude 6 and wavelength 20: one row once (row id, mask with kind + params, kind 9, pmask PS+PP, two values), then one LSTYLE selecting the row per use.

## 6. Catalogue (196 kinds) and per-kind parameters

Groups are the picker groups (UI only). "Also in" lists other groups that show the same kind; the id stays the same. Defaults are grid units unless noted. **Tier** is built-in (131 kinds, hand-coded in every receiver) or recipe (65 kinds, data in the bundled library, section 6.4). **Controls** maps the kind onto the three names of section 0.1: WIDTH (what the stroke width draws), SIZE (the PATTERN SIZE parameter), SPACING (the repeat parameter), then any extra parameters.

| id | kind | group | also in | tier | recipe (base kind + units / params) | natural parameters: default | controls: WIDTH / SIZE (pattern size) / SPACING | motion unit | ADR 0016 id | default colour mode |
|---:|---|---|---|---|---|---|---|---|---|---:|---|
| 0 | solid | General | - | built-in | today's plain stroke (no LSTYLE) | none (WIDTH only) | WIDTH: the line; SIZE: none; SPACING: none | - | - | - |
| 1 | long dash | General | Maps and boundaries | built-in | DASH 14,6 | dash length 14; gap 6 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 1 | - |
| 2 | short dash | General | Drafting and engineering | built-in | DASH 7,5 | dash length 7; gap 5 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 2 | - |
| 3 | dotted | General | Maps and boundaries | built-in | DASH 1,6, round caps (trail / path, dotted leader) | dot diameter 2; spacing 6 | WIDTH: none; SIZE: PS dot diameter; SPACING: PP spacing | u/s | 3 | - |
| 4 | dash-dot | General | Maps and boundaries, Drafting and engineering | built-in | DASH 14,5,1,5 (county line) | dash length 14; gap 5 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 4 | - |
| 5 | dash-dot-dot | General | Maps and boundaries | built-in | DASH 14,5,1,5,1,5 (boundary) | dash length 14; gap 5 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 5 | - |
| 6 | double line | General | Drafting and engineering | built-in | two rails, gap 4.5 | rail gap 4.5 | WIDTH: the line; SIZE: GAP rail gap; SPACING: none | - | 7 | - |
| 7 | simple wavy | General | Decorative | built-in | low sine, amplitude 2, wavelength 20 (new in v02-12) | amplitude 2; wavelength (period) 20; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | - | - |
| 8 | zigzag | General | Waveforms | built-in | triangle wave, amplitude 4, wavelength 9 | amplitude 4; wavelength (period) 9; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | 45 | - |
| 9 | sine | General | Waveforms | built-in | sine, amplitude 4, wavelength 14 | amplitude 4; wavelength (period) 14; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | 49 | - |
| 10 | phantom line | Drafting and engineering | - | built-in | DASH 22,4,5,4,5,4 | dash length 22; gap 4 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 10 | - |
| 11 | hidden line | Drafting and engineering | - | built-in | DASH 4,3 | dash length 4; gap 3 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 11 | - |
| 12 | hazard tape | Maps and boundaries | - | built-in | two-tone stripes yellow/black (incident perimeter) | dash length 6; gap 6 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 12 | mono |
| 13 | beads | Decorative | - | recipe | filled circles on the line | bead diameter 5; spacing 9 | WIDTH: thread; SIZE: PS bead diameter; SPACING: PP spacing | u/s | 13 | - |
| 14 | diamonds | Decorative | - | built-in | filled diamonds on the line | diamond size 7; spacing 13 | WIDTH: the line; SIZE: PS diamond size; SPACING: PP spacing | u/s | 14 | - |
| 15 | chevrons | Maps and boundaries | Decorative | built-in | open chevrons along travel | chevron size 7; spacing 11 | WIDTH: the line; SIZE: PS chevron size; SPACING: PP spacing | u/s | 15 | - |
| 16 | arrows along line | Maps and boundaries | - | built-in | filled arrowheads along travel (routes, flow) | arrow size 8; spacing 20 | WIDTH: the line; SIZE: PS arrow size; SPACING: PP spacing | u/s | 16 | - |
| 17 | ticks | Drafting and engineering | - | built-in | perpendicular ticks, one side | tick size 5; spacing 6 | WIDTH: the line; SIZE: PS tick size; SPACING: PP spacing | u/s | 17 | - |
| 18 | section edge (hatching) | Drafting and engineering | - | built-in | line plus slanted ticks on one side (outside) | tick size 7; spacing 5 | WIDTH: the line; SIZE: PS tick size; SPACING: PP spacing | u/s | 18 | - |
| 19 | crosses | Drafting and engineering | - | built-in | plus marks on the line (survey, section) | cross size 6; spacing 13 | WIDTH: the line; SIZE: PS cross size; SPACING: PP spacing | u/s | 19 | - |
| 20 | railroad | Maps and boundaries | - | built-in | line plus cross-ties | tie length 9; spacing 7 | WIDTH: the line; SIZE: PS tie length; SPACING: PP spacing | u/s | 20 | - |
| 21 | fence (x) | Maps and boundaries | - | built-in | line plus x marks | x size 5; spacing 10 | WIDTH: the line; SIZE: PS x size; SPACING: PP spacing | u/s | 21 | mono |
| 22 | fence (o) | Maps and boundaries | - | built-in | line plus open circles | circle diameter 5; spacing 10 | WIDTH: the line; SIZE: PS circle diameter; SPACING: PP spacing | u/s | 22 | mono |
| 23 | power line | Maps and boundaries | - | built-in | line plus pole ticks and dots | pole tick size 9; spacing 24 | WIDTH: the line; SIZE: PS pole tick size; SPACING: PP spacing | u/s | 23 | - |
| 24 | pipeline | Maps and boundaries | - | built-in | double line (gap 5) plus joints | rail gap 5; cross-piece size 9; pitch / spacing 26 | WIDTH: the line; SIZE: PS cross-piece size; SPACING: PP pitch / spacing; also GAP rail gap | u/s | 24 | - |
| 25 | road (cased) | Maps and boundaries | - | built-in | double line (gap 8) plus centre dash | rail gap 8; pitch / spacing 14 | WIDTH: the line; SIZE: GAP rail gap; SPACING: PP pitch / spacing | u/s | 25 | mono |
| 26 | tunnel | Maps and boundaries | - | built-in | double line with dashed rails | rail gap 6; pitch / spacing 10 | WIDTH: the line; SIZE: GAP rail gap; SPACING: PP pitch / spacing | u/s | 26 | - |
| 27 | wall | Maps and boundaries | - | built-in | double line plus slanted hatch between | rail gap 5; pitch / spacing 5 | WIDTH: the line; SIZE: GAP rail gap; SPACING: PP pitch / spacing | u/s | 27 | mono |
| 28 | levee / embankment | Maps and boundaries | - | built-in | line, ticks outside, parallel thin line | tick size 5; spacing 5 | WIDTH: the line; SIZE: PS tick size; SPACING: PP spacing | u/s | 28 | - |
| 29 | cliff / escarpment | Maps and boundaries | - | built-in | alternating long and short hachures | hachure length 9; spacing 12 | WIDTH: the line; SIZE: PS hachure length; SPACING: PP spacing | u/s | 29 | - |
| 30 | contour (intermediate) | Maps and boundaries | - | built-in | thin solid, maroon | none (WIDTH only) | WIDTH: the line; SIZE: none; SPACING: none | - | 30 | mono |
| 31 | contour (index) | Maps and boundaries | - | built-in | thick solid, maroon | none (WIDTH only) | WIDTH: the line; SIZE: none; SPACING: none | - | 31 | mono |
| 32 | cold front | Weather | - | built-in | blue line plus filled triangles on the side of motion | triangle size 9; spacing 17 | WIDTH: the line; SIZE: PS triangle size; SPACING: PP spacing | u/s | 32 | mono |
| 33 | warm front | Weather | - | built-in | red line plus filled semicircles | semicircle size 9; spacing 17 | WIDTH: the line; SIZE: PS semicircle size; SPACING: PP spacing | u/s | 33 | mono |
| 34 | occluded front | Weather | - | built-in | purple line plus alternating triangle and semicircle | unit size 9; spacing 15 | WIDTH: the line; SIZE: PS unit size; SPACING: PP spacing | u/s | 34 | mono |
| 35 | stationary front | Weather | - | built-in | triangles one side, semicircles the other; red/blue line | unit size 9; spacing 16 | WIDTH: the line; SIZE: PS unit size; SPACING: PP spacing | u/s | 35 | mono |
| 36 | trough | Weather | - | built-in | maroon long dash 13,6 | dash length 13; gap 6 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 36 | mono |
| 37 | dry line | Weather | - | built-in | scallops (small semicircles) | scallop size 7; spacing 11 | WIDTH: the line; SIZE: PS scallop size; SPACING: PP spacing | u/s | 37 | mono |
| 38 | squall line | Weather | - | built-in | red DASH 14,5,2,5,2,5 | dash length 14; gap 5 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 38 | mono |
| 39 | coax | Electrical and RF | - | built-in | two rails (gap 5.5) plus centre conductor | rail gap 5.5 | WIDTH: the line; SIZE: GAP rail gap; SPACING: none | - | 39 | - |
| 40 | twisted pair | Electrical and RF | - | built-in | two sines 180 degrees apart, two-tone | coil diameter 5.2; pitch 12 | WIDTH: the line; SIZE: PS coil diameter; SPACING: PP pitch | cyc/s | 40 | - |
| 41 | shielded cable | Electrical and RF | - | built-in | centre line enclosed by dashed rails (gap 8) | rail gap 8; pitch / spacing 8 | WIDTH: the line; SIZE: GAP rail gap; SPACING: PP pitch / spacing | u/s | 41 | - |
| 42 | bus (with slash) | Electrical and RF | - | built-in | thick line plus slash ticks | slash size 9; spacing 28 | WIDTH: the line; SIZE: PS slash size; SPACING: PP spacing | u/s | 42 | - |
| 43 | harness bundle | Electrical and RF | - | built-in | three rails plus band ticks | rail gap 6; cross-piece size 12; pitch / spacing 30 | WIDTH: the line; SIZE: PS cross-piece size; SPACING: PP pitch / spacing; also GAP rail gap | u/s | 43 | - |
| 44 | fibre | Electrical and RF | - | built-in | thin outer rails plus inner dashed light line | rail gap 4; pitch / spacing 7 | WIDTH: the line; SIZE: GAP rail gap; SPACING: PP pitch / spacing | u/s | 44 | - |
| 45 | ladder line | Electrical and RF | - | built-in | two rails (gap 7) plus rungs (pitch 8) | rail gap 7; cross-piece size 7; pitch / spacing 8 | WIDTH: the line; SIZE: PS cross-piece size; SPACING: PP pitch / spacing; also GAP rail gap | u/s | 6 | - |
| 46 | spring | Electrical and RF | - | built-in | clipped (trapezoid) zigzag | coil diameter 10; pitch 10 | WIDTH: the line; SIZE: PS coil diameter; SPACING: PP pitch | cyc/s | 46 | - |
| 47 | coil (inductor) | Electrical and RF | - | built-in | semicircular humps on one side | coil diameter 10; pitch 10 | WIDTH: the line; SIZE: PS coil diameter; SPACING: PP pitch | cyc/s | 47 | - |
| 48 | loops | Electrical and RF | - | built-in | prolate cycloid loops (coiled cord) | coil diameter 7; pitch 12 | WIDTH: the line; SIZE: PS coil diameter; SPACING: PP pitch | cyc/s | 48 | - |
| 49 | centre line | Drafting and engineering | - | built-in | DASH 22,4,5,4 | dash length 22; gap 4 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | 9 | - |
| 50 | square | Waveforms | - | built-in | square wave | amplitude 4; wavelength (period) 16; phase 0 (1/256 cycle); duty 128 (0-255) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DU duty | cyc/s | 50 | - |
| 51 | triangle | Waveforms | - | built-in | triangle wave | amplitude 4; wavelength (period) 14; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | 51 | - |
| 52 | sawtooth | Waveforms | - | built-in | rising ramp, vertical fall | amplitude 4; wavelength (period) 14; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | 52 | - |
| 53 | pulse train | Waveforms | - | built-in | unipolar pulse, duty adjustable (also the PWM-at-fixed-duty form) | amplitude 7; wavelength (period) 16; phase 0 (1/256 cycle); duty 64 (0-255) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DU duty | cyc/s | 53 | - |
| 54 | damped sine | Waveforms | - | built-in | decaying sine | amplitude 6; wavelength (period) 12; phase 0 (1/256 cycle); damping 22 (1/16 e-fold per cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DA damping | cyc/s | 54 | - |
| 55 | AM | Waveforms | - | built-in | carrier plus cosine envelope | amplitude 5; wavelength (period) 6; phase 0 (1/256 cycle); depth 191 (0-255); modcycles 20 (1/8 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DP depth, MC modcycles | cyc/s | 55 | - |
| 56 | FM | Waveforms | - | built-in | phase-modulated carrier | amplitude 4; wavelength (period) 9; phase 0 (1/256 cycle); modulation index 64 (1/16 rad); modcycles 12 (1/8 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DP modulation index, MC modcycles | cyc/s | 56 | - |
| 57 | chirp / sweep | Waveforms | - | built-in | wavelength grows linearly from PP at the start of the path to PP x RT at the end (RT = end/start wavelength ratio) | amplitude 4; wavelength (period) 12; phase 0 (1/256 cycle); end/start wavelength ratio 64 (1/16) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, RT end/start wavelength ratio | cyc/s | 57 | - |
| 58 | noise | Waveforms | - | built-in | seeded value noise | amplitude 4; wavelength (period) 10; phase 0 (1/256 cycle); seed 7 (u) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, SD seed | cyc/s | 58 | - |
| 59 | triple line | Drafting and engineering | - | built-in | three rails, gap 7 | rail gap 7 | WIDTH: the line; SIZE: GAP rail gap; SPACING: none | - | 8 | - |
| 60 | break line (short break) | Drafting and engineering | - | built-in | solid with one freehand zigzag across it at the middle; PS = zigzag height, PP = zigzag width | zigzag height 12; spacing 8 | WIDTH: the line; SIZE: PS zigzag height; SPACING: PP spacing | - | - | - |
| 61 | cutting plane | Drafting and engineering | - | built-in | thick DASH 18,3,3,3,3,3 with direction arrows at both ends (end markers 1) | dash length 18; gap 3 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | - | - |
| 62 | dimension line | Drafting and engineering | - | built-in | thin solid with filled arrows (marker 1) at both ends; size = arrow size | arrow size 7; spacing 7 | WIDTH: the line; SIZE: PS arrow size; SPACING: PP spacing | - | - | - |
| 63 | extension line | Drafting and engineering | - | built-in | thin solid with a gap at the object end (PS = gap) | gap at object 2 | WIDTH: the line; SIZE: PS gap at object; SPACING: none | - | - | - |
| 64 | leader line | Drafting and engineering | - | built-in | thin solid with a filled arrow at the end; dotted leader = kind 3 | arrow size 7; spacing 7 | WIDTH: the line; SIZE: PS arrow size; SPACING: PP spacing | - | - | - |
| 65 | construction line | Drafting and engineering | - | built-in | thin light DASH 20,3,2,3 | dash length 20; gap 3 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | - | - |
| 66 | piping: hot water supply | Drafting and engineering | - | built-in | pipeline (kind 24 recipe) with text tag HWS in gaps | rail gap 5; pitch / spacing 44; tag size 8 | WIDTH: the line; SIZE: PS tag size; SPACING: PP pitch / spacing; also GAP rail gap | u/s | - | - |
| 67 | piping: cold water supply | Drafting and engineering | - | built-in | pipeline with text tag CWS | rail gap 5; pitch / spacing 44; tag size 8 | WIDTH: the line; SIZE: PS tag size; SPACING: PP pitch / spacing; also GAP rail gap | u/s | - | - |
| 68 | piping: gas | Drafting and engineering | - | built-in | pipeline with text tag G | rail gap 5; pitch / spacing 44; tag size 8 | WIDTH: the line; SIZE: PS tag size; SPACING: PP pitch / spacing; also GAP rail gap | u/s | - | - |
| 69 | piping: steam | Drafting and engineering | - | built-in | pipeline with text tag ST | rail gap 5; pitch / spacing 44; tag size 8 | WIDTH: the line; SIZE: PS tag size; SPACING: PP pitch / spacing; also GAP rail gap | u/s | - | - |
| 70 | piping: drain | Drafting and engineering | - | built-in | pipeline with text tag D | rail gap 5; pitch / spacing 44; tag size 8 | WIDTH: the line; SIZE: PS tag size; SPACING: PP pitch / spacing; also GAP rail gap | u/s | - | mono |
| 71 | HVAC duct | Drafting and engineering | - | built-in | wide double line (gap 12) plus centre dash 10,4,1,4 | rail gap 12 | WIDTH: the line; SIZE: GAP rail gap; SPACING: none | u/s | - | - |
| 72 | twin-lead | Electrical and RF | - | built-in | two parallel conductors joined by a thin web, no rungs (new) | rail gap 6 | WIDTH: the line; SIZE: GAP rail gap; SPACING: none | - | - | - |
| 73 | waveguide | Electrical and RF | - | built-in | double line (gap 8) with slanted hatching between | rail gap 8; pitch / spacing 12 | WIDTH: the line; SIZE: GAP rail gap; SPACING: PP pitch / spacing | u/s | - | - |
| 74 | ground / earth | Electrical and RF | - | built-in | line plus earth symbols (three decreasing bars) on one side | symbol size 7; spacing 22 | WIDTH: the line; SIZE: PS symbol size; SPACING: PP spacing | u/s | - | - |
| 75 | high-voltage line | Electrical and RF | - | built-in | line plus lightning bolts centred on it | bolt size 8; spacing 26 | WIDTH: the line; SIZE: PS bolt size; SPACING: PP spacing | u/s | - | mono |
| 76 | antenna element | Electrical and RF | - | built-in | heavy line; pattern weight sets the element thickness | pattern weight 3 | WIDTH: the line; SIZE: none; SPACING: none; also WD pattern weight | - | - | - |
| 77 | data link / wireless | Electrical and RF | - | built-in | dashed line with lightning bolts in the gaps | dash length 6; gap 5; bolt size 8 | WIDTH: the line; SIZE: DS bolt size; SPACING: PP gap; also PS dash length | u/s | - | mono |
| 78 | conduit | Electrical and RF | Drafting and engineering | built-in | dashed line 16,7 with dots in the gaps | dash length 16; gap 7 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | - | mono |
| 79 | reverse sawtooth | Waveforms | - | built-in | falling ramp, vertical rise | amplitude 4; wavelength (period) 14; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | - | - |
| 80 | half-wave rectified | Waveforms | - | built-in | sine with negative half-cycles removed | amplitude 6; wavelength (period) 14; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | - | - |
| 81 | full-wave rectified | Waveforms | - | built-in | absolute sine | amplitude 6; wavelength (period) 14; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | - | - |
| 82 | staircase | Waveforms | - | built-in | steps; ST = steps per cycle | amplitude 4; wavelength (period) 24; phase 0 (1/256 cycle); steps per cycle 4 (u) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, ST steps per cycle | cyc/s | - | - |
| 83 | exponential decay | Waveforms | - | built-in | RC discharge; DA sets the time constant | amplitude 5; wavelength (period) 22; phase 0 (1/256 cycle); decay 64 (1/16 e-fold per cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DA decay | cyc/s | - | - |
| 84 | exponential charge | Waveforms | - | built-in | RC charge; DA sets the time constant | amplitude 5; wavelength (period) 22; phase 0 (1/256 cycle); rise 64 (1/16 e-fold per cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DA rise | cyc/s | - | - |
| 85 | PWM | Waveforms | - | built-in | pulse train whose duty follows a seeded or listed pattern per cycle | amplitude 6; wavelength (period) 16; phase 0 (1/256 cycle); duty 128 (0-255); pattern seed 1 (u) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DU duty, SD pattern seed | cyc/s | - | - |
| 86 | Gaussian pulse | Waveforms | - | built-in | bell pulse; DU sets the width as a fraction of the period | amplitude 7; wavelength (period) 26; phase 0 (1/256 cycle); duty 31 (0-255) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, DU duty | cyc/s | - | - |
| 87 | heartbeat / ECG | Waveforms | - | built-in | P-QRS-T template repeated | amplitude 7; wavelength (period) 40; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | - | - |
| 88 | bit stream NRZ | Waveforms | - | built-in | level per bit from the seed or a bit list | amplitude 4; wavelength (period) 12; phase 0 (1/256 cycle); seed 1 (u); bits seed (bit list) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, SD seed | cyc/s | - | - |
| 89 | bit stream Manchester | Waveforms | - | built-in | mid-bit transition per bit (IEEE 802.3 convention) | amplitude 4; wavelength (period) 12; phase 0 (1/256 cycle); seed 1 (u); bits seed (bit list) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, SD seed | cyc/s | - | - |
| 90 | international boundary | Maps and boundaries | - | built-in | dash 16,10 with a cross in each gap | dash length 16; gap 10; cross size 6 | WIDTH: the line; SIZE: DS cross size; SPACING: PP gap; also PS dash length | u/s | - | - |
| 91 | state / province boundary | Maps and boundaries | - | built-in | DASH 18,4,4,4 | dash length 18; gap 4 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | - | - |
| 92 | property line | Maps and boundaries | - | built-in | dash 16,8 with an open circle in each gap | dash length 16; gap 8; circle diameter 4 | WIDTH: the line; SIZE: DS circle diameter; SPACING: PP gap; also PS dash length | u/s | - | - |
| 93 | river / stream | Maps and boundaries | - | built-in | gentle blue sine | amplitude 1.6; wavelength (period) 26; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | - | mono |
| 94 | shoreline | Maps and boundaries | - | built-in | blue line with short ticks on the water side | tick size 3; spacing 5 | WIDTH: the line; SIZE: PS tick size; SPACING: PP spacing | u/s | - | mono |
| 95 | depth contour | Maps and boundaries | - | built-in | thin blue DASH 8,4 | dash length 8; gap 4 | WIDTH: the line; SIZE: PS dash length; SPACING: PP gap | u/s | - | mono |
| 96 | shipping lane | Maps and boundaries | - | built-in | dashed magenta line with arrowheads | dash length 10; gap 6; arrow size 7 | WIDTH: the line; SIZE: DS arrow size; SPACING: PP gap; also PS dash length | u/s | - | - |
| 97 | airway | Maps and boundaries | - | built-in | line with chevrons | chevron size 6; spacing 30 | WIDTH: the line; SIZE: PS chevron size; SPACING: PP spacing | u/s | - | - |
| 98 | restricted airspace | Maps and boundaries | - | built-in | dashed red line with inward hatching | dash length 8; gap 4; hatch size 6 | WIDTH: the line; SIZE: DS hatch size; SPACING: PP gap; also PS dash length | u/s | - | - |
| 99 | flight path | Maps and boundaries | - | built-in | dashed line with arrowheads | dash length 12; gap 5; arrow size 8 | WIDTH: the line; SIZE: DS arrow size; SPACING: PP gap; also PS dash length | u/s | - | - |
| 100 | evacuation route | Maps and boundaries | - | built-in | green line with chevrons | chevron size 8; spacing 14 | WIDTH: the line; SIZE: PS chevron size; SPACING: PP spacing | u/s | - | - |
| 101 | chain | Decorative | - | recipe | linked ovals | link size 9; spacing 8 | WIDTH: none; SIZE: PS link size; SPACING: PP spacing | u/s | - | colour |
| 102 | stitches | Decorative | - | built-in | short slanted stitches, no base line | stitch length 6; spacing 8 | WIDTH: the line; SIZE: PS stitch length; SPACING: PP spacing | u/s | - | - |
| 103 | double wave | Decorative | - | built-in | two parallel sines | amplitude 1.5; wavelength (period) 14; phase 0 (1/256 cycle) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase | cyc/s | - | - |
| 104 | hearts | Decorative | - | recipe | heart units on the line | heart size 8; spacing 14 | WIDTH: none; SIZE: PS heart size; SPACING: PP spacing | u/s | - | colour |
| 105 | stars | Decorative | - | recipe | open star units on the line | star size 8; spacing 14 | WIDTH: none; SIZE: PS star size; SPACING: PP spacing | u/s | - | colour |
| 106 | scalloped | Decorative | - | built-in | open semicircles on one side | scallop size 8; spacing 8 | WIDTH: the line; SIZE: PS scallop size; SPACING: PP spacing | u/s | - | colour |
| 107 | cloud outline | Decorative | - | built-in | cloud bumps on one side | bump size 10; spacing 10 | WIDTH: the line; SIZE: PS bump size; SPACING: PP spacing | u/s | - | colour |
| 108 | barbed wire | Hand-drawn | Maps and boundaries | built-in | line with slanted barbs alternating sides | barb size 5; spacing 10 | WIDTH: the line; SIZE: PS barb size; SPACING: PP spacing | u/s | - | colour |
| 109 | rope (twisted) | Hand-drawn | - | recipe | two strands, sines 180 degrees apart | coil diameter 4.4; pitch 8 | WIDTH: rope body; SIZE: PS coil diameter; SPACING: PP pitch | cyc/s | - | colour |
| 110 | sketchy pencil | Hand-drawn | - | built-in | smooth seeded wobble | amplitude 1; wavelength (period) 7; phase 0 (1/256 cycle); seed 11 (u) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, SD seed | cyc/s | - | colour |
| 111 | brush | Hand-drawn | - | built-in | three overlapping strokes of different weight | brush width 3.6 | WIDTH: the line; SIZE: none; SPACING: none; also WD brush width | - | - | colour |
| 112 | chalk | Hand-drawn | - | built-in | grainy seeded line; WD = grain weight | amplitude 0.9; wavelength (period) 3; phase 0 (1/256 cycle); seed 5 (u); grain weight 2.2 | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, SD seed, WD grain weight | cyc/s | - | colour |
| 113 | torn edge | Hand-drawn | - | built-in | seeded jagged edge | amplitude 2.2; wavelength (period) 5; phase 0 (1/256 cycle); seed 3 (u) | WIDTH: the line; SIZE: PS amplitude; SPACING: PP wavelength (period); also PH phase, SD seed | cyc/s | - | colour |


**Roads (Maps and boundaries, ids 114 to 125, 1-byte varint).** Road width is the casing width (GAP) and is separate from the stripe dash parameters. Existing kinds 25 road (cased) and 26 tunnel (dashed casing) are not duplicated.

| id | kind | group | also in | tier | recipe (base kind + units / params) | natural parameters: default | controls: WIDTH / SIZE (pattern size) / SPACING | motion unit | ADR 0016 id | default colour mode |
|---:|---|---|---|---|---|---|---|---|---|---:|---|
| 114 | interstate / freeway | Maps and boundaries | - | built-in | double casing (road width 18) with a median pair and dashed lane lines in each direction | road width (casing) 18; lane dash length / gap 8 | WIDTH: none (SIZE sets the thickness); SIZE: GAP road width (casing); SPACING: PP lane dash length / gap | u/s | - | mono |
| 115 | highway | Maps and boundaries | - | built-in | heavy cased band (road width 6) with a dashed centre stripe | road width (casing) 6; stripe dash length 8; stripe gap 6 | WIDTH: none (SIZE sets the thickness); SIZE: PS stripe dash length; SPACING: PP stripe gap; also GAP road width (casing) | u/s | - | mono |
| 116 | two-lane road (dashed centre) | Maps and boundaries | - | built-in | casing (road width 11) with a dashed centre line | road width (casing) 11; centre dash length 8; centre gap 6 | WIDTH: none (SIZE sets the thickness); SIZE: PS centre dash length; SPACING: PP centre gap; also GAP road width (casing) | u/s | - | mono |
| 117 | road with double-yellow centre | Maps and boundaries | - | built-in | casing (road width 12) with two parallel yellow centre lines | road width (casing) 12 | WIDTH: none (SIZE sets the thickness); SIZE: GAP road width (casing); SPACING: none | u/s | - | mono |
| 118 | dirt / gravel road | Maps and boundaries | - | built-in | tan band (road width 7) with seeded gravel speckles | road width (casing) 7; speckle spacing 5; seed 9 (u) | WIDTH: none (SIZE sets the thickness); SIZE: GAP road width (casing); SPACING: PP speckle spacing; also SD seed | u/s | - | mono |
| 119 | unpaved track (dashed casing) | Maps and boundaries | - | built-in | two dashed rails (road width 8) | road width (casing) 8; dash length 6; gap 4 | WIDTH: none (SIZE sets the thickness); SIZE: PS dash length; SPACING: PP gap; also GAP road width (casing) | u/s | - | mono |
| 120 | one-way road | Maps and boundaries | - | built-in | casing (road width 11) with arrows along travel | road width (casing) 11; arrow size 7; arrow spacing 30 | WIDTH: none (SIZE sets the thickness); SIZE: PS arrow size; SPACING: PP arrow spacing; also GAP road width (casing) | u/s | - | mono |
| 121 | road under construction | Maps and boundaries | - | built-in | casing (road width 11) with an orange dashed centre | road width (casing) 11; dash length 5; gap 5 | WIDTH: none (SIZE sets the thickness); SIZE: PS dash length; SPACING: PP gap; also GAP road width (casing) | u/s | - | mono |
| 122 | bridge | Maps and boundaries | - | built-in | casing (road width 10) with splayed end ticks at both abutments | road width (casing) 10; end tick size 5 | WIDTH: none (SIZE sets the thickness); SIZE: PS end tick size; SPACING: none; also GAP road width (casing) | - | - | mono |
| 123 | ramp | Maps and boundaries | - | built-in | narrow casing (road width 7) with chevrons | road width (casing) 7; chevron size 5; chevron spacing 24 | WIDTH: none (SIZE sets the thickness); SIZE: PS chevron size; SPACING: PP chevron spacing; also GAP road width (casing) | u/s | - | mono |
| 124 | bike lane | Maps and boundaries | - | built-in | green band (lane width 5) with bicycle marks | road width (casing) 5; bicycle size 8; spacing 34 | WIDTH: none (SIZE sets the thickness); SIZE: PS bicycle size; SPACING: PP spacing; also GAP road width (casing) | u/s | - | mono |
| 125 | sidewalk / footpath | Maps and boundaries | - | built-in | two thin dotted edges (path width 4.4) | road width (casing) 4.4; dot length 3; gap 3 | WIDTH: none (SIZE sets the thickness); SIZE: PS dot length; SPACING: PP gap; also GAP road width (casing) | u/s | - | mono |

**Fun, realistic wires and the recipe-art kinds (ids 128 to 197, 2-byte varint).** Plain rope (twisted) is existing kind 109; beads 13, train tracks (railroad) 20, chain 101, stitches 102, hearts 104 and stars 105 are existing kinds and are also shown in Fun.

| id | kind | group | also in | tier | recipe (base kind + units / params) | natural parameters: default | controls: WIDTH / SIZE (pattern size) / SPACING | motion unit | ADR 0016 id | default colour mode |
|---:|---|---|---|---|---|---|---|---|---|---:|---|
| 128 | Christmas lights | Fun | - | recipe | sagging wire with bulbs hanging in each sag; bulb colours cycle through the tones (default red, yellow, green, blue, orange) | bulb size 6; bulb spacing 16 | WIDTH: wire; SIZE: PS bulb size; SPACING: PP bulb spacing | u/s | - | colour, cycles |
| 129 | bamboo | Fun | - | recipe | two-edged culm band with node rings and leaf sprigs | culm width 7; node spacing 26 | WIDTH: culm edge; SIZE: PS culm width; SPACING: PP node spacing | u/s | - | colour |
| 130 | bricks (brick-course band) | Fun | - | recipe | band of two brick courses with staggered mortar joints | course band height 10; brick length 14 | WIDTH: mortar joint; SIZE: PS course band height; SPACING: PP brick length | u/s | - | colour |
| 131 | rope with knots | Fun | - | recipe | twisted rope (kind 109) with overhand knots | knot size 10; knot spacing 34 | WIDTH: rope body; SIZE: PS knot size; SPACING: PP knot spacing | u/s | - | colour |
| 132 | garland / tinsel | Fun | - | recipe | string with short shiny strands alternating sides | strand length 5; strand spacing 2.2 | WIDTH: string; SIZE: PS strand length; SPACING: PP strand spacing | u/s | - | colour |
| 133 | candy cane stripe | Fun | - | recipe | white band with diagonal red stripes | band width 8; stripe spacing 7 | WIDTH: none; SIZE: PS band width; SPACING: PP stripe spacing | u/s | - | colour |
| 134 | holly | Fun | - | recipe | stem with pairs of holly leaves and berry clusters | leaf size 9; spacing 24 | WIDTH: stem; SIZE: PS leaf size; SPACING: PP spacing | u/s | - | colour |
| 135 | snowflakes | Fun | - | recipe | snowflake units, alternating sizes, no base line | snowflake size 11; spacing 18 | WIDTH: none; SIZE: PS snowflake size; SPACING: PP spacing | u/s | - | colour |
| 136 | icicles | Fun | - | recipe | edge line with icicles of varying length hanging below | icicle length 10; spacing 9 | WIDTH: edge line; SIZE: PS icicle length; SPACING: PP spacing | u/s | - | colour |
| 137 | gingerbread trim | Fun | - | recipe | brown band with white icing dots | band width 6; dot spacing 7 | WIDTH: none; SIZE: PS band width; SPACING: PP dot spacing | u/s | - | colour |
| 138 | ornaments on a string | Fun | - | recipe | sagging string with hanging baubles; colours cycle through the tones | bauble diameter 8; spacing 22 | WIDTH: string; SIZE: PS bauble diameter; SPACING: PP spacing | u/s | - | colour, cycles |
| 139 | bunting / pennant flags | Fun | - | recipe | string with triangle pennants hanging below; colours cycle through the tones | pennant size 13; spacing 16 | WIDTH: string; SIZE: PS pennant size; SPACING: PP spacing | u/s | - | colour, cycles |
| 140 | balloons on a string | Fun | - | recipe | wavy string with balloons on short strings above; colours cycle | balloon size 10; spacing 30 | WIDTH: string; SIZE: PS balloon size; SPACING: PP spacing | u/s | - | colour, cycles |
| 141 | paper chain | Fun | - | recipe | alternating flat and edge-on paper loops; colours cycle | loop size 7; spacing 11 | WIDTH: none; SIZE: PS loop size; SPACING: PP spacing | u/s | - | colour, cycles |
| 142 | popcorn string | Fun | - | recipe | thread with popcorn clusters | popcorn size 6; spacing 8 | WIDTH: thread; SIZE: PS popcorn size; SPACING: PP spacing | u/s | - | colour |
| 143 | pearls | Fun | - | recipe | touching pearl beads with highlights | pearl diameter 6.8; spacing 7.5 | WIDTH: thread; SIZE: PS pearl diameter; SPACING: PP spacing | u/s | - | colour |
| 144 | quilt seam (stitched) | Fun | - | recipe | seam line with two rows of slanted stitches | stitch length 6; stitch spacing 7 | WIDTH: seam line; SIZE: PS stitch length; SPACING: PP stitch spacing | u/s | - | colour |
| 145 | picket fence | Fun | - | recipe | pointed pickets with two rails | picket height 13; picket spacing 8 | WIDTH: rails; SIZE: PS picket height; SPACING: PP picket spacing | u/s | - | colour |
| 146 | vine with leaves | Fun | - | recipe | wavy stem with alternating leaves and curls | leaf size 8; leaf spacing 12 | WIDTH: stem; SIZE: PS leaf size; SPACING: PP leaf spacing | u/s | - | colour |
| 147 | flowers | Fun | - | recipe | stem with five-petal flowers and leaves; petal colours cycle | flower size 9; spacing 18 | WIDTH: stem; SIZE: PS flower size; SPACING: PP spacing | u/s | - | colour, cycles |
| 148 | footprints | Fun | - | recipe | alternating left and right footprints | foot size 8; step spacing 11 | WIDTH: none; SIZE: PS foot size; SPACING: PP step spacing | u/s | - | colour |
| 149 | paw prints | Fun | - | recipe | alternating paw prints | paw size 8; spacing 14 | WIDTH: none; SIZE: PS paw size; SPACING: PP spacing | u/s | - | colour |
| 150 | tire tracks | Fun | - | recipe | two tracks of slanted tread marks | tread size 3.6; tread spacing 4.5; track width 10 | WIDTH: none; SIZE: PS tread size; SPACING: PP tread spacing; also GAP track width | u/s | - | colour |
| 151 | lightning bolt | Fun | - | built-in | angular bolt path following the line | bolt amplitude 5; bolt period 18 | WIDTH: the line; SIZE: PS bolt amplitude; SPACING: PP bolt period | u/s | - | colour |
| 152 | music notes | Fun | - | recipe | notes in beamed pairs; colours cycle | note size 10; note spacing 17 | WIDTH: none; SIZE: PS note size; SPACING: PP note spacing | u/s | - | colour, cycles |
| 153 | confetti | Fun | - | recipe | scattered dots, strips and squares; colours cycle | piece size 3; spacing 7 | WIDTH: none; SIZE: PS piece size; SPACING: PP spacing | u/s | - | colour, cycles |
| 154 | ribbon with bows | Fun | - | recipe | ribbon band with bows at intervals | bow size 14; bow spacing 40; ribbon width 5 | WIDTH: ribbon edge; SIZE: PS bow size; SPACING: PP bow spacing; also GAP ribbon width | u/s | - | colour |
| 155 | zipper | Fun | - | recipe | two tapes with interlocking teeth and a slider | zipper width 8; tooth spacing 4 | WIDTH: tape edge; SIZE: PS zipper width; SPACING: PP tooth spacing | u/s | - | colour |
| 156 | cobblestone | Fun | - | recipe | band of rounded stones in two rows | stone size 7; stone spacing 8; band width 12 | WIDTH: mortar; SIZE: PS stone size; SPACING: PP stone spacing; also GAP band width | u/s | - | colour |
| 157 | wood grain plank | Fun | - | recipe | plank band with grain lines and knots | plank width 14; knot spacing 60 | WIDTH: plank edge; SIZE: PS plank width; SPACING: PP knot spacing | u/s | - | colour |
| 158 | fish / waves border | Fun | - | recipe | two wave lines with fish alternating colours | fish size 10; fish spacing 32 | WIDTH: wave lines; SIZE: PS fish size; SPACING: PP fish spacing | u/s | - | colour, cycles |
| 159 | cartoon road (lane stripe) | Fun | Maps and boundaries | built-in | dark road band with edge lines and a dashed yellow centre stripe | road width (casing) 20; stripe dash length 12; stripe gap 9 | WIDTH: none; SIZE: PS stripe dash length; SPACING: PP stripe gap; also GAP road width (casing) | u/s | - | colour |
| 160 | copper wire (solid) | Electrical and RF | Fun | built-in | solid copper conductor with highlight | wire thickness 6 | WIDTH: none (SIZE sets the thickness); SIZE: PS wire thickness; SPACING: none | u/s | - | colour |
| 161 | copper wire (stranded / twisted) | Electrical and RF | Fun | built-in | three twisted copper strands | strand bundle diameter 5.2; twist pitch 11 | WIDTH: none (SIZE sets the thickness); SIZE: PS strand bundle diameter; SPACING: PP twist pitch | u/s | - | colour |
| 162 | steel wire | Electrical and RF | Fun | built-in | single steel wire with highlight | wire thickness 3.6 | WIDTH: none (SIZE sets the thickness); SIZE: PS wire thickness; SPACING: none | u/s | - | colour |
| 163 | steel cable | Electrical and RF | Fun | built-in | laid steel cable with diagonal strand bands | cable thickness 9; lay spacing 4 | WIDTH: none (SIZE sets the thickness); SIZE: PS cable thickness; SPACING: PP lay spacing | u/s | - | colour |
| 164 | braided shield | Electrical and RF | Fun | built-in | braided metal sleeve with crossing strand bands | braid thickness 10; braid spacing 5 | WIDTH: none (SIZE sets the thickness); SIZE: PS braid thickness; SPACING: PP braid spacing | u/s | - | colour |
| 165 | enamelled magnet wire | Electrical and RF | Fun | built-in | copper wire with enamel coating and highlight | wire thickness 5.6 | WIDTH: none (SIZE sets the thickness); SIZE: PS wire thickness; SPACING: none | u/s | - | colour |
| 166 | aluminum wire | Electrical and RF | Fun | built-in | solid aluminium conductor with highlight | wire thickness 6 | WIDTH: none (SIZE sets the thickness); SIZE: PS wire thickness; SPACING: none | u/s | - | colour |
| 167 | barbed steel | Electrical and RF | Fun | built-in | two twisted steel strands with four-point barbs (distinct from barbed wire 108: twisted strands, steel look) | barb size 13; barb spacing 22 | WIDTH: none (SIZE sets the thickness); SIZE: PS barb size; SPACING: PP barb spacing | u/s | - | colour |
| 168 | split-rail fence | Fun | Maps and boundaries | recipe | round posts with two split rails, the upper rail passing behind the posts | fence height 14; post spacing 24 | WIDTH: rails; SIZE: PS fence height; SPACING: PP post spacing | u/s | - | colour |
| 169 | post-and-rail fence | Fun | Maps and boundaries | recipe | square capped posts with three painted rails | fence height 14; post spacing 30 | WIDTH: rails; SIZE: PS fence height; SPACING: PP post spacing | u/s | - | colour |
| 170 | chain-link fence | Fun | Maps and boundaries | recipe | diamond wire mesh between steel posts with a top rail | fence height 14; post spacing 36 | WIDTH: wire; SIZE: PS fence height; SPACING: PP post spacing | u/s | - | colour |
| 171 | wrought iron fence | Fun | Maps and boundaries | recipe | vertical bars with spear tips, two rails, scroll rings and ball-topped posts | fence height 16; bar spacing 5 | WIDTH: bars; SIZE: PS fence height; SPACING: PP bar spacing | u/s | - | colour |
| 172 | dry stone wall | Fun | Maps and boundaries | recipe | irregular stones in staggered courses | wall height 14; stone length 9 | WIDTH: mortar joint; SIZE: PS wall height; SPACING: PP stone length | u/s | - | colour |
| 173 | hedge | Fun | Maps and boundaries | recipe | clipped leafy hedge band with a scalloped top | hedge height 10; leaf spacing 3 | WIDTH: none; SIZE: PS hedge height; SPACING: PP leaf spacing | u/s | - | colour |
| 174 | electric fence | Fun | Maps and boundaries | recipe | thin posts with insulators, three wires, warning signs and sparks | fence height 14; post spacing 30 | WIDTH: wires; SIZE: PS fence height; SPACING: PP post spacing | u/s | - | colour |
| 175 | privacy board fence | Fun | Maps and boundaries | recipe | tight vertical boards with a cap rail | fence height 14; board width 4.6 | WIDTH: board gaps; SIZE: PS fence height; SPACING: PP board width | u/s | - | colour |
| 176 | lattice fence | Fun | Maps and boundaries | recipe | crossed diagonal slats in a frame | lattice height 12; slat spacing 5 | WIDTH: slat outline; SIZE: PS lattice height; SPACING: PP slat spacing | u/s | - | colour |
| 177 | deciduous trees | Fun | - | recipe | round-canopy trees with trunks, seeded size and shade | tree height 22; tree spacing 24 | WIDTH: ground line; SIZE: PS tree height; SPACING: PP tree spacing | u/s | - | colour |
| 178 | pine / conifer trees | Fun | - | recipe | tiered conifers with shaded sides | tree height 22; tree spacing 18 | WIDTH: ground line; SIZE: PS tree height; SPACING: PP tree spacing | u/s | - | colour |
| 179 | palm trees | Fun | - | recipe | leaning palms with ringed trunks and arching fronds | tree height 24; tree spacing 26 | WIDTH: ground line; SIZE: PS tree height; SPACING: PP tree spacing | u/s | - | colour |
| 180 | round shrubs | Fun | - | recipe | round bushes, some with berries or blossoms | shrub diameter 9; spacing 12 | WIDTH: ground line; SIZE: PS shrub diameter; SPACING: PP spacing | u/s | - | colour |
| 181 | grass tufts | Fun | - | recipe | fans of curved grass blades | tuft height 8; spacing 6 | WIDTH: ground line; SIZE: PS tuft height; SPACING: PP spacing | u/s | - | colour |
| 182 | cactus | Fun | - | recipe | saguaros and prickly pears, alternating | cactus height 20; spacing 28 | WIDTH: ground line; SIZE: PS cactus height; SPACING: PP spacing | u/s | - | colour |
| 183 | coins | Fun | - | recipe | face-on coins; gold, silver and copper cycle | coin diameter 9; spacing 11 | WIDTH: none; SIZE: PS coin diameter; SPACING: PP spacing | u/s | - | colour, cycles |
| 184 | coin stacks (edge-on) | Fun | - | recipe | stacks of edge-on coins of seeded height; gold, silver and copper cycle | coin diameter 8; stack spacing 14 | WIDTH: none; SIZE: PS coin diameter; SPACING: PP stack spacing | u/s | - | colour, cycles |
| 185 | gems | Fun | - | recipe | faceted round, emerald-cut and marquise gems; colours cycle | gem size 8; spacing 12 | WIDTH: none; SIZE: PS gem size; SPACING: PP spacing | u/s | - | colour, cycles |
| 186 | banknotes | Fun | - | recipe | shingled paper bills with seeded tilt | note height 8; spacing 13 | WIDTH: none; SIZE: PS note height; SPACING: PP spacing | u/s | - | colour |
| 187 | pebbles | Fun | - | recipe | scattered shaded pebbles of seeded size and tone | pebble size 5; spacing 7 | WIDTH: none; SIZE: PS pebble size; SPACING: PP spacing | u/s | - | colour |
| 188 | sea shells | Fun | - | recipe | scallops, spiral shells and starfish; colours cycle | shell size 9; spacing 14 | WIDTH: none; SIZE: PS shell size; SPACING: PP spacing | u/s | - | colour, cycles |
| 189 | autumn leaves | Fun | - | recipe | maple leaves in autumn colours, seeded rotation | leaf size 12; spacing 11 | WIDTH: none; SIZE: PS leaf size; SPACING: PP spacing | u/s | - | colour, cycles |
| 190 | mushrooms | Fun | - | recipe | toadstools: red with dots, brown and cream caps | mushroom height 10; spacing 14 | WIDTH: ground line; SIZE: PS mushroom height; SPACING: PP spacing | u/s | - | colour |
| 191 | candy | Fun | - | recipe | wrapped sweets alternating with peppermint swirls; colours cycle | candy size 8; spacing 13 | WIDTH: none; SIZE: PS candy size; SPACING: PP spacing | u/s | - | colour, cycles |
| 192 | dominoes | Fun | - | recipe | ivory dominoes laid end to end with seeded pips | domino width 7; domino pitch 15 | WIDTH: none; SIZE: PS domino width; SPACING: PP domino pitch | u/s | - | colour |
| 193 | chess pieces | Fun | - | recipe | pawn, rook, bishop, queen and king silhouettes, ivory and ebony alternating | piece height 14; spacing 13 | WIDTH: ground line; SIZE: PS piece height; SPACING: PP spacing | u/s | - | colour, cycles |
| 194 | arrows | Fun | - | recipe | wooden arrows with steel heads and cycling fletching, pointing along the line | arrow length 24; arrow pitch 32 | WIDTH: none; SIZE: PS arrow length; SPACING: PP arrow pitch | u/s | - | colour, cycles |
| 195 | feathers | Fun | - | recipe | feathers with barbs; colours cycle | feather length 18; spacing 15 | WIDTH: none; SIZE: PS feather length; SPACING: PP spacing | u/s | - | colour, cycles |
| 196 | clouds | Fun | - | recipe | cumulus clouds of seeded width | cloud size 14; spacing 26 | WIDTH: none; SIZE: PS cloud size; SPACING: PP spacing | u/s | - | colour |
| 197 | ocean waves | Fun | - | recipe | two layers of rolling sea with foam crests | wave height 8; wavelength 22 | WIDTH: crest line; SIZE: PS wave height; SPACING: PP wavelength | u/s | - | colour |

Size and spacing (or the kind's equivalent pair) are adjustable for every kind. Fences 168 to 176 also appear under Maps and boundaries (as does picket fence 145); the id is the same in both groups. Kinds with "none" (solid, contours) take their look from WIDTH only, and can still take a dash override or pattern units.

### 6.1 Colour mode: mono and colour

Every kind that has natural colours (copper, steel, bricks, bamboo, Christmas lights, rope, wood, map roads, weather fronts and so on) can be drawn in two modes:

- **Mono:** everything is drawn in the stroke's line colour, using tints (toward white) and shades (darker) of that colour for highlights and detail. Mono follows the normal line colour rule, so changing the line colour changes the whole kind.
- **Colour:** the kind uses its own natural palette. Each natural colour is a **palette slot** (for example copper, steel, brick, mortar, bamboo, bulb colours 1 to 5, rope, wood), so a theme or palette can override it. A slot that a theme leaves undefined falls back to the kind's built-in colour.
- **Accents:** each kind marks some parts as **accent** (for example the lane stripe of a road, the icing dots, a highlight). In colour mode an accent still takes the stroke's line colour, so a themed accent follows the line colour. In mono mode accents are tints or shades of the line colour like everything else.
- Kinds with no natural colours (plain dashes, waveforms, drafting lines) always draw in the line colour; the flag is ignored for them. The table column "default colour mode" shows "-" for those kinds.

**Encoding.** One flag, params mask **bit 14 (CM)**, with no value byte. Absent = the kind's default mode, 0 B. Present = the other mode. So a non-default mode costs 1 B only when the mask itself grows (the mask is a varint; bits 7 to 15 make it 2 B), and the default costs 0 B.

**Defaults.** Colour for realistic and fun kinds; mono for technical, map and electrical kinds. Per kind:

- Default **colour**: 101 chain, 104 hearts, 105 stars, 106 scalloped, 107 cloud outline, 108 barbed wire, 109 rope (twisted), 110 to 113 hand-drawn, and all of 128 to 197 (Fun kinds, cartoon road, the realistic wires and the new fences, trees, coins and novelty kinds, which are realistic even though they are listed under Electrical and RF).
- Default **mono**, with natural colours available: 12 hazard tape, 21 and 22 fence, 25 road (cased), 27 wall, 30 and 31 contours, 32 to 38 weather fronts, 70 piping drain, 75 high-voltage line, 77 data link, 78 conduit, 93 river, 94 shoreline, 95 depth contour, and map roads 114 to 125.
- No natural colours (always line colour): every other kind.

Kinds marked "cycles" step through palette slots for successive units (bulbs, baubles, pennants, balloons, paper loops, petals, notes, confetti, fish). The cycle order is the kind's default slot list.

The style sheet has a "Colour mode: mono vs colour" page with several kinds side by side in both modes.

**Picker groups (UI only):**

- **General** (default open): 0, 1, 2, 3, 4, 5, 6, 7, 8, 9
- **Drafting and engineering**: 2, 4, 6, 10, 11, 17, 18, 19, 49, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 78
- **Electrical and RF**: 39, 40, 41, 42, 43, 44, 45, 46, 47, 48, 72, 73, 74, 75, 76, 77, 78, 160 to 167
- **Waveforms**: 8, 9, 50, 51, 52, 53, 54, 55, 56, 57, 58, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89
- **Maps and boundaries**: 1, 3, 4, 5, 12, 15, 16, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 100, 108, 114 to 125, 159
- **Weather**: 32, 33, 34, 35, 36, 37, 38
- **Decorative**: 7, 13, 14, 15, 101, 102, 103, 104, 105, 106, 107
- **Hand-drawn**: 108, 109, 110, 111, 112, 113
- **Fun** (seasonal / novelty): 13, 20, 101, 102, 104, 105, 109, 128 to 197 (fences 168 to 176 also under Maps and boundaries)
- **End markers:** a separate picker section (section 7).

**Semantic aliases** (same kind, another name in the picker): trail / path and dotted leader = 3; county line = 4; boundary = 5; incident perimeter = 12; RF feedline = 45 (ladder line) or 39 (coax); pulse train with adjustable duty = 53.

**Waveform coverage.** sine 9, zigzag 8, square 50, triangle 51, sawtooth 52, pulse train with adjustable duty 53, damped sine 54, AM 55, FM 56, chirp / sweep 57, noise 58, reverse sawtooth 79, half-wave rectified 80, full-wave rectified 81, staircase 82, exponential decay 83, exponential charge 84, PWM 85, Gaussian pulse 86, heartbeat / ECG 87, bit stream NRZ 88, bit stream Manchester 89. Definitions for the new ones: reverse sawtooth 1 - 2f; half-wave max(0, sin 2 pi f); full-wave |sin pi f|; staircase n equal steps (ST); exponential decay e^(-d u) and charge 1 - e^(-d u), with d from DA; PWM a pulse train whose duty per cycle comes from BT or the seed; Gaussian exp(-(f - 1/2)^2 / (2 w^2)) with w from DU; ECG a fixed P-QRS-T template; NRZ one level per bit; Manchester a mid-bit transition (IEEE 802.3: 1 = high-to-low). All use PS amplitude, PP period and PH phase.

**Engineering coverage.** centre line 49, hidden 11, phantom 10, cutting plane 61, dimension 62, extension 63, leader 64 (dotted leader = 3), break line 60, section edge 18, construction 65, piping hot / cold / gas / steam / drain 66 to 70, HVAC duct 71, conduit 78, fence 21 and 22, railroad 20; electrical and RF: coax 39, twin-lead 72, ladder line 45, waveguide 73, ground 74, shield 41, bus 42, fibre 44, twisted pair 40, high voltage 75, antenna element 76, data link 77; realistic wires: copper solid 160, copper stranded 161, steel wire 162, steel cable 163, braided shield 164, enamelled magnet wire 165, aluminium 166, barbed steel 167 (distinct from barbed wire 108: two twisted steel strands with a steel look).

### 6.2 Rendering detail and geometry (normative for receivers)

The catalogue says what each kind looks like; this section says how finely a receiver must draw it. The wire format, kind ids, parameter masks and defaults are unchanged: everything below is derived from the existing parameters (PS, PP, GAP, PH, DU, DA, DP, MC, RT, ST, SD, BT, WIDTH, colour mode), so no card grows. A kind is **procedural geometry generated by the receiver**, not an image, so it must stay sharp at any zoom.

1. **True curves.** Paths are built from cubic Beziers and circular arcs. A receiver may flatten for the GPU, but the flattening error must be at most 0.05 grid unit and at most 0.2 device pixel (whichever is smaller) at the current zoom, so a curve never shows facets when zoomed. The reference prototype fits to 0.02 unit (measured worst case on the default waveforms on a curved path: 0.032 unit). Kinds that are polylines by definition (triangle 51, sawtooth 52, square 50, pulse 53, staircase 82, PWM 85, NRZ 88, Manchester 89, ECG 87, noise lattice 58, lightning 151, torn edge 113, zigzag 8, hazard and hatch ticks) keep their exact corners; no smoothing or rounding of a corner unless the kind says so.
2. **Analytic waveforms with adaptive sampling.** Smooth waveforms (sine 9, wavy 7, damped 54, AM 55, FM 56, chirp 57, Gaussian 86, half and full rectified 80 and 81, exponential 83 and 84) are evaluated from their formula, never from a fixed point count. The receiver splits the path at cycle boundaries and at every kink, fits each piece with Hermite cubics (value and exact derivative at the ends), and subdivides until the cubic is within the 0.05 unit bound at t = 1/8, 1/4, 1/2, 3/4 and 7/8. At the defaults that is about 4 to 8 cubics per cycle. Piecewise-linear waveforms are exact: the slanted pieces follow the path as true curves, and every vertical edge (square, pulse, saw, staircase, PWM, NRZ, Manchester) is an exact normal to the path, so a square wave stays square on a curved line.
3. **Placement by arc length, tangent-correct.** Units (dashes, beads, bulbs, links, bricks, stars, notes, flags and so on) sit at s = k x PP + phase measured along the path by arc length, not by point index or parameter t, with placement error at most 0.01 unit or 1/256 of PP, whichever is larger. A unit is rotated by the curve **derivative** at its anchor (not by a chord between neighbouring points) and drawn in the local frame x = tangent, y = right of travel. Bands (casings, roads, ropes, tapes) are drawn from offset curves of the path.
4. **Corners and joints.** At a path vertex the offset curves use a miter join with a miter limit of 3, falling back to a bevel; a round join where the kind says so. Where an offset is larger than the local radius of curvature the offset curve is trimmed, never allowed to form a cusp loop. Units never straddle a corner unrotated: a unit whose anchor is within half its size of a vertex is oriented by the tangent at its anchor. Dash patterns restart nowhere: they run continuously around corners. Closed shapes join seamlessly with no gap or doubled dash at the seam.
5. **Multi-layer units.** Realistic and fun kinds are drawn as ordered layers, each a true curve or arc: shadow, base, shade, highlight, outline, specular (a kind may omit layers it does not need). Cylindrical things (wire, rope strands, tubes, bamboo, candy cane) are stacked layers offset toward the lit side (light from the upper left), outline first, then shade, base, light, specular, each narrower than the one before; a receiver without gradient support must use at least 6 such layers. Over/under crossings (braid, rope twist, chain links, knots, paper chain) are drawn by redrawing the piece that passes over with butt caps, so the join is seamless.
6. **Palette slots and gradients.** Every material is a ramp of five palette slots: 0 outline, 1 shade, 2 base, 3 light, 4 specular. Gradients (linear along a unit, radial for beads, bulbs and balloons) run between these slots, so a theme that replaces the slots recolours the whole kind. Cyclic kinds (Christmas lights, bunting, balloons, ornaments, flowers, notes, confetti, fish) take their colours from a named cycle of ramps, one per unit index. If the stroke colour has been set, a kind with a single accent (candy cane, ribbon, quilt, lightning, fish) builds its ramp from the stroke colour, otherwise from the kind's default accent.
7. **Deterministic seeded variation.** Hand-drawn and natural kinds (sketchy 110, brush 111, chalk 112, torn 113, dirt road 118, popcorn, snowflakes, confetti, cobblestone, tinsel, vine, flowers, footprints, noise 58, bit patterns) draw each unit from a pseudo-random stream keyed by (SD, kind id, unit index k): xorshift32, state = (SD x 0x9E3779B1 + kind x 0x85EBCA6B + (k + 1) x 0xC2B2AE35) mod 2^32 (1 if zero), advance 3 times, then each draw is state / 2^32 after one more xorshift step (x ^= x << 13; x ^= x >> 17; x ^= x << 5, all mod 2^32). Smooth wobble uses 1-D value noise over the same streams (lattice value j = first draw of stream (SD, kind, j) mapped to [-1, 1], smoothstep between lattice points, lattice spacing = the stated wavelength). Because variation is keyed by unit index and arc length, zoom, scroll, re-flow and a different start point never change a unit's look. Test vector: stream (SD 11, kind 110, k 0) gives the first three states 362072080, 507987259, 720082731.
7a. **Motion keeps full coverage and stable identities (Slice 7b engine requirements).** Motion moves the pattern along the path by a displacement mv (from the signed speed and time). Two rules are normative for the Slice 7b engine; the prototype does not yet meet them for large displacements:
   - **Displacement wraps modulo the period.** A waveform or repeating pattern is generated from the first cycle that can reach the path, computed from phase and displacement together: the first cycle index is floor(phase - mv / period) - 1 or earlier, never a fixed index (cycle k starts at s = (k - phase) x period + mv, so the cycle that starts at or before the path start is k = floor(phase - mv / period)). The drawn pattern therefore always covers the whole path, however large mv is (positive or negative). The prototype starts from a fixed cycle index, so a positive mv beyond two wavelengths leaves the start of the path undrawn.
   - **Unit indices are anchored to absolute path position.** The index k of a unit is its position on the repeating lattice measured along the path (k = round((s - mv) / PP - phase), from the placement rule s = k x PP + phase + mv of item 3), not its order among the units currently visible. When motion brings a new unit in at the start, or takes one out at the end, every other unit keeps its k, so cycle colours (Christmas lights, bunting, balloons) and seeded variation (6.2 item 7) stay attached to the same unit while it moves. The prototype numbers units in order of appearance, so colours and seeds can jump when a unit enters.
8. **Mono rule, exactly.** In mono mode every colour and every gradient stop is replaced by the line colour with the same relative luminance Y (0.2126 R + 0.7152 G + 0.0722 B): below the line colour's own Y it is the line colour scaled toward black by Y / Y_line; above it, the line colour mixed toward white by (Y - Y_line) / (1 - Y_line). Alpha is kept. This is done per drawn colour, so the structure, shading and highlights survive in mono.
9. **Minimum detail and degradation.** A Full receiver must meet items 1 to 8. A receiver that cannot afford the full stack may drop, in this order: specular, shadow, highlight, shade; it must always draw the base and the outline layers of a unit and must never fall back to a coarser polyline than item 1 allows. Lite and receivers without line styles still skip 0xDE and 0xDF (section 9).
10. **Vector output.** Export to SVG or PDF writes the same geometry as paths, gradients and text outlines, never an embedded raster. The style sheet PDF is produced this way.

### 6.3 Recipe table: construction, layers and variation (reference implementation: spec/line-styles/line-index/art_*.py)

All recipes read the same parameters as the catalogue (width stays separate from pattern size). Layer order is as in 6.2 item 5.

| Kinds | Construction | Layers and materials | Variation |
|---|---|---|---|
| 160 copper solid, 166 aluminium, 162 steel wire, 165 magnet wire | one stroked spine as a cylinder | outline, shade, base, light, specular stack offset toward the light; enamel ramp for 165 with a stripped bare end | none |
| 161 copper stranded, 163 steel cable, 109 rope | 2 or 3 helical strands, pitch = PP, strand width from the bundle width | strands painted back half-turn first, front half-turn last; twist grooves as slanted ribs clipped to the band | none |
| 164 braided shield | over/under weave of two strand sets | per-crossing redraw, shade at crossings | none |
| 167 barbed steel, 108 barbed wire | 2 twisted strands plus barbs by arc length | steel ramp, barb wrap ellipse, two needles per barb | none |
| 114 to 125 roads | casing from offset curves, surface band, then markings by arc length | casing outline, asphalt base with sheen, edge lines, centre or lane dashes (PS, PP), kerbs, cones, parapets, abutments | 118 dirt: seeded noisy edges, ruts, gravel |
| 25 cased road, 26 tunnel, 159 cartoon road | band and dashes by arc length | outline, base, sheen, dash | none |
| 128 Christmas lights | sagging wire (parabola per span) with socket and bulb units | wire; brass socket gradient; glass bulb radial gradient, glow, highlight, outline | bulb colour from the bulb cycle by unit index |
| 129 bamboo | tube with nodes every PP and leaf sprays | tube stack, node ring, leaf base, vein, outline | seeded leaf angle and size |
| 130 bricks | staggered courses clipped to the band | mortar base, per-brick base, top highlight, bottom shade, outline | seeded tone per brick |
| 131 rope with knots, 109 rope | 3-ply tube; overhand knot drawn as a closed over/under curve | rope ramp, groove, knot shadow | none |
| 132 tinsel, 133 candy cane, 134 holly, 135 snowflakes, 136 icicles, 137 gingerbread, 138 ornaments, 139 bunting, 140 balloons, 141 paper chain, 142 popcorn, 143 pearls | unit curves (Beziers) at arc-length positions | base, shade, highlight, outline, specular per unit; radial gradients for glossy units | seeded size, rotation and tone per unit |
| 144 to 158 | quilt, picket fence, vine, flowers, footprints, paw prints, tire tracks, lightning, music notes, confetti, ribbon bow, zipper, cobblestone, wood plank, fish and waves | band or unit curves with the same layer rules | seeded jitter, grain, scatter by unit index |
| 13 beads, 101 chain, 104 hearts, 105 stars, 102 stitches, 20 railroad | units by arc length, links drawn interlocking (over/under) | radial gradient on beads, tube-stack links, base and outline on hearts and stars | none |
| 7, 8, 9, 50 to 58, 79 to 89 | analytic waveforms (6.2 items 1 and 2) | single stroke, WIDTH separate from PS | 58 lattice from SD |
| 168 to 176 fences (split-rail, post-and-rail, chain-link, wrought iron, dry stone, electric, privacy board, lattice; hedge 173) | posts, bars and rails placed by arc length; chain-link and lattice as clipped diagonal cross-hatch; stone wall as staggered courses between offset curves; hedge as overlapping leaf clusters | base, shade, highlight and outline per rail, post and board; wire strands; per-stone base, top light, bottom shade, outline; spear tips, scroll rings and insulators as small units | seeded stone size and tone, board tone, leaf scatter |
| 177 to 182 trees, shrubs, grass, cactus | standing units on a ground line with a contact shadow; canopy from overlapping gloss circles and cubic silhouettes; palm trunk with rings and arching fronds | trunk gradient, canopy base, shade, light, outline, specular | seeded height, lean, tone and berries per unit |
| 183 coins, 184 coin stacks | face-on discs with rim and relief; edge-on stacks of discs | rim, face gradient, emboss, specular; metal cycle gold, silver, copper | seeded stack height and tilt |
| 185 gems, 186 banknotes, 187 pebbles, 188 sea shells | faceted cuts (round, emerald, marquise); shingled notes; shaded ellipses; scallop, spiral and starfish | facets lit from the upper left; note border, portrait disc and numerals; pebble shade and highlight; shell ribs | seeded tilt, size and tone; colour cycles for gems and shells |
| 189 to 197 autumn leaves, mushrooms, candy, dominoes, chess pieces, arrows, feathers, clouds, ocean waves | unit curves at arc-length positions; arrows and feathers rotated by the tangent; clouds and waves from cubic silhouettes | base, shade, highlight, outline per unit; wave band in two layers with foam crests | seeded rotation, size, pips and cap tone; cycles for leaves, candy, fletching and feathers |
| 110 sketchy, 111 brush, 112 chalk, 113 torn | seeded wobble curves, tapered ribbon, grain | 2 to 3 overlapping strokes with alpha, bristle streaks, speckle | seeded by 6.2 item 7 |

### 6.4 Tiers: built-in kinds and recipe kinds (data-driven)

**Two tiers, same ids, same wire.** A kind is either BUILT-IN or RECIPE. The tier changes how a receiver gets the drawing, never what is sent: LSTYLE carries the same kind varint and presence-masked parameters either way, so on-air bytes are unchanged and defaults still cost 0 B.

| tier | kinds | how it is drawn | count |
|---|---|---|---:|
| BUILT-IN | dashes and dots, drafting, electrical and RF symbols and wires, waveforms, roads, weather, hand-drawn strokes, lightning 151, cartoon road 159, wires 160 to 167: procedural geometry | hand-coded in every receiver (sections 6.2 and 6.3) | 131 |
| RECIPE | the art-heavy kinds: beads 13, chain 101, hearts 104, stars 105, rope 109, Fun 128 to 150 and 152 to 158, and the new fences, trees, coins and novelty kinds 168 to 197 | **data** in the bundled line-art library, drawn by one generic recipe engine | 65 |

A recipe kind's id refers to its library entry. New recipe kinds ship with library updates and need no receiver code; the library ships with the 65 recipe kinds above. Built-in kinds can only be added with a receiver release.

**What a recipe names.** (1) The unit shapes: layered vector art from the symbol library, each layer a true curve with a palette role (outline, shade, base, light, specular or a cycle colour). (2) The placement rule: arc-length repeat at SPACING, phase and offset, tangent rotation, alternation and sequences (staggered brick courses, cycling bulb colours), and seeded jitter for hand-drawn kinds (6.2 item 7). (3) An optional carrier stroke: wire, rope body, mortar band, rails. (4) The mapping of the controls of section 0.1 onto the recipe: expressions in W (WIDTH), P (PATTERN SIZE), S (SPACING), k (unit index) and j (seeded jitter, -1 to 1).

**Recipe data format** (library entry, JSON in the prototype; the library is not on air, so on-air cost is unchanged):

    { "v": 1, "kind": 128, "tier": "recipe",
      "controls": {"PS": 6, "PP": 16, "SD": 1},          defaults of the kind's parameters (same as its catalogue row)
      "ramps":  {"wire": "wire_green"},                    palette role -> library ramp (5 slots 0..4); {"lib": "brick", "accent": true} lets the stroke colour replace the base
      "cycles": {"cyc": "bulb"},                           role -> colour cycle; unit k uses entry k mod n
      "let":    {"h": "P*1.55", "y0": "P*.62"},           named expressions
      "carrier":[{"type": "sag", "ramp": "wire", "depth": "S*.22", "w": ".85*W"}],   under the units: sag | band | edges | rope3
      "detours":[{"curve": "overhand", "size": "P", "every": "S"}],                  optional named curve spliced into the line (knots)
      "units":  [{"every": "S", "rot": "tangent", "layers": [ ... ]}],
      "carrier_top": [ ... ] }                                optional carriers drawn over the units

- **unit**: rigid (the default; frame x = tangent, y = right of travel) or {"space": "warp", "rows": n, "d0", "d1", "stagger", "gap"} for cells between offset curves (bricks, stones). "every" is the repeat expression, normally S.
- **layer**: {"shape": circle | ellipse | rect | line | polyline | path | cell | cell_edge | speckle, geometry fields as expressions, "fill": paint, "stroke": colour, "w": expr, "alpha": expr}, or {"group": {"translate": [x, y], "rotate": a}, "layers": [...]}. path is M, L, C, Z commands with expression coordinates (cubic Beziers).
- **paint**: a colour expression such as "cyc[3]" or "mix(brick[2], brick[1], .3)", or {"linear": {p0, p1, stops}}, {"radial": {c, r, f, stops}}, or {"across": {stops}} (across a warped cell).
- **expressions**: numbers, names (W, P, S, k, j, the let names, role[n]), + - * / **, unary minus, parentheses, and the calls abs, min, max, sin, cos, sqrt, mix(colour, colour, t), sel(x, a, b) (a when x < 0, else b) and alpha(colour, a). Nothing else is evaluated: no loops, no assignment, no host calls.
- **engine primitives** (coded once per receiver): the expression evaluator, the paints and layer shapes, the carriers sag, band, edges and rope3, the named detour curve overhand, rigid and warped placement by arc length, and the seeded stream of 6.2 item 7. Everything else is library data.

**Controls on the recipe.** WIDTH reaches the recipe as W (carrier thickness, such as the wire of lights at ".85*W" or the mortar of bricks at ".8*W"; a recipe with no carrier ignores it). PATTERN SIZE is P, SPACING is S. MARKER SIZE is not read by recipes: the end-marker default uses the recipe's PATTERN SIZE (section 7). The three size controls are therefore independent for recipe kinds exactly as for built-in kinds.

**Fallback (never reject).** If the library entry for a recipe kind is missing, too new for the receiver (the v field), or fails to parse, the receiver draws a plain stroke in the LSTYLE's colour and WIDTH and treats the missing entry as a library mismatch: the stream declares the line-art library with REQLIB, and a receiver without that library keeps drawing and never rejects the stream, as it does for any other missing library. Marker, closed-shape and Lite rules are unchanged (section 9). An unknown kind id is still a plain stroke.

**Prototype proof.** spec/line-styles/line-index/recipes.py is a generic engine of about 150 lines; spec/line-styles/recipes/ holds the library entries for Christmas lights 128, bricks 130 and rope with knots 131 as JSON. The prototype comparison drew each kind both ways (the hand-coded reference art_*.py recipe and the engine from JSON), straight and on a curve. Its largest difference was 0.02 grey levels out of 255 on average and 0% of pixels differed by more than a visible amount. Run `python3 tools/check_recipes.py 128 130 131` to compare the production receiver with the same reference art. The other recipe kinds are still drawn by the art_*.py reference code in the prototype; converting them to library entries is mechanical (the same layers, as data) and is part of Slice 7b.

## 7. End markers

Start and end are set independently. Caps (CAPJOIN butt / round / square) stay as they are and are separate from markers.

| id | marker | id | marker |
|---:|---|---:|---|
| 0 | none | 17 | open circle |
| 1 | filled arrow (today) | 18 | slash (dimension tick) |
| 2 | open arrow (today) | 19 | cross / X |
| 3 | dot, filled circle (today) | 20 | star (filled) |
| 4 | bar / tick (today) | 21 | star (open) |
| 5 | diamond, filled (today) | 22 | crow's foot / ERD many |
| 6 | barb | 23 | ERD one |
| 7 | filled barb | 24 | ERD zero-or-one |
| 8 | open square | 25 | ERD one-or-many |
| 9 | filled square | 26 | ERD zero-or-many |
| 10 | tee | 27 | ground symbol |
| 11 | half-arrow left (harpoon) | 28 | antenna |
| 12 | half-arrow right (harpoon) | 29 | terminal dot |
| 13 | open diamond | 30 | plug |
| 14 | double arrow | 31 | socket |
| 15 | concave / stealth arrow | 32 | bracket |
| 16 | line-only V | 33 | flag |

Ids 0 to 12 keep ADR 0016's numbering. ADR 0016's id 13 "filled diamond" is dropped because id 5 is already the filled diamond; id 13 becomes **open diamond**. Ids are append-only after that.

**Marker record** (SSTYLE mask bit 3), all optional parts presence-masked so defaults cost 0 B:

    markers = u start_type, u end_type, b mflags,
              [u start_size] [u end_size] [s start_offset] [s end_offset] [u inset]
    mflags bit 0 start size present, bit 1 end size present,
           bit 2 start offset present, bit 3 end offset present,
           bit 4 inset present, bit 5 start open, bit 6 end open, bit 7 reserved

- **Size** (MARKER SIZE) is in half grid units and is **separate from stroke width**. Default (size absent): the marker follows the line's PATTERN SIZE, so a marker on a big-amplitude wave or a large-bulb light string scales with the pattern. Rule: PSeff = the kind's PATTERN SIZE parameter: DS for the six dash-plus-decoration kinds 77, 90, 92, 96, 98, 99 (section 0.1), otherwise PS; a kind with neither DS nor PS uses its GAP; a kind with neither (plain solid, contours) uses 4 x WIDTH. Default marker size = max(PSeff, 2 x WIDTH), capped at 64 half units' worth (63.5 grid units) as for every size. Examples: plain line, WIDTH 1: 4; WIDTH 3: 12; sine with PS 4: 4; sine with PS 10: 10; Christmas lights with PS 6: 6, PS 12: 12. The default costs 0 B and is computed from the style row the marker is attached to, so changing that row's pattern size (PS, or DS for those six kinds) rescales the default with it. An explicit size overrides the default and then stays fixed when WIDTH or the pattern size change.
- **Filled vs open:** types come in filled/open pairs where both exist (1/2, 3/17, 5/13, 6/7, 8/9, 20/21). The open flags flip a pair without changing type.
- **Offset** moves a marker along the tangent, positive outward past the end. **Inset** pulls the line end back so the stroke does not show through an open marker; the default inset is the marker's own back-off (0 for bar, tick, slash, ERD).
- **Tangent on curves and waveforms:** a marker is aligned to the tangent of the drawn curve at the end, including the displaced waveform curve, not to the chord. Markers are ignored on closed rings.
- The plain MARKERS op keeps types 0 to 5 and one size; it stays valid.
- Unknown marker type: that end has no marker; the line is kept.

## 8. Bytes

| case | bytes |
|---|---:|
| solid / any existing card | 0 extra |
| any kind 128-197, defaults (built-in or recipe) | 4 (2 B varint kind) |
| non-default colour mode | +0 if the params mask stays 1 B and is already written, otherwise the mask grows by 1 B |
| built-in kind, defaults (kinds 1-127) | 3 (2 in ADR 0016's fixed-grammar plan; +1 for the skippable len) |
| custom row with changed parameters | about 6 to 8 once, 4 per use |
| markers with default size | one row with two type bytes and mflags |

Hard rule kept: defaults cost 0 B, kind is a varint, parameters are presence-masked, and no existing card grows.

## 9. Lite, fallback and limits

- Lite and any receiver without line styles skip 0xDE and 0xDF by len and draw the plain stroke. Unknown kind: base dash or solid line. Unknown marker: none at that end.
- Limits as ADR 0016 section 12, plus marker size at most 64 half units.
- Recipe kinds (section 6.4): a missing or unreadable library entry draws the plain stroke and declares the library with REQLIB; the stream is never rejected.

## 10. Prototype, index and style sheet

- spec/line-styles/line-index/: ADR 0016 prototype plus kinds_v02.py (new kinds, redrawn chain and stars) and 0.2 id labels. The overview index covers kinds up to 113; the style sheet is the complete visual catalogue.
- Reference implementation of section 6.2 and 6.3 (float vector geometry, not the quantised legacy canvas): fcanvas.py (vector canvas rendered with cairo to PNG at any scale and to PDF with real paths, gradients and text outlines), art_core.py (Spine: cubic chain with exact arc-length table and tangent; fit_curve: adaptive Hermite fit to the 0.03 unit tolerance; offsets and ribbons; seeded streams and value noise; material ramps and cycles; mono resolver; tube stacks), art_a.py (wires and roads), art_b.py and art_c.py (Fun and redrawn decorative kinds), art_d.py (fences, trees and shrubs, coins and treasure, novelty kinds 168 to 197), recipes.py (the generic recipe engine, section 6.4) with the library entries in spec/line-styles/recipes/ and its check script, art_w.py (analytic waveforms and hand-drawn kinds) and art_all.py (kind id to recipe). Kinds without an art recipe (dashes, hatches, piping, fronts and so on) run their legacy recipes on the same float canvas.
- spec/line-styles/catalogue_v02.py: the 0.2 catalogue (ids, groups, recipes, parameters), shared by the style sheet.
- spec/line-styles/style-sheet/: build_style_sheet.py, markers_proto.py, 14 PNG pages (4960 x 7016) and style-sheet.pdf (true vector, A4): every kind once in its picker group at 2x on a gentle curve and a straight run, tagged built-in or recipe, a colour mode mono vs colour page, the three size controls (width, pattern size and spacing varied one at a time on sine, dots, bricks and Christmas lights), and end markers with the pattern-size default. kinds_fun.py holds the earlier quantised Fun, road and wire drawings, now superseded for the sheet by the art_*.py recipes.
- Prototype limits as ADR 0016 Appendix A. Piping tags are drawn as text in the prototype; the normative rule is a text tag in a gap of the pipe.

## 11. Implementation (Slice 7b)

1. Opcode table: SSTYLE 0xDE, LSTYLE 0xDF skippable; free 0x07, 0x08.
2. Decoder and renderer in Rust and Python: style rows, params mask, kinds 0 to 197, colour mode flag, markers 0 to 33, closed outlines, fallback.
3. Vectors: one per kind at defaults, parameter changes, markers on straight lines and curves, unknown kind / marker, skip by a receiver without line styles, plus rendering checks from section 6.2 (flattening error at most 0.05 unit on a curved path for every waveform, arc-length placement error, the seeded stream test vector, mono luminance).
4. Recipe engine and bundled library (section 6.4): one engine in Python and Rust, library entries for the 65 recipe kinds, the fallback of 6.4, and a vector that draws a recipe kind from its library entry.
5. Editor: picker by group with General open, parameter controls per kind, marker pickers for start and end, style sheet as the reference.

## 12. Decisions for Matthew

1. **Codes in the skippable block (0xDE/0xDF), +1 B per style use.** Recommended, for the reason in section 2.
2. **Remap of ADR 0016 ids** so General gets ids 0 to 9. Recommended; nothing shipped uses the old ids.
3. **Default marker size follows the line's PATTERN SIZE** (max of it and 2 x WIDTH; GAP, else 4 x WIDTH when the kind has no pattern size; the pattern size is DS for kinds 77, 90, 92, 96, 98, 99). Replaces the earlier 4 x width. Recommended: it is what Matthew asked for.
4. **Two tiers: built-in and recipe kinds** (section 6.4), approved in principle by Matthew. Recommended: art-heavy kinds become library data, so new ones need no code.
