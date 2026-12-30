# Proposed ADR — Label boxes: one skippable extension for rounded, pill, tag, badge and callout labels

**Status:** proposed for Matthew's decision. **Nothing here is on the wire.** No opcode, extension id, capability bit, library entry, vector or budget is allocated by this document. The ids and bit named below are provisional. Docs-only change: no format code, encoder, decoder, `vectors.json` or budget file is touched.

**Origin.** Matthew, on the W4DPZ POTA QSO card: "rounded text boxes may be a good feature," then "think about all variations that may be warranted, not just one specific fix."

**Relationship to the marker proposal.** [`proposed-map-marker-objects.md`](proposed-map-marker-objects.md) is about *symbols and object records* (frames, roles, state, aggregates). This proposal is about *text containers*. They meet at one point: the marker proposal requires the state to be repeated as text in the label, and a label box is how that text can be drawn as a badge. This ADR does **not** fold into or supersede the marker ADR. It leaves the marker ADR's own frame list (circle, square, house, shield, hexagon, capsule, diamond, triangle, pin) alone: those are glyph frames drawn around a library symbol, not boxes sized to a string. The two use matching names where they overlap (its "capsule" is this ADR's "pill"). Neither depends on the other.

![Contact sheet of the nine mock-render panels](img/label-box-contact-sheet.png)

*Mock renders from a throwaway Python prototype (not normative, not in the repo). Hershey metrics from the repo, PIL for the shapes, stand-in icons.*

---

## 1. Summary

- Today a coloured callsign pill is faked with a rounded rectangle plus a text op. The sender has to guess the text width, the box does not follow the text when a receiver draws it with another font, and every pill costs about 23 bytes.
- V1 map labels (MTEXT, GEOMARK, MWPT) are Hershey text with a halo. They cannot be a pill, a tag or a callout at all.
- **Proposal:** one registered, ignorable extension op `LBOX` (extension id **70**, provisional). It is a *modal label style*, like `FILL` or `TSIZE`. While it is active, every text-bearing op that follows is drawn inside an auto-sized box. Colours, outline width, dash and opacity come from the graphics state that already exists. A one-shot form wraps the next *n* text ops in a single box, with an optional pointer.
- A receiver that does not know the extension skips it by length and draws the same text at the same place, just without the box. Nothing is rejected and no notice is needed.
- Measured on the repo's real encoder: a callsign pill drops from **23.1 B to 9.0 B** once the style is set. On a map it drops to **5 B** over the waypoint record that already exists. The QSO card goes from **3,426 B to 2,780 B** (65× to 81× smaller than the screenshot).

## 2. Evidence: what is wrong today

| Problem | Where it shows | Source |
|---|---|---|
| Width is guessed by the sender | `pill()` in the QSO generator computes `advance(font, text) + 2 × pad` and draws an `RRECT` of that width. | `gen_qso.py` |
| Width is not even defined by the format for most text | "Hershey glyphs where they exist; other characters are drawn with any receiver font at the same cap height (shape not normative)." A pill sized with Hershey metrics is too narrow as soon as a receiver substitutes a wider font. See panel 9 of the contact sheet. | SPEC §9, Unicode text row |
| The sender must run the map projection | Pills are placed in canvas pixels, so the generator repeats the receiver's Mercator math. The records already carry the position and the call. | ADR 0006 puts the basemap and projection on the receiver |
| Text colour has to be chosen by hand | White text on the 15 m yellow-green pill is unreadable in the current card. | `qso.png` |
| Cost | 23.1 B per pill in a same-colour run (48 B for one in isolation, mostly state ops). | §10 |
| No pill, tag or callout on a map label | `MTEXT`, `GEOMARK` and `MWPT` draw text with a halo only. | SPEC §15.3 |
| No drift-free callout | A leader line plus box plus text is three hand-aligned ops, 50 B steady. | §10 |

## 3. The variation space and what earns a place in V1

