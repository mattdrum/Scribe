# Opcodes

Part of the [[Home|SCRIBE 1.0 draft]]. [[File-Format]] [[Maps]] [[Schematics]] [[Audio]] [[Animation]] [[3D]]

## 5. Opcodes

| code | op | args | notes |
|---|---|---|---|
| 00 | NOP | | |
| 01 | END | | optional terminator |
| 10 | FILL | u paint | |
| 11 | STROKE | u paint | |
| 12 | WIDTH | u halfunits | |
| 13 | FONT | u id | standard Hershey font table, §6 |
| 14 | TSIZE | u cap height | |
| 15 | TALIGN | b | bits0-1: 0 left, 1 centre, 2 right; bits2-3: 0 baseline, 1 middle, 2 top |
| 16 | TCOLOR | u paint | text paint |
| 17 | CAPJOIN | b | bits0-1 cap (butt/round/square), bits2-3 join (miter/round/bevel) |
| 18 | DASH | u n, n×u | dash pattern in grid units; n=0 = solid |
| 19 | SHIFT | u s | chain deltas ×2^s (coarse grid for long freehand data) |
| 1A | ALPHA | b | multiplies the current opacity (0-255) |
| 1B | MARKERS | b start, b end, u size | line-end markers for stroked open shapes: 0 none, 1 arrow, 2 open arrow, 3 dot, 4 bar, 5 diamond |
| 1C | DASHOFF | u | dash phase |
| 03 | REQLIB | u id, u version, h4 hash | pins a library version (H chunk) |
| 04 | LAYER | b pass, b flags, str name | names a pass. flags: 1 hidden by default, 2 locked, 4 non-printing (H chunk) |
| 0E | XOP | u ext_id, bytes | ignorable extension op |
| 0F | XOPM | u ext_id, bytes | must-understand extension op |
| 20 | COLOR | u slot, b r, b g, b b | |
| 21 | COLORA | u slot, b r g b a | |
| 22 | LINGRAD | u slot, s x1 y1 x2 y2 (absolute), stops | |
| 23 | RADGRAD | u slot, s cx cy (absolute), u r, stops | |
| 24 | HATCH | u slot, b style, u spacing, u width/2, u fg, u bg | style 0 horizontal, 1 vertical, 2 /, 3 \\, 4 cross, 5 diagonal cross, 6 dots. Anchored to the canvas origin |
| 25 | PATTERN | u slot, u tw, u th, ops | tile drawn with ops, repeated; anchored to the canvas origin |
| 30 | MOVE | P | set the pen only |
| 31 | LINE | P | stroke from the pen to P |
| 32 | POLYLINE | L | from the pen through the points |
| 33 | POLYGON | L | closed; fill + stroke |
| 34 | RECT | P, u w, u h | P = top-left |
| 35 | RRECT | P, u w, u h, u r | rounded |
| 36 | CIRCLE | P, u r | |
| 37 | ELLIPSE | P, u rx, u ry | |
| 38 | ARC | P centre, u r, s start, s sweep | angles in 1/1024 turn; stroke only |
| 39 | PIE | same | filled wedge |
| 3A | CLIP | b flags | the current path (built with P_ ops) becomes a clip, intersected with the current clip, until POP. bit0 even-odd |
| 3B | CLIPRECT | P, u w, u h | |
| 40 | P_MOVE | P | path ops build a path that starts at the pen |
| 41 | P_LINE | P | |
| 42 | P_LINES | L | |
| 43 | P_CUBIC | C3 | |
| 44 | P_CUBICS | LC3 | |
| 45 | P_SCUBIC | S2 | smooth cubic (SVG S) |
| 46 | P_SCUBICS | LS2 | |
| 47 | P_QUAD | Q2 | |
| 48 | P_QUADS | LQ2 | |
| 49 | P_TQUAD | P | smooth quadratic (SVG T): control = reflection of the previous control |
| 4A | P_TQUADS | L | chain of T: **only end points are sent** (ideal for waves) |
| 4B | P_CATMULL | L | Catmull-Rom spline through the pen and all points, §7 |
| 4C | P_CATMULL_CL | L | closed Catmull-Rom loop (closes the subpath) |
| 4D | P_BSPLINE | L | uniform cubic B-spline, clamped (passes through the first and last points) |
| 4E | P_BSPLINE_CL | L | periodic closed B-spline (starts its own subpath) |
| 4F | P_CLOSE | | |
| 50 | P_END | b flags | draw the path: bit0 fill, bit1 stroke, bit2 even-odd |
| 60 | TEXT | P, str | Hershey text with the current font, size, alignment and paint |
| 61 | FIELD | P, u fid | like TEXT with the template field value (templates only) |
| 62 | TABLE | P, b flags, u ncols, u nrows, u rowh, ncols×u colw, cells | cell = `u h`: if h&1 it is a field ref `h>>1`; otherwise a UTF-8 string of length `h>>1`. flags: bit0 header row (shaded with the fill paint, bold), bit1 zebra rows. Grid lines use the stroke paint; text uses TCOLOR/TSIZE/FONT, left-aligned, padded 0.4×size and vertically centred. |
| 63 | TEXTPATH | b align, s offset, str | Hershey text along the current path (consumes it). align 0 start, 1 middle, 2 end; glyphs are centred on the path tangent and extend along the end tangents |
| 64 | QR | P, u module, b ecc, str | QR code generated at the receiver (ISO/IEC 18004, byte mode, smallest version, standard mask selection, ecc 0 L … 3 H), dark modules in FILL (black if none), white 4-module quiet zone |
| 65 | CHART | P, u w, u h, u dataset, b style | draws DATASET record `dataset`: 0 line, 1 bar, 2 scatter; +16 grid. Series colours are a fixed table |
| 66 | MAPVIEW | P, u w, u h, s lat0 lon0 lat1 lon1 (1e-5°), b proj, b basemap | opens a map frame (and clips to it). proj 0 equirectangular, 1 Web Mercator (the default of the builder), 2 azimuthal equidistant (§15.2). basemap bits0-3: 0 none, 1 raster tiles from the receiver's own basemap (its tile cache or a tile service its operator is licensed to use; the stream never names the service or carries pixels; drawn as **labelled placeholders** when the receiver has no tiles; a receiver MUST draw the source's attribution on the picture, see §15.10), 2 library 8 land; +16 graticule; +32 no frame |
| 67 | GEOPATH | b flags, GL | polyline/polygon in lat/lon inside the map frame; flags 1 closed, 2 fill |
| 68 | GEOMARK | s lat, s lon, u symbol, str label | |
| 69 | GROUNDTRACK | u orbit id, u start (unix minutes), u minutes, u step s | sub-satellite track of an ORBIT record, propagated with SGP4 at the receiver |
| 70 | PUSH | | |
| 71 | POP | | |
| 72 | TRANSLATE | s dx, s dy | |
| 73 | SCALE | s sx, s sy | 1/256 units |
| 74 | ROTATE | s a | 1/1024 turn |
| 75 | MATRIX | s a b c d (1/1024), s e f | full affine |
| 78 | SYMDEF | u id, u len, ops | body uses its own pen (starts at 0,0) and inherits the caller's state |
| 79 | USE | u id, P, u scale16 | draws a symbol at P, scaled by scale16/16. Ids ≥128 are the standard library |
| 7A | REPEAT | u n, s dx, s dy, s drot, ops | runs the body n times; copy i is drawn with `translate(i·dx, i·dy)·rotate(i·drot)` about the current origin, and its state is local |
| 80 | OBJ | u id, P pivot | starts an animatable object (wrap it in PUSH/POP) |
| 81 | OBJ_END | | |
| 82 | TIMELINE | u duration (10 ms ticks), b fps, b loop | |
| 83 | TRACK | u obj, b prop, b ease, u n, n×(u dt ticks, s dvalue) | keys are delta-coded |

