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

Pixel counts measure visible area. They cannot establish recognition or justify choosing a different colour on every receiver. Before registration, compare these outlines with the gallery's two-tone casings over terrain, verify both actual waypoint and standalone placement, and repeat the small-size checks. Where map tiles differ between receivers, favour a casing or explicit sender-selected ink that can reproduce the same result offline. Keep the existing v1 bodies and all four identities unchanged.

## Reproduce

From the repository root, with the Python rendering dependencies installed, run the following command. It rewrites this directory's drawing, PNG and CSV. It verifies the v1 library hashes, strict decoding, byte-preserving round trip and local definitions.

```sh
PYTHONPATH=scribe python docs/review/symbol-library/render_review.py
```