V1 is frozen forever, so each row below is one of: **V1** (specified, vectors, editor tool), **Reserved** (a code point is held and a safe fallback is defined, so it can be added later without breaking anything), or **No** (rejected, with the reason).

### 3.1 Shapes

| Variation | Verdict | Notes |
|---|---|---|
| No box, halo only | **V1** (shape 0) | Gives canvas text the casing that map labels already have. Halo colour = current FILL. |
| Rectangle | **V1** (1) | |
| Rounded rectangle | **V1** (2) | Radius defaults to 25 % of box height. Optional explicit radius. |
| Pill / stadium | **V1** (3) | Radius = half the height. |
| Ellipse | **V1** (4) | |
| Circle badge | **V1** (5) | For one or two characters ("5", "2m"). Diameter from the larger axis. |
| Tag / flag with a point | **V1** (6) | The point faces the anchor, the target, or right by default. One shape, not two. |
| Hexagon, chevron, banner/ribbon (swallowtail) | **Reserved** (7 to 15) | A receiver that does not know a shape draws a plain rectangle. Each can be added later with a registry row and a vector. |
| Speech bubble | **V1 by composition** | Rounded rectangle plus tail pointer. |
| Cloud, starburst, per-corner radii, drop shadow | **No** | Decoration, not information. A shadow is a second draw of the same box and can be done with existing ops if a sender insists. |

### 3.2 Size and text

| Variation | Verdict | Notes |
|---|---|---|
| Auto-size to the text with padding | **V1** | Padding is a fraction of the text size, default 0.4 across, 0.3 down (the same 0.4 × size the TABLE op already uses). One optional byte overrides it. |
| Minimum width | **V1** | Equal-width pills for tidy columns. Optional. |
| Maximum width and truncation | **No** | A receiver must never shorten a callsign or a frequency. If it does not fit, the sender has to say so. |
| Automatic wrapping | **No** | Wrap points depend on the receiver's font, so the box would differ on every receiver. The sender breaks lines. |
| Multi-line box | **V1** | The one-shot form wraps the next *n* text ops (n up to 16) in one box. The lines are the sender's own `TEXT` ops, so a fallback receiver shows every line. |
| Left, centre, right, top, middle | **V1 by reuse** | The text's own `TALIGN` places both the text and the box. A longer minimum width grows away from the alignment point. |
| Rotation, scale | **V1 by reuse** | The box is drawn under the same transform as its text. |
| Right-to-left shaping, rich text runs | **No** | Outside the V1 text model. |

### 3.3 Colour

| Variation | Verdict | Notes |
|---|---|---|
| Fill, outline colour, outline width, dash, opacity | **V1 by reuse** | `FILL`, `STROKE`, `WIDTH`, `DASH`, `ALPHA`. No colour field exists in the op, so palettes, themes and starter-pack colour overrides recolour boxes for free. |
| Gradient or pattern fill | **V1 by reuse** | Any paint `FILL` accepts. |
| Band or status colour | **V1 by reuse** | One `FILL` between labels. A sender that sorts labels by colour pays 2 B per change. |
| Text colour | **V1** | Three ways: the state's `TCOLOR` (also the fallback colour), *auto ink* (black or white by the fill's luminance, one bit), or an explicit paint. |
| New semantic colour roles (success, warning) | **No** | Palette slots already do this, and themes already remap them. |

### 3.4 Callouts and icons

| Variation | Verdict | Notes |
|---|---|---|
| Tail (wedge) pointing at a target | **V1** | |
| Straight leader line | **V1** | Uses the state's stroke, width, dash and `MARKERS` end marker. |
| Elbow leader (one right angle) | **V1** | |
| Offset from the anchor | **V1** | For map labels, so the box can sit away from a dense area. |
| Curved or multi-segment leaders, several pointers | **No** | A path op already does this. |
| Icon or symbol before or after the text | **V1** | A `USE` symbol id from any library or `SYMDEF`, drawn at 1.2 × text size in the ink colour. One icon. |
| Icon-only badge | **No** | An empty label draws nothing. Use `USE`. |
| Count or "+N" aggregation | **No** | That is the marker ADR's `+N` rule, in the label text. |

