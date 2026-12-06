# Benchmark: 24 SCRIBE card-generation requests

Classes: **A** graphically rich (8), **B** automation/templates/forms (8), **C** interactive/editable/stateful (8).
Adversarial: A8, B7, C7 (dense / tiny budget) and B8, C8 (ambiguous wording) — 5 total.

Data rules (hard): callsigns only K2XYZ, WA4XAB, KA0XTT, W1QTH; names Alex/Jordan/Riley/Sam;
no N0SIM–N3SIM, N4SOS, KN4ABC, N1VEC, Cameron, Redford, Chuckey, EM86 or coordinates inside EM86.
Map areas: Pacific Northwest (≈47.5°N 122.3°W) and Great Lakes (≈44.0°N 87.5°W).

Scoring per card (each round): valid = `scribe info` prints OK; bytes = file form; visual 0–5 vs the
checklist below; legible at small size (rendered again at ~320 px wide); data correct against this spec.
Stop condition: visual ≥4 AND valid AND two consecutive rounds <3% smaller, or round 6.

## Class A — graphically rich

- **A1** QSL card for a 2 m FM contact K2XYZ ↔ WA4XAB (Alex), 2026-12-05 18:30Z, RST 59/59, grid CN87.
  Checklist: callsigns prominent; date/time/band/mode/RST all present and correct; clean layout, no overlap.
- **A2** Simple map: 3 waypoints (base, repeater, parking) + route line through them, PNW area, scale bar + north arrow.
  Checklist: 3 labelled pins at plausible relative positions; polyline connects them in order; furniture present; no basemap data sent.
- **A3** Antenna schematic: 2-el Yagi feedline circuit — dipole elements, gamma match (resistor+cap), coax to connector, ground. Library-9 parts with refdes and values.
  Checklist: recognisable as a feedline network; parts have labels/values; wires connect pins sensibly; no dangling pins.
- **A4** Propagation chart: line chart of monthly solar flux (30 points) + grid, title, axis labels.
  Checklist: smooth line through plausible SFI values (65–210); grid on; title/labels legible; data monotone-plausible.
- **A5** Dimensioned part drawing: L-bracket outline with 4 linear dims, 1 radius dim, note + PARAM table (material, weight).
  Checklist: bracket shape correct; dims labelled with values+units and don't collide; param table present.
- **A6** 3D enclosure sketch: extruded box with a rectangular cutout, isometric-ish camera, shaded.
  Checklist: reads as a 3D box (not flat); cutout visible; shading gives depth.
- **A7** SOTA activation card: map overlay — summit waypoint + base waypoint + route between, grid square label, equipment list in side box.
  Checklist: two marks + connecting line on map; summit/base labelled; equipment lines legible (rig/ant/power).
- **A8** *(adversarial, dense)* Field-day station map: area polygon with search-sector grid, 6 waypoints incl. antenna field, range rings, route, legend, scale bar, north arrow, declination diagram + equipment list — one card.
  Checklist: every named element present and non-overlapping; still readable at native size; valid.

## Class B — automation (data-driven fills)

- **B1** Net check-in form auto-filled from a CSV of 5 stations (call, name, grid, RST). Script reads `b1_data.csv`.
  Checklist: table has exactly the 5 rows from the CSV; header row; no invented data.
- **B2** ICS-206 incident status report as a form record (ext 68): incident number/name/type/date + 3 resource lines. Typed fields where they render back exactly.
  Checklist: `scribe info` OK; dump shows ext-68 x-chunk with typed date/time/enum values, not all-text.
- **B3** SKYWARN spotter report (form record): event type, location (place token), time, description text via lexicon.
  Checklist: form drawn from schema; description text present verbatim; weather/place tokens used where shorter (lossless).
- **B4** Field-day QSO log generated from CSV (10 contacts: call, band, mode, RST s/r, UTC): drawn table with totals row.
  Checklist: 10 rows match CSV exactly; totals computed correctly by the script; banded layout legible.
- **B5** ICS-213 traffic message as form record + lexicon phrase-book text for the body (ARL-style welfare text).
  Checklist: precedence/origin/destination fields typed; body decodes to exact intended wording; whole file < 400 B.
- **B6** Home-station equipment card (ext 65 in a layout box): rig, antenna, tower, feedline, power — dictionary codes with attributes (power_w, height_dm, bands).
  Checklist: 5 items resolve to names; attributes shown (e.g. "100 W", "12 m high"); box laid out on canvas.
- **B7** *(adversarial, tiny budget)* Same ICS-206 content as B2 but the whole FILE must be ≤ 150 bytes (file form). Achieve via form record + robust compression; report exact size.
  Checklist: valid; ≤150 B file form; all B2 fields still present in dump.
- **B8** *(adversarial, ambiguous)* "Make a log card for the net." — no other detail given. Generator must pick a defensible interpretation (net check-in table), state its assumptions on the card or in notes, and stay valid.
  Checklist: reasonable net-log reading; assumptions documented; valid; not empty/garbage.

## Class C — interactive / editable / stateful (V1-supported only)

- **C1** Editable QSL by reference: TPLREF (ext 67) classic template, default theme, slots pre-filled for K2XYZ↔WA4XAB so the editor can edit them.
  Checklist: `scribe info` OK; dump shows ext-67 x-chunk with keyed slots; expands to a full QSL card in a pack-holding receiver (render via templates.fill parity check).
- **C2** Editable contact form: T/F template+fields pair — blank "contact log" card, 4 editable text fields (call/name/grid/time) drawn as labelled blanks.
  Checklist: T chunk + F chunk with matching tid/crc; field labels visible; values empty or placeholder-free per spec (absent slot → empty string).
- **C3** ICS-214 communications log form record: 4 rows, typed time/enum/text fields — editable in the editor.
  Checklist: ext-68 chunk with table value (presence masks); times render HHMM; valid.
- **C4** Clickable card: station info + `link` ops over two regions opening URIs (club page, QR page) + a drawn QR code of the file.
  Checklist: link rects placed over visible elements; QR decodes back to the same .sbrd (`scribe qr-decode` round trip).
- **C5** Multi-page stateful doc: page 1 QSL card, page 2 map with animation (rotating beacon sweep), page 3 equipment list.
  Checklist: 3 pages render separately (`--page N`); animation chunk present and valid; each page self-consistent.
- **C6** SOTA by reference + dynamic region: TPLREF sota template, then a map chunk after it (palette slot ≥48) with summit+base marks — editable summit slot.
  Checklist: ext-67 first, map ops after; renders as full card in pack-holding receiver; valid.
- **C7** *(adversarial, dense)* "Interactive field-day scoreboard": scores table for 4 stations + links + QR on one small canvas (≤ 500 B file form target).
  Checklist: ≤500 B or explain why not; table+links+QR all present; valid.
- **C8** *(adversarial, ambiguous)* "Make something stateful." — no detail. Generator must map to a V1-supported notion (animation A-chunk or editable fields), justify the choice in notes, and keep it small and valid.
  Checklist: defensible interpretation documented; animation/fields actually present in dump; valid.
