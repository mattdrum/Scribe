# Proposed chart presentation options for 0.2

[Issue #155](https://github.com/mattdrum/Scribe/issues/155) · Draft for review. This proposal assigns no code and changes no existing renderer.

## Decision

Keep [CHART](../../spec/scribe-1.0.md#18-conformance-profiles) and DATASET byte-for-byte compatible. In particular, preserve the existing automatic range, quarter grid, palette, legend and text placement. Never reinterpret unused style bits or add fields to the fixed CHART body.

For new drawings, put custom presentation on the individual chart in the pending CHARTX design. A dataset can appear in two plots with different axes. The [0.2 opcode table](../../spec/v02/opcode-map-0.2.csv) reserves skippable 0xD4. Keep the current encoding when the author requests no customization.

## Relationship to draft #50

The [earlier prototype](https://github.com/mattdrum/Scribe/blob/a997674f474c716ff6e9b53a8110496c823c24bc/scribe/scribe/parametric/chart.py) registers fixed-range 0x6B, now free. Its bar rendering delegates to classic CHART. The proposed length-framed slot is in grammar 2 only. Keep the prototype's concepts with the following changes before assigning any revision or presence bits.

| Prototype | Vertical bar profile |
| --- | --- |
| Template, box, data, kind | Keep placement and dataset identity. Require a vertical bar presentation. Specify one default when no template is given. |
| Nested yaxis range, ticks, grid | Keep the signed range pair. Restrict ticks to one positive step in stored units. The first tick is the lower endpoint. Use the chart's grid switch. |
| Positional series overrides | Carry the existing paint reference and an explicit index so skipping a colour costs no empty series records. |
| Legend pair | Use a single hide option. A visible legend uses the ordinary placement. |
| Marks and category references | The old triples cannot address both a sample and series with arbitrary text. Add separate bounded bar annotations and one- or two-line X captions. |
| Nested masks | Check every mask against the profile before interpreting optional fields. On an unknown bit, skip the remaining framed plot as one unit. |

The [omission card](../../conformance/app/chart-skip.json) inserts an opaque 128-byte body after the first plot in the six-plot grammar 2 fixture. Its two-byte length exercises framing without defining CHARTX content. Current Python, Rust and both browser readers report a single omission. Re-encoding the decoded model reproduces the original six plots and dataset exactly. This also demonstrates that an edit through an old reader can lose an unsupported plot. Keep the received bytes when forwarding.

## Proposed first profile

Start with vertical bars. Give the presentation block a byte length, a revision and a presence mask. Emit only present fields in the order below. Use the existing unsigned and signed integer and string codecs. Encode counts before lists and a line count before captions. Use zero-based series and sample indices. Reuse equivalent axis, series and legend fields in CHARTX once their presence rules are settled. There must be one representation per option.

| Field | Meaning and validation |
| --- | --- |
| Fixed Y range | Two signed integers in stored sample units before YEXP. Require lower < upper, include zero and enclose every value. Refuse authoring a range that hides data. |
| Y tick step | Positive integer in the same units. Require a fixed range divisible by the step. Include both endpoints. Draw grid lines only at interior ticks when the grid is on. Draw each border once. |
| Series colours | Sparse ordered pairs of series index and existing solid paint reference. Preserve the normal palette for unlisted series. Reject duplicates, unknown series and unusable paints. |
| Legend | Presence of a hide flag removes the legend and its reserved space. Absence retains the normal legend. |
| Bar annotations | Sorted unique pairs of series and sample index followed by one caption. Anchor to the bar tip, above positive values and below negative values. Keep the label within the chart frame. |
| X captions | Sorted distinct sample indices followed by one or two strings. Centre each caption under the corresponding bar group. Reserve the maximum requested line count once. |

Use integer differences in a checked widened type for bounds, tick count and ratios. Apply YEXP only for display. For sample index *i* in *n* groups, the group centre is `left + width × (2i + 1) / (2n)`. For value *v*, the screen ordinate is `top + height × (upper − v) / (upper − lower)`. Use the same rounding and glyph metrics across receivers.

Proposed ceilings are 64 ticks including endpoints, 64 annotations, 64 X captions and 2,048 total UTF-8 caption bytes per chart, subject to tighter document limits. Validate counts and remaining bytes before allocation. Charge work for every tick, glyph and mark. Bound label placement to a single pass in index order. If labels collide or do not fit, warn in the editor and require a larger frame or fewer labels. Keep a visible omission notice on constrained receivers. Preserve Unicode input. Offer an explicit ASCII export preview for unsupported glyphs such as en dash and middle dot.

## Fallback and tests required before shipping

An older reader may skip the entire CHARTX frame. Show that limitation and offer a separate plain-shapes export for those recipients. Never emit both plots into one visible layer. A reader encountering an unknown revision or mask skips the bounded frame, reports the omission and resumes at the next command. Apply the existing enclosing-scope recovery rule when the declared frame itself is incomplete.

| Fixture | Assertions in Python, native Rust and browser WASM |
| --- | --- |
| Legacy line, bar and scatter, grid off and on | Identical bytes and unchanged render goldens for both supported grammars. Include a shared dataset and a nonzero exponent. |
| SO-131 example from #155 | Use a fictional 22-bar dataset with a peak of 29. Set 0–30 in steps of 10. Verify two interior grid lines, four tick labels, a chosen series colour, no legend, “29 reports, Nov. 27” on the peak and a two-line event caption. Compare encoded size with the reported 600-byte drawing. |
| Independent options and combinations | Test negative bars, exact endpoints, zero, multiple series, an empty series, one bar, and two presentations of the same data. Compare decoded fields, geometry, colour and label placement. |
| Invalid and future values | Exercise zero step, reversed range, nondivisible step, missing index, duplicate index, unknown revision, truncated block and each limit at and one past the boundary. Verify the next independent drawing and all notices. |
| Text and layout | Check ASCII, en dash, middle dot, unsupported glyphs, a narrow frame and a two-line caption. Test readable fallback with the stroke receiver. |

The [chart compatibility cards](../../conformance/app/chart-cards.json) cover the first row and an existing-format drawing for the second. Each classic card draws six plots from the same two series with YEXP −1. The upper row shows line, bar and scatter without a grid. The lower row turns the grid on. The files use 123 bytes in grammar 1 and 120 in grammar 2. Each renderer must give the same result for both grammars. The hashes pin Python stroke SVG separately from the SVG shared by Rust and browser WASM.

The fictional daily reports example uses 98 bytes for the [live chart](../../conformance/app/daily-reports.sbrd). In the [editor](../wiki/Editor.md#style-a-bar-chart-for-existing-readers), load its [style file](../../conformance/app/daily-reports.style.json) to reproduce the 380-byte shapes drawing. Converting in place uses 1,016 bytes including the dataset and separate object transforms. The reported 600-byte SO-131 file was unavailable, so these measurements use different data.

The local JSON file lets an author reuse settings across sessions. It holds point labels, presentation options and series lengths. Values and series names come from the open drawing. The [browser check](../../web/smoke/bar-shapes.spec.js) verifies that the exported drawing matches the existing V1 fixture byte for byte and that the live file stays unchanged. The JSON stays outside the Scribe stream. A portable styled chart linked to a dataset still needs the CHARTX decision.

Keep vectors, byte counts and expected renders in conformance tests. Require explicit approval of the CHARTX revision, cross-runtime agreement, unchanged legacy tests and the release note before turning on CHARTX authoring.

Proposed release note — New CHARTX bar charts can set fixed axes, tick grids, series colours, legend visibility, bar labels and two-line X captions. Readers without CHARTX support need the plain-shapes export. Existing CHART drawings retain their rendering.