### 3.5 Anchoring

| Variation | Verdict | Notes |
|---|---|---|
| Canvas point | **V1** | `TEXT` and `FIELD`. |
| Map latitude and longitude | **V1** | `MTEXT`, the label of `GEOMARK`, and the labels `MWPT` draws. |
| Waypoint record reference | **V1** | `MWPT` already selects a `WPT` by id, so the position and the name stay in one record. |
| Maidenhead grid | **Deferred** | The sender converts a grid square to its centre today (FN31pr to a latitude and longitude, about 8 B). A label that takes a packed `GRID` value (about 5 B) needs a new draw op, so it gets its own ADR. LBOX needs no change for it. |
| QSO record reference | **Deferred** | Same reason: it needs an ADIF-to-label mapping (call, band, mode) that belongs in a QSO-card ADR. |
| Nine-point anchor (centre and eight compass sides) | **V1** | For map labels. 0 means "receiver chooses" as today. |
| Screen-space size | **V1** | Sizes are canvas units and scale with the card, like all text. |
| Geo-scaled size (box grows with map zoom) | **No** | A card has a fixed view. Interactive zoom is a viewer feature, not card content. |
| Other carriers (`MLINE` and `MRAY` labels, `MCOORD`, `TABLE` cells, `TEXTPATH`) | **Reserved** | The set of "label-bearing ops" is open: an op joins it by a registry row and a vector, with no change to LBOX. |

### 3.6 Collision, stacking and priority

| Variation | Verdict | Notes |
|---|---|---|
| Boxes take part in the existing collision rule | **V1, normative** | The label's extent for placement is the box. Draw order is priority, as in §15.3. A label with a fixed anchor (1 to 9) is never moved. |
| Hide a label that collides | **No** | §15.6: a receiver must show every label's text. |
| Priority field, declutter levels, clustering | **No** | Draw order already says which wins. |
| Automatic hairline leader when a receiver had to displace a label | **Renderer hint** | Allowed, not required, not testable. |
| Exact pixel placement among receivers | **Renderer hint** | As today, §15.6. Only text content, box containment of its text, and pointer endpoints are normative. |

## 4. Design

### 4.1 One parametric op, as a registered ignorable `XOP`

SCRIBE already has the mechanism: an `XOP` is skipped by length by every V1 decoder, and §23 says new features "arrive as a registered extension operator." A new core opcode is not available: the V1 decoder raises "unknown opcode … stream invalid" (`scribe/format.py`), which would make the whole drawing chunk undecodable on today's receivers. `0xE0` to `0xEF` are reserved and never valid. (Free core codes do exist, for instance `0x1D` to `0x1F` and `0x51` to `0x5F`, and are not used here for that reason.)

One op with a style byte beats several because the variations are *orthogonal*. Seven shapes × four pointer kinds × icon × anchor would be dozens of ops, each needing a registry row, a vector family and an editor tool. One op needs one row, one capability position and one editor panel. The measured cost of the parametric header is 4 B for the common pill and 6 to 8 B for a callout, which is below what a dedicated opcode would save per card.

Alternatives considered:

| Alternative | Why not |
|---|---|
| New core opcodes | Today's decoders reject the chunk (above). |
| Extend `RRECT` or `TEXT` with flags | Changes the frozen core grammar and every existing decoder. |
| `XOP` that carries the text itself | A receiver that skips it would show nothing. Also duplicates the string. No graceful fallback. |
| Flags on `MWPT` only | Fixes map pills only. It cannot reach canvas text, forms or templates, and it would still need colour, pointer and icon fields. |
| A library `SYMDEF` pill | A symbol has a fixed size and cannot measure text. |
| Text-measuring helpers for senders | Leaves the font-substitution problem unsolved: the sender cannot know the receiver's font. |

