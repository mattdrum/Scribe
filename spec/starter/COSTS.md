# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K4MBD stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 861 | 296 | 77 | 66% |
| `classic-p` | 978 | 296 | 77 | 70% |
| `classic-l-multi` | 964 | 353 | 134 | 64% |
| `classic-l-nomap` | 818 | 175 | 77 | 79% |
| `minimal-l` | 465 | 102 | 77 | 79% |
| `minimal-p` | 497 | 102 | 77 | 80% |
| `contest-l` | 841 | 290 | 191 | 66% |
| `contest-p` | 727 | 261 | 206 | 65% |
| `pota-l` | 1352 | 318 | 101 | 77% |
| `pota-p` | 1135 | 276 | 101 | 76% |
| `pota-l-multi` | 1455 | 375 | 158 | 75% |
| `sota-l` | 1389 | 308 | 92 | 78% |
| `sota-p` | 1175 | 267 | 92 | 78% |
| `dx-l` | 1425 | 293 | 100 | 80% |
| `dx-p` | 1200 | 252 | 100 | 79% |
| `dx-l-multi` | 1494 | 337 | 143 | 78% |
| `sat-l` | 982 | 202 | 104 | 80% |
| `sat-p` | 912 | 157 | 104 | 83% |
| `holiday-l` | 1046 | 127 | 102 | 88% |
| `holiday-p` | 1017 | 127 | 102 | 88% |
| `swl-l` | 606 | 176 | 78 | 71% |
| `swl-p` | 562 | 131 | 78 | 77% |
| `ft8-l` | 852 | 252 | 153 | 71% |
| `ft8-p` | 944 | 266 | 167 | 72% |
| `eyeball-l` | 878 | 204 | 133 | 77% |
| `eyeball-p` | 772 | 204 | 133 | 74% |

Average over 26 templates: filled-in 974 B, by reference 236 B (76% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 904 | 626-1152 | 237 | 1 |
| Modern flat | 2 | 735 | 465-981 | 237 | 1 |
| Dark | 3 | 803 | 532-1048 | 237 | 1 |
| High contrast (accessible) | 4 | 724 | 457-964 | 237 | 1 |
| Retro 70s | 5 | 814 | 545-1057 | 237 | 1 |
| Military / tactical | 6 | 870 | 592-1118 | 237 | 1 |
| Nautical | 7 | 1308 | 969-1626 | 237 | 1 |
| Holiday: Christmas | 8 | 1241 | 970-1489 | 237 | 1 |
| Holiday: winter ice | 9 | 971 | 699-1210 | 237 | 1 |
| Minimal mono | 10 | 673 | 420-921 | 237 | 1 |
| Print-friendly B&W | 11 | 674 | 411-910 | 234 | 1 |
| Blueprint | 12 | 866 | 597-1104 | 237 | 1 |
| Sunset gradient | 13 | 884 | 611-1133 | 237 | 1 |
| Park / field | 14 | 1142 | 803-1455 | 237 | 1 |

## Overrides

`classic-l` by reference: default theme 296 B; with one accent override 301 B (+5); theme 3 + accent + head override 306 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
