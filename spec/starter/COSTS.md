# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K4XYZ stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 858 | 285 | 68 | 67% |
| `classic-p` | 976 | 285 | 68 | 71% |
| `classic-l-multi` | 961 | 345 | 128 | 65% |
| `classic-l-nomap` | 815 | 164 | 68 | 80% |
| `minimal-l` | 464 | 93 | 68 | 80% |
| `minimal-p` | 497 | 93 | 68 | 82% |
| `contest-l` | 838 | 281 | 184 | 67% |
| `contest-p` | 726 | 254 | 199 | 66% |
| `pota-l` | 1349 | 305 | 90 | 78% |
| `pota-p` | 1134 | 265 | 90 | 77% |
| `pota-l-multi` | 1452 | 366 | 151 | 75% |
| `sota-l` | 1386 | 297 | 83 | 79% |
| `sota-p` | 1174 | 258 | 83 | 79% |
| `dx-l` | 1422 | 281 | 90 | 81% |
| `dx-p` | 1199 | 242 | 90 | 80% |
| `dx-l-multi` | 1491 | 326 | 134 | 79% |
| `sat-l` | 979 | 188 | 92 | 81% |
| `sat-p` | 911 | 145 | 92 | 85% |
| `holiday-l` | 1043 | 117 | 92 | 89% |
| `holiday-p` | 1014 | 117 | 92 | 89% |
| `swl-l` | 603 | 168 | 72 | 73% |
| `swl-p` | 561 | 125 | 72 | 78% |
| `ft8-l` | 849 | 244 | 147 | 72% |
| `ft8-p` | 942 | 258 | 161 | 73% |
| `eyeball-l` | 875 | 191 | 123 | 79% |
| `eyeball-p` | 769 | 191 | 123 | 76% |

Average over 26 templates: filled-in 972 B, by reference 226 B (77% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 902 | 625-1149 | 227 | 1 |
| Modern flat | 2 | 732 | 464-978 | 227 | 1 |
| Dark | 3 | 801 | 531-1045 | 227 | 1 |
| High contrast (accessible) | 4 | 721 | 456-961 | 227 | 1 |
| Retro 70s | 5 | 812 | 544-1054 | 227 | 1 |
| Military / tactical | 6 | 868 | 591-1115 | 227 | 1 |
| Nautical | 7 | 1306 | 969-1623 | 227 | 1 |
| Holiday: Christmas | 8 | 1239 | 969-1486 | 227 | 1 |
| Holiday: winter ice | 9 | 969 | 698-1207 | 227 | 1 |
| Minimal mono | 10 | 670 | 419-918 | 227 | 1 |
| Print-friendly B&W | 11 | 672 | 410-907 | 224 | 1 |
| Blueprint | 12 | 864 | 596-1101 | 227 | 1 |
| Sunset gradient | 13 | 882 | 610-1130 | 227 | 1 |
| Park / field | 14 | 1140 | 803-1452 | 227 | 1 |

## Overrides

`classic-l` by reference: default theme 285 B; with one accent override 290 B (+5); theme 3 + accent + head override 295 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