### 4.2 Modal state, with an optional one-shot group

`LBOX` sets a **label box state** in the graphics state. `PUSH` saves it and `POP` restores it, like every other state. It starts *off* at the start of each drawing chunk and at the start of every `SYMDEF`, `PATTERN` and `REPEAT` body. An `LBOX` with shape 0 and no fill is the same as off; the explicit way to turn it off is `POP`.

While the state is on, each *label-bearing op* (§7) is drawn as: box, then pointer, then icon, then text. One box per label. An empty string draws nothing.

The one-shot form (head bit 5) carries `n` and applies once, to the next *n* label-bearing ops, as **one** box around their union. It then ends and the state before it resumes. Between the ops of a group only state ops are allowed (`FILL`, `STROKE`, `WIDTH`, `FONT`, `TSIZE`, `TALIGN`, `TCOLOR`, `DASH`, `ALPHA`, `COLOR`...). Any other op ends the group early with the labels seen so far. That bounds the look-ahead a receiver needs.

### 4.3 Why it stays a style and not a drawing op

It never replaces text. It only decorates text the sender already sent. That is what makes the fallback exact, and it is why "a UI tool for every op" costs one panel.

## 5. Exact proposed encoding

Provisional extension id **70** (`XOP` ids 64 to 69 are taken; 64 to 127 are one ULEB byte). Provisional capability bit **2^20** (1,048,576): the next free ignorable position, **advisory** and **unset by default**, exactly like bits 8,192 to 524,288 (§3.1.1).

```
LBOX op       = 0x0E, uleb(70), uleb(len), payload[len]

payload       = head [opts [opts2]] [n] [pad] [radius] [minw] [icon] [target] [offset] [inkpaint]

head  (b):  bits 0-3  shape   0 none (halo), 1 rect, 2 rounded, 3 pill, 4 ellipse, 5 circle, 6 tag,
                              7-15 reserved (draw as rect)
            bit 4     ink     auto text colour (see 6.6)
            bit 5     once    `u n` follows: one box around the next n label-bearing ops (1 to 16)
            bit 6     opts    one options byte follows
            bit 7     reserved, written 0, ignored

opts  (b):  bits 0-1  pointer 0 none, 1 tail, 2 leader, 3 elbow
            bit 2     target  `s dx, s dy` follows
            bit 3     pad     one byte follows
            bit 4     radius  `u` follows
            bit 5     minw    `u` follows
            bit 6     icon    `u` follows
            bit 7     opts2   one more options byte follows

opts2 (b):  bits 0-3  anchor  0 receiver chooses, 1 centre, 2 E, 3 NE, 4 N, 5 NW, 6 W, 7 SW, 8 S, 9 SE,
                              10-15 reserved (treated as 0)
            bit 4     offset  `s dx, s dy` follows
            bit 5     nosym   do not draw the marker symbol of the anchor
            bit 6     inkpaint `u paint` follows
            bit 7     reserved, written 0, ignored

fields, in this order when present:
  n        u        1..16
  pad      b        high nibble = across, low nibble = down, in tenths of the text size (0 to 1.5)
  radius   u        canvas units; used by shape 2 only; clamped to half the box's shorter side
  minw     u        canvas units; minimum box width before the tag point and the pill ends
  icon     u        (USE symbol id << 1) | trailing
  target   s s      pointer end, relative to the first bound text op's point; |value| <= 32,767
  offset   s s      map labels only: displace the box from its computed place
  inkpaint u        a paint, as FILL takes
```

Integers use the stream's checked ULEB and ZigZag (ADR 0042). A receiver parses the fields it knows from the front of the payload and ignores the rest, so later fields can only be appended after `inkpaint` and announced by a reserved bit. A payload whose known fields run past `len` is ignored whole: the state is left as it was.

