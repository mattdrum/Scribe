# Compact slot size checkpoint

The values below are byte counts. “Slots” includes the complete TPLREF payload from the flags byte. “File” measures the entire stored card, including framing, compression and ancillary chunks. Alpha comes from commit `8baf77d`, ordinary keyed from `bc69967`, and compact from this prototype. Reproduce the table with `python tools/compact_cost_report.py` in a checkout containing both historical commits.

| Card | Alpha slots / file | Keyed slots / file | Compact slots / file |
|---|---:|---:|---:|
| classic-l | 77 / 296 | 87 / 304 | 68 / 285 |
| classic-p | 77 / 296 | 87 / 304 | 68 / 285 |
| classic-l-multi | 134 / 353 | 148 / 365 | 128 / 345 |
| classic-l-nomap | 77 / 175 | 87 / 183 | 68 / 164 |
| minimal-l | 77 / 102 | 87 / 112 | 68 / 93 |
| minimal-p | 77 / 102 | 87 / 112 | 68 / 93 |
| contest-l | 191 / 290 | 207 / 304 | 184 / 281 |
| contest-p | 206 / 261 | 222 / 277 | 199 / 254 |
| pota-l | 101 / 318 | 119 / 334 | 90 / 305 |
| pota-p | 101 / 276 | 119 / 294 | 90 / 265 |
| pota-l-multi | 158 / 375 | 180 / 395 | 151 / 366 |
| sota-l | 92 / 308 | 104 / 318 | 83 / 297 |
| sota-p | 92 / 267 | 104 / 279 | 83 / 258 |
| dx-l | 100 / 293 | 111 / 302 | 90 / 281 |
| dx-p | 100 / 252 | 111 / 263 | 90 / 242 |
| dx-l-multi | 143 / 337 | 157 / 349 | 134 / 326 |
| sat-l | 104 / 202 | 119 / 215 | 92 / 188 |
| sat-p | 104 / 157 | 119 / 172 | 92 / 145 |
| holiday-l | 102 / 127 | 138 / 164 | 92 / 117 |
| holiday-p | 102 / 127 | 138 / 164 | 92 / 117 |
| swl-l | 78 / 176 | 94 / 190 | 72 / 168 |
| swl-p | 78 / 131 | 94 / 147 | 72 / 125 |
| ft8-l | 153 / 252 | 167 / 264 | 147 / 244 |
| ft8-p | 167 / 266 | 181 / 278 | 161 / 258 |
| eyeball-l | 133 / 204 | 191 / 260 | 123 / 191 |
| eyeball-p | 133 / 204 | 191 / 260 | 123 / 191 |

| Card | Keys | Length prefixes | Escapes | Text bodies | Fixture change | Total growth |
|---|---:|---:|---:|---:|---:|---:|
| minimal-l | 0 | 0 | 0 | 11 | -1 | 10 |
| holiday-l | 0 | 0 | 0 | 37 | -1 | 36 |
| eyeball-l | 1 | 0 | 0 | 58 | -1 | 58 |

The growth breakdown holds the fictional inputs constant while comparing the two codecs. The fixture column then accounts for the difference from the published alpha content. All three cards use ordinary enums, single-byte string lengths, and equal-size reference headers. Most of the increase comes from spelling text as raw UTF-8 where alpha used STX1. Restoring short text coding inside the group recovers those bytes. The presence mask removes repeated keys without dropping fields.

The fixed budgets in `alpha-slot-budgets.json` apply individually to all shipped cards. The separate CI step also compares ordinary authoring inputs against an alpha cost calculation for the exact same values. Sparse cards remain a blocker. For example, a card with just slot 48 at midnight uses 5 B in alpha and 6 B under the shortest current keyed choice. A single message containing “Riverbend radio club” uses 17 B in alpha and 22 B with this prototype.
