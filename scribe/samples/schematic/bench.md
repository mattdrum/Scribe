| circuit | parts / nets | SCHEM netlist raw / zstd | SCHEM wires raw / zstd | plain SCRIBE ops raw / zstd | SVG / +brotli | PNG 16-grey 1x / 2x | SPICE text / +brotli |
|---|---|---|---|---|---|---|---|
| qrp_tx | 31 / 10 | **305** / 290 | 335 / 320 | 1027 / 687 | 7297 / 1328 | 8195 / 18457 | 406 / 255 |
| tuner | 14 / 6 | **204** / 213 | 223 / 232 | 512 / 440 | 4202 / 974 | 5122 / 11572 | 223 / 176 |
| regen | 22 / 8 | **236** / 235 | 250 / 251 | 670 / 527 | 5857 / 1206 | 6301 / 13927 | 269 / 209 |
| opamp_filter | 18 / 8 | **271** / 253 | 310 / 282 | 745 / 507 | 4574 / 957 | 5308 / 12024 | 255 / 163 |

Airtime, payload only + estimated fixed link overhead (AX.25 1200: 57 B/s + 3 s; VARA HF 2300: 200 B/s + 12 s; results.md 5a-2)

| circuit | link | SCHEM netlist (best of raw/zstd) | SCHEM wires (best) | SVG+brotli | PNG 2x |
|---|---|---|---|---|---|
| qrp_tx | AX.25 1200 | 5.1 s (8 s) | 5.6 s (9 s) | 23.3 s (26 s) | 323.8 s (327 s) |
| qrp_tx | VARA HF 2300 | 1.4 s (13 s) | 1.6 s (14 s) | 6.6 s (19 s) | 92.3 s (104 s) |
| tuner | AX.25 1200 | 3.6 s (7 s) | 3.9 s (7 s) | 17.1 s (20 s) | 203.0 s (206 s) |
| tuner | VARA HF 2300 | 1.0 s (13 s) | 1.1 s (13 s) | 4.9 s (17 s) | 57.9 s (70 s) |
| regen | AX.25 1200 | 4.1 s (7 s) | 4.4 s (7 s) | 21.2 s (24 s) | 244.3 s (247 s) |
| regen | VARA HF 2300 | 1.2 s (13 s) | 1.2 s (13 s) | 6.0 s (18 s) | 69.6 s (82 s) |
| opamp_filter | AX.25 1200 | 4.4 s (7 s) | 4.9 s (8 s) | 16.8 s (20 s) | 210.9 s (214 s) |
| opamp_filter | VARA HF 2300 | 1.3 s (13 s) | 1.4 s (13 s) | 4.8 s (17 s) | 60.1 s (72 s) |
