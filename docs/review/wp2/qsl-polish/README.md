# WP2 polish: five starter-theme QSL studies

![Classic Parchment, Summit, Island and Vintage in dark and light](qsl-sheet.png)

![PCB Traces and PCB Assembly in two themes, dark and light](pcb-sheet.png)

Review this sheet for WP2 polish; [#91](https://github.com/mattdrum/Scribe/pull/91) holds the WP1 resubmission baseline and its coverage/stub inventory, not a second copy to approve. Neither sheet is the WP3 curation gallery. The map credit still painted by this baseline renderer is being removed in a separate renderer-only review.

Editable native SCRIBE full-art studies using existing draw ops. The Classic Parchment control refills the existing classic-l layout with fictional data. Light uses exact starter colors; dark is an explicit local comparison override, not a change to starter theme 1. The original checked-in classic-l Parchment file is 855 B.

FM estimate: mode 16, 80 application bytes/frame, two lead symbols, no suffix or parity: (2 + 7 × ceil((file bytes − 7)/80)) × 0.18 s. Excludes station ID and retries. These are filled-in files, not by-reference sizes, a QUILL estimate, or a TX test.

The Classic, Summit and Island route insets show the great-circle path between the centers of fictional station locators EM73aa and FN42aa. The backdrop uses the receiver's existing land layer and graticule; it does not transmit imagery or promise national boundaries. No new wire format, registry entry, or style ID is introduced.

| Catalog / study | Dark source · B · FM s · measured contrast | Light source · B · FM s · measured contrast |
|---|---|---|
| QSL-01 Classic Parchment / starter control | [dark](parchment-dark.sbrd) · 799 B · 12.96 s · legacy control | [light](parchment-light.sbrd) · 828 B · 14.22 s · legacy control |
| QSL-R2-02 Summit / snowline and mast | [dark](summit-dark.sbrd) · 1080 B · 18.00 s · 7.89:1 | [light](summit-light.sbrd) · 1085 B · 18.00 s · 6.72:1 |
| QSL-R2-01 Island / palm and reef | [dark](island-dark.sbrd) · 1726 B · 28.08 s · 7.48:1 | [light](island-light.sbrd) · 1735 B · 28.08 s · 5.67:1 |
| QSL-R2-10 Vintage / letterpress | [dark](vintage-dark.sbrd) · 866 B · 14.22 s · 7.18:1 | [light](vintage-light.sbrd) · 911 B · 15.48 s · 5.43:1 |
| QSL-R2-12 PCB Traces / green ENIG | [dark](traces-green-dark.sbrd) · 1432 B · 23.04 s · 8.59:1 | [light](traces-green-light.sbrd) · 1444 B · 23.04 s · 6.24:1 |
| QSL-R2-12 PCB Traces / blue HASL | [dark](traces-blue-dark.sbrd) · 1432 B · 23.04 s · 8.24:1 | [light](traces-blue-light.sbrd) · 1432 B · 23.04 s · 6.32:1 |
| QSL-R2-13 PCB Assembly / green ENIG | [dark](assembly-green-dark.sbrd) · 1835 B · 29.34 s · 8.59:1 | [light](assembly-green-light.sbrd) · 1863 B · 30.60 s · 6.24:1 |
| QSL-R2-13 PCB Assembly / blue HASL | [dark](assembly-blue-dark.sbrd) · 1835 B · 29.34 s · 8.24:1 | [light](assembly-blue-light.sbrd) · 1835 B · 29.34 s · 6.32:1 |

### Contrast: all candidates, both appearances

Table: lowest of seven starter-role checks per candidate and appearance. The five new layouts also check the worst painted background pixel beneath each measured essential text box, not only the nominal palette. The eleven extra curated layout/theme pairs also pass in both appearances without exporting additional cards. PCB silkscreen details are illustrative and carry no required field. Variable-length corpus tests and Python/WASM appearance parity are WP3 qualification work.

| Proposed theme | Inherits existing starter treatment | Dark min | Light min |
|---|---|---:|---:|
| lagoon | nautical | 7.48:1 | 5.67:1 |
| palm | park | 8.58:1 | 5.95:1 |
| summit | park | 7.89:1 | 6.72:1 |
| forest | park | 8.01:1 | 6.67:1 |
| beacon | nautical | 7.31:1 | 6.06:1 |
| polar | winter | 8.40:1 | 6.30:1 |
| observatory | dark | 7.91:1 | 6.69:1 |
| camp | tactical | 7.82:1 | 5.77:1 |
| canyon | retro | 7.72:1 | 5.60:1 |
| orbital | blueprint | 8.65:1 | 6.30:1 |
| letterpress | parchment | 7.18:1 | 5.43:1 |
| clean | modern | 8.49:1 | 6.38:1 |
| pcb-green-enig | blueprint | 8.59:1 | 6.24:1 |
| pcb-purple-enig | blueprint | 8.96:1 | 6.47:1 |
| pcb-black-enig | blueprint | 9.48:1 | 5.78:1 |
| pcb-blue-hasl | blueprint | 8.24:1 | 6.32:1 |
| pcb-red | blueprint | 8.21:1 | 6.81:1 |
| pcb-white-silk | blueprint | 7.92:1 | 6.30:1 |
| island-sunset | sunset | 7.51:1 | 6.49:1 |

[Twelve-role candidates](theme-candidates.json) · [Measured text boxes and sizes](measurements.json). Rebuild: `PYTHONPATH=scribe python docs/review/wp2/qsl-polish/build.py`. Earlier Minimal and other family studies remain parked, not part of this polish pass.
