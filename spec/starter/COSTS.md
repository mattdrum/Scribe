# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K2XYZ stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 724 | 266 | 61 | 64% |
| `classic-p` | 792 | 267 | 62 | 67% |
| `classic-l-multi` | 778 | 321 | 117 | 59% |
| `classic-l-nomap` | 675 | 144 | 61 | 79% |
| `minimal-l` | 400 | 76 | 61 | 81% |
| `minimal-p` | 435 | 76 | 61 | 83% |
| `contest-l` | 642 | 240 | 156 | 63% |
| `contest-p` | 550 | 216 | 171 | 61% |
| `pota-l` | 839 | 294 | 85 | 65% |
| `pota-p` | 796 | 256 | 85 | 68% |
| `pota-l-multi` | 890 | 351 | 142 | 61% |
| `sota-l` | 856 | 286 | 78 | 67% |
| `sota-p` | 815 | 249 | 78 | 70% |
| `dx-l` | 781 | 267 | 85 | 66% |
| `dx-p` | 738 | 230 | 85 | 69% |
| `dx-l-multi` | 825 | 307 | 125 | 63% |
| `sat-l` | 763 | 170 | 87 | 78% |
| `sat-p` | 713 | 130 | 87 | 82% |
| `holiday-l` | 723 | 79 | 64 | 90% |
| `holiday-p` | 699 | 79 | 64 | 89% |
| `swl-l` | 553 | 147 | 64 | 74% |
| `swl-p` | 511 | 107 | 64 | 80% |
| `ft8-l` | 670 | 198 | 115 | 71% |
| `ft8-p` | 731 | 215 | 131 | 71% |
| `eyeball-l` | 589 | 141 | 86 | 77% |
| `eyeball-p` | 536 | 141 | 86 | 74% |

Average over 26 templates: filled-in 693 B, by reference 202 B (71% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 723 | 527-927 | 202 | 1 |
| Modern flat | 2 | 599 | 400-799 | 202 | 1 |
| Dark | 3 | 651 | 455-848 | 202 | 1 |
| High contrast (accessible) | 4 | 590 | 391-786 | 202 | 1 |
| Retro 70s | 5 | 654 | 462-854 | 202 | 1 |
| Military / tactical | 6 | 702 | 505-906 | 203 | 1 |
| Nautical | 7 | 731 | 536-938 | 202 | 1 |
| Holiday: Christmas | 8 | 895 | 699-1100 | 202 | 1 |
| Holiday: winter ice | 9 | 748 | 558-952 | 203 | 1 |
| Minimal mono | 10 | 569 | 374-773 | 203 | 1 |
| Print-friendly B&W | 11 | 565 | 374-759 | 200 | 1 |
| Blueprint | 12 | 688 | 499-883 | 202 | 1 |
| Sunset gradient | 13 | 713 | 519-911 | 203 | 1 |
| Park / field | 14 | 689 | 495-890 | 202 | 1 |

## Overrides

`classic-l` by reference: default theme 266 B; with one accent override 271 B (+5); theme 3 + accent + head override 276 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
