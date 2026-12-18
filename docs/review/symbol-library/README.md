# Schematic and map symbols for review

## Junction and larger outlines

[Open the revised drawing](large-symbols.sbrd) · [View at 100%](large-symbols.png) · [Compact map symbols](#revised-13-px-artwork) · [Release plan](../../adr/proposed-symbol-library-v2.md)

![Earlier and revised map outlines on light and dark paper, with the two junction sizes alongside an unjoined crossing](large-symbols.png)

**B is selected for the 13 px junction.** Both dots use the wire colour at the same centre. B increases the radius from 3 to 5 in the local symbol coordinates. Keep radius 3 at 26 and 44 px. Compare the actual-size row with the unconnected crossing. The 5× row redraws the same geometry for inspection.

**All three revised outlines passed recognition review at 26 and 44 px on both papers.** Use the **New 44** and **New 26** columns of the [reviewed sheet](https://github.com/mattdrum/Scribe/blob/554109255ad1b8523e93f0d4a58409df23875c93/docs/review/symbol-library/large-symbols.png) as the large artwork references. Old 44 is the earlier proposal. Mono 44 removes the fire engine's colour cue. The approved 13 px map symbols are unchanged.

| Symbol | Change to the 26 and 44 px outlines |
| --- | --- |
| 544 · dish | One feed arm runs from the bowl to a round receiver. Two arcs show the signal direction. |
| 547 · fire engine | A pivot supports a raised ladder with open rungs. The cab has a separate window and beacon. |
| 555 · restaurant | Wider spaces separate three fork tines. The knife has a curved blade and both utensils have their own handles. |

The [generator](large_symbols.py) checks both paper colours. It verifies that the bold junction differs from the crossing at more pixels than the fine dot does at 3 to 1 contrast. It checks that each revised outline has visible ink and fits its nominal cell, including antialiased edges. The file uses local definitions only.

## Default 8 px waypoints

[Open the Scribe drawing](waypoints.sbrd) · [View the sheet at 100%](waypoints.png) · [Rebuild the comparison](waypoints.py)

**All three marks in the Draft column passed recognition review at 8 px on both plain papers.** Keep that column as the reference for dish 544, fire engine 547 and restaurant 555 at the default waypoint size. The sheet retains the labels used during review.

![The 13 px reference, a scaled version and the selected 8 px draft on light and dark paper](waypoints.png)

The 8 px frame leaves six interior cells per row. The redrawn dish has a flat base. The fire engine has space under its ladder. The fork has two tines because three tines and a separate knife need at least seven cells. The 13 px reference keeps all three tines.

**Scaled** rounds the edges of the 13 px rectangles to fit a 32-unit box. The diagrams enlarge the interior light and dark cells with a common frame. The actual-size rows place each drawing at a map coordinate. The generator checks all 18 interiors after encoding and decoding. It uses the same red-channel threshold as the 13 px check and leaves out the outermost pixel on each edge.

In the aligned scaling trial, the maximum number of separate white strokes in a restaurant row was two at 8 px, three from 9 to 12 px and four at 13 px. Only the 8 px Draft and 13 px reference underwent recognition review. Test intermediate sizes, map backgrounds and fractional placements separately.

## Scope of the recognition decision

The [reference check](check_approved_artwork.py) verifies the exact Scribe drawings and PNGs for the three reviewed sheets, the installed v1 library hashes and the paired header costs. The file digests identify the review material only. A change to a sheet calls for comparing it with the reviewed version before updating the reference.

The selected sizes describe the marks on a 1× canvas. A [standard map symbol](../../../scribe/scribe/mapsyms.py) uses a 32-unit box. [GEOMARK](../../../scribe/scribe/render.py) applies a quarter scale. The check draws solid squares at the same centre as both USE and GEOMARK to separate the nominal box from stroke coverage or the extra casing around a marker.

| Local box width | Width after quarter scaling | Review scope |
| ---: | ---: | --- |
| 32 | 8 | Default waypoint box. Reviewed 8 px Draft on both papers. |
| 52 | 13 | Reviewed compact map tile |
| 104 | 26 | Reviewed outline size before adding a frame |
| 176 | 44 | Reviewed outline size before adding a frame |

Do not substitute a 52-unit body for a 32-unit one at the same scale. That would enlarge the waypoint and could cover a nearby label. Approval covers the named sizes on plain paper and the two compact tiles. The stroke widths inside the larger map frames remain a separate experiment.

## Larger outlines on maps

[View the map comparison](large-maps.png) · [Open the drawing](large-maps.sbrd) · [All 1,152 measurements](large-maps.csv)

The [map check](large_maps.py) places each new outline at 26 and 44 px. It chooses paints on each of four sender maps in two themes, then holds them fixed across six receiver backgrounds. Each row below counts whole markers, including the frame, against the map or paper underneath.

| Placement | No pixels reaching 3 to 1 contrast | Fewest pixels reaching 3 to 1 contrast |
| --- | ---: | ---: |
| Sender ink alone | 110 / 288 | 0 |
| Cased USE | 0 / 288 | 127 |
| Waypoint with 0.5 px strokes | 0 / 288 | 98 |
| Wider waypoint | 0 / 288 | 167 |

The frame can hide a problem with the artwork inside. A second check compares each waypoint with a copy painted in the same colour as its face. This excludes the unchanged frame from the count. The minimum number of symbol pixels reaching 3 to 1 contrast rose from **2 to 84** across 48 comparisons. All 48 improved with strokes of 1.25 px at 26 px and 2 px at 44 px. Check the ladder and fork gaps at actual size before selecting a width. The two waypoint rows preserve the same WPT identities and map coordinates.

## Initial comparison

[Open the Scribe drawing](symbols.sbrd) · [Measurements](map-contrast.csv) · [Release plan](../../adr/proposed-symbol-library-v2.md)

![The installed v1 artwork and four document-local candidates on both paper colours](symbols.png)

Each V1 column uses the installed library at a nominal 44 px. The three following columns show the same proposed body at 44, 26 and 13 px. The last column removes the fire engine's red accent. View the PNG at 100% to judge the smaller sizes. The drawing uses double coordinates to preserve exact scale steps. Its four new definitions use document-local IDs 1–4. The 1,451-byte file includes labels and both panels. Its size gives no estimate of a registered symbol's transmission cost.

### First review

| V1 reference | Initial candidate | Original review question |
| --- | --- | --- |
| 277 · junction | Fill the radius-3 circle with the wire ink. The footer shows a crossing beside a connected junction. | Check that the centre dot stays distinct from a crossing at 13 px. |
| 544 · dish | Use the existing radio glyph with a feed, bowl and stand. On dark paper the solid ink contrast increases from 1.32 to 13.22 against the paper. | Check the feed and stand at the smallest size. |
| 547 · fire engine | Use the existing ladder, cab and two-wheel outline. | Check recognition in one ink. The two ladder rails start merging at 13 px. |
| 555 · restaurant | Replace the three bars with a fork and knife. | Check the gaps between the fork tines and the separation between utensils. |

The contrast figures above compare the two solid paint colours against `#152331` paper. Antialiased edge pixels have lower contrast.

## Map results

The following measurements use the initial outlines. See [larger outlines on maps](#larger-outlines-on-maps) for the revised designs.

A theme colour that works on plain paper may disappear over the map. With a fixed colour for each page theme, **30 of 72 placements had zero pixels reaching a contrast ratio of 3 to 1** against the underlying map. Switching the outline to dark or light ink based on the map sample raised the count above zero for every placement tested.

| Candidate | No qualifying pixels using page colour | No qualifying pixels using local ink | Fewest qualifying pixels using local ink |
| --- | ---: | ---: | ---: |
| Dish | 9 of 24 | 0 of 24 | 49 |
| Fire engine | 12 of 24 | 0 of 24 | 59 |
| Restaurant | 9 of 24 | 0 of 24 | 35 |

For each symbol, the [script](render_review.py) tests the two page themes and three sizes on the four [map gallery backgrounds](../map-site/MAPS.md). These are four treatments of one SRTM elevation crop. Each symbol uses the same fixed crop origin as in the gallery. The script renders each symbol through the Scribe codec, accounts for partial coverage at edges and counts pixels reaching 3 to 1 contrast. The local variant chooses the higher contrast of `#202d36` and `#e3ebf0` against the per-channel median of the 12 × 12 patch at the centre. It uses the same silhouettes as the page-colour variant and drops the red accent. Local selection is independent of the page theme, so its results repeat across the two themes.

## Revised 13 px artwork

**Recognition review passed at actual size** for the revised dish (544), fire engine (547) and restaurant (555) shown in [the reviewed sheet](https://github.com/mattdrum/Scribe/blob/3e5c3396b75a8b5d17bdfa46f11e6ae526e9faaa/docs/review/symbol-library/small-symbols.png). Use the **Now** and **WPT** columns as the compact artwork reference for the versioned update. Library registration is still pending.

[Open the comparison card](small-symbols.sbrd) · [Actual size and 9× detail](small-symbols.png)

![The dish, fire engine and restaurant artwork redrawn on an eleven-pixel grid inside thirteen-pixel markers](small-symbols.png)

The first white-on-navy version retained contrast but failed the recognition review for all three small symbols. The revision uses an 11 × 11 drawing inside a 13 × 13 tile. The dish has a solid bowl, feed arm and foot. The fire engine has a raised ladder, separate cab window and two wheels. The fork has three tines separated by clear gaps. A full column separates the fork from the knife.

Compare **Before** with **Now** at 100% on both backgrounds. **WPT** shows the same body at a map coordinate. The four crops below are Topo, Light, Dark and Terrain. The enlarged view uses the same drawing commands at nine times the scale.

The script compares every light and dark cell inside the tile to its intended pattern after a Scribe round trip. The two placement paths produce identical pixels in the aligned test. Isolated card sizes fell from 188–253 to 117–167 bytes for standalone use and from 241–297 to 144–194 for the waypoint.

## When the receiver has different map tiles

[Review drawing](map-transfer.sbrd) · [All 2,304 measurements](map-transfer.csv)

![The same three symbols on terrain, a dark map and plain paper, with a compact comparison below](map-transfer.png)

The sender has one of four maps and chooses paints once. Each receiver has Topo, Light, Dark, Terrain, plain cream paper or plain navy paper. The sheet shows the modern theme with the sender on Light. Each group repeats the same crop so the terrain under the marker stays constant. View at 100% for actual sizes.

| Placement | No pixel at 3:1 | Fewest pixels at 3:1 | Footprint at nominal 13 px | Single card bytes |
| --- | ---: | ---: | ---: | ---: |
| Sender ink selected from the local patch | 166 / 432 | 0 | 12–14 × 12–13 | 92–151 |
| Two-tone casing, standalone USE | 0 / 432 | 24 | 16 × 16 | 158–255 |
| Two-tone casing, waypoint | 0 / 432 | 14 | 16 × 16 | 211–327 |
| Standard boxed USE | 2 / 144 | 0 | 12 × 12 | 193–263 |
| Standard boxed waypoint | 10 / 144 | 0 | 14 × 14 | 246–307 |
| Standard boxed waypoint on a pixel centre | 10 / 144 | 0 | 13 × 13 | 246–307 |
| Fixed white-on-navy boxed USE | 0 / 144 | 52 | 12 × 12 | 188–253 |
| Fixed white-on-navy boxed waypoint on a pixel centre | 0 / 144 | 67 | 13 × 13 | 241–297 |
| Revised 13 px USE | 0 / 144 | 62 | 13 × 13 | 117–167 |
| Revised 13 px waypoint on a pixel centre | 0 / 144 | 62 | 13 × 13 | 144–194 |

Each full row covers three symbols, three sizes, four sender maps, two sender themes and six receiver backgrounds. The boxed rows cover 13 px only. Some choices repeat across themes or maps. The visible area counts all pixels including the frame. A marker can pass this check while its internal details remain hard to read.

The first row uses the two inks from the earlier comparison. Standalone cased glyphs use a 1 px stroke at 13 and 26 px and 2 px at 44 px. Standard waypoints use the existing half-pixel stroke. The first compact fixed candidate keeps the boxed paths, sets a 1 px white glyph on navy with a black keyline and white halo, and omits the colour cue. All waypoint cards use a WPT record and a GEOMARK at the same coordinate. Changing the map viewport from 64 to 63 pixels centres this point on a pixel. It leaves the geographic position unchanged.

Prefer the two-tone casing where space allows. For a 13 px cell, use the revised designs above as the visual reference. Neither a high pixel count nor one well-aligned point establishes legibility in every projection. The byte ranges include complete isolated files with local definitions. The review drawing also embeds the terrain crops. Registered library sizes remain to be measured.

## Waypoint alignment

A 13 px symbol has its centre in the middle of a pixel. Projecting the centre onto a pixel boundary can blur the one-pixel gaps. The [alignment check](check_waypoint_alignment.py) places each symbol at 16 positions on a quarter-pixel grid near (19, 41) in a 64 × 64 equirectangular view. The same geographic point is visible at three map spans of 1.28°, 0.64° and 0.32°. These 144 paired trials are separate from the background comparison above.

| Measurements on the 1× canvas | Original placement | Aligned artwork |
| --- | ---: | ---: |
| Marks wider or taller than 13 px | 135 / 144 | 0 / 144 |
| Marks with a changed light or dark cell inside the 11 × 11 drawing | 63 / 144 | 0 / 144 |

The experiment moves only the local artwork to the centre of the containing pixel. At an exact boundary it chooses the pixel to the right or below. GEOMARK renders at quarter scale, so one local translation of at most two units per axis moves the artwork by at most half a pixel. That translation adds three bytes to an isolated card. Already centred cards stay byte-identical.

The check compares decoded MAPVIEW, GEOMARK and WPT records before and after the adjustment. It measures the full nontransparent bounds and compares the interior with the reviewed pattern using the same red-channel threshold as the aligned sheet. A placement adjustment for one viewport may be wrong after further zooming or a change in display density. Keep the experiment local to these review cards.

## Reproduce

Run the commands below from the repository root with the Python rendering dependencies installed. The generators rebuild the sheets and measurements. The alignment and reference checks run in memory. To check the committed review files without regenerating them, run only the last command.

```sh
PYTHONPATH=scribe python docs/review/symbol-library/render_review.py
PYTHONPATH=scribe python docs/review/symbol-library/map_transfer.py
PYTHONPATH=scribe python docs/review/symbol-library/check_waypoint_alignment.py
PYTHONPATH=scribe python docs/review/symbol-library/waypoints.py
PYTHONPATH=scribe python docs/review/symbol-library/large_symbols.py
PYTHONPATH=scribe python docs/review/symbol-library/large_maps.py
PYTHONPATH=scribe python docs/review/symbol-library/check_approved_artwork.py
```
