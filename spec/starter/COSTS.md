# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K2XYZ stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 852 | 279 | 66 | 68% |
| `classic-p` | 971 | 279 | 66 | 72% |
| `classic-l-multi` | 955 | 338 | 126 | 65% |
| `classic-l-nomap` | 812 | 161 | 66 | 81% |
| `minimal-l` | 465 | 91 | 66 | 81% |
| `minimal-p` | 499 | 91 | 66 | 82% |
| `contest-l` | 835 | 278 | 182 | 67% |
| `contest-p` | 727 | 252 | 197 | 66% |
| `pota-l` | 1349 | 305 | 88 | 78% |
| `pota-p` | 1138 | 266 | 88 | 77% |
| `pota-l-multi` | 1452 | 366 | 149 | 75% |
| `sota-l` | 1386 | 297 | 81 | 79% |
| `sota-p` | 1178 | 259 | 81 | 79% |
| `dx-l` | 1419 | 278 | 88 | 81% |
| `dx-p` | 1200 | 240 | 88 | 80% |
| `dx-l-multi` | 1488 | 323 | 132 | 79% |
| `sat-l` | 976 | 185 | 90 | 82% |
| `sat-p` | 912 | 143 | 90 | 85% |
| `holiday-l` | 1043 | 115 | 90 | 89% |
| `holiday-p` | 1014 | 115 | 90 | 89% |
| `swl-l` | 600 | 165 | 70 | 73% |
| `swl-p` | 562 | 123 | 70 | 79% |
| `ft8-l` | 846 | 241 | 145 | 72% |
| `ft8-p` | 940 | 255 | 159 | 73% |
| `eyeball-l` | 872 | 188 | 121 | 79% |
| `eyeball-p` | 769 | 188 | 121 | 76% |

Average over 26 templates: filled-in 971 B, by reference 223 B (77% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 901 | 626-1149 | 224 | 1 |
| Modern flat | 2 | 731 | 465-978 | 224 | 1 |
| Dark | 3 | 800 | 532-1045 | 224 | 1 |
| High contrast (accessible) | 4 | 720 | 457-961 | 224 | 1 |
| Retro 70s | 5 | 811 | 545-1054 | 224 | 1 |
| Military / tactical | 6 | 867 | 592-1115 | 224 | 1 |
| Nautical | 7 | 1305 | 971-1623 | 224 | 1 |
| Holiday: Christmas | 8 | 1238 | 970-1486 | 224 | 1 |
| Holiday: winter ice | 9 | 968 | 699-1207 | 224 | 1 |
| Minimal mono | 10 | 669 | 420-918 | 224 | 1 |
| Print-friendly B&W | 11 | 671 | 411-907 | 221 | 1 |
| Blueprint | 12 | 863 | 597-1101 | 224 | 1 |
| Sunset gradient | 13 | 881 | 611-1130 | 224 | 1 |
| Park / field | 14 | 1139 | 805-1452 | 224 | 1 |

## Overrides

`classic-l` by reference: default theme 279 B; with one accent override 284 B (+5); theme 3 + accent + head override 289 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
