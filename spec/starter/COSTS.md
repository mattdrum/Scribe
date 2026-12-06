# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data is the gallery's K4XYZ stand-in; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 855 | 282 | 68 | 68% |
| `classic-p` | 975 | 282 | 68 | 72% |
| `classic-l-multi` | 958 | 342 | 128 | 65% |
| `classic-l-nomap` | 815 | 164 | 68 | 80% |
| `minimal-l` | 466 | 93 | 68 | 81% |
| `minimal-p` | 501 | 93 | 68 | 82% |
| `contest-l` | 838 | 281 | 184 | 67% |
| `contest-p` | 728 | 254 | 199 | 66% |
| `pota-l` | 1352 | 308 | 90 | 78% |
| `pota-p` | 1139 | 268 | 90 | 77% |
| `pota-l-multi` | 1455 | 369 | 151 | 75% |
| `sota-l` | 1389 | 300 | 83 | 79% |
| `sota-p` | 1179 | 261 | 83 | 78% |
| `dx-l` | 1422 | 281 | 90 | 81% |
| `dx-p` | 1201 | 242 | 90 | 80% |
| `dx-l-multi` | 1491 | 326 | 134 | 79% |
| `sat-l` | 979 | 188 | 92 | 81% |
| `sat-p` | 913 | 145 | 92 | 85% |
| `holiday-l` | 1045 | 117 | 92 | 89% |
| `holiday-p` | 1016 | 117 | 92 | 89% |
| `swl-l` | 603 | 168 | 72 | 73% |
| `swl-p` | 563 | 125 | 72 | 78% |
| `ft8-l` | 849 | 244 | 147 | 72% |
| `ft8-p` | 944 | 258 | 161 | 73% |
| `eyeball-l` | 875 | 191 | 123 | 79% |
| `eyeball-p` | 771 | 191 | 123 | 76% |

Average over 26 templates: filled-in 973 B, by reference 226 B (77% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 903 | 627-1152 | 227 | 1 |
| Modern flat | 2 | 734 | 466-981 | 227 | 1 |
| Dark | 3 | 802 | 533-1048 | 227 | 1 |
| High contrast (accessible) | 4 | 723 | 458-964 | 227 | 1 |
| Retro 70s | 5 | 813 | 546-1057 | 227 | 1 |
| Military / tactical | 6 | 869 | 593-1118 | 227 | 1 |
| Nautical | 7 | 1307 | 973-1626 | 227 | 1 |
| Holiday: Christmas | 8 | 1240 | 971-1489 | 227 | 1 |
| Holiday: winter ice | 9 | 970 | 700-1210 | 227 | 1 |
| Minimal mono | 10 | 672 | 421-921 | 227 | 1 |
| Print-friendly B&W | 11 | 673 | 412-910 | 224 | 1 |
| Blueprint | 12 | 865 | 598-1104 | 227 | 1 |
| Sunset gradient | 13 | 883 | 612-1133 | 227 | 1 |
| Park / field | 14 | 1141 | 807-1455 | 227 | 1 |

## Overrides

`classic-l` by reference: default theme 282 B; with one accent override 287 B (+5); theme 3 + accent + head override 292 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
