# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K2XYZ stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 851 | 276 | 63 | 68% |
| `classic-p` | 971 | 276 | 63 | 72% |
| `classic-l-multi` | 954 | 335 | 123 | 65% |
| `classic-l-nomap` | 811 | 158 | 63 | 81% |
| `minimal-l` | 465 | 88 | 63 | 82% |
| `minimal-p` | 499 | 88 | 63 | 83% |
| `contest-l` | 834 | 274 | 178 | 68% |
| `contest-p` | 727 | 248 | 193 | 66% |
| `pota-l` | 1284 | 237 | 79 | 82% |
| `pota-p` | 1074 | 199 | 79 | 82% |
| `pota-l-multi` | 1387 | 297 | 139 | 79% |
| `sota-l` | 1380 | 292 | 79 | 79% |
| `sota-p` | 1173 | 254 | 79 | 79% |
| `dx-l` | 1349 | 210 | 81 | 85% |
| `dx-p` | 1137 | 173 | 81 | 85% |
| `dx-l-multi` | 1418 | 255 | 126 | 83% |
| `sat-l` | 975 | 184 | 89 | 82% |
| `sat-p` | 912 | 142 | 89 | 85% |
| `holiday-l` | 1045 | 112 | 87 | 90% |
| `holiday-p` | 1016 | 112 | 87 | 89% |
| `swl-l` | 600 | 163 | 68 | 73% |
| `swl-p` | 563 | 121 | 68 | 79% |
| `ft8-l` | 844 | 235 | 139 | 73% |
| `ft8-p` | 940 | 251 | 155 | 74% |
| `eyeball-l` | 872 | 186 | 119 | 79% |
| `eyeball-p` | 770 | 186 | 119 | 76% |

Average over 26 templates: filled-in 955 B, by reference 205 B (79% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 884 | 626-1084 | 206 | 1 |
| Modern flat | 2 | 715 | 465-913 | 206 | 1 |
| Dark | 3 | 784 | 532-980 | 206 | 1 |
| High contrast (accessible) | 4 | 704 | 457-896 | 206 | 1 |
| Retro 70s | 5 | 795 | 545-994 | 206 | 1 |
| Military / tactical | 6 | 851 | 592-1050 | 206 | 1 |
| Nautical | 7 | 1290 | 971-1563 | 206 | 1 |
| Holiday: Christmas | 8 | 1223 | 970-1426 | 206 | 1 |
| Holiday: winter ice | 9 | 952 | 699-1147 | 206 | 1 |
| Minimal mono | 10 | 653 | 420-853 | 206 | 1 |
| Print-friendly B&W | 11 | 656 | 411-847 | 203 | 1 |
| Blueprint | 12 | 846 | 597-1036 | 206 | 1 |
| Sunset gradient | 13 | 864 | 611-1065 | 206 | 1 |
| Park / field | 14 | 1122 | 805-1387 | 206 | 1 |

## Overrides

`classic-l` by reference: default theme 276 B; with one accent override 281 B (+5); theme 3 + accent + head override 286 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
