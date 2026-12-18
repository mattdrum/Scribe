# Schematic and map symbols for review

[Open the Scribe drawing](symbols.sbrd) · [Measurements](map-contrast.csv) · [Release plan](../../adr/proposed-symbol-library-v2.md)

![The installed v1 artwork and four document-local candidates on both paper colours](symbols.png)

Each V1 column uses the installed library at a nominal 44 px. The three following columns show the same proposed body at 44, 26 and 13 px. The last column removes the fire engine's red accent. View the PNG at 100% to judge the smaller sizes. The drawing uses double coordinates to preserve exact scale steps. Its four new definitions use document-local IDs 1–4. The 1,451-byte file includes labels and both panels. Its size gives no estimate of a registered symbol's transmission cost.

## What to review

| V1 reference | Candidate | Decision before registration |
| --- | --- | --- |
| 277 · junction | Fill the radius-3 circle with the wire ink. The footer shows a crossing beside a connected junction. | Check that the centre dot stays distinct from a crossing at 13 px. |
| 544 · dish | Use the existing radio glyph with a feed, bowl and stand. On dark paper the solid ink contrast increases from 1.32 to 13.22 against the paper. | Check the feed and stand at the smallest size. |
| 547 · fire engine | Use the existing ladder, cab and two-wheel outline. | Check recognition in one ink. The two ladder rails start merging at 13 px. |
| 555 · restaurant | Replace the three bars with a fork and knife. | Check the gaps between the fork tines and the separation between utensils. |

The contrast figures above compare the two solid paint colours against `#152331` paper. Antialiased edge pixels have lower contrast.

## Map results

A theme colour that works on plain paper may disappear over the map. With a fixed colour for each page theme, **30 of 72 placements had zero pixels reaching a contrast ratio of 3 to 1** against the underlying map. Switching the outline to dark or light ink based on the map sample raised the count above zero for every placement tested.

| Candidate | No qualifying pixels using page colour | No qualifying pixels using local ink | Fewest qualifying pixels using local ink |
| --- | ---: | ---: | ---: |
| Dish | 9 of 24 | 0 of 24 | 49 |
| Fire engine | 12 of 24 | 0 of 24 | 59 |
| Restaurant | 9 of 24 | 0 of 24 | 35 |

For each symbol, the [script](render_review.py) tests the two page themes and three sizes on the four [map gallery backgrounds](../map-site/MAPS.md). These are four treatments of one SRTM elevation crop. Each symbol uses the same fixed crop origin as in the gallery. The script renders each symbol through the Scribe codec, accounts for partial coverage at edges and counts pixels reaching 3 to 1 contrast. The local variant chooses the higher contrast of `#202d36` and `#e3ebf0` against the per-channel median of the 12 × 12 patch at the centre. It uses the same silhouettes as the page-colour variant and drops the red accent. Local selection is independent of the page theme, so its results repeat across the two themes.

## Revised 13 px artwork

[Open the comparison card](small-symbols.sbrd) · [Actual size and 9× detail](small-symbols.png)

![The dish, fire engine and restaurant artwork redrawn on an eleven-pixel grid inside thirteen-pixel markers](small-symbols.png)

The first white-on-navy version retained contrast but failed the recognition review for all three small symbols. The revision uses an 11 × 11 drawing inside a 13 × 13 tile. The dish has a solid bowl, feed arm and foot. The fire engine has a raised ladder, separate cab window and two wheels. The fork has three tines separated by clear gaps. A full column separates the fork from the knife.

Compare **Before** with **Now** at 100% on both backgrounds. **WPT** shows the same body at a map coordinate. The four crops below are Topo, Light, Dark and Terrain. The enlarged view uses the same drawing commands at nine times the scale. Only the 13 px candidates changed. Keep the 26 and 44 px outlines for comparison.

The script compares every light and dark cell inside the tile to its intended pattern after a Scribe round trip. The two placement paths produce identical pixels in the aligned test. Isolated card sizes fell from 188–253 to 117–167 bytes for standalone use and from 241–297 to 144–194 for the waypoint. Recheck recognition before selecting the final v2 artwork.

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

Prefer the two-tone casing where space allows. For a 13 px cell, review the redrawn candidates above before registration. Neither a high pixel count nor one well-aligned point establishes legibility in every projection. The byte ranges include complete isolated files with local definitions. The review drawing also embeds the terrain crops. Registered library sizes remain to be measured.

## Reproduce

From the repository root, with the Python rendering dependencies installed, run both commands. They regenerate the drawings, PNGs and CSVs and check the v1 hashes, strict decoding and byte-for-byte round trip. The second also verifies waypoint identities, bounds and contrast.

```sh
PYTHONPATH=scribe python docs/review/symbol-library/render_review.py
PYTHONPATH=scribe python docs/review/symbol-library/map_transfer.py
```
