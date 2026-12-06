# Marker objects for weak-signal maps

**Start with the same twenty identities below.** Each pair is 13 and 26 device pixels. Columns run Ham/APRS, Incident, Tactical, Clean. The cells keep the same meaning across all four. The R-prefix labels identify review rows. Open sheets at their native size to judge the small mark. [Format decision and byte tables](../../adr/proposed-map-marker-objects.md) · [Registry coverage and rights](COVERAGE.md) · [#101 pilot on terrain](../map-site/README.md)

![Twenty markers across all four flavors on light paper](sheets/comparison-color-light.png)

![Twenty markers across all four flavors on dark paper](sheets/comparison-color-dark.png)

<details><summary>One-ink comparison and color vision simulations of the twenty</summary>

![One ink on light](sheets/comparison-mono-light.png)

![One ink on dark](sheets/comparison-mono-dark.png)

[Light protanopia](sheets/comparison-light-protanopia.png) · [Light deuteranopia](sheets/comparison-light-deuteranopia.png) · [Light tritanopia](sheets/comparison-light-tritanopia.png)

[Dark protanopia](sheets/comparison-dark-protanopia.png) · [Dark deuteranopia](sheets/comparison-dark-deuteranopia.png) · [Dark tritanopia](sheets/comparison-dark-tritanopia.png)

</details>

## Every identity

| Flavor | Visual convention | Full sheets |
|---|---|---|
| Ham/APRS | Colored interior on paper. The APRS star, Yagi and radiating mast have separate canonical subjects. | [Ham/APRS](Ham-APRS.md) |
| Incident | Category silhouette and top band leave room for a high-contrast operational glyph. Source codes are in the crosswalk. | [Incident](Incident.md) |
| Tactical | Strong perimeter and base bar help the mark hold on a dense map. Explicit affiliation can surround the category contour. | [Tactical](Tactical.md) |
| Clean | The filled face, casing and contrasting interior follow the #101 pilot. | [Clean](Clean.md) |

**241 source rows** cover 57 POI, 46 radio, 44 incident, 32 hazard, 29 transport, 16 weather, nine waypoint and eight medical markers. Each flavor page embeds every contact sheet in both modes. Its expandable sections contain the three full-strength color vision simulations of the actual color PNGs. The 7,712 glyph cells cover both sizes, two themes, four flavors and two modes. Each monochrome marker has exactly two pixel values. All 156 simulated contact sheets match the linear-RGB transform of their saved color original. [Simulation model](https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html) · [Machine-readable registry](registry.json)

## Recognition findings

| Result | What the rendered pixels show |
|---|---|
| Readable in the comparison | The hotel H retains its crossbar. The digipeater uses a solid star. The fire engine uses the pilot's brighter fire face on light paper. The medical trio keeps its tent, building and isolated-cross cues. The Clean color waypoints use the #101 renderer, including its actual palette resolver and boxed geometry. |
| Needs a larger mark or label | At a true 13 px the Yagi and repeater still look like noisy radio discs. Show 26 px or a label. Small damage numerals, activation initials and the cross inside the aid tent also need a textual identification. |
| Source aliases and generic entries | The two earthquake codes, the obstruction/blocked-route codes and the fire/incident-fire codes use three canonical drawings. The raw APRS pair and any overlay stay available in the tap view, including for generic pins. No two canonical drawings have identical pixels in the tested contact-sheet conditions. [Canonical collision ledger](recognition-collisions.csv) |
| Color vision | Several reds and greens converge in the simulations. Category geometry and text carry meaning when hue distinctions disappear. |
| Status and affiliation | Each state changes the perimeter as well as the small overlay. The visible label and the tap view both spell out the state. Heading and affiliation compete for space at 13 px. Independent operator recognition remains an open decision. |

The status sheet shows the repeater facing east throughout. Rows are Ham/APRS, Incident, Tactical and Clean. The affiliation sheet uses one Tactical repeater on light and dark backgrounds. Treat missing affiliation as unknown, never as hostile. These are visual inspections and byte/pixel checks. Independent ham and incident-operator identification rates have not been measured.

![Unspecified, planned, active, closed, damaged and priority in one ink](sheets/states.png)

![The same repeater with no affiliation frame and three explicit affiliations](sheets/affiliations.png)

## Terrain visibility extension

**185,088 of 185,088 comparisons passed.** The extension compares all 241 source rows across four flavors, color and one ink, both themes, four elevation-derived grounds, three strokes, three nominal sizes and a true 13 px box. Each comparison requires at least as many 3:1 pixels as **both** the issued and C2 fallback for that subject on the same underlying crop. CI recomputes the pixels and fails on any regression. The ledger records the worst case for each row/flavor/mode and checks every combination. The boxed review renderer uses a two-pixel knockout around its inset class frame and chooses local ink polarity against the map sample. The stock Clean color column uses #101's own casing. Detection area establishes visibility only. [Extended results](terrain-visibility.csv)

Each pair below shows a boxed 13 px key and a nominal 26 px marker. The upper row uses color and the lower row uses one ink.

![Actual terrain samples across the four flavors at default stroke](sheets/terrain-examples.png)

## Status in the map label and tap view

<details><summary>Repeater · state unspecified</summary>

Tap view · Repeater · State unspecified · Heading east. Default category outline.

</details>
<details><summary>Repeater · planned</summary>

Tap view · Repeater · State planned · Heading east. Dashed perimeter.

</details>
<details><summary>Repeater · active</summary>

Tap view · Repeater · State active · Heading east. Paired perimeter.

</details>
<details><summary>Repeater · closed</summary>

Tap view · Repeater · State closed · Heading east. Slashed frame.

</details>
<details><summary>Repeater · damaged</summary>

Tap view · Repeater · State damaged · Heading east. Broken perimeter.

</details>
<details><summary>Repeater · priority</summary>

Tap view · Repeater · State priority · Heading east. Heavy double perimeter.

</details>

## Transmission and history findings

- All 49 default GEOMARKs cost 595 B, 4.14 B per point above position alone. An isolated default adds 11 B above position. [Point budgets](budgets.csv)
- A 20-fix scatter costs 142 B. Native GTRACK takes 85 B for 20 fixes or 215 B for 100. A native AREA with 20 vertices takes 123 B. Older map receivers draw the whole track or area. Scattered/compiled reports show the newest fix and the count of additional observations. [Multi-point prices](multipoint-budgets.csv)
- Twenty original streams total 1,530 B before outer relay wrappers. The 423 B source-linked report includes `+19` and ordered eight-byte quotes. Signing the compiler's report takes it to 507 B. The 259 B attributed tier keeps every owner and time without citing originals. [Complete provenance fixture](compiled-vector.json)
- Both receivers exercised the 13 independent cases and the valid 1/5/20/100-point bindings. The grid, date-line, priority, repeated source, correction and track-extension fixtures check the review grammar. [Point vectors](vectors.json) · [APRS record reuse](linked-aprs-vector.json) · [Aggregate and parent vectors](multipoint-vectors.json)

## Decisions for Matthew

The ADR recommends a single newest-fix fallback for compact reports, an independent affiliation field and redundant textual state, and eight-byte new REF entries shared with Exchanges #107. Whether the fallback is sufficient, whether status and affiliation read at 13 px, and whether to adopt that REF policy remain Matthew's decisions. [Proposed API, review choices and open decisions](../../adr/proposed-map-marker-objects.md#proposed-api-contract)

### Reproduce offline

Run from the checkout with the Python `scribe` package on `PYTHONPATH`. Art uses Pillow, NumPy, PyGObject's GdkPixbuf SVG loader and DejaVu Sans. The geometry inputs are checked in. The native comparison accepts the repository's `render_cli` example.

~~~sh
python docs/review/marker-objects/render_review.py
python docs/review/marker-objects/check_art.py
python tools/render_map_site.py
python docs/review/marker-objects/check_terrain.py
python docs/review/marker-objects/check_vectors.py --native /path/to/render_cli
python docs/review/marker-objects/check_multipoint.py --native /path/to/render_cli
python docs/review/marker-objects/check_summary.py
python tools/check_slot_budgets.py
~~~

The check scripts compare to the committed ledgers. Use their `--write` switch only to regenerate those review fixtures.
