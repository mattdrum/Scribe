# Marker objects for weak-signal maps

**Start with the same twenty identities below.** Each pair is 13 and 26 device pixels. Columns run Ham/APRS, Incident, Tactical, Clean. The cells keep the same meaning across all four. Draft values printed at the left are proposed object-glyph values. Open sheets at their native size to judge the small mark. [Format decision and byte tables](../../adr/proposed-map-marker-objects.md) · [Registry coverage and rights](COVERAGE.md) · [#101 pilot on terrain](../map-site/README.md)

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
| Ham/APRS | Colored interior on paper. A centred APRS star, Yagi elements and radiating mast distinguish the three radio landmarks. | [Ham/APRS](Ham-APRS.md) |
| Incident | Category silhouette and top band leave room for a high-contrast operational glyph. Source codes are in the crosswalk. | [Incident](Incident.md) |
| Tactical | Strong perimeter and base bar help the mark hold on a dense map. Explicit affiliation can surround the category contour. | [Tactical](Tactical.md) |
| Clean | The filled face, casing and contrasting interior follow the #101 pilot. | [Clean](Clean.md) |

**241 identities** cover 57 POI, 46 radio, 44 incident, 32 hazard, 29 transport, 16 weather, nine waypoint and eight medical markers. Each flavor page embeds every contact sheet in both modes. Its expandable sections contain the three full-strength color vision simulations of the actual color PNGs. The 7,712 glyph cells cover both sizes, two themes, four flavors and two modes. Each monochrome marker has exactly two pixel values. All 156 simulated contact sheets match the linear-RGB transform of their saved color original. [Simulation model](https://www.inf.ufrgs.br/~oliveira/pubs_files/CVD_Simulation/CVD_Simulation.html) · [Machine-readable registry](registry.json)

## Recognition findings

| Result | What the rendered pixels show |
|---|---|
| Readable in the comparison | The hotel H, digipeater star and Yagi silhouette survive at 13 px. The repeater has a separate upright mast with lobes. The fire engine has a red role in color, and still has a cab and wheels in one ink. The aid station, hospital and standalone first-aid mark retain tent, roof and isolated-cross cues. |
| Needs a larger mark or label | The small damage numerals, program initials, tiny command-centre details and first-aid cross inside a tent are difficult to read at 13 px. A visible silhouette alone is insufficient to identify a damage grade or distinguish every kind of activation. Use a larger icon or a selected feature's decoded name and state. |
| Three exact visual collisions | APRS earthquake and NAPSG earthquake coincide in all 32 conditions. APRS obstruction and NAPSG blocked route also coincide in all 32. The NAPSG fire incident and issued fire coincide in all 16 monochrome conditions. Their source identities remain independently recoverable. Matthew can approve shared presentations or ask for distinguishing art. [Pair-by-pair ledger](recognition-collisions.csv) |
| Color vision | Red/green distinctions weaken in the red/green simulations and several light face colors converge. The radio hexagon, hazard diamond and facility silhouettes remain useful. Only inspection of a decoded field establishes the source of a visually identical pair. |
| Status and affiliation | An open tick, check, X, break or exclamation conveys state. The planned and active marks are especially easy to confuse at 13 px with a heading present. Shrinking the inner glyph to fit an affiliation frame costs detail. Treat 13 px status/affiliation recognition as an open acceptance item. |

The status sheet shows the repeater facing east throughout. Rows are Ham/APRS, Incident, Tactical and Clean. The affiliation sheet uses one Tactical repeater on light and dark backgrounds. Treat missing affiliation as unknown, never as hostile. These are visual inspections and byte/pixel checks. Independent ham and incident-operator identification rates have not been measured.

![Unspecified, planned, active, closed, damaged and priority in one ink](sheets/states.png)

![The same repeater with no affiliation frame and three explicit affiliations](sheets/affiliations.png)

## Transmission and history findings

- All 49 default geographic markers cost **595 B** at the example coordinates, including the compatibility carrier. Their positions alone cost 392 B. The batch adds **4.14 B per position**. A single enhanced point has an **11 B** premium. [Point budgets](budgets.csv)
- Twenty points cost **86 B** as an inline timed track, **139 B** as scattered observations or **96 B** as a closed area. The 100-point native GTRACK option takes **212 B** including its visible legacy path. Compact inline aggregates give an older receiver one issued marker at the anchor. Individual GEOMARK rows preserve every point on an older map. [Multi-point prices](multipoint-budgets.csv)
- A compiled 20-point document takes **359 B**, against **1,530 B** for the twenty complete source documents. It preserves all original owners and times. Its REF entries cite the admitted source objects; a signature by the compiler would cover the summary alone. [Inspectable provenance fixture](compiled-vector.json)
- The current Python and native Rust receivers produced identical nonblank fallback output with and without the private envelope for the 13 independent fixture cases and the 12 size/mode aggregate cases, plus two V1 record-backed tracks/areas. The grid, date-line, override, record-backed, append and patch vectors exercise the proposed layout offline. [Point vectors](vectors.json) · [APRS record reuse](linked-aprs-vector.json) · [Aggregate and immutable parent vectors](multipoint-vectors.json)

## Decisions for Matthew

1. Accept the **single-anchor fallback** for compact aggregates, or require every point or track edge to appear on existing receivers. The independent and existing-record columns price the difference.
2. Decide whether metre-scale e5 deltas, honest Maidenhead cell extents, the 256-point cap and time semantics are appropriate for SAR. Decide when new senders should prefer a pre-existing GTRACK or AREA.
3. Ratify **one parent/provenance contract with Exchanges**. Choose whether four-byte unique prefixes with origins are sufficient for routine forwarding, and when operators need full signed originals or longer references. The proposal uses existing reply, supersede and forward entries.
4. Decide which sourced identities may share a glyph, and whether labels or larger marks are required for incident status, damage and affiliation before any registry allocation. The proposed frame vocabulary is a civic subset.
5. Approve the category blocks, snapshot/version policy, and whether to pursue additional NAPSG/APRS overlay artwork after recognition review. Production code, receiver defaults and permanent registrations await separate decisions.

### Reproduce offline

Run from the checkout with the Python `scribe` package on `PYTHONPATH`. Art uses Pillow, NumPy, PyGObject's GdkPixbuf SVG loader and DejaVu Sans. The geometry inputs are checked in. The native comparison accepts the repository's `render_cli` example.

~~~sh
python docs/review/marker-objects/render_review.py
python docs/review/marker-objects/check_art.py
python docs/review/marker-objects/check_vectors.py --native /path/to/render_cli
python docs/review/marker-objects/check_multipoint.py --native /path/to/render_cli
python docs/review/marker-objects/check_summary.py
python tools/check_slot_budgets.py
~~~

The check scripts compare to the committed ledgers. Use their `--write` switch only to regenerate those review fixtures.
