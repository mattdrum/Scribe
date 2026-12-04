# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K4XYZ stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 858 | 293 | 76 | 66% |
| `classic-p` | 976 | 293 | 76 | 70% |
| `classic-l-multi` | 961 | 350 | 133 | 64% |
| `classic-l-nomap` | 815 | 172 | 76 | 79% |
| `minimal-l` | 464 | 101 | 76 | 79% |
| `minimal-p` | 497 | 101 | 76 | 80% |
| `contest-l` | 838 | 287 | 190 | 66% |
| `contest-p` | 726 | 260 | 205 | 65% |
| `pota-l` | 1349 | 315 | 100 | 77% |
| `pota-p` | 1134 | 275 | 100 | 76% |
| `pota-l-multi` | 1452 | 372 | 157 | 75% |
| `sota-l` | 1386 | 305 | 91 | 78% |
| `sota-p` | 1174 | 266 | 91 | 78% |
| `dx-l` | 1422 | 290 | 99 | 80% |
| `dx-p` | 1199 | 251 | 99 | 80% |
| `dx-l-multi` | 1491 | 334 | 142 | 78% |
| `sat-l` | 979 | 199 | 103 | 80% |
| `sat-p` | 911 | 156 | 103 | 83% |
| `holiday-l` | 1043 | 126 | 101 | 88% |
| `holiday-p` | 1014 | 126 | 101 | 88% |
| `swl-l` | 603 | 173 | 77 | 72% |
| `swl-p` | 561 | 130 | 77 | 77% |
| `ft8-l` | 849 | 249 | 152 | 71% |
| `ft8-p` | 942 | 263 | 166 | 73% |
| `eyeball-l` | 875 | 201 | 132 | 78% |
| `eyeball-p` | 769 | 201 | 132 | 74% |

Average over 26 templates: filled-in 972 B, by reference 234 B (76% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 902 | 625-1149 | 235 | 1 |
| Modern flat | 2 | 732 | 464-978 | 235 | 1 |
| Dark | 3 | 801 | 531-1045 | 235 | 1 |
| High contrast (accessible) | 4 | 721 | 456-961 | 235 | 1 |
| Retro 70s | 5 | 812 | 544-1054 | 235 | 1 |
| Military / tactical | 6 | 868 | 591-1115 | 235 | 1 |
| Nautical | 7 | 1306 | 969-1623 | 235 | 1 |
| Holiday: Christmas | 8 | 1239 | 969-1486 | 235 | 1 |
| Holiday: winter ice | 9 | 969 | 698-1207 | 235 | 1 |
| Minimal mono | 10 | 670 | 419-918 | 235 | 1 |
| Print-friendly B&W | 11 | 672 | 410-907 | 232 | 1 |
| Blueprint | 12 | 864 | 596-1101 | 235 | 1 |
| Sunset gradient | 13 | 882 | 610-1130 | 235 | 1 |
| Park / field | 14 | 1140 | 803-1452 | 235 | 1 |

## Overrides

`classic-l` by reference: default theme 293 B; with one accent override 298 B (+5); theme 3 + accent + head override 303 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
