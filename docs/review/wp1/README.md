# WP1 sample sheet

![Four WP1 styles in dark and light](sample-sheet.png)

Offline design studies, not assigned styles or conformance goldens. Each image is rendered from its linked editable SCRIBE file. No unapproved IDs, production integration, or transmission. SSTV is a still vector picture at 320×256 aspect, not audio; the station card is a compact layout study.

FM airtime estimate: SCRIBE §33 mode 16, no suffix or parity, 2-symbol lead-in; 80 bytes per frame. Count the file minus its 8-byte magic plus the one-byte suffix length. Seconds = (2 + 7 × frames) × 0.18, excluding station ID. Not QUILL airtime.

| Catalog entry | Dark source / file bytes / FM estimate | Light source / file bytes / FM estimate |
|---|---|---|
| QSL-N01 / bureau-std-L | [dark](bureau-dark.sbrd) · 257 B · 5.40 s | [light](bureau-light.sbrd) · 257 B · 5.40 s |
| QSL-N42 / sstv-qsl | [dark](sstv-dark.sbrd) · 267 B · 5.40 s | [light](sstv-light.sbrd) · 267 B · 5.40 s |
| STATION / station-compact / G42 | [dark](station-dark.sbrd) · 237 B · 4.14 s | [light](station-light.sbrd) · 237 B · 4.14 s |
| Template 104 / NET schedule-board-L / G42 | [dark](schedule-dark.sbrd) · 323 B · 5.40 s | [light](schedule-light.sbrd) · 323 B · 5.40 s |

## Dec 5 palette addendum

See the [second checkpoint sheet](palette/README.md) for four more native
studies, covering all three palette policies. It includes rendered swatches
and dark/light contrast data for all 13 draft palette pairs.
