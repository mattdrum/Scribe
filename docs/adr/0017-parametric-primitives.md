# 0017. Parametric primitives: charts, built-in drawing widgets, vector textures, units, emoji, stickers, math, diagrams and accessibility

**Status:** Accepted for implementation (Matthew, 2026-12-04)

**Library renumbering (7 Dec 2026, PM decision on PR #161):** outline fonts keep **library 11** (0.2 numbering plan). In this ADR the **stickers** library moves from 11 to **12**, and the **math** library (`math-glyphs-v1`) moves from 12 to **16**. 13 is FLAG, 14 tunes and 15 the 3D object library. Docs-only change: the reference data files under `spec/parametric/reference/` are not edited here.
**Spec:** §5 `CHART` (op `65`, spec lines 420 and 1246), §12 `A7 DATASET` (line 622), §15.3 map furniture (`B8`–`BE`, lines 839–845), §9 core/extension table, new ops `26 TEXTURE`, `1E TFX`, `6B CHARTX`, `6C PRIM`, `6D MATH`, `6E DIAGRAM`, `6F ALT`, new §35 (charts), §36 (primitives), §37 (textures), §38 (math), §39 (diagrams), §40 (accessibility)
**Related:** ADR 0009 (decoder limits), ADR 0010 (alpha bytes keep decoding), ADR 0013 (types, slots, themes, registry namespaces; **PR #43 is already merged on `main` at `723c005`**, so the keyed encoding and the budget gate are live), ADR 0014 (logbook tables, `LOGREC` `AB`, `LOGBATCH` `AC`), ADR 0015 (`CDIV` op `05`), ADR 0016 (`SSTYLE` `06`, `LSTYLE` `07`; line types, flow, glow)
**Does not change:** shipped card artwork, the compiled v1 template pack, `quill/`. Does **not** redefine any line style: grid lines, series lines, leaders and borders use ADR 0016 ids.

All example data is fictional or a famous public call: W1AW, N0CALL, K4XYZ, US-0000, FN31, Riverbend. No personal station data is used.

**Guiding principle (Matthew): send parameters, not pictures.** Anything common becomes a built-in the receiver generates. The sender names it, tweaks a few numbers, and defaults cost 0 B. Rules that apply to every feature below:

1. **0 B when unused.** No existing stream, card, vector or TPLREF grows by one byte. CI compares against `8baf77d` and the PR #43 budgets (ADR 0013 §4.5).
2. **Defaults cost 0 B.** Every optional field sits behind a presence mask (the ADR 0013 and ADR 0016 pattern). A mask bit that is not set costs nothing.
3. **Static by default.** Motion is opt-in, with an explicit **signed speed** (sign = direction, 0 = still). A still frame is always phase 0.
4. **Unknown things fall back gracefully.** An unknown id draws a defined, simpler thing and never rejects the stream.
5. **Honest cost.** The marginal cost of a repeated *id* is about 1 B. A standalone new op also carries its op byte and length byte, so the real floor for a placed widget is about 7–9 B (§B.2). That is still 10–100 times smaller than the point-by-point drawing it replaces (measured, §A.10).

---

## 1. Context and problem

**What the format already has** (verified against `spec/scribe-1.0.md` at `723c005`):

| area | exists | where |
|---|---|---|
| chart | one `CHART` op: `P, u w, u h, u dataset, b style`; style 0 line, 1 bar, 2 scatter, +16 grid; "Series colours are a fixed table" | line 420; §18 line 1246 says pie and sparkline are "ordinary drawing" |
| chart data | `A7 DATASET`: `u id, kv, SER`; kv keys `TITLE, XLABEL, YLABEL s, X0, DX, YEXP, UNIT s, XEXP`; `SER` = `u n, n × (str name, slist values)` | line 622, `SER` line 61 |
| map furniture | `MSCALE` B9, `MNORTH` BA, `MDECL` BE, `MGRID` B8 (kind 1 = Maidenhead), `MLEGEND` BB, `MCOORD` BC, `MRINGS` B5 | lines 836–845, **map frames only** |
| fills | `HATCH` (op 24: 7 styles) and `PATTERN` (op 25: a tile drawn with ops) | lines 384–385 |
| text | `TEXT` (Hershey, stroked glyphs), `TEXTPATH` (along a path), `TABLE`, `FIELD` | lines 417–418, 353–354 |
| codes | `QR` (byte mode, ECC L–H) | line 419 |
| symbols | library 2 (ids 128–143, 16 symbols), library 5/9 (schematics, 145 types), library 10 (map symbols, 49 of ids 512–639 defined) | §6, §16.5, §15.4 |

**What is missing.**

- **Charts are basic.** There are no axes controls, tick marks, log scales, titles, axis labels, legends, number formats, category labels, pie, area, histogram, box, radar, heatmap, Smith or polar charts. A chart of QSOs by band cannot even label its bars: `DATASET` has no category labels, so the band names are hand-drawn `TEXT`.
- **Common furniture is hand-drawn.** Compass roses, meters, clock faces, graph paper, callouts and badges are point-by-point `REPEAT`/`TEXT`/arc ops (measured in §B).
- **Surfaces are flat.** There is no way to say "wood grain" or "brick" without a hand-built `PATTERN` tile, and no pattern can be rotated, seeded, scaled to the canvas, or tinted.

Matthew's direction (t228–t238): Excel-style chart types with titles, labels, data formats, standard templates, log scales, tick marks and logbook charts; then a format-wide audit for things that should be parametric; then a large library of vector textures.

---

## 2. Decision summary

1. **A new extended chart op `6B CHARTX`**, driven by a **chart template id** (registry, 1 B) plus data. Everything else is a presence-masked field: kind, axes, ticks, grids, titles, legend, data labels, series overrides, marks, color map, polar/Smith parameters, motion. Classic `CHART` (`65`) is unchanged and stays the encoding for plain line, bar and scatter charts (rule 1: no growth, and old decoders keep drawing them).
2. **Axes** are linear, log10 or log2 on either axis (semi-log and log-log are just the two settings), with major and minor ticks by auto, count or step, decade ticks on log axes, gridlines styled by ADR 0016 ids, and titles. **Display formats** reuse the ADR 0013 slot types (`utc`, `date`, `freq`, `band`, `rst`, `snr`, `grid`, `latlon`, `percent` …) plus decimals, SI prefixes and units. All formatting is **integer arithmetic** so every decoder prints the same text.
3. **Chart kinds:** line, column/bar (clustered, stacked, 100 %), area, scatter, bubble, pie, donut, histogram, box plot, radar, polar, waterfall (bridge), heatmap, sparkline, combo/dual-axis, spectrogram, and Smith. Radio templates (SWR sweep, impedance sweep, antenna pattern, propagation heatmap, solar flux, contest rate and more) are **registry rows**.
4. **Logbook charts** are templates whose data is a **query over the ADR 0014 tables** (`template id + filter`). The query runs on the **sender's** logbook. On air the chart carries the **computed** `DATASET` (tens of bytes), never the query, so a receiver never needs your log. The query may ride along as display-only provenance (off by default, 0 B).
5. **One generic widget op `6C PRIM`** (id from a `kind` registry, presence-masked params) covers scale bar, north arrow, compass rose, graticule, gauges and meters, clock faces, Maidenhead matrix, weather symbols and station plots, callouts, badges, barcodes and more (§B). A sticky text-effects state op `1E TFX` adds outline, shadow, halo and letter spacing.
6. **A vector texture library** (§C): procedural fills defined by `26 TEXTURE` (a paint slot, like `HATCH`), built from **six generator families** and about **100 named presets** (1 B id), in a **core tier** (ids 1–63, must render) and an **extended tier** (64–127, may fall back to a flat average colour). Deterministic integer algorithms, a flat-average fallback, seed/scale/angle/density parameters, use on any fill or stroke, optional gradient tint/mask, optional signed-speed motion, and hard render-cost limits for low-power decoders.
7. **Shipping rule.** All new ops are **length-prefixed** (required of every post-v1 opcode), are used only when needed, and ride the shared **core-version-2 gate** already proposed by ADRs 0015 and 0016. A stream that uses none of them stays v1 and byte-identical. **No new capability bit** (same reasoning as ADR 0015 §3: a low must-understand bit grows every header, a high advisory bit is skipped, which is the wrong failure).
8. **Scientific units, time zones and localization** (§D): a 1-byte **unit registry** (ids 1–25 frozen from §A.5, 26–89 new: SI base and derived, imperial, aviation, maritime, radiation, light, radio levels) with **exact rational conversion tables**; the wire stays canonical and the **receiver** renders in the viewer's unit system (metric, US, aviation, maritime), number format, date order and 12/24 h, with prefix auto-scaling and a **per-field lock**. **Times are UTC on the wire and localize to the viewer's zone unless the sender tagged a zone or locked them**; **wavelength (the 20 m band, a λ field) never converts and frequency never becomes wavelength**; and **whenever anything was converted the viewer must show an indicator and offer "show original"** (whole card, per field where practical), the original always being recoverable from the wire (§D.15). **0 B** for the default unit of a typed slot, 1 B in a drawing op, 5 B (+2 each) to qualify a slot or a zone on a card. Extends ADR 0013 switches 11–12 and reserves 13–17 and header key 8.
9. **Emoji and Unicode text** (§E): emoji stay **plain Unicode (UTF-8)** on the wire, named by **CLDR short names** in the editor picker; the receiver draws them with an **existing open-licensed set**, **Noto Emoji** (SIL OFL 1.1; color and monochrome outline fonts) as the reference and **OpenMoji** (CC BY-SA 4.0) as the alternative, **not with art of our own** (the artwork already drawn is kept as the stickers of item 11); render order **reference set → system font → hex box**; a **lexicon shortcut costs 1 B** (the 15 commonest) **or 2 B** for a 193-row table of standard sequences; **no ZWJ composites** (every ZWJ sequence decomposes into its parts) and skin tones only where the set draws them; small receivers carry a **55 KB monochrome subset** (98 KB as TTF) or nothing; default colors stay (the monochrome variant is drawn in ink); must-render Hershey tiers. **No GIF or raster**; an editor may convert simple GIFs to vector animation. **0 B on air** for any picture.
10. **Opcodes used** (free slots checked against `appendix-opcodes.md` and ADRs 0014–0016): `26` TEXTURE, `1E` TFX, `6B` CHARTX, `6C` PRIM, **`6D` MATH, `6E` DIAGRAM, `6F` ALT**. Taken elsewhere: `05` CDIV, `06` SSTYLE, `07` LSTYLE, `AB` LOGREC, `AC` LOGBATCH.
11. **SCRIBE stickers** (§F): the custom vector artwork is **kept as its own built-in symbol library**, not as emoji: **library 12 `stickers`, 193 original vector pictures** (core 64, extended 129) with **their own symbol ids 1024–1216** (2 B in a `USE`, a `PRIM badge` icon, an image slot or a line-style repeat unit); **recolorable** (id + 512 draws one ink over the paper from the current stroke color; mono, print and e-ink themes tint automatically) and **skin-tone ids** 1280–1369; **fallback to the equivalent Unicode emoji** (drawn by §E), else a **labelled box with the id**; **original work under the project license (Apache-2.0)**; an optional **switch 19 `emoji art`** (off by default) draws Unicode emoji with the stickers when one matches. 12.6 KB (core 3.9 KB) in the receiver, **0 B on air** besides the id.
12. **Math notation** (§G): **full equation rendering** as a **compact prefix token tree** (`MATH`, op `6D`; one byte per symbol or structure): fractions, n-th roots, super- and subscripts, big operators with limits (sum, product, integral, contour and multiple integrals, unions), named functions, accents (17), stretchy delimiters (14), matrices and determinants, cases, **aligned multi-line equations with numbering**, the full Greek alphabet and about 110 operators, relations and arrows (**library 16 `math-glyphs-v1`**, 3.9 KB in the receiver, drawn in Hershey style). Layout is an **exact integer TeX-style box model** with fixed constants (atom-class spacing table, scripts, fractions, radicals, delimiters, tables) so every decoder draws the same strokes (235 vectors). **Units integrate with §D**: a `QTY` token converts for the viewer with the indicator and Show original; the lock bit keeps the written unit. **LaTeX import and export** for the subset that maps 1:1 (all 235 vectors round-trip). Fallback is **plain linear text** generated from the tree; spoken text for screen readers. Measured: the four radio formulas cost **112 B** as `MATH` ops against 196 B as LaTeX, 133 B as plain `TEXT` ops and 2 902 B as hand-drawn strokes; Maxwell's four numbered equations 86 B against 242 B (LaTeX) and 2 344 B (strokes). **0 B when unused.**
13. **Diagrams and flowcharts** (§H): **`DIAGRAM`, op `6E`**: nodes (32 shapes: flowchart, ICS, radio and antenna symbols, or any `PRIM` kind or sticker) and edges (ADR 0016 line styles and markers, text labels); **the receiver lays the graph out** with exactly specified integer algorithms: **layered (Sugiyama) top-down, left-right, bottom-up, right-left**, tree, grid, circle and explicit positions, with deterministic cycle removal, longest-path layers, 8 barycentre sweeps and a pool-adjacent-violators coordinate fit (34 layout vectors, 5 PAV vectors). **Six templates** (flowchart, ICS org chart, net topology, station block diagram, signal chain, state machine) are 1 B. Measured: the six examples cost **1 123 B** against 2 265 B as a text list and 3 777 B hand-drawn (2–5 × smaller; label text dominates). Fallback is a **node and edge list as text**. **0 B when unused.**
14. **Accessibility** (§I): an optional **`ALT` op `6F`** (alt text for any drawing, group or chart, a role, an explicit reading order; **4 B** for a decorative mark, 16 B for a short label); **descriptions generated from the data for 0 B** (chart from its `DATASET`, diagram from its nodes and edges, equation as spoken math, widgets, stickers and emoji by name), in the viewer's language and units; **switches 20 high contrast** (default: follow the operating system), **21 colour-blind safe** (Okabe-Ito colours plus a second cue on every colour-coded mark) and **22 show descriptions**. **0 B unless alt text is given.**

---

# Section A. CHARTS

## A.1 What stays

`CHART` `65` and the `DATASET` record keep their exact bytes and meaning (ADR 0010). Encoders MUST keep emitting `CHART` for a chart that classic `CHART` can express completely (line/bar/scatter, grid on or off, default axes, fixed series colors, data titles from `DATASET`). `CHARTX` is for everything else. `DATASET` gains **optional registered kv keys** (§A.7) that alpha receivers skip (a kv key carries its `is_string` bit, so an unknown key's value is skippable).

## A.2 Op layout

```
6B CHARTX = u len                     length of the rest (post-v1 rule)
            u tmpl                    chart template id (§A.8); 0 = none, kind comes from the mask
            u mask                    presence mask, LEB128; fields follow in bit order
  bit 0  box      P, u w, u h         absent: the canvas inset by 4 % on every side
  bit 1  data     u dataset           absent: DATASET 1
  bit 2  kind     b kind, b group     overrides the template (§A.3)
  bit 3  xaxis    AXIS                (§A.4)
  bit 4  yaxis    AXIS
  bit 5  y2axis   AXIS                secondary axis for dual-axis and combo
  bit 6  text     u tmask, strs       tmask bits: 0 title, 1 subtitle, 2 x title, 3 y title, 4 y2 title, 5 footnote
  bit 7  legend   b place, b dlabels, [u fmt]
  bit 8  grid     b flags, [u lstyle_major], [u lstyle_minor]
  bit 9  series   u n, n × SERIES     (§A.6)
  bit 10 theme    u theme_id          absent: the card's current theme (ADR 0013 layers)
  bit 11 marks    u n, n × (b axis, s value, b flags, [str label])
  bit 12 heat     b ramp, b levels, s lo, s hi
  bit 13 polar    s rmin, s rmax, u rings, s rot, [u z0]
  bit 14 motion   s speed             signed; 0 = still (the default, 0 B)
  bit 15 query    LQ                  display-only provenance (§A.9)
  bits 16+ reserved; a writer MUST NOT set them
```

**Forward rule.** New fields are appended at the high end only. A reader that sees an unknown mask bit stops after the last field it knows and draws the chart with what it has; the length byte lets it skip the remainder. A reader that does not know `CHARTX` at all skips the whole op by length (and is a v1 decoder only if the stream's version byte is 2 or higher, §A.11).

**Cost of the frame:** op 1 + len 1 + tmpl 1 + mask 1 = **4 B**, plus 6 B for an explicit box with `w` and `h` over 127 (P 2 B + w 2 B + h 2 B), or 0 B for the default inset box. Everything else is optional.

## A.3 Chart kinds

`kind` is one byte (0–31). A template supplies its own kind, so `kind` appears in the mask only to override it. `group` (second byte of the field): 0 clustered, 1 stacked, 2 100 % stacked; bit 2 = horizontal bars when kind is column.

| kind | name | Excel analogue | notes |
|---:|---|---|---|
| 0 | line | Line | straight, Catmull (`smooth`), or step; markers optional |
| 1 | column | Column (clustered, stacked, 100 %) | `group` byte; `horizontal` flag gives Bar |
| 2 | area | Area (standard, stacked, 100 %) | baseline 0 or axis minimum |
| 3 | scatter | XY scatter | needs an x series; optional trend line (linear least squares, §A.5) |
| 4 | bubble | Bubble | third series = size; area-proportional radius |
| 5 | pie | Pie | one series; slices clockwise from 12 o'clock; labels percent by default |
| 6 | donut | Doughnut | hole ratio is a `heat` `levels` byte: 0 = 50 % |
| 7 | histogram | Histogram | raw values binned at the receiver (§A.5) |
| 8 | box | Box and whisker | quartiles and whiskers computed at the receiver (§A.5) |
| 9 | radar | Radar | n axes around a circle; filled or line |
| 10 | polar | (Polar) | angle in degrees, radius in dB or linear; antenna patterns |
| 11 | bridge | Waterfall | cumulative variance with up/down/total colors (Excel's "waterfall") |
| 12 | heatmap | (Conditional-format grid) | rows × cols of small integers through a color ramp |
| 13 | sparkline | Sparkline | no axes or text; min/max/last markers optional; for small boxes |
| 14 | combo | Combo, secondary axis | each series carries its own kind and axis (§A.6) |
| 15 | spectrogram | (Waterfall display, SDR) | time down, frequency across; a heatmap with a time axis and optional scroll |
| 16 | smith | (Smith chart) | impedance/reflection plot on a generated Smith grid |
| 17–31 | reserved | | candlestick/stock, treemap, funnel, gantt are **not** in v1 (low radio value) |

Naming note: Excel's "waterfall" is the cumulative bridge chart (`bridge`, kind 11). The SDR "waterfall" display is `spectrogram` (kind 15). Both names appear in the editor tooltip.

## A.4 Axes

```
AXIS = u amask
  bit 0 scale    b      0 linear, 1 log10, 2 log2
  bit 1 range    s lo, s hi        in dataset integer units (values × 10^YEXP). Absent: auto "nice" range
  bit 2 ticks    b mode, u value, u minor
                 mode 0 auto (target 5 majors), 1 count (value majors), 2 step (value, dataset units)
                 minor = subdivisions between majors (0 none)
  bit 3 format   u type, u fmt     (§A.5)
  bit 4 unit     u uq              unit field (§D.3): id 1–127, +128 = lock (convert nothing); 0 = the DATASET unit
  bit 5 title    str
  bit 6 flags    b                 b0 reversed, b1 opposite side, b2–3 tick direction (0 out, 1 in, 2 cross, 3 none),
                                   b4 hide labels, b5 decade labels as 10^n (log axes), b6 every-other label; b7 reserved (the unit lock is carried in the unit field, §D.3)
  bit 7 cats     u every           category axes: label every k-th category
```

**Auto range and ticks (normative).** The step is the "nice number" 1, 2 or 5 × 10^n, the same rule as `MSCALE` (§15.3): `raw = span / target`; `mag = 10^floor(log10 raw)`; step = the smallest of {1, 2, 5, 10} × mag that is ≥ raw. The range extends outward to a multiple of the step. Default minor subdivisions: step 1 → 5, step 2 → 4, step 5 → 5. All of this is integer arithmetic on dataset units, so text and tick positions match in every decoder.

**Log axes.** Majors at every decade `10^k`; labels `1, 10, 100, 1k` (or `10^n` with flag b5). Minors at 2–9 × 10^k (8 per decade, the default). Zero and negative values cannot be plotted on a log axis: the point is skipped and a one-line notice names the series. Semi-log is x linear + y log10 (or the reverse); log-log is both. Log2 axes tick at octaves (frequency response, FFT bins).

**Gridlines** come from the `grid` field. Defaults (0 B): major gridlines on the value axis only, hairline, theme `line` color at 60 % alpha; minor gridlines off. A style id refers to the ADR 0016 table (`LSTYLE` id): `3` is the built-in dot preset, `1` the long dash. With minor gridlines switched on and no style given, the minor style defaults to preset 3 at 30 % alpha. Charts never define line types of their own.

## A.5 Data types and display formats

`type` is an ADR 0013 type id, so an axis or a label knows how to print its values without a second table:

| shown as | `type` | dataset integer means | text produced (examples) |
|---|---|---|---|
| plain number | 10 `uint` (or 0) | value × 10^YEXP | `7.5`, `1,250` with `fmt` b8 |
| time of day (UTC on the wire) | 4 `utc` | minutes since 00:00 UTC | `14:32Z` as sent; an untagged time is shown in the viewer's zone (§D.7) |
| date (UTC date; with a time it moves with the time) | 3 `date` | days since 2020-01-01 | `2026-11-28`, or `28 Nov` (fmt) |
| frequency | 9 `freq` | units of 100 Hz | `14.074 MHz`, `7.150 MHz`, `850 kHz` (auto) |
| band | 5 `band` | index into BANDS | `20m` |
| mode | 6 `mode` | index into MODES | `FT8` |
| signal | 7 `rst` / 8 `snr` | as ADR 0013 | `59`, `-12 dB` |
| percent | 57 `percent` | 0–100 | `85 %` |
| temperature, volts, pressure | 42 `temp`, 58 `volt`, 44 `pressure` | as ADR 0013 | `-4.5 °C`, `13.8 V`, `1013.2 hPa` |
| position | 16 `latlon` | lat/lon ×1e5 | DD, DDM, DMS (the `MOPT` format codes 0–2) |
| grid square | 2 `grid` | as ADR 0013 | `FN31pr` |

`fmt` is one varint: bits 0–3 decimals (15 = automatic, the fewest that show the data), bits 4–6 prefix mode (0 none, 1 automatic SI so the mantissa is in [1, 1000), 2–7 fixed `k M G m µ n`), bit 7 force sign, bit 8 thousands separators, bit 9 append the unit, bit 10 scale by 100 and add `%`, bits 11–12 prefix extension for fixed prefixes (1 `T`, 2 `p`), bit 13 unit as a name instead of a symbol (§D.8). Automatic decimals (15) are the unit's registry default `dp` (§D.3). **Rounding is half away from zero on the decimal digits of the scaled integer**; there is no floating point in label text. **All times and dates are UTC** and carry a `Z` or `UTC` suffix when `fmt` bit 9 is set (Part 97 practice). There is no local-time conversion in a chart. The decimal separator, digit grouping, date order and 12 h/24 h come from the viewer's number format (§D.7); the chart carries no locale of its own, and the examples in this section show the default (`.` and `,`).

**Unit registry** (`u uq`, 1 B). Ids 1–25 are **frozen**: 1 Hz, 2 W, 3 V, 4 A, 5 Ω, 6 dB, 7 dBm, 8 dBi, 9 %, 10 °C, 11 m, 12 km, 13 s, 14 min, 15 kt, 16 SWR (`:1`), 17 hPa, 18 mm, 19 SFI, 20 nT, 21 QSO, 22 kHz, 23 MHz, 24 dBc, 25 °. Section D (below) assigns ids 26–89 (SI and engineering, imperial, aviation, maritime, radiation, light), reserves 90–127, and defines how values convert and print in the viewer's locale and unit system.

**Receiver-computed statistics (normative, so decoders agree).**

- *Histogram.* Bins: given (`levels` = count or width mode) or `ceil(log2 n) + 1` equal-width bins over [min, max]; a value on a bin edge goes to the upper bin except the last. Output is counts (or percent with the `fmt` percent bit).
- *Box plot.* Quartiles by linear interpolation of order statistics (R-7, the Excel `QUARTILE.INC` rule); whiskers extend to the most extreme value within 1.5 × IQR; outliers are dots; the mean marker is optional.
- *Trend line (scatter).* Ordinary least squares in integer/rational arithmetic, drawn as a straight line; `R²` is optional text.
- *Pie percentages.* Largest-remainder rounding so the shown percentages sum to exactly 100.

## A.6 Series, styling and the theme

```
SERIES = u smask
  bit 0 kind     b          per-series kind (combo); default: the chart kind
  bit 1 axis     b          0 primary, 1 secondary (dual axis)
  bit 2 paint    u          palette slot + 1; absent: the theme series ramp, entry i
  bit 3 lstyle   u          ADR 0016 id for the series line (default: solid)
  bit 4 marker   b type, u size       types as MARKERS (0 none, 3 dot, 5 diamond, …)
  bit 5 alpha    b          fill alpha for area/column/bubble (0–255, default 160)
  bit 6 smooth   b          0 straight, 1 Catmull-Rom (§7), 2 step
  bit 7 hide     (no field)
  bit 8 unit     u uq       this series' unit (§D.3); default: the DATASET unit. Lets a combo chart carry V and A
```

**Series colors come from the theme.** ADR 0013 themes define 12 roles. This ADR asks for an **addendum: eight optional `series` roles `s1…s8`** per theme. When a theme has none (every alpha theme, so 0 B of change to them), the series ramp is derived deterministically: s1 = theme `accent`, s2 = `accent2`, s3–s8 = the Okabe–Ito colorblind-safe colors in their published order (black skipped), each nudged to meet 3:1 contrast against `paper` by a fixed lightness step. For the monochrome themes (`mono`, `print`, `grayscale-eink`) the ramp is grayscale **and** series *i* also gets a distinct marker type and an ADR 0016 dash preset (solid, long dash, dot, dash-dot, …), so a printed chart is readable without color. Any series may override with `paint`.

## A.7 DATASET additions

`DATASET` keeps its eight core keys. New **registered** kv keys (indexes 48–95 are "registered"; alpha receivers skip them):

| key | name | type | meaning |
|---:|---|---|---|
| 48 | `XTYPE` | u | ADR 0013 type id for x values (default numeric) |
| 49 | `YTYPE` | u | type id for y values |
| 50 | `CATS` | s | category labels, `0x1F`-separated (omitted when the axis type already names categories, e.g. `band`, `mode`, hour 0–23) |
| 51 | `ROWS` | u | heat/spectrogram: number of rows (columns = values ÷ rows) |
| 52 | `PACK` | u | bits per value for heat data: 4 (two per byte) or 8; default unpacked varints |
| 53 | `ZKIND` | u | Smith/polar data meaning: 0 R,X in ohms; 1 reflection mag/angle; 2 reflection re/im |
| 54 | `SIZE` | s | bubble: name of the size series |
| 55 | `UNITID` | u | registry unit id (§D.3) of the stored integers. Absent: the `UNIT` string, shown as sent, never converted. Present: the receiver may convert to the viewer's units (§D.9) |

Heatmap and spectrogram data is **one flat series, row-major**. `PACK 4` stores 168 cells (7 bands × 24 hours) in 84 bytes.

## A.8 Chart template registry (the 1-byte path)

A **chart template** is a registry row: kind, group, default axes, formats, units, grid, marks, legend, default title strings, default series styling, default size hint. With a template id the sender supplies **only data** (and the box). Same numbering policy as ADR 0013 §5.1: **1–127 core v1 (1 B)**, 128–12287 future core (2 B), 12288–16383 local/experimental, ids never reused, append-only, library objects via ext 69. Unknown template → **kind from the mask if present, else a plain line/column by data shape, default theme, titles from the dataset** (§A.11). Rows live in `spec/library/chart-templates-v1.json`.

| id | template | kind | what it fixes (defaults, all overridable) |
|---:|---|---|---|
| 1 | line | line | x numeric, auto axes, legend if ≥2 series |
| 2 | column | column | clustered |
| 3 | bar | column, horizontal | |
| 4 | area | area | |
| 5 | scatter | scatter | markers, no lines |
| 6 | pie | pie | percent labels, legend right |
| 7 | donut | donut | center total |
| 8 | histogram | histogram | auto bins |
| 9 | box | box | |
| 10 | radar | radar | |
| 11 | bridge | bridge | up green, down red, totals neutral |
| 12 | heatmap | heatmap | sequential ramp |
| 13 | sparkline | sparkline | |
| 14 | combo | combo | column + line, secondary axis |
| 15 | bubble | bubble | |
| 16 | swr-sweep | line | x freq (kHz/MHz auto), y SWR 1–10 log-ish scale `1…3` default, marks at 1.5 and 2.0, band edges optional, title `SWR` |
| 17 | z-sweep | combo | x freq, y R (Ω) and X (Ω) on two axes, zero line on X |
| 18 | return-loss | line | y dB, inverted so deeper is lower, mark at −10 dB |
| 19 | smith | smith | generated grid (§A.12), Z0 50 Ω default, constant-SWR circle optional |
| 20 | antenna-az | polar | azimuth 0–359°, radius dB relative to peak, range −40…0, rings every 10 dB, −3 dB ring dashed |
| 21 | antenna-el | polar | elevation 0–90° half pattern |
| 22 | prop-heatmap | heatmap | rows = bands (HF 160–10 m, `band` type), cols = 24 UTC hours, reliability ramp, `PACK 4` |
| 23 | spectrum | line | x freq, y dBm, log2 optional, area fill |
| 24 | spectrogram | spectrogram | x freq, y time, `PACK 4`, ramp 1 |
| 25 | solar-flux | combo | SFI line, A-index column, K-index strip, UTC dates |
| 26 | k-index | column | 0–9 bars colored green→red |
| 27 | contest-rate | combo | QSOs/hour column + cumulative line on the secondary axis |
| 28 | snr-time | line | x UTC time, y dB, mark at the decode threshold |
| 29 | muf-curve | line | x UTC hour, y MHz (replaces the `propagation` gallery hand-drawn frame) |
| 30 | telemetry | line | up to 4 series, units from the dataset |
| 31 | noise-floor | line | y dBm, x freq |
| 32 | log-by-band | column | one bar per band in BANDS order |
| 33 | log-by-mode | donut | one slice per mode used |
| 34 | log-by-hour | column | 24 UTC hours |
| 35 | log-by-day | heatmap | weeks × weekdays (calendar heat) |
| 36 | log-grid-map | `PRIM` gridsq | worked grid squares (§A.9) |
| 37 | log-dxcc | `PRIM` tilemap | entities worked vs confirmed (§A.9) |
| 38 | log-was | `PRIM` tilemap | 50 states worked vs confirmed |
| 39 | log-pota | column | QSOs per activation, mark at 10 (the valid-activation threshold) |
| 40 | log-cumulative | area | cumulative QSOs by date |
| 41 | log-continents | pie | QSOs by continent |
| 42 | log-band-mode | heatmap | bands × modes counts |
| 43 | log-cq-zones | `PRIM` tilemap | 40 CQ zones worked vs confirmed |
| 44–127 | reserved core | | |

## A.9 Logbook charts (ADR 0014)

A logbook chart is **a view over the `qso` table**. It has two halves that must not be confused:

- **Local: template id + filter.** In the editor the author picks a template (32–43) and a filter. The app runs a query against its own SQLite logbook and builds the `DATASET`. A chart over a log you own refreshes when the log changes. The query record is
  ```
  LQ = u group_slot     ADR 0013 slot id to group by (band 5, mode 6, utc hour → synthetic 200, date, grid, park, dxcc entity, continent)
       u measure        0 count, 1 count distinct slot, 2 sum slot, 3 mean slot
       u fmask          presence mask:
                        bit 0 band set (u bitmask over BANDS)   bit 1 mode set (u bitmask over MODES)
                        bit 2 date range (u date_from, u date_to, `date` type, UTC)
                        bit 3 station_callsign (u index into the file's callsign list)
                        bit 4 park / grid / dxcc prefix filter (str)
                        bit 5 confirmed only (LoTW, QSL: ADR 0014 §3.2 columns)
  ```
  Ordering is fixed so every app produces the same dataset: bands in BANDS order, modes in MODES order, hours 0–23 UTC, dates ascending, categories otherwise by count descending then name.
- **On air: the computed answer.** What goes out is `CHARTX tmpl + box` plus the **already-aggregated** `DATASET` (§A.10 shows 29 B for QSOs by band). The receiver does **not** run `LQ`: it has no access to your log and must not. `LQ` may be included as a display-only provenance line ("QSOs by band, 2026, W1AW"); it is off by default (0 B) and never executed by a receiver. A chart can therefore never leak rows, only the aggregate the operator chose to send. Confirm before sending, as with any ADR 0014 record.

**Special logbook templates** use `PRIM` kinds with compact data:

| template | data on air | drawing |
|---|---|---|
| 36 grid-square map | per worked 2-letter field: `b field index (0–323; 2 B above 127)` + a 100-bit mask of its 4-character squares (13 B). About 15 B per field with any contact | `PRIM gridsq`: field matrices with worked cells filled, confirmed cells ringed. Needs no basemap, so it costs nothing in map data; with a `MAPVIEW` open it draws as `MGRID` kind 1 overlay instead |
| 37 DXCC progress | two bitmaps over the `dxcc-v1` library table (worked, confirmed): ⌈N/8⌉ B each, 43 B each for 340 entities | continent bars plus "worked/confirmed/remaining" counts computed at the receiver |
| 38 WAS progress | two 50-bit maps = 7 B each | built-in 50-tile US tile map, three states per tile (none, worked, confirmed) |
| 43 CQ zones | two 40-bit maps = 5 B each | 40-tile zone strip |
| 39 POTA activations | per activation `potaref` (3 B) + QSO count (1 B) | columns with the 10-QSO validity mark |

The `dxcc-v1` entity table is built from the ARRL public DXCC list and is append-only (deleted entities stay in the table, flagged), the same policy as every registry.

## A.10 Byte-budget worked examples

**Measured** values were produced with the reference assembler on `/tmp/scribe-ro` (file form, 640×360 canvas, net of the 30 B empty canvas). **Design** values are arithmetic from §A.2 and are to be confirmed by the `chartx_budget` vector (§A.13).

| # | chart | hand-drawn today | alpha `CHART` + `DATASET` | this ADR |
|---|---|---|---|---|
| 1 | **MUF vs UTC hour**, 12 points, titles, frame, ticks, 5 y-grid lines | **259 B** measured (frame, 5 gridlines + labels, 7 x ticks + labels, polyline, two titles; no minor ticks) | **66 B** measured (`CHART` 9 B + `DATASET` with all kv strings 49 B incl. record framing) | `CHARTX` tmpl 29, explicit box: 4 + 6 = **10 B**, + `DATASET` values-only with X0/DX/YEXP **27 B** measured = **37 B design**. If the template defaults X0/DX the dataset is 21 B: **31 B**. Titles, units and axis labels come from the template (the 49 B → 27 B saving is the strings) |
| 2 | **SWR sweep 3.500–4.000 MHz**, 21 points, 2:1 mark, MHz labels | not measured; needs about 60–70 B of text/marks beyond a classic chart (est.) | `DATASET` 37 B measured + `CHART` 9 B + hand-drawn marks and freq labels (est. 60–70 B) ≈ **105–115 B**; classic `CHART` cannot print "3.50 MHz" or draw a 2:1 line | tmpl 16 + default box: 4 + 6 = 10 B, + `DATASET` 37 B = **47 B design**; marks, `freq` labels and title are in the template |
| 3 | **QSOs by band**, 10 bars, band names, y ticks, title | **177 B** measured (10 bars + 10 labels + 2 axes; no ticks, title or values) | not expressible: no category labels | tmpl 32 + box: **10 B** + counts-only `DATASET` **19 B** measured = **29 B design**. That includes ticks, title, labels and data labels the 177 B version lacks (−84 %) |
| 4 | **Propagation heatmap**, 7 bands × 24 hours | **1,183 B** measured (168 cells, two fill levels, no labels) | not expressible (alpha has no heat type); 168 unpacked values = **1,345 B** measured | tmpl 22 + box 10 B + `PACK 4` data 84 B + ~6 B record = **≈100 B design** (−92 % vs hand-drawn) |
| 5 | **Pie, 5 slices + labels** | **98 B** measured (5 `PIE` + 5 labels, no legend) | not available | tmpl 6 + box 10 B + 5-value `DATASET` ≈ 15 B = **≈25 B design**, with legend and percentages summing to 100 |
| 6 | **Smith chart**, grid only | **99 B** measured (outer circle, axis, 6 r-circles, 7 x-arcs; **no labels**, no data) | not available | tmpl 19 + box = 10 B (grid, labels and Z0 generated). Honest note: for the bare grid the saving is small because circles are cheap; the win is the ~20 generated labels and the plotted data (10 R,X points ≈ 25 B) |

**Floor and ceiling.** `CHARTX` with the default box and a template is 4 B. A full-detail override (title, two axis titles, log y axis, custom ticks, marks, two series overrides) is typically 30–50 B, still below the hand-drawn frame in every measured case. Encoders MUST fall back to classic `CHART` whenever it is smaller *and* complete (shortest candidate, the PR #43 rule).

## A.11 Forward fallback

| situation | behaviour |
|---|---|
| receiver does not know `CHARTX` and the stream version byte is ≥ 2 | skip the op by its length (core rule), show the "newer core" notice; the `DATASET` record is still filed. Nothing is drawn for that chart |
| unknown `tmpl` | use `kind` from the mask if present; otherwise choose by data shape (≥ 2 numeric series → line; one series with `CATS` → column); default theme and axes; titles from `DATASET`; notice names the template id |
| unknown `kind` | draw the chart as **titled frame + data table** (≤ 16 rows, `TABLE`-style), never blank |
| unknown unit, type or fmt bit | print the number with default format, no unit |
| unknown mask bit | ignore it (§A.2) |
| theme without series roles | derived ramp (§A.6) |
| unknown ramp id | the `theme` sequential ramp (id 0) |
| chart cannot fit (box under 40 × 24 units) | sparkline form: line only, no text |
| data too large (§A.14) | draw the first N points, add a notice |

A **v1** receiver given a version-2 stream "renders known ops and skips later ops by length". Encoders therefore put the `D` chunk's `CHARTX` where the rest of the picture does not depend on it, and set the version byte to 2 **only** when a post-v1 op is present.

## A.12 Radio-specific details

- **SWR / impedance sweep.** SWR is the template's native y with the default window 1–3 (auto extends to the data). Frequency is `freq` type with automatic kHz/MHz; band edges for the current band may be drawn as marks from the `band` registry (no bytes sent). The z-sweep uses two axes (R, X) with a zero line on the reactance axis.
- **Smith chart.** The grid is generated, not sent. Normalized circles: constant r at 0.2, 0.5, 1, 2, 5; constant x arcs at ±0.2, ±0.5, ±1, ±2, ±5; the unit circle is |Γ| = 1. Z0 defaults to 50 Ω (`z0` field). Input is R,X pairs (ZKIND 0) or reflection (ZKIND 1/2). Points are joined in frequency order, markers on the first and last, optional constant-SWR circle at a given SWR (1.5, 2, 3). Label placement uses the `MOPT` label-collision rule (§15.3).
- **Antenna pattern (polar dB).** `X0` start angle and `DX` step in degrees, values in dB × 10^YEXP. Default range −40…0 dB relative to the peak (the receiver normalizes to the maximum if the `normalize` mark flag is set), rings every 10 dB, compass labels every 30°, a dashed −3 dB ring (ADR 0016 preset 1). Optional receiver-computed annotations: peak direction, −3 dB beamwidth (linear interpolation at the crossing), front-to-back ratio.
- **Propagation heatmap (band by hour).** Rows follow the `band` type, columns are UTC hours; values 0–15 are reliability steps through a sequential ramp; an optional `now` column mark is derived from the receiver's clock only if the card sets the flag (static by default, so a printed card has no moving mark).
- **Waterfall / spectrogram.** Newest row at the top, 4-bit levels, ramp 1 (dark → bright, perceptual). `motion` is rows per second (signed: negative scrolls up); still = every row drawn at once. A decoder with animation off draws all rows, never a subset.
- **Color ramps** (`ramp` byte): 0 theme sequential (paper → accent), 1 perceptual dark→bright (Viridis-style, CC0 public-domain table, 16 stops), 2 grayscale, 3 diverging (blue → paper → red), 4 traffic light. Ramps are generated: 1 B.

## A.13 Conformance vectors for charts

Python and Rust must agree on **tick values and label text exactly** (these are text vectors, not pixels), and on geometry within the reference-renderer tolerance at a stated output size.

| vector | proves |
|---|---|
| `chartx_absent` | no `CHARTX`; every shipped card and the current `CHART` samples byte-identical (CI gate) |
| `chart_classic_kept` | a line/bar/scatter chart encodes as classic `CHART` (the shortest complete candidate) |
| `chartx_template_min` | tmpl + default box = 4 B; round-trip |
| `chartx_unknown_tmpl_kind` / `_nokind` | fallback rules in §A.11; data still shown |
| `chartx_unknown_kind_table` | titled frame + data table |
| `chartx_unknown_mask_bit` | trailing fields skipped by length |
| `axis_nice_ticks` | 40 spans (0.07 … 5e6) → exact tick lists and minor counts |
| `axis_log_decades` | log10 and log2 labels, `10^n` flag, minors 2–9, zero/negative skipped with notice |
| `fmt_numbers` | decimals, SI prefix auto and fixed, sign, separators, percent, round-half-away on 30 edge values |
| `fmt_types` | `utc`, `date`, `freq` (kHz/MHz switch at 1 MHz), `band`, `snr`, `latlon` DD/DDM/DMS, `grid` |
| `stat_histogram_box` | bin edges, R-7 quartiles, 1.5 IQR whiskers on 3 datasets |
| `stat_pie_largest_remainder` | percentages sum to 100 |
| `chart_theme_series` | derived ramp for a theme without series roles; mono theme adds markers and dashes |
| `chart_grid_lstyle` | major/minor grid with ADR 0016 ids 1 and 3 |
| `chart_polar_pattern` | antenna pattern normalize, −3 dB ring, beamwidth text |
| `chart_smith_grid` | grid generation, Z0 75 Ω, constant-SWR circle |
| `chart_heat_pack4` | `PACK 4` decode, row-major order, ramp 1 sample colors |
| `chart_spectro_motion` | still frame = all rows; frame at t = 2 s offset by speed × t |
| `log_lq_order` | the same `qso` fixture in two apps yields identical datasets (W1AW/N0CALL fixture rows) |
| `log_template_bands` | tmpl 32 on the ADR 0014 POTA fixture = 29 B example above |
| `log_receiver_no_lq` | a received chart with `LQ` never queries the local log |
| `log_dxcc_bitmaps` | worked/confirmed bitmaps, counts, continent bars |
| `chartx_budget` | CI: all §A.10 design numbers measured and ≤ stated; no existing sample grows |

## A.14 Chart limits (ADR 0009 additions)

Same policy as ADR 0009: **stop drawing, show a notice, never reject.** Charts are bounded by the data in the stream, and ADR 0009 today lists "per-op work in charts and tables" as not separately budgeted. This ADR closes that gap.

| limit | value |
|---|---|
| series per chart | 16 |
| points per series (line, scatter, area) | 4 096 |
| categories (column, pie, radar axes) | 256 |
| heatmap / spectrogram cells | 65 536 (e.g. 256 × 256) |
| histogram raw values | 16 384; bins ≤ 256 |
| tick labels per axis | 64 (auto ticks reduce the count; explicit counts above 64 are clamped) |
| series override rows, marks | 16 each |
| `CHARTX` ops per `D` chunk | 32 |
| shapes drawn per chart | counted in the existing 100 000 shape budget; a 256 × 256 heatmap is drawn as one pass, counted as 1 shape per 256 cells |

---

# Section B. AUDIT: other parametric candidates

## B.1 Method

I scanned `scribe-1.0.md`, the opcode appendix and the map and schematic sections for things the spec or the sample gallery draws point by point (`REPEAT` + `LINE` + `TEXT`, arcs, hand-built `PATTERN` tiles). For each candidate: does it **already exist** (with a spec line), or is it **new**? Hand-drawn byte counts are **measured** with the reference assembler (file form, net of the 30 B empty canvas, one `STROKE`/`WIDTH`/`TSIZE` preamble). Parametric costs are **design** values.

## B.2 The `PRIM` op

```
6C PRIM = u len
          u kind          registry id (§B.4); 1–127 core, 128+ library
          P               anchor point (centre unless the kind says otherwise)
          u mask          presence mask; 0 = all defaults
          fields…         per kind, in bit order
```

- Draws in a local frame at `P`, using the **current** `STROKE`, `FILL`, `WIDTH`, `LSTYLE` (ADR 0016), `TCOLOR`/`TSIZE`/`FONT`, `ALPHA`, `TFX` and the canvas `CDIV` units. A widget therefore picks up the theme automatically. Colors are **never** a parameter unless a kind needs several (gauge zones), in which case they are palette slots.
- Common fields (bit 0 `size`: `u w` [, `u h`]; bit 1 `rot`: `s` in 1/1024 turn). Default size is per kind (typically 64 units, like library symbols).
- **Cost.** op 1 + len 1 + kind 1 + P 2–4 + mask 1 = **6–8 B** for a default widget (coordinates under 128 are 1 B each). Each used field adds 1–3 B. A repeat of the same widget in a `REPEAT` or a `SYMDEF` body is 6–8 B per copy, or **4 B** when the pen is already placed. A widget is `USE`-able: define it once in a `SYMDEF`, then `USE` it at 4–6 B.
- **Static by default.** A kind that can move (`gauge` needle sweep, `clock`) has an optional `s speed` field (signed; 0 or absent = still, 0 B). Speed is applied through the existing timeline; with animation off the widget draws at phase 0 (needle at `value`, clock at the given time).
- **Fallback.** Unknown `kind` → the receiver draws a **labelled placeholder box** (the §16.6 pattern for SCHEM) sized by `size`, with the kind id as the label; unknown mask bit → ignored; length lets any decoder skip the op.

## B.3 Already in the spec versus new

| candidate | exists? | where | proposal |
|---|---|---|---|
| scale bar | **exists, maps only** | `MSCALE` B9, line 840 ("nice" 1/2/5 × 10ⁿ length) | `PRIM scalebar` for non-map drawings (antenna plans, floor plans, schematics) |
| north arrow | **exists, maps only** | `MNORTH` BA line 841 | `PRIM north` for non-map drawings (rotated by `rot`) |
| declination diagram | exists, maps only | `MDECL` BE line 845 | no change |
| Maidenhead overlay | **exists, maps only** | `MGRID` kind 1, B8 line 839 | `PRIM gridsq` for a standalone matrix (no basemap) |
| map legend | exists, maps only | `MLEGEND` BB line 842 | `PRIM legend` is not needed; chart legends are in `CHARTX` |
| range rings | exists, maps only | `MRINGS` B5 line 836 | none |
| QR code | exists | op 64, line 419 (byte mode, ECC L–H) | none for QR; add **barcodes** as `PRIM` (below) |
| hatch fills | exists, 7 styles | `HATCH` op 24, line 384 | stays; richer, rotatable, seeded hatches live in §C |
| tile patterns | exists, hand-built | `PATTERN` op 25, line 385 | stays; named presets in §C replace most hand tiles |
| text along a path | exists | `TEXTPATH` 63, line 418 | stays; add **arc text** shortcut (no path needed) |
| symbols | exists | libs 2, 5, 9, 10 | extend libs 9 and 10 (below), no new op |
| compass rose | **new** | hand-drawn (90 B measured) | `PRIM rose` |
| graticule / graph paper | **new** | hand-drawn | `PRIM graticule` |
| gauges and meters | **new** | hand-drawn (S-meter 92 B measured) | `PRIM gauge` |
| clock faces | **new** | hand-drawn | `PRIM clock` |
| weather symbols, station plots | **new** | font 16 `meteorology` has glyphs (line 459); no composed station model | `PRIM wxsym`, `PRIM stnplot` |
| ICS / NWS symbols and colors | partly | VTEC codes are *text* in dictionary 5 (line 2303); library 10 has 49 map symbols | library rows (below) |
| text outline, shadow, halo | **new** | glyph strokes force round caps, no effects (lines 353–354) | `TFX` (§B.5) |
| callouts, badges | **new** | hand-drawn (brand badges ≈130 B each, from the round-2 logo work) | `PRIM callout`, `PRIM badge` |
| barcodes | **new** | QR only | `PRIM barcode` |
| wrapped text box | **new** | `TEXT` is one line; `TABLE` wraps nothing | `PRIM textbox` |
| progress, battery, signal bars, LED | **new** | hand-drawn | `PRIM level` |
| moon phase, day/night bar | **new** | none | `PRIM sunmoon` |
| ruler / dial ticks | **new** | `REPEAT` by hand | `PRIM ticks` |
| band-plan strip | **new** | none | reserved kind 17 (data table; defer) |
| Morse strip | **new** | none (CW audio exists) | reserved kind 18 (low value) |
| schematic symbol gaps | partly | library 9: 145 types (`appendix-schematics.md`) | candidate **types** for library 9 v2, not `PRIM` (below) |

## B.4 Kind registry and parameters

All defaults cost 0 B. Costs are for a default widget at a small `P` (6–8 B each, §B.2) **plus** the listed extras.

| id | kind | key parameters (mask order) | notes and extras |
|---:|---|---|---|
| 1 | `scalebar` | size (length in units), unit id (km, mi, nm, m, ft, **or a drawing-scale ratio**), segments (default 2), dual-unit flag | "nice" length rule as `MSCALE`; +1–2 B for non-defaults |
| 2 | `north` | style (0 arrow, 1 star, 2 compass needle, 3 N-in-circle), size, rot | drawing-space north; `rot` s |
| 3 | `rose` | points 4/8/16/32 (default 16), size, degree ring on/off, labels (cardinal/degrees/none), true vs magnetic mark, rot | measured hand-drawn: **90 B** for a ring + 16 ticks + NESW + needle; parametric **6–8 B** default |
| 4 | `graticule` | kind (0 Cartesian, 1 polar, 2 log-log, 3 semi-log x, 4 semi-log y, 5 isometric, 6 dot grid, 7 engineering, 8 Smith-lite), w, h, major step, minor subdiv, `lstyle` major/minor | ADR 0016 styles for lines; default major 10 units, minor 5; log kinds use decades |
| 5 | `gauge` | preset (0 custom, 1 S-meter S1–S9 +10…+60, 2 SWR 1–3+, 3 power, 4 ALC/VU, 5 volts, 6 temperature, 7 barometer, 8 zero-centre tuning meter, 9 rotator azimuth), value, min, max, major/minor ticks, zones (n × (from, to, paint slot)), unit id, style (arc, linear, round dial), `s speed` | measured hand-drawn S-meter: **92 B**; `gauge` preset 1 **6–8 B + value (1–2 B)** ≈ **8–10 B** |
| 6 | `clock` | style (0 analog 12 h, 1 analog 24 h UTC, 2 digital 7-segment, 3 dual UTC + local label), time (`utc` type, minutes), seconds hand flag, numerals on/off, `s speed` | time in UTC minutes; an untagged clock shows the viewer's zone (the dual style 3 shows both), a tagged or style-1 clock shows UTC or the tagged zone; default still at the given time; never reads the receiver clock unless the `now` flag is set |
| 7 | `gridsq` | field(s) and per-field 100-bit square mask (worked), confirmed mask, labels | feeds logbook template 36; approx 15 B of data per field |
| 8 | `wxsym` | sub-kind (0 present weather WMO 4677 `ww` 00–99, 1 sky cover 0–9 oktas, 2 cloud genus 0–9, 3 pressure tendency 0–8, 4 wind barb, 5 hail size), code, size | WMO and NWS standards are public; rendered from fixed stroke tables (a ~2 KB library row, once) |
| 9 | `stnplot` | presence mask over temp, dewpoint, wind (kt, dir), sky cover, pressure (hPa×10, 3 digits), tendency, `ww`, visibility; values use ADR 0013 types 42–44, 43 | the standard station model layout, one op for a whole plot; about 10–14 B including values |
| 10 | `hazard` | VTEC `phenomenon.significance` (dictionary 5), size | draws the **NWS standard hazard color + pattern** swatch or sets a fill (library row `hazard-colors-v1`, public) |
| 11 | `callout` | shape (0 rect, 1 rounded, 2 ellipse, 3 cloud, 4 pill), tail dx, dy, text (str), corner radius | one op replaces box + tail polygon + text, ≈ 40–80 B hand-drawn |
| 12 | `badge` | text (str), icon (library symbol id), role (accent, ok, warn, bad, muted), size | the QUILL HF/FM badges: ≈130 B each hand-drawn; parametric ≈ 8 B + text (9 B for "QUILL HF") ≈ **17 B** |
| 13 | `barcode` | symbology (1 Code 128, 2 Code 39, 3 Data Matrix, 4 Aztec), module size, text (str) | **v1 ships Code 128 only**; ids 2–4 reserved (receiver work is not "under a day" for 3–4, §9 rule) |
| 14 | `level` | style (0 progress bar, 1 battery, 2 signal bars, 3 LED lamp, 4 thermometer, 5 segmented bar), value, segments, thresholds | |
| 15 | `sunmoon` | style (0 moon phase, 1 day/night bar, 2 sunrise/sunset ticks), date (`date` type), lat/lon or `grid` | phase and sun times by the standard low-precision algorithms (Meeus short forms; error ≤ 1 min / 1 % of lunation); fully deterministic integer tables |
| 16 | `ticks` | form (0 linear, 1 radial), count, major every k, length major/minor, start, sweep, labels (numbers) | the building block gauges, rulers and dials share; replaces `REPEAT` dial ticks |
| 17 | `bandplan` | band (`band` type), region (1/2/3), license class | **reserved**: data-heavy; needs a public band-plan table (`bandplan-v1`) |
| 18 | `morse` | text (str), unit | **reserved**: dot/dash strip from a CW string |
| 19 | `textbox` | w, h, align (L/C/R/justify), text (str), valign | greedy word wrap using Hershey advances (§6 "the glyph advance is the Hershey `right-left` width"); deterministic |
| 20 | `arctext` | radius, start angle, sweep, text (str), side (outside/inside) | glyphs centred on the arc tangent (as `TEXTPATH`); replaces ≈ 10 B of `P_CUBICS` approximation plus `TEXTPATH` |
| 21 | `legend` | n × (kind, paint, text) | non-map legends; same entries as `MLEGEND` (line 842) |
| 22 | `tilemap` | sub-kind (0 continent bars, 1 US states tile map, 2 CQ-zone strip), worked bitmap, confirmed bitmap | logbook templates 37, 38, 43; the counts are computed at the receiver |
| 23–127 | reserved core | | |
| 128–16383 | library / local, same rules as ADR 0013 §5.1 | | |

**Schematic symbol gaps (library 9 v2 candidates; type indices 145+ cost 2 B).** From the 145-type catalog (`appendix-schematics.md`): N-input gate generators (gates are fixed, e.g. `gate_nand` 78), pin-count generators for `ic`/`header`, LC **trap** (parallel LC), pi/T/L matching network macros, dual-gang variable capacitor, SWR bridge, common-mode choke (`ferrite_bead` exists; a two-winding choke does not), tapped-coil variants beyond `inductor_tapped`. Verify each against the catalog before adding; none needs a new op.

**ICS / NWS / NIMS.** Library 10 (map symbols) has ids 512–639 allocated and 49 defined (§15.4), so the FEMA NIMS ICS map symbols (incident command post, staging, helibase, safety zone, …, public domain) fit as library 10 **v2, ids 561+**, append-only. The NWS hazard color table is library row `hazard-colors-v1` keyed by VTEC `phen.sig` (dictionary 5). Neither needs an op beyond `PRIM hazard`.

## B.5 Text effects: `1E TFX`

A **sticky state op** (saved and restored by `PUSH`/`POP`, like `TSIZE`):

```
1E TFX = u len, u mask, fields
  bit 0 outline   u width (half-units), u paint        stroke the glyphs wider in this paint first, then the normal pass
  bit 1 shadow    s dx, s dy, u paint, b alpha          one offset copy beneath
  bit 2 halo      u radius (half-units ≤ 32), u paint   two-pass understroke (bounded; the ADR 0016 glow rule, no blur)
  bit 3 spacing   s (1/16 grid units added to each glyph advance)
  bit 4 line      b (0 none, 1 underline, 2 strike)
  bit 5 slant     s (shear, 1/256; Hershey has no italic)
```

`TFX` with mask 0 clears all effects; the default state is "none" and costs 0 B. Cost: outline = 1 + 1 + 1 + 2 = **5 B**; outline + shadow ≈ 10 B. An unknown `TFX` is skipped by length and the text draws plain. Effects add at most 2 extra passes per text run and count toward the shape budget. **Along-path text** needs no new op (`TEXTPATH`, line 418); `arctext` is the arc shortcut.

## B.6 Byte comparison (measured hand-drawn vs design)

| widget | hand-drawn (measured) | parametric (design) |
|---|---|---|
| compass rose (ring, 16 ticks, NESW, needle) | **90 B** | 6–8 B |
| analog S-meter (arc, 10 ticks, 8 labels, needle) | **92 B** | 8–10 B (`gauge` preset 1 + value) |
| Smith grid (no labels, no data) | **99 B** | covered by `CHARTX` tmpl 19 (10 B) |
| brand badge "QUILL HF" | ≈ **130 B** (round-2 logo work) | ≈ 17 B |
| outlined heading text | ≈ 2 text runs (≈ 25–30 B, est.) | 5 B `TFX` + the single run |

## B.7 Visual index list (now rendered: Appendix J)

The index for the spec and the editor picker should show, each as a rendered sample next to its byte cost: every **chart kind** (A.3, 17 tiles) and every **chart template** (A.8, 43 tiles, drawn with W1AW/N0CALL fixture data); the **axis/format gallery** (linear, semi-log, log-log, log2; tick modes; decade labels; `utc`, `date`, `freq`, `snr`, `latlon` label styles); the **radio set** (SWR, z-sweep, Smith, antenna az/el, propagation heatmap, spectrogram); the **logbook set** (band, mode, hour, grid-square map, DXCC, WAS, POTA); all **`PRIM` kinds** and each gauge preset; **text effects** (outline, shadow, halo, spacing); and the **texture catalog** (§C.7, every preset as a 96 × 96 swatch at default parameters, grouped by category, with tier badge, family and cost).

---

# Section C. VECTOR TEXTURE LIBRARY

## C.1 Goal, in plain terms (recommended defaults first)

Matthew asked for a large library of surfaces: wood, metal, brick, stone, fabric, water, grass, chain-link and so on, usable as a **fill on any shape**, and optionally on a **line**. He is not a graphics person, so here is the whole idea in one paragraph and the defaults I recommend.

> A texture is a **named recipe**. You pick one by number (for example 14 = running-bond brick), and the receiver draws it itself, the same way on every device. You can leave every setting alone (default color, size and angle cost nothing) or nudge a few: *seed* (a different random variation), *scale* (bigger or smaller bricks), *angle* (rotate), *amount* (more or less rough, dense or sparse), and *colors*. You then **fill a shape with it** like any color. If a device cannot draw the texture, it shows a **flat average color** instead, so a card is never blank.

**Recommended defaults** (all overridable, all 0 B): default colors are the texture's **natural colors** for realistic materials (oak is brown, brick is red) and **theme ink on paper** for map, technical and tone patterns (hatch, stipple, contours, section fills), so those follow dark, print and e-ink themes. Monochrome and e-ink themes convert natural colors to grayscale. Default seed 0, default scale and angle per preset (listed in §C.7). A texture is **static** unless you give it a speed.

## C.2 How textures are used (op and cost)

A texture is a **paint**, defined like `HATCH` and `PATTERN`: a header/template-leading op that fills a **paint slot**. Anything that already accepts a paint slot accepts it: `FILL`, `STROKE`, `TCOLOR`, and the shape ops (rectangles, circles, polygons, paths, table shading, map areas).

```
26 TEXTURE = u len
             u slot                   palette slot to define (as COLOR / HATCH / PATTERN)
             u preset                 texture id (§C.7); 0 = custom (family byte in the variant field)
             u mask                   presence mask; 0 = all defaults
  bit 0 seed      u                   default 0
  bit 1 scale     u                   in 1/N grid units (N from ADR 0015 `CDIV`; default per preset)
  bit 2 angle     s                   1/1024 turn (clockwise, as `ROTATE`); default per preset
  bit 3 amount    b                   0–255; density, roughness or contrast (meaning per family, §C.4); default per preset
  bit 4 colors    b n (1–3), n × u    palette slot + 1 for each of c0, c1, c2; absent: preset default (natural or theme)
  bit 5 base      b mode, u base      mode 1 tint, 2 mask over the paint slot `base` (§C.5); absent: mode 0, replace
  bit 6 motion    s speed             1/16 grid units per second along the texture angle; 0 / absent = still
  bit 7 variant   b                   preset-specific variant (brick bond, hatch pitch set, camo palette …); or the family id when preset = 0
  bits 8+ reserved; a writer MUST NOT set them
```

**Cost.**

- **Definition (once per slot):** op 1 + len 1 + slot 1 + preset 1 + mask 1 = **5 B** with every default. Typical: oak with a seed and a rotation = 5 + 1 + 2 = **8 B**. With three custom colors, + 4 B.
- **Each use:** the existing `FILL k` / `STROKE k` op: **2 B** (3 B for slot ≥ 127). That is the "about 1–3 B per use" figure.
- **A different seed or scale on a second shape** needs a second slot (5–8 B), because variation lives in the slot. Shapes that share a slot share the same texture and **line up seamlessly**: textures are anchored to the canvas origin (as `HATCH` and `PATTERN` are, lines 384–385), so two adjacent shapes with the same slot show one continuous brick wall, not two restarts.
- **Fallback color for old receivers:** an encoder that does not know the peer supports textures SHOULD precede the `TEXTURE` op with a plain `COLOR slot, r, g, b` of the texture's flat average (5 B). Later definitions of a slot win (the reference renderer assigns slots in order, `render.py` lines 557–567), so a texture-aware receiver draws the texture and an older one draws the flat color. Library-aware encoders skip this when the peer's `lib_caps` says it renders textures (ADR 0013 §14.7; this ADR asks for bit 7 `textures`, bit 6 `parametric`).
- **Budget check.** A hand-built brick `PATTERN` tile (rectangles and joints) is typically 40–120 B; a hand-drawn wood grain of 30 curved strokes is typically 150–400 B (estimates, to be measured in `tex_budget`). A named texture is 5–13 B once.

## C.3 Deterministic machinery (normative)

Every texture is a pure function of **canvas position, seed and parameters**. Decoders must agree on the numbers, so everything below is **integer arithmetic**; there is no floating point and no platform library (no `sin`, no `rand`).

**Hash.** 32-bit, wrapping arithmetic.

```
lowbias32(x):  x ^= x >> 16;  x *= 0x7FEB352D;  x ^= x >> 15;  x *= 0x846CA68B;  x ^= x >> 16;  return x
H(a, b, c, d) = lowbias32(a*0x9E3779B1 + lowbias32(b*0x85EBCA77 + lowbias32(c*0xC2B2AE3D + lowbias32(d + 0x165667B1))))
```

All `+` and `*` wrap modulo 2³². (Implementer note found while building the index: in C, Rust and Python, mask after **every** add and multiply; in Python and C `&` binds looser than `+`, so `x + y & M` is `x + (y & M)` unless parenthesised. The vector `tex_hash_kat` catches this.) `a, b` are signed 32-bit lattice indices (as two's complement), `c` is the texture seed, `d` is a per-use salt fixed by the preset's recipe (a small constant such as 0, 1, 7). This is the "seeded PRNG": the same `(i, j, seed, salt)` always gives the same 32 bits. There is no stateful generator, so evaluation order never matters (important for parallel and tiled renderers).

**Texture space.** The normative function is `F(X, Y) → (v, ch)` where `X, Y` are **canvas coordinates in grid units as signed Q16.16** and `v` is a 16-bit field value (0–65535) with an optional 8-bit channel `ch`. How a decoder maps pixels to `(X, Y)` (pixel centers, supersampling) is its own business; the conformance vectors test `F` at given Q16.16 points, not pixels. Steps: subtract nothing (anchored to the origin); add the motion offset (§C.8); rotate by the angle with a **1024-entry Q15 sine table** `S[i] = round(32768·sin(2πi/1024))` (the table, not the formula, is normative: `spec/library/sin1024.json`, hashed in the vectors); divide by the scale. The result `(u, v)` in Q16.16 *lattice units* is what the families consume. Scale is given in 1/N grid units and converted with N from `CDIV` (ADR 0015), so a texture drawn at N = 8 is as precise as the coordinates.

**Value noise.** For lattice point `(i, j)`: `n(i, j) = H(i, j, seed, salt) >> 16`. For `(u, v)`: `i = u >> 16`, `fu = u & 0xFFFF` (same for `v`); smooth weight `w(f) = (f*f*(196608 − 2f)) >> 32` (that is `3f² − 2f³`, Q16); `a = n00 + ((n10 − n00)*w(fu) >> 16)`, `b = n01 + ((n11 − n01)*w(fu) >> 16)`, `vn = a + ((b − a)*w(fv) >> 16)`. 64-bit intermediates, arithmetic right shifts, truncation toward negative infinity.

**fBm.** `octaves` o (1–5): `acc = Σ_{k<o} vn(u·2^k, v·2^k, seed, salt+k) >> (k+1)`; result `= min(65535, acc * 65536 / (65536 − (65536 >> o)))`. Ridged: `65535 − |2·x − 65535|`. Turbulence: `|2·x − 65535|`. Warp: before sampling, `u += W·(vn(u·0.5+101, v·0.5, seed, 77) − 32768) >> 15` with `W` Q16 from `amount`.

**Cellular (Worley).** Cell `(i, j)` has a feature point at `(i + jx, j + jy)` with `jx = (H(i, j, seed, 0) >> 16)·J >> 16`, `jy` from salt 1, jitter `J` Q16 (default 58 982 = 0.9). Search the **3 × 3** neighbours (always, even when J > 1). Distances are Euclidean with `isqrt(d²)` (floor, `d²` in Q32). `F1`, `F2` the two smallest. Outputs: mode 0 `F1`, 1 `F2 − F1` (edges), 2 cell id (`H(cell, seed, 5) >> 16`, flat per cell), 3 `F2`; scaled `min(65535, F · 65535 / 92682)` (92 682 = √2 in Q16). The **cell tint** `H(cell, seed, 6) >> 24` is the channel `ch`.

**Shaping (added after prototyping; normative).** Before the color map a layer may apply a contrast curve and a power: `v ← clamp(((v − 32768 − bias)·gain >> 4) + 32768)` (`gain` in 1/16, default 16 = off; `bias` signed Q16, default 0), then `v ← (v·v) >> 16` repeated `power − 1` times (default 1). Marble, rock and contours cannot be tuned without it.

**Layers (added after prototyping; normative).** A preset is **one to three layers**, not one family: each layer is `(family, params, ramp, color indices, optional alpha 0–255)`; layers are composited bottom to top with integer source-over `c' = (c_top·a + c_base·(255 − a) + 127) / 255` per channel. A layer with the special family `FLAT` is a constant color. Rock is ridged noise plus a cellular crack layer; sand is noise plus a grain scatter; brick is a tinted lattice plus nothing else. Layers share the same `(u, v)`, seed and scale. The ≤ 3 layer cap bounds cost (§C.8 counts evaluations per layer).

**Color map.** Up to three colors `c0, c1, c2` (sRGB bytes). Integer lerp `lerp(a, b, t) = a + ((b − a)·t + 32767) / 65535` rounded for non-negative numerators, per channel, **no gamma**. Ramps: **R0** two-tone smooth `lerp(c0, c1, v)`; **R1** three-tone smooth (`v < 32768`: `c0 → c1`, else `c1 → c2`); **R2** hard threshold at `amount` (c0 below, c1 above, 1 px soft edge is the renderer's anti-aliasing); **R3** posterize into k bands cycling c0, c1, c2; **R4** coverage (`v > 0` draws c1 over c0, c2 shades edges by `v`); **R5** channel (`ch` selects c0 or c1 by `ch > 127`, `v` shades it from 5/8 brightness up to full, `v = 0` is transparent); **R6** lit coverage (transparent where `v = 0`, otherwise `lerp(c0, c1, v)`, opaque; used for stamps and overlays); **R7** tinted tile (`v > 0`: `lerp(c0, c1, tint)` with the cell tint as `t`; else `c2`, the mortar or grout). Each layer names one ramp. The **cell/channel tint** perturbs the result by `±(amount/8)` in lightness: `c' = c + ((ch − 128)·amount >> 11)`, clamped.

## C.4 The six generator families

Every preset is **one to three layers, each one family plus a parameter row** (variant, amount, ramp, colors), plus a scale, an angle and a stored average color. This is what keeps the spec small: six algorithms and a table, not a hundred algorithms. New presets are new rows (a library object, §C.9), not new decoder code.

| family | code | idea | variants | what `amount` means |
|---|---|---|---|---|
| **Noise** | N | fBm value noise (§C.3) with optional warp, ridging or posterize | smooth, ridged, turbulence, posterize k, isoline (contours: `v` mod interval), anisotropic (aspect ratio) | roughness / contrast |
| **Cellular** | C | Worley cells | F1 flat, F1 dimple (distance shading), F2 − F1 edges, F2, cell id | jitter and per-cell tint |
| **Lattice** | L | a tiled repeating motif with exact geometry | rect, staggered rows, hex, diamond (45° rect), brick bonds (running, stack, herringbone, flemish), plank, scale (overlap) | motif size relative to cell (hole radius, bar width, mortar width) |
| **Stripe** | S | parallel lines with a profile; may be warped, radial or crossed | linear, warped, radial (rings), cathedral (parabolic), sine rows, square, hatch (line width), crossed (×2), zigzag, bands (tartan) | line width or duty |
| **Weave** | W | over/under threads on a grid | plain 1/1, twill a/b, basket 2/2, open, rough (jittered thread widths) | thread gap and irregularity |
| **Scatter** | X | jittered-grid stamps | disc, ellipse, blade (thin, near-vertical, ±32/1024 turn), needle, chip, ring, glyph (fixed tiny stroke tables: tuft, round tree, conifer), per-stamp tint | stamps per cell (1–4) and size spread |

**Family algorithms (normative summaries; the exact integer code is in the reference implementation and fixed by the vectors).**

- **N.** `(u, v)` → warp → fBm with aspect (`v` multiplied by `aspect/16` before sampling) → variant transform → `v16`. Isoline: `t = v16·levels >> 16` fractional part `< lw` → 65535 else 0, every 5th level doubles `lw` (index contour).
- **C.** As §C.3. Dimple shading: `v = 65535 − F1`; edge variant draws joints where `F2 − F1 < w`.
- **L.** Cell size 1 in lattice units; row `j` offset `+½` for staggered kinds; hex rows offset `½` with row pitch `√3/2` (Q16 56 756). Local coordinates `(fx, fy)`; motif tests by integer signed distance: rect `max(|x−½|, |y−½|)`, circle `√(·)` via `isqrt`, diamond `|x−½| + |y−½|`, bar `|y − ½|`, chevron `|y − ½| − |x − ½|`. Brick bond: bricks 2 × 1, mortar width `m`; running offsets ½ per row, stack none, herringbone alternates 2 × 1 and 1 × 2 along the diagonal, flemish alternates stretcher and header by `(i + j) & 1` and a ½ shift every second row. Shaded motifs (dome, dimple) output `65535 − d` so the highlight is a smooth ramp. The per-cell tint is `H(i, j, seed, 5) >> 24`.
- **S.** `p = frac(u + warp)`; profile: saw `p`, triangle `|2p − 1|`, square (`p < duty`), sine (the Q15 table), hatch (`p < lw`). Radial: `p = frac(isqrt(u²+v²))`; cathedral `p = frac(u + k·v²)` (Q16). Crossed adds a second stripe field at the second angle and takes `max`. Bands (tartan) use two stripe fields as warp and weft channels and `ch` selects the color by `(band_a + band_b) & 3`.
- **W.** Thread indices `i = ⌊u⌋`, `j = ⌊v⌋`. Warp is over at `(i, j)` for plain `(i + j) & 1`, twill `(i − j) mod (a + b) < a`, basket `((i >> 1) + (j >> 1)) & 1`. Visible thread shading: `v = 65535 − |2·frac(·) − 65535|` across the visible thread; `ch` = 0 for warp, 1 for weft; open weave leaves a hole where neither thread covers; "rough" jitters thread width by `H(i, ·, seed, 9) >> 28` sixteenths.
- **Parameters the catalog needed beyond the first draft** (all optional, default off, carried in the layer row): N `aspect`, `warp`, `gain`, `bias`, `power`, `post` (posterize k), `iso` (levels, line width); C `mode`, jitter, `mul` (scale F by `mul/16`), `edge` joint width and `jointcov` (joint coverage ramp instead of a hard cut); S `rot` (a second field at an angle offset, for hatch and crosshatch), `pair` (second line at offset), `altdash`, `zigzag`; L `inv` (invert motif), `htdot` (halftone: dot radius follows a tone sampled at the cell centre), `stag`, `light`; X `jx` (extra jitter), `sd` (seed offset per layer), stamp shape.
- **X.** Cell `(i, j)` holds `K = 1 + (amount·3 >> 8)` stamps (≤ 4). Stamp `m`: position `(H(i,j,seed,10+4m) >> 16, H(…,11+4m) >> 16) / 65536` within the cell, radius `rmin + (rmax − rmin)·(H(…,12+4m) >> 16) / 65536` (clamped ≤ 1 cell), orientation `H(…,13+4m) >> 22` (1/1024 turn), tint `H(…,14+4m) >> 24`. Coverage tests the stamp's own cell and its 8 neighbours; later stamps overdraw earlier ones. Glyph stamps (marsh tuft, tree, conifer) are three fixed tiny integer stroke tables in the registry (≤ 24 segments each).

## C.5 Using textures with fills, strokes, alpha and gradients

- **Any closed shape.** `FILL slot` with a texture slot works on `RECT`, `RRECT`, `CIRCLE`, `ELLIPSE`, `POLYGON`, `PIE`, closed paths, `P_END` bit 0, `TABLE` header shading, and `MAREA`. The texture is sampled in **canvas space**, so it is clipped by the shape and continues across neighbours.
- **Strokes (ADR 0016).** `STROKE slot` with a texture slot fills every stroke the current `LSTYLE` generates (dashes, ladder rails, double-line rails, markers) with the texture. A two-tone `tones` list (ADR 0016 bit 2) may name texture slots. The 0016 **path gradient and value-mapped colors** keep their own flat stops, which cannot be textures; instead make the texture the stroke and tint it (below). The glow understroke (`radius`, alpha 80) paints the stroke paint under alpha, so a textured stroke glows textured.
- **ALPHA.** Core `ALPHA` (opcode `1A`, #58) sets opacity within the current scope. A textured fill combines that value with its base paint’s `COLORA` alpha. `POP` restores the saved scope opacity.
- **Gradients.** `bit 5 base: b mode, u base` names another paint slot (a `COLOR`, `LINGRAD` or `RADGRAD` slot):
  - **mode 0 replace** (default): texture colors only.
  - **mode 1 tint:** the base paint supplies the hue, the texture supplies *lightness*: `out = base · (v/65535)` per channel (multiply), so a brick texture over a vertical sunset gradient gives a lit brick wall. The texture's own color setting is ignored.
  - **mode 2 mask:** the texture's `v` is the **alpha** of the base paint: the gradient shows through the texture's lit regions (a gradient seen through a chain-link fence, or snow drifting over a gradient). `out_alpha = base_alpha · v/65535`.
- **Text.** `TCOLOR slot` works (Hershey glyph strokes are strokes). Textured text is legible only when scale is much smaller than the glyph; encoders SHOULD NOT texture text smaller than 12 units.
- **Not supported:** textures inside `LINGRAD` stops, and texture as a `MARKERS` or `SYMDEF` color override beyond what inheriting the current paint already gives.

## C.6 Fallbacks (all deterministic)

| situation | result |
|---|---|
| decoder does not know op `26` (v1 decoder, or an older version-2 decoder), slot preceded by `COLOR` average | flat average color (the encoder's fallback) |
| ... and no preceding `COLOR` | the slot is undefined; the Python reference draws an undefined slot as **magenta** (`render.py` line 211), which is why encoders SHOULD emit the average `COLOR` |
| known op, **unknown preset id** | flat color = the **mean of the colors given** (equal weights), or, if none given, the theme `shade` role |
| known preset, texture over the **LOD** limit (§C.8) or budget | the preset's **flat average**: the preset row's stored **average RGBA** (4 B). Rendering the catalog showed that a mix of the palette colors is a poor predictor of the real mean (stone joints, holes, grain), so the library generator computes the average from the reference render over a 16 × 16-cell area at the default scale and stores it in the row |
| texture over a gradient (modes 1, 2) falling back | mode 1 → base paint scaled by the average lightness; mode 2 → base paint at `avg_v` alpha |
| `speed` on a preset that is not flow-capable | ignored (still) |
| unknown mask bit | ignored; length lets the decoder skip the op |

The flat average is part of the registry row, so every decoder falls back to the **same** color. The prototype writes it to `textures-v1.json` (`avg_rgba`) and shows it as the chip on every block of the index.

## C.7 The catalog (100 presets: 63 core, 37 extended)

Ids are 1 B. **Core (1–63)** is the tier every app MUST render correctly and must pass the per-preset vector. **Extended (64–100)** presets are in the always-bundled reference library and SHOULD render; a receiver that lacks a row falls back to the flat average (§C.6). Ids 101–127 are reserved (still 1 B). Default scale is in grid units at N = 1; "(through)" colors are transparent holes showing what is behind the shape. "Flow" marks presets that accept a `speed` (§C.8). Colors are default **natural** colors except where "theme ink" is shown. Presets may have up to three layers (§C.3). Numeric rows (layer list, variant code, angle, amount, ramp, average RGBA, RGB) live in `spec/library/textures-v1.json` and are fixed by the §C.10 vectors; the table below is the design intent and the family assignment.

| id | name | category | family · variant | recipe | default scale (units) | colors (default) | tier | flow |
|---:|---|---|---|---|---:|---|---|:-:|
| 1 | `oak` | Woods | S·warped | wide warped rings, medium contrast | 24 | tan / brown / dark brown | core |  |
| 2 | `pine` | Woods | S·warped+X | tight warp plus sparse oval knots | 28 | pale yellow / orange-brown | core |  |
| 3 | `walnut` | Woods | S·warped | fine warp, low scale, dark | 20 | dark brown / brown / near-black | core |  |
| 4 | `plywood` | Woods | S·cathedral | three plies of parabolic (cathedral) arcs | 30 | light tan / tan | core |  |
| 5 | `end-grain` | Woods | S·radial | concentric rings plus a few radial checks | 40 | tan / brown | core |  |
| 6 | `bark` | Woods | N·ridged | ridged anisotropic fBm, 4 octaves | 16 | dark brown / grey-brown / black | core |  |
| 7 | `brushed` | Metals | S·linear fine | very fine stripes, low-contrast noise | 2 | silver / light grey | core |  |
| 8 | `polished` | Metals | N·smooth | one-octave streaks, aspect 8:1 | 64 | white / silver / grey | core |  |
| 9 | `diamond-plate` | Metals | L·diamond dome | staggered 45° raised diamonds with highlight | 12 | grey / light grey | core |  |
| 10 | `perforated` | Metals | L·stagger hole | round holes on a 60° stagger | 8 | grey / dark (through) | core |  |
| 11 | `galvanized` | Metals | C·F1 flat | spangle crystals, per-cell shade, fine grain | 14 | silver / grey / white | core |  |
| 12 | `corrugated` | Metals | S·sine | sine-profile shading of ribs | 10 | grey / light grey | core |  |
| 13 | `rust` | Metals | N+X | mottled fBm threshold with flecks | 18 | orange-brown / dark brown / grey-brown | core |  |
| 14 | `brick-running` | Stone and masonry | L·bond running | running bond, 2:1 bricks, per-brick tint | 16 | red-brown / dark red / mortar grey | core |  |
| 15 | `brick-stack` | Stone and masonry | L·bond stack | stack bond | 16 | red-brown / dark red / mortar grey | core |  |
| 16 | `brick-herringbone` | Stone and masonry | L·bond herringbone | herringbone at 45° | 16 | red-brown / dark red / mortar grey | core |  |
| 17 | `brick-flemish` | Stone and masonry | L·bond flemish | alternating header and stretcher | 16 | red-brown / dark red / mortar grey | core |  |
| 18 | `cobble` | Stone and masonry | C·F2-F1 | rounded stones, joints from cell edges, per-cell tint | 18 | grey / dark grey / brown-grey | core |  |
| 19 | `slate` | Stone and masonry | C·F1 + N | angular low-jitter plates with layering | 20 | blue-grey / dark grey | core |  |
| 20 | `marble` | Stone and masonry | N·ridged warped | thin warped veins | 48 | white / light grey / grey | core |  |
| 21 | `granite` | Stone and masonry | X·disc | speckles in three sizes over soft noise | 6 | pink-grey / black / white | core |  |
| 22 | `concrete` | Stone and masonry | N+X | fine fBm with small pores | 8 | grey / light grey / dark grey | core |  |
| 23 | `tile-square` | Stone and masonry | L·rect grout | square tiles with grout lines | 24 | white / light grey (grout) | core |  |
| 24 | `tile-hex` | Stone and masonry | L·hex grout | hexagonal tiles with grout | 24 | white / light grey (grout) | core |  |
| 25 | `stucco` | Stone and masonry | N·rough | high-frequency value noise with flecks | 4 | cream / tan | core |  |
| 26 | `gravel` | Ground and terrain | X·ellipse | dense ellipses in three sizes, per-stone tint | 6 | grey / tan / dark grey | core |  |
| 27 | `sand` | Ground and terrain | X·disc fine | fine grains over a faint ripple | 3 | tan / light tan / brown | core |  |
| 28 | `dirt` | Ground and terrain | N+X | fBm with small clods | 10 | brown / dark brown / tan | core |  |
| 29 | `mud` | Ground and terrain | N·smooth | smooth fBm, wet sheen, few cracks | 12 | dark brown / brown / near-black | core |  |
| 30 | `rock` | Ground and terrain | N·ridged + C | five-octave ridged noise with facets | 24 | grey / dark grey / brown-grey | core |  |
| 31 | `snow` | Ground and terrain | N·soft + X | very low contrast with sparkle | 10 | white / pale blue / pale grey | core |  |
| 32 | `ice` | Ground and terrain | C·F2-F1 sparse | sparse crack lines over soft noise | 24 | pale blue / white / blue | core |  |
| 33 | `weave-plain` | Fabrics | W·plain 1/1 | plain weave | 4 | cream / beige | core |  |
| 34 | `twill` | Fabrics | W·twill 2/1 | diagonal twill | 4 | blue-grey / grey | core |  |
| 35 | `denim` | Fabrics | W·twill 3/1 + N | warp and weft colors, fade noise | 3 | indigo / light indigo / white weft | core |  |
| 36 | `knit` | Fabrics | L·stitch V | stockinette V columns | 8 | wool beige / darker beige | core |  |
| 37 | `burlap` | Fabrics | W·plain rough | coarse irregular plain weave | 10 | tan / brown / dark brown | core |  |
| 38 | `carbon-fiber` | Fabrics | W·twill 2/2 | 2/2 twill with sheen stripe | 6 | black / charcoal / dark grey | core |  |
| 39 | `mesh` | Fabrics | W·open | open plain weave with holes | 5 | grey / black (through) | core |  |
| 40 | `water-ripple` | Liquids | N·warped sine | domain-warped bands with highlights | 20 | blue / light blue / white | core | yes |
| 41 | `waves` | Liquids | S·sine rows | sine rows, phase noise, crest highlights | 24 | deep blue / blue / white | core | yes |
| 42 | `foam` | Liquids | X·ellipse | overlapping bubbles over soft noise | 8 | white / light blue / pale | core | yes |
| 43 | `grass` | Foliage | X·blade | thin near-vertical blades, two densities | 8 | green / dark green / yellow-green | core |  |
| 44 | `leaves` | Foliage | X·oval | oval leaf stamps with orientation and tint | 14 | green / dark green / olive | core |  |
| 45 | `moss` | Foliage | X·disc fine | dense fine dots over soft noise | 5 | green / olive / yellow-green | core |  |
| 46 | `hedge` | Foliage | C·F1 clumps | clump cells with fine sub-noise | 16 | dark green / green / near-black | core |  |
| 47 | `chain-link` | Industrial | L·wire diamond | diamond wire mesh, wire width param | 14 | silver / grey (through) | core |  |
| 48 | `grating` | Industrial | L·bars | long load bars with cross bars | 12 | dark grey / grey (through) | core |  |
| 49 | `expanded-metal` | Industrial | L·slit diamond | staggered diamond slits | 16 | grey / dark (through) | core |  |
| 50 | `rivets` | Industrial | L·stagger dome | staggered domed heads with highlight | 12 | grey / light / dark | core |  |
| 51 | `tread` | Industrial | L·chevron | raised anti-slip chevron bars | 14 | dark grey / grey / light | core |  |
| 52 | `marsh` | Map and technical | X·glyph tuft | tuft plus three dashes on a regular grid | 24 | theme ink on paper (blue-green tuft) | core |  |
| 53 | `forest` | Map and technical | X·glyph tree | round and conifer symbols on a grid | 20 | theme ink on paper (green) | core |  |
| 54 | `urban` | Map and technical | L·blocks | dense small block fill with jitter | 12 | theme ink / paper | core |  |
| 55 | `contours` | Map and technical | N·isoline | iso-lines of three-octave fBm, every 5th heavier | 64 | theme ink (brown) on paper | core |  |
| 56 | `hatch` | Map and technical | S·hatch | single-angle lines (default 45°) | 6 | theme ink on paper | core |  |
| 57 | `crosshatch` | Map and technical | S·hatch ×2 | two sets (default 45° and −45°) | 6 | theme ink on paper | core |  |
| 58 | `stipple` | Map and technical | X·disc | uniform random dots, density param | 4 | theme ink on paper | core |  |
| 59 | `dots` | Map and technical | L·dot grid | regular dot grid (halftone look) | 6 | theme ink on paper | core |  |
| 60 | `section-general` | Map and technical | S·hatch | ISO 128-50 / ANSI 31 general section, 45° lines | 6 | theme ink on paper | core |  |
| 61 | `camo` | Miscellaneous | N·posterize | three-band posterized fBm (variants: woodland, desert, urban) | 40 | olive / brown / black | core |  |
| 62 | `clouds` | Miscellaneous | N·soft | five-octave soft sky blend | 80 | blue / white | core | yes |
| 63 | `honeycomb` | Miscellaneous | L·hex outline | hexagon cells with cell wall | 10 | amber / dark amber | core |  |
| 64 | `maple` | Woods | S·warped | pale, fine, low-contrast warp | 22 | cream / light tan | ext |  |
| 65 | `cherry` | Woods | S·warped | reddish, medium warp | 22 | red-brown / dark red-brown | ext |  |
| 66 | `bamboo` | Woods | S·linear + nodes | long fine lines with periodic nodes | 20 | straw / olive-tan | ext |  |
| 67 | `plank-floor` | Woods | L·planks + S | staggered planks with grain and gaps | 32 | tan / brown / dark gap | ext |  |
| 68 | `driftwood` | Woods | N·ridged + S | bleached, cracked, ridged grain | 20 | grey / pale tan / brown | ext |  |
| 69 | `hammered` | Metals | C·F1 dimple | dimples shaded by cell distance | 14 | copper / dark copper / highlight | ext |  |
| 70 | `verdigris` | Metals | N+X | two-tone patina over metal | 18 | green-teal / copper / pale green | ext |  |
| 71 | `flagstone` | Stone and masonry | C·F2-F1 | irregular large slabs, wide joints | 36 | grey / tan / dark grey | ext |  |
| 72 | `limestone-block` | Stone and masonry | L·bond running | large blocks, soft noise, narrow joints | 32 | cream / grey / pale tan | ext |  |
| 73 | `terrazzo` | Stone and masonry | X·chip | chips of random size and tint in matrix | 8 | white / grey / terracotta | ext |  |
| 74 | `adobe` | Stone and masonry | N·rough + X | warm rough plaster with straw flecks | 6 | tan / brown / pale | ext |  |
| 75 | `cracked-earth` | Ground and terrain | C·F2-F1 | polygonal desiccation cracks | 24 | tan / brown / dark crack | ext |  |
| 76 | `dunes` | Ground and terrain | S·warped wave | wind ripples and slip faces | 32 | light tan / tan / brown | ext |  |
| 77 | `basket` | Fabrics | W·basket 2/2 | 2/2 basket weave | 6 | beige / brown | ext |  |
| 78 | `tweed` | Fabrics | W·twill + X | twill with colored flecks | 5 | grey / brown / rust fleck | ext |  |
| 79 | `tartan` | Fabrics | S·bands ×2 | crossing color bands (sett param) | 32 | red / green / navy / black | ext |  |
| 80 | `caustics` | Liquids | C·F2-F1 warped | light network at the bottom of a pool | 24 | blue / white | ext | yes |
| 81 | `rain-ripples` | Liquids | X·ring | random concentric ripples | 16 | grey-blue / white | ext | yes |
| 82 | `lava` | Liquids | N·ridged + warp | glowing cracks over dark crust | 30 | black / red / orange | ext | yes |
| 83 | `lawn-stripes` | Foliage | S·square soft | mown light/dark bands over grass | 24 | green / dark green | ext |  |
| 84 | `pine-needles` | Foliage | X·blade long | long needles at random angles | 12 | olive / brown / dark green | ext |  |
| 85 | `welded-wire` | Industrial | L·rect wire | square welded wire mesh | 12 | grey / dark (through) | ext |  |
| 86 | `safety-stripes` | Industrial | S·square 45° | hazard stripes (marching with speed) | 16 | yellow / black | ext | yes |
| 87 | `rubber-mat` | Industrial | L·dome grid | raised round bumps | 10 | black / dark grey | ext |  |
| 88 | `section-steel` | Map and technical | S·hatch ×2 | ANSI 32 steel: paired 45° lines | 6 | theme ink on paper | ext |  |
| 89 | `section-bronze` | Map and technical | S·hatch + dash | ANSI 33 bronze/brass: lines with dashes | 6 | theme ink on paper | ext |  |
| 90 | `section-rubber` | Map and technical | S·hatch dense | ANSI 34 rubber/plastic: dense 45° | 4 | theme ink on paper | ext |  |
| 91 | `section-insulation` | Map and technical | S·zigzag | batt insulation: sine/zigzag | 8 | theme ink on paper | ext |  |
| 92 | `section-earth` | Map and technical | S·hatch + X | earth: short ticks plus dots | 8 | theme ink on paper | ext |  |
| 93 | `section-concrete` | Map and technical | X·disc+tri | concrete: dots and triangles | 8 | theme ink on paper | ext |  |
| 94 | `orchard` | Map and technical | X·glyph tree | regular small tree symbols | 14 | theme ink on paper (green) | ext |  |
| 95 | `fur` | Miscellaneous | X·blade fine + N | dense short hairs with tonal noise | 3 | brown / tan / dark brown | ext |  |
| 96 | `scales` | Miscellaneous | L·scale | overlapping circular scales | 10 | green / dark green / highlight | ext |  |
| 97 | `cork` | Miscellaneous | X·chip + N | speckled granules | 5 | tan / brown / dark | ext |  |
| 98 | `paper` | Miscellaneous | N·rough fine | faint fibre noise | 3 | off-white / cream | ext |  |
| 99 | `leather` | Miscellaneous | C·F1 + N | grain cells with creases | 6 | brown / dark brown / tan | ext |  |
| 100 | `halftone` | Miscellaneous | L·dot rot | rotated dot screen whose dot size follows a base tone | 6 | theme ink on paper | ext |  |

**Category counts:** Woods 6 + 5, Metals 7 + 2, Stone and masonry 12 + 4, Ground and terrain 7 + 2, Fabrics 7 + 3, Liquids 3 + 3, Foliage 4 + 2, Industrial 5 + 3, Map and technical 9 + 7, Miscellaneous 3 + 6 (core + extended). Brick bonds are four separate core ids so that "brick" is one byte, not a byte plus a variant; the `variant` field still switches camo palette (woodland, desert, urban), hatch pitch sets and tartan setts.

**Which tier, and why.** Core = what a radio card, a map, a diagram or an EmComm form is likely to need and what each of the six families can draw with no extra code: the common woods, metals, masonry, ground, fabrics, the three water looks, four foliage looks, five industrial looks, the map and hatch set, and camo, clouds and honeycomb. Extended = nice-to-have variations (more woods, more section hatches, fur, leather, paper) that are pure parameter rows. **Moving a preset between tiers is a registry edit, not a format change**, and ids never move once assigned.

**Section hatches (ISO 128-50 / ANSI Y14.2).** `section-general` (ANSI 31) is core. Steel (32), bronze/brass (33), rubber/plastic (34), insulation, earth and concrete are extended. Each is a stripe or scatter row at the standard 45° and a default pitch, in theme ink. Technical drawings (ADR 0013 `blueprint` theme, schematics) can use them as the fill for sectioned parts. `HATCH` (op 24) stays and costs less for the seven plain styles.

## C.8 Animation, LOD and render-cost limits

**Motion (static by default).** `speed` is a signed `s`, in **1/16 grid unit per second** along the texture's `+u` direction (the texture angle). 0 or absent = still, 0 B; positive moves with the angle, negative against it. Motion is **pure translation of texture space**: `u ← u − speed·t/16`, where `t` is the animation clock in milliseconds from the existing timeline (§5 `TIMELINE`), so the frame at time `t` is a deterministic function and a still renderer draws `t = 0`. No state evolves, so frames can be rendered out of order. Only **flow-capable** presets honor it: `water-ripple`, `waves`, `foam`, `caustics`, `rain-ripples`, `lava`, `clouds`, `safety-stripes` (marching hazard bands, the ADR 0016 flow idea applied to a fill). For every other preset `speed` is ignored. Typical values: ripples 8 (half a unit per second), clouds 2. A decoder with animation off, or one that cannot afford per-frame evaluation, holds phase 0 and draws the same texture still. Never a blank.

**Level of detail (normative, so all decoders flatten at the same point).** Let `scale_px` = scale × pixels per grid unit at the output size. If `scale_px < 3`, the texture is replaced by its **flat average** (a feature smaller than three pixels is noise). There is no upper limit (a very large scale just shows part of one feature).

**Budgets (ADR 0009 additions, same policy: stop texturing, use the flat average, show a notice, never reject).**

| limit | value |
|---|---|
| texture slots defined per stream | 32 |
| `TEXTURE` ops per chunk | 64 |
| field evaluations per render (shared by all textures; one evaluation = one `F(X, Y)`) | 8 000 000 (a 640 × 360 canvas fully textured is 230 400 per layer; a three-layer preset counts three evaluations per pixel, about 11 full-canvas textures) |
| fBm octaves | 5 (higher is clamped) |
| stamps per scatter cell | 4 |
| cellular search | 3 × 3 cells |
| primitives a vector-drawn texture may emit (hatch lines, lattice cells, weave threads) per instance | 20 000, counted in the existing 100 000 shape budget |
| animated textures re-evaluated per frame | 4 (the rest hold phase 0 for that frame) |
| texture quality hint (a **receiver setting**, not on air) | 0 full; 1 half-resolution evaluation (one sample per 2 × 2 pixels, replicated); 2 flat average for every texture |

A decoder MAY draw lattice, stripe and weave presets as vector primitives instead of per-pixel sampling, as long as the result matches `F` within anti-aliasing. **Low-power guidance.** A decoder MUST implement quality 0 and the flat-average fallback, and SHOULD offer quality 2 when the device is slow. Design target: the worst legal render (8 000 000 evaluations at ≤ 25 hashes each) stays within about 1.5 s on a 2020 phone-class core; this is a **target to measure** (`tex_budget_time`), not a measured fact. Evaluation is a handful of integer multiplies per hash, with no tables except the sine table and the three glyph stroke tables.

## C.9 Registry and id plan (all of this ADR)

| registry | id space | tiers and ranges | on-air cost |
|---|---|---|---|
| **textures** (`TEXTURE` `u preset`) | 0 custom (family byte in `variant`); **1–63 core**; **64–100 extended (assigned)**; 101–127 reserved core; 128–12287 future core (library rows, 2 B); 12288–16383 local/experimental (2 B, scoped as ADR 0013 §5.1); ≥ 16384 reserved | rows are `(layers (family, variant, amount, ramp, color indices, alpha), scale, angle, average RGBA, colors)` in `spec/library/textures-v1.json`; new rows arrive as ext 69 library objects (ADR 0013 §8–9) with **no decoder change** | 1 B for 1–127, 2 B above |
| **chart templates** (`CHARTX` `u tmpl`) | 0 none; 1–127 core (v1 uses 1–43); 128–12287 future; 12288–16383 local | `spec/library/chart-templates-v1.json` | 1 B / 2 B |
| **chart kinds** | 0–16 defined, 17–31 reserved | kind byte | 1 B |
| **`PRIM` kinds** | 1–22 defined (17, 18 reserved), 23–127 reserved core, 128–16383 library/local | `spec/library/prim-kinds-v1.json` | 1 B / 2 B |
| **units** (`u uq`) | 1–25 frozen (§A.5), **26–89 assigned (§D.3)**, 90–127 reserved core; 128–255 = a core id + 128 (the lock flag, never an id); library units ≥ 256 | `spec/library/units-v1.json` | 1 B (2 B with the lock flag or for library ids) |
| **unit systems, number formats, time zone** (ADR 0013 switches 11, 13–19) | 11: 0 default, 1 SI, 2 US, **3 aviation, 4 maritime**; 13 number format 0–7; 14 hours; 15 unit names; 16 prefix scaling; **17 viewer time zone** (§D.5, §D.7); **18 emoji style** (§E.7); **19 emoji art** (§F.8); **20 high contrast, 21 colour-blind safe, 22 show descriptions** (§I.6) | render-only, `spec/library/units-v1.json` | 0 B when omitted |
| **gauge presets, ramps** | per-kind small enums (§A.12, §B.4) | | 1 B |
| **DATASET kv keys** | 48–54 registered here (§A.7) | the existing "registered" range 48–95 | 0 B for existing data |
| **ops** | `26 TEXTURE`, `1E TFX`, `6B CHARTX`, `6C PRIM`, `6D MATH`, `6E DIAGRAM`, `6F ALT` | free slots checked against `appendix-opcodes.md` and ADRs 0014–0016 | length-prefixed |
| **library objects** | `dxcc-v1`, `bandplan-v1`, `hazard-colors-v1`, glyph tables, sine table, Viridis stops, library 9 v2, library 10 v2 | signed, hashed, append-only (ADR 0004, ADR 0013 §8) | 0 B on air |
| **emoji** (lexicon table `emoji`, ext 66 payload version 2) | index 1–15 one byte, 16–2047 two bytes; 1–193 assigned (§E.4) | `lexicon-v2.json` (the table and the pinned reference set, §E.3) | 1 B / 2 B |
| **stickers** (`USE` symbol ids, library 12) | core **1024–1087**, extended **1088–1216**, reserved 1217–1279, skin-tone ids **1280–1369** (`1280 + 5k + tone − 1`), one-ink tint **+512** (1536–2047) (§F.3) | `spec/library/stickers-v1.json` (library 12), `sticker-unicode-v1` (id → Unicode, 572 B) | 2 B id |
| **`lib_caps` bits** (ADR 0013 §14.7) | this ADR asks for **bit 6 `parametric`** (CHARTX, PRIM, TFX), **bit 7 `textures`**, **bit 8 `emoji`** (a reference-set variant is bundled), **bit 9 `stickers`** (library 12), **bit 10 `math`** (`MATH` and library 16) and **bit 11 `graph`** (`DIAGRAM`) | bits 6–63 are "reserved, ignore when unknown" today | 0 B |
| **math** (`MATH` tokens, library 16) | SYM1 tokens `80`–`E8` = library-16 symbols 0–104 (append-only; `E9`–`FF` reserved; the library also holds 6 ASCII operator glyphs); tags `00`–`17` and `18`–`1C` assigned, `1D`–`20` reserved; accent kinds 1–17, delimiter codes 0–14, matrix kinds 0–5, function ids 0–31, style ids 1–5 and 8–11, space kinds 0–5 | `spec/library/math-glyphs-v1.json` (library 16, 3 922 B packed) | 1 B per token |
| **diagram** (`DIAGRAM`) | templates 0–6 assigned (7–127 reserved core, 128+ library); algorithms 0–4; directions 0–3; routing 0–2; node shapes 0–31 (0–15 flowchart, 16–30 symbols, 31 library) | `spec/library/graph-templates-v1.json`, `trig64-v1` (two 64-entry tables) | 1 B / 2 B |
| **accessibility** (`ALT`, switches 20–22) | roles 0–14 (15–127 reserved); switch 20 default 2, 21 and 22 default 0 | `spec/library/a11y-phrases-v1.json` (English; other languages are rows) | 0 B unless alt text is given |

Namespace rules follow ADR 0013 §14.3: third-party tables use a namespace id; **ids are never reused**; a deprecated preset keeps its id and may be marked withdrawn.

## C.10 Conformance vectors for textures

Vectors are checked into `spec/library/vectors-textures.json` (and `conformance/valid/tex_*`). Python and Rust MUST match **bit for bit on `F` and on the color map**, and within the reference-renderer tolerance (stated output size, 1 px anti-aliasing) on pixels.

| vector | proves |
|---|---|
| `tex_hash_kat` | `lowbias32` and `H` known answers (64 inputs including negative indices and seed 0 / 0xFFFFFFFF) |
| `tex_sin_table` | the Q15 table hash and rotation of 8 sample points at 16 angles |
| `tex_vnoise_kat` | 256 Q16.16 sample points, value noise, seeds 0, 1, 12345 |
| `tex_fbm_kat` | octaves 1–5, ridged, turbulence, warp |
| `tex_cell_kat` | modes 0–3, jitter 0, 0.5, 0.9, 1.0, including F2 near a cell edge |
| `tex_family_n`, `_c`, `_l`, `_s`, `_w`, `_x` | one KAT per family variant (every variant listed in §C.4) |
| `tex_preset_<id>` × **100** | for each preset: 32 × 32 `(v, ch)` samples at Q16.16 points `(k, l)`, seed 0, defaults, plus the colors after the color map (SHA-256 of the 16-bit LE field and of the RGBA bytes). Core 1–63 are **required**; extended 64–100 are **required for the reference library** and advisory for third-party decoders |
| `tex_anchor_seam` | two adjacent shapes with the same slot show one continuous pattern (sampled across the shared edge) |
| `tex_rotate_scale` | angles 0, 256, 100 and scales at N = 1 and N = 8 agree with the equivalent N = 1 drawing |
| `tex_mode_tint`, `tex_mode_mask` | multiply over a `LINGRAD`, and alpha mask of a `RADGRAD` |
| `tex_alpha`, `tex_alpha_scope` | a textured fill combines paint and scope opacity, repeated `ALPHA` sets the same value, and `POP` restores the parent opacity |
| `tex_stroke_lstyle` | a textured stroke with `LSTYLE` ladder (6) and dash (1), and `tones` naming a texture slot |
| `tex_text` | `TCOLOR` texture slot on 24-unit text |
| `tex_fallback_avg` | a decoder without op `26` draws the encoder's `COLOR` fallback; the byte sequence `COLOR` then `TEXTURE` is accepted by the Python and Rust decoders and the later definition wins |
| `tex_unknown_preset` | id 120 → mean of given colors; none given → theme `shade` |
| `tex_lod_flat` | `scale_px` 2.9 vs 3.0: flat vs textured, identical in both decoders |
| `tex_budget` | 8 000 001 evaluations: texturing stops, flat average used, notice shown, nothing rejected |
| `tex_motion_still` | `speed` set, t = 0 equals the static texture byte for byte |
| `tex_motion_t` | frame at t = 2 s equals the static texture shifted by `speed·2/16` units along the angle, for each flow-capable preset |
| `tex_motion_ignored` | `speed` on `oak` is ignored |
| `tex_absent_budget` | CI: no existing stream or card gains a byte (no `TEXTURE` op appears unless used) |
| `tex_bytes` | the §C.11 byte counts measured |

## C.11 Byte-budget examples

All values below are **design** arithmetic (§C.2); the `tex_bytes` vector measures them. The hand-drawn numbers are **estimates**, not measurements: this round skipped building them.

| scene | hand-built today | this ADR |
|---|---|---|
| A brick wall rectangle, running bond, default look | a `PATTERN` tile of about 10 rectangles and joints plus its use: about **60–120 B** (est.) | `TEXTURE slot, 14` = **5 B**, + `FILL` 2 B; **7 B**. With a fallback `COLOR` for old receivers: **12 B** |
| Oak board, rotated 10°, seed 3 | about 30 curved grain strokes: about **150–400 B** (est.) | 5 + seed 1 + angle 2 = **8 B** + `FILL` 2 B = **10 B** |
| A pond: `water-ripple` flowing, gradient tint over a sky gradient | not expressible (no motion on a fill) | slot with base (mode 1) 2 B + speed 1 B + preset: 5 + 3 = **8 B** + `FILL` 2 B |
| A footprint area on a map: `forest` in theme ink | `PATTERN` of tree glyphs: about **80–150 B** (est.) | **5 B** + 2 B |
| A chain-link fence band across a photo placeholder, gradient visible through it | not expressible (no mask) | `chain-link`, mode 2 over a `LINGRAD`: 5 + 2 = **7 B** + `FILL` 2 B |
| A textured line: ladder line with brushed metal | not expressible | `LSTYLE 6` (ADR 0016, 1 B) + `STROKE` texture slot (`TEXTURE` 5 B + 2 B) |

# Section D. SCIENTIFIC UNITS, LOCALIZATION AND AUTO-CONVERSION

*(Added at Matthew's request after the first draft; the visual index is `primitives-index/units-index.png`, the reference converter is `primitives-index/units.py`, exact expected values are in `vectors-units.json`.)*

## D.1 Goal, in plain terms (recommended defaults first)

> The card says "25 kt, −4.5 °C, 1013.2 hPa, 120 km". A viewer in Texas sees **29 mph, 23.9 °F, 29.92 inHg, 74.6 mi**. A pilot sees **25 kt, −4.5 °C, 1013.2 hPa, 64.8 nmi**. A viewer in Germany sees **46 km/h, −4,5 °C, 1013,2 hPa, 120,0 km**. Nobody had to send three versions. The sender sends the number once, in a **declared, exactly convertible unit**, and each receiver prints it the way its operator likes. A sender who really means "14.074 MHz" or "74.6 mi" sets a **lock** and every viewer sees exactly that unit. The same holds for time: a card that says **14:32 UTC** reads **9:32 AM** to a viewer in UTC−5 unless the sender **tagged a zone** (then it reads as sent). Two things never convert at all: **wavelength** ("the 20 m band" stays 20 m for everyone, never 65.6 ft) and **frequency**, which is never turned into a wavelength or back. Whenever the viewer *did* convert something, the card says so and one tap shows the original (§D.15).

Recommended defaults (all overridable): the viewer's own setting decides (§D.5); a new install picks **metric** with **UTC 24 h** and the number format of the device region; **radio quantities never convert by region** (frequency stays Hz with an automatic prefix, power stays W/dBm); **an untagged time is shown in the viewer's own time zone, a tagged or locked time as sent** (§D.7); **a visible "converted" indicator and a one-tap "show original"** are always on (§D.15, decided by Matthew). Cost: **0 B** when the field uses the default unit of its typed slot, **1 B** in a drawing op (`CHARTX`, `PRIM`), **2 B** (+ framing once) to qualify a slot or tag a zone on a card.

## D.2 Rules

1. **The wire is canonical.** A typed value is stored in the unit its ADR 0013 type declares (SI, or an existing alpha unit such as kt, hPa×10, °C×10, 100 Hz) or in the unit a chart/PRIM field names. **Nothing about the viewer is on air.** Conversions are **exact rational arithmetic** on the factor table (§D.4); there is no floating point and no platform locale library in the normative path.
2. **The receiver renders in the viewer's profile** (§D.5): unit system, number format, date order, 12 h/24 h, symbols or names, prefix scaling.
3. **A lock disables conversion for one field.** Locked means: print the **sent unit** (and the sent fixed prefix, no auto-scaling). Digits still follow the number format (a locked `14.074 MHz` shows `14,074 MHz` to a German viewer); identifiers (callsigns, grid squares, band names such as `20m`, RST, contest serials) are **not numbers** and are never reformatted.
4. **Only typed numeric values convert.** A `str` slot or a chart title is text and is shown exactly as sent. That is also the escape hatch: if you want an unchangeable "14.074", send it as a string (costs the characters).
5. **Unknown means as-sent.** An unknown unit id, an unknown zone code or a dimension mismatch shows the value as sent with its `UNIT` string, never an error (§D.11).
6. **Time follows the zone rule.** `utc` and `date` stay UTC on the wire. An **untagged** time is localized to the viewer's zone; a time **tagged** with a zone (or locked) is shown as sent (§D.7).
7. **Wavelength is locked by kind.** A quantity that is a wavelength or a band designation (unit id 46 `m(λ)`, a type with role `wavelength`) is never converted to ft or any other unit, whatever the viewer's unit system. **Frequency never converts to wavelength and wavelength never converts to frequency**: there is no contextual conversion and no `c / f` anywhere in the format (§D.6).
8. **Conversions are announced and reversible.** Whenever a value is shown in a unit or zone other than the one sent, the viewer MUST show an indicator and offer "show original"; the original is always recomputed from the untouched wire value (§D.15).

## D.3 The unit registry (1 B)

A **unit field** is `u uq`: `uq = id` (1–127) for an unlocked unit, `uq = id + 128` for the same unit **locked**, `uq = 0` for "the default of this field". Ids 128–255 are therefore never unit ids; library units start at 256 (2 B). Ids **1–25 are frozen** from §A.5; 26–89 are assigned below; 90–127 are reserved core.

Each row gives the unit's **exact** relation to the dimension's canonical unit: `canonical = v · factor + offset` (rational). `dp` is the default number of decimals (what `fmt` decimals 15 means). "prefix: yes" means the SI prefix auto-scaler may scale it (§D.8); "alias" means the id is a legacy or very common pre-scaled form of a base unit plus a fixed prefix (so it is never prefix-scaled again).

| id | symbol | name | dimension | 1 unit = (canonical) | dp | prefix |
|---:|---|---|---|---|---:|---|
| 1 | Hz | hertz | FREQ | 1 Hz | 0 | yes |
| 2 | W | watt | POWER | 1 W | 1 | yes |
| 3 | V | volt | VOLT | 1 V | 1 | yes |
| 4 | A | ampere | CURR | 1 A | 1 | yes |
| 5 | Ω | ohm | RES | 1 Ω | 1 | yes |
| 6 | dB | decibel | REL | 1 dB | 1 |  |
| 7 | dBm | decibel-milliwatt | LEVEL | 1 dBm | 1 |  |
| 8 | dBi | decibel isotropic | GAIN | 1 dBi | 1 |  |
| 9 | % | percent | RATIO | 1/100 1 | 0 |  |
| 10 | °C | degree Celsius | TEMP | 1·v + 5463/20 K | 1 |  |
| 11 | m | metre | LEN | 1 m | 0 | yes |
| 12 | km | kilometre | LEN | 1000 m | 1 | alias |
| 13 | s | second | TIME | 1 s | 0 | yes |
| 14 | min | minute | TIME | 60 s | 0 |  |
| 15 | kt | knot | SPEED | 463/900 m/s | 0 |  |
| 16 | SWR | standing-wave ratio | SWR | 1 SWR | 2 |  |
| 17 | hPa | hectopascal | PRESS | 100 Pa | 1 | alias |
| 18 | mm | millimetre | LEN | 1/1000 m | 1 | alias |
| 19 | SFI | solar flux unit | SFI | 1 SFI | 0 |  |
| 20 | nT | nanotesla | FIELD | 1/1000000000 T | 0 | alias |
| 21 | QSO | contact | COUNT | 1 QSO | 0 |  |
| 22 | kHz | kilohertz | FREQ | 1000 Hz | 1 | alias |
| 23 | MHz | megahertz | FREQ | 1000000 Hz | 3 | alias |
| 24 | dBc | decibel relative to carrier | REL | 1 dB | 1 |  |
| 25 | ° | degree (angle) | ANGLE | 1 deg | 0 |  |
| 26 | GHz | gigahertz | FREQ | 1000000000 Hz | 3 | alias |
| 27 | mW | milliwatt | POWER | 1/1000 W | 0 | alias |
| 28 | kW | kilowatt | POWER | 1000 W | 2 | alias |
| 29 | dBd | decibel dipole | GAIN | 1·v + 43/20 dBi | 1 |  |
| 30 | dBW | decibel-watt | LEVEL | 1·v + 30 dBm | 1 |  |
| 31 | dBµV | decibel-microvolt (50 Ω) | LEVEL | 1·v − 107 dBm | 1 |  |
| 32 | S | S-unit, HF | LEVEL | 6·v − 127 dBm | 0 |  |
| 33 | S(V) | S-unit, VHF and up | LEVEL | 6·v − 147 dBm | 0 |  |
| 34 | ppm | parts per million | RATIO | 1/1000000 1 | 1 |  |
| 35 | ppb | parts per billion | RATIO | 1/1000000000 1 | 1 |  |
| 36 | K | kelvin | TEMP | 1 K | 1 |  |
| 37 | °F | degree Fahrenheit | TEMP | 5/9·v + 45967/180 K | 1 |  |
| 38 | cm | centimetre | LEN | 1/100 m | 1 | alias |
| 39 | in | inch | LEN | 127/5000 m | 2 |  |
| 40 | ft | foot | LEN | 381/1250 m | 0 |  |
| 41 | yd | yard | LEN | 1143/1250 m | 0 |  |
| 42 | mi | statute mile | LEN | 201168/125 m | 1 |  |
| 43 | nmi | nautical mile | LEN | 1852 m | 1 |  |
| 44 | fm | fathom | LEN | 1143/625 m | 1 |  |
| 45 | FL | flight level (100 ft) | LEN | 762/25 m | 0 |  |
| 46 | m(λ) | metre, as a wavelength | WL | 1 m (kind-locked: no conversions at all) | 0 |  |
| 47 | m/s | metre per second | SPEED | 1 m/s | 1 |  |
| 48 | km/h | kilometre per hour | SPEED | 5/18 m/s | 0 |  |
| 49 | mph | mile per hour | SPEED | 1397/3125 m/s | 0 |  |
| 50 | ft/min | foot per minute | SPEED | 127/25000 m/s | 0 |  |
| 51 | ft/s | foot per second | SPEED | 381/1250 m/s | 1 |  |
| 52 | Pa | pascal | PRESS | 1 Pa | 0 | yes |
| 53 | kPa | kilopascal | PRESS | 1000 Pa | 2 | alias |
| 54 | inHg | inch of mercury (conventional) | PRESS | 3386389/1000 Pa | 2 |  |
| 55 | mmHg | millimetre of mercury | PRESS | 26664477483/200000000 Pa | 1 |  |
| 56 | psi | pound-force per square inch | PRESS | 8896443230521/1290320000 Pa | 2 |  |
| 57 | atm | standard atmosphere | PRESS | 101325 Pa | 3 |  |
| 58 | mbar | millibar | PRESS | 100 Pa | 1 |  |
| 59 | rad | radian | ANGLE | 180000000000000000/3141592653589793 deg | 3 | yes |
| 60 | ′ | arcminute | ANGLE | 1/60 deg | 1 |  |
| 61 | ″ | arcsecond | ANGLE | 1/3600 deg | 0 |  |
| 62 | mil | angular mil (NATO, 6400 per circle) | ANGLE | 9/160 deg | 0 |  |
| 63 | h | hour | TIME | 3600 s | 1 |  |
| 64 | d | day | TIME | 86400 s | 2 |  |
| 65 | ms | millisecond | TIME | 1/1000 s | 0 | alias |
| 66 | F | farad | CAP | 1 F | 1 | yes |
| 67 | H | henry | IND | 1 H | 1 | yes |
| 68 | S | siemens | COND | 1 S | 1 | yes |
| 69 | C | coulomb | CHARGE | 1 C | 1 | yes |
| 70 | J | joule | ENERGY | 1 J | 1 | yes |
| 71 | Wh | watt-hour | ENERGY | 3600 J | 1 | yes |
| 72 | Ah | ampere-hour | CHARGE | 3600 C | 1 | yes |
| 73 | T | tesla | FIELD | 1 T | 1 | yes |
| 74 | G | gauss | FIELD | 1/10000 T | 2 |  |
| 75 | Gy | gray | ABSD | 1 Gy | 2 | yes |
| 76 | rad(D) | rad (absorbed dose) | ABSD | 1/100 Gy | 1 |  |
| 77 | Sv | sievert | EQD | 1 Sv | 2 | yes |
| 78 | rem | rem | EQD | 1/100 Sv | 1 |  |
| 79 | Sv/h | sievert per hour | DOSERATE | 1 Sv/h | 2 | yes |
| 80 | rem/h | rem per hour | DOSERATE | 1/100 Sv/h | 1 | yes |
| 81 | Bq | becquerel | ACT | 1 Bq | 0 | yes |
| 82 | Ci | curie | ACT | 37000000000 Bq | 3 | yes |
| 83 | R | roentgen | EXPO | 129/500000 C/kg | 2 | yes |
| 84 | lx | lux | ILLUM | 1 lx | 0 | yes |
| 85 | fc | foot-candle | ILLUM | 1562500/145161 lx | 1 |  |
| 86 | cd | candela | CD | 1 cd | 0 | yes |
| 87 | lm | lumen | LM | 1 lm | 0 | yes |
| 88 | mm/h | millimetre per hour | RAIN | 1 mm/h | 1 |  |
| 89 | in/h | inch per hour | RAIN | 127/5 mm/h | 2 |  |

Notes on rows that are not obvious:

- **Gy and Sv, `rad(D)` and rem** are separate dimensions on purpose: a gray (absorbed dose) and a sievert (dose equivalent) are different quantities and **never convert into each other** (that needs a radiation weighting factor the viewer does not have). Gy ↔ rad(D) and Sv ↔ rem convert exactly (1 : 100). The angle unit `rad` (59) and the dose unit `rad(D)` (76) are different ids; both print `rad`, the id decides.
- **dBd, dBW, dBµV, S-units.** `dBi = dBd + 2.15` is the standard convention and is carried as the exact rational 43/20. `dBm = dBW + 30` is exact. `dBµV` uses the 50 Ω convention `dBµV = dBm + 107` (the exact 106.99 is not used: the receiver-industry convention is the integer 107). **S-units (ids 32, 33) are an affine view of dBm**: `dBm = 6·S − 127` on HF (S9 = −73 dBm, 6 dB per S-unit, IARU Region 1) and `6·S − 147` above 30 MHz (S9 = −93 dBm). Display rule: round `S` half away from zero; `S ≤ 0` prints `S0`; `1…9` prints `S1…S9`; above 9 prints `S9+N dB` with `N` = round(6·(S − 9)). A sender that means "S9+20" sends −53 dBm. **`dB` (6) and `dBc` (24) are labels, not convertible to each other or to the dBm family**, and `SWR` (16) has no conversion at all (return loss, reflection coefficient and SWR are computed by chart templates from R and X, not by unit conversion).
- **Linear ↔ logarithmic power** (W ↔ dBm/dBW) is the one non-rational conversion. It is allowed only between a *power* field and a *level* field the type declares as a pair, and uses the library table `pow10-v1`: `T[i] = floor(10^(i/100) · 10¹²)` for `i = 0…99` (100 entries, integer-derived). `mW = T[r] · 10^(q − 12)` for `dBm` in tenths `d = 100q + r`; the inverse picks the decade `q` by integer comparison and the `r` that minimises `|m − T[r]|` (ties to the lower). No `log` or `pow` call is used.
- **`m(λ)` (46)** is the *wavelength designation*: metres used as a wavelength ("20 m band", a λ field). It has its own dimension `WL`, so it **never converts to ft, mi or any other unit**, is **never prefix-scaled** (`0.7 m` stays `0.7 m`, not `700 mm`), prints `m`, and is locked in every unit system and by every viewer setting. A plain length of a few metres (an antenna boom) is `m` (11) and converts normally; the *sender's choice of id* is what marks a wavelength (the library types `band_m` and `wavelength` use 46 and declare role `wavelength`, §D.6). Id 46 was assigned in this draft only and has never shipped, so redefining it breaks nothing.
- **`inHg`** uses the conventional 1 inHg = 3386.389 Pa; **`mmHg`** 133.322387415 Pa; **`psi`** = lbf/in² with `lbf = 0.45359237 kg · 9.80665 m/s²` exactly; **`rad`** uses the library constant `pi-v1 = 3141592653589793/10¹⁵`; **`FL`** is 100 ft and prints `FL100` (three digits, display only); **`nmi`** prints `nmi` in the registry and `NM` is accepted as a display alias on charts (`nm` is nanometre and is never used for nautical miles).
- **Temperature** is affine: `K = °C + 273.15` and `K = (°F + 459.67) · 5/9` (the offset is stored as the exact rational). **Affine units cannot sit on a log axis**: such an axis falls back to the sent unit (vector `log_axis_affine`).
- **Alias ids (12, 17, 18, 20, 22, 23, 26, 27, 28, 38, 53, 65)** keep their numbers because ADR 0013 and §A.5 already use them; every other prefix is the auto-scaler's job, not a registry row.

## D.4 Exact conversion and rounding (normative)

Conversion of an integer or decimal wire value `n/10^e` from unit `A` to unit `B` of the same dimension:

```
canon = n/10^e · factor_A + offset_A            (exact rationals)
out   = (canon − offset_B) / factor_B
```

Implementations use **128-bit signed integers** (or arbitrary precision) for numerators and denominators; all factors have numerators and denominators below 2⁶² and wire values are below 2⁶³, so a product fits in 126 bits. Rounding to `d` decimals is **half away from zero on the exact rational**: `q = floor((2·|x|·10^d + 1) / 2)` computed in integers, sign restored. There is no intermediate rounding: the value is converted once and rounded once, at the end. Display of `−0.0` is `0.0` (the sign is dropped when the rounded integer is 0).

**Display decimals** are the unit's registry `dp`, or the `fmt` decimals when given. A converted value is **never shown with more digits than the registry `dp`** unless `fmt` asks for them, which is why 1013.2 hPa prints `29.92 inHg` and not `29.9208…`. **Locked** values print the sent decimals.

## D.5 Viewer profile, unit systems and precedence

The viewer's profile is a set of **receiver settings** (not on air). They reuse and extend the ADR 0013 §7.3 switches, which are render-only and cost 0 B when omitted:

| key | switch | values (this ADR extends 11 and 12 and reserves 13–17) |
|---:|---|---|
| 11 | unit system | 0 default, 1 SI (metric), 2 US customary, **3 aviation**, **4 maritime**. Values above 4 mean 0 |
| 12 | date format | 0 default, 1 ISO `YYYY-MM-DD`, 2 DMY, 3 MDY, **4 `D Mon YYYY`** |
| 13 | number format | 0 default (device region), 1–7 per §D.7 |
| 14 | hours | 0 default, 1 24 h (`14:32Z`), 2 12 h (`2:32 PM UTC`) |
| 15 | unit display | 0 default, 1 symbols, 2 names (§D.8) |
| 16 | prefix scaling | 0 default (automatic), 1 off (base units only) |
| 17 | viewer time zone (a **receiver** setting; a card's value is only a hint) | 0 device zone, 1 always UTC, 2–106 a fixed offset (§D.7 table) |

**Precedence, highest first:** (1) a **lock** on the field; (2) an explicit unit in the op (`uq`, series `unit`, UNITQ entry) *without* lock is the **sender's preferred display unit** and is used only if the viewer profile says "automatic" (0); (3) the **viewer's explicit setting** in the app; (4) the card's own switches 11–16 (the sender's hint, honoured when the viewer's setting is "automatic"); (5) the device region default. Rule 3 above rule 4 is a **clarification of ADR 0013 §14.5** (which says "the receiver applies the switch or its own default"): an operator who chose "metric" in settings is not overruled by a card. **Decided by Matthew (question 5): lock wins, then the viewer's setting, then the card's hint.** A **zone tag** on a time is the sender's lock for that time (§D.7).

**Roles.** A numeric type declares a **role** (the type table gains `unit`, `scale` and `role` columns, `spec/library/type-units-v1.json`): `temp`, `baro`, `speed`, `vspeed`, `distance`, `altitude`, `depth`, `visibility`, `precip`, `rainrate`, `dose`, `absdose`, `doserate`, `activity`, `illum`, or none. Types with no role (frequency, power, volts, amps, ohms, dB, percent, counts) **do not change with the unit system**; they only get prefix scaling. Per system, a role picks its unit (a threshold in canonical metres changes the unit at a size):

| role (declared by the type) | metric (1) | US customary (2) | aviation (3) | maritime (4) |
|---|---|---|---|---|
| `distance` (LEN) | m below 1000 m, km from 1000 m | ft below 1609.34 m, mi from 1609.34 m | nmi | m below 185.2 m, nmi from 185.2 m |
| `altitude` (LEN) | m | ft | ft | m |
| `depth` (LEN) | m | ft | ft | m |
| `visibility` (LEN) | m below 1000 m, km from 1000 m | mi | m below 5000 m, km from 5000 m | nmi |
| `speed` (SPEED) | km/h | mph | kt | kt |
| `vspeed` (SPEED) | m/s | ft/min | ft/min | m/s |
| `temp` (TEMP) | °C | °F | °C | °C |
| `baro` (PRESS) | hPa | inHg | hPa | hPa |
| `precip` (LEN) | mm | in | mm | mm |
| `rainrate` (RAIN) | mm/h | in/h | mm/h | mm/h |
| `absdose` (ABSD) | Gy | rad(D) | Gy | Gy |
| `dose` (EQD) | Sv | rem | Sv | Sv |
| `doserate` (DOSERATE) | Sv/h | rem/h | Sv/h | Sv/h |
| `activity` (ACT) | Bq | Ci | Bq | Bq |
| `illum` (ILLUM) | lx | fc | lx | lx |

Initial type rows: `freq` (9): Hz ×100, no role; `temp` (42): °C ×0.1, `temp`; `wind` (43): kt, `speed` (the direction is not a unit); `pressure` (44): hPa ×0.1, `baro`; `precip` (45): mm ×0.1, `precip`; `volt` (58): V ×0.1, none; `percent` (57): %; `snr` (8): dB; `elev_m`: m, `altitude`. A role never selects a unit of another dimension.

## D.6 Wavelength never converts; frequency never becomes wavelength

*(Matthew's decisions 2 and 3.)* Two rules, both **normative**:

1. **Metres used as a wavelength are locked by kind.** The 20 m band, "λ = 21.1 m", a band chart label, a wavelength column: these are **designations**, not lengths. They are carried as unit id **46 `m(λ)`** (dimension `WL`), or by a type whose role is `wavelength`, and a receiver MUST NOT convert them, MUST NOT prefix-scale them and MUST NOT apply a unit system to them. A US viewer sees `20 m`, not `65.6 ft`. The lock is implicit (it comes from the kind); `uq` lock bit 128 is accepted and means the same. The `band` type, band-named strings and chart row labels such as `20m` were already identifiers, not numbers (rule 3 of D.2), so nothing there changes.
2. **There is no frequency ↔ wavelength conversion.** A frequency in Hz is shown in Hz with a prefix (`14.074 MHz`), never as `21.3 m`; a wavelength is never shown as a frequency. Receivers MUST NOT compute `c / f`, and the earlier idea of a contextual `λ` unit that converts when a frequency is present is **dropped**. A sender who wants both writes both, as two typed fields (`14.074 MHz` and `20 m(λ)`).

What this leaves out on purpose: "0.5 λ" and similar fractions of a wavelength (antenna cards). They are plain text, a `str` slot or a chart label, and are shown exactly as sent; a template that wants to print them builds the string in the editor, where the frequency is known. That is also the whole meaning of "m/λ" in this ADR: nothing converts, so there is nothing to compute.

Cost: 1 B in a drawing op (the unit field `46`), the usual 2 B on a card slot; a library type fixes it for 0 B. A wavelength shown unchanged is **not a conversion**, so it never raises the indicator (§D.15). Vectors: `wavelength_locked`, `wavelength_unit46`, `freq_never_wavelength`, `wavelength_no_convert`, and the `band 20 m` row of every viewer in `render`.

## D.7 Number and date localization

**Number format (switch 13).** Digits are always `0–9` in v1 (other digit sets are out of scope: the Hershey stroke fonts have no glyphs for them, §14.5 of ADR 0013 already notes the script gap). The minus sign is U+2212 in the text model and draws as a hyphen-width dash in Hershey. A **leading `+`** is the `fmt` force-sign bit, not a locale feature.

| id | tag | decimal | grouping | style | date separator (DMY) | `1234567.5` |
|---:|---|---|---|---|---|---|
| 1 | en | `.` | , | 3 | `/` | 1,234,567.5 |
| 2 | de | `,` | . | 3 | `.` | 1.234.567,5 |
| 3 | fr | `,` | narrow no-break space | 3 | `/` | 1 234 567,5 |
| 4 | ch | `.` | ’ (U+2019) | 3 | `.` | 1’234’567.5 |
| 5 | in | `.` | , | 3;2 | `/` | 12,34,567.5 |
| 6 | plain | `.` | none | 3 | `-` | 1234567.5 |
| 7 | plainc | `,` | none | 3 | `/` | 1234567,5 |

Grouping applies only when `fmt` bit 8 is set (or the type says so, such as a QSO count) and the integer part has **at least 4 digits**; frequency and coordinates are never grouped. Indian grouping puts the first group at three digits and the rest at two (`12,34,567.5`).

**Dates.** The wire is unchanged: `date` is days since 2020-01-01. Switch 12 picks the order (`2026-11-28`, `28/11/2026`, `11/28/2026`, `28 Nov 2026`; the DMY separator comes from the number format, `.` for 2 and 4). Month and weekday names are English abbreviations in the core; localized names are a library row `locale-v1` (one row per language, 12 months + 7 weekdays) with no decoder change. A `date` with no time of day is a calendar date and **never shifts**.

**Time zones (normative; Matthew's decision 1).** The wire is **always UTC**: `utc` is minutes since 00:00 UTC and `date` is the UTC date. A time field may carry an optional **zone tag** `zq`, one byte, the same shape as the unit field `uq`:

| `zq` | meaning | displayed as |
|---:|---|---|
| 0 (or absent) | **untagged**: the sender did not specify a zone | **the viewer's zone**, with its offset label, e.g. `09:32 UTC−5` |
| 1 | **UTC, explicitly** | `14:32Z`, as sent, for every viewer |
| 2–106 | a **fixed offset** `(zq − 50) × 15` minutes from UTC (2 = UTC−12:00, 50 = UTC±0, 62 = UTC+3, 106 = UTC+14:00) | the sender's wall clock `09:32 UTC−5`, as sent |
| 107–127 | reserved | UTC as sent, with a notice |
| `zq + 128` | the same, **locked** (128 = locked untagged: UTC as sent) | as sent; nothing can change it |

1. **Untagged and unlocked → localize.** The receiver takes the UTC instant, adds the viewer's offset and prints the result with its **offset label** (`UTC−5`, `UTC+5:30`). The viewer's zone is the switch-17 setting: 0 = the device zone (the offset in force *at that instant*, from the platform's time-zone database, so daylight saving is right), 1 = always UTC, 2–106 = a fixed offset. Only the offset is used, never a zone name; a device MAY add its abbreviation (`EST`) after the label, which is not normative.
2. **Tagged or locked → as sent.** The tag is the sender's lock for that field: the viewer setting and the card's hint do not change it (precedence, D.5). A fixed offset prints the sender's wall clock with its offset label; `zq = 1` prints `14:32Z`. Tags are **fixed offsets, never zone names**, so every receiver prints the same text for the same bytes (a sender in daylight saving time tags `UTC−4`).
3. **The date moves with the time.** If the card carries a `date` for the time (a datetime pair declared by the type), both shift together: `14:32` on 2026-11-28 is `2026-11-28 09:32 UTC−5`, and `00:30` UTC becomes the previous date. A time without a date prints a day marker when it crosses midnight: `19:30 UTC−5 (−1d)`, `01:20 UTC+2 (+1d)`.
4. **The marker is always shown.** Every time prints either `Z` (UTC) or an offset label, so a reader can never mistake a localized time for UTC (Part 97 practice). 24 h prints `09:32 UTC−5`, 12 h (switch 14) prints `9:32 AM UTC−5`; midnight is `00:00Z` or `12:00 AM UTC`.
5. **What is tagged by default.** The library types for **contact and log times** (QSO time, net check-in, contest log), **space-weather and propagation times** and the **Part 97 identification template** declare `zq = 1` (UTC), so they are 0 B on air and never localize; a generic `utc` slot is untagged and localizes. A sender can always override with a tag (5 B for the first slot on a card via UNITQ, §D.9; 1 B in a drawing op). *This is a deliberate reading of "unless the sender specified a time zone": a library type that fixes UTC is the sender's specification.*
6. **Charts.** A time axis (`XTYPE` utc or date-time) follows the same rule: untagged data localize, **ticks are chosen on the display zone's clock** (hours on the local hour, including half-hour zones), the axis title may use the token `{z}` for the zone label, and a tagged axis (`unit`/`zq` on the axis field, or a template that fixes UTC) is not shifted. The library chart templates with UTC hours (`prop-heatmap`, `muf-curve`, `log-by-hour`, `solar-flux`, `snr-time`) declare `zq = 1`: a propagation chart's columns are UTC hours for everyone.
7. **Durations and dates.** `s`, `min`, `h`, `d` are lengths of time, not instants: no zone. A bare date never shifts (above).
8. **Old readers** print UTC as today; they do not know tags. A localizing reader and an old reader therefore show different clock faces for the same untagged bytes, which is exactly why the indicator exists (§D.15).

Vectors give the **viewer offset explicitly** (`viewer_offset_min`), so a conformance run never depends on the host's time-zone database (`time_render` ×15, `zone_code` ×5).

## D.8 Unit display and prefix auto-scaling

**Symbol or name (switch 15 or `fmt` bit 13).** Symbols come from the registry (`kHz`, `µSv/h`). Names (`kilohertz`, `kilometres`) come from the library row `unit-names-v1`; the core ships English with the US/UK spelling split (`kilometers`/`kilometres`) decided by the number-format region; plurals follow the language row (`1 mile`, `2 miles`). A decoder without the names row shows symbols.

**Prefix auto-scaling (normative).** Applies only to units marked "prefix: yes", only when the unit was **not** chosen by a role or locked, and only with `fmt` prefix mode 1 (automatic) and switch 16 = 0. Let `x` be the value in the **base** unit and `d` the decimals. Choose the prefix `P ∈ {p, n, µ, m, (none), k, M, G, T}` whose decade `3·floor(floor(log10|x|)/3)` (found by integer digit counts) is nearest below `|x|`, scale, **round to `d` decimals, and if the rounded mantissa is ≥ 1000 move to the next prefix** (so 999.96 µW prints `1 mW` after trimming, never `1000 µW`). Zero prints with no prefix. Frequency has its own fixed decimals per prefix so that `7.150 MHz` keeps its zero: Hz 0, kHz 1 (trailing zeros trimmed: `850 kHz`), MHz 3, GHz 3. All other prefixed values trim trailing zeros (`250 mW`, `1.5 kW`, `4.7 kΩ`). Fixed prefixes (`fmt` bits 4–6 and 11–12) override the scaler.

## D.9 Interaction with ADR 0013 slots, CHARTX axes and DATASET columns

- **ADR 0013 slots.** A typed slot's unit and role come from its type (D.5), so the default costs **0 B**. To override one slot on one card, add the **header extension key 8, `UNITQ`**: `u n`, then `n × (u slot_key, b q)` with `q = id` or `id + 128` for lock. An older reader skips unknown header keys by length (ADR 0013 §4.2 rule 3) and shows the value in the type's unit, which is **correct, just not the sender's preferred unit**. Cost: key 1 + len 1 + n 1 + 2 B per entry: **5 B for one slot**, **+2 B each** further (the "about 1 B" of the field itself plus its slot key). For a `utc`-typed slot the entry byte `q` is the **zone tag** `zq` (§D.7) instead of a unit id: `q = 1` pins UTC, `q = 2–106` a fixed offset, `+128` locks. A template may also fix `unit`, `lock` and `zq` per field in its library definition (0 B on air); this is how an aviation template locks altitude to feet and a log template pins UTC.
- **`CHARTX` axes.** Axis field `unit` (A.4 bit 4, now `u uq`) is the sender's *preferred display unit*; the DATASET declares the stored unit with the new key 55 `UNITID` (or the older `UNIT` string, which is never converted). Order of work in the receiver: (1) convert every value to the display unit as a **scaled integer with 9 fractional digits** (round half away from zero; a value that would exceed 2⁶² skips the point with a notice); (2) choose range and **nice ticks in the display unit** (so a speed axis reads 10, 20, 30 mph, not 16.09, 32.19 …); (3) format labels with §D.4 and the viewer's number format. Gridlines, marks (`marks` values are in the DATASET unit and are converted too), data labels and the legend use the same unit. Locked axes convert nothing. **Affine units on log axes** fall back to the sent unit.
- **Titles.** A title may contain the token `{u}`, replaced by the axis unit symbol (or name) after conversion: `Speed ({u})` reads `Speed (mph)` for one viewer and `Speed (kt)` for another. A literal title with the unit typed into it (`Speed (kt)`) is text and is **not** edited; encoders SHOULD use `{u}` whenever the unit may convert.
- **Series and columns.** `SERIES` bit 8 gives each series its own unit, so a combo chart can plot volts (column) against amps (line) on two axes, each converted independently. `DATASET` columns of one series share one unit.
- **Logbook charts** (§A.9) send the *computed* dataset in the wire unit (distances in km, say); the viewer converts. A "distance per band" chart therefore reads km in Berlin and mi in Texas from the same bytes.
- **`PRIM`.** `gauge` (kind 5) takes `unit`; its ticks and zones are given in the DATASET/wire unit and converted, and ticks follow the nice-number rule in the display unit. Preset gauges whose scale is not convertible (S-meter, SWR) ignore the unit system. `scalebar` (kind 1) uses the viewer's `distance` role unless its unit is set or locked.
- **Clocks and time axes** use the zone rule of §D.7 (`clock` has a zone byte; a time axis shows ticks on the display zone's clock). **Wavelength axes and labels** (unit 46) are never converted (§D.6).
- **Textures and `TFX`** have no units.

## D.10 Wire cost

| use | cost |
|---|---:|
| default unit of a typed slot (the common case) | **0 B** |
| axis, series, gauge or scale bar in a preferred unit | **1 B** |
| the same, locked | **2 B** (`id + 128` is a 2-byte varint) |
| qualify one slot on a card (header key 8) | **5 B** for the first, 2 B for each further |
| a template that fixes unit and lock per field | 0 B on air (library) |
| a zone tag on a time slot on a card (header key 8) | **5 B** for the first, 2 B for each further (the `uq` byte carries `zq`); 1 B in a drawing op; **0 B** in a library type or template that fixes UTC |
| the converted indicator, "show original" and every revert (§D.15) | **0 B** (viewer only; the original is the wire value) |
| viewer switches 11–17 on a card | 0 B when omitted, about 2–3 B each when sent |

The "about 1 B" requested is met in drawing ops. On a card the qualifier is 2 B per slot because it must name the slot; a template-defined lock avoids that. Existing cards, vectors and streams are unchanged (rule 1): a field without a unit field behaves as before.

## D.11 Fallbacks

| situation | result |
|---|---|
| unknown unit id | value shown as sent with the `UNIT` string, or without a unit; one-line notice; the bytes are kept |
| unit and target in different dimensions, or a role that would pick another dimension | no conversion; as sent |
| unit id 46 (`m(λ)`) with any viewer system, or a frequency asked to show as a wavelength | never converted; shown as sent (a conversion request is a dimension mismatch) |
| zone tag 107–127 or an unknown `zq` | UTC as sent, with a one-line notice |
| unknown value of switches 11, 12, 14, 15, 16, 17 | treated as 0 (default). An unknown switch key is ignored (ADR 0013 §7.3) |
| `UNITQ` missing on an old reader | the type's unit (correct, not preferred) |
| value out of range after conversion (> 2⁶²) | the point or field is skipped with a notice |
| log axis with an affine unit | the axis stays in the sent unit |
| library row `locale-v1` or `unit-names-v1` not installed | English month names, symbols only |

## D.12 Limits (ADR 0009 additions)

One conversion per value (O(1)); 128-bit intermediates; ≤ 32 `UNITQ` entries per card; ≤ 8 series units per chart; unit table ≤ 256 core rows. Same policy as everywhere: stop converting, show as sent, show a notice, never reject.

## D.13 Conformance vectors for units

Checked in as `spec/library/vectors-units.json` (generated here by `units.py`; **192 vectors** in this draft). Python and Rust MUST match the strings and exact rationals.

| vector | proves |
|---|---|
| `conv_exact` ×24 | exact rational results: 32 °F → 273.15 K (5463/20), 0 °C → 32 °F, −40 °C = −40 °F, 1 kt = 463/900 m/s, 25 kt → 28.77 mph, 1013.2 hPa → inHg, 1 psi, 1 nmi, FL100 = 3048 m, 1 mil, 180° → rad, 1 Ci, rad(D), rem, dBm → S, dBd → dBi, 2.5 m/s → ft/min (there is no λ vector: wavelength has no conversion) |
| `round_half_away` ×12 | ±0.5, ±2.5, 1.005, −1.005 at 2 decimals, 999.949 / 999.950 at 1 decimal, 2/3, zero, −0.05 |
| `autoprefix` ×4 | decade choice and the **999.96 µW → 1 mW** carry |
| `render` ×78 | 13 fixture values (including the **20 m band** and **14.074 MHz**) × six viewers (metric·en, US·en, aviation·en, maritime·en, metric·de, US·fr): the exact printed string, whether it was **converted** (indicator) and the **original** string ("show original") |
| `render_lock` ×2 | locked `14.074 MHz` and locked `mi` are unchanged under every unit system |
| `number_format` ×7 | `1234567.5` in all seven formats, including Indian grouping and narrow no-break space |
| `time_render` ×15 | untagged, tagged UTC, tagged UTC−5, locked, day shifts both ways, half-hour zones (UTC+5:30, UTC−3:30), UTC+14, 12 h, datetime pairs: the printed text and the converted flag, for an **explicit viewer offset** |
| `zone_code` ×5, `time_original` | zone tag ↔ offset (−12:00, −5:00, 0, +5:30, +14:00) and the original `14:32Z` |
| `wavelength_locked`, `wavelength_unit46`, `freq_never_wavelength`, `wavelength_no_convert` | the 20 m band is `20 m` in every system; id 46 never converts; frequency ↔ wavelength is a dimension mismatch (§D.6) |
| `indicator_count` ×6 | per viewer, how many fields of the fixture card are converted (converted units 2, 9, 4, 2, 2, 9 for the 12-field fixture card; plus one for an untagged time when the viewer's offset is not 0) and whether the badge is shown |
| `lossless_roundtrip` ×8 | `convert(convert(v, a, b), b, a) = v` exactly, and the `original` string, for °C/°F, kt/mph, hPa/inHg, m/ft, km/mi, mm/in, dBm/S and µSv/h/rem/h (§D.15) |
| `date` ×8, `utc_time` ×5 | days since 2020 → ISO / DMY / MDY / `D Mon YYYY` (including leap day 2024-02-29), and 24 h / 12 h times (`12:32 AM UTC`) |
| `dbm_to_mw` ×9 | the `pow10-v1` table path, tenths of dB from −100 to +99.9 |
| `pow10_table` | hash of the 100-entry table |
| `unknown_unit`, `dimension_mismatch`, `log_axis_affine` | the fallbacks of §D.11 |
| `unit_default_0B`, `unitq_old_reader`, `chart_axis_ticks_display_unit`, `chart_title_token` | (to add on implementation) a card without units is unchanged; header key 8 skipped; nice ticks in mph; `{u}` substitution |

## D.14 Visual index

`units-index.png` / `.svg` show the **same card for six viewers** (the table above, rendered by the reference converter, with an orange dot on every converted value and the card badge `↺ N converted`), the time rows (untagged, datetime, tagged UTC, tagged UTC−5, locked), a **"show original" panel** for the US viewer, the seven number formats, and the **whole registry** (id, symbol, name, dimension, exact factor, decimals, prefix flag). `index-units.json` lists the registry rows for the editor picker (unit chooser with dimension grouping).

## D.15 Viewer indicator and "show original" (normative; Matthew's decision 4)

Conversion is a service to the reader, never a silent rewrite. These rules apply to **every** receiver that converts a unit or a time (the reference viewer, the editor preview, widgets, notifications that show values):

1. **What counts as converted.** A value is *converted* when the unit it is shown in differs from the unit it was sent in (`25 kt` shown as `29 mph`, `−4.5 °C` as `23.9 °F`, `3048 m` as `10000 ft`, a dBm level as S-units) or an **untagged time is shown in a zone other than UTC** (`14:32Z` as `09:32 UTC−5`). The following are *not* conversions and never raise the indicator: SI prefix scaling in the same unit (`14074000 Hz` → `14.074 MHz`), number format, digit grouping, date order, 12/24 h, symbol or name, and anything locked or tagged.
2. **Indicator (MUST).** When at least one value on a card (or one axis, gauge or label of a chart or `PRIM`) was converted, the viewer MUST show a **visible indicator on that card**: a subtle badge such as `↺ 4 converted` (the reference form; count optional), plus a **small mark on each converted field** (a dot or a dotted underline). It must not rely on colour alone (the reference index uses a shape and text), must carry an accessible label ("4 values converted from the units sent; tap to show original"), and must not move the layout. A receiver with no room for a badge (a watch face, an e-ink row) shows a single `~` after each converted value. A card with nothing converted shows nothing.
3. **Show original (MUST).** The badge is a **one-tap control** that toggles the **whole card** between *converted* and *original*. In the original state every converted field prints exactly what was sent: the **wire unit**, the **wire digits** (an SI prefix may still be applied for readability; no digit is dropped), and times as UTC with `Z` (or the sender's tagged zone). The badge changes to `↺ original · tap to convert`. The state is per card, held in memory by the viewer, and not sent on air.
4. **Per-field revert (SHOULD).** A tap or long-press on a converted field reverts that field alone (and a second tap converts it again); the card badge shows the mixed state. Receivers that cannot do this (small screens, text-only) MUST still do rule 3.
5. **Lossless (MUST).** The original is **always recoverable from the wire**: the receiver never stores a rounded value instead of the wire value, and the original is computed from the untouched wire number, not by converting the displayed text back. Exact rational arithmetic (§D.4) also makes the round trip exact: `convert(convert(v, a, b), b, a) = v` for every pair in a dimension (vector `lossless_roundtrip`). **Copy, share and export** SHOULD put the original (value and unit, UTC time) on the clipboard or in the file by default and offer the displayed value as an option, so a converted number is never the only copy of a measurement.
6. **Charts and widgets.** A converted axis shows the badge on the chart; "show original" re-lays the chart in the DATASET unit (ticks nice in that unit, §D.9) and the original time zone. A gauge shows the original unit on its scale. The legend and `{u}` / `{z}` title tokens follow the state.
7. **Precedence is unchanged.** A lock (or a zone tag, or kind-locked wavelength) means nothing converts, so no indicator; otherwise the viewer's setting, then the card's hint. The indicator is **not** a setting that can be turned off per card; a viewer MAY offer a global "always show original" mode (which is just rule 3 applied to every card) and MAY hide the per-field marks (not the card badge) in a compact density.
8. **Cost: 0 B.** Everything above is receiver behaviour; the wire carries nothing for it. Old readers convert nothing (they show the wire unit) and therefore need no indicator.

Vectors: `render` carries `converted` and `original` for every fixture and viewer; `indicator_count`, `time_render`, `time_original` and `lossless_roundtrip` pin the counts, the original UTC time and the exact round trip.

---

# Section E. EMOJI AND UNICODE TEXT RULES

*(Added at Matthew's request after Section D, and revised at his direction: **standard Unicode emoji drawn by an existing open-licensed set; this ADR draws no emoji art of its own.** The visual index is `primitives-index/emoji-table-index.png`, the shortcut table is `emoji-table-v1.json`, the builder is `build_emoji.py`, expected values are in `emoji-table-vectors.json`. The first, custom-art design was archived, and its artwork is kept as the **stickers of §F**; the pictures are not Unicode emoji and are not used for them unless the viewer turns on switch 19 (§F.8).)*

## E.1 Goal, in plain terms (recommended defaults first)

> A friend sends "73 👍 ☕ 📻". The sender writes the **normal Unicode characters**; nothing special is on the wire. A receiver draws each emoji with an **open-licensed emoji set** (Noto Emoji is the reference), or with its own system emoji font, and when it has neither it draws a **box with the hex codepoint**, never a blank. The commonest emoji can be sent as a **1–2 B lexicon token** instead of 3–8 B of UTF-8. A small e-ink receiver carries a **monochrome subset of the reference font (about 55 KB)**, or nothing at all. No GIF and no bitmap is involved.

Recommended defaults: **emoji are plain Unicode (UTF-8)**, named in the editor picker by their **CLDR short names**; the **reference set is Noto Emoji** (SIL OFL 1.1; a color font and a monochrome outline font), **OpenMoji** (CC BY-SA 4.0) is the listed alternative; render order **reference set, then system font, then hex box**; a **lexicon token** makes a common emoji **1 B** (the 15 commonest) or **2 B**; **ZWJ sequences are never drawn as one picture, they decompose**; skin tones follow what the reference set supports. Cost: **0 B on air** for any picture (the font is receiver data), 1–2 B per emoji with the lexicon, 3–8 B as plain text.

## E.2 Rules

1. **The wire is Unicode.** An emoji is its standard codepoint(s) in UTF-8 inside any `tstr` (TEXT, FIELD, TABLE, CHART labels, titles, notes). **No new op, no new text type, no version bump.** Variation selectors (U+FE0F, U+FE0E), skin-tone modifiers (U+1F3FB–1F3FF), the zero-width joiner (U+200D) and regional indicators are ordinary codepoints in the same string. Names are **CLDR short names** ("thumbs up", "red heart"), used **only by the editor picker and search**; they are never on the wire.
2. **The pictures are not ours.** The receiver draws them from an **open-licensed emoji set** (§E.3). The set is **receiver data**, not sent, and its look is the set's look: identical on every receiver that bundles the **same pinned release** of the reference set, and different (by design) where the receiver falls back to its system font.
3. **Render order** (§E.5): reference set, then the receiver's system emoji font, then a **fallback box with the codepoint**. A grapheme is never silently dropped.
4. **Lexicon shortcut** (§E.4): a token into an append-only `emoji` table of **standard sequences**: **1 B** for index 1–15, **2 B** for 16–2047.
5. **Sequences** (§E.6): **no ZWJ composites**: every ZWJ sequence is split at U+200D and each part is rendered on its own. Skin tones are drawn only where the reference set draws them; a modifier the set cannot draw is dropped and the base emoji stays. Flags and keycaps have simple rules.
6. **Color and theme** (§E.7): the color variant keeps its colors; the monochrome variant is drawn in the theme's ink. One setting (switch 18) chooses.
7. **Must-render text** (§E.8): Latin, digits and punctuation, Greek and the other Hershey-covered letters render on **every** receiver with no font; other scripts need a font or become boxes. Emoji need the monochrome subset, a system font, or become boxes.
8. **No GIF and no raster in this ADR** (§E.10).
9. **Honest limits**: a small receiver that bundles the table subset draws **193 emoji**; the Unicode emoji list has about 3,900 sequences. A receiver with a full font draws all of them; the others draw a box for the rest. This ADR does not try to make a small receiver draw every emoji.

## E.3 The reference set (verified 2026-12-04)

| | **Noto Emoji** (recommended) | **OpenMoji** (alternative) |
|---|---|---|
| steward | Google (googlefonts/noto-emoji; googlefonts/emoji-bw for the mono font) | HfG Schwäbisch Gmünd and contributors (hfg-gmuend/openmoji) |
| license | **SIL Open Font License 1.1** for the fonts (`LICENSE` in the repo and `ofl/notoemoji/OFL.txt` in google/fonts are the same OFL text, copyright "2013 Google LLC", **no Reserved Font Name**); the repo README says tools and most image resources are Apache-2.0 and the region flags are public domain or exempt. **Note:** the repo's README links `fonts/LICENSE`, which is a 404 on `main` today; the license text to ship is the OFL file above | artwork **CC BY-SA 4.0** (GitHub detects `LICENSE.txt` as CC-BY-SA-4.0); code **LGPL-3.0**. Attribution is required (suggested text: "All emojis designed by OpenMoji – the open-source emoji and icon project. License: CC BY-SA 4.0") |
| color | `NotoColorEmoji.ttf` (CBDT/CBLC bitmap font, **10 730 124 B**, version 2.057, built 2026-09-11) at `https://github.com/googlefonts/noto-emoji/raw/main/2D/fonts/NotoColorEmoji.ttf`; vector SVG and PNG sources in the same repo | `OpenMoji-Color` (COLR/SVG font, marked experimental) and per-emoji SVG and PNG; npm `openmoji`; latest release **17.0.0** (2026-04-23), `https://github.com/hfg-gmuend/openmoji/releases/latest` |
| monochrome outline | **Noto Emoji** (variable font, weight 300–700, version 3.002, OFL; "back under active development"): `https://fonts.google.com/noto/specimen/Noto+Emoji`, file `ofl/notoemoji/NotoEmoji[wght].ttf` in `https://github.com/google/fonts`, **1 982 596 B** (886 628 B instanced at weight 400) | `OpenMoji-Black` font (experimental) and black SVG set |
| current release | GitHub release `v2026-09-24-unicode18_0` ("Unicode 18.0", 2026-09-24) | 17.0.0 (2026-04-23) |
| skin tones | all five on every hand and person emoji (alternates listed in `googlefonts/emoji-metadata`) | yes, in the color set |
| picker metadata | `googlefonts/emoji-metadata` (`emoji_17_0_ordering.json`: grid order, shortcodes, emoticons, skin-tone alternates) | `data/openmoji.json` in the repo (annotations, groups) |
| obligation for a receiver | ship the OFL text and the copyright line with the font; if the font is **modified or converted** (subset, re-encoded, outline conversion), the result is a Modified Version under the OFL: it must stay under the OFL and **must not use a Reserved Font Name** (none is declared); the font may not be **sold on its own**, but bundling it with software is allowed | ship attribution; **ShareAlike**: adaptations of the artwork (a converted or edited set) must be released under CC BY-SA 4.0 or a compatible license. Whether bundling the unmodified artwork in a receiver image triggers ShareAlike for the surrounding firmware is a **legal question for Question 7**; the artwork is data, not code, but this ADR does not decide it |

The ADR **pins** one release of the reference set in `lexicon-v2.json` (`reference_set`: name, release tag or font version, sha256 of the file). Moving to a later release only **adds** emoji (Unicode adds sequences, the table is append-only), and a receiver with an older font simply draws step 2 or step 3 for the new ones. The prototype's table was checked against both fonts: **all 193 entries are in the monochrome font and in the color font**.

**Why Noto first.** The OFL has no ShareAlike and no attribution-in-UI duty, allows bundling and subsetting, and Google ships **both** a color and a monochrome font from one design, so the editor, a phone and an e-ink receiver show the same shapes in different forms. OpenMoji has a distinctive look and per-emoji SVG that suit a vector-only receiver, at the price of ShareAlike and attribution. The ADR does not hard-code either: the table holds codepoints, so a receiver can swap sets without any change on the wire.

**Receiver tiers** (what a receiver carries; all optional, all advisory in `lib_caps` bit 8 `emoji`, meaning "bundles some reference-set variant"):

| tier | carries | size | draws |
|---|---|---:|---|
| 0 none | nothing (system font if any) | 0 B | system font, else the hex box |
| 1 small, mono subset | the **193 table emoji** from Noto Emoji monochrome, instanced at weight 400, subset with features dropped (195 glyphs) | **98 204 B TTF, 64 945 B deflated, 55 080 B WOFF2** (measured); a receiver MAY convert the outlines to its own vector form at build time (a Modified Version, §E.3 obligations) | the 193, in ink, any size, no hinting |
| 2 full mono | the whole Noto Emoji monochrome font | 0.9 MB (weight 400) to 2.0 MB (variable) | every emoji's base shape; no tones, no flags |
| 3 color | `NotoColorEmoji.ttf` or the OS's own color font | 10.7 MB | everything, tones and flags included |

The monochrome font has **no skin-tone variants and no flags**; those draw as the base emoji (tone dropped) and as letters in a box (§E.6). The 193 entries for tier 1 are the lexicon table; a table entry costs nothing extra on air.

## E.4 Lexicon shortcut (1–2 B for the commonest emoji)

§30 writes text as segments: `v == 0` a literal, `v & 3 == 1` a term, `v & 3 == 2` a name, `v & 3 == 3` an extension. The class **`v & 3 == 0` with `v ≠ 0` is unused in lexicon version 1**. This ADR assigns it:

```
v & 3 == 0, v != 0   emoji   index = v >> 3 (1-based), bit 2 = one space before the token
```

`v` is the usual varint, so index 1–15 is **1 byte** (including the space bit) and index 16–2047 is **2 bytes**, exactly like terms (§30.3). The `emoji` table is a third lexicon table (`lexicon-v2.json`), **append-only** like the others. Each row is one **fully qualified standard sequence of codepoints** (U+FE0F where Unicode requires it, **never a ZWJ**), so a token decodes to **exactly the codepoints it replaced** and the coding is lossless like every other lexicon token. The prototype table (`emoji-table-v1.json`) has **193 rows** in seven groups (faces 59, hearts and symbols 30, radio, tech and tools 30, weather and nature 25, hands 19, food, travel and things 18, animals 12), with the **15 most common first**: 👍 😂 ❤ 🙏 😊 👋 🔥 ✅ 😀 🎉 📻 ⚡ 😉 🤝 ☕. The order is a design choice from general chat frequency plus ham use and is meant to be replaced by measured counts before freezing (TODO). Each row also carries its **CLDR short name** for the editor picker; the name is **not on the wire and not normative** (`emoji` package 2.16 / CLDR English, used by the prototype).

Payload `version` becomes **2** only when the text contains an emoji token; a text with no emoji stays version 1 and byte-identical. **A lexicon-v1 reader skips a version-2 text with a notice** (§30.4), the same outcome as an unknown extension sub, so the cheaper `v & 3 == 0` form costs nothing in compatibility compared with a `sub 7` extension (2–3 B). An index beyond the receiver's table shows `[emoji #N]` and the *Upgrade recommended* notice, as terms do.

| text | plain UTF-8 | lexicon token | notes |
|---|---:|---:|---|
| 👍 (index 1) | 4 B | **1 B** | |
| ☕ (index 15, U+2615) | 3 B | **1 B** | |
| ❤ (index 3, needs U+FE0F) | 6 B | **1 B** | the token carries the selector |
| 🏔 (index 156, needs U+FE0F) | 7 B | **2 B** | |
| 🙌 (index 85) | 4 B | **2 B** | |
| ❤️‍🔥 (ZWJ sequence) | 13 B | 13 B | **no token**: it is two emoji joined, and sends as UTF-8 (❤ 🔥 as two tokens is 2 B but draws two pictures, §E.6; the sender chooses) |
| 👍🏽 (thumbs up + skin tone) | 8 B | 8 B | a modifier has no token: send UTF-8 |
| five emoji "👍❤️🔥✅🎉" | 21 B | **5 B** (+ about 6 B chunk framing once) | the encoder picks the smaller (§30.6) |
| one emoji alone in a text | 4 B | about 7 B | **plain UTF-8 wins for one emoji**: the chunk header costs more than it saves |

The break-even is roughly **two emoji**: the lexicon chunk is worth its framing (about 6 B: chunk header, version, flags, segment count) from about two common emoji, which the encoder already tests for terms.

## E.5 Render order and presentation (normative)

For each grapheme cluster the receiver, after the splitting of §E.6, picks the first that works:

1. **Reference set**: the receiver's bundled variant of the pinned reference set (§E.3), color or monochrome as §E.7 selects. Applies to every `tstr`, including chart labels and table cells.
2. **System font**: the receiver's own emoji font (or any font that has the codepoint), drawn at the same cap height and baseline; the shape is **not normative** (the existing §9 rule for Unicode text).
3. **Fallback box**: a square box (side = 1.2 × cap height, 1 px outline, no fill) with the **hex codepoint** in Hershey font 0, two rows of up to 3 digits (`1F6DD`, `U+` on the first row for 5+ digits), always drawable on any receiver. A sequence the receiver cannot resolve draws one box per **non-joiner, non-selector codepoint**, left to right.

**Presentation selectors.** A codepoint the reference set has renders from the set **unless** it is followed by **U+FE0E** (text presentation), in which case the receiver tries the system font first and uses the set only if no font has it. U+FE0F is accepted and ignored (the set is emoji style). This differs from UTS #51 for text-default characters (☃ U+2603, ❤ U+2764): a bare ☃ is drawn as the emoji. Reason: a sender typing it in a chat mostly means the picture, and without the rule a small receiver would show a box. Question 9.

**Size.** Noto Emoji monochrome is an outline font: it scales to any size. Below 12 px a receiver MAY draw a filled square of the glyph's ink instead; no hinting is defined. The color bitmap font scales by the receiver's usual bitmap rules.

## E.6 Skin tones, variation selectors and ZWJ sequences (normative)

Resolution of one grapheme cluster, in this order:

1. **Split at U+200D and drop the joiners.** *Every* ZWJ sequence decomposes: ❤️‍🔥 is ❤ then 🔥, 🐻‍❄️ is 🐻 then ❄, 🏳️‍🌈 is 🏳 then 🌈, 😮‍💨 is 😮 then 💨, 👨‍👩‍👧 is three emoji. **No ZWJ composite exists in the table and none is drawn as a single picture**, which is a deliberate departure from Unicode's recommended rendering: it keeps every receiver's picture count equal to what the table can draw and the wire byte count unchanged. A receiver MUST NOT ligate a sequence into one glyph. At most 8 parts per sequence (the rest draw as boxes).
2. **Keycap**: `0–9 # *` + U+FE0F + U+20E3 is drawn algorithmically (a rounded square with the character in Hershey bold, 0 table bytes).
3. **Flag**: a pair of regional indicators draws as the **flag** if the receiver's set has it (Noto color), otherwise as the **two letters in a box** (`US`). Flag art is not in the monochrome font or this ADR (about 270 flags and politically sensitive shapes).
4. **Emoji + skin tone**: the receiver asks the reference set for the base **plus** modifier; if the set draws it (Noto color, all five tones), that is the picture. If the set cannot (the monochrome font, a base without tone variants), the **modifier is dropped** and the base is drawn. A modifier alone, or on a base that is not an emoji, draws as a box.
5. **Anything else**: reference set, else system font, else box (§E.5). **Tag sequences** (subdivision flags) and codepoints outside the set go to the system font, else the box.

The conformance vectors give each case for a color-font receiver, for a small receiver with the monochrome subset and a system font, and for a small receiver with neither (`emoji-table-vectors.json`, `resolve`).

## E.7 Color, monochrome and theme (switch 18)

The color variant is drawn in **its own colors in every theme**, including dark themes; no tint is applied to it. The monochrome variant is drawn in the **theme's `ink` color** on the card's paper. ADR 0013 switch **18 `emoji style`** (a receiver setting; a card's value is only a hint, precedence as §D.5: lock, then viewer setting, then card hint) takes **0 default**, **1 color**, **2 monochrome**:

| value | meaning |
|---|---|
| 0 default | color when the receiver has a color set (tier 3 or a color system font) and the theme is not mono, print or e-ink; otherwise monochrome (tier 1 or 2) |
| 1 color | color if available, else monochrome |
| 2 monochrome | the monochrome variant in the theme's ink (also what mono, print and e-ink themes use); if there is no monochrome set, the system font, else the box |

A card cannot recolor a single emoji (there is no per-emoji color field), and a sender who wants a colored glyph draws one with `PRIM` or `PATTERN`. The earlier integer tint map of the custom-art design is **gone**; the monochrome font needs no recoloring, it is simply filled with ink.

## E.8 Must-render scripts and font fallback for small receivers (normative)

Three tiers, cheapest first:

| tier | what | rule |
|---|---|---|
| 1. every receiver, no font file | every codepoint with a glyph in the **Hershey table** (fonts 0–19, spec §6, which every receiver already carries): Latin ASCII, digits, punctuation, the Greek and Cyrillic letters of fonts 13 and 14 | MUST render, never a box. This ADR adds **no glyph** to the Hershey table. The symbols `° ± × ÷ µ Ω` that §D prints SHOULD be in this tier: **TODO (Codex): check their Hershey coverage; any that is missing can be shipped as a one-shape vector glyph in the same format as the §E.3 tier 1 subset** |
| 2. receivers with the §E.3 subset or a system font | the 193 table emoji (tier 1 subset), CJK, Hangul, Arabic, Hebrew, Devanagari, Thai and every other emoji | drawn at the **same cap height** and baseline; the system font's shape is not normative. A receiver MAY ship one optional font file |
| 3. no font | every other codepoint | the **hex box** of §E.5. A card with boxes shows one notice, once |

Rules for small receivers: (a) **NFC-normalize** the text first, so `é` is one codepoint where possible; (b) a **combining mark** that did not compose draws as a box of its own (no overlap tricks); (c) **no shaping**: text is laid out in logical order, left to right; right-to-left and complex scripts are drawn by a font **with its own shaper**, or as one box per codepoint in logical order. No bidi, no ligatures, no kerning is required of a tier-1 receiver; (d) **line breaking** is at spaces and after `-`, and an emoji or a box is one unbreakable cluster (a design rule of this ADR); (e) **width**: an emoji or a box is 1.2 × cap height wide plus a 0.15 cap gap; (f) a **fallback never changes the text on air**: copy, share and search still use the original codepoints. The coverage claim is therefore: **small receivers render Latin, numbers, the Hershey Greek and Cyrillic letters and, with the 55 KB subset, 193 emoji; they draw boxes for everything else; they never show blanks or tofu squares of unknown meaning.** Hershey table check: fonts 13 (greek), 14 (cyrillic) and 18 (japanese) are in the §6 table.

## E.9 Wire cost and limits

| use | cost |
|---|---:|
| an emoji in any `tstr` (UTF-8) | 3–4 B; 6–7 B with U+FE0F; 8 B with a skin tone; 13–14 B for a two-emoji ZWJ sequence; up to about 25 B for a family sequence |
| a common emoji as a lexicon token | **1 B** (index 1–15) or **2 B** (16–2047) |
| the reference set in a receiver | **0 B on air**; 55–98 KB (tier 1), 0.9–2.0 MB (tier 2), 10.7 MB (tier 3) of receiver storage, all optional |
| a skin tone, a selector, a ZWJ | 0 new bytes (ordinary codepoints) |
| color or mono choice (switch 18) | 0 B (receiver setting) |

Limits (ADR 0009 additions, same policy: stop drawing, notice, never reject): **at most 256 emoji pictures per `D` chunk**, after which the receiver draws boxes; a ZWJ sequence decomposes into at most 8 parts; a text run of more than 4 096 glyphs is truncated as today. The per-emoji shape budget of the custom-art design is **removed**: a font glyph counts as one shape for the 100 000-shape budget.

## E.10 No GIF, no raster (explicit)

**This ADR adds no GIF, APNG, WebP or bitmap emoji on the wire and no animated emoji.** (The color reference font is itself a bitmap font, but it is receiver data, not sent.) Reasons: a GIF is 3–40 KB where a 1 s vector gesture is under 100 B; GIFs ignore themes and e-ink; and decoding them would put a codec in every small receiver. **Editor-side import** (non-normative guidance, not on the wire): the editor MAY accept a GIF or APNG and convert it to a **vector animation** when it is simple (a handful of frames, at most 16 colors, flat regions that trace into vector shapes, the existing timeline for the frames); the stream then carries ordinary vector ops and the existing timeline, and no receiver changes. Anything that does not convert cleanly is refused with a message, or sent as a still through the existing image path (outside this ADR). Animated emoji are out of scope; Noto's animated set is not used.

## E.11 Fallbacks and interactions

| situation | result |
|---|---|
| receiver without a reference-set variant (`lib_caps` bit 8 clear) | system font, else box (§E.5); the text is complete, only the look differs |
| unknown emoji token index | `[emoji #N]` and the *Upgrade recommended* notice |
| lexicon-v1 reader, version 2 text | text skipped with a notice (as any unknown lexicon payload) |
| modifier on a base the set cannot tone | modifier dropped, base drawn |
| ZWJ sequence | decomposed, joiners dropped (§E.6) |
| emoji newer than the receiver's font | system font, else hex box |
| a codepoint outside the set and no font | hex box |
| mono, print or e-ink theme | the monochrome variant in ink (switch 18 = 0) |
| `lib_caps` | bit 8 `emoji` (a reference-set variant is bundled); advisory: a sender may skip it (the fallback is complete) |

## E.12 Conformance vectors for emoji

Checked in as `spec/library/emoji-vectors.json` (generated by `build_emoji.py`; **248 vectors**). Python and Rust MUST match. The vectors test the table, token coding and the resolver; they do **not** test glyph shapes, which belong to the font.

| vector | proves |
|---|---|
| `table_hash` | sha256 of the 193 lines `<index> <codepoints>`: the table cannot drift |
| `table_entry` ×193 | per entry: index, fully qualified codepoints, CLDR name, UTF-8 bytes, token length |
| `lexicon_token` ×9 | token bytes for indexes 1, 15, 16, 127, 128 (with and without the space bit), 193 and 2047 |
| `lexicon_decode` ×7, `lexicon_decode_beyond_table`, `lexicon_v1_reader` | token bytes back to codepoints, the `[emoji #N]` placeholder, and the lexicon-v1 skip |
| `utf8_cost` ×18 | UTF-8 bytes with the needed U+FE0F, and the token length |
| `resolve` ×16 | for each cluster, the draw list for **a color-font receiver, a mono-subset receiver with a system font, and a mono-subset receiver with none**: tone (kept, or dropped), ❤ bare, ❤ with FE0F, FE0E, ❤️‍🔥, 🐻‍❄️, 🏳️‍🌈, 😮‍💨, a family, a flag, a keycap, ☃, 🫠, a CJK character |
| `fallback_box`, `no_raster_no_gif` | hex box layout; no raster payload exists |

## E.13 Visual index

`emoji-table-index.png` / `.svg` draw **the 193-entry shortcut table** with the reference font's own monochrome outlines (Noto Emoji, OFL; nothing is custom-drawn), grouped by category, with codepoint (with U+FE0F where needed), token bytes, index and CLDR short name on each tile (cream tiles = 1 B tokens). Below the grid: the three-step render order, nine sequence cases as a **small receiver** (mono subset, no system font) draws them (tone dropped, ZWJ decomposed, flag as letters, keycap, unknown emoji as a box), and the byte-cost table including the measured font subset. `index-emoji.json` lists the 193 rows for the editor picker (no per-emoji swatches). The sheet shows the monochrome variant only: the color font is a bitmap font that the prototype's renderer (cairosvg) cannot draw.


---

# Section F. SCRIBE STICKERS (BUILT-IN VECTOR SYMBOL LIBRARY)

*(Added at Matthew's direction: the custom vector artwork drawn for the first emoji draft is kept, not discarded. It is **not** emoji: Unicode emoji stay with the reference set of §E. The visual index is `primitives-index/symbol-index.png`, the registry is `stickers-v1.json`, the prototype is `sticker_set.py` and `build_stickers.py`, expected values are in `stickers-vectors.json`.)*

## F.1 Goal, in plain terms (recommended defaults first)

> A card needs a small picture: a radio, a thumbs up, a storm cloud, a warning, a tent on a map. Today the sender either draws it point by point (about 65 B for the average picture even in the compact form) or uses one of the 16 general symbols of library 2. After this section: SCRIBE has **193 built-in vector pictures with their own ids**, a sticker costs a **2 B id** inside a `USE`, it is drawn as vector at any size, it can be **recolored and themed**, and it works anywhere a library symbol id works (a card, a map overlay, a `PRIM` badge, the repeat unit of a line style). Stickers are **not** text: in text the sender still writes the Unicode emoji, which §E draws with Noto. An optional receiver setting (off by default) draws those Unicode emoji with the SCRIBE art when one matches.

Recommended defaults: **library 12 `stickers`**, ids **1024–1216** (core **1024–1087**, extended **1088–1216**); skin tones and the one-ink tint are **id formulas** (1280–1369 and +512), not new rows; the **fallback is the equivalent Unicode emoji** when one exists, else a **labelled box**; the art is **original work under the project license**; the Unicode-emoji setting is **switch 19, off**.

## F.2 Rules

1. **Own registry, own ids.** Stickers are rows of library 12 and are used by id in `USE` (op 79) and everywhere else a library symbol id is accepted (§F.4). They are **never** Unicode text and have **no codepoint on the wire**.
2. **Vector, receiver data.** The 193 pictures are part of library 12 (12 613 B packed, 7 735 B deflated; core 64 = 3 884 B). **0 B on air** except the id.
3. **Two tiers.** Core (64) MUST draw correctly on any receiver that claims library 12 and is vector-tested; extended (129) SHOULD draw, else the fallback of §F.7.
4. **Recolorable and themeable** by id (§F.5): color ids keep their palette; **id + 512** draws the same picture in **one ink over the paper**; mono, print and e-ink themes tint automatically.
5. **Fallback is never blank** (§F.7): the equivalent Unicode emoji (drawn by §E) when the sticker has one, else a **box that carries the decimal id**.
6. **Setting** (§F.8): switch 19 `emoji art` (0 default off, 1 on) draws a Unicode emoji with the SCRIBE sticker when a match exists. Viewer setting only; a card cannot turn it on.
7. **License** (§F.9): original work, project license.
8. **Append-only.** New stickers take the next ids; nothing is renumbered or removed inside a version (the library rule of spec §3.2).

## F.3 Library and id plan

| ids | meaning | note |
|---|---|---|
| 0–127 | user symbols (S chunk, `SYMDEF`) | unchanged; a sticker can be aliased here (§F.6) |
| 128–255 | library 2 (general symbols, 16 defined) | unchanged |
| 256–511 | library 5 (schematic) | unchanged |
| 512–639 | library 10 (map symbols, 49 defined) | unchanged |
| 640–1023 | not used by this ADR | left free for other registered libraries |
| **1024–1087** | **core stickers 1–64** | MUST draw |
| **1088–1216** | **extended stickers 65–193** | SHOULD draw |
| 1217–1279 | reserved for the next stickers | append-only |
| **1280–1369** | **skin-tone variants** of the 18 hand stickers | id = 1280 + 5·k + (tone − 1), k = 0–17 in registry order, tone 1–5 for U+1F3FB–1F3FF; extended tier |
| 1370–1535 | reserved | |
| **1536–2047** | **one-ink tint of 1024–1535** | id = base id + 512 |

This asks the registry (spec §24, "symbol ids 640–4095 are assigned, not taken") for library **11**, **symbol ids 1024–2047**, and `lib_caps` **bit 9 `stickers`**. Ids ≥ 128 are 2-byte varints (1024–2047 and every id below 16 384), exactly like every library symbol.

**Core tier (64, ids 1024–1087)**, chosen as what cards, nets, maps and badges use most: gestures and faces (16: 👍 🙏 👋 🤝 ✋ ✌ 👌 👏 and eight faces), status and arrows (16: red heart, fire, check, cross, warning, star, sparkles, red exclamation, red question, red, green and blue circles, four arrows), radio and tech (17: radio, high voltage, satellite antenna, battery, plug, antenna bars, microphone, headphones, laptop, alarm clock, compass, satellite, radio tower, pushpin, globe, lock, wrench), weather (10: sun, cloud, rain, lightning cloud, snowflake, tornado, rainbow, droplet, mountains, tree) and five everyday things (party popper, hot beverage, house, automobile, airplane). **Extended (129)**: the other 51 faces, 11 hands, 14 symbols, 13 tech and tool pictures, 15 weather and nature, 12 animals and 13 food, travel and things. Tiers are permanent once assigned.

The registry rows (`stickers-v1.json`) carry id, name, tier, group, the matching Unicode codepoints (§F.7), shape count, packed bytes and the packed hex. **The packed bytes and the palette define the picture**; the renderer is free to antialias. The packed format is the prototype's own (a 128 × 128 integer grid, 31 palette roles, five shape kinds: circle, ellipse, rounded rectangle, polygon, path); a receiver may re-encode it, as long as the geometry is within one grid unit.

## F.4 Where a sticker can go (normative)

| place | how | cost of the id |
|---|---|---:|
| a card, any drawing | `USE id, P, scale16` (op 79) | 2 B |
| a map overlay | one `USE` per projected point; `MLEGEND` kind 3 and the `WPT` symbol index stay **library 10 only** (this ADR does not change the map records) | 2 B |
| `PRIM badge`, field `icon` (§B.4) | the sticker id | 2 B |
| ADR 0013 `image` slot, kind 1 (library symbol id) | the sticker id | 1 B kind + 2 B |
| a **line style** repeat unit (ADR 0016 field 4, unit 31, `u symbol`) | the sticker id; ADR 0016 §5 rules unchanged (the unit follows the path, apex toward −y, scaled by the unit size) | 9 B once (ADR 0016's 8 B example with a 2 B id), 1 B per use |
| a `SYMDEF` alias | a user id 0–127 whose body is the one `USE` | see §F.6 |
| text (`tstr`) | **not allowed**: use the Unicode emoji of §E | n/a |

**Size and anchor.** A sticker is authored in the 128-unit grid and drawn in a **±16 box centered on the origin** (the grid scaled by ¼), the same convention as library 10, so `scale16 = 16` is 32 units and `scale16 = 8` is the 16-unit box ADR 0016 uses for repeat units. Below **12 px** a receiver draws only the first shape (a colored dot); from 16 px up the picture is designed to read (the index sheet shows 16, 24, 32 and 48 px). `USE` has no rotation field: rotate with the usual transform ops.

## F.5 Color, recolor and theme (normative)

- **Color ids (1024–1535)** draw with the library's **31 palette roles**, in every theme, including dark themes. No theme remaps them, except the automatic tint below.
- **Tint ids (1536–2047)** draw the same shapes in **one ink over the paper** with integer math:

```
L = (299 R + 587 G + 114 B + 500) // 1000          for each palette role color
t = min(1000, 1150 (255 − L) // 255)
out = (paper (1000 − t) + ink t + 500) // 1000      per channel
```

  `ink` is the **current `STROKE` paint's color** (a texture or gradient paint contributes its flat average, §C.8) and `paper` is the theme's `paper` role. Stickers inherit the current scope opacity. Their paint alpha combines with that opacity as for other drawing operations. So a sender recolors a sticker by choosing the id and the stroke color, **0 extra bytes**, and the picture follows the theme because `STROKE` can be a theme role.
- **Automatic tint.** On the **mono, print and e-ink themes** a receiver draws **color ids as tint ids** with `ink` = the theme's `ink` role. A tint id always follows the sender's stroke.
- **Skin tones** (ids 1280–1369, or the setting of §F.8) replace only the two skin roles `SK`, `SKD` with one of five color pairs (the table is in `stickers-v1.json`, `skin_modifiers`). They need no new drawing. A tint id of a tone variant is `id + 512` as for any id.
- **No per-role overrides and no per-sticker color fields.** A sender who needs another look draws one with `PRIM` or `PATTERN`.

## F.6 Byte costs

| use | cost |
|---|---:|
| `USE` of a sticker at a position under 128 with the default scale | op 1 + id 2 + position 2 + scale 1 = **6 B**; 8 B with larger coordinates |
| a repeated sticker through a `SYMDEF` alias (user id 0–127) | **9 B once** (op 1, id 1, length 1, one `USE` of 6 B), then the id is **1 B**; it pays back from the 9th use, so only for repeats |
| `PRIM badge` icon, `image` slot, style row | 2 B; 3 B; 9 B once and 1 B per use (§F.4) |
| the same picture drawn by hand | on average **65 B** in the packed form alone (range 7–256 B) |
| skin tone or tint | **0 B** (the id is still 2 B) |
| library 12 in the receiver | core 64: **3 884 B**; all 193: **12 613 B** packed (**7 735 B** deflated); **572 B** for the id → Unicode map alone |

The id is **2 B**, not 1: ids 0–127 are the user range and library ids start at 128. The "about 1–2 B" of a lexicon token (§E.4) does not apply to stickers; a sticker is the better choice when its **picture** matters (color, size, a map or a badge), a Unicode emoji when it is **text**.

## F.7 Fallback (normative)

A receiver resolves a sticker id in this order:

1. **Library 11 present with the sticker** (core, or extended on a receiver that carries it): draw the vector (§F.5).
2. **The sticker has an equivalent Unicode emoji** (every one of the 193 does; the codepoints are the `unicode` column, with U+FE0F where required, and a tone variant appends its modifier): draw that emoji by the **§E order**: reference set, system font, hex box. A tint id draws the monochrome variant in the stroke color if the receiver has it, else as §E.
3. **No equivalent** (an id not in the map, or a future sticker that is not an emoji, or an unknown or out-of-range id) or **no library and no map**: draw a **labelled box** carrying the **decimal id** (the library 2 policy), so nothing is blank and nothing is rejected. A library hash or version mismatch is never a rejection (spec §3.2): the receiver draws with its local copy and shows the library-mismatch notice.

The **id → Unicode map** (`sticker-unicode-v1`, one varint per row in registry order, **572 B**) is a separate library row: a receiver with no room for the pictures can carry it and still draw the right emoji (receiver tiers: none, map only, core, full). `stickers-vectors.json` gives each case for ids 1024, 1088, 1216, 1280, 1536, 1500 and 2048 on all four receiver levels.

## F.8 Optional setting: Unicode emoji drawn with the SCRIBE art (off by default)

ADR 0013 switch **19 `emoji art`** (render layer; `0` default, `1` on). **Off by default**: Unicode emoji are drawn by the reference set (§E), so the same text looks like the sender's platform. A **viewer** sets it to 1 to see SCRIBE art instead; a card **cannot** turn it on (it would restyle text the sender did not style), which differs from the switches that accept a card hint.

When on, §E.6 splits the cluster as usual (ZWJ sequences decompose first, joiners dropped). For each remaining cluster that is **one emoji codepoint** (U+FE0F ignored) equal to a sticker's `unicode`:

- it draws as that **sticker**, and a **skin-tone modifier** on a hand sticker selects the tone id (1280–1369); a modifier on any other sticker is dropped;
- **U+FE0E** (text presentation), a keycap, a flag, a base with an unsupported modifier combination, and every emoji with no sticker stay on the **§E path** (reference set, system font, box);
- the matched sticker follows switch 18 for color or monochrome (mono, print and e-ink themes tint it, §F.5), and the **line height and baseline** are those of §E.5;
- a **lexicon token** (§E.4) decodes to its codepoints first and is then matched like any other emoji.

The sheet shows the same seven emoji with the setting off and on. Without library 12 the setting has nothing to draw with and has **no effect**.

## F.9 Artwork license and provenance

- The 193 pictures are **original work**: drawn by the prototype's drawing code (`stickerkit.py`, `sticker_*.py`) from circles, ellipses, rounded rectangles, polygons and paths, for this project. **No third-party emoji art was used, traced, converted or compared point by point**, and no font outline is part of them.
- License: the **project license** (the SCRIBE specification repository is **Apache-2.0**), for the drawing source, the packed library bytes and the registry. A downstream implementation may ship the pictures under that license.
- **Not a clearance opinion.** The pictures depict common subjects (a thumbs up, a face, a radio); the shapes are generic, but this ADR does not claim legal clearance. Question 10 asks for a review before the library is frozen, and for the choice between the project license and CC0 if third parties will ship the art.
- The library is called **stickers**, not emoji, to keep them apart from Unicode and from any vendor's emoji design.

## F.10 Limits (ADR 0009 additions)

Same policy as everywhere: **stop drawing, show a notice, never reject.** A sticker draws at most **27 shapes** (the measured maximum of the 193; the check is in the vectors), so a drawing with N stickers costs at most 27 N shapes against the existing 100 000-shape budget; **at most 256 sticker draws per `D` chunk** (a repeat unit of a line style counts each repeat), after which the receiver draws boxes.

## F.11 Fallbacks and interactions

| situation | result |
|---|---|
| receiver without library 12 | §F.7 step 2 or 3: the Unicode emoji by §E, else a labelled box |
| extended id on a core-only receiver | the equivalent Unicode emoji |
| unknown id (for example 1500, 2048) | a labelled box with the decimal id |
| tint id, receiver cannot tint | the color picture |
| `lib_caps` | bit 9 `stickers`; advisory, a sender may skip it (the fallback is complete) |
| library 12 newer than the card | the card's ids are a subset (append-only) |
| setting 19 on, receiver without library 12 | no effect |
| a sticker in a `tstr` | not defined; the id bytes are text |

## F.12 Conformance vectors for stickers

Checked in as `spec/library/stickers-vectors.json` (generated by `build_stickers.py`; **466 vectors**). Python and Rust MUST match.

| vector | proves |
|---|---|
| `id_plan` | ranges, tone count and tint offset |
| `sticker_pack` ×193, `sticker_roundtrip` ×193 | per sticker: id, tier, Unicode, shape count, packed length and **sha256 of the packed bytes**; `pack(unpack(b)) == b` |
| `sticker_pack_kat` ×6 | full packed hex for 👍 ❤ ⭕ ⚡ 📻 🔥 |
| `id_decode` ×21 | varint bytes, sticker, tint and tone for ids 1024, 1087, 1088, 1216, the reserved gaps, the tone ids at their edges, tint ids, 2047, 2048, 640 and 128 |
| `use_fallback` ×28 | seven ids on four receiver levels: vector, Unicode, or box |
| `use_cost` ×3 | op bytes for a default `USE`, id bytes, alias bytes |
| `tint_map` ×3, `lum_kat`, `skin_map` | integer tint maps for eight roles at three ink and paper pairs, luminance known answers, the five skin pairs |
| `emoji_art` ×13, `zwj_before_match` | the setting off and on: 👍, 👍🏽, 😀 with tone (dropped), ❤ with and without FE0F/FE0E, ☃, 🫡, 🎤, a flag, a keycap, a hand with a mid and the darkest tone, and a person with a tone (no sticker); ZWJ splits first |
| `setting_default`, `library_hash_mismatch` | switch 19 defaults to 0; a mismatch never rejects |

## F.13 Visual index

`symbol-index.png` / `.svg` draw **all 193 stickers from their packed bytes**: the core 64, then the extended 129 by group, with id, packed bytes and the matching codepoint on each tile. Below: the id plan, the five tones of four hand stickers with their ids, a **recolor** panel (color ids; tint with dark ink on white; light ink on dark paper; a red stroke on cream), a **four-scene panel** (a QSL card, a map overlay, `PRIM` badges, a power line whose line style repeats a sticker), the **fallback** of five ids on four receiver levels, the **setting** off and on, a 16 / 24 / 32 / 48 px legibility strip, and the byte-cost table. `swatches/sticker_NNNN_name.svg` (193 files, 128 px) and `index-symbols.json` feed the editor picker.

---

# Section G. MATH NOTATION (the `MATH` op `6D` and library 16)

**Matthew's brief:** *full* math and equation rendering, not a subset, in the same style as everything else here: send a few bytes of structure, let the receiver draw it. Prototype: `mathkit.py`, `mathcorpus.py`, `build_math.py`; visual index `math-index.png` (29 worked examples, 235 vectors).

## G.1 What this is, in plain terms

An equation is sent as a **small tree of tokens** (a prefix token tree, one byte per symbol or structure in the common case), not as a LaTeX string and not as a picture. The receiver lays the tree out with a fixed integer **box model** (the TeX model, with our own constants), draws it with the **Hershey stroke fonts** every receiver already carries plus one small glyph library (library 16), and, if it cannot, shows **plain linear text** produced from the same tree. Quantities with units (`QTY`) are real §D quantities, so a viewer sees `25 kt` as `46 km/h` with the usual indicator.

Everything in G is covered by the shared rules at the top of this ADR:

| rule | in G |
|---|---|
| 0 B when unused | no existing op, card or stream changes; no `MATH` op, no cost; library 16 is not sent on air (it ships with the decoder) |
| defaults cost 0 B | display style, centred, automatic numbering, current text size and stroke colour, generated fallback: all omitted |
| parameters, not pictures | a tree, 20–90 B for real equations; the picture (3–9× larger as strokes) is never sent |
| no growth versus alpha | alpha decoders skip the op by length (core version 2 gate) and show the fallback line, §G.9 |
| fallback | linear text from the tree (`P_r = P_t G_t G_r(λ/(4πd))^2`); a `str` carried in the op wins when present |
| vectors | 235 conformance vectors (§G.12) |
| fictional or W1AW data | all 29 examples are generic physics and radio formulas; no station data |

## G.2 The op

```
6D MATH   u len
          b flags       bit 0 display (1) or inline (0)
                        bit 1 size present        u cap-height in canvas units; default = the current TSIZE
                        bit 2 numbered            one equation, number it (n) at the right edge, counter +1
                        bit 3 tag present         str: a custom label instead of the number (counter does not advance)
                        bit 4 width present       u: centre the display inside this width and put numbers at its right edge
                        bit 5 fallback present    str: editor-written linear text (default: generated from the tree, 0 B)
                        bits 6-7                  reserved, 0, ignored
          P anchor      display: horizontal centre of the equation, y = baseline of the first line
                        inline: left end of the baseline
          [u size] [str tag] [u width] [str fallback]   in flag-bit order
          payload       the token tree, to the end of the op (len tells where)
```

The op byte, length byte, flags and a 2 B anchor are **5 B**; the payload follows. So the floor for a placed equation is 5 B plus the tree. Equations inside a `TEXT` run are not part of this ADR (they use one `MATH` op per equation, anchored where wanted).

**Equation numbers** count per card (one `D` chunk), from 1, in reading order; each numbered row of an `align` and each op with flag bit 2 takes the next number. An `EQREF` token `(n)` in any later or earlier equation is drawn as the text `(n)`; the editor assigns the numbers it refers to.

### G.2.1 Token tree

A token is one byte. The tree is written in **prefix order**: a structure token, then its children.

| byte | token | children | meaning |
|---|---|---|---|
| `00` | EMPTY | none | empty group |
| `01` | ROW `u n` | n | an explicit horizontal list |
| `02` | FRAC | num, den | fraction |
| `03` | SQRT | body | square root |
| `04` | ROOT | index, body | n-th root |
| `05` | SUP | base, exponent | |
| `06` | SUB | base, index | |
| `07` | SUBSUP | base, index, exponent | |
| `08` | BIGOP | sym (one token), lower, upper | Σ Π ∫ ∮ ∬ ∭ ⋃ ⋂; limits above/below or beside, §G.6.5 |
| `09` | FUNC `b id` | lower limit | named function (`sin cos … lim max det`), 32 ids, upright text; limit-style functions put the child below in display style |
| `0A` | ACCENT `b kind` | body | 1 hat, 2 bar, 3 dot, 4 ddot, 5 vec, 6 tilde, 7 check, 8 acute, 9 grave, 10 breve, 11 widehat, 12 widetilde, 13 overline, 14 underline, 15 overrightarrow, 16 overbrace, 17 underbrace |
| `0B` | DELIM `b lr` | body | stretchy delimiters, left code in the high nibble, right in the low: 0 none, 1 `(`, 2 `)`, 3 `[`, 4 `]`, 5 `{`, 6 `}`, 7 `\|`, 8 `‖`, 9 `⌊`, 10 `⌋`, 11 `⌈`, 12 `⌉`, 13 `⟨`, 14 `⟩` |
| `0C` | MATRIX `b kind  u rows  u cols` | rows × cols cells (row-major) | 0 none, 1 `( )`, 2 `[ ]`, 3 `{ }`, 4 `\| \|` (determinant), 5 `‖ ‖` |
| `0D` | CASES `u n` | n pairs (value, condition) | left brace, two left-aligned columns |
| `0E` | ALIGN `u rows`, per row: `b rowflags  u cells` then the cells | | aligned equations; row flag bit 0 = numbered |
| `0F` | TEXT `u n` + UTF-8 | | upright words (`\text{otherwise}`) |
| `10` | STYLE `b k` | body | 1 bold, 2 upright, 3 calligraphic, 4 fraktur, 5 blackboard; 8 display, 9 text, 10 script, 11 scriptscript size |
| `11` | SPACE `b k` | none | 0 thin, 1 medium, 2 thick, 3 quad, 4 qquad, 5 negative thin |
| `12` | OVER | top, base | `\overset` |
| `13` | UNDER | bottom, base | `\underset` |
| `14` | BINOM | top, bottom | stretchy parentheses around a stacked pair |
| `15` | QTY `s mantissa  s exp  u uq` | none | a quantity: value = mantissa × 10^exp, `uq` = unit id `<< 1 \| lock`, §G.7 |
| `16` | UNIT `u id` | none | a unit symbol alone (`\unit{MHz}`) |
| `17` | EQREF `u n` | none | `(n)` |
| `18`–`1C` | ROW of 2, 3, 4, 5, 6 | the children | one byte instead of `01 n` |
| `21`–`7E` | ASCII | none | the character itself: letters (math italic), digits (upright), `+ − * = < > ( ) [ ] , ; : ! / \| ' .` |
| `7F` | ESC `u cp` | none | any other Unicode code point |
| `80`–`E8` | SYM1 | none | one of the **105 library-16 symbols** by index (`80` + i); `E9`–`FF` reserved; §G.3 |

`s` is a zig-zag varint, `u` an unsigned LEB128 varint, `b` one byte. A decoder that meets an unassigned tag stops the op (§G.9). Spaces in the source are not tokens; spacing comes from the atom classes (§G.5). The tree is canonical: no nested ROW inside ROW, no 1-child ROW, no EMPTY except where a child is required; the encoder normalises, the decoder rejects nothing (it draws what it reads).

**The payload is the list of children of an implicit top-level ROW** (no ROW header, so a one-item equation is just that item).

**Worked example (the Friis equation, 23 B payload):**

```
06 50 72 | 3d | 06 50 74 | 06 47 74 | 06 47 72 | 05 0b 12 02 8a 19 34 8f 64 32
SUB P r  | =  | SUB P t  | SUB G t  | SUB G r  | SUP DELIM"(" ")" FRAC λ ROW3(4 π d) 2
```

That is `P_r = P_t G_t G_r ( λ / (4πd) )^2`: six top-level items, 23 B. Each subscripted letter is 3 B; λ and π are one byte each (SYM1).

## G.3 Library 12 `math-glyphs-v1`

Hershey fonts carry Latin, digits and a Greek font, but not the operators, relations, big symbols and arrows that real equations need. Library 12 adds exactly those, **drawn in the same Hershey style** (single-stroke, 21 FU cap height), from the public-domain Hershey data (the math-low set, the Greek and script fonts) plus a few strokes built by rule (θ, ∂, ∇, ≤, ≥, ≈, ∝, ∞, ∮, ⇒ and the arrows).

| group | entries | examples |
|---|---|---|
| lowercase Greek | 25 | α β γ δ ε ζ η θ ι κ λ μ ν ξ ο π ρ σ τ υ φ χ ψ ω ϑ (all 24 plus the variant theta) |
| uppercase Greek (those that differ from Latin) | 11 | Γ Δ Θ Λ Ξ Π Σ Υ Φ Ψ Ω |
| relations (class rel) | 28 | ≤ ≥ ≠ ≈ ≅ ≡ ∼ ∝ ∈ ∉ ⊂ ⊃ ⊆ ⊇ → ← ↔ ⇒ ⇐ ⇔ ↦ ∥ ⊥ ≪ ≫ ≲ ≳ ⊢ ∣ |
| binary operators (bin) | 13 | ± ∓ × ÷ · ∘ ∗ ∪ ∩ ∧ ∨ ⊕ ⊗ |
| big operators (op) | 8 | ∑ ∏ ∫ ∮ ∬ ∭ ⋃ ⋂ |
| ordinary symbols | 20 | ∞ ∂ ∇ ℓ ℏ ∀ ∃ ∅ ′ ″ … ⋯ ⋮ ⋱ ℜ ℑ √ ° ‰ |
| ASCII operators | 6 | `+ − * = < >` are drawn from the math font so they have the proper length and weight, not the Times ones |
| **total** | **111** | **3 922 B packed, 2 405 B deflated** (105 symbols with tokens `80`–`E8`, plus the 6 ASCII operator glyphs, which are not tokens) |

(The registry file `math-glyphs-v1.json` lists every row: code point, LaTeX name, class, spoken name and where its strokes come from.)

**Packing.** One glyph is `adv u8` (advance in FU), `nstrokes u8`, then per stroke `npts u8` and `(x u8, y s8)` pairs in **quarter-FU**; glyph box rules are in §G.5. It is a library object (signed, hashed, append-only, ADR 0013 §8), **never sent on air**, and read at decode time; `lib_caps` bit 10 `math` says a receiver has it. The table order is the SYM1 index (`80` + i) and is **frozen**; new symbols append, so tokens never change meaning. Hershey fonts 5, 6, 7, 8, 9, 12 and 17 (Times roman, bold, italic, bold italic, scripts, gothic, symbolic) are already in the spec (§6) and cost nothing new: roman digits, math italic letters, bold, calligraphic and fraktur variants come from them.

Which Hershey font draws what: **Latin letters = Times italic (7)**, digits and punctuation = Times roman (5), `\mathbf` = Times bold (6), `\mathrm` and function names = Times roman (5), `\mathcal` = Script (9), `\mathfrak` = Gothic English (12), `\mathbb` = Times roman drawn twice 1.5 FU apart (a conventional double-strike; no new font). A letter that a font lacks falls back to Times roman.

## G.4 Fixed units and metrics (what makes every decoder agree)

All layout is **integer**. The unit is **sfu = 1/16 of a font unit (FU)**; one FU is the Hershey unit at the nominal size (cap height **21 FU**, x-height **14 FU**, descender 7 FU, **math axis 9 FU** above the baseline). A MATH op is laid out at 1 FU = 1 and scaled once, by the factor `size / 21 FU`, when drawn; nothing inside layout uses a float.

* **Rounding.** `sc(v, st) = ⌊(2·v·n + d) / (2·d)⌋` with `(n, d)` = (1,1) for styles D and T, (7,10) for S, (1,2) for SS. `mulr(v, (a, b))` is the same formula with `(a, b)`. All divisions are floor divisions on integers, including for negative values.
* **Styles.** D display, T text, S script, SS scriptscript, each **cramped or not** (cramped lowers superscripts). Superscript and subscript style: D, T → S; S, SS → SS. Fraction children: D → T, T → S, S, SS → SS (the denominator is cramped). Radical index: SS. Limits above and below a big operator: S. Cells of matrices and cases: T when the surrounding style is D, otherwise unchanged. A `STYLE 8–11` token forces a style; `display=0` starts at T.
* **Glyph box.** From the glyph strokes scaled by `sc` per coordinate: width = `sc(advance)`, height = `sc(max y)`, depth = `sc(−min y)` (min of 0). A glyph with no strokes (space) is a blank box with its advance.
* **Box.** `(w, h, d, items, class)`: `w` width, `h` height above the baseline, `d` depth below it, `items` a list of drawn polylines and quadratic curves with absolute positions; `class` is the atom class (§G.6). Boxes are placed by a baseline offset and a left offset; the placed box takes the union.
* **Constants** (all in FU, unscaled unless stated): rule thickness θ = 1; null delimiter space 1; fraction gap 3 in D, 2 otherwise (scaled with `sc`); super drop 4, sub drop 2 (scaled by the script style); super minimum 9 (D), 8 (T, S, SS), 6 (cramped); sub minimum 3 (sub alone), 5 (with a superscript); script-to-script gap 3; script space after 1; integral superscript kern 3; limit gap 3; radical gap 2 in D, 1 otherwise; text space 8; thin, medium, thick space 4, 5, 7; quad 24, qquad 48; strut 17 above and 7 below in tables; row separation 3 (tables), 6 (aligned equations); column separation 10 (matrix), 8 (cases); equation-pair separation 24; minimum delimiter height 22; delimiter-to-body pad 1.5 (`sc(24, st)` in sfu).

## G.5 Atom classes and spacing

Every box in a row has a class: **ord, op, bin, rel, open, close, punct, inner**. Letters, digits, `∞ ∂ ∇` and unknown symbols are ord; `+ − ± × ÷ · ∘ ∪ ∩ ∧ ∨ ⊕ ⊗` bin; `= < > ≤ ≥ ≈ ∈ → ⇒ …` rel; `( [` open; `) ]` close; `, ;` punct; big operators and named functions op; fractions, stretchy delimiters, matrices and cases inner. Class follows through scripts (`x^2` is ord) and accents.

A **bin that is first, last, or next to a bin, op, rel, open or punct** becomes ord (so `−x` and `(−1)` are unary, not binary). Then the space between neighbours is taken from this table (T = thin 4 FU, M = medium 5, K = thick 7; a value in brackets applies **only in D and T**, never in S and SS; no entry = 0):

| left \ right | ord | op | bin | rel | open | close | punct | inner |
|---|---|---|---|---|---|---|---|---|
| **ord** | 0 | T | (M) | (K) | 0 | 0 | 0 | (T) |
| **op** | T | T | – | (K) | 0 | 0 | 0 | (T) |
| **bin** | (M) | (M) | – | – | (M) | – | – | (M) |
| **rel** | (K) | (K) | – | 0 | (K) | 0 | 0 | (K) |
| **open** | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| **close** | 0 | T | (M) | (K) | 0 | 0 | 0 | (T) |
| **punct** | (T) | (T) | – | (T) | (T) | (T) | (T) | (T) |
| **inner** | (T) | T | (M) | (K) | (T) | 0 | (T) | (T) |

(`–` = cannot occur after the bin → ord rule; treated as 0.) Spaces are **not scaled with the style**; in S and SS only the unbracketed entries apply. In an aligned equation the first cell after `&` starts with an empty ord, so a leading `=` or `+` gets its relation or operator space exactly as in TeX's `{}=`.

## G.6 Layout rules (normative)

In every rule, `A = sc(9 FU, st)` is the axis and `θ = sc(1 FU, st)`; `place(parts)` puts each child box at the stated left offset and baseline offset and takes the union (h = max top, d = max depth, w = max right edge).

**G.6.1 Row.** Boxes left to right, plus the space from §G.5 between neighbours. Height, depth: the max over the children.

**G.6.2 Scripts.** `ss` = script style of `st`. For a base that is a **single character box** (`char` flag), `u = v = 0`; otherwise `u = base.h − sc(4 FU, ss)` and `v = base.d + sc(2 FU, ss)`. Let `smin` = 6 FU (cramped), 9 FU (D) or 8 FU (otherwise) and `X = 14 FU`.

* superscript only: `p = max(u, smin, sup.d + ⌊X/4⌋)`;
* subscript only: `q = max(v, 3 FU, sub.h − ⌊4X/5⌋)`;
* both: `p` as above, `q = max(v, 5 FU)`; if the gap `(p − sup.d) − (sub.h − q)` is under 3 FU, add the shortfall to `q`, then `ψ = ⌊4X/5⌋ − (p − sup.d)`, and if `ψ > 0` do `p += ψ`, `q −= ψ`.

The superscript sits at `x = base.w + kern` (kern 3 FU after an integral sign, else 0) and baseline `+p`, the subscript at `x = base.w` and baseline `−q`; the result is 1 FU wider. A subscript is laid out **cramped**. A prime is a superscript.

**G.6.3 Fraction.** Children style `s2`; the denominator is cramped; `c = sc(3 FU (D) or 2 FU, st)`. Numerator baseline `+(A + ⌊θ/2⌋ + c + num.d)`, denominator baseline `−(den.h + c + ⌊θ/2⌋ − A)`. Width `max(num.w, den.w) + 2 FU`, each child centred; the rule is a stroke from 1 FU to `w − 1 FU` at height `A`. Binomial: the same without the rule, gap `sc(2 FU, st)`, wrapped in parentheses.

**G.6.4 Radical.** Body cramped; `gap` = 2 FU (D) or 1 FU; `yb = −body.d`, `yt = body.h + gap + 1 FU`, `H = yt − yb`, `Wr = 5 FU + ⌊H/6⌋`. The sign is one polyline through `(0, yb + ⌊42H/100⌋)`, `(⌊22·Wr/100⌋, yb + ⌊48H/100⌋)`, `(⌊50·Wr/100⌋, yb)`, `(Wr, yt)`, `(Wr + body.w + 2 FU, yt)`; the body starts at `x = Wr + 1 FU`. For an n-th root the index (style SS) is placed with its right edge at `⌊Wr/2⌋` and baseline `yb + ⌊55H/100⌋`, and everything shifts right by `max(0, idx.w − ⌊Wr/2⌋ + 1 FU)`.

**G.6.5 Big operators and limits.** The symbol glyph is scaled by `mulr(·, (14, 10))` in D (except ⋃ ⋂, whose glyphs are already large), then **centred on the axis** (`dy = A − ⌊(h − d)/2⌋`). In D, `∑ ∏ ⋃ ⋂` and the limit-style functions (`lim limsup liminf max min sup inf Pr det`) put the limits **above and below**: width = max of the three, all centred, upper baseline `symbol.h + 3 FU + hi.d`, lower baseline `−(symbol.d + 3 FU + lo.h)`, limits in style S (lower cramped). Otherwise (T and smaller, and all integrals) the limits are **scripts** (§G.6.2) with the integral kern. Named functions are upright Times text, class op.

**G.6.6 Accents and over/under.** An accent sits `2 FU` above the body top (`1 FU` below the bottom for underline; `2 FU` for an underbrace), centred on the body for narrow accents and spanning the body width for wide ones (`widehat widetilde overline underline overrightarrow overbrace underbrace`). Shapes are fixed polylines or quadratic curves in FU (`hat`: ±3 wide, 3 high; `bar`: ±3 at 1 high; `dot`: a 0.6 FU circle, `ddot` two at ±2; `vec`: line plus a head at the right; `tilde`: two quadratics; the brace shapes use a 3 FU rise with a 2 FU point); the exact point lists are in `mathkit.py::accent_items` and fixed by the vectors. `\overset{a}{b}` and `\underset` put `a` in style S above or below `b` with a 2 FU gap.

**G.6.7 Stretchy delimiters.** Height of the body from the axis: `δ = max(body.h − A, body.d + A)`. Delimiter height `H = max(sc(22 FU, st), ⌊2δ·901/1000⌋, 2δ − 5 FU)` (TeX's 90.1 % and 5 pt rule), centred on the axis. Parentheses are one quadratic curve with the bulge `sc(3 FU) + ⌊H/24⌋`; brackets, floors and ceilings are polylines (5 FU wide); braces are a fixed polyline with a 2 FU notch; bars are 4 FU (single) or 7 FU (double) wide; angle brackets are 6 FU wide. A 1.5 FU pad separates delimiter and body. These shapes are **parametric** (no glyph data); any height is the same shape stretched, so no decoder needs a font with tall variants.

**G.6.8 Matrices, determinants, cases.** Cells are laid out in the cell style; each row's height is `max(17 FU, tallest cell)`, depth `max(7 FU, deepest)`; rows are `3 FU` apart; columns have the widest cell's width and are `10 FU` apart (centred cells); the whole block is centred on the axis and wrapped by delimiters of kind 0–5 (`MATRIX_DELIM`: none, `( )`, `[ ]`, `{ }`, `| |`, `‖ ‖`). **Cases** is a left brace (kind 5, height by the block) followed by two **left-aligned** columns 8 FU apart and 2 FU from the brace.

**G.6.9 Aligned equations and numbering.** Each row has cells that alternate **right-aligned** (odd, before `&`) and **left-aligned** (even); a left cell begins with an empty ord atom (§G.5). Column pairs are `24 FU` apart; row baselines are separated by `6 FU` plus the heights and depths of the rows (each at least the strut). With a `width`, the whole block is centred in it, otherwise it is as wide as it is (plus the number column when any row is numbered). **A numbered row** (row flag bit 0, or op flag bit 2) is followed at the right edge by `(n)` in text style, `n` = the card's equation counter; a `tag` replaces `(n)` for the first numbered row and does not advance the counter. A one-row `ALIGN` is the same as a single equation.

**G.6.10 Text, spaces, styles.** `TEXT` is upright Times with a word space of 8 FU. `SPACE` boxes are thin 4, medium 5, thick 7, quad 24 and qquad 48 FU; `\!` (kind 5) is 0.

## G.7 Units integration with §D

`QTY` and `UNIT` tokens put real §D quantities inside equations: `\qty{25}{kt}` stores mantissa 25, exponent 0 and the unit id of kt (<< 1, lock bit 0). At display time the **viewer converts it like any §D value**: role by the unit's dimension (length → distance, speed → speed, temperature → temp, pressure → baro), the viewer's unit system and number format (§D.5, §D.7), so a US viewer sees `25 kt` and a metric viewer `46 km/h`, with the §D.15 converted-indicator and **Show original**. The **lock bit** keeps the unit as written (`\qty*{25}{kt}`); **wavelength is never converted** and frequency never becomes wavelength (§D.6). A `UNIT` token alone is a symbol (`MHz`, upright, thin space before it when it follows a number). Inside a MATH op a quantity is drawn as upright text in the equation's style; the unit symbols come from the §D registry (ids 1–89).

## G.8 LaTeX import and export (editor)

The editor accepts **LaTeX math** and writes the tree; it also exports any tree back to LaTeX. The mapping is **1:1 for this subset**, and the importer reports an error naming the command for anything else (it never guesses):

* structures: `\frac \dfrac \tfrac \binom \sqrt \sqrt[n] ^ _ ' \left … \right \overset \underset \stackrel \text \textrm \mbox \tag \eqref`, spaces `\, \: \; \! \quad \qquad`, style switches `\displaystyle \textstyle \scriptstyle \scriptscriptstyle`;
* fonts: `\mathrm \mathbf \boldsymbol \mathcal \mathfrak \mathbb \operatorname`;
* accents: `\hat \bar \dot \ddot \vec \tilde \check \acute \grave \breve \widehat \widetilde \overline \underline \overrightarrow \overbrace \underbrace`;
* big operators: `\sum \prod \int \oint \iint \iiint \bigcup \bigcap` with `_ ^`, limits on `\lim \max \min \sup \inf \limsup \liminf \det \Pr`; the 32 named functions;
* environments: `matrix pmatrix bmatrix Bmatrix vmatrix Vmatrix cases aligned align equation gather eqnarray split` (starred forms are unnumbered);
* symbols: all 105 symbol names (`\alpha … \omega`, `\Gamma … \Omega`, `\le \ge \ne \approx \propto \infty \partial \nabla \pm \times \cdot \in \to \Rightarrow …`) and ASCII;
* units (extension): `\qty{25}{kt}` (convertible), `\qty*{25}{kt}` (locked), `\unit{MHz}`, written in the same braces as the `siunitx` package.

Not in the subset (error, never silent): macros and `\newcommand`, `\begin{array}` with column specs, `tikz`, `\color`, `\substack`, `\xrightarrow`, `\bigoplus` and other big operators outside the eight, `\hbox` and any other TeX primitives, `\label` (use `\tag`). Export is canonical: it writes `\frac`, `\sqrt`, `\left…\right` and `\operatorname`; **export then import is the identity on the tree for all 235 vectors** (`latex_canonical`). Cases and alignment keep their environment names.

## G.9 Linear-text fallback and spoken text

If the op is unknown, the stream is v1, library 16 is missing, or the op has the fallback flag with an editor string, the receiver draws **plain linear text**. When no string is carried it is **generated from the tree** by fixed rules: Greek and operators as Unicode, `/` for fractions (parentheses when the numerator or denominator is not a single token), `^`, `_` for scripts, `√( )` and `ⁿ√( )` for roots, `Σ(n=0..∞)` for limits, `[[a, b], [c, d]]` for matrices, `{ … if … }` for cases, newline between aligned rows. Examples: `P_r = P_t G_t G_r(λ/(4πd))^2`, `L_ft = 468/(f_MHz)`, `δ = √(2/(ωμσ))`. The same tree produces **spoken text** for screen readers (§I.5): `P sub r equals the fraction P sub t G squared lambda squared sigma over open parenthesis 4 pi close parenthesis cubed R to the 4 end fraction`.

## G.10 Byte costs (measured by the prototype)

"LaTeX" = the source string; "text op" = the linear-text fallback sent as an ordinary `TEXT` op (text + 4 B); "strokes" = the same picture as hand-drawn `POLYLINE` ops (Hershey strokes, one op per glyph run, the cheapest honest drawing); "PNG" = a 1-bit PNG of the rendered equation, deflated. `MATH op` = 5 B + payload.

| equation | LaTeX | text op | **MATH op** (payload) | strokes | 1-bit PNG |
|---|---|---|---|---|---|
| Friis `P_r = P_t G_t G_r (λ/4πd)²` | 55 | 34 | **28** (23) | 730 | 1 078 |
| half-wave dipole `L = 468 / f` | 46 | 22 | **26** (21) | 586 | 694 |
| Ohm's law and power | 44 | 36 | **27** (22) | 718 | 1 024 |
| radar range equation | 51 | 41 | **31** (26) | 868 | 1 165 |
| **the four together** | **196** | **133** | **112** | **2 902** | **3 961** |
| Smith chart: Γ and VSWR | 96 | 80 | **58** (53) | 976 | 1 531 |
| Fourier transform pair (2 lines, integrals with limits) | 165 | 92 | **77** (72) | 1 872 | 2 478 |
| Maxwell, 4 lines, numbered (1)–(4) | 242 | 144 | **86** (81) | 2 344 | 3 301 |
| S-parameters (2×1 = 2×2 · 2×1) | 129 | 51 | **50** (45) | 1 324 | 1 337 |
| 3 × 3 determinant, expanded | 81 | 81 | **50** (45) | 2 132 | 2 470 |
| skin depth `δ = √(2/ωμσ)` | 39 | 24 | **14** (9) | 292 | 614 |
| **all 29 examples** | **2 158** | **1 521** | **1 092** (947) | **30 138** | **38 456** |

**What these say, honestly.** The tree is **about half the size of the LaTeX string** and **about 28 % smaller than plain text** across the 29 examples (the more structure, the bigger the win: Maxwell 86 B against 242 B), and **26–35 times smaller than a drawing**. A short formula such as `L = 468 / f` is **about the same size as plain text** (26 B against 22 B); it is not cheaper than words, it is the same price for **real notation that lays out and scales, converts units and reads aloud**. Sending a picture of an equation costs 25–40 times more and cannot do any of that.

**Per feature, extra bytes** over the bare symbols: a fraction 1 B, a superscript or subscript 1 B, a square root 1 B, a Greek letter 0 B (1 token), a stretchy pair of delimiters 2 B, a matrix 4 B + cells, a numbered row 1 B, an accent 2 B, a big operator 2 B + its two limits (1 B each when empty).

## G.11 Limits (ADR 0009 additions)

Same policy as everywhere: **stop drawing, show a notice, never reject.**

| limit | value |
|---|---|
| payload | ≤ 4 096 B; tree depth ≤ 24; nodes ≤ 2 000 per op |
| matrix / cases / align | ≤ 16 × 16 cells; ≤ 32 cases; ≤ 32 rows × 8 columns |
| `MATH` ops per `D` chunk | ≤ 256, and ≤ 20 000 strokes in all (inside the existing shape and op budgets) |
| style-changing nesting | ≤ 8 `STYLE` tokens deep |
| fallback string | ≤ 1 024 B |

An op over a limit draws its **fallback** (linear text) and a notice; a decoder never allocates from a count it has not checked against these limits.

## G.12 Conformance (235 vectors, `math-vectors.json`)

Every vector holds: LaTeX source, payload hex, generated linear text, the canonical LaTeX re-export, and **integer layout metrics** (`w`, `h`, `d`, stroke count and a SHA-256 of the full stroke list) in display and inline style. A decoder passes when its box metrics and stroke hash equal the file's, byte for byte. The set covers:

* every **library-16 symbol** (103 vectors, one per symbol: its box and stroke hash);
* **132 structure vectors**: fractions (simple, nested, in a script, unequal), square and n-th roots (simple, tall, nested), scripts (sup, sub, both, prime, stacked, tall, cramped), `sum prod int oint iint iiint bigcup` with limits above and below or beside (and in inline style), `lim max`, named functions, **all 17 accents**, **all 14 stretchy delimiter codes** plus a null and a mixed pair, **all 6 matrix kinds** (2 × 1 to 3 × 3, with fractions and dots), cases, aligned and numbered equations, binomials, over and under, the five font variants, `TEXT`, all six `SPACE` kinds, the atom-class spacing cases (operators, relations, unary minus, punctuation, op-ord, inner), `\displaystyle`, and `QTY` and `UNIT` for the default viewer;
* **whole equations**: the 29 examples of the visual index (Friis, dipole, Ohm, radar, Smith, Maxwell (numbered), Fourier, S-parameters, determinant, and the rest);
* **encoding**: payload hex for each; round trip tree → bytes → tree → LaTeX → tree.

CI also checks that **no `MATH` op means no extra byte** (a v1 stream is byte-identical to alpha) and that an unknown tag stops the op and draws the fallback.

## G.13 Visual index

`math-index.png` (and `.svg`), 2400 × 7 584 px, rendered by the prototype with the real stroke font and the layout above: the **box model anatomy** (a fraction, a root and a script annotated with the constants), the **atom-class spacing** table, the **token map** with bytes, the **library-16 glyph sheet** (111 glyphs by group), the 29 **worked equations** (Maxwell, Fourier, Smith chart Γ, Friis, matrices, determinants, cases, big operators and accents) each with LaTeX, payload hex and byte costs against text, LaTeX and strokes, a **units integration** panel (one `QTY` for six viewers), the **LaTeX subset** table, and the fallback line for each. Reading the sheet found the layout bugs listed in Appendix J.

---

# Section H. DIAGRAMS AND FLOWCHARTS (the `DIAGRAM` op `6E`)

**Matthew's brief:** a node and edge graph op. Node shapes are `PRIM` kinds or sticker ids, edges use ADR 0016 line styles and markers, labels are text, and **layout is computed by the receiver with an exactly specified algorithm** so every decoder draws the same picture. Prototype: `graphkit.py`, `diagramcorpus.py`, `build_diagrams.py`; visual index `diagram-index.png` (six templates, 32 shapes, edge styles, accessibility; 34 vectors).

## H.1 What this is, in plain terms

The sender lists **nodes** (a shape id and a label) and **edges** (from, to, optional style). It does **not** send coordinates. The receiver runs a fixed layout algorithm (layered top-down or left-right, tree, grid, circle, or the sender's own positions), routes the edges, and draws shapes and arrows with the existing line styles, markers and text. A six-line flowchart is about 200 B; the same picture as polylines is 600 B and cannot be re-laid out when the viewer's font or size differs. Pictures stay editable: the editor shows the same nodes and edges.

| rule | in H |
|---|---|
| 0 B when unused | no existing op changes; `DIAGRAM` is absent from every stream that does not use it |
| defaults cost 0 B | a **template id** supplies algorithm, direction, routing, shape, arrows and line style; every other field is behind a presence mask |
| parameters, not pictures | nodes and edges only; coordinates are computed, never sent (explicit positions are optional, 2 B a node) |
| no growth versus alpha | `DIAGRAM` is length-prefixed and rides the core-version-2 gate; alpha decoders skip it and show the fallback of §H.10 |
| fallback | the **node and edge list as text** (see §H.10) |
| vectors | 34 layout vectors + 5 PAV vectors (§H.12) |
| fictional or W1AW data | every example label is generic (Net control, Relay, Riverbend, W1AW); no station data |

## H.2 The op

```
6E DIAGRAM  u len
          P anchor              top-left corner of the drawing area
          u tmpl                template id (0 none, 1-6 below; 7-127 reserved core; 128+ library)
          u mask                bit 0 box        u w, u h: fit box; the drawing is reduced to fit, never enlarged
                                bit 1 layout     b: algorithm (bits 0-2) | direction << 3 | routing << 5 | hub << 7
                                bit 2 gaps       u gapx, u gapy (FU; default 24, 40)
                                bit 3 line style u: ADR 0016 LSTYLE id for edges (default: the template's)
                                bit 4 shape      b: default node shape (default: the template's)
                                bit 5 title      str
                                bit 6 columns    u: grid columns (default: automatic)
                                bit 7            reserved
          [fields in mask-bit order]
          u n                   node count, then n node records
          u m                   edge count, then m edge records
```

**Node record:** `b flags` (bits 0–4 = **shape 0–31**, bit 5 label present, bit 6 position present, bit 7 extra id present), `[str label]`, `[s x, s y]` (centre in units of 4 FU, **explicit layout only**), `[u id]` (for **shape 31 only**: a `PRIM` kind id 1–22 or a library 12 sticker id, §H.4; ignored on other shapes in this version). A label is `u len` + UTF-8; `\n` is a line break. The shape is always in the flags byte, so a node costs 1 B plus its label whatever the shape;

**Edge record:** `u from`, `u to` (node indexes, 0-based), `b flags`: bits 0–1 **ends** (0 template default, 1 no arrows, 2 arrows both ends, 3 arrow at the source), bit 2 line style present (`u` ADR 0016 id), bit 3 marker present (`b` ADR 0016 marker id), bit 4 label present (`str`), bit 5 reserved, bit 6 routing override (`b`). Style, marker and label follow in that order.

**Routing byte:** 0 orthogonal, 1 straight, 2 curved. **Algorithms:** 0 layered, 1 tree, 2 grid, 3 explicit, 4 circle. **Directions:** 0 top-down (TB), 1 left-right (LR), 2 bottom-up (BT), 3 right-left (RL).

The anchor and drawing scale: **1 FU = TSIZE / 21** canvas units (so text matches the card's text size), reduced uniformly to fit the `box` if one is given. Edges are drawn with the ADR 0016 line style (width, dash, color from the stroke state) and the ADR 0016 arrow-head marker unless the edge has its own; a node is drawn with the **current stroke and fill** (with theme roles `shade` for fill and `ink` for stroke).

## H.3 Templates (a template is a registry row; 1 B in the op)

| id | name | algorithm | direction | routing | default shape | arrows | edge style | use |
|---|---|---|---|---|---|---|---|---|
| 1 | flowchart | layered | TB | orthogonal | process (0) | yes | solid | procedures, decisions, loops |
| 2 | ICS org chart | tree | TB | orthogonal | ICS box (9) | no | solid | incident command, net roles |
| 3 | net topology | circle | – | straight | computer (25) | no | solid | stations on a net; `hub` flag puts node 0 in the middle |
| 4 | station block diagram | layered | LR | orthogonal | process (0) | yes | coax (102) | radio, amplifier, antenna, power |
| 5 | signal chain | layered | LR | orthogonal | process (0) | yes | solid | receiver and transmitter stages |
| 6 | state machine | layered | LR | orthogonal | state (13) | yes | solid | net sessions, protocol states |

Any mask field overrides the template (a station diagram top-down is `tmpl 4` with a layout byte). **Template 0** means everything is given; with nothing set the defaults are layered, TB, orthogonal, process, arrows, solid.

## H.4 Node shapes (0–31)

Shapes are **built in to the decoder as fixed outlines** (flowchart shapes, below) or are **`PRIM` kinds and sticker ids** (the symbol shapes), so no shape costs a byte of geometry on air. **Only the node's box size, not the outline, enters the layout**, so a decoder may draw any equivalent outline inside the box and still match the layout vectors.

| id | shape | id | shape | id | shape | id | shape |
|---|---|---|---|---|---|---|---|
| 0 | process | 8 | connector (circle) | 16 | radio (transceiver) | 24 | microphone |
| 1 | terminator (stadium) | 9 | ICS box (header band) | 17 | antenna | 25 | computer |
| 2 | decision (diamond) | 10 | preparation (hexagon) | 18 | amplifier | 26 | router / switch |
| 3 | data, I/O (parallelogram) | 11 | note (folded corner) | 19 | mixer | 27 | person |
| 4 | database (cylinder) | 12 | cloud | 20 | filter | 28 | power supply |
| 5 | document (wavy base) | 13 | state (rounded) | 21 | oscillator | 29 | ground |
| 6 | subroutine (double sides) | 14 | initial state (dot) | 22 | switch | 30 | dish antenna |
| 7 | manual input | 15 | final state (ring) | 23 | speaker | 31 | **library shape**: uses the node's `u id` |

Ids 14–30 are the **symbol shapes**: drawn from simple built-in strokes in a fixed 40 × 40 FU square at the top of the node, with the label under it (the reference outlines are in `diagram-index.png`). Shape 31 draws a **`PRIM` kind** (`u id` 1–22) or a **library 12 sticker** (`u id` 1024–1216, recolourable, §F) in a process-sized box, so any of the 193 stickers can be a node. **An unknown shape id, or shape 31 with an id the receiver does not know, draws a process box** with the id as a small label inside.

**Node box sizes (normative, FU).** `tw` = widest label line (Hershey roman advance for ASCII, library-16 advance for math symbols, 8 for a space, 20 for anything else), `th` = 24 per line. Process, terminator, state, note, subroutine: `w = max(48, tw + 20)`, `h = max(32, th + 12)`. Decision: both × 3/2 (floor). Data, preparation, manual input: `w + 16`. Database: `h + 12`. Document: `h + 6`. Cloud: `w + 20`, `h + 10`. ICS box: `w = max(w, 72)`, `h + 14`. Connector: a circle of diameter `max(36, tw + 12)`. Symbol shapes 14–30: `(max(40, tw + 6), 40 + (th + 4 if a label else 0))`; shape 31 is process-sized.

## H.5 Layout: the shared rules (all integer, FU)

Layout takes the **node boxes** (§H.4 sizes) and the **edge list** and returns node centres, edge routes, label anchors and the drawing size. Every operation is integer arithmetic; `⌊ ⌋` is floor division (also for negative numbers), `min` and `max` are on integers. There is no random choice: **ties are always broken by the lowest index.** Given the same nodes, edges and settings, every decoder produces the same numbers; the vectors (§H.12) check **centres, route points, label anchors, layer count, crossing count and the width and height**.

The frame for the layered and tree algorithms is **(across, along)**: *along* runs from layer to layer, *across* is the position inside a layer. For TB, `across = x`, `along = y`. For LR the boxes swap (`(w, h) → (h, w)`) and the result is transposed: `x = along`, `y = across`. For BT: `y = H − along`; for RL: `x = H − along`, `y = across` (H = the extent along). Grid, circle and explicit layouts work directly in (x, y); the direction only matters for the grid (LR means **column-major**, others row-major).

**Defaults:** `gapx = 24`, `gapy = 40` (between boxes across, between layers along), dummy-node gap 16, margin 12 around the drawing. After layout, everything is shifted so the smallest x and y (nodes and routes) are 12; `W` and `H` are the largest x and y plus 12.

## H.6 Layered layout (Sugiyama): the exact algorithm

Used for flowcharts, station diagrams, signal chains and state machines. The steps, in order:

1. **Cycle removal.** Depth-first search over the nodes in index order, following each node's out-edges in edge order. An edge to a node currently on the stack is a **back edge** and is **reversed** for the rest of the layout (and drawn with its arrow still at the true target). **Self-loops** (a = b) are set aside.
2. **Layering (longest path).** Process nodes in topological order (Kahn: a list of nodes with no unprocessed predecessors, kept sorted ascending, always take the first). `layer(v) = max(layer(u) + 1)` over predecessors, 0 for sources.
3. **Dummy nodes.** An edge spanning more than one layer gets one dummy node (box width 0, height 0) in each layer it crosses, created in edge order. Dummies take part in ordering and placement; **their gap is 16** instead of `gapx`.
4. **Initial order** inside a layer: ascending node index, dummies after real nodes in creation order. Positions `pos(v)` = index in the layer.
5. **Crossing minimisation: 8 sweeps** of the **barycentre** method. Sweep `s` (0-based): even `s` goes **down**, layers 1 … L−1, using the neighbours in the layer above; odd `s` goes **up**, layers L−2 … 0, using the neighbours below. A vertex's key is `(⌊1000 · Σ pos(u) / k⌋, pos(v), v)` over its `k` neighbours in the reference layer; with no neighbours the key is `(1000 · pos(v), pos(v), v)`. Layers are sorted by key (ascending) and positions updated **immediately**. After each sweep count the **crossings** (pairs of edges between adjacent layers whose order is reversed); remember the ordering of the first sweep that gives a **strictly smaller** count than the best so far (the initial order is the first candidate). Use the remembered best.
6. **Coordinates across.** Minimum distance between neighbours `i, i+1` in a layer: `s_i = ⌊(w_i + w_{i+1}) / 2⌋ + g`, where `g = gapx` if both are real nodes and 16 if either is a dummy. Initial positions: pack left to right with those distances. Then **8 rounds**, each a down pass (layers 1 … L−1, desired = `⌊mean of the centres of the neighbours above⌋`) and an up pass (layers L−2 … 0, neighbours below); a vertex without neighbours desires its current centre. In every layer the new centres come from the **pool-adjacent-violators fit** (§H.7), which finds the positions closest to the desired ones that keep every `s_i`.
7. **Along coordinate.** Layer thickness `B_l` = tallest node in the layer (`along` extent). Layer centres by a running sum: `y = 0`; for each layer `l`: `Y_l = y + ⌊B_l / 2⌋`, then `y += B_l + gapy`.
8. **Ports and routes (orthogonal).** For each node, its out-edges sorted by `(across of the next vertex on the edge's path, edge index)` leave from the far side at `x = c − ⌊w/2⌋ + ⌊(j + 1) · w / (m + 1)⌋` (j = rank, m = count), and its in-edges enter the same way on the near side. A **decision node** with two or more out-edges uses its **vertices**: the leftmost target (if its centre is left of `c − ⌊w/4⌋` and the left vertex is still free) leaves from the left vertex, the rightmost (right of `c + ⌊w/4⌋`) from the right vertex, any other from the bottom vertex. A route is the port, then, for each dummy and the end port: if it started at a side vertex a horizontal run to the target's across position and then along; if the across positions differ a **jog at the midpoint of the gap** (`⌊(y_cur + y_next)/2⌋`: along, across, along); straight and curved routing connect the same points directly. A **self-loop** is a 16 FU wide, 12 FU tall rectangle on the positive-across side of the node. Reversed edges are computed in their layer direction and reversed point order.
9. **Label anchor.** The **midpoint of the longest segment** of the route (first on ties, length = |dx| + |dy|); labels are centred there in script style (0.7 of the node text size).

Complexity is bounded: 8 sweeps and 8 coordinate rounds, each linear in nodes and edges; at the limits of §H.11 the work is well under 10⁶ operations.

## H.7 Pool-adjacent-violators (PAV), exact

To place `n` boxes with minimum distances `s_i` as close as possible (least squares) to desired centres `d_i`: let `P_0 = 0`, `P_i = P_{i−1} + s_{i−1}`; `y_i = d_i − P_i`. Keep a stack of blocks `(sum, count)`; push `(y_i, 1)`; **while the previous block's mean is larger than the last block's mean** (compared as `sum_a · count_b > sum_b · count_a`, no division) merge the last two. The value of a block is `⌊sum / count⌋` (floor); `c_i = value(block of i) + P_i`. Five PAV vectors fix this (including a negative-sum case, where floor matters).

## H.8 Tree layout

For org charts and hierarchies. **Parent assignment:** edges in order; an edge `a → b` makes `a` the parent of `b` **unless** `b` already has a parent or `b` is an ancestor of `a` (a cycle); such an edge is a **cross link** and is drawn straight. Roots are the nodes without a parent, in index order. **Measure:** `width(v) = max(w_v, Σ width(children) + gapx · (kids − 1))`. **Place:** a subtree occupies `[left, left + width(v)]`, its centre is the middle of that slot, the children (in edge order) are centred as a group inside it with `gapx` between slots; roots are placed left to right with **`2 · gapx`** between them. Layers are the depths; thickness and `Y_l` as in H.6 step 7. **Routes:** from the parent's bottom centre to the child's top centre with the orthogonal mid-gap jog (so siblings share a horizontal bus).

## H.9 Grid, circle and explicit layouts

* **Grid.** `cols` = the mask value, else `⌊√(n − 1)⌋ + 1` (integer square root; `1` for `n ≤ 1`); `rows = ⌈n / cols⌉`. Row-major (TB, BT, RL) puts node `i` at `(i mod cols, ⌊i / cols⌋)`; **column-major** (LR) at `(⌊i / rows⌋, i mod rows)`. Column width = widest node in the column, row height = tallest; cells are separated by `gapx` and `gapy`; each node is centred in its cell. Edges are straight.
* **Circle.** `m` nodes on the ring (all nodes, or all but node 0 with `hub`, which is placed at the origin). Node `j` takes angle step `k_j = ⌊64 j / m⌋`, drawn from the **top, clockwise**, with the 64-step integer table `SIN64`, `COS64` (Q12: `⌊4096 · sin(2π k / 64)⌉`, in the registry row `trig64-v1`, 64 B each as s16): point `= ((r · COS64[(k − 16) mod 64] + 2048) >> 12, (r · SIN64[(k − 16) mod 64] + 2048) >> 12)`. The radius **`r` is the smallest multiple of 4, from 24 up, such that** every neighbouring pair on the ring (and, with a hub, every ring node to the hub) is at least `⌊(max side of A + max side of B) / 2⌋ + gapx` apart (compared as squared integers). Edges are straight, clipped to the node boxes (§H.5 `clip`: the intersection of the centre-to-centre line with each box, computed in exact rationals and floored).
* **Explicit.** A node with `pos` is centred at `(4x, 4y)`. Nodes without `pos` are laid out as a **grid** among themselves, placed **below** the pinned nodes (top edge at `max(bottom of pinned) + gapy`) with its left edge at the leftmost pinned left edge. With **no** pinned node it is simply the grid. Orthogonal routes between boxes are one **elbow** (horizontal first if `|dx| ≥ |dy|`, else vertical) with the jog at the midpoint of the free span.

**Drawing (not tested by vectors).** Arrow heads are the ADR 0016 marker (default solid, 10 FU long, 4.5 FU half-width); curved routing draws the same points as a smooth curve (quadratic through the segment midpoints); line style, width and colour come from ADR 0016. **Only the numbers above (centres, route points, label anchors, W, H) are normative**; an editor may re-route cosmetically as long as it sends the same graph.

## H.10 Byte costs and fallback

The six templates are real engine output (`diagram-index.png`). "DIAGRAM op" = op byte + length + 2 B anchor + payload; "node and edge list" is the fallback text below, sent instead as a `TEXT` op; "hand-drawn" is the same picture as ordinary `POLYLINE` and `TEXT` ops (outline per node, a polyline and arrow head per edge, labels).

| template (example) | nodes / edges | payload | **DIAGRAM op** | node and edge list as a TEXT op | hand-drawn | hand-drawn ÷ DIAGRAM |
|---|---|---|---|---|---|---|
| flowchart: inbound message handling | 9 / 10 | 200 | **205** | 407 | 603 | 2.9 × |
| ICS organization chart | 12 / 11 | 326 | **331** | 567 | 725 | 2.2 × |
| net topology (star, simplex links) | 7 / 8 | 126 | **130** | 273 | 630 | 4.8 × |
| station block diagram | 9 / 8 | 160 | **165** | 356 | 534 | 3.2 × |
| signal chain: superheterodyne receiver | 10 / 9 | 157 | **162** | 373 | 612 | 3.8 × |
| state machine: net session | 6 / 8 | 126 | **130** | 289 | 673 | 5.2 × |
| **the six** | 53 / 54 | 1 095 | **1 123** | 2 265 | 3 777 | **3.4 ×** |

**Honest reading.** Label text dominates: a typical node costs **1 B for the shape plus its label** (6–18 B), an edge **3 B** (+ label). Savings against drawing are **2–5×**, not 20–100×; the real win is that the picture **re-lays out** (new font, larger text, other language) and edits as a graph. An explicit-position node costs 2–4 B more.

**Fallback: the node and edge list as text.** Two cases.

* **The receiver knows `DIAGRAM` but cannot draw it** (over a limit, or a text-only target such as the plain-text export): it prints the list **generated from the op**: a header line `flowchart "Inbound message handling": 9 nodes, 10 edges`, one line per node `[2] Valid format? (decision)`, one per edge `2 -> 3 : yes`.
* **The receiver does not know `DIAGRAM`** (alpha, v1): the stream is version 2, so it skips the op by length and shows its generic notice for an unknown op. To also give such receivers the list, the editor **may** send the same list as a `TEXT` op beside the graph (the 407 B column above for the flowchart); that is optional and never the default (0 B).

```
flowchart "Inbound message handling": 9 nodes, 10 edges
[1] Message received (terminator)
[2] Valid format? (decision)
[3] Log message (process)
...
1 -> 2
2 -> 3 : yes
2 -> 4 : no
```

## H.11 Limits (ADR 0009 additions)

| limit | value |
|---|---|
| nodes / edges per `DIAGRAM` | ≤ 256 / ≤ 1 024 (dummies included in the layered layout ≤ 4 096) |
| label length | ≤ 256 B per label; ≤ 6 lines |
| `DIAGRAM` ops per `D` chunk | ≤ 64; shapes drawn count against the existing 100 000 shape budget (≤ 12 shapes per node) |
| explicit positions | within ±32 767 units of 4 FU |
| layered sweeps and rounds | 8 and 8, fixed (no early exit differences) |

Over a limit: draw the **text fallback** and a notice; never reject the stream.

## H.12 Conformance (`diagram-vectors.json`: 34 layouts, 5 PAV)

Each vector is a graph (as payload hex plus the decoded graph), and the **integer results**: node centres and sizes, route points, label anchors, `W`, `H`, layer count and crossing count. The set covers: the six templates; layered **TB, LR, BT and RL**; tree (with a **forest** and a **cross link**); grid **row-major and column-major**; circle with and without `hub`; straight and curved routing; explicit with **mixed pinned and free** nodes and with orthogonal elbows; a single node, a chain, **two components**, a **self-loop**, **parallel edges**, a **cycle** (back-edge reversal), a **long edge with dummies**, a **crossing** case, a **decision** (diamond) with its side ports, a wide fan, and UTF-8 labels; and 5 PAV cases (including a negative floor). CI checks that **no `DIAGRAM` op means no extra byte**.

## H.13 Visual index

`diagram-index.png` (and `.svg`, 2400 × 5 740 px): the six templates drawn by the engine with their op size and fallback size, a **layered-layout walkthrough** (layers, dummy nodes, barycentre sweeps, final coordinates), the **tree, grid, circle and explicit** layouts on one graph, the **TB, LR, BT, RL** variants of a flowchart, the **32 node shapes** with their box sizes, the **edge styles** (ADR 0016 ids 0, 64, 65, 66, 86, 102, arrow ends, routes, self-loop and parallel edges) and the **accessibility** section of §I.

---

# Section I. ACCESSIBILITY (the `ALT` op `6F`, roles, reading order, generated descriptions, palettes)

**Matthew's brief:** alt text for any drawing, group or chart; reading order; a role on elements; chart and diagram descriptions **generated from the data** (0 B); high-contrast and colour-blind-safe palette switches. Cost **0 B unless alt text is given.** Prototype: `accesskit.py`, `build_diagrams.py` section 6 (`access-vectors.json`); visual index: the last section of `diagram-index.png`.

## I.1 What this is, in plain terms

Most of what a screen reader needs is **already in the data**: a chart has its `DATASET`, a diagram has its nodes and edges, an equation has its tree, a PRIM gauge has its kind and value. Section I makes the receiver **describe those things itself**, in the viewer's language and units, for **0 B**. The sender only pays when they want to say something the data cannot (a photo-like drawing, a decorative border, an unusual reading order). Palettes are **viewer settings** (switches), not card content, so a card never needs to be re-sent to be readable.

| rule | in I |
|---|---|
| 0 B when unused | no `ALT` op, no change to any stream; generated descriptions are computed by the viewer |
| defaults cost 0 B | the role comes from the element kind; the order is draw order; the text is generated |
| parameters, not pictures | alt text is words, not an image; descriptions are never sent for charts, diagrams or equations |
| no growth versus alpha | `ALT` is length-prefixed; alpha decoders skip it (§I.7); the three switches are header keys that alpha skips by length |
| fallback | no `ALT` and no generator: the element's text content, else nothing; the picture is unchanged |
| vectors | `access-vectors.json` (§I.9) |
| fictional or W1AW data | examples are generic (check-ins, a dipole, a relay) |

## I.2 The `ALT` op (`6F`)

```
6F ALT    u len
          b role        bits 0-6 role id (below); bit 7 = an order byte follows
          [b order]     explicit reading position 0-255 (§I.4)
          u n           text length
          text          UTF-8, the description (empty when role says "decorative")
```

**Target.** The element **immediately before the `ALT` in the stream**: the last drawing op (a chart, graph, math, `PRIM`, shape, text block, image or `USE`), or **the whole group** when the previous op closes a group. One `ALT` describes one element; a second `ALT` on the same element replaces the first. An `ALT` with no element before it is ignored.

**Roles (id 0–14):** 0 auto (take it from the element kind), 1 figure, 2 chart, 3 diagram, **4 decorative (skipped by assistive technology)**, 5 heading, 6 label, 7 equation, 8 map, 9 table, 10 control, 11 note, 12 legend, 13 image, 14 list. Auto: `TEXT` → label, `CHART`/`CHARTX` → chart, `DIAGRAM` → diagram, `MATH` → equation, `PRIM` → figure, `USE`/`SPRITE` → image, `TEXTURE` → decorative. Ids 15–127 are reserved (treated as 0).

**Costs.** `6F len role n text` = **4 B for a decorative mark** (`6F 02 04 00`), **16 B** for "Dipole, 10 m" with the automatic role, **17 B** with a role and an explicit order, 5 B for an order alone (`6F 03 80 01 00`). Text longer than 127 B costs one more length byte. **Nothing is sent when the role and order are the defaults and the data describes itself**: the usual card costs 0 B.

**Limits (ADR 0009):** text ≤ 1 024 B; ≤ 256 `ALT` ops per `D` chunk. Over a limit the `ALT` is ignored, with a notice.

## I.3 Roles on elements, and what a reader announces

The role is what a screen reader says first (`chart`, `diagram`, `equation`, `image`, `decorative` = nothing). A `TEXT` element given role 5 is a **heading** (the order of headings gives a document outline); role 10 marks an interactive element a reader may offer to activate. A group has the role of its `ALT`, or `figure` when it has alt text and no role.

## I.4 Reading order

Draw order is the default reading order. **Decorative elements are skipped.** Elements that carry an **explicit order** are read **first, in ascending order** (ties by draw order); the rest follow in draw order. The number is one byte, so a card has up to 256 ordered elements. Example from the vectors: five elements in draw order `0 1 2 3 4`, element 2 decorative, orders `1` on element 1 and `0` on element 3, read as **3, 1, 0, 4**.

## I.5 Generated descriptions (0 B)

When there is no `ALT` text, the viewer **generates** a description from the data already on the card, with the **viewer's units and number formats (§D)**, and exposes it to assistive technology (and, with switch 22, shows it as a caption). The phrases come from a **library row `a11y-phrases-v1`** (English; other languages are further rows; a missing phrase falls back to English). Nothing here is sent.

* **Charts (`CHART`, `CHARTX`).** From the `DATASET`: kind, title, axis labels and units, range, per series the count, first, last, minimum and maximum with positions, and the trend (rising, falling or roughly flat; "flat" is a change under 15 % of the span). Ties go to the first position. Example from the vectors: *Line chart titled "Net check-ins per week". X axis: week, from 1 to 8. Y axis: check-ins. Series "2026": 8 points, starts at 12, ends at 24, minimum 12 at 1, maximum 25 at 7; overall rising.*
* **Diagrams (`DIAGRAM`).** From nodes and edges: the template name, title and counts, then, by template: **flowcharts and block diagrams** start and end nodes, every branching node with its labelled exits, then (when there are at most 14 edges) the connections in order, and the number of loops; **org charts** the top level and each node's direct reports; **circle and net topologies** the hub and its members. Example: *Flowchart titled "Inbound message" with 9 nodes and 10 connections. Ends at 'Done'. 'Valid format?' branches: yes: to 'Log message'; no: to 'Request repeat'. … Contains 1 loop.*
* **Equations (`MATH`).** **Spoken math** from the tree: `P sub r equals P sub t G sub t G sub r open parenthesis lambda over 4 pi d close parenthesis squared` (Friis), `P sub r equals the fraction P sub t G squared lambda squared sigma over open parenthesis 4 pi close parenthesis cubed R to the 4 end fraction` (radar). Greek letters, operators and structures have names in the registry (`say`); quantities are spoken with their **converted** value and unit.
* **`PRIM` widgets.** By rule, the kind name and value: "S-meter, S7", "clock, 14:32 UTC", "compass rose, north up". **Stickers and emoji:** the CLDR short name or the sticker name ("thumbs up", "antenna").

An `ALT` always **wins** over a generated description for the same element.

## I.6 Palettes: three viewer switches

New **switches 20–22** (ADR 0013 uses 11–19; they are ordinary switch keys, which alpha skips by length). They are **viewer settings that the card cannot override**:

| switch | name | values | default |
|---|---|---|---|
| 20 | `high contrast` | 0 off, 1 on, **2 follow the operating system** (`prefers-contrast`, forced colours; 0 where there is no such setting) | 2 |
| 21 | `colour-blind safe` | 0 off, 1 on | 0 |
| 22 | `show descriptions` | 0 off, 1 show the `ALT` text or the generated description under each drawing | 0 |

**High contrast (20).** Ink on paper only (black on white, or white on black in a dark theme), **21:1** for text against 15.7:1 for the default theme ink. Fills are removed or replaced by the paper colour, textures become flat paper, alpha and shadows are dropped, strokes are drawn **1.9 × wider**, and **colour never carries meaning**: series and diagram edges are told apart by **dash pattern and marker shape** (solid, long dash, dot, dash-dot; circle, square, triangle, diamond, plus, cross), yes/no branches by their **labels**. In a `DIAGRAM`, node fills go to white and the "yes" and "no" edge colours to ink.

**Colour-blind safe (21).** Series, categories and the semantic colours of diagrams come from the **Okabe-Ito palette** (orange `#E69F00`, sky blue `#56B4E9`, green `#009E73`, yellow `#F0E442`, blue `#0072B2`, vermillion `#D55E00`, pink `#CC79A7`), chosen to stay apart under protan, deutan and tritan vision. **Every colour-coded distinction also gets a second cue**: a marker shape or dash on lines, a hatch (§C) on bars and areas, a label on diagram branches (the "no" edge also dashes). Measured: the default green/red pair differs by ΔRGB **36** under simulated deuteranopia (Machado 2009 matrix, severity 1.0), i.e. they look alike; the Okabe-Ito **blue/vermillion** pair differs by **206**. Text is always ink, never a palette colour.

**Honest limits.** Against a white page, Okabe-Ito yellow (1.3:1), orange (2.3:1) and sky blue (2.3:1) are below the 3:1 that WCAG 2.1 asks of graphical objects, as are two of the eight default series colours (2.3:1 and 2.95:1). That is why colour is never the only cue (the marker, dash or hatch carries the meaning) and why switch 20 removes colour altogether. The switch 21 palette keeps yellow for **fills only**, never for lines (an open question below).

Both switches apply to every element the receiver draws (charts, `PRIM`, textures, stickers, `DIAGRAM`, `MATH`) and to the **viewer**, not to the card, so no card is re-sent and `ALT` costs nothing here.

## I.7 Fallbacks

| situation | result |
|---|---|
| `ALT` unknown (alpha) | skipped by length; the element shows as before; no description |
| unknown role id | treated as 0 (auto) |
| no phrase table for the language | English phrases |
| switch 20 or 21 unknown (alpha) | ignored (header key skipped by length); the card keeps its colours |
| decorative element with an `ALT` that is not empty | the role wins; the text is ignored |

## I.8 Cost summary

| item | cost |
|---|---|
| generated chart, diagram, equation, widget, sticker description | **0 B** |
| reading order, default roles | **0 B** |
| switches 20, 21, 22 | **0 B** (viewer settings) |
| decorative mark | 4 B |
| alt text "Dipole, 10 m" | 16 B (17 B with role and order) |
| a card whose drawings are all described by their data | **0 B** extra |

## I.9 Conformance (`access-vectors.json`)

Vectors for: the `ALT` byte layout (4 cases), reading order (1 case with a decorative element and explicit orders), the generated **chart description** from a `DATASET`, **diagram descriptions** for the six templates, **spoken math** for six equations, the three switches and their defaults, and the palette numbers (deuteranopia ΔRGB 35.7 against 206.2; contrast ratios for ink and every palette colour). CI checks that **a stream with no `ALT` is byte-identical to alpha**.

## I.10 Visual index

Section 6 of `diagram-index.png`: the same flowchart in the **default**, **high-contrast** and **colour-blind-safe** palettes, and once **as seen with deuteranopia** (the default's yes/no look alike), the series-colour swatches with markers, the **generated descriptions** (chart, station diagram, ICS chart, two equations) and the `ALT` cost and reading-order examples.

---

# Consequences and decision records

## 3. Forward fallback (all features)

| feature | unknown at the receiver | result |
|---|---|---|
| `CHARTX` | op unknown, stream version ≥ 2 | skip by length, notice, `DATASET` filed (§A.11) |
| chart template, kind, unit, type | unknown id | see §A.11: kind from mask or data shape; frame + data table; default format |
| `PRIM` | unknown op, or unknown kind | skip by length, or labelled placeholder box (§B.2) |
| `TFX` | unknown op | skip; text draws plain |
| `TEXTURE` | unknown op | flat `COLOR` fallback, else magenta placeholder (reference) |
| texture preset | unknown id | mean of given colors, else theme `shade` |
| mask bit | unknown | ignored; trailing fields skipped by length |
| unit id, unit switch value, `UNITQ` | unknown | value as sent in the type's unit; switch value 0; header key skipped by length (§D.11) |
| emoji codepoint, emoji token, ZWJ sequence | not in the receiver's reference set or font | system font, else hex box; `[emoji #N]`; ZWJ decomposed, tone dropped (§E.5, §E.6, §E.11) |
| sticker id (library 12), tint or tone id | receiver without library 12, or without that sticker | the equivalent Unicode emoji by §E; else a labelled box with the decimal id; a tint id the receiver cannot tint draws in color (§F.7) |
| `MATH`, tag, library-16 symbol | op unknown, or an unassigned tag or SYM1 index | skip by length (v2 gate) and show the **linear text** (generated, or the op's fallback string); an unknown symbol draws as its code point or a box (§G.9) |
| `DIAGRAM`, template, shape, algorithm | op unknown, or an unknown template, shape or algorithm id | skip by length (a notice); unknown shape → process box; unknown algorithm → layered; unknown template → template 0 (§H.4, §H.10) |
| `ALT`, role, switches 20–22 | op unknown, or an unknown role | skipped by length; role 0; the element draws as before; a switch alpha does not know is ignored (§I.7) |

A v1 stream (version byte 1) with none of these ops (including `MATH`, `DIAGRAM` and `ALT`) is byte-identical to today. A stream using any of them sets the version byte to 2 (the shared gate with ADRs 0015 and 0016), so a v1 decoder follows the documented "newer version: skip later ops by length" path instead of stopping the chunk at an unknown opcode.

## 4. ADR 0009 additions (consolidated)

Same policy everywhere: **stop drawing, show a notice, never reject.** Charts §A.14; `PRIM`: 256 `PRIM` ops per `D` chunk, gauge zones ≤ 8, text box ≤ 4 096 glyphs, `tilemap` ≤ 400 tiles, barcode text ≤ 256 chars, station plots count as one shape per sub-glyph, all inside the existing 100 000 shape and 5 000 000 op budgets; `TFX` ≤ 2 extra passes per text run; textures §C.8. Units §D.12 (one conversion per value, ≤ 32 `UNITQ` entries per card, 128-bit intermediates). Math §G.11 (payload ≤ 4 096 B, depth ≤ 24, ≤ 2 000 nodes, ≤ 256 `MATH` ops and ≤ 20 000 strokes per `D` chunk), diagrams §H.11 (≤ 256 nodes, ≤ 1 024 edges, ≤ 64 `DIAGRAM` ops per chunk, fixed 8 + 8 layout rounds), accessibility §I.2 (alt text ≤ 1 024 B, ≤ 256 `ALT` ops per chunk). Emoji §E.9 (≤ 256 emoji pictures per `D` chunk, ≤ 8 parts per decomposed ZWJ sequence). Stickers §F.10 (≤ 27 shapes per sticker, ≤ 256 sticker draws per `D` chunk). The chart gap in ADR 0009 ("per-op work in charts and tables is bounded by the data in the stream") is closed by §A.14.

## 5. Conformance (summary)

Vectors: §A.13 (charts), §C.10 (textures), §D.13 (units: `vectors-units.json`, 192), §E.12 (emoji: `emoji-vectors.json`, 248), §F.12 (stickers: `stickers-vectors.json`, 466), §G.12 (math: `math-vectors.json`, 235, with integer box metrics and stroke hashes), §H.12 (diagrams: `diagram-vectors.json`, 34 layouts and 5 PAV), §I.9 (accessibility: `access-vectors.json`), plus for `PRIM`: `prim_absent` (no op, no growth), `prim_default_<kind>` for each of kinds 1–22 (bytes and a drawn-geometry checksum at a stated size), `prim_unknown_kind` (placeholder box), `prim_unknown_mask_bit`, `prim_gauge_presets` (S-meter S9 and +20 dB), `prim_clock_utc` (still at the given minute; never reads the receiver clock without the flag), `prim_textbox_wrap` (exact line breaks from Hershey advances), `prim_stnplot_fixture` (a fictional station), `prim_gridsq_fixture` (ADR 0014 fixture contacts), `prim_barcode128_kat` (known bars for three strings), `tfx_outline_shadow`, `tfx_unknown_skipped`, and `unit_default_0B` (a card or stream with no unit field is byte-identical to today). Rust and Python agree byte for byte on encode, and on geometry within the stated tolerance. A **CI budget gate** (`param_budget`) fails if any shipped card, sample or vector grows versus `8baf77d` and the PR #43 budgets.

## 6. Consequences

- Charts, meters, rose, badges, callouts and surfaces become small, named, theme-aware parameters. The worked examples (measured hand-drawn versus design cost) shrink 70–92 %.
- `DATASET` gets category labels, types and packed matrices without breaking alpha receivers.
- Logbook charts are exact aggregates the operator chooses to send, not queries: privacy and determinism follow from that.
- One generic `PRIM` op and one `TEXTURE` op, instead of dozens of opcodes, keep the grammar small. New widgets and textures are registry rows (ext 69), so the library grows without a decoder release for rows over the six families and existing kinds.
- Units: viewers see their own units and number formats from one set of bytes; the unit table is a library row, so new units arrive without a decoder change. Cost: a 128-bit rational conversion and a locale table in every decoder (about 300 lines), and one clarification of ADR 0013 §14.5 (viewer setting beats the card's hint).
- Emoji: standard Unicode with no new art to design or maintain, **0 B on air** for any picture and 1–2 B with the lexicon. Cost: a bundled reference-set variant on receivers that want one (55 KB for the monochrome subset up to 10.7 MB for the color font; all optional), the **license duties of the chosen set** (OFL 1.1 text and notice for Noto; attribution and ShareAlike for OpenMoji, Question 7), a pinned set release to maintain, a grapheme-cluster scan in the text path, and one new lexicon token class. The picture is the set's picture: identical across receivers only when they bundle the same release.
- Stickers: the artwork already drawn is **kept**, as 193 pictures with their own ids that cost a **2 B id** instead of about 65 B of drawing, recolor and theme by id, and fall back to the Unicode emoji. Cost: library 12 in the receiver (**3.9 KB** core, **12.6 KB** all, 0.6 KB for the id → Unicode map alone), a 20-line renderer for five shape kinds (ops every receiver already has), one tint rule, switch 19 and `lib_caps` bit 9. The art is **original and must be maintained** (a redesign is a new library version, not an edit) and needs the license review of Question 10.
- Cost: more decoder code (chart layout, 22 widgets, six texture families). The texture families are about 400 lines each of integer code, and the chart engine is the largest piece. Staging: ship the kinds, templates and presets marked **core** first.
- A 1 B per use claim holds for ids (a template, a preset, a slot reference). A standalone `PRIM` or `CHARTX` carries 4–8 B of op, length, kind and position; the large wins are over 90–1 000 B of hand-drawn geometry.

- Math: equations become **20–90 B trees** (half the size of LaTeX, 26–35 × smaller than a drawing) that scale, convert units, read aloud and degrade to a line of text. Cost: a layout engine of about 700 lines, a **3.9 KB glyph library** and a LaTeX importer in the editor; the layout constants become part of the format (changing one is a version bump), which is the price of every decoder drawing the same strokes.
- Diagrams: a flowchart is **130–330 B** and re-lays out when the text size or language changes, and it stays editable as a graph. Cost: about 400 lines of layout code with a fixed algorithm that must never be "improved" without a version bump; the vectors enforce it.
- Accessibility: charts, diagrams and equations become readable by screen readers for **0 B**, because the data is already on the card; alt text is optional and small. Cost: a phrase table per language (a library row) and three viewer switches.

## 7. Alternatives considered

- **Extend the classic `CHART` style byte** (bits 5–7). Rejected: ops are not length-prefixed in v1, so extra fields would desynchronize old decoders mid-stream.
- **One opcode per widget.** Rejected: uses up free opcodes (`76`, `77`, …) for little gain (the three ops added by §G–§I, `6D`–`6F`, are the only ones taken for them); `PRIM` + a kind registry is the ADR 0013 pattern (id + presence-masked params).
- **Ship textures as small bitmaps or `IMAGE` tiles.** Rejected: hundreds of bytes each, resolution-bound, and no seed/scale/angle.
- **Perlin or simplex noise.** Rejected for v1: simplex has patent history (now expired) and more tables; value noise is enough for every preset and trivially bit-exact. A "gradient noise" family could be added as family 7 later without touching presets.
- **Floating-point noise with a tolerance.** Rejected: the goal is that two decoders show the same picture; integer math makes the vectors exact.
- **Theme-only colors for every texture.** Rejected as the default: oak in teal is not oak (see question 3). Available per slot by giving colors.
- **A query on air for logbook charts.** Rejected: receivers have no access to your log, and queries would leak what you chose to hide (see question 2).
- **Draw our own emoji set and use it for Unicode emoji.** Tried in the first draft (197 vector pictures, 12.9 KB) and **dropped at Matthew's direction**: it would look unlike every emoji users already know, and covers only 197 of about 3,900. The artwork was **not discarded**: it lives on as the **stickers** of §F, with their own ids, and Unicode emoji stay with the reference set (the opt-in setting of §F.8 draws them with the art). The first prototype is archived in `work/archive/emoji-custom/`.
- **Send PNG/SVG emoji, or require a color font on every receiver.** Rejected: send-as-bitmap costs 150–2 000 B per emoji, and a small receiver cannot carry a 10.7 MB color font; it carries the 55 KB monochrome subset instead (§E.3).
- **Rely on the system emoji font only.** Rejected as the only path: a receiver with no font shows nothing and the same 👍 looks different on every device. It stays step 2 of the render order.
- **A new opcode for emoji.** Rejected: UTF-8 already carries them and the lexicon token needs no op. Codepoints stay the interchange form.
- **GIF or animated emoji.** Rejected here (§E.10): codec in every receiver, 3–40 KB each, no theming.
- **Draw ZWJ sequences as single pictures.** Rejected at Matthew's direction (§E.6): every ZWJ sequence decomposes.
- **Send LaTeX or MathML on air.** Rejected: LaTeX is 2 × the tree, needs a parser in every receiver and is a macro language (unbounded work, no exact layout); MathML is larger still. LaTeX stays in the **editor** (§G.8).
- **Send equations as pictures (PNG, SVG, strokes).** Rejected: 26–35 × larger (§G.10), fixed size, no unit conversion, no reading aloud.
- **A full TeX or KaTeX engine and its fonts in every receiver.** Rejected: megabytes of code and fonts for a small receiver, and outputs that differ between engines. We take TeX's **box model and spacing rules** (public, well specified) and use our own integer constants and the Hershey fonts.
- **Unicode text only (no layout).** Kept as the **fallback**, not the format: it cannot stack a fraction or put limits on a sum.
- **Send diagrams as Mermaid, Graphviz DOT or PlantUML text.** Rejected: each tool's layout is not a specification (and is floating point), so two receivers would draw different pictures; we specify one small algorithm instead.
- **Always send node positions.** Rejected: 2–4 B per node, no re-layout. Explicit positions stay optional.
- **Machine-generated alt text from an image model.** Rejected: not deterministic, not private, and unnecessary when the chart, graph or tree is already on the card (§I.5).
- **Excel chart types beyond §A.3** (stock/candlestick, treemap, sunburst, funnel, map chart). Left out of v1: little radio value; kinds 17–31 are reserved.

## 8. Decision record

Items 1–10 retain the open details below. Matthew accepted the recommended defaults for items 11–14 on 2026-12-04, with delivery in nine themed draft PRs.

1. **Shipping gate for the new ops.** All four ADRs (0015 `05`, 0016 `06/07/1D`, this ADR `26/1E/6B/6C/6D/6E/6F`) introduce post-v1 ops. **Recommended:** one shared **core version 2** (new ops used only when needed; a stream that uses none stays v1 and byte-identical), no new capability bit. Alternative: wrap everything in `XOPM` (must-understand, skippable today) so version 1 stays v1 for every stream, at +2–3 B per op.
2. **Logbook charts on air.** **Recommended:** send the **computed answer** (template id + a 19–100 B dataset) and keep the query local; an optional display-only provenance line is off by default. Alternative: always send the query so the receiver can re-run it on a log it does not have (not useful, and a privacy risk).
3. **Texture default colors.** **Recommended:** realistic **natural colors** for materials (oak is brown), **theme ink on paper** for map, hatch and technical patterns, and automatic grayscale in the mono, print and e-ink themes. Alternative: every texture follows the theme palette (consistent look, but "wood" can look un-woody).
4. **How exact must textures be, and how many are required?** **Recommended:** `F` is **bit-exact in all decoders** (integer math, §C.3); the **63 core** presets are required and vector-tested, the **37 extended** presets are in the reference library and fall back to a flat color on decoders that skip them; budgets as in §C.8 with a "flat average" quality setting for slow devices. Alternative: make every one of the 100 presets required for conformance (bigger decoder test burden, no fallback difference between devices).
5. **Who wins: the viewer or the card?** (§D.5) **Decided by Matthew:** a **lock** always wins, then the **viewer's explicit setting**, then the sender's hint (a card's switch 11 only applies when the viewer chose "automatic"). This tightens ADR 0013 §14.5; kept here for the record. Remaining detail to confirm: the zone tag counts as the sender's lock for a time (§D.7).
6. **Local time and wavelength (decided by Matthew, kept for the record).** Untagged UTC times **localize** to the viewer's zone; tagged or locked times show as sent; wavelength never converts; frequency never becomes wavelength; every conversion shows an indicator and a "show original" (§D.6, §D.7, §D.15). One detail to confirm: **the library types that pin UTC** (QSO and log times, net check-ins, space-weather and propagation times, the Part 97 ID template, the `prop-heatmap`/`muf-curve`/`log-by-hour`/`solar-flux`/`snr-time` templates) count as "the sender specified a time zone", so they never localize. Alternative: only an explicit per-card tag counts, so those too would localize unless tagged (more flexible, riskier for logs).

7. **Reference set and its license (§E.3).** **Recommended:** Noto Emoji (OFL 1.1; color `NotoColorEmoji.ttf` and the monochrome outline font), pinned by release and sha256 in `lexicon-v2.json`; the OFL allows bundling and subsetting with its text and notice, forbids selling the font alone, and has no Reserved Font Name. Alternative: OpenMoji (CC BY-SA 4.0, attribution and ShareAlike; **needs a legal read** on whether bundling its artwork with receiver firmware triggers ShareAlike for the firmware, and on converted outlines being adaptations). The README of the Noto repo links a `fonts/LICENSE` that is a 404 on `main`, and describes the repo's `LICENSE` as Apache-2.0 while the file at that path is the OFL text: **confirm the license of the exact release you pin**. Also confirm the **193-entry list** and the **frequency order** of the first 15 (👍 😂 ❤ 🙏 😊 👋 🔥 ✅ 😀 🎉 📻 ⚡ 😉 🤝 ☕).
8. **The lexicon grammar change (§E.4).** Emoji take the unused class `v & 3 == 0`, payload version 2 (a lexicon-v1 reader skips such a text with a notice). **Recommended**, because it is 1 B for the commonest, against 2–3 B with an extension sub, and the compatibility outcome is the same. Alternative: sub 7 under class 3.
9. **Bare text-default characters (§E.5).** **Recommended:** a bare ☃ ❤ ☀ in a chat is drawn as the emoji (U+FE0E forces the font); this departs from UTS #51 defaults but avoids boxes on small receivers. Alternative: follow UTS #51 (text style unless U+FE0F is present).
10. **Stickers: ids, tiers and license (§F.3, §F.9).** **Recommended:** library **11**, symbol ids **1024–1216** (core 64, extended 129; tone ids 1280–1369; tint +512), `lib_caps` bit 9, switch 19 `emoji art` (off); the art is **original and released under the project license (Apache-2.0)**. Please confirm: (a) the **id range** with the registry (spec §24); (b) the **core 64** list, since tiers are permanent; (c) **Apache-2.0 or CC0** for the art (CC0 makes it freer to ship in other projects); (d) a **review that no picture is too close to a vendor's emoji** before the library is frozen (the drawings were made from basic shapes and nothing was traced, but this ADR is not a clearance); (e) whether a viewer-only setting for switch 19 is right (a card cannot turn it on).

11. **Math: format and look (§G).** Decided by Matthew: **full math**, not a subset. **Accepted:** `MATH` op `6D`, library 16 (111 glyphs, 3 922 B), `lib_caps` bit 10, the token map of §G.2.1 **frozen** once accepted (tags `1D`–`20` and SYM1 `E9`–`FF` stay reserved), per-card equation numbering, LaTeX import and export for the subset of §G.8 including the `\qty` and `\qty*` extension. Accepted details: (a) **Hershey strokes** for math (exact on every receiver, plain-looking) rather than an outline math font (prettier, but the metrics would differ between fonts and the layout vectors could not be exact); (b) the **layout constants** of §G.4 (a prototype choice following TeX; tuning is free until acceptance, a version bump afterwards); (c) **blackboard bold as a double strike** of Times roman (a convention, not a font); (d) that **`\label` is not imported** (`\tag` and `\eqref{n}` are); (e) the library's glyph sources: public-domain Hershey data plus strokes **we** built (θ, ∂, ∇, relations, arrows) under Apache-2.0.
12. **Diagrams (§H).** **Accepted:** `DIAGRAM` op `6E`, `lib_caps` bit 11, the layered algorithm of §H.6 (8 sweeps, 8 fit rounds, dummy gap 16) frozen at acceptance, node limits 256 / 1 024. Accepted details: (a) **no swimlanes, group boxes or edge ports in v1** (mask bit 7 and edge flag bit 5 are reserved for them); (b) the six templates and their defaults (§H.3), in particular **LR for station diagrams and signal chains**; (c) symbol shapes 14–30 as **simple built-in outlines**, with stickers only through shape 31; (d) that **cross links in trees** are drawn straight, not routed around the boxes; (e) edge labels sit at the middle of the longest segment (no collision avoidance in v1).
13. **Accessibility (§I).** **Accepted:** `ALT` op `6F` (roles 0–14), switches 20 (default **2, follow the operating system**), 21 and 22, English phrase table as library row `a11y-phrases-v1`. Accepted details: (a) the **default of switch 20** (follow the OS) rather than off; (b) **yellow** (`#F0E442`, 1.3:1 on white) allowed **only for fills** in the colour-blind-safe palette, as in §I.6; (c) that **alt text is the sender's words and is never machine-translated** by the viewer (generated descriptions are translated through the phrase table); (d) the **role list** (a closed list of 15) against ARIA's much longer one.
14. **Delivery.** One ADR, in nine draft PRs after ADR 0016: registries and vectors, CHARTX, PRIM and TFX, TEXTURE, units, emoji and stickers, MATH, DIAGRAM, then ALT.

---

## 9. Release notes line

Parametric primitives: an extended chart op with templates (line, column, bar, area, scatter, bubble, pie, donut, histogram, box, radar, polar, waterfall, heatmap, sparkline, combo, spectrogram, Smith) with log axes, major and minor ticks, titles, legends and number, time, frequency and dB formats; radio templates (SWR sweep, antenna pattern, propagation heatmap and more) and logbook charts that send only the computed data; a generic widget op for compass rose, gauges and meters, clocks, graph paper, weather symbols, station plots, callouts, badges and Code 128; text outline, shadow and halo; and a library of 100 vector textures (63 core, 37 extended) built from six deterministic generator families, usable as fills or strokes, with optional flowing motion. A scientific unit registry converts values exactly into each viewer's units (metric, US, aviation, maritime), number format, date order and 12/24 h, with prefix scaling and a per-field lock; untagged UTC times show in the viewer's time zone (tagged times as sent), wavelength never converts and frequency never becomes wavelength, and every conversion is flagged on the card with a one-tap "show original". Emoji stay plain Unicode: receivers draw them with an existing open-licensed set (Noto Emoji, OFL 1.1, color or monochrome; OpenMoji is the alternative) in place of art of our own, fall back to the system font and then to a hex box, split every ZWJ sequence into its parts, draw skin tones where the set has them, and a 55 KB monochrome subset covers a small receiver; the editor picker uses CLDR names, a 193-row lexicon table costs 1–2 B per common emoji and there is no GIF or bitmap on the wire. Separately, SCRIBE keeps its own built-in vector picture library, 193 stickers with their own ids (2 B each), recolorable and themeable, falling back to the equivalent emoji, with an optional setting to draw Unicode emoji with them. Defaults cost 0 B, unknown items fall back to a plain equivalent, and existing cards do not grow. Math: a `MATH` op with a compact token tree for full equations (fractions, roots, scripts, sums, integrals, matrices, cases, accents, stretchy delimiters, aligned and numbered equations, Greek letters and operators), laid out by an exact integer box model in Hershey strokes, with quantities that convert like any unit, LaTeX import and export in the editor, and a plain-text fallback. Diagrams: a `DIAGRAM` op for flowcharts, org charts, net topologies, block diagrams, signal chains and state machines, with the receiver laying out the nodes and edges (layered, tree, grid, circle or explicit positions) the same way everywhere. Accessibility: an optional `ALT` op for alt text, roles and reading order, descriptions generated from the data for free, and high-contrast and colour-blind-safe settings. Nothing changes for streams that use none of it.

**TODO (Codex, on implementation, after acceptance and after ADRs 0014–0016):**

- ops `26`, `1E`, `6B`, `6C` in `format.py`, the appendix generator, the Rust decoder and the viewer; the shared core-version-2 gate;
- `spec/library/chart-templates-v1.json`, `prim-kinds-v1.json`, `textures-v1.json`, `sin1024.json`, glyph tables, ramp stops, `dxcc-v1`, `hazard-colors-v1`; library 9 v2 and library 10 v2 rows;
- ADR 0013 addendum: theme `series` roles and `lib_caps` bits 6 and 7;
- the vectors in §A.13, §B (`prim_*`), §C.10 and the `param_budget` CI gate; measure the §A.10, §B.6 and §C.11 numbers and replace every "design" and "est." with a measurement;
- `spec/library/units-v1.json`, `vectors-units.json`, `type-units-v1.json`, `pow10-v1`, `locale-v1`, `unit-names-v1`; ADR 0013 addendum: header key 8 `UNITQ` (also carries zone tags), switch 11 values 3–4, switches 13–17, the §14.5 precedence clarification;
- `spec/library/emoji-table.json` (the 193-row table with CLDR names), `emoji-vectors.json` (248), `lexicon-v2.json` (table `emoji`, ext 66 payload version 2, class `v & 3 == 0`, and the pinned `reference_set`: release, file, sha256), `lib_caps` bit 8, switch 18 `emoji style` (0 default, 1 color, 2 monochrome); replace the placeholder frequency order with measured counts; the grapheme-cluster resolver of §E.5–E.6 (ZWJ split, tone drop, flag letters, keycap); the tier-1 monochrome subset build (fontTools, OFL text and notice shipped) and a CI check that every table row exists in the pinned color and monochrome fonts; **legal read on the chosen set's license (Question 7)**;
- `spec/library/stickers-v1.json` (library 12, 193 rows), `sticker-unicode-v1` (572 B), `stickers-vectors.json` (466), `lib_caps` bit 9, switch 19 `emoji art`; the sticker renderer and tint (§F.5), the id decoder (§F.3), the fallback chain (§F.7) and the §F.8 matcher; the license review of Question 10 and the registry request for library 12 and ids 1024–2047;
- ops `6D` (MATH), `6E` (DIAGRAM) and `6F` (ALT) in `format.py`, the appendix generator, the Rust decoder and the viewer; `lib_caps` bits 10 and 11;
- `spec/library/math-glyphs-v1.json` (library 16, 111 glyphs), the math layout engine (§G.4–§G.6; the 235 vectors in `math-vectors.json`), the LaTeX importer and exporter in the editor (§G.8), linear-text and spoken-math generators; `graph-templates-v1.json`, `trig64-v1`, the layered, tree, grid, circle and explicit layouts (§H.5–§H.9; `diagram-vectors.json`, 34 + 5 vectors); `a11y-phrases-v1.json`, the description generators (§I.5), switches 20–22 and the two palettes (§I.6), `access-vectors.json`;
- the visual index (Appendix J, rendered by the prototype) in the spec and the editor picker;
- `docs/adr/0017-parametric-primitives.md` once accepted (the ADR 0009 table update included).

---

# Appendix J. Visual index and reference prototype (rendered)

Built after Matthew approved rendering. Folder: `spec/parametric/reference/` (pattern of `line-index/`; `README.md` explains every file; rebuild with `build_index.py`, about 25 s).

| file | contents |
|---|---|
| `texture-index.png`, `texture-index.svg` | all 100 presets, labeled with id, name, tier, family and scale; each shows the default colors, a recolor and a rotated/scaled variant, plus the flat-average chip (§C.7) |
| `chart-index.png`, `chart-index.svg` | 52 tiles: all 16 kinds (and group variants), linear/semi-log/log-log/log2 axes, label formats, 16 radio templates, 11 logbook templates (§A.3, §A.4, §A.8, §A.9) |
| `prim-index.png`, `prim-index.svg` | 23 tiles: every drawn `PRIM` family in §B.4 that has a visual form, gauge presets 1, 2, 3, 8, 9, clocks, weather, station plot, callout, badge, Code 128, plus the six `TFX` effects (§B.5) |
| `units-index.png`, `units-index.svg` | §D: one card for six viewers with converted marks and badges, time-zone rows, a "show original" panel, seven number formats, locked rows, the registry (ids 1–89) |
| `emoji-table-index.png`, `emoji-table-index.svg` | §E: the **193-row shortcut table** drawn with Noto Emoji monochrome outlines (the reference font; no custom art), with codepoint, token bytes, index and CLDR name; render order; nine sequence cases as a small receiver resolves them; byte costs and the measured font subset |
| `symbol-index.png`, `symbol-index.svg` | §F: all **193 stickers** (core 64, extended 129) drawn from their **packed bytes**, the id plan, skin-tone ids, recolor and tint, four use scenes (card, map overlay, `PRIM` badge, line-style repeat), the fallback on four receiver levels, the switch 19 setting off and on, 16–48 px legibility, byte costs |
| `math-index.png`, `math-index.svg` | §G: 2400 × 7 584 px: the box-model anatomy, the atom-class spacing table, the token map, the library-16 glyph sheet (111 glyphs), **29 worked equations** (Maxwell, Fourier, Smith chart Γ, Friis, S-parameter matrices, determinant, cases, big operators, accents) with LaTeX, payload hex and byte costs against text, LaTeX and strokes, the units panel, the LaTeX subset, the fallback lines |
| `diagram-index.png`, `diagram-index.svg` | §H and §I: 2400 × 5 740 px: the six templates drawn by the engine with op and fallback sizes, a layered-layout walkthrough, tree, grid, circle and explicit layouts, TB / LR / BT / RL, the 32 node shapes, the edge styles, and the accessibility section (three palettes, deuteranopia simulation, generated descriptions, `ALT` costs) |
| `swatches/*.svg` (368), `index.json` (685 entries) | picker tiles (175 texture/chart/PRIM swatches, 193 sticker swatches; the 193 emoji rows have none) and the picker index (id, name, category, tier, family, scale, cost note; 29 math and 6 diagram rows carry the example, LaTeX or node count and byte cost; emoji rows carry codepoints and CLDR name, sticker rows carry id, tier and the matching Unicode) |
| `textures-v1.json`, `units-v1.json`, `vectors-units.json`, `emoji-table-v1.json`, `emoji-table-vectors.json`, `emoji-table-seed.json`, `stickers-v1.json`, `stickers-vectors.json` | provisional registry rows for the 100 presets; the unit registry with exact rationals; 192 unit conformance vectors; the emoji shortcut table (193 rows, 248 vectors); the sticker registry (193 rows with packed hex, palette, skin pairs) and its 466 vectors |
| `math-glyphs-v1.json`, `math-vectors.json`, `math-costs.json`, `diagram-vectors.json`, `graph-costs.json`, `access-vectors.json` | the library-16 registry (111 rows with packed bytes), the 235 math vectors, the byte-cost table, the 34 + 5 diagram vectors, the diagram cost table, the accessibility vectors |
| `mathkit.py`, `mathcorpus.py`, `build_math.py`, `graphkit.py`, `diagramcorpus.py`, `accesskit.py`, `build_diagrams.py` | the reference prototype for §G (tree, encoder, decoder, LaTeX importer and exporter, integer box layout, SVG, linear and spoken text, units), §H (DIAGRAM codec, five layouts, routing, shapes, fallback) and §I (ALT, reading order, generated descriptions, palettes, colour checks) |
| `texgen.py` (six families, integer math), `presets.py`, `charts.py`, `build_*.py`, `units.py`, `build_emoji.py` (table, resolver, font subset, vectors, sheet), `stickerkit.py`, `sticker_*.py`, `build_stickers.py` (drawing DSL, 193 pictures, pack/unpack, ids, tint, fallback, matcher, sheet) | the reference prototype (the first emoji-art prototype is archived in `work/archive/emoji-custom/`; its art is now the stickers) |

**What rendering changed in this ADR** (all edited in place above):

1. **§C.3 hash.** `H` is as specified, but a naive C/Python implementation gets it wrong because `&` binds looser than `+`. Added the explicit "mask after every add and multiply" note; `tex_hash_kat` covers it. The prototype is checked against a pure-Python reference.
2. **§C.3 shaping (new).** Marble, rock, contours and lava cannot be tuned with `amount` alone, so a normative contrast curve (`gain`, `bias`) and `power` step was added.
3. **§C.3, §C.4, §C.7, §C.8 layers (new).** One family per preset was not enough (rock needs ridged noise plus cracks, sand needs noise plus grain, ice needs a crack overlay). A preset is now **one to three layers** with integer source-over compositing and a `FLAT` constant layer; the evaluation budget counts per layer.
4. **§C.3 ramps.** R5 stated precisely; **R6** (lit coverage) and **R7** (tinted tile with a grout color) added; they were needed for stamps and every tile preset.
5. **§C.6 flat average.** The "mix weights in sixteenths" rule was replaced by a **stored average RGBA**: the weighted mean of the palette is a poor predictor of the real mean for stone joints, holes and grain.
6. **§C.4 parameters.** The extra per-layer parameters the catalog needed (N `aspect`, `warp`, `gain`, `bias`, `power`, `post`, `iso`; C `mul`, `edge`, `jointcov`; S `rot`, `pair`, `altdash`, `zigzag`; L `inv`, `htdot`; X `jx`, `sd`, `needle`, blade angle ±32/1024) are listed; blade stamps were drawn horizontal until the orientation was fixed to ±32/1024 turn around vertical.
7. **Preset recipes** retuned from the first contact sheet: marble, contours, rock, ice, sand, caustics, lava, end-grain (centered rings), wood, mesh, marsh and forest symbols; the catalog table in §C.7 still describes the intent, and `textures-v1.json` holds the fitted numbers.
8. **§D (new section)** and the §A.4, §A.5, §A.6, §A.7, §C.9, §2, §3, §5, §6, §8, §9 edits it needs (unit field `uq` with a lock flag, series unit, DATASET key 55, `fmt` bits 11–13, ADR 0013 switches 11–17 and header key 8, zone tags, the §D.6 wavelength rules, the §D.15 viewer indicator, questions 5 and 6). The §A.5 sentence "decimal separator is `.`" now defers to §D.7.
9. **Matthew's decisions on §D** (after the first draft): untagged UTC times **localize** to the viewer's zone and tagged or locked times show as sent (zone tags, §D.7, switch 17); **wavelength is kind-locked and frequency never converts to wavelength** (the contextual `λ` unit and its `c / f` conversion were removed, id 46 is now `m(λ)`, §D.6); a **converted indicator and "show original"** are mandatory and lossless (§D.15). The reference converter gained `render_info` (display, converted flag, original), zone tags and `render_time`; the vectors went from 148 to 192; `units-index.png` gained the orange converted marks, the time-zone rows, the badge row and the show-original panel. Regression: all 74 earlier `render` and `render_lock` strings are unchanged.
10. **§E (new section, emoji)**. The first draft drew **197 custom vector emoji** from a 128-unit model (59 faces from five eye shapes and twelve mouth shapes, hands by a silhouette rule, a measured 12 936 B pack). At Matthew's direction Unicode emoji moved to **standard codepoints and an open-licensed set**, and the **artwork was kept as stickers (§F, item 11)**. The rework found: **every one of the 193 kept emoji exists in both Noto fonts**; the monochrome font subset for them is **195 glyphs, 98 204 B as TTF and 55 080 B as WOFF2**; the monochrome font has **no tones and no flags** (so §E.6 drops the modifier and draws flags as letters); the Noto repository's license pointers are inconsistent (README links `fonts/LICENSE`, a 404, and calls the root `LICENSE` Apache-2.0, but that file is the OFL), which is Question 7; and `§E.4` came from reading §30: the unused class `v & 3 == 0` gives the 1 B token.
11. **§F (new section, stickers)**, from the kept artwork. Re-ordering it into **core first** (the 64 most used) showed the core is only **3 884 B** of the 12 613 B; checking the spec found that **ids ≥ 128 are 2 B varints** (so a sticker is a 2 B id, not 1 B) and that library 10's `MLEGEND` and `WPT` take library-10 indices only (so stickers go on maps as `USE`); the tint rule needed an **ink from the current stroke** because the roles have no theme names; the id → Unicode map is **572 B** and is worth a separate library row; and ADR 0016's repeat unit and the library 2 box policy gave the two existing homes (line styles, labelled box) the fallback uses.
12. **§G (new section, math)**, from rendering the 29 examples. Reading the sheet found: parentheses touched the fraction bar (a **1.5 FU pad** between a delimiter and its body was added to §G.6.7); the **axis was not scaled** in script styles, so nested fractions overlapped (`A = sc(9 FU, st)` everywhere, §G.6); the `=` after `&` in aligned equations had no space (a left cell now **starts with an empty ord atom**, §G.6.9); strokes were too light at the first stroke width; **six ASCII operators** (`+ − * = < >`) needed the math font's glyphs, so the library has 111 glyphs but only **105 tokens**; the spoken form of an n-th root said "3th"; **`\qty` needed a lock form** (`\qty*`) to mirror the §D lock bit; the Re and Im symbols clashed with the function names (renamed). The numbers in §G.10 are measured from the final build (112 B for the four radio formulas, 86 B for Maxwell).
13. **§H (new section, diagrams)**, from rendering the six templates. A decision's "yes" exit left from inside the diamond (a **side-vertex rule** now sends the leftmost and rightmost exits from the left and right vertices, §H.6 step 8); dummy nodes were too close together at gap 10 (**16**); a connector was drawn as a wide ellipse (it is a circle sized by its label, §H.4); the fit box needs only **two** values (the anchor is the corner). The honest cost finding: label text dominates, so the saving is **2–5 ×**, not the 20–100 × of charts.
14. **§I (new section, accessibility)**. Simulating deuteranopia showed the default green and red "yes" and "no" colours differ by only **ΔRGB 36**, against **206** for Okabe-Ito blue and vermillion, which is why every colour-coded mark also gets a second cue; checking contrast showed yellow, orange and sky blue are below 3:1 on white as lines, so yellow is **fills only** and switch 20 removes colour altogether (question 13). A bug in the first chart-description generator reported the minimum position for the maximum; fixed and covered by a vector.
