# Parked early WP1 studies

Historical sketches only. The [S1 resubmission](../resubmit/README.md) supersedes this layout test and its exploratory swatches. Do not use this page as a shipped theme definition.

![Four native palette-policy examples](sample-sheet.png)

Research-only layouts rendered from the linked sources. No registry IDs, synthetic screenshot, or production palette picker. This sheet illustrates the three policies; the swatches below include **every proposed palette pair**, not only the ones in these four layouts.

Airtime is the §33 FM mode 16 estimate (80 bytes/frame, two lead symbols, no parity or suffix, excludes station ID). File bytes minus 8 plus one suffix-length byte enter the frame count. No TX, not a QUILL estimate.

| Family / policy / palette | Dark source · file · FM | Light source · file · FM |
|---|---|---|
| QSL-R2-01 Tropical / Island / curated / lagoon | [dark](island-dark.sbrd) · 266 B · 5.40 s | [light](island-light.sbrd) · 266 B · 5.40 s |
| QSL-R2-02 Mountains / Summit / curated / summit | [dark](summit-dark.sbrd) · 241 B · 4.14 s | [light](summit-light.sbrd) · 241 B · 4.14 s |
| QSL-R2-10 Vintage QSL / fixed / letterpress | [dark](vintage-dark.sbrd) · 219 B · 4.14 s | [light](vintage-light.sbrd) · 219 B · 4.14 s |
| QSL-R2-11 Minimal / Modern / any / clean | [dark](modern-dark.sbrd) · 211 B · 4.14 s | [light](modern-light.sbrd) · 211 B · 4.14 s |

## Contrast evidence

![All 13 palette pairs](swatches.png)

Each minimum is from all six text/accent/secondary × canvas/surface combinations in that appearance; each of those foreground/background combinations also exceeds the 3:1 non-text threshold. The canvas/surface fills alone are not relied on to identify controls. Arbitrary artwork and all future generator placements still need per-style composited tests.

| Palette | Dark minimum | Light minimum |
|---|---:|---:|
| lagoon | 7.48:1 | 5.67:1 |
| sunset | 7.51:1 | 6.49:1 |
| palm | 8.58:1 | 5.95:1 |
| summit | 7.89:1 | 6.72:1 |
| forest | 8.01:1 | 6.67:1 |
| beacon | 7.31:1 | 6.06:1 |
| polar | 8.40:1 | 6.30:1 |
| observatory | 7.91:1 | 6.69:1 |
| camp | 7.82:1 | 5.77:1 |
| canyon | 7.72:1 | 5.60:1 |
| orbital | 8.65:1 | 6.30:1 |
| letterpress | 7.18:1 | 6.04:1 |
| clean | 8.49:1 | 6.38:1 |