### Typical payloads (all bytes are measured, §10)

| Use | Payload (hex) | Op total |
|---|---|---|
| Modal pill, auto ink | `13` | 4 B |
| Modal rectangle, defaults | `01` | 4 B |
| Modal circle badge | `15` | 4 B |
| Modal rounded, own pad (5, 3), radius 6 | `42 18 53 06` | 7 B |
| Modal pill, min width 60 | `53 20 3c` | 6 B |
| One-shot rect over 2 lines, elbow leader to (-40, 30) | `61 07 02 4f 3c` | 8 B |
| One-shot rounded, tail to (30, 24) | `62 05 01 3c 30` | 8 B |
| Pill with leading icon 530 | `53 40 a4 08` | 7 B |
| Map badge: pill, centre anchor, symbol off | `53 80 21` | 6 B |
| Map callout: rounded, leader, offset (30, -24) | `52 82 10 3c 2f` | 8 B |

## 6. Geometry (normative, to a tolerance of half a grid unit)

Let *s* be the `TSIZE` of the first bound text op. A run's **text extent** is: horizontally, the advance the receiver measures for the string as it will draw it (Hershey advance, or the receiver font's for other characters); vertically, from the cap line to the baseline, a height of *s*. The baseline follows `TALIGN`. For several runs, the extent is their union.

1. **Layout rectangle.** Text extent grown by the padding on every side: across *px* = *nx*/10 × *s*, down *py* = *ny*/10 × *s*. Defaults (4, 3). This rectangle has width *W* and height *H*. If an icon is present, *W* grows by a slot of 1.5 × *s* on the icon's side.
2. **Minimum width.** If *W* is below `minw`, it grows to `minw`. The extra goes to the right for left-aligned text, to the left for right-aligned, and half each way for centred text.
3. **Shape** (boxes are drawn with the current `FILL`, `STROKE`, `WIDTH`, `DASH`, `ALPHA`):
   - rect: the layout rectangle.
   - rounded: the rectangle with corner radius `radius`, else 0.25 × *H*, at most min(*W*, *H*) / 2.
   - pill: the rectangle widened by *H*/8 each side, corner radius *H*/2.
   - ellipse: centred on the rectangle, semi-axes *W*/√2 and *H*/√2 (so the rectangle is inscribed).
   - circle: radius = the larger of those two.
   - tag: the rectangle plus a triangular point of length *H*/2 on one side, the whole outline drawn as one closed path. The point faces the target if there is one, the anchor for a map label, otherwise right.
   - none: no outline. If `FILL` is not none, the text is drawn with a halo of that paint, 0.15 × *s* wide, behind it.
4. **Icon.** A square of 1.2 × *s*, centred vertically, with its centre 0.6 × *s* inside the slot's far edge, drawn with `USE` in the ink paint. If the id is unknown the slot stays empty and the library-mismatch notice applies (§3.1). The icon never changes the label string.
5. **Pointer.** Let the target be *T*, and let the box's bounding rectangle be *B*. If *T* is inside *B* no pointer is drawn. Otherwise choose the side of *B* facing *T*: left or right if |*dx*|/(*W*/2) is at least |*dy*|/(*H*/2), else top or bottom.
   - **tail:** a triangle whose base lies on that side, 0.6 × *H* long, centred as near *T*'s projection as the side allows (kept clear of the corners by 0.3 × *H*), and whose apex is *T*. It is filled and stroked like the box, and the box outline is not stroked across its base.
   - **leader:** a straight line from the middle of that side to *T*, in `STROKE`, `WIDTH` and `DASH`, ending with the state's `MARKERS` end marker if set.
   - **elbow:** from the middle of that side, straight out along the side's normal until in line with *T*, then straight to *T*. One right angle.
   - For a map label, *T* is the anchor point itself, and the pointer is drawn only if the box was moved by `offset`, or placed by the receiver more than one box height from the anchor.
