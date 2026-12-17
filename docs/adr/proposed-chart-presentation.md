# Proposed chart presentation options for 0.2

[Issue #155](https://github.com/mattdrum/Scribe/issues/155) · Draft for review. This proposal assigns no code and changes no existing renderer.

## Decision

Keep [CHART](../../spec/scribe-1.0.md#18-conformance-profiles) and DATASET byte-for-byte compatible. In particular, preserve the existing automatic range, quarter grid, palette, legend and text placement. Never reinterpret unused style bits or add fields to the fixed CHART body.

For new drawings, put custom presentation on the individual chart in the pending CHARTX design. A dataset can appear in two plots with different axes. The [0.2 opcode table](../../spec/v02/opcode-map-0.2.csv) reserves skippable 0xD4. Reconcile with [draft #50](https://github.com/mattdrum/Scribe/pull/50) before assigning a revision or mask bits. Its older opcode allocation cannot be reused directly. Keep the current encoding when the author requests no customization.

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

Keep vectors, byte counts and expected renders in conformance tests. Require explicit approval of the CHARTX revision, cross-runtime agreement, unchanged legacy tests and the release note before turning on authoring. The example above specifies a test to build. The original local SO-131 card was unavailable for comparison.

Proposed release note — New CHARTX bar charts can set fixed axes, tick grids, series colours, legend visibility, bar labels and two-line X captions. Readers without CHARTX support need the plain-shapes export. Existing CHART drawings retain their rendering.
