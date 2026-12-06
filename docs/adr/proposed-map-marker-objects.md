# Proposed ADR — Geographic marker objects, paths and compiled reports

**Draft ADR.** Matthew decided the three policies below on 2026-12-06. The object extension and registry allocations still require separate approval. The vectors use an existing private envelope in offline fixtures. [Review and recognition results](../review/marker-objects/README.md)

## Decisions recorded on 2026-12-06

Matthew decided the following after reviewing revision `cecb37f` of [#106](https://github.com/mattdrum/Scribe/pull/106).

1. “Accept the newest-fix +N fallback”
2. “Keep status/affiliation as fields with state always in the label and tap view”
3. “Adopt 8-byte IDs for new REF entries”

## Existing contracts

| Existing data | What a receiver can recover today |
|---|---|
| GEOMARK (68), MAPVIEW, GEOPATH | GEOMARK gives a WGS84 signed e5 latitude/longitude, USE symbol ID and label. MAPVIEW supplies projection, frame and bounds. GEOPATH can draw a quantized open or closed sequence and a fill. These drawing ops have no persistent object key. |
| WPT (AB) and MWPT (B1) | WPT gives a local ID, coordinates, optional elevation and time, issued library-10 index, name and optional comment. The optional §15.8 precision and datum remain authoritative. MWPT selects one or all, label flags and pixel size. A WPT record alone produces no mark. |
| ROUTE, GTRACK, AREA | Waypoint references or relative route vertices, segmented delta-packed fixes with optional elevations/times and a regular-time shortcut, or polygon rings with holes. Their existing drawing ops can show a whole feature on an old map receiver. |
| GEO, GRID, APRS and META in the r chunk | GEO carries e5 position, name, altitude, accuracy, time and note. GRID carries a packed Maidenhead value and significant character count. APRS already carries position, table/overlay character, code, optional course, source, speed and weather. META AUTHOR identifies the document origin when present. A compiler or relay is a different role from a point's original owner. |
| REF (p), SCRIBE-ID1 and selectors | A validated message, origin and optional record or draw-op selector already identify the parent and its subobject. Ordered quote entries cite sources, annotate extends a parent, supersede proposes a correction, and forward carries a copy of its parent. |

Use a linked APRS record's source, course, table/code and overlay when available. Preserve the original values for export, including integer course and the literal overlay. Use WPT time/name/elevation or linked GEO values at their stated precision. Explicit object fields take precedence for display. Keep differing source observations separately in the log. Absence is unknown. No duplicate position, label, palette RGB, source digest, signature algorithm, renderer pixel data or new version of library 10 is needed in the basic point stream. [V1 §§3–5, 12, 15, 28](../../spec/scribe-1.0.md) · [Issued registry](../../spec/registry.md)

## What is new on the wire if approved

- [ ] One ignorable XOP number **TBD** and its length-delimited body. The offline vectors use private number 4096.
- [ ] A versioned control byte and binding grammar for adjacent GEOMARKs or a WPT range.
- [ ] An optional style word with independent category frame, fill role, casing, size and affiliation.
- [ ] Frame, role and state enumerations with reserved values.
- [ ] A receiver-held object glyph namespace. The prefixed review values carry no allocation.
- [ ] An optional one-byte flavor hint. Receiver preference controls flavor and color mode.
- [ ] Link-ordinal grammar selecting an existing REF entry or record.
- [ ] An aggregate grammar for scattered points and compiled summaries, their metadata, attributed tier and binding to native GTRACK/AREA geometry.

Nothing else is new on the wire. Position, label, typed map records, route geometry, timestamps in native tracks, identifiers, REF relations and origin elision, signatures and transport framing retain their existing definitions.

## One ignorable envelope

Propose one registered ignorable XOP, number **TBD**, with an opt-in binding to existing map carriers. The measurements use test extension 4096, a two-byte ULEB ID. A one-byte assigned ID would save one byte per envelope. No new opcode, mandatory capability or core version. Keep the existing map and library declarations. Unmarked V1 maps retain their issued reading.

Notation uses V1 unsigned ULEB `u`, ZigZag ULEB `s`, and one octet `b`. Lengths inside the outer XOP count bytes. Bits and field order below are exact to make the byte quotes reproducible.

| Candidate payload | Layout in wire order |
|---|---|
| Control | `b control`. Low nibble 1 = this proposal. Bit 4 reserved zero, bit 5 aggregate, bit 6 GEOMARK carrier, bit 7 a flavor hint. If bit 7 is set, exactly **one byte** follows (0 Ham/APRS, 1 Incident, 2 Tactical, 3 Clean). An unknown hint is ignored. Mode and theme are entirely local. |
| Independent GEOMARKs | `u n_minus_1, u mask, n × fields(mask)`. Bind in order to exactly the next n adjacent GEOMARKs in the same drawing chunk and drawing scope. Their positions, labels and issued symbols are the baseline. |
| Independent WPTs | `u first_wid, u n_minus_1, u mask, n × fields(mask)`. Bind the contiguous WPT IDs starting at first_wid to the immediately following MWPT in this scope. The selector must include the entire range. Other selected WPTs retain their ordinary reading. The WPT record itself remains intact and exportable. |
| Independent fields | In ascending bit order, b0 glyph `u`; b1 style `u`; b2 state `b`; b3 true heading `b`; b4 original owner `u length + ASCII`; b5 link `u`; b6 APRS overlay `b`; b7 time `s` seconds since 2025-01-01 UTC for a GEOMARK. WPT uses the time in its record. A mask is shared by a run. |
| References by ordinal | `link = ordinal × 2 + kind`, counted from zero. Even values select a REF entry across p chunks in stream order. Odd values select a record in r chunks, in §28 selector order. Preserve a missing or ambiguous link as unresolved. |
| Style word | Bits 0–3 frame, 4–7 named palette role, 8 casing enabled, 9–10 size class, 11–12 affiliation (0 unspecified, 1 cooperating, 2 neutral, 3 unidentified). Higher bits reserved zero. Both fields fit a two-byte style ULEB when casing or size already requires one. Setting affiliation on an otherwise one-byte word takes one extra byte. Size classes are inherit, 13, 26 and 44 device pixels. Inherit uses MWPT size or normal GEOMARK presentation. Document stroke stays independent. |
| Frames and roles | Frame values in order 0–8: circle, square, house, shield, hexagon, capsule, diamond, triangle, pin. Frame values 9–15 reserved. Affiliation occupies its own field and surrounds the category contour. Role values 0–11: waypoint, POI, radio, transport, incident, medical, hazard, weather, fire, flag-red, flag-blue, aid. Higher values are reserved. When a supplied frame differs from the intrinsic category, retain the category as an inset contour or patterned tab in all modes. Pin tips register on the coordinate; other shapes are centred. |
| State and heading | State 0 unspecified, 1 planned, 2 active, 3 closed, 4 damaged, 5 priority. Values 6–255 reserved. Status and affiliation are independent machine-readable fields. Always repeat the state as text in both the map label and the tap view, including “unspecified” when appropriate. Use a state-specific perimeter as well as any overlay. At 13 px the fields and text carry the meaning even when the artwork is ambiguous. Heading h means h × 360/256 degrees clockwise from true north. Round to nearest, wrap at 256. Missing and due north are distinct. Uppercase ASCII station names have length 1–16. Overlay is one digit or capital letter associated with an alternate APRS base. |

An omitted glyph comes from the issued fallback index. For an explicit glyph, the sender emits its registry row's `legacy_use` in GEOMARK or that value minus 512 in WPT. Receivers without the extension skip its payload and render the ordinary carrier once. A new receiver substitutes the composed representation once. If the registry or a glyph is unavailable it displays the actual carrier, preserving any intelligible primary data. Neither path depends on deriving a new glyph ID on an old receiver. The fallback guarantee applies to V1 map-capable receivers with the issued waypoint library.

On rejection, use the intact carrier. Validate the whole run before binding it. Bound all arithmetic and use 1–256 points per envelope. Unknown versions, reserved bits, trailing bytes, broken adjacency, out-of-range coordinates, overlapping WPT IDs, malformed lengths or an oversized count invalidate the binding. Unknown glyph/style semantics degrade that row to its fallback while its remaining well-formed data may still be logged as received. Never search another page or cross a transform/pass boundary for a missing carrier.

## Multi-point binding

Anchor the fallback GEOMARK on the newest fix. For two or more fixes, the sender must include `+N` in its label, where N is the number of **additional** fixes. Twenty fixes require `+19`. A single fix has no count suffix. For tied times the compiler uses the last received tied fix. Untimed ordered surveys select the last acquired point and the tap view identifies its time as unknown. A path or area also carries its existing map draw. Old receivers see the whole feature. A scatter requiring every point on legacy equipment can use the independent GEOMARK run.

**Receiver note.** Hiding map labels also hides the `+N` signal. In that view, a compact scatter or compiled report looks like a single fix on a legacy map. The sender must still include the count in the transmitted label.

After control and optional hint, read `b geometry, u n_minus_1, u shared_mask, fields(shared_mask)`. Only GEOMARK carries an aggregate. Limit n to 1–256. Low bits 0–1 select scattered (0), a GTRACK binding (1), an AREA binding (2), or a compiled scatter (3). Bit 2 selects timed data, bit 3 a Maidenhead anchor, bit 4 sparse overrides in ordinary scatter/bindings or the attributed tier in compiled mode, bit 5 append, bit 6 correction, bit 7 existing geometry record. Shared attributes apply to all rows until overridden. Flavor stays in the control header. Reserve aggregate shared time for the dedicated time grammar.

1. For a grid anchor, read the existing `u grid_value, b significant_chars`, then validate its centre against GEOMARK to the e5 rounding step. Preserve the cell extent. For a position fix the fallback supplies the full coordinate pair.
2. A correction adds `u first, u remove_count` in the parent's point index space. Append and correction are exclusive. Both require a shared link to an existing REF.
3. Scattered points use row zero at the fallback. Each later point has `s dlat, s dlon` relative to the previous point. If timed, read `s t0` seconds since the V1 map epoch before the rows, then `s dt` at each later row (earlier observations can give negative deltas). Wrap longitude to the shortest delta in [−180°,180°) and reject out-of-range latitude.
4. A track or area **requires** bit 7 and a record ordinal following the shared fields, grid or patch fields. Read geometry from one GTRACK segment or AREA ring and bind its matching MTRACK or MAREA immediately following the anchor. The full record retains native point order, coordinates, precision, time encoding and closure. Bit 2 must be clear. Validate kind, ordinal, count and anchor membership. Use the newest track fix or the last surveyed area vertex for the carrier. Reject a ring with fewer than three distinct vertices. An enhanced receiver composes once. A legacy receiver draws the native line or polygon. There is no inline track or polygon grammar.
5. In ordinary scatter or binding mode, bit 4 adds `u k` strictly increasing zero-based point indices, each followed by its attribute mask and values. Overrides affect only their row. Keep unrelated map draws separate.

**SAR precision.** Round each input position to e5 WGS84 before differencing. Reconstruction is exact on that lattice, so rounding error does not grow along a path. At the equator the grid step is about 1.11 m on either axis, at most about 0.79 m diagonal rounding error. This is encoding resolution. Measurement error or a coarse locator can be much larger. Use existing fine/survey WPT or GTRACK records when sub-metre source precision matters. Maidenhead widths × heights in degrees are 20 × 10, 2 × 1, 1/12 × 1/24, 1/120 × 1/240, and 1/2880 × 1/5760 respectively. At 36° N a six-character cell covers about 7.5 × 4.6 km. Show the cell footprint and carry its uncertainty to derived offsets; listing the centre to five decimals cannot recover a fix.

## Updates and compiled reports

Reuse the Exchanges parent and source contract. Each child has its own admitted bytes and SCRIBE-ID1. A child adding fixes has an `annotate` REF to the immediate parent plus an existing selector for its record or draw op. A proposed correction uses `supersede`. Preserve siblings and original content, including when an earlier parent arrives later. Only connect an extension after validating chronology and parent scope. Section 28 defines `forward` as carrying a copy of the parent. A derived summary uses `quote`. [Exchanges #107](https://github.com/mattdrum/Scribe/pull/107) · [§28](../../spec/scribe-1.0.md#28-references-threads-and-store-and-forward) · [Untrusted corrections](0040-untrusted-corrections.md)

Writers must use an eight-byte SCRIBE-ID1 prefix for every **new REF entry**. Existing 4/5/6/8-byte entries remain readable. At 10,000 unrelated objects four bytes have about a 1.16% chance of at least one collision, against about 2.71 × 10⁻¹² with eight. A prefix identifies candidates. Admission, scope and verification are separate. Carry the original station explicitly whenever it must be displayed, using existing same-origin elision for consecutive entries. Never infer it from the receiving station, compiler or an unresolved prefix. [REF width compatibility vectors](https://github.com/mattdrum/Scribe/blob/docs/x2-forwarding-history/docs/research/exchanges-x2/ref-widths.json)

A compiler creates a new document under its own META AUTHOR. Mode 3 requires timed scattered points. Read `s t0`, then pairs of signed coordinate deltas and a signed time delta for rows 1…n−1. Row zero uses the newest GEOMARK. Preserve the compiler's numbered row order.

- **Source-linked.** Require exactly one §28 `quote` for each numbered row, in order among quotes across p chunks. Row i uses quote i. Repeat a quote when two rows cite the same original. Number source-linked rows across the document in drawing order. Attributed rows and other relation kinds do not consume a quote. Resolve inherited origin in its REF chunk before filtering relations. Use existing selectors as needed to identify the source subobject. Keep missing or ambiguous matches unresolved and never shift the following rows. An unparseable or mismatched list cannot establish row provenance. When recompiling a source-linked report, cite the admitted original for that observation and retain the original station. If only second-hand attribution is available, use the attributed tier.
- **Attributed.** Bit 4 in compiled mode adds a bounded owner dictionary immediately after t0 (`u count` followed by that many length-prefixed station calls), and an owner index for each row after its position/time fields, including row zero. Indices must resolve within the dictionary. This tier carries original owner and time without source-object IDs. Label the attribution as the compiler's report.
- **Signatures.** Signing the compiler's document attests to the summary bytes. Verifying a source signature requires its original signed bytes. Source links and station names alone do not transfer verification. Use exact-byte relay when original signatures must travel.

### Twenty-point accounting

These are complete uncompressed example streams. All twenty original times, positions and owners are checked against the source bytes. The fixture also verifies its compiler signature and repeated-source row order. [Source streams, signed and unsigned summaries](../review/marker-objects/compiled-vector.json)

| Component in bytes | Previous 4-byte IDs | 8-byte IDs, explicit ordinals | 8-byte ordered quotes |
|---|---:|---:|---:|
| Fixed document and carrier before label | 66 | 66 | 66 |
| Aggregate envelope | 12 | 12 | 12 |
| Point positions | 112 | 112 | 112 |
| Time differences | 19 | 19 | 19 |
| Point ordinals | 20 | 20 | 0 |
| REF IDs | 80 | 160 | 160 |
| REF entry headers | 20 | 20 | 20 |
| Origins | 26 | 26 | 26 |
| REF chunk framing | 4 | 5 | 5 |
| Subtotal | **359** | **440** | **420** |
| Current `+19` label | | | 3 |
| Current complete unsigned stream | | | **423** |

The 20 original unsigned streams total **1,530 B**. Source-linked compilation saves **1,107 B (72.4%)**. The attributed stream is **259 B**. The signed source-linked stream is **507 B** including **84 B** for the compiler's W1AW signature record and framing (about 85 B). Relaying all originals preserves their contents individually. The 1,530 B baseline excludes the outer Exchanges named-path wrapper. For these station lengths add 170 B on the direct leg (**1,700 B**) or 270 B on a leg naming one W1AW relay (**1,800 B**). Across both legs, each leg also transports all original payloads. A compiled W1AW stream costs another 7 B for its own direct wrapper. Link headers, grants, ACKs and retries are additional.

## Measured byte budgets

Single-marker and run figures below count actual encoded operators, including their opcode, body length where applicable and the MWPT draw when present. Shared canvas, map projection, chunk framing and transport are excluded in these two tables. Each test position needs two four-byte signed values. The #101 **11 B** isolated stock USE is a canvas placement. Its document-local compound cost a median **+142 B on first use** in the reviewed pilot. Neither is a complete geographic record. [Marker-by-marker prices](../review/marker-objects/budgets.csv) · [Single and batch vectors](../review/marker-objects/vectors.json)

| Case | Position bytes | Issued baseline | Proposed bytes | Bytes above position per marker |
|---|---:|---:|---:|---:|
| One default GEOMARK | 8 | 12 | 19 | 11 |
| All 49 default GEOMARKs | 392 | 588 | 595 | 4.14 |
| One WPT and MWPT | 8 | 19 | 27 | 19 |
| 49 WPTs and one MWPT | 392 | 691 | 699 | 6.27 |
| One damaged-structure glyph with state | 8 | 12 | 22 | 14 |
| 80 SAR/public-alert/EmComm and ham extensions with state | 640 | 960 | 1,208 | 7.10 |
| One net-control WPT with name, time, source and record link | 8 | 24 | 40 | 32 |

The few-byte target holds for the 49-point GEOMARK run. A single enhanced point spends seven bytes on the private envelope before any extra attributes. Sparse or repeated metadata and fixture choice matter more than palette selection. The full ledger includes both carriers for every candidate.

| Geometry | Points | Aggregate including its legacy drawing | N separate markers | Independent batch |
|---|---:|---:|---:|---:|
| Scattered | 1 / 5 / 20 / 100 | 27 / 51 / 142 / 623 | 26 / 130 / 520 / 2,600 | 26 / 98 / 368 / 1,809 |
| Native timed GTRACK | 1 / 5 / 20 / 100 | 49 / 60 / 85 / 215 | 29 / 145 / 580 / 2,900 | 29 / 109 / 410 / 2,010 |
| Native closed AREA | 5 / 20 / 100 | 68 / 123 / 259 | 130 / 520 / 2,600 | 98 / 368 / 1,809 |

A one-vertex area is invalid. All figures include the active state, shared station and flavor preference. At the previous empty-label baseline, the native track cost 82 B versus 86 B inline (20 fixes), or 212 B versus 327 B (100 fixes). The current native figures add three bytes for `+19` or `+99` and keep every edge visible to old receivers. The independent price buys individually visible marks. Single-row APRS link costs in the ledger assume a separately available typed APRS record. [Encoding vectors](../review/marker-objects/multipoint-vectors.json) · [Cost ledger](../review/marker-objects/multipoint-budgets.csv)

## Proposed API contract

A receiver would expose the decoded subject or raw APRS (table, code, overlay), owner and observation time per point, ordered source links and resolution state, actual anchor precision, category frame, independent affiliation and machine-readable state. Keep new objects and updates in the shared Exchanges history. The receiver chooses flavor, theme, color mode and stroke. Neither API nor wire behavior is implemented in this review.

## Review choices

Fixture values `D-…`, row labels `R…`, private XOP 4096, the illustrations, palettes, display sizes and terrain thresholds are review choices. The proposed receiver-held append-only registry would use the project's approved manifest authority. Store the revision with a decoded observation and preserve existing issued USE and WPT meanings. Preserve raw APRS table and code even when a generic or aliased picture is shown. [Coverage and proposed reservations](../review/marker-objects/COVERAGE.md) · [Versioned dictionaries](0004-versioned-dictionaries-signed-manifest.md)