6. **Ink.** With `ink` set, the text and icon use black if the fill is a solid colour with alpha at least 128 and (299 R + 587 G + 114 B) / 1000 (integer division) is at least 150, white if it is lower. With any other fill, `TCOLOR`. `inkpaint`, if present, wins over both. Without either, `TCOLOR`.
7. **Halo.** A boxed map label is not also drawn with the map halo.
8. **Empty text.** No box, pointer or icon. For a form `FIELD` with no value, likewise.
9. **Clipping.** The box is not clipped by the receiver beyond the existing clip and, for map labels, the map frame (the receiver keeps the whole box inside the frame as §15.3 keeps labels today).

### Map anchoring

For `MTEXT`, the label of `GEOMARK`, and the labels `MWPT` draws, the anchor is the geographic point. `anchor` 0 uses the existing rule of §15.3 (E, NE, SE, N, S, W, NW, SW, honouring `MOPT` b0), with the box as the extent. Anchors 1 to 9 place the box: 1 centres it on the point, 2 to 9 put its nearest edge or corner 0.4 × *s* from the point on that compass side. A fixed anchor is never moved by collision avoidance. `offset` then displaces the box. `nosym` suppresses the marker symbol that `MWPT` or `GEOMARK` would draw, so a centred pill replaces the dot. An `MWPT` that draws several lines for a waypoint (name, elevation, comment) draws them as the lines of one box.

## 7. Label-bearing ops (the open set)

V1 of LBOX: `TEXT` (0x60), `FIELD` (0x61), `MTEXT` (0xBD), the label of `GEOMARK` (0x68), and the text drawn by `MWPT` (0xB1). Other ops join the set later by a registry row and a vector. LBOX itself never changes.

## 8. Behaviour on a receiver without the feature

The `XOP` is skipped by length (§19, step 13). The result is the **same stream minus the boxes**: every label's text at the same place, drawn with `TCOLOR`, and map labels with the usual halo. There is no rejection and, by default, no notice, because the capability bit is advisory and unset (§3.1.1). A sender that wants old receivers to say what they skipped may set bit 2^20, knowing that a decoder built before §3.1.1 treats an unknown bit as must-understand.

Two sender rules make the fallback good:

- Set `TCOLOR` to a colour that reads *without* the box (dark on a light map). With `ink`, boxed receivers still choose white on a dark fill.
- Do not carry meaning in the box alone. A band colour is a colour-only signal, and it is lost both in the fallback and for colour-blind readers. Put the band in the text, or in a legend (the QSO card already has one). The marker ADR's rule "state always in the label" applies.

A receiver that knows `LBOX` and meets malformed fields (a reserved shape, a truncated payload, `n` of 0 or above 16, a target out of range, an unknown icon) never rejects. The first is drawn as defined, the rest follow §6 and §8: ignore the op, or draw without the pointer or icon. Library mismatch is unchanged.

## 9. Templates, forms, themes and the editor

- **Templates and starter packs.** `LBOX` can appear in a template's op list. Its colours come from palette slots, so a theme or a starter-pack colour override restyles the labels. The compiled template grows by the op's 4 to 8 B.
- **Forms.** A `FIELD` value can be a badge (status, priority) with one `LBOX` before the field. A field with no value draws no box.
- **Animation.** `ALPHA` and object opacity apply to the box with its text.
- **Editor.** A tool must exist for every op. Proposed surface: a **Label** tool in the Text group of the toolbar, with a shape gallery (the seven shapes drawn), and an options bar with fill, outline, ink (auto or colour), padding, radius, minimum width, pointer type, an icon picker that opens the library browser, and for map labels a 3 × 3 anchor grid and an offset handle. Pointer targets and offsets are dragged on the canvas. Selection handles sit on the **box**, not on the text, so a label can never hide its own resize and move handles. A command "Convert to label box" finds an `RRECT` that encloses a `TEXT` and replaces both. The encoder groups consecutive labels with the same style into one modal `LBOX`, and the editor can sort by band or colour on export.
- **Version negotiation.** None. The viewer capability list gains one row.

