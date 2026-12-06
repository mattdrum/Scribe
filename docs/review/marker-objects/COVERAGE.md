# Registry coverage and reuse rights

Snapshot **proposal.1** contains **241** candidate glyphs. A key such as `wp.repeater` is stable within this review. The `draft_value` column illustrates the budget and lookup scheme. These values occupy a proposed object-glyph namespace separate from USE and SCHEM. Numbers in that column have no V1 assignment. [Registry CSV](registry.csv) · [Equivalent JSON](registry.json)

| Source or use case | Coverage in proposal.1 | Limit or decision |
|---|---|---|
| Issued SCRIBE waypoints | All 49 indices 0–48 retain their subjects, fallback USE IDs 512–560 and GPX identities. | Existing documents keep the issued lookup. The next-generation glyph may have a finer distinction than its fallback. |
| APRS primary and alternate | All 94 printable positions in each table have an explicit disposition. Of 188 positions, 35 map to an issued-equivalent identity, 111 have a dedicated candidate, 38 are available/reserved entries and four are stream-control positions. | Preserve the incoming table byte, code and significant overlay when exporting. Available and non-geographic positions get no invented map meaning. The obsolete numbered circle remains distinguishable. The overlay catalogue is open-ended. Base-table coverage is complete; dedicated depictions of all overlay combinations are outside this snapshot. [188-position crosswalk](aprs-crosswalk.csv) · [Master tables](https://www.aprs.org/symbols/symbolsX.txt) · [Overlay updates](https://www.aprs.org/symbols/symbols-new.txt) |
| NAPSG / DHS — urban search and rescue | 19 of 25 USAR standard subjects. Includes four levels of structure damage, detected/confirmed victims, shelter in place, evacuation, rescue and targeted search. | Resource-specific search progress and damage stay machine-readable even when too small to identify visually. |
| NAPSG / DHS — SAR and incident command | Nine of 82 emergency-response resources, nine of 30 incident-intelligence subjects, 16 of 72 incident resources. Includes canine and swiftwater teams, initial planning point, repeaters, command post, EOC, base, camp, helibase, staging, triage and supply points. | Remaining resource types and NIMS position codes need a later standards review. |
| NAPSG / FEMA — hazards, alerts, and EmComm | All 12 natural hazards, nine of 49 public alerts/warnings, four of 12 communications lifeline entries. Includes flood warning versus watch, evacuation, hazardous materials, dispatch, warnings infrastructure and responder communications. | The source catalogue has 1,019 entries. These seven sections contribute **78 exact code cross-references**, including three existing SCRIBE equivalents. The rest of the catalogue is outside this decision. [Code-by-code coverage](incident-crosswalk.csv) · [Pinned source catalogue](https://github.com/NAPSG/DHS-Symbol-Server/blob/dac5cfbe5386a510f1126498d6f02b694106d005/dhs-symbol/assets/symbol-map-simple.json) · [FEMA public-alert framework](https://www.fema.gov/sites/default/files/documents/fema_tip-36-symbology.pdf) |
| General POIs | Fuel, water, shelter, hospital and first aid, parking, summit, park (alternate semicolon), trailhead, lodging and food. | A medical facility, an aid station and the legacy first-aid cross have separate identities. |
| Amateur radio | Repeater, digipeater, iGate, beacon, net control, park and summit activation, Field Day, fixed and mobile satellite ground station. | Generic iGate `I&` and Field Day `F;` retain the overlay byte. A receiver can show a generic glyph for a more specific unfamiliar overlay while retaining its code and all its fields. |
| MIL-STD-2525 / APP-6 | Borrows the separation of frame, fill, interior glyph and modifiers. Explicit cooperating, neutral and unidentified affiliations have frame examples. | The compact civic catalog does not implement either standard's SIDC vocabulary. Never infer affiliation from a sender callsign, station type, color or receiver flavor. |

### Interoperability details

The two-character APRS code is case-sensitive and includes the table. SCRIBE's existing primary-style mnemonic for stock antenna 538 is `/r`; the APRS table uses `/r` for a repeater. Issued repeater 541 has the legacy mnemonic `/n`; APRS `/n` is a packet node. Issued shelter 534 has a legacy `/z` mnemonic; the APRS master places shelter in the alternate table. Issued triangle 515 is a generic shape; primary backslash describes a direction-finding station. Read old WPT indices via §15.4 and an APRS packet via its external table. Mapping solely by character loses meaning. For WPT → APRS export prefer an explicit original APRS record or exact cross-reference; decline an invented mapping. [Issued conventions](../../../spec/scribe-1.0.md#154-symbol-library-10-map-symbols-v1) · [Primary and alternate mappings](aprs-crosswalk.csv)

### Proposed allocation blocks

| Logical glyph range | Intended use |
|---|---|
| 0–48, 49–127 | Issued waypoint equivalents, then room for future V1-compatible geographic identities. |
| 128–221, 222–255 | APRS primary candidate slot = 128 + ASCII − 33, then expansion. Slots corresponding to an alias, control or unassigned character stay vacant. |
| 256–349, 350–511 | APRS alternate candidate slot = 256 + ASCII − 33, then future overlay-specific identities. |
| 512–575 | Urban search, damage and victim observations. |
| 576–639 | SAR response teams and resources. |
| 640–703 | Incident intelligence and EmComm operations. |
| 704–767 | ICS facilities and incident resources. |
| 768–831 | Natural hazards. |
| 832–863, 864–927 | Communications lifelines, then public alerts and warnings. |
| 928–1023, 1024–1151 | Incident expansion, then general POIs. |
| 1152–1279, 1280 onward | Ham operating sites and equipment, then future review. |

After approval, add rows only through the project registry authority. Persist the registry revision with a local decoded observation. Never reallocate an issued meaning, including an alias. Recognition and source licence review precede a release snapshot. Separate mappings for APRS table controls let streams round-trip without consuming a visible glyph.

### Reuse decisions

| Source | Copy, adapt or cross-reference |
|---|---|
| APRS Working Group / TAPR | Cross-reference protocol codes and meanings. APRS101 permits noncommercial copies of the document with its notices. This is insufficient to redistribute a third-party icon atlas in a general library. The review uses independently drawn or separately licensed glyphs. [APRS101, copyright page and Appendix 2](https://www.aprs.org/doc/APRS101.PDF) |
| NAPSG Foundation standardized incident symbols | May copy and adapt under CC BY 4.0, including commercial use, with attribution, licence link and indication of changes. This preview cross-references catalogue codes and builds its own interiors. Preserve item-specific exclusions if adding actual source images later. [NAPSG terms](https://www.napsgfoundation.org/symbology) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| FEMA IPAWS | Cross-reference alert concepts and the NAPSG framework. US federal employee works have a US public-domain rule; a FEMA-hosted or contractor-produced illustration requires its own provenance and grant. No FEMA seal or artwork is copied. [FEMA framework](https://www.fema.gov/sites/default/files/documents/fema_tip-36-symbology.pdf) · [17 USC §105](https://www.copyright.gov/title17/92chap1.html#105) |
| MIL-STD-2525 and NATO APP-6 | Reference the construction principles. Public release of a specification does not license every vendor's vector library. No SIDC artwork, NATO emblem or third-party fonts are reproduced. Check asset-specific rights before a later adaptation. NATO's content terms restrict some third-party uses. [DLA ASSIST record](https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=114934) · [APP-6 record](https://quicksearch.dla.mil/qsDocDetails.aspx?ident_number=97629) · [NATO terms](https://www.nato.int/en/about-us/official-texts-and-resources/use-of-nato-content-and-brand) |
| Operating programs and protected marks | Program names are cross-references. Park, summit and Field Day art use original concepts without official logos. POTA grants permission for specific promotional uses; SOTA's logo guidance is conditional. No NPS Arrowhead is bundled. The generic first-aid interior uses the named aid role. An APRS code or library ID confers no right to adopt a protected emblem. [POTA resources](https://docs.pota.app/docs/resources_docs.html) · [SOTA FAQ](https://www.sota.org.uk/Joining-In/FAQs) · [ICRC emblem rules](https://www.icrc.org/en/copyright-and-terms-use) |
| SCRIBE and Lucide | Project geometry comes from the #101 layer masters. Lucide 0.468.0 geometry can be copied and adapted under ISC with MIT-covered Feather portions. Each row records its art licence. Source standards and the artwork licence are distinct. Attribution and full permission notices are on About. [Lucide release](https://github.com/lucide-icons/lucide/tree/0.468.0) · [About](../../../web/licenses.html) |

The map, transmitted fields and contact sheets contain no credits.