Animation properties: 0 tx, 1 ty (grid units); 2 rotation (1/1024 turn); 3 scale (1/256);
4 opacity (0-255); 5 visible (0/1). Ease: 0 linear, 1 step (hold), 2 smoothstep. The object's
transform at time t is `T(pivot + (tx,ty)) · R(rot) · S(scale) · T(-pivot)`. Before the
first key a property holds the first value; after the last key it holds the last value.
**Cycle flag**: if bit 7 of the ease byte is set, then after the last key the track repeats
with period `t_last - t_first`. Rocking, blinking and spinning loops then cost 3-4 keys.
Sequences (slides, blinking, reveals) are `visible` tracks with step ease.

| C0-C8 | M3_* | | 3D, §13 |
| D0 | LINK | P, u w, u h, b action, str target | hot region: 0 URI, 1 go to page, 2 play audio clip, 3 toggle layer |
| D1 | IMAGE | P, u w, u h, b codec, bytes | raster escape hatch: 1 PNG, 2 JPEG, 3 WebP, 4 AVIF |
| F0-FF | PRIV_xx | bytes | private/experimental, skippable |

Animation properties 6, 7 and 8 (rx, ry, rz in 1/1024 turn) rotate the 3D content drawn
inside the object.

## 7. Curve definitions (normative)

