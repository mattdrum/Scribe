# First SCRIBE library inventory and proposed additions

## What two offline stations already share

| Resource | Contents on main | How to send it |
|---|---|---|
| General drawing library 2 | 16 symbols, including star, tower, dipole and generic radio | Place a `USE` at the desired position and scale |
| Schematic libraries 5 and 9 | 24 drawable circuit symbols and 145 schematic part types | Use the corresponding `USE` or `SCHEM` type |
| Map library 10 | 49 waypoint symbols | Use the registered waypoint symbol |
| Starter dictionary 7, pack 1 | 26 templates and 14 themes, including portrait and landscape QSL designs | Extension 67 carries the template selection, field values and optional overrides |
| Dictionaries 0–6 | Equipment (1,994 entries), terms, names, places, forms, weather texts and phrases | Use the extension for the record type. Equipment names and vector likenesses are different resources |
| Regional dictionary 8 | Optional Tennessee emergency-operations pack | Install the pack locally. The built-in basemap also supplies offline political boundaries and place labels |

The editor groups symbols by use. Group names and search aliases can change independently of what the station transmits. A generic star already has a two-byte unsigned varint ID, 132. The whole placement takes six bytes, including its opcode, position and scale. A generic star is a different entry from the map waypoint star.

### Measured drawing costs

Measured with the Python reference encoder, set 1, a 96 × 96 header, one drawing chunk, default CRCs, no compression, origin (0, 0), scale 1. Each inline drawing uses the exact body in `scribe.stdlib.STDLIB[id]`. A shared translation to centre either example would add the same cost to both.

| Artwork | Reference file | Inline file | Bytes saved per example |
|---|---:|---:|---:|
| Star (132) | 29 | 46 | 17 |
| Generic radio (131) | 29 | 46 | 17 |
| Tower (128) | 29 | 69 | 40 |

For the 26 starter examples, the published measurements average 236 bytes by reference versus 974 bytes expanded. The smallest example there, a minimal QSL, sends in 102 bytes by reference. Extra artwork and fields still count toward airtime. [Starter pack measurements](../../spec/starter/COSTS.md)

## Candidates for the first larger catalog

| Family | Proposed first comparison | What to verify |
|---|---|---|
| QSO and stationery | CQ, received/acknowledgement, signal report and business card. Try two themes per layout, an optional flag background and a user-added overlay. | Rebuild each base from existing instructions. Compare reference and expanded size and layout with long callsigns, modes and grid squares. Keep fixed artwork locked in the form. |
| Flags, common icons and station equipment | Country and territory flags, U.S. state flags, standard signs, generic handheld/mobile/base radios and selected model-specific front panels. Group and search by name, jurisdiction or model. | Record the source, revision and reuse rights for each design, especially branded artwork and official seals. Compare common placements against their inline vectors and check at card size. Keep names and geometry separately identifiable. |
| Links and exports | QRZ callsign, RadioReference, social profiles, YouTube, Wikipedia, Amazon, HRO, Mouser, Newark, McMaster-Carr, model repositories and manufacturer manuals with page targets. | Compare the literal URL to a registered prefix plus suffix on real examples. Round-trip escaped characters, query strings and page fragments. Store typed contact and event fields once, then export vCard or iCalendar locally. |
| Scripture | KJV and World English Bible edition, book, chapter and inclusive verse interval. | Pin the edition, source and hash and check territory-specific rights. Compare a single verse and a cross-chapter range to literal text. Decode with each edition offline and identify an unavailable edition explicitly. |
| Weather and public-information replies | Forecast, alerts, surface analysis, temperature isotherms, regional conditions and propagation. | Compare a short request/reply to a filled-in bulletin. Check connected contours, source time, alert boundary, location context and map-type defaults. Keep basemap detail on the receiver. The modem and any automatic Internet responder have independent lifecycles. |

For additions, report the ordinary encoded file size, the reference file size, the bytes a receiver installs, and the behaviour when the referenced version is absent. Keep common entries in short code ranges when the registered namespace permits it. Unsigned varints grow as IDs grow. An extended range outside a registered block requires an allocation. These candidates have no assigned IDs.

[Library definitions](../../spec/appendix-libraries.md) · [Registry](../../spec/registry.md) · [Dictionary inventory](../../spec/dictionaries/README.md) · [Manifest and hashes](../../spec/dictionaries/manifest.json)
