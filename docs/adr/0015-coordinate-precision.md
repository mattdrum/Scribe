# 0015. Header-level coordinate precision divisor

**Status:** Proposed (draft by Sparky for Matthew's review; Codex implements after acceptance)
**Spec:** §3 `H` chunk, §4 coordinate model, new `CDIV` op; mirrors §13.1 SETUP `precision` / `multiplier` and §15.8 map precision byte
**Related:** ADR 0009 (decoder and canvas limits), ADR 0010 (historical streams with no `CDIV` stay at N=1)
**Out of scope:** a physical-size hint (for example "1 unit = 0.1 mm") was considered and declined for now. Printed QSL cards, schematics and maps that need true size can come back as a later, optional header field.

All example data in this ADR is fictional or a famous public call. No personal station data is used.

---

## 1. Context and problem

**Context.** Grid units are already abstract. The `H` chunk opens with canvas width and height in grid units, then the background paint and palette ops (`scribe-1.0.md`, the `H` payload `u W, u H, u bg_paint`, ops). The renderer scales that canvas to the output pixel size (§4: "The renderer scales the canvas to its output size"). One drawing can render as a 16 px icon or a 4K splash with no extra bytes.

Two existing features already give a precision *scale* in narrower domains:

- **SETUP** (§13.1, kind 0, around line 691): dimensioned drawings carry `model_unit`, a `multiplier` (the size of one model unit, ×100; omitted = 1) and `precision` (0–15 decimal places). "Unit mil with multiplier 6250 means one model unit is 1/16 in." Default SETUP costs a few bytes only when dimensions are present.
- **Map precision byte** (§15.8): bit 7 of a record or coordinate draw op announces one optional precision byte at the end of the body. Without it the defaults apply **and the op costs nothing extra**. Presets move lat/lon from 1e-5° (≈1.1 m) down to 1e-8°. A receiver converts to default units before drawing, so ordinary canvas ops never need to know the geographic unit.

**The gap.** Plain draw coordinates, widths and text sizes are still whole grid units (widths already use a fixed half-unit: `WIDTH 2` = 1 unit). `SHIFT` only coarsens chain deltas (`× 2^SHIFT`). There is no header-level *finer* unit for a cursive stroke, a logo, or a smooth curve that wants to stay on a simple canvas such as 100×60 while still landing between grid lines.

A logo or splash drawn as a SCRIBE card is the motivating case: a small integer canvas for cheap coordinates, plus an optional divisor when the strokes need sub-grid precision.

---

## 2. Decision summary

1. **Optional header divisor N.** Coordinates and other linear canvas measures are in **1/N grid units**. The canvas size `W×H` in the `H` chunk (and in a `T` chunk) stays in whole grid units. Default **N=1**, which is exactly today's model and costs **0 B**.
2. **Encoding.** When N≠1, the `H` chunk (and, if needed, a `T` chunk's leading ops) carries a new length-obvious op **`05 CDIV`, `u N`**. N=1 is never written. The op sits with the other header ops (`REQLIB` 03, `LAYER` 04). Opcodes `05`–`0D` were free.
3. **Must-understand when N≠1.** A decoder that does not apply the divisor MUST NOT draw the affected chunks: coordinates would be N times too large. Historical streams have no `CDIV` and are unchanged (ADR 0010).
4. **Inheritance.** A child drawing already inherits the parent's canvas size and background; the child's `H` contributes only palette ops (`spec/addenda.md`, §28.5, "The child's `H` chunk contributes only its palette operators. The canvas size and background are the parent's."). The parent's N is inherited the same way. A `CDIV` in the child's `H` is ignored.
5. **Symbols and templates authored at N=1.** `USE` scale (`scale16/16`) and `SCALE` / `MATRIX` remain dimensionless. Standard-library symbols (ids ≥ 128) and compiled `T` chunks with no `CDIV` are N=1 artwork: the renderer multiplies their coordinates by N when placing them on an N>1 canvas, so they keep their grid-unit size. `SYMDEF` bodies defined in the same stream use the current canvas N unless they carry their own `CDIV`.
6. **Maps and model space are unchanged.** §15.8 still governs geographic coordinates. SETUP still governs dimensioned 3D model units. The header divisor does not apply to lat/lon, elevation, or M3 model units. `M3_DRAW`'s screen-centre point *is* a canvas point and does use N.
7. **Limits.** N is an integer in 1..256. Values other than powers of 2 are legal; 2, 4, 8, 16, 32, 64, 128, 256 are the recommended set. `W·N` and `H·N` MUST fit in a signed 32-bit integer and SHOULD stay at or under 1 048 576 (2²⁰). ADR 0009 pixel caps (16 384 px a side, 100 million pixels) are unchanged. A hostile 1/N does not lift those caps.

---

## 3. Encoding

### 3.1 `CDIV`

```
05 CDIV   u N      N in 1..256; encoders MUST omit the op when N=1
```

Place it in the `H` chunk after `W, H, bg_paint` and before or among palette ops. If several `CDIV` ops appear, the last one before the first drawing op wins. A `CDIV` in a `D` chunk is invalid and is treated as an unknown must-understand op (the chunk is not drawn; a notice is shown; later chunks still decode).

**Cost:**

| case | extra bytes |
|---|---:|
| N=1 (default) | **0** |
| N=2..127 | **2** (op `05` + one-byte varint) |
| N=128..256 | **3** (op `05` + two-byte varint) |

This matches the §15.8 pattern: the default costs nothing; precision is paid for only when it is used. It also matches SETUP's omitted multiplier = 1.

### 3.2 What is scaled

When N>1, the following integer operands are in 1/N grid units (they are divided by N to obtain grid units before the current transform is applied):

- Points `P`, chain deltas `L` / `C3` / `S2` and the other path-point forms, including nibble deltas. `SHIFT` still multiplies deltas by `2^SHIFT` *after* they are read, in 1/N units.
- `RECT` / `RRECT` / `CIRCLE` / `ELLIPSE` / `ARC` / `CLIPRECT` sizes and radii; `TRANSLATE` `dx, dy`; `MATRIX` translation `e, f`; `REPEAT` `dx, dy`; `MARKERS` size; `DASH` and `DASHOFF` pattern units; `WIDTH` (still "half-units", so `WIDTH 2N` = 1 grid unit, versus `WIDTH 2` = 1 grid unit at N=1); `TSIZE` cap height; gradient endpoints and radii (`LINGRAD`, `RADGRAD`); `HATCH` spacing; `PATTERN` tile `tw, th`; `TEXT` / `FIELD` / `TABLE` / `QR` / `CHART` / `MAPVIEW` origin and, for framed ops, the frame size on the canvas; `M3_DRAW` screen centre; REF selector `rect` (`s x, s y, u w, u h` in the *parent's* 1/N units).

**Not scaled by N:**

- `W, H` in `H` and `T` (whole grid units).
- Palette colour bytes, angles (`ROTATE`, `ARC` start/sweep remain 1/1024 turn), `SCALE` `sx, sy` (1/256), `USE` `scale16` (1/16), animation scale (1/256), paint ids, font ids, flags, counts, text bytes.
- Map lat/lon, elevation and time (§15.8).
- SETUP model units and 3D model-space coordinates.

**`SHIFT` interaction.** `SHIFT` coarsens; `CDIV` refines. They compose. A long freehand run on an N=8 canvas can still use `SHIFT 3` to recover whole-grid steps (8 × 2³ = 64 one-Nths = 8 grid units per nibble step, and so on). Encoders pick `SHIFT` as they do today, on the 1/N integers.

### 3.3 Must-understand behaviour

A stream with `CDIV` and N≠1 cannot be rendered correctly by a decoder that ignores the op. Therefore:

- Encoders that write `CDIV` MUST use a core version that defines it, or, if this ships before a core bump, wrap the same `u N` in **`XOPM`** with a registered extension id (must-understand, already skippable by length in every v1 decoder). The preferred form is the core op `05`, introduced with the core version that documents it.
- Policy `reject`: the stream is not drawn; the notice names coordinate precision as the missing feature.
- Policy `best-effort`: do **not** paint `D` / `T` drawing that depends on the missing divisor (do not treat `XOPM` / `CDIV` as a silently skipped op and then plot raw integers). Show the same notice. Ancillary chunks (`r`, `u`, `p`) may still be filed.
- Streams with no `CDIV` set no new capability and need no core bump.

A new capability bit is **not** required if the core version or `XOPM` already makes the op must-understand. Do not spend a low-bit must-understand cap on this; those bits grow every default header if set, and advisory high bits would be skipped, which is the wrong failure mode.

### 3.4 Children, `USE`, transforms

- **Children** (§28.4–28.5, addenda line 269): the child is drawn on the parent's canvas. The parent's N applies. The child's `H` remains palette-only; a child's `CDIV` is ignored so overlay coordinates line up with the parent. The inherited map frame rule is unchanged.
- **`USE`:** `USE id, P, scale16` places a symbol at `P` (1/N units) with a dimensionless scale `scale16/16`. No change to the scale encoding. Library symbols authored at N=1 are multiplied by N first, then by `scale16/16`.
- **`SYMDEF`:** a symbol defined in this stream inherits the current N, so its body is authored in the same 1/N units as the drawing. An optional `CDIV` as the first op of a `SYMDEF` body overrides N for that body only (then library-like: if the override is 1, the renderer multiplies by the caller's N on `USE`).
- **`PUSH` / `POP` / `TRANSLATE` / `SCALE` / `ROTATE` / `MATRIX`:** the transform stack is unchanged. Translation components are in 1/N units; scale and rotation are dimensionless (or 1/256 and 1/1024 turn, as today).
- **Templates.** A compiled `T` chunk may include `CDIV` in its leading ops when the template artwork itself needs sub-grid strokes. Cached starter-pack templates have no `CDIV` and stay N=1; if the instance `H` has N>1, the template artwork is treated as N=1 library art and multiplied by N when composited. Field values, not artwork, still fill `FIELD` and `TABLE` cells.

### 3.5 Renderer limits (ADR 0009)

ADR 0009 caps canvas **pixels** at 16 384 a side and 100 million pixels, plus op, shape and nesting budgets. Those stay as they are: N does not ask the renderer for a larger pixel buffer.

Internal drawing coordinates become `W·N` by `H·N`. Bounds:

- N MUST be in 1..256. Any other value is invalid; the chunk is not drawn; a notice is shown.
- `W·N` and `H·N` MUST be ≤ 2³¹−1. They SHOULD be ≤ 1 048 576. Past the SHOULD line the renderer MAY refuse the same way it refuses a billion-unit canvas today (addenda / §21: cap canvas *area* so a hostile file cannot ask for a huge canvas).
- N does not raise the 5 000 000 op or 100 000 shape limits.
- Pattern tiles and symbol recursion stay inside the existing 32-deep execution cap.

---

## 4. Byte examples

Canvas 100×60, a short cubic stroke, fictional logo work. Points are zigzag varints: values that fit in ±64 cost 1 B; ±8192 cost 2 B.

| drawing | N | typical point | bytes per point (x,y) | extra header | note |
|---|---:|---|---|---:|---|
| Icon on a 32×32 grid, no curves | 1 | (8, 8) | 2 × 1 B | 0 | unchanged |
| Same icon, no need for N | 8, if misused | (64, 64) | 2 × 1–2 B | 2 | do not set N if every point is already on the grid |
| Cursive wordmark on 100×60, control points on quarters | 4 | (50.25, 30.5) → (201, 122) | 2 × 2 B | 2 | many coarse points stay 1 B at N=4 (≤16.00 grid → ≤64) |
| Cursive wordmark, eighths | 8 | (50.125, 30.25) → (401, 242) | 2 × 2 B | 2 | a point that was (50, 30) = 2 B total becomes (400, 240) = 4 B total |
| Smooth logo on 200×120, N=16 | 16 | (100.5, 60.25) → (1608, 964) | 2 × 2 B | 2 | still under 16 384, so 2 B varints |

Worked comparison, one cubic segment with four distinct points that at N=1 sit on whole units and cost 1 B each axis (values 10..60):

- N=1: 4 × 2 B = **8 B** of coordinates, **0 B** header.
- N=8, same grid positions (exact multiples of 8): 4 × (2×2 B) = **16 B**, plus **2 B** `CDIV`, total **18 B**. That is the cost of keeping the option open on a drawing that did not need it; encoders MUST leave N=1 in that case.
- N=8, points moved onto eighths (a real cursive): the same 16 B of coordinates + 2 B, still cheap next to a palette or a gradient (`LINGRAD` is already several bytes plus stops).

`WIDTH` example: a 1-grid-unit stroke is `WIDTH 2` at N=1 (1 B) and `WIDTH 16` at N=8 (1 B, 16 < 128). `TSIZE 20` becomes `TSIZE 160` at N=8 (2 B instead of 1 B).

A 100×60 canvas at N=8 has an internal extent 800×480, well under 2²⁰. A 4 000×4 000 drawing at N=256 would be 1 024 000 on a side, at the SHOULD cap; larger combinations are rejected with the existing canvas-area notice.

---

## 5. Conformance vectors

Python and Rust MUST agree byte for byte and pixel for pixel at a stated output size. Suggested paths: `spec/vectors/cdiv/` and `conformance/valid/cdiv_*`, plus an invalid set.

| id | what it checks |
|---|---|
| `cdiv_absent` | no `CDIV`; N=1; bytes identical to today's 32×24 white canvas + black rectangle known-answer (`addenda.md` / REF known-answer stream). |
| `cdiv_n1_omitted` | encoder given N=1 writes **no** `CDIV` op. |
| `cdiv_n8_header` | `H` of 100×60 with `CDIV 8` costs exactly 2 extra bytes; a point packed as (400, 240) renders at grid (50, 30), matching an N=1 point (50, 30) at the same output pixel size. |
| `cdiv_width_tsize` | `WIDTH 16` and `TSIZE 160` at N=8 match `WIDTH 2` and `TSIZE 20` at N=1 visually. |
| `cdiv_shift` | N=8 and `SHIFT 3` compose; a documented nibble chain lands on the same grid points as the N=1 fixture. |
| `cdiv_use_lib` | standard-library symbol `USE 128, P, scale16` on an N=8 canvas has the same grid size as on N=1 (library coords × 8, then × scale16/16). |
| `cdiv_symdef_inherit` | an in-stream `SYMDEF` without its own `CDIV` is authored in N=8 units and places correctly. |
| `cdiv_child_inherit` | a child overlay with only palette ops in `H` is drawn in the parent's N; a child's `CDIV` is ignored; a `rect` selector is in the parent's 1/N units. |
| `cdiv_map_untouched` | a `MAPVIEW` + `GEOMARK` on an N=8 canvas keeps §15.8 default lat/lon units; only the frame origin and size use N. |
| `cdiv_setup_untouched` | a dimensioned model SETUP multiplier / precision is independent of canvas N. |
| `cdiv_old_decoder` | a decoder that does not know `CDIV` / the wrapping `XOPM` does not paint the `D` chunk; it shows the notice; it does not plot raw 1/N integers. |
| `cdiv_invalid_n` | N=0, N=257, and a `CDIV` inside a `D` chunk: notice, no draw of that chunk. |
| `cdiv_limit` | a canvas whose `W·N` exceeds 2²⁰ is accepted or refused per the SHOULD rule, with a vector for each side of the cap; `W·N` over 2³¹−1 is invalid. |

---

## 6. Consequences

- Cursive logos, script strokes and other fine artwork can keep a small integer canvas and pay 2 B plus slightly larger point varints only when they need sub-grid points.
- Ordinary cards, maps and templates stay at N=1 and do not grow.
- The same idea as SETUP and §15.8 is now available to every drawing, without a physical-size hint.
- Older decoders will not mis-render a fine drawing as a giant scribble; they skip the drawing and say why.
- ADR 0009 pixel and op caps stay the bound on renderer work.

---

## 7. Alternatives considered

- **Physical-size hint** ("1 unit = 0.1 mm") so prints come out at true size. Declined for now. Grid units plus output scaling already cover screen rendering at any pixel size. A later optional field can add it for print, maps and schematics without changing N.
- **Powers of 2 only.** Simpler, and they compose cleanly with `SHIFT` and with `WIDTH`'s half-unit. Rejected as a hard limit: any N in 1..256 is legal so a 1/10 or 1/12 grid (familiar from typographic or inch subdivisions) is possible. Encoders SHOULD still pick a power of 2.
- **Apply N only to path points, leave `WIDTH` / `TSIZE` in whole or half grid units.** Possible, but a cursive stroke then cannot specify a sub-grid pen width without a second mechanism. This ADR scales all linear canvas measures together.
- **Reuse `SHIFT` with a negative exponent.** `SHIFT` is a path-chain feature and does not affect absolute `P`, `WIDTH` or `TSIZE`. A header divisor is the right scope.
- **A flag bit on `W` or a packed field after `bg_paint`.** That would break every existing `H` chunk as soon as the new field was present, and it would cost bytes even to say N=1 if done naively. An omitted op is cleaner and matches §15.8.
- **Ignorable `XOP`.** Safer for old decoders in the sense that they would keep the picture, but the picture would be wrong (N times too large). Must-understand is the correct class.

---

## 8. Open questions for Matthew

1. **Allowed N.** Any integer 1..256 (recommended in this draft), or only powers of 2?
2. **Widths and text.** Should `WIDTH`, `TSIZE` and `DASH` use 1/N units (recommended, so a fine stroke can be a fraction of a grid unit), or stay in today's whole / half grid units?
3. **Library art on a fine canvas.** Confirm that N=1 standard-library symbols and compiled templates are multiplied by N when placed on an N>1 canvas (recommended), rather than requiring those libraries to be republished at each N.

---

## 9. Release notes line

The `H` chunk may carry an optional coordinate precision divisor N, so drawing coordinates are in 1/N grid units. N=1 is the default and costs no bytes; other values cost two or three bytes in a header op and are must-understand. Child drawings inherit the parent's divisor. A physical-size hint is not included in this version.
