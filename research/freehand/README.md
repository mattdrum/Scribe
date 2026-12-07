# Exact drawing tools and compact freehand

Review draft for Matthew and Sparky. For a known shape, the dedicated tool gives the operator control over its dimensions and emits V1 parameters immediately. Freehand is for a mark whose contour matters. The five fixed strokes fit within two document-grid units at 37–114 bytes with RDP. A precisely placed circle is smaller still. [Per-stroke measurements and held-out results](MEASUREMENTS.md)

## Dedicated tools first

| Tool | Before the study at #99 | Behaviour in this draft |
| --- | --- | --- |
| Arrow | Both editors placed a straight, single-headed arrow. | Drag tail to head. Select single, double or no heads. For a curved shaft, release the endpoint and tap once for the quadratic control point. V1 carries the two endpoints and, when curved, exactly one control. The surrounding marker state is restored. |
| Line | Both had a line tool. Pages derived the shaft using a rotation and rounded length. | Both preserve the selected grid endpoints using MOVE and LINE, including an oblique line. |
| Circle and ellipse | Both had an ellipse tool. A circle depended on dragging a square bounding box. | Circle takes a centre and rim and writes CIRCLE with integer radius. Ellipse retains the existing bounding-box drag and ELLIPSE with two radii. |
| Box and text | Both had a rectangle tool and point-placed text. | Existing RECT and TEXT workflows remain available from the tool row. |
| Symbols | Pages had a searchable library. In the packaged editor each tap cycled through IDs 128–135. | Choose a named library or local symbol before placement. The packaged picker exposes scale and rotation. USE carries the existing ID and size. WIDTH sets the stroke independently. |

The same packaged editor serves the Android and desktop apps. Browser tests drag on both actual editor surfaces, reopen their exported bytes, check marker and curve parameters and the packaged symbol transform, and verify that undo restores the file saved before the suggestion. [V1 opcodes](../../spec/appendix-opcodes.md) · [Editor tests](../../web/smoke/freehand-study.spec.js)

## Drawing a freehand mark

1. Open a drawing and choose **Freehand study**. Draw over the current card. The faint line shows the captured ink. The receiver-rendered overlay shows the quantized result. A nearly closed stroke closes and fills. **Group pen strokes** keeps separate pen lifts together for a symbol or multi-part mark.
2. Adjust tolerance in document-grid units or switch simplifiers. The byte count includes the complete standalone V1 drawing stream. The error shown is a conservative upper bound against the raw polyline. A fit outside the tolerance stays unavailable.
3. **Accept curve** writes the fitted drawing into the current editor session. **Undo accepted stroke** uses the editor's command history. Closing the study discards scratch ink. Pressure, sample times and pointer events stay in memory. The fitted path uses a constant stroke weight.
4. **Suggest shapes** is off on a fresh install. Turning it on stores a local preference for freehand. A confident match shows a dashed ghost and its byte count. **Keep shape** accepts its parameters, while **Keep my drawing** accepts the curve. A low-confidence stroke offers only the curve. Dedicated tools skip recognition.

![Freehand study showing a circle fit, its measured byte count, and an optional shape suggestion](fit-preview.png)

The screenshot shows the example scaled to the editor's current canvas. The tables use a fixed 320 × 200 drawing, so their encoded lengths can differ.

## From samples to bytes