Let `P0` be the current point and `p1..pn` the listed points.

* **Catmull-Rom** (uniform, tension ½), through `K = [P0, p1, ..., pn]`. Segment i goes from
  `K[i]` to `K[i+1]` as a cubic with `c1 = K[i] + (K[i+1]-K[i-1])/6` and
  `c2 = K[i+1] - (K[i+2]-K[i])/6`. Open: `K[-1] := K[0]`, `K[n+1] := K[n]`. Closed: indices
  wrap and the loop returns to P0.
* **B-spline** (uniform cubic) with control points `Q = [P0, p1, ..., pn]`. Open: pad as
  `[Q0, Q0, Q..., Qn, Qn]` (clamped), so the curve starts at P0 and ends at pn.
  Closed: periodic. Each window `b0..b3` is the Bézier with
  `P0=(b0+4b1+b2)/6, C1=(2b1+b2)/3, C2=(b1+2b2)/3, P3=(b1+4b2+b3)/6`.
* Arcs and ellipses may be drawn as true conics or as 4-segment cubic approximations
  (k = 0.5523). The difference is below 0.03% of the radius.

## 8. Choosing a curve form (encoder guidance, from measurements)

* Freehand or traced organic shapes: **P_CATMULL**, about 2 bytes per knot.
* Repeating waves and scallops: **P_TQUADS** (1 byte per half period with nibbles).
* Hand-designed smooth shapes in an editor: **P_BSPLINE** (control polygon UI) or S-chains.
* Exact SVG import: explicit/smooth cubics. The SVG compiler detects runs of cubics that are
  exactly Catmull-Rom (±1 unit) and re-emits them as P_CATMULL.
* Dense tablet strokes: P_LINES. Nibble mode gives 1 byte per point automatically.

## 9. Other commands, and what is core vs extension

Rule for the frozen core: a feature goes in the core if (a) many kinds of picture need it,
(b) a receiver can implement it in well under a day, deterministically, with no large data or
external service, and (c) leaving it out would force senders to fall back to rasters. Anything
else is an extension or a library, so the core never needs a breaking change.

| feature | ops | core / ext | why |
|---|---|---|---|
| clip | CLIP, CLIPRECT | core | needed for maps, frames and insets; cheap with any 2D library |
| soft/alpha mask | - | **extension** (reserved id 1) | needs offscreen compositing; rare in radio pictures |
| hatch / tile pattern | HATCH, PATTERN | core | maps, schematics, forms (shaded areas) with no raster |
| dash, dash offset | DASH, DASHOFF | core | |
| arrow markers | MARKERS | core | diagrams are full of arrows; saves 10-20 bytes per arrow |
| text on path | TEXTPATH | core | map labels on roads and rivers, QSL lettering |
| layers | D-chunk passes + LAYER names/flags | core | editor layers map one-to-one; hidden construction layers |
| opacity | ALPHA, COLORA, object opacity track | core | |
| instancing / repeat | USE, REPEAT, M3_REPEAT, audio PATDEF/PLAY | core | fences, dial ticks, lattice sections, drum loops |
| interactive regions | LINK (URI / page / play audio / toggle layer) | core, ignorable cap | needed for multipage forms and QSL links; a still-image receiver ignores it |
| multipage | G chunk | core | forms with continuation pages, slide decks |
| raster escape hatch | IMAGE (PNG/JPEG/WebP/AVIF) | core, cap 128 | a photo inset must stay possible; the cap bit tells a vector-only receiver in advance |
| QR code | QR | core | 30 bytes vs ~200 for the smallest PNG; regenerated exactly by any QR library |
| charts | DATASET record + CHART | core | telemetry, SWR sweeps, propagation plots |
| maps | MAPVIEW, GEOPATH, GEOMARK | core (cap 64) | EMCOMM; the basemap is a *library* or the receiver's own tile cache, never sent |
| orbit ground track | ORBIT record + GROUNDTRACK | core (cap 64) | SGP4 is public, deterministic and small |
| schematic symbols | library 5 (ids 256+) | library | grows by versions without touching the grammar |
| Unicode text | tstr (UTF-8) | core | Hershey glyphs where they exist; other characters are drawn with any receiver font at the same cap height (shape not normative) |
| signatures | SIG / HASH records | core, ignorable | authentication, not encryption (Part 97.113 allows it; the content stays readable) |
| gradient meshes, filters, blur, embedded fonts | - | extension | heavy, rarely needed |

