# Starter pack byte costs

Filled-in = a plain file anyone can render. By reference = H + the template reference + the map/QR/equipment chunks that travel as ordinary chunks. Slots only = the template-reference chunk alone (what remains if a receiver generates map, QR and equipment list itself). Example data consists of illustrative contacts; bytes are file form, default encoder.

| Template | Filled-in | By reference | Slots only | Saved |
|---|---:|---:|---:|---:|
| `classic-l` | 855 | 282 | 68 | 68% |
| `classic-p` | 975 | 282 | 68 | 72% |
| `classic-l-multi` | 956 | 338 | 128 | 65% |
| `classic-l-nomap` | 815 | 164 | 68 | 80% |
| `minimal-l` | 466 | 93 | 68 | 81% |
| `minimal-p` | 501 | 93 | 68 | 82% |
| `contest-l` | 836 | 279 | 183 | 67% |
| `contest-p` | 727 | 252 | 197 | 66% |
| `pota-l` | 1352 | 308 | 90 | 78% |
| `pota-p` | 1139 | 268 | 90 | 77% |
| `pota-l-multi` | 1450 | 364 | 153 | 75% |
| `sota-l` | 1389 | 300 | 83 | 79% |
| `sota-p` | 1179 | 261 | 83 | 78% |
| `dx-l` | 1422 | 281 | 90 | 81% |
| `dx-p` | 1201 | 242 | 90 | 80% |
| `dx-l-multi` | 1487 | 322 | 137 | 79% |
| `sat-l` | 979 | 188 | 92 | 81% |
| `sat-p` | 913 | 145 | 92 | 85% |
| `holiday-l` | 1045 | 117 | 92 | 89% |
| `holiday-p` | 1016 | 117 | 92 | 89% |
| `swl-l` | 603 | 168 | 72 | 73% |
| `swl-p` | 563 | 125 | 72 | 78% |
| `ft8-l` | 847 | 242 | 146 | 72% |
| `ft8-p` | 940 | 256 | 160 | 73% |
| `eyeball-l` | 875 | 191 | 123 | 79% |
| `eyeball-p` | 771 | 191 | 123 | 76% |

Average over 26 templates: filled-in 973 B, by reference 225 B (77% smaller).

## Cost per theme

Average over all templates, same data. The theme changes what a *filled-in* message has to draw (palette, frame, ornaments, pattern); by reference it costs 0 bytes (the template's default theme) or 1 byte (a theme id), and 5 bytes for the first palette override + 4 for each further role.

| Theme | id | Filled-in avg | Filled-in min-max | By reference avg | Theme id cost |
|---|---:|---:|---:|---:|---:|
| Classic parchment | 1 | 902 | 627-1147 | 226 | 1 |
| Modern flat | 2 | 733 | 466-976 | 226 | 1 |
| Dark | 3 | 802 | 533-1043 | 226 | 1 |
| High contrast (accessible) | 4 | 722 | 458-959 | 226 | 1 |
| Retro 70s | 5 | 812 | 546-1052 | 226 | 1 |
| Military / tactical | 6 | 869 | 593-1113 | 226 | 1 |
| Nautical | 7 | 1307 | 973-1621 | 226 | 1 |
| Holiday: Christmas | 8 | 1239 | 971-1484 | 226 | 1 |
| Holiday: winter ice | 9 | 969 | 700-1205 | 226 | 1 |
| Minimal mono | 10 | 671 | 421-916 | 226 | 1 |
| Print-friendly B&W | 11 | 673 | 412-905 | 223 | 1 |
| Blueprint | 12 | 864 | 598-1099 | 226 | 1 |
| Sunset gradient | 13 | 882 | 612-1128 | 226 | 1 |
| Park / field | 14 | 1141 | 807-1450 | 226 | 1 |

## Overrides

`classic-l` by reference: default theme 282 B; with one accent override 287 B (+5); theme 3 + accent + head override 292 B (+10).

## Combinations

26 templates x 14 themes = **364** ready combinations, before any palette override. Any of the 12 palette roles can be overridden with any of 16.7 M colours, so the number of distinct looks is effectively unbounded; every one still costs the same few bytes by reference.