- Pointer Events provide coalesced coordinates, pressure and time when the device supplies them. The fitter transforms coordinates into document units, removes repeated positions and smooths interior samples by a bounded fraction of the neighbouring midpoint displacement. Each captured stroke has a 4,096-sample limit. RDP uses a distance threshold of half the requested tolerance. Visvalingam–Whyatt successively removes the smallest triangles up to the square of that threshold. Both pipelines are scored against the original ink. [Pointer Events](https://www.w3.org/TR/pointerevents/) · [Douglas and Peucker, 1973](https://doi.org/10.3138/FM57-6770-U75U-7727) · [Visvalingam and Whyatt, 1993](https://doi.org/10.1179/000870493786962263)
- The Schneider fitter estimates endpoint tangents, fits two cubic handles by least squares, reparameterizes with Newton steps and splits at the largest residual. After rounding to the grid, consecutive segments use P_CUBICS or reflected-handle P_SCUBICS (S2). Both exact reflection and a small aligned-handle adjustment are tried. Every adjustment is included in the final error test. [Schneider, *An Algorithm for Automatically Fitting Digitized Curves*, Graphics Gems, 1990](https://github.com/erich666/GraphicsGems/blob/master/gems/FitCurves.c)
- The competing uniform splines use P_BSPLINE for clamped open ends and P_BSPLINE_CL for periodic loops. The search tries several control-point densities, approximate interpolation and repeated corner controls. Among the generated candidates within tolerance, the smallest actual WASM encoding wins. Equal sizes prefer the lower error bound. A sharp stroke can still cost more as a curve than as a simplified line sequence. [V1 curve semantics](../../spec/scribe-1.0.md) · [Fitter](../../app/web/freehand/fit.mjs)
- The error calculation compares both ink-to-curve and curve-to-ink point-to-segment distances. Curves are adaptively flattened to 0.04 grid units. Sampling both polylines and adding half the largest sample interval plus the flattening allowance bounds the continuous deviation. The report includes sampled max, that upper bound and RMS. For grouped strokes the UI takes the largest bound across parts.
- Bucket fill samples the receiver image at up to 512 pixels on the longer edge and floods the four-connected seed colour with a 24-level tolerance per channel. It follows oriented boundaries, fits each ring in document coordinates, then draws them together with the existing even-odd fill and stroke flags. Holes retain their inner ring. Error is relative to the traced pixel boundaries. Fine channels smaller than one raster sample can disappear. This uses Potrace's outline-then-fit idea with an independent boundary walk. [Selinger, *Potrace*, 2003](https://potrace.sourceforge.net/potrace.pdf) · [Region tracer](../../app/web/freehand/bucket.mjs)

## What recognition can distinguish

The optional recognizer tests before curve fitting. It resamples by arc length to 32 points, normalizes translation and scale, searches orientation in 15-degree steps, then scores finalists using bidirectional greedy point-cloud assignment from the $P family. Closure, path length, aspect ratio and the gap to the runner-up help it abstain. Its templates are geometric and bundled. All recognition and fitting run offline. The evaluation coordinates are used only by the benchmark. [Wobbrock, Wilson and Li, $1, 2007](https://depts.washington.edu/acelab/proj/dollar/index.html) · [Vatavu, Anthony and Wobbrock, $P, 2012](https://depts.washington.edu/acelab/proj/dollar/pdollar.html) · [Vatavu, Anthony and Wobbrock, $Q, 2018](https://depts.washington.edu/acelab/proj/dollar/qdollar.html)

| Offered class | V1 representation |
| --- | --- |
| Line, arrow, double arrow | Endpoints, with MARKERS for arrowheads |
| Circle, ellipse, box, rounded box | CIRCLE, ELLIPSE, RECT or RRECT and the required transform |
| Triangle, star | POLYGON vertices |
| Check, X | MOVE and short POLYLINE runs |
| Flag, first aid, radio beacon, tent, radio | Existing library symbol ID, translation, scale and rotation |

On the fixed review corpus the recognizer offered the exact class on 17 of 27 target drawings and declined ten. It declined all 15 unrelated drawings. After point-cloud matching, aspect ratio distinguishes circles from ellipses and measured radius distinguishes rounded from sharp corners. Check requires a lower matching error. Two crossing straight pen strokes or a single shaft with a flare at one end can provide a geometric fallback. All six human tent/radio doodles were declined, even though the ideal library templates round-tripped. A filled blob and the fictional map outline also triggered ellipse offers. A shape suggestion can depart substantially from the ink. Its dashed preview and separate acceptance are essential. The corpus does not establish symbol recognition across drawing styles. [All 42 human drawings and eight generated controls](MEASUREMENTS.md)

## Board turns and Android timing

A board composer can take one accepted stroke's grouped V1 drawing ops, put them into one headerless D turn, add the board's annotate and previous-turn reply references, and ask the real writer to price the completed object. Multi-ring fills stay together. The byte figures here include the stream framing but exclude board references and the transport envelope. A P2P session must use its negotiated rate and session ID policy. On a net the full opaque object determines the 112-byte boundary. The board prototype's admitted mark types would need to include these paths before using them in a turn. Raw samples never enter the turn. [Shared-board draft #112](https://github.com/mattdrum/Scribe/pull/112)

Open **New drawing → Freehand study → Phone benchmark → Run benchmark** in the arm64 APK. **Save benchmark JSON** opens the Android document picker. The report includes WebView user agent, device pixel ratio, fit and recognition time, and warmed encoder time for the same corpus. On the review host run `node research/freehand/measure.mjs /tmp/freehand.json`. Physical handset timings and pressure responsiveness remain open until Matthew has a device. [Measurement definitions and corpus attribution](MEASUREMENTS.md)