## 10. Byte costs

Measured with the repo's real encoder (`scribe.builder`, `scribe.format.encode`) on a blank 1024 × 1024 card. "Isolated" includes the state ops that a lone label needs (about 28 B, which is why the first label saves almost nothing). "Steady" is the average cost of each further label in a same-colour run, which is what a real card pays. The extension rows are real encoded streams that the current decoder reads, skipping the `XOP`.

| Case | Today (RRECT + TEXT fake) isolated | Today steady | With LBOX isolated | With LBOX steady | Saving, steady |
|---|---:|---:|---:|---:|---:|
| 5-character callsign pill on the canvas (W1QTH) | 48 | 23.1 | 47 | **9.0** | −61 % |
| 2-line callout with a leader (W1AW / Newington CT) | 74 | 50 | 67 | **38** | −24 % |
| Map-anchored badge for a callsign, record included (WPT 21 B + label) | 62 | 42 | 59 | **24** | −43 % |
| Same, the cost *above* the WPT record that is sent anyway | 41 | 23 | 38 | **5** (one `MWPT`) | −78 % |

Other reference points: a V1 halo label with no box is 5 B (`MWPT` over an existing record) or 15 B (a lone `MTEXT`). The whole `LBOX` extension is one op: the cheapest, modal pill, is 4 B for any number of labels.

### The QSO card if rewritten

The W4DPZ card, 45 QSOs, 34 named. Rewritten with the same lines, cities, legend and furniture, and `LBOX` in place of the 34 hand-drawn pills (the two unreadable endpoints remain plain circles):

| Version | Bytes | Against the 224,256 B screenshot |
|---|---:|---:|
| Today (hand-drawn pills) | 3,426 | 65.5× smaller |
| LBOX, pills as canvas text | 2,958 (−468 B, −13.7 %) | 75.8× smaller |
| LBOX, pills drawn by `MWPT` from the existing WPT records, one centred pill style, auto ink | **2,780** (−646 B, −18.9 %) | **80.7× smaller** |

The second form also removes the sender-side projection of 34 positions, and the white-on-yellow problem (auto ink picks black on the 15 m and 17 m pills). One more saving is available later: native Maidenhead anchoring (§3.5) would shrink each label's position from about 8 B to about 5 B.

*Honesty note.* The current renderer ignores `LBOX`, so these streams render with plain labels today. The byte counts are real encodings. The box shapes in the contact sheet are the prototype's, not the reference renderer's.

## 11. Limits and safety

- A boxed label counts as up to three drawn shapes (box, pointer, icon) against the 100,000-shape limit (ADR 0009 / §21), plus its text. An icon is a `USE` and counts against the 32-deep nesting limit.
- Group look-ahead is at most 16 ops.
- `pad` is at most 1.5 × *s*. `radius`, `minw`, `target` and `offset` are clamped to ±32,767 canvas units before use. All `u` and `s` fields use the checked decoders (ADR 0042). Geometry uses bounded arithmetic only (ADR 0046).
- The extension adds no new data type, no network access and no state outside the drawing chunk.
- A signature over the stream covers the `XOP` bytes. A gateway has no reason to strip it.

## 12. Test vectors that would be needed

Nothing is added to `vectors.json` or the budgets by this document. On acceptance:

