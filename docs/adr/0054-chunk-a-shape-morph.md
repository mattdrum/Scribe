# 0054. Chunk A shape, paint and transform morphing

**Status:** Proposed (implementation on this branch for Matthew's review)
**Spec:** §5 animation (`OBJ`, `TIMELINE`, `TRACK`), new Chunk `A` ops `MORPH` (`0x84`) and `PMORPH` (`0x85`)
**Related:** ADR 0009 (render limits), ADR 0010 (alpha compatibility freeze), ADR 0016 (property 9 `dash-phase`), ADR 0053 (properties 9–10 reservations and unknown-property skip)
**Does not change:** existing cards, the 1 281 template slot budgets, or Lite/static receivers that skip Chunk `A`.

All example callsigns are fictional or the public W1AW / K2XYZ / FN31pr set.

---

## 1. Context

Matthew asked that most geometric shapes be morphable in animation, so a card can carry a continuous SDR spectrum curve, a flexing waveform, or a perspective-foreshortened lighthouse beam with a few dozen extra bytes. He later asked that the design be comprehensive and future-proof before the V1 freeze, including colour and gradient morphing.

Chunk `A` already holds `TIMELINE` and `TRACK`. Static and Lite receivers ignore the whole chunk and draw the base picture. Animation is capability bit 4 (must-understand): a receiver that claims animation must parse every animation opcode it is given. Opcode `0x84` was free in `format.py` and in the V1 opcode table. `0x85` was free as well.

Property 9 is already live as `dash-phase` in both the Python and Rust renderers (ADR 0016). ADR 0053 reserved property 9 for colour and 10 for path reveal, and the alpha freeze draws those two properties as the static picture. This ADR keeps the live property 9 meaning (`dash-phase`) and leaves property 10 reserved. Colour and gradient morphing use new property ids so the freeze vectors stay valid.

## 2. Decision

1. **`MORPH` (`0x84`)** attaches 1..N target geometries to one `OBJ`. Targets are signed deltas from the base shape in the matching `OBJ` (later targets are deltas from the previous target).
2. **`PMORPH` (`0x85`)** attaches fill or stroke paint-ref targets. Colour ids interpolate in RGBA. Matching `LINGRAD`/`RADGRAD` pairs interpolate endpoints or centre/radius, stop offsets and stop colours.
3. **`TRACK` properties** drive the blends and the new 2D transforms. Unknown property ids keep the counted key grammar and have no visual effect, so later v1.x tracks still play known tracks on the same `OBJ`.
4. A topology or paint mismatch draws the base shape or authored paint and records a notice. Limits follow ADR 0009: exceeding a morph budget keeps the base drawing.

## 3. Wire encoding

Both ops are length-prefixed (`code u len body`), matching other post-prototype ops, so a later grammar can skip a body it cannot parse.

### 3.1 `MORPH`

```
u obj_id
b kind
u n_targets          # 1..16
n_targets × (
    u n_values
    n_values × s delta
)
```

| kind | base figure | values |
|---:|---|---|
| 0 | `LINE` (optional leading `MOVE`) | x0 y0 x1 y1 |
| 1 | `RECT` | x y w h |
| 2 | `RRECT` | x y w h radius |
| 3 | `CIRCLE` | x y r |
| 4 | `ELLIPSE` | x y rx ry |
| 5 | `POLYLINE` | every vertex, including the `MOVE` start |
| 6 | `POLYGON` | every vertex, including the `MOVE` start |
| 7 | path | every coordinate of `P_MOVE`/`P_LINE`/`P_LINES`/`P_CUBIC`/`P_CUBICS`/`P_SCUBIC`/`P_SCUBICS`/`P_QUAD`/`P_QUADS`/`P_TQUAD`/`P_TQUADS`/`P_CATMULL`/`P_CATMULL_CL`/`P_BSPLINE`/`P_BSPLINE_CL`; `P_CLOSE` adds no values |
| 8 | `ARC` | x y r start sweep |
| 9 | `PIE` | x y r start sweep |

The first target's deltas are measured from the base. Each later target is measured from the previous reconstructed target. Same command sequence and same vertex counts are required. A mismatch is not a stream error.

### 3.2 `PMORPH`

```
u obj_id
b channel            # 0 fill, 1 stroke
u n_targets          # 1..16
n_targets × u paint  # §2 paint reference
```

Paint 0 is "none". A colour target names a `COLOR`/`COLORA` slot. A gradient target names a `LINGRAD` or `RADGRAD` slot of the same type and stop count as the other end of the blend.

### 3.3 0.2 numbering

Grammar 2 maps alpha `0x84`/`0x85` to the free 0.2 codes `0x86`/`0x87` in the animation family.

## 4. TRACK properties

Every property keeps the existing `83, u obj, b prop, b ease, u n, n×(u dt, s dv)` grammar, easing and cycle bit.

| id | name | unit | default |
|---:|---|---|---|
| 0–8 | tx, ty, rot, scale, opacity, visible, rx, ry, rz | existing §5 | existing |
| 9 | dash-phase | 1/8 unit (or cycle) | none (ADR 0016; live) |
| 10 | path reveal | 0–255 | reserved; alpha static fallback (ADR 0053) |
| 11 | morph | 256 = one target step | 0 = base |
| 12 | scale_x | 1/256 | 256 |
| 13 | scale_y | 1/256 | 256 |
| 14 | skew_x | 1/1024 turn | 0 |
| 15 | skew_y | 1/1024 turn | 0 |
| 16 | stroke_width | half grid units | authored `WIDTH` |
| 17 | fill_morph | 256 = one paint step | 0 = authored fill |
| 18 | stroke_morph | 256 = one paint step | 0 = authored stroke |
| 19–255 | unassigned | counted keys | no visual effect |

`morph` value 0 draws the base, 256 draws target 1, 512 draws target 2. Intermediate values lerp the two neighbouring shapes. A cyclic track wraps time; ping-pong is authored as keys `0 → n×256 → 0`.

`scale_x` / `scale_y` compose with uniform `scale` about the `OBJ` pivot. Skew uses the same turn unit as rotation.

### 4.1 Colour and gradient morph

At blend `u` between paint refs A and B:

- two colours: interpolate premultiplied-ready RGBA channels
- two `LINGRAD`s with the same stop count: interpolate `(x1,y1,x2,y2)`, each stop offset, and each resolved stop colour
- two `RADGRAD`s with the same stop count: interpolate `(cx,cy,r)`, offsets and stop colours
- any other pair (colour vs gradient, `LINGRAD` vs `RADGRAD`, different stop counts, hatch, pattern): step at `u < ½` and keep a notice

Fill and stroke morph independently.

## 5. Playback and fallback

- Lite and static receivers skip Chunk `A` and draw the base `OBJ`.
- A receiver that implements animation and this ADR interpolates at time `t`.
- Unknown `TRACK` property: consume the counted keys, leave other tracks on that `OBJ` running, draw the rest of the card.
- Morph mismatch, missing `OBJ`, or a morph over the limits: draw the base shape and note it.
- Paint mismatch: keep the authored paint and note it.
- Property 10 remains the ADR 0053 static fallback in this alpha.

Object transform order: translate to pivot, rotate, skew, non-uniform scale, translate back.

## 6. Limits

| limit | value |
|---|---|
| morph targets per `MORPH` | 16 |
| paint targets per `PMORPH` | 16 |
| points in one morph figure | 4 096 |
| `MORPH` records per stream | 64 |
| animated vertices per frame | 50 000 (ADR 0016) |

These sit inside the existing 5 000 000-step and 100 000-shape budgets.

## 7. Forward compatibility

Unknown property ids already use a counted grammar. This ADR makes that rule explicit for 11–18 and for any later id: skip the keys, keep playing known tracks, do not reject the stream. A v1.0 animation receiver that does not know `0x84`/`0x85` still treats an unknown V1 opcode as invalid; senders that need those older animation receivers omit `MORPH`/`PMORPH`. Lite and static receivers never see Chunk `A`.

## 8. Cross-platform parity

| reader | decode `MORPH`/`PMORPH` | morph / paint / scale_x / skew playback |
|---|---|---|
| Python reference (`scribe/`) | yes | yes |
| Rust core / browser WASM | yes (streams stay valid) | base shape and authored paint; dash-phase already live |
| JS editor timeline | existing tracks 0–5 | new properties are stored; preview uses the WASM viewer |

Shared vectors: `spec/vectors` morph cards and `scribe/tests/test_morph.py`. The freeze animation cards (`conformance/freeze/animation-tracks.json`) stay on properties 0, 1, 9 and 10 and keep their static frames.

## 9. Consequences

Cards can morph spectrum polylines, spline waveforms, rectangles, rounded corners, ellipses, paths, colours and gradients without repeating the base geometry. Existing cards do not grow. The template slot budget is unchanged.

## 10. Release notes line

Animation can morph most shapes, colours and gradients: Chunk A `MORPH` (`0x84`) stores compact target geometry for lines, rectangles, rounded rectangles, circles, ellipses, polylines, polygons and paths, and `PMORPH` (`0x85`) morphs fill and stroke paints, including matching linear and radial gradients. New tracks cover morph, independent `scale_x`/`scale_y`, skew, stroke width, fill morph and stroke morph. Dash-phase remains property 9. Unknown track properties are skipped. Static receivers still draw the base picture.
