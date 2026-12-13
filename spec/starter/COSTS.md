# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K2XYZ stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 724 | 271 | 66 | 63% |
| `classic-p` | 792 | 271 | 66 | 66% |
| `classic-l-multi` | 778 | 330 | 126 | 58% |
| `classic-l-nomap` | 675 | 157 | 66 | 77% |
| `minimal-l` | 400 | 89 | 66 | 78% |
| `minimal-p` | 435 | 89 | 66 | 80% |
| `contest-l` | 642 | 274 | 182 | 58% |
| `contest-p` | 550 | 250 | 197 | 55% |
| `pota-l` | 839 | 297 | 88 | 65% |
| `pota-p` | 796 | 259 | 88 | 68% |
| `pota-l-multi` | 890 | 358 | 149 | 60% |
| `sota-l` | 856 | 289 | 81 | 67% |
| `sota-p` | 815 | 252 | 81 | 70% |
| `dx-l` | 781 | 270 | 88 | 66% |
| `dx-p` | 738 | 233 | 88 | 69% |
| `dx-l-multi` | 825 | 315 | 132 | 62% |
| `sat-l` | 763 | 181 | 90 | 77% |
| `sat-p` | 713 | 141 | 90 | 81% |
| `holiday-l` | 723 | 113 | 90 | 85% |
| `holiday-p` | 699 | 113 | 90 | 84% |
| `swl-l` | 553 | 161 | 70 | 71% |
| `swl-p` | 511 | 121 | 70 | 77% |
| `ft8-l` | 670 | 237 | 145 | 65% |
| `ft8-p` | 731 | 251 | 159 | 66% |
| `eyeball-l` | 589 | 184 | 121 | 69% |
| `eyeball-p` | 536 | 184 | 121 | 66% |

Average over 26 templates: filled-in 693 B, by reference 218 B (69% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 723 | 527-927 | 219 | 1 |
| Modern flat | 2 | 599 | 400-799 | 219 | 1 |
| Dark | 3 | 651 | 455-848 | 219 | 1 |
| High contrast (accessible) | 4 | 590 | 391-786 | 219 | 1 |
| Retro 70s | 5 | 654 | 462-854 | 219 | 1 |
| Military / tactical | 6 | 702 | 505-906 | 219 | 1 |
| Nautical | 7 | 731 | 536-938 | 219 | 1 |
| Holiday: Christmas | 8 | 895 | 699-1100 | 219 | 1 |
| Holiday: winter ice | 9 | 748 | 558-952 | 219 | 1 |
| Minimal mono | 10 | 569 | 374-773 | 219 | 1 |
| Print-friendly B&W | 11 | 565 | 374-759 | 217 | 1 |
| Blueprint | 12 | 688 | 499-883 | 219 | 1 |
| Sunset gradient | 13 | 713 | 519-911 | 219 | 1 |
| Park / field | 14 | 689 | 495-890 | 219 | 1 |

## Overrides

`classic-l` by reference: default theme 271 B; with one accent override 276 B (+5); theme 3 + accent + head override 281 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