1. **Encoding** (byte-exact, in `spec/vectors`): each payload in §5 in a minimal card; a form with every field present and every field absent; the maximum payload.
2. **Skip equivalence:** for every card above, decoding with LBOX unknown yields exactly the ops of the card with the `XOP` removed. Strip-and-compare, in both the Python and the Rust decoder.
3. **Malformed** (`conformance/invalid/`): truncated payload; `n` = 0, 17 and 255; reserved shape 9; reserved head bit 7 and opts2 bit 7 set; unknown anchor 12; target and offset at ±32,768; an icon id not in any library; a group cut off by the next non-state op; a group running past the end of the chunk; `LBOX` inside `SYMDEF`; a `POP` with the state set. None may reject or panic. Each has an expected render.
4. **Geometry oracle** (JSON, receiver-independent): for a stub font with a fixed advance, each shape × padding × `minw` × icon × alignment gives the box path to 0.5 grid units. Tag facing left and right. Tail, leader and elbow for targets on each side and inside the box (no pointer). Ink threshold at the boundary values 149 and 150, translucent and gradient fills.
5. **Map:** `MTEXT`, `GEOMARK` and `MWPT` with anchors 0 to 9, with `offset` and `nosym`; a fixed anchor survives collision avoidance; `MOPT` halo off.
6. **Scope:** `PUSH` and `POP` restore the state; a new drawing chunk starts off.
7. **Fonts:** a label with a character outside Hershey draws a box that contains the receiver-measured text, not the Hershey estimate.
8. **Budgets** (added on acceptance, none changed): the byte rows of §10 as new budgets, plus the QSO card.
9. **Editor:** one witness per tool operation (create, restyle, drag pointer, convert fake pill), each decoded.

The existing 1,281 budgets are not touched by this proposal.

## 13. Release-notes line (for the "Under review" list)

> A [label box proposal](docs/adr/proposed-label-box.md) replaces hand-drawn callsign pills with one skippable extension: rounded, pill, circle, tag and callout labels that size themselves to their text. A callsign pill drops from 23 B to 9 B, and the QSO card from 3,426 B to 2,780 B. Older receivers draw the same text without the box. Wire adoption awaits an approved ADR.

## 14. Decisions for Matthew

Each has a recommendation. Plain English.

1. **Build this as one skippable extension (recommended), not new core operations.** Old viewers keep working and just show the text without the box. New core operations would make today's viewers refuse the whole drawing.
2. **Which shapes go in V1? Recommended: none, rectangle, rounded, pill, ellipse, circle, tag.** Hexagon, chevron and banner get reserved codes so they can come later without breaking anything. The alternative is to add them now, which locks in their geometry forever.
3. **Callouts in V1? Recommended: yes, all three** (wedge tail, straight leader, one-bend leader). They are the same mechanism and cost 4 extra bytes. The conservative alternative is wedge and straight only.
4. **Icons inside labels in V1? Recommended: yes**, one icon, leading or trailing, any library symbol. Without it people will fake icon-plus-text again. The alternative is to wait.
5. **Text colour: allow "pick black or white automatically" (recommended), with an explicit colour as the override.** It fixes unreadable white-on-yellow pills at zero bytes.
6. **No automatic wrapping and no truncation, ever (recommended).** Wrapping depends on each receiver's font, and cutting a callsign is data loss. Senders break lines; a box can hold several.
7. **Map labels: MTEXT, waypoint and marker labels in V1 (recommended).** Labels that take a Maidenhead square or a QSO record directly (smaller again) get a separate proposal, together with the ADIF-to-card generator.
8. **Reserve extension id 70 and an advisory capability bit (2^20), unset by default (recommended)**, the same as the other recent additions. Both are provisional until you approve.
9. **Keep this separate from the marker-objects proposal and cross-link them (recommended)**, rather than merging two decisions into one.

## 15. Reproducing the numbers

The prototype lives outside the repo and is not normative: `/workspace/label-box/` on the build box (`lbox_proto.py` encoder, geometry and mock renderer; `measure_lbox.py` byte costs; `gen_qso_lbox.py` the two QSO rewrites; `make_sheet.py` the contact sheet). Every payload in §5 can be checked by hand against the layout in that section. Sample data only: W1AW, K2XYZ, WA4XAB, KA0XTT, W1QTH, Newington CT and FN31pr.
