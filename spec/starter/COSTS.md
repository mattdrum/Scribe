# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K4XYZ stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 858 | 304 | 87 | 65% |
| `classic-p` | 976 | 304 | 87 | 69% |
| `classic-l-multi` | 961 | 365 | 148 | 63% |
| `classic-l-nomap` | 815 | 183 | 87 | 78% |
| `minimal-l` | 464 | 112 | 87 | 76% |
| `minimal-p` | 497 | 112 | 87 | 78% |
| `contest-l` | 838 | 304 | 207 | 64% |
| `contest-p` | 726 | 277 | 222 | 62% |
| `pota-l` | 1349 | 334 | 119 | 76% |
| `pota-p` | 1134 | 294 | 119 | 75% |
| `pota-l-multi` | 1452 | 395 | 180 | 73% |
| `sota-l` | 1386 | 318 | 104 | 78% |
| `sota-p` | 1174 | 279 | 104 | 77% |
| `dx-l` | 1422 | 302 | 111 | 79% |
| `dx-p` | 1199 | 263 | 111 | 79% |
| `dx-l-multi` | 1491 | 349 | 157 | 77% |
| `sat-l` | 979 | 215 | 119 | 79% |
| `sat-p` | 911 | 172 | 119 | 82% |
| `holiday-l` | 1043 | 164 | 138 | 85% |
| `holiday-p` | 1014 | 164 | 138 | 84% |
| `swl-l` | 603 | 190 | 94 | 69% |
| `swl-p` | 561 | 147 | 94 | 74% |
| `ft8-l` | 849 | 264 | 167 | 69% |
| `ft8-p` | 942 | 278 | 181 | 71% |
| `eyeball-l` | 875 | 260 | 191 | 71% |
| `eyeball-p` | 769 | 260 | 191 | 67% |

Average over 26 templates: filled-in 972 B, by reference 254 B (74% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 902 | 625-1149 | 255 | 1 |
| Modern flat | 2 | 732 | 464-978 | 255 | 1 |
| Dark | 3 | 801 | 531-1045 | 255 | 1 |
| High contrast (accessible) | 4 | 721 | 456-961 | 255 | 1 |
| Retro 70s | 5 | 812 | 544-1054 | 255 | 1 |
| Military / tactical | 6 | 868 | 591-1115 | 255 | 1 |
| Nautical | 7 | 1306 | 969-1623 | 255 | 1 |
| Holiday: Christmas | 8 | 1239 | 969-1486 | 255 | 1 |
| Holiday: winter ice | 9 | 969 | 698-1207 | 255 | 1 |
| Minimal mono | 10 | 670 | 419-918 | 255 | 1 |
| Print-friendly B&W | 11 | 672 | 410-907 | 252 | 1 |
| Blueprint | 12 | 864 | 596-1101 | 255 | 1 |
| Sunset gradient | 13 | 882 | 610-1130 | 255 | 1 |
| Park / field | 14 | 1140 | 803-1452 | 255 | 1 |

## Overrides

`classic-l` by reference: default theme 304 B; with one accent override 309 B (+5); theme 3 + accent + head override 314 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
