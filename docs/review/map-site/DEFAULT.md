# What adopting ADR 0047 would change

Both shipping receivers still start a fresh drawing at wire **WIDTH 2**, one grid unit. The specification and approved ADR require **WIDTH 1**, half a grid unit. The experiment changes only that initial value in each receiver. The committed Python, native and browser defaults retain the shipping value. [V1 §§3–5](../../../spec/scribe-1.0.md) · [ADR 0047 at its decision commit](https://github.com/mattdrum/Scribe/blob/1e2b4accf9cc8b011d291c6f93190ae5f9991d33/docs/adr/0047-v1-default-stroke-width.md) · [Full receiver-by-receiver diff](default-impact.csv)

| Where the width comes from | Visual consequence of adopting WIDTH 1 |
|---|---|
| A fresh D chunk or template execution | Until an explicit WIDTH is seen, the centred stroke goes from 1 to 0.5 grid unit. With a unit transform the outside edge moves inward 0.25 grid unit on each side. Thin antialiased lines can lose contrast at legend scale. Each fresh pass starts again. |
| Paths, lines, arcs and primitive outlines | Their centreline, endpoints and anchor stay fixed. Border ink covers less area. The filled interior keeps its paint. Open arrows and bars inherit the narrower edge; fill-only dots and diamonds keep their extent. |
| Hershey TEXT, FIELD, TEXTPATH or a table using inherited width | Letter strokes and inherited rules become lighter. Cap height, advance, string content, line layout and alignment use the same metrics. Helpers that specify their own width use that width. |
| A nested USE, REPEAT, PUSH/POP scope or form | The current state propagates through the call. An explicit width in the body supersedes it; POP restores the caller. USE scaling still scales the stroke. Cairo and the native SVG renderer have different minimum line-width behaviour, so visible pixel deltas can differ. |
| A byte stream authored with the existing builder | Its state tracker can omit a request for one grid unit because that matches its historical default. On a corrected receiver that omission inherits half a grid instead. An explicit wire WIDTH 2 still requests one grid unit. |
| Registered USE 128–143 and 256–279 | All 40 stock bodies show a pixel change on both receivers when placed once at unit scale with inherited width. General Yagi 129 changes 466 pixels in the unscaled 128 px test, and resistor USE 256 changes 280. |
| Waypoint USE 512–560 and ordinary schematic expansion | The 49 waypoint bodies set their own widths and all produce identical pixels before and after. SCHEM explicitly sets widths for symbols, connections and labels. A document that mixes them with a freehand border or caption can still change. |
| Fills, images, coordinates and payloads | Fill-only regions and raster images have no inherited line width. Pin positions, connectivity, IDs, op bytes, template checksums, label strings and map coordinates are identical. The two #97 pilot drawings explicitly carry WIDTH 1 and produce identical pixels on both receivers. |

### Measured files

The ledger covers **254 distributed drawings**, all **258 file/page pairs**, and **360 page/time observations**. It also contains one isolated placement of each of the 89 registered USE drawings. The animation samples include time zero, authored key times and the midpoint of each interval. Counts describe those sampled times. Pixel boxes use top-left inclusive, bottom-right exclusive coordinates. [Measurements](default-impact.csv)

| Receiver | File/page/time observations with changed pixels | Distinct distributed files affected |
|---|---:|---:|
| Python Cairo | 242 / 360 | 174 / 254 |
| Native Rust SVG, rasterized at native size | 247 / 360 | 175 / 254 |

The net **174 vs 175** gap is `ext_demo.sbrd`. Python rejects its must-understand extension 901. Rust still rasterizes it. Two other Rust-only files and two Python-only files cancel in the distinct-file totals. The native model-Yagi footer changes 784 pixels at each sampled time in both distributed copies. The standalone starter map-pin example changes 692 pixels in Python and zero in Rust. The Phase 2 chart changes 1,825 pixels in Python and zero in Rust. The receiver-notice column calls out two template-only files without a standalone canvas and the must-understand extension example rejected by Python. The ledger includes zero-delta rows so a reviewer can look up a particular file directly.

The Python comparison overrides `fresh_state` only on an isolated interpreter. The Rust comparison uses two `render_cli` builds whose initial `St::fresh` width differs. Identical SVG output counts as zero immediately. Different SVG output is rasterized with the SVG pixbuf loader and compared pixel by pixel. The browser ships the Rust viewer as Wasm. To repeat the native comparison, pass the paths to a shipping and a hypothetical `render_cli` with `--native WIDTH2_CLI WIDTH1_CLI`. [Comparison tool](../../../tools/measure_icon_default.py) · [Back to the review](README.md)

### Migration order for Matthew

1. First make the builder emit an explicit WIDTH at the start of every drawing pass it creates, including template expansions. An initial style that equals its cached default must still reach the wire. Exercise explicit WIDTH 1 and 2 on both receivers before distributing that builder.
2. Decide how both receivers identify and render historical drawings with omitted WIDTH. Identical old and new unmarked byte streams cannot express different intent. Choose and document one deterministic reading for unmarked streams, or approve a separately identifiable compatibility profile. Retain the distributed corpus and compare both receivers at each step.
3. After that policy is approved and the explicit-width builder is deployed, switch the Python and Rust fresh-state defaults together, rebuild the packaged Wasm, and repeat the ledger and browser checks. The pilot runs with shipping WIDTH 2.