Extracted from `scribe.scribe.format.OPS` and `register_ops`. Semantics are in
the core specification. A field of `!` is a length-prefixed body (`u len`, then
`len` bytes) registered by maps or schematics. `PRIV_xx` is always a `bytes` value
(`u n`, then `n` bytes) so any decoder can skip it.

| Code | Name | Fields |
|---|---|---|
| `0x00` | `NOP` | `—` |
| `0x01` | `END` | `—` |
| `0x03` | `REQLIB` | `u u h4` |
| `0x04` | `LAYER` | `b b str` |
| `0x0E` | `XOP` | `u bytes` |
| `0x0F` | `XOPM` | `u bytes` |
| `0x10` | `FILL` | `u` |
| `0x11` | `STROKE` | `u` |
| `0x12` | `WIDTH` | `u` |
| `0x13` | `FONT` | `u` |
| `0x14` | `TSIZE` | `u` |
| `0x15` | `TALIGN` | `b` |
| `0x16` | `TCOLOR` | `u` |
| `0x17` | `CAPJOIN` | `b` |
| `0x18` | `DASH` | `ulist` |
| `0x19` | `SHIFT` | `u` |
| `0x1A` | `ALPHA` | `b` |
| `0x1B` | `MARKERS` | `b b u` |
| `0x1C` | `DASHOFF` | `u` |
| `0x20` | `COLOR` | `u b b b` |
| `0x21` | `COLORA` | `u b b b b` |
| `0x22` | `LINGRAD` | `u s s s s stops` |
| `0x23` | `RADGRAD` | `u s s u stops` |
| `0x24` | `HATCH` | `u b u u u u` |
| `0x25` | `PATTERN` | `u u u ops` |
| `0x30` | `MOVE` | `P` |
| `0x31` | `LINE` | `P` |
| `0x32` | `POLYLINE` | `L` |
| `0x33` | `POLYGON` | `L` |
| `0x34` | `RECT` | `P u u` |
| `0x35` | `RRECT` | `P u u u` |
| `0x36` | `CIRCLE` | `P u` |
| `0x37` | `ELLIPSE` | `P u u` |
| `0x38` | `ARC` | `P u s s` |
| `0x39` | `PIE` | `P u s s` |
| `0x3A` | `CLIP` | `b` |
| `0x3B` | `CLIPRECT` | `P u u` |
| `0x40` | `P_MOVE` | `P` |
| `0x41` | `P_LINE` | `P` |
| `0x42` | `P_LINES` | `L` |
| `0x43` | `P_CUBIC` | `C3` |
| `0x44` | `P_CUBICS` | `LC3` |
| `0x45` | `P_SCUBIC` | `S2` |
| `0x46` | `P_SCUBICS` | `LS2` |
| `0x47` | `P_QUAD` | `Q2` |
| `0x48` | `P_QUADS` | `LQ2` |
| `0x49` | `P_TQUAD` | `P` |
| `0x4A` | `P_TQUADS` | `L` |
| `0x4B` | `P_CATMULL` | `L` |
| `0x4C` | `P_CATMULL_CL` | `L` |
| `0x4D` | `P_BSPLINE` | `L` |
| `0x4E` | `P_BSPLINE_CL` | `L` |
| `0x4F` | `P_CLOSE` | `—` |
| `0x50` | `P_END` | `b` |
| `0x60` | `TEXT` | `P str` |
| `0x61` | `FIELD` | `P u` |
| `0x62` | `TABLE` | `P TBL` |
| `0x63` | `TEXTPATH` | `b s str` |
| `0x64` | `QR` | `P u b str` |
| `0x65` | `CHART` | `P u u u b` |
| `0x66` | `MAPVIEW` | `P u u s s s s b b` |
| `0x67` | `GEOPATH` | `b GL` |
| `0x68` | `GEOMARK` | `s s u str` |
| `0x69` | `GROUNDTRACK` | `u u u u` |
| `0x70` | `PUSH` | `—` |
| `0x71` | `POP` | `—` |
| `0x72` | `TRANSLATE` | `s s` |
| `0x73` | `SCALE` | `s s` |
| `0x74` | `ROTATE` | `s` |
| `0x75` | `MATRIX` | `s s s s s s` |
| `0x78` | `SYMDEF` | `u ops` |
| `0x79` | `USE` | `u P u` |
| `0x7A` | `REPEAT` | `u s s s ops` |
| `0x80` | `OBJ` | `u P` |
| `0x81` | `OBJ_END` | `—` |
| `0x82` | `TIMELINE` | `u b b` |
| `0x83` | `TRACK` | `u b b keys` |
| `0x90` | `TEMPO` | `u` |
| `0x91` | `TPQ` | `u` |
| `0x92` | `PROGRAM` | `b u` |
| `0x93` | `NOTES` | `b NOTES` |
| `0x94` | `CW` | `u u u b str` |
| `0x95` | `TONE` | `u u u b b` |
| `0x96` | `CHIRP` | `u u u u b` |
| `0x97` | `WAIT` | `u` |
| `0x98` | `START` | `u` |
| `0x99` | `START_KEY` | `u b u` |
| `0x9A` | `VOLUME` | `b` |
| `0x9B` | `PATDEF` | `u b NOTES` |
| `0x9C` | `PLAY` | `u u u u` |
| `0xA0` | `META` | `kv` |
| `0xA1` | `GEO` | `u s s kv` |
| `0xA2` | `GRID` | `u b` |
| `0xA3` | `APRS` | `s s b b kv` |
| `0xA4` | `VCARD` | `kv` |
| `0xA5` | `QSO` | `kv` |
| `0xA6` | `SCHED` | `u u rows` |
| `0xA7` | `DATASET` | `u kv SER` |
| `0xA8` | `ORBIT` | `u u u u u u u u u u s s s s s u str str` |
| `0xA9` | `HASH` | `b u bytes` |
| `0xAA` | `SIG` | `b str bytes bytes` |
| `0xC0` | `M3_LATHE` | `u u b u PL` |
| `0xC1` | `M3_EXTRUDE` | `u u b u PL` |
| `0xC2` | `M3_MESH` | `u u P3L FL` |
| `0xC3` | `M3_WIRE` | `u u u P3LL` |
| `0xC4` | `M3_PLACE` | `u u s s s s s s u u u` |
| `0xC5` | `M3_REPEAT` | `u u u s s s s s s u` |
| `0xC6` | `M3_CAMERA` | `s s u b` |
| `0xC7` | `M3_LIGHT` | `s s b` |
| `0xC8` | `M3_DRAW` | `u P u b` |
| `0xD0` | `LINK` | `P u u b str` |
| `0xD1` | `IMAGE` | `P u u b bytes` |
| `0xF0` | `PRIV_F0` | `bytes` |
| `0xF1` | `PRIV_F1` | `bytes` |
| `0xF2` | `PRIV_F2` | `bytes` |
| `0xF3` | `PRIV_F3` | `bytes` |
| `0xF4` | `PRIV_F4` | `bytes` |
| `0xF5` | `PRIV_F5` | `bytes` |
| `0xF6` | `PRIV_F6` | `bytes` |
| `0xF7` | `PRIV_F7` | `bytes` |
| `0xF8` | `PRIV_F8` | `bytes` |
| `0xF9` | `PRIV_F9` | `bytes` |
| `0xFA` | `PRIV_FA` | `bytes` |
| `0xFB` | `PRIV_FB` | `bytes` |
| `0xFC` | `PRIV_FC` | `bytes` |
| `0xFD` | `PRIV_FD` | `bytes` |
| `0xFE` | `PRIV_FE` | `bytes` |
| `0xFF` | `PRIV_FF` | `bytes` |
| `0xAB` | `WPT` | `!` |
| `0xAC` | `ROUTE` | `!` |
| `0xAD` | `GTRACK` | `!` |
| `0xAE` | `AREA` | `!` |
| `0xB0` | `MOPT` | `!` |
| `0xB1` | `MWPT` | `!` |
| `0xB2` | `MROUTE` | `!` |
| `0xB3` | `MTRACK` | `!` |
| `0xB4` | `MAREA` | `!` |
| `0xB5` | `MRINGS` | `!` |
| `0xB6` | `MLINE` | `!` |
| `0xB7` | `MRAY` | `!` |
| `0xB8` | `MGRID` | `!` |
| `0xB9` | `MSCALE` | `!` |
| `0xBA` | `MNORTH` | `!` |
| `0xBB` | `MLEGEND` | `!` |
| `0xBC` | `MCOORD` | `!` |
| `0xBE` | `MDECL` | `!` |
| `0xBF` | `MLAYER` | `!` |
| `0xBD` | `MTEXT` | `!` |
| `0x6A` | `SCHEM` | `!` |

149 opcodes, including the 16 private codes `0xF0`–`0xFF`.
