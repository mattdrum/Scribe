# WP2 field forms: presentation studies

![Four fictional SCRIBE field forms, dark and light](sample-sheet.png)

These are offline presentation studies, not official layouts, typed form records, assigned styles, or WP3 palette picks. The existing SCRIBE renderer draws every panel, hatch, path, and word from the linked native file. Calls and places are fictional; all four show an exercise warning. The message attribution is a sender statement, not proof of approval.

| Form / template catalog mapping | Dark source · .sbrd bytes · FM estimate · min contrast | Light source · .sbrd bytes · FM estimate · min contrast |
|---|---|---|
| General Message (§2.1 form 1, ICS 213 General Message; §2.7 form-thread) | [dark](ics213-dark.sbrd) · 565 B · 9.18 s · 7.18:1 | [light](ics213-light.sbrd) · 565 B · 9.18 s · 6.41:1 |
| Initial Assessment (§2.3 form 19, Damage Survey; §2.7 form-summary-card) | [dark](damage-dark.sbrd) · 569 B · 10.44 s · 7.18:1 | [light](damage-light.sbrd) · 569 B · 10.44 s · 6.26:1 |
| Station Arrival (§2.6 template 107, net-checkin-full; §2.7 NET compact path) | [dark](checkin-dark.sbrd) · 555 B · 9.18 s · 7.18:1 | [light](checkin-light.sbrd) · 555 B · 9.18 s · 6.36:1 |
| Spotter Report (§2.1 form 10, SKYWARN Spotter Report; G35/G44) | [dark](skywarn-dark.sbrd) · 543 B · 9.18 s · 7.18:1 | [light](skywarn-light.sbrd) · 543 B · 9.18 s · 6.47:1 |

The dated [QSL-polish sheets](qsl-polish/README.md) review refinements and
the newly visible route inset; the [WP1 resubmit sheets on #91](https://github.com/mattdrum/Scribe/pull/91)
are the written-approved catalog baseline, not a second polish deliverable.
Neither is the WP3 gallery. Refer to the [legacy-reader fallback preview](legacy-fallback.png)
for the proposal check, not as evidence that production can author v2.

Catalog mapping: [TEMPLATE_CATALOG_V1](../../research/TEMPLATE_CATALOG_V1.md). No new opcodes, slots, or form identifiers are encoded. These are full-art file sizes, not the byte cost of a typed-form response or a library reference.

Airtime: [SCRIBE §33](../../../spec/scribe-1.0.md#33-fm-bulletin-vhfuhf-acoustic-or-cabled), mode 16, 80 payload bytes per data frame, no callsign suffix or parity, two lead symbols. Application bytes = file bytes − 8 byte magic + one suffix-length byte. Seconds = (2 + 7 × ceil(application bytes / 80)) × 0.18. Station ID, retransmission, and QUILL timing are excluded. No RF or other transmit test was run.

Contrast: the generator composites each translucent plate, samples the resulting Cairo-rendered background, and compares its luminance to each authored opaque text role using WCAG contrast (4.5:1 minimum). Decorative gradient and hatch are not behind text. Exact sampled RGB values, ratios, file hashes, and frame counts are in [measurements.json](measurements.json). This checks these eight studies, not certification of all future styles.

Regenerate with `PYTHONPATH=scribe python docs/review/wp2/build_sheet.py`.
