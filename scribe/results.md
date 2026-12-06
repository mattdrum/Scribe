# SCRIBE prototype - measurements

All numbers produced by `measure.py` (re-run it to regenerate). Byte counts are complete on-air streams: 3-byte header (version, caps, libset; the 8-byte file magic is *not* counted, it exists only on disk) + chunk headers + CRC-16 per chunk. Vector grid = 640x512 (ICS-213: 640x800, animation: 320x256) integer units.

## 1. Encoded size per sample (bytes)

| Sample | SCRIBE raw | deflate | brotli | zstd | zstd+dict (4 KB, std) | zstd+dict LOO | plain SVG | SVG+gzip | SVG+brotli |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QSL card | 488 | 413 | 438 | 431 | **198** | 382 | 5448 | 1303 | 1108 |
| ICS-213 form | 786 | 696 | 642 | 707 | **342** | 681 | 5139 | 1196 | 932 |
| Map sketch (splines) | 812 | 659 | 640 | 661 | **194** | 631 | 8935 | 2903 | 2334 |
| Animation (3 s, 30 fr) | 408 | 323 | 320 | 327 | **96** | 302 | 2355 | 717 | 633 |
| Block diagram (from SVG) | 576 | 526 | 516 | 527 | **106** | 482 | 3710 | 957 | 824 |

* **zstd+dict (std)**: a 4 KB zstd dictionary trained on ~150 generated variants of each sample family (different calls, colours, text, geometry; the canonical samples are not in the training set). It is assumed to be **pre-installed at every receiver** as part of the standard. This is optimistic: it shows what a community 'standard dictionary' of common card and form layouts buys you. The animation, QSL and diagram families share most of their structure with their training variants, so they compress dramatically.
* **zstd+dict LOO** (leave-one-family-out) is the conservative number: the dictionary never saw that kind of picture. The gain over plain zstd is then small: QSL card 11%, ICS-213 form 4%, Map sketch 5%, Animation 8%, Block diagram 9%.
* Dictionary size sweep (bytes, zstd+dict): QSL card: 2K=356 / 4K=198 / 8K=141; ICS-213 form: 2K=335 / 4K=342 / 8K=332; Map sketch (splines): 2K=323 / 4K=194 / 8K=192; Animation (3 s, 30 fr): 2K=79 / 4K=96 / 8K=75; Block diagram (from SVG): 2K=450 / 4K=106 / 8K=78
* Plain SVG is the minified output of the SCRIBE SVG writer: integer coordinates, short attributes, `<text>` elements using system fonts. That is already smaller than a typical Inkscape file, which is often 3-10x larger.

## 2. Templates: sending only field data

| Template | template chunk (sent once, cached) | …with zstd+dict | per-message F chunk (raw) | F chunk zstd+dict | field text alone (UTF-8, '|' sep) |
| --- | --- | --- | --- | --- | --- |
| QSL card | 453 | 173 | **43** | 52 | 36 |
| ICS-213 form | 482 | 93 | **285** | 294 | 477 |

The F chunk carries the template id, a CRC-16 of the template (so a stale cache is detected) and the length-prefixed field strings. Overhead beyond the raw text is about 12 bytes. Use whichever of raw or compressed is smaller: compression doesn't help on tiny messages. `samples/*_from_template.png` are rendered from the cached template plus the F chunk alone.

## 3. Progressive / robust chunking

| Sample | single-chunk stream | progressive stream (draw chunks <=160 B) | #chunks | per-chunk zstd+dict (independently decodable) |
| --- | --- | --- | --- | --- |
| QSL card | 488 | 522 | 4 | 283 |
| ICS-213 form | 786 | 848 | 7 | 532 |
| Map sketch (splines) | 812 | 841 | 6 | 336 |
| Block diagram (from SVG) | 576 | 610 | 4 | 201 |

Robustness demo: in the progressive QSL stream (4 chunks), one byte in the 3rd draw chunk was corrupted. Decoder report: [['H', 'ok'], ['D', 'ok'], ['D', 'ok'], ['D', 'crc-fail']]. The rest still renders (`samples/qsl_one_chunk_lost.png`). `samples/qsl_first_40pct.png` shows the picture after receiving only the first 40% of the stream. Splitting costs 3-8% in bytes. Compressing each chunk separately (so each stays decodable alone) costs 1.5-2x the bytes of whole-stream compression, but stays far below raster.

## 4. Raster equivalents (same render)

PSNR is measured against the lossless render, in dB. For flat-colour synthetic art, 28-30 dB means visible ringing around text.

| Sample | res | PNG | PNG-8 (64c) | JPEG q60 | JPEG q30 | WebP q60 | WebP q30 | AVIF q40 | AVIF q20 | SCRIBE best |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| QSL card | 320x256 | 47,737 | 11,416 (31) | 12,593 (26) | 8,415 (24) | 8,988 (28) | 6,552 (27) | 5,085 (28) | 3,393 (26) | 198 / 488 raw |
| QSL card | 640x496 | 113,403 | 25,052 (32) | 31,908 (29) | 21,829 (26) | 20,494 (31) | 14,346 (29) | 10,664 (31) | 7,005 (29) | 198 / 488 raw |
| ICS-213 form | 320x400 | 44,293 | 13,158 (45) | 22,146 (30) | 14,857 (27) | 15,196 (33) | 11,570 (31) | 8,338 (33) | 6,152 (29) | 342 / 786 raw |
| ICS-213 form | 640x800 | 103,138 | 29,813 (49) | 66,304 (31) | 46,716 (29) | 41,396 (35) | 30,844 (32) | 19,015 (34) | 14,795 (31) | 342 / 786 raw |
| Map sketch (splines) | 320x256 | 33,511 | 8,624 (31) | 8,323 (30) | 5,364 (28) | 5,878 (32) | 4,046 (30) | 3,543 (32) | 2,169 (29) | 194 / 812 raw |
| Map sketch (splines) | 640x496 | 79,444 | 19,221 (31) | 20,837 (32) | 14,126 (30) | 14,120 (34) | 9,618 (32) | 8,023 (34) | 5,116 (32) | 194 / 812 raw |
| Animation (3 s, 30 fr) | 320x256 | 13,486 | 3,658 (32) | 4,979 (32) | 3,419 (30) | 3,036 (34) | 2,074 (32) | 1,630 (34) | 1,196 (32) | 96 / 408 raw |
| Block diagram (from SVG) | 320x256 | 14,848 | 3,664 (31) | 6,239 (34) | 4,327 (31) | 3,976 (36) | 2,906 (34) | 2,722 (37) | 2,046 (34) | 106 / 576 raw |
| Block diagram (from SVG) | 640x496 | 30,901 | 7,554 (32) | 16,205 (35) | 11,514 (33) | 8,504 (38) | 6,094 (35) | 5,016 (38) | 3,459 (34) | 106 / 576 raw |

Animation: SCRIBE 408 B raw for 3 s of animation, which the receiver can render at any fps or resolution. The same 30 frames at 320x256 are 52,478 B as animated WebP q60 and 190,091 B as GIF. Analog SSTV has no equivalent.

## 5. Airtime

Net throughput figures are user bytes per second **after** FEC, ARQ repeats and protocol overhead. Typical means a fair channel (HF: Watterson MPG 2-path at 10 dB SNR). Optimistic means a strong, clean channel. Link setup is not included. A connected ARQ session (VARA, ARDOP, PACTOR, AX.25) adds roughly 5-20 s (est.) for connect and disconnect, and short files never reach the top speed level. **For payloads under 1 KB, that fixed overhead dominates.**

| Link | typical B/s | optimistic B/s | basis | sources |
| --- | --- | --- | --- | --- |
| JS8Call Normal (text, base64 payload) | 0.8 | 1.1 | 15 s frames, ~16-22 chars/frame x 6 bit; est. | [js8] |
| FSQ 3 / 6 baud (base64 payload) | 2.25 | 4.5 | 30 / 60 WPM x 6 bit/char; est. | [fsq] |
| ARDOP 2000 (ARQ) | 28 | 171 | sim: MPG 10 dB / WGN 20 dB | [wlsim], [ardop] |
| AX.25 1200 AFSK (connected) | 57 | 83 | measured PACLEN128/MAXFRAME2 / sim | [wb2osz], [wlsim] |
| KG-STV MSK 1200 (FEC / no FEC) | 75 | 150 | 1200 bd MSK; conv. code ~halves | [kgstv] |
| D-STAR DV slow data | 60 | 119 | ~950 bps max; typical est. | [dstar] |
| VARA HF 500 | 108 | 172 | sim: MPG 10 dB / WGN 20 dB | [wlsim], [vara] |
| AX.25 9600 G3RUH | 125 | 1015 | TARPN maxframe1 / AX.25 v2.2 big window | [tarpn], [wb2osz] |
| PACTOR 3 | 167 | 312 | sim: MPG 10 dB / WGN 20 dB | [wlsim] |
| VARA HF 2300 | 200 | 683 | sim: MPG 10 dB / WGN 20 dB (peak lvl16 881) | [wlsim], [vara] |
| HamDRM/EasyPal (B-16QAM / A-64QAM) | 242 | 795 | 2320 bps -20% lead-in / 6360 bps | [dsstv], [easypal] |
| PACTOR 4 | 367 | 510 | sim: MPG 10 dB / WGN 20 dB | [wlsim] |
| M17 packet (4FSK 9600) | 562 | 625 | >4.5 kbps net / 5 kbps | [m17] |
| VARA FM wide | 1000 | 2667 | sim: 15 dB v3 / 40 dB v4 | [wlsim] |

### 5a. Seconds to send (typical / optimistic), payload only

**QSL card** - payloads: SCRIBE best = 198 B, SCRIBE raw = 488 B, AVIF q40 SSTV-res = 5,085 B, JPEG q60 SSTV-res = 12,593 B, AVIF q40 hi-res = 10,664 B, template fields only = 43 B

| Link | SCRIBE best | SCRIBE raw | AVIF q40 SSTV-res | JPEG q60 SSTV-res | AVIF q40 hi-res | fields only |
| --- | --- | --- | --- | --- | --- | --- |
| JS8Call Normal (text, base64 payload) | 4.1m / 3.0m | 10.2m / 7.4m | 105.9m / 77.0m | 4.4h / 3.2h | 3.7h / 2.7h | 54s / 39s |
| FSQ 3 / 6 baud (base64 payload) | 88s / 44s | 3.6m / 108s | 37.7m / 18.8m | 93.3m / 46.6m | 79.0m / 39.5m | 19s / 10s |
| ARDOP 2000 (ARQ) | 7s / 1s | 17s / 3s | 3.0m / 30s | 7.5m / 74s | 6.3m / 62s | 2s / 0.3s |
| AX.25 1200 AFSK (connected) | 3s / 2s | 9s / 6s | 89s / 61s | 3.7m / 2.5m | 3.1m / 2.1m | 0.8s / 0.5s |
| KG-STV MSK 1200 (FEC / no FEC) | 3s / 1s | 7s / 3s | 68s / 34s | 2.8m / 84s | 2.4m / 71s | 0.6s / 0.3s |
| D-STAR DV slow data | 3s / 2s | 8s / 4s | 85s / 43s | 3.5m / 106s | 3.0m / 90s | 0.7s / 0.4s |
| VARA HF 500 | 2s / 1s | 5s / 3s | 47s / 30s | 117s / 73s | 99s / 62s | 0.4s / 0.2s |
| AX.25 9600 G3RUH | 2s / 0.2s | 4s / 0.5s | 41s / 5s | 101s / 12s | 85s / 11s | 0.3s / <0.1s |
| PACTOR 3 | 1s / 0.6s | 3s / 2s | 30s / 16s | 75s / 40s | 64s / 34s | 0.3s / 0.1s |
| VARA HF 2300 | 1.0s / 0.3s | 2s / 0.7s | 25s / 7s | 63s / 18s | 53s / 16s | 0.2s / <0.1s |
| HamDRM/EasyPal (B-16QAM / A-64QAM) | 0.8s / 0.2s | 2s / 0.6s | 21s / 6s | 52s / 16s | 44s / 13s | 0.2s / <0.1s |
| PACTOR 4 | 0.5s / 0.4s | 1s / 1.0s | 14s / 10s | 34s / 25s | 29s / 21s | 0.1s / <0.1s |
| M17 packet (4FSK 9600) | 0.4s / 0.3s | 0.9s / 0.8s | 9s / 8s | 22s / 20s | 19s / 17s | <0.1s / <0.1s |
| VARA FM wide | 0.2s / <0.1s | 0.5s / 0.2s | 5s / 2s | 13s / 5s | 11s / 4s | <0.1s / <0.1s |

**ICS-213 form** - payloads: SCRIBE best = 342 B, SCRIBE raw = 786 B, AVIF q40 SSTV-res = 8,338 B, JPEG q60 SSTV-res = 22,146 B, AVIF q40 hi-res = 19,015 B, template fields only = 285 B

| Link | SCRIBE best | SCRIBE raw | AVIF q40 SSTV-res | JPEG q60 SSTV-res | AVIF q40 hi-res | fields only |
| --- | --- | --- | --- | --- | --- | --- |
| JS8Call Normal (text, base64 payload) | 7.1m / 5.2m | 16.4m / 11.9m | 2.9h / 2.1h | 7.7h / 5.6h | 6.6h / 4.8h | 5.9m / 4.3m |
| FSQ 3 / 6 baud (base64 payload) | 2.5m / 76s | 5.8m / 2.9m | 61.8m / 30.9m | 2.7h / 82.0m | 2.3h / 70.4m | 2.1m / 63s |
| ARDOP 2000 (ARQ) | 12s / 2s | 28s / 5s | 5.0m / 49s | 13.2m / 2.2m | 11.3m / 111s | 10s / 2s |
| AX.25 1200 AFSK (connected) | 6s / 4s | 14s / 9s | 2.4m / 100s | 6.5m / 4.4m | 5.6m / 3.8m | 5s / 3s |
| KG-STV MSK 1200 (FEC / no FEC) | 5s / 2s | 10s / 5s | 111s / 56s | 4.9m / 2.5m | 4.2m / 2.1m | 4s / 2s |
| D-STAR DV slow data | 6s / 3s | 13s / 7s | 2.3m / 70s | 6.2m / 3.1m | 5.3m / 2.7m | 5s / 2s |
| VARA HF 500 | 3s / 2s | 7s / 5s | 77s / 48s | 3.4m / 2.1m | 2.9m / 111s | 3s / 2s |
| AX.25 9600 G3RUH | 3s / 0.3s | 6s / 0.8s | 67s / 8s | 3.0m / 22s | 2.5m / 19s | 2s / 0.3s |
| PACTOR 3 | 2s / 1s | 5s / 3s | 50s / 27s | 2.2m / 71s | 114s / 61s | 2s / 0.9s |
| VARA HF 2300 | 2s / 0.5s | 4s / 1s | 42s / 12s | 111s / 32s | 95s / 28s | 1s / 0.4s |
| HamDRM/EasyPal (B-16QAM / A-64QAM) | 1s / 0.4s | 3s / 1.0s | 34s / 10s | 92s / 28s | 79s / 24s | 1s / 0.4s |
| PACTOR 4 | 0.9s / 0.7s | 2s / 2s | 23s / 16s | 60s / 43s | 52s / 37s | 0.8s / 0.6s |
| M17 packet (4FSK 9600) | 0.6s / 0.5s | 1s / 1s | 15s / 13s | 39s / 35s | 34s / 30s | 0.5s / 0.5s |
| VARA FM wide | 0.3s / 0.1s | 0.8s / 0.3s | 8s / 3s | 22s / 8s | 19s / 7s | 0.3s / 0.1s |

**Map sketch (splines)** - payloads: SCRIBE best = 194 B, SCRIBE raw = 812 B, AVIF q40 SSTV-res = 3,543 B, JPEG q60 SSTV-res = 8,323 B, AVIF q40 hi-res = 8,023 B

| Link | SCRIBE best | SCRIBE raw | AVIF q40 SSTV-res | JPEG q60 SSTV-res | AVIF q40 hi-res |
| --- | --- | --- | --- | --- | --- |
| JS8Call Normal (text, base64 payload) | 4.0m / 2.9m | 16.9m / 12.3m | 73.8m / 53.7m | 2.9h / 2.1h | 2.8h / 2.0h |
| FSQ 3 / 6 baud (base64 payload) | 86s / 43s | 6.0m / 3.0m | 26.2m / 13.1m | 61.7m / 30.8m | 59.4m / 29.7m |
| ARDOP 2000 (ARQ) | 7s / 1s | 29s / 5s | 2.1m / 21s | 5.0m / 49s | 4.8m / 47s |
| AX.25 1200 AFSK (connected) | 3s / 2s | 14s / 10s | 62s / 43s | 2.4m / 100s | 2.3m / 97s |
| KG-STV MSK 1200 (FEC / no FEC) | 3s / 1s | 11s / 5s | 47s / 24s | 111s / 55s | 107s / 53s |
| D-STAR DV slow data | 3s / 2s | 14s / 7s | 59s / 30s | 2.3m / 70s | 2.2m / 67s |
| VARA HF 500 | 2s / 1s | 8s / 5s | 33s / 21s | 77s / 48s | 74s / 47s |
| AX.25 9600 G3RUH | 2s / 0.2s | 6s / 0.8s | 28s / 3s | 67s / 8s | 64s / 8s |
| PACTOR 3 | 1s / 0.6s | 5s / 3s | 21s / 11s | 50s / 27s | 48s / 26s |
| VARA HF 2300 | 1.0s / 0.3s | 4s / 1s | 18s / 5s | 42s / 12s | 40s / 12s |
| HamDRM/EasyPal (B-16QAM / A-64QAM) | 0.8s / 0.2s | 3s / 1s | 15s / 4s | 34s / 10s | 33s / 10s |
| PACTOR 4 | 0.5s / 0.4s | 2s / 2s | 10s / 7s | 23s / 16s | 22s / 16s |
| M17 packet (4FSK 9600) | 0.3s / 0.3s | 1s / 1s | 6s / 6s | 15s / 13s | 14s / 13s |
| VARA FM wide | 0.2s / <0.1s | 0.8s / 0.3s | 4s / 1s | 8s / 3s | 8s / 3s |

### 5a-2. QSL card end to end, typical channel, including an estimated fixed overhead

Fixed overhead is an estimate, not a measurement. It covers ARQ connect, speed ramp-up and disconnect; the DRM lead-in; one JS8 frame of addressing; AX.25 SABM/UA plus TXDELAY. Use it as an order of magnitude.

| Link | fixed (est.) | SCRIBE template fields | SCRIBE best | SCRIBE raw | AVIF q40 320x256 | JPEG q60 320x256 | vs Robot36 / Scottie S1 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| JS8Call Normal (text, base64 payload) | 15s | 69s | 4.4m | 10.4m | 106.2m | 4.4h | 36s / 110s |
| FSQ 3 / 6 baud (base64 payload) | 3s | 22s | 91s | 3.7m | 37.7m | 93.3m | 36s / 110s |
| ARDOP 2000 (ARQ) | 15s | 17s | 22s | 32s | 3.3m | 7.7m | 36s / 110s |
| AX.25 1200 AFSK (connected) | 3s | 4s | 6s | 12s | 92s | 3.7m | 36s / 110s |
| KG-STV MSK 1200 (FEC / no FEC) | 3s | 4s | 6s | 10s | 71s | 2.8m | 36s / 110s |
| D-STAR DV slow data | 1s | 2s | 4s | 9s | 86s | 3.5m | 36s / 110s |
| VARA HF 500 | 12s | 12s | 14s | 17s | 59s | 2.1m | 36s / 110s |
| AX.25 9600 G3RUH | 1.5s | 2s | 3s | 5s | 42s | 102s | 36s / 110s |
| PACTOR 3 | 10s | 10s | 11s | 13s | 40s | 85s | 36s / 110s |
| VARA HF 2300 | 12s | 12s | 13s | 14s | 37s | 75s | 36s / 110s |
| HamDRM/EasyPal (B-16QAM / A-64QAM) | 8s | 8s | 9s | 10s | 29s | 60s | 36s / 110s |
| PACTOR 4 | 10s | 10s | 11s | 11s | 24s | 44s | 36s / 110s |
| M17 packet (4FSK 9600) | 0.5s | 0.6s | 0.9s | 1s | 10s | 23s | 36s / 110s |
| VARA FM wide | 5s | 5s | 5s | 5s | 10s | 18s | 36s / 110s |

### 5b. Analog SSTV (fixed time per frame, independent of content)

| Mode | seconds | resolution |
| --- | --- | --- |
| Robot 36 | 36 | 320x240 |
| Martin M2 | 58 | 320x256 |
| Robot 72 | 72 | 320x240 |
| PD90 | 90 | 320x256 |
| Scottie S1 | 110 | 320x256 |
| Martin M1 | 114 | 320x256 |
| PD120 | 126 | 640x496 |
| PD180 | 187 | 640x496 |
| PD290 | 289 | 800x616 |

Source: [sstv]. Add about 1 s for the VIS header. Analog SSTV degrades gracefully in noise, but small text becomes unreadable well before the picture does. The ICS-213 form isn't legible at any analog SSTV resolution: it needs about 640x800, which would take two or more PD290 frames (about 10 minutes).

## 6. Spline encodings (same curve, every form)

Each curve is fitted to a dense 'pen' input (600-700 samples) at about 1.5-2 grid-unit tolerance. Bytes are SCRIBE op bytes (MOVE + curve op + P_END). The error columns compare the binary round trip against the dense reference, in grid units.

| Curve | Encoding | bytes | max err | mean err |
| --- | --- | --- | --- | --- |
| freehand signature | polyline, all samples (P_LINES) | 608 | 1.88 | 0.26 |
| freehand signature | polyline, RDP 1.0 (P_LINES) | 241 | 2.14 | 0.44 |
| freehand signature | explicit cubics (P_CUBICS) | 435 | 2.06 | 0.41 |
| freehand signature | smooth cubics S (P_CUBIC+P_SCUBICS) | 296 | 2.06 | 0.41 |
| freehand signature | quadratics (P_QUADS) | 293 | 2.00 | 0.42 |
| freehand signature | Catmull-Rom through knots (P_CATMULL) | **151** | 2.09 | 0.40 |
| freehand signature | B-spline ctrl pts, LSQ fit (P_BSPLINE, n=113) | 233 | 1.92 | 0.33 |
| freehand signature | Catmull-Rom, SHIFT 1 (2-unit grid) | 153 | 2.51 | 0.61 |
| freehand signature | SVG path d, absolute C (text bytes) | 1635 | 2.06 | 0.41 |
| freehand signature | SVG path d, relative c (text bytes) | 1148 | 2.06 | 0.41 |
| freehand signature | *[knots=72, dense samples=600]* |  |  |  |
| coastline (organic) | polyline, all samples (P_LINES) | 709 | 1.63 | 0.26 |
| coastline (organic) | polyline, RDP 1.0 (P_LINES) | 154 | 1.67 | 0.39 |
| coastline (organic) | explicit cubics (P_CUBICS) | 262 | 1.86 | 0.45 |
| coastline (organic) | smooth cubics S (P_CUBIC+P_SCUBICS) | 181 | 1.86 | 0.45 |
| coastline (organic) | quadratics (P_QUADS) | 177 | 2.25 | 0.58 |
| coastline (organic) | Catmull-Rom through knots (P_CATMULL) | **94** | 1.80 | 0.44 |
| coastline (organic) | B-spline ctrl pts, LSQ fit (P_BSPLINE, n=136) | 280 | 1.87 | 0.24 |
| coastline (organic) | Catmull-Rom, SHIFT 1 (2-unit grid) | 95 | 1.91 | 0.55 |
| coastline (organic) | SVG path d, absolute C (text bytes) | 997 | 1.86 | 0.45 |
| coastline (organic) | SVG path d, relative c (text bytes) | 772 | 1.86 | 0.45 |
| coastline (organic) | *[knots=43, dense samples=700]* |  |  |  |
| wave train | polyline, all samples (P_LINES) | 648 | 1.15 | 0.28 |
| wave train | polyline, RDP 1.0 (P_LINES) | 203 | 1.27 | 0.39 |
| wave train | explicit cubics (P_CUBICS) | 206 | 1.58 | 0.16 |
| wave train | smooth cubics S (P_CUBIC+P_SCUBICS) | 143 | 1.58 | 0.16 |
| wave train | quadratics (P_QUADS) | 140 | 2.45 | 1.05 |
| wave train | Catmull-Rom through knots (P_CATMULL) | **74** | 1.53 | 0.18 |
| wave train | B-spline ctrl pts, LSQ fit (P_BSPLINE, n=106) | 219 | 2.34 | 0.35 |
| wave train | Catmull-Rom, SHIFT 1 (2-unit grid) | 76 | 1.53 | 0.15 |
| wave train | smooth quad T-chain (P_QUAD+P_TQUADS) | **75** | 1.07 | 0.22 |
| wave train | SVG path d, absolute C (text bytes) | 780 | 1.58 | 0.16 |
| wave train | SVG path d, relative c (text bytes) | 566 | 1.58 | 0.16 |
| wave train | *[knots=34, dense samples=640]* |  |  |  |

Findings:
* **Catmull-Rom through points (P_CATMULL)** is the best general freehand/organic primitive.
  It costs about 2 bytes per knot. At the same accuracy it is about 2.8x smaller than
  explicit cubics, about 2x smaller than smooth-cubic (S) chains, 1.6-2.7x smaller than an
  RDP-simplified polyline, and 8-11x smaller than SVG path text.
* **Smooth cubic chains (S)** save about 30% over explicit cubics. Explicit cubics use a
  handle-relative layout (c1-P0, e-P0, c2-e), so the handles are short deltas.
* **Smooth quadratic T-chains** tie with Catmull-Rom on regular waves (75 vs 74 B) and need no
  fitting: you send only the zero crossings.
* **B-splines** fitted by least squares need 2-3x more control points than Catmull-Rom
  needs knots, because a uniform B-spline doesn't pass through its control points. They suit
  shapes designed by hand in an editor (dragging a control polygon), not tracing.
* **SHIFT** (a coarse 2^n grid) only pays off when it lets deltas fall into the 4-bit nibble
  form. Dense pen strokes already get 1 byte per point at SHIFT 0 (608 B for 600 samples).

## 7. Audio: receiver-synthesized music vs sampled audio (same 20.5 s clip)

Demo `samples/xmas.*`: 8 bars of 'Jingle Bells' (glockenspiel melody, acoustic bass, tambourine) + a 300-1500 Hz chirp + CW 'MERRY XMAS 73' at 22 wpm. The clip starts on the tree's first rocking key (START_KEY) and lasts 20.5 s. The whole demo picture + animation + audio is 1,454 B raw, 835 B zstd (no dict).

| Encoding | bytes | avg bit/s | x SCRIBE raw |
| --- | --- | --- | --- |
| SCRIBE U chunk (notes + CW + chirp), raw | 309 | 121 | 1.0 |
| SCRIBE U chunk, zstd | 159 | 62 | 0.5 |
| Standard MIDI file (notes only, no CW/chirp) | 667 | 260 | 2.2 |
| Standard MIDI file, zstd | 186 | 73 | 0.6 |
| Codec2 700C (8 kHz speech codec) | 2,055 | 802 | 6.7 |
| Codec2 1200 | 3,079 | 1,202 | 10.0 |
| Codec2 3200 | 8,207 | 3,203 | 26.6 |
| Opus 6 kb/s mono (Ogg file) | 17,536 | 6,843 | 56.8 |
| Opus 12 kb/s mono (Ogg file) | 31,318 | 12,222 | 101.4 |
| Opus 24 kb/s mono (Ogg file) | 85,099 | 33,209 | 275.4 |
| WAV PCM 16-bit 22.05 kHz | 904,096 | 352,818 | 2925.9 |

Importing the .mid back gives a 278 B U chunk (notes only), so SCRIBE NOTES are about 2.4x smaller than SMF for the same notes (no per-event status/meta bytes, no note-off events, velocity only when it changes).

**Seconds to send (typical / optimistic), payload only:**

| Link | SCRIBE U zstd (159 B) | SCRIBE whole demo zstd (835 B) | .mid zstd (186 B) | Codec2 700C (2,055 B) | Opus 6k (17,536 B) |
| --- | --- | --- | --- | --- | --- |
| JS8Call Normal (text, base64 payload) | 3.3m / 2.4m | 17.4m / 12.7m | 3.9m / 2.8m | 42.8m / 31.1m | 6.1h / 4.4h |
| FSQ 3 / 6 baud (base64 payload) | 71s / 35s | 6.2m / 3.1m | 83s / 41s | 15.2m / 7.6m | 2.2h / 64.9m |
| ARDOP 2000 (ARQ) | 6s / 0.9s | 30s / 5s | 7s / 1s | 73s / 12s | 10.4m / 103s |
| AX.25 1200 AFSK (connected) | 3s / 2s | 15s / 10s | 3s / 2s | 36s / 25s | 5.1m / 3.5m |
| KG-STV MSK 1200 (FEC / no FEC) | 2s / 1s | 11s / 6s | 2s / 1s | 27s / 14s | 3.9m / 117s |
| D-STAR DV slow data | 3s / 1s | 14s / 7s | 3s / 2s | 34s / 17s | 4.9m / 2.5m |
| VARA HF 500 | 1s / 0.9s | 8s / 5s | 2s / 1s | 19s / 12s | 2.7m / 102s |
| AX.25 9600 G3RUH | 1s / 0.2s | 7s / 0.8s | 1s / 0.2s | 16s / 2s | 2.3m / 17s |
| PACTOR 3 | 1.0s / 0.5s | 5s / 3s | 1s / 0.6s | 12s / 7s | 105s / 56s |
| VARA HF 2300 | 0.8s / 0.2s | 4s / 1s | 0.9s / 0.3s | 10s / 3s | 88s / 26s |
| HamDRM/EasyPal (B-16QAM / A-64QAM) | 0.7s / 0.2s | 3s / 1s | 0.8s / 0.2s | 8s / 3s | 72s / 22s |
| PACTOR 4 | 0.4s / 0.3s | 2s / 2s | 0.5s / 0.4s | 6s / 4s | 48s / 34s |
| M17 packet (4FSK 9600) | 0.3s / 0.3s | 1s / 1s | 0.3s / 0.3s | 4s / 3s | 31s / 28s |
| VARA FM wide | 0.2s / <0.1s | 0.8s / 0.3s | 0.2s / <0.1s | 2s / 0.8s | 18s / 7s |

Caveats:

* This is not like-for-like. Opus and Codec2 send *any* sound; SCRIBE sends a score that the receiver plays on its own synth. That works for jingles, IDs, alert tones and CW, but not for voice or recorded music.
* Codec2 is a speech vocoder. It models a single voiced pitch, so chords, bells and percussion are expected to come out badly (listen: `samples/xmas_codec2_700C_decoded.wav`). Opus at 6 kb/s is narrowband but music-capable (`samples/xmas_opus_6k.opus`). Opus is VBR and in an Ogg container, so files run above the nominal bitrate × duration (6k: 17.5 KB vs 15.4 KB nominal).
* Timbre depends on the receiver's synth (General MIDI fixes the instrument family, not the sound). One tempo per clip. CW and chirps cannot be exported to .mid.

## 8. Phase 2: extensibility, records, 3D and other commands

**Stream header.** version byte, caps, libset: **3 bytes** on the air in the default case (was 5 with the two-byte `VR` magic; +1 more if caps ≥ 128, e.g. pages/raster/interactive). The *file form* adds an 8-byte PNG-style magic (`89 53 43 52 42 0D 0A 1A`): **11 bytes** on disk, nothing extra on the air. An explicit list of all 9 versioned libraries instead costs 40 bytes.

**Phase-2 samples** (bytes; zstd+dict uses the phase-1 dictionary, which never saw these):

| Sample | SCRIBE raw | zstd | zstd+dict | caps | chunks |
| --- | --- | --- | --- | --- | --- |
| tree3d | 764 | 603 | 570 | 0x1d | H 91, D 448, A 20, u 202 |
| tower3d | 491 | 413 | 375 | 0x15 | H 71, D 378, A 39 |
| map_overlay | 222 | 231 | 228 | 0x41 | H 30, D 189 |
| orbit | 246 | 255 | 255 | 0x61 | H 24, D 151, r 68 |
| chart | 451 | 460 | 437 | 0x21 | H 9, D 16, r 423 |
| qr_card | 257 | 194 | 182 | 0x121 | H 24, D 182, r 47 |
| features | 1409 | 1177 | 1155 | 0x81 | H 150, D 1255 |
| schematic | 318 | 310 | 290 | 0x1 | H 9, D 306 |
| multipage | 580 | 453 | 424 | 0x341 | H 34, D 522, G 20 |

**3D animations vs video** (same render):

| Animation | SCRIBE | GIF 320x256 15 fps | MP4 H.264 320x256 crf28 | one AVIF frame |
| --- | --- | --- | --- | --- |
| 3D tree, 6 s loop (+ jingle audio: total 764 B) | 562 | 476,103 | 42,934 | 3,122 |
| Lattice tower + turning yagi, 12 s loop | 491 | 751,661 | 96,120 | 1,888 |

On VARA HF 2300 (typical 200 B/s) the tree with music takes 4s; the 6 s MP4 without sound takes 3.6m. On AX.25 1200 (57 B/s): 13s vs 12.6m.

**Typed records vs their usual text form** (record op bytes; text is what you would otherwise send):

| Record | SCRIBE bytes | text bytes | text form | ratio |
| --- | --- | --- | --- | --- |
| GEO | 20 | 36 | decimal text | 1.8x |
| GRID | 6 | 6 | locator text | 1.0x |
| META | 44 | 117 | JSON | 2.7x |
| VCARD | 54 | 135 | vCard 4.0 | 2.5x |
| APRS | 33 | 56 | APRS info field (uncompressed wx) | 1.7x |
| QSO | 38 | 149 | ADIF .adi record | 3.9x |
| SCHED | 76 | 189 | CSV | 2.5x |
| DATASET | 83 | 306 | CSV | 3.7x |
| ORBIT | 64 | 152 | 3-line TLE | 2.4x |
| QR (QSO URL) | 30 | 205 | smallest PNG of the same QR (v2, 1 px/module) | 6.8x |

The ORBIT record rebuilds the exact TLE lines, checksums included (tested). Compressed APRS (base-91) would be about 13 bytes for the position alone; the SCRIBE record carries position plus 9 weather fields in 33 bytes.

**Short-text coder (STX1) on ICS-213 field data** (the F message; the template is cached):

| Encoding of the 15 field values | bytes |
| --- | --- |
| UTF-8 text only | 463 |
| F message, raw strings | 487 |
| F message raw, zstd | 368 |
| F message raw, zstd + std dict | 350 |
| **F message, STX1** | 282 |
| F message STX1, then zstd | 291 |

STX1 saves 42% on the canonical message, which is not in the model's training text, and beats zstd with the dictionary on short messages, because zstd finds few repeats to match inside a few hundred bytes of text. On 20 generated variants it saves 49% (optimistic: their word list overlaps the phrasebook). Very short fields (calls, RST) are sent raw automatically: the QSL field message goes 45 → 40 B.

**Signature.** An Ed25519 SIG record (8-byte key id, 64-byte signature) adds 86 bytes to the 488-byte QSL. Verifies: True; with one bit flipped: False.

**Audio pattern loops** (PATDEF/PLAY): Jingle Bells clip 309 → 202 bytes, same notes.

**SCRIBE ASM**: the QSL is 488 B binary and 1,900 B as assembly text (790 B zstd). assemble(disassemble(x)) == x for every sample.

**Extension handling demo** (`samples/p2/ext_demo*`): strict decoder → "rejected: unknown must-understand extension op 901"; best-effort viewer renders the known parts with an INCOMPLETE badge; the unknown ancillary chunk is skipped silently.

**`--robust` vs full dictionary** (per-chunk min of uncompressed or plain zstd, vs zstd with the standard dictionary). A `--robust` stream stays fully decodable if the receiver has a different dictionary or none at all; a dictionary-compressed stream cannot open those chunks without a matching library 4. Field messages are already short, so compression does not help. The last column (zstd + dictionary over the whole stream) is only a transport-level comparison: SCRIBE no longer defines a whole-stream container.

| Stream | raw SCRIBE | --robust | per-chunk + dict | whole-stream zstd+dict (transport) |
| --- | --- | --- | --- | --- |
| QSL card (H+D) | 488 | 437 | 223 | 198 |
| ICS-213 form (H+D) | 786 | 709 | 370 | 342 |
| QSL template (cached T) | 453 | 397 | 177 | 173 |
| ICS-213 template (cached T) | 482 | 418 | 94 | 93 |
| QSL field message (F) | 43 | 43 | 43 | 52 |
| ICS-213 field message (F) | 285 | 285 | 285 | 294 |

On the QSL, `--robust` is 437 B against 488 B raw (51 B saved) and 198 B for whole-stream zstd+dict (+239 B to survive a mismatch). On ICS-213: 709 B `--robust` vs 786 B raw vs 342 B whole-stream zstd+dict. The library-mismatch notice (render with the local copy, overlay the wording, placeholder box for an unknown symbol) is `samples/p2/lib_mismatch.png`.

## 9. Maps: waypoints, routes, tracks, areas, range rings, projections (SPEC section 15)

New records (WPT, ROUTE, GTRACK, AREA) and 14 drawing ops (waypoint/route/track/area drawing, range rings, great-circle / rhumb lines, bearing rays, lat-lon and Maidenhead grids, scale bar, north arrow, legend, coordinate labels in DD/DDM/DMS/UTM/MGRS/Maidenhead, text, optional label collision avoidance), Web Mercator and azimuthal equidistant projections, a 49-symbol waypoint library (APRS-style codes and GPX names), and GPX/KML import and export. All are length-prefixed, so an older decoder skips them.

Demos (fictional scenario, offline: no basemap tiles for the local map): [`samples/p3/sar.png`](samples/p3/sar.png) (SAR/ARES: 9 waypoints, a 3-leg route with distance/bearing labels, a 90-minute 540-fix track coloured by elevation, a hatched search area with a 3x3 sector grid, range rings from a repeater, MGRS coordinate, scale bar, north arrow, legend) and [`samples/p3/ham.png`](samples/p3/ham.png) (azimuthal equidistant centred on FN42ab, whole globe, Maidenhead field grid, 5000 km rings, great-circle lines with distance and bearing to JN58, PM95, QF56, JF96, GG87, BL11 and RE78, beam heading ray).

**Bytes** (a `.sbrd` stream including header; *records only* = just the data, no picture; GPX written with 6-decimal coordinates from the unquantised source, minified):

| Item | SCRIBE raw | SCRIBE `--robust` | GPX (min) | GPX gzip | GPX zstd-19 | KML zstd-19 |
| --- | --- | --- | --- | --- | --- | --- |
| SAR data only (9 wpt, route, 540-fix track) | 2061 | 1640 | 54345 | 7211 | 4546 | 3161 |
| same, track simplified to 5 m | 1115 | 995 | - | - | - | - |
| SAR map as drawn (data + picture) | 2378 | 1957 | - | - | - | - |
| Ham map (AEQD, land basemap, 7 lines) | 450 | 376 | - | - | - | - |

The SAR data is **26x smaller than minified GPX** (raw SCRIBE), **2.8x smaller than GPX+zstd-19** (`--robust`), and the finished map with its drawing instructions (1957 B) is still smaller than the GPX with zstd (4546 B). The picture itself costs 317 B: labels, leg distances, ring radii, grid and furniture are computed at the receiver.

**Recorded track, 540 fixes at 10 s** (synthetic walk with 2 m GPS noise; SCRIBE quantises to 1e-5 deg = 1.1 m and 0.1 m elevation; the GPX baseline keeps the unquantised 6-decimal coordinates; for simplified tracks the GPX holds the same retained fixes):

| Track | fixes | max error | SCRIBE raw | SCRIBE robust | GPX min | GPX gzip | GPX zstd-19 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| full (1e-5 deg, 0.1 m ele) | 540 | - | 1644 | 1203 | 52544 | 6674 | 3995 |
| ele 1 m | 540 | - | 1644 | 1036 | 52544 | 6674 | 3995 |
| DP 2 m | 303 | 1.99 m | 1287 | 855 | 29555 | 3999 | 2524 |
| DP 5 m | 151 | 4.94 m | 698 | 602 | 14811 | 2199 | 1509 |
| DP 10 m | 46 | 9.93 m | 315 | 315 | 4626 | 895 | 720 |
| DP 25 m | 11 | 21.87 m | 117 | 117 | 1231 | 395 | 371 |

**Seconds to send** (typical / optimistic throughput from section 5), payload only:

| Link | SCRIBE SAR map (full, robust) (1,957 B) | SCRIBE SAR records only (1,640 B) | GPX+zstd (SAR data) (4,546 B) | GPX (min) (54,345 B) | SCRIBE ham map (full, robust) (376 B) |
| --- | --- | --- | --- | --- | --- |
| JS8Call Normal (text, base64 payload) | 40.8m / 29.7m | 34.2m / 24.8m | 94.7m / 68.9m | 18.9h / 13.7h | 7.8m / 5.7m |
| FSQ 3 / 6 baud (base64 payload) | 14.5m / 7.2m | 12.1m / 6.1m | 33.7m / 16.8m | 6.7h / 3.4h | 2.8m / 84s |
| AX.25 1200 AFSK (connected) | 34s / 24s | 29s / 20s | 80s / 55s | 15.9m / 10.9m | 7s / 5s |
| KG-STV MSK 1200 (FEC / no FEC) | 26s / 13s | 22s / 11s | 61s / 30s | 12.1m / 6.0m | 5s / 3s |
| VARA HF 500 | 18s / 11s | 15s / 10s | 42s / 26s | 8.4m / 5.3m | 3s / 2s |
| AX.25 9600 G3RUH | 16s / 2s | 13s / 2s | 36s / 4s | 7.2m / 54s | 3s / 0.4s |
| VARA HF 2300 | 10s / 3s | 8s / 2s | 23s / 7s | 4.5m / 80s | 2s / 0.6s |
| VARA FM wide | 2s / 0.7s | 2s / 0.6s | 5s / 2s | 54s / 20s | 0.4s / 0.1s |

Caveats:

* GPX has no picture, and a SCRIBE SAR map carries one; the fair comparison is the records-only row.
* The track is synthetic (heading steered toward targets, 2 m Gaussian GPS noise, smooth elevation), not a real log. Absolute sizes will differ on real logs in both formats; treat the ratios as indicative.
* The ham map has no data beyond the centre and seven grids; the land comes from library 8, so the whole picture is a few hundred bytes. That only holds when the receiver has the libraries (see section 8 on mismatches).
* Geodesy is WGS84 ellipsoidal (Karney, via `geographiclib`; verified against its documented example, the GDA94 manual's Flinders-Buninyong line and PROJ's independent implementation to < 1 micrometre). A sphere (R = 6371.0088 km, up to 0.5% off) and rhumb lines are explicit options. UTM and MGRS are WGS84 and match pyproj to 0.2 micrometres and the `mgrs` package to 1 m rounding.
* Magnetic declination (WMM2025), contour layers and the precision selector are described below; OSM tiles are still not part of this version.

### 9.1 Precision levels, declination and layers

**Precision selector.** One byte announced by a flag bit gives a record (or a coordinate draw op) its own coordinate unit (1e-5 / 1e-6 / 1e-7 / 1e-8 degree = 1.1 m / 11 cm / 1.1 cm / 1.1 mm), elevation unit (0.1 m / 0.01 m / 1 m / 1 mm), time unit (1 s / 0.1 s / 0.01 s / 1 ms) and optionally a datum code. The default (1.1 m, 0.1 m, 1 s, WGS84) has no byte at all. One waypoint costs 35 B at the default, 38 B fine, 41 B survey and 42 B with a datum code.

**Byte cost on the SAR data** (540-fix track regenerated *unrounded* with 2 m GPS noise, so the finer levels spend bits on real noise, the worst case; RTK-quality tracks cost less):

| Level | coordinate unit | elevation | time | track only (raw / robust) | track B per fix | vs standard | all SAR records (raw / robust) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| standard | 1.1132 m | 0.1 m | 1 s | 1,660 / 1,194 | 2.21 | +0% | 2,038 / 1,600 |
| fine | 0.1113 m | 0.01 m | 0.1 s | 2,465 / 2,094 | 3.88 | +48% | 2,876 / 2,483 |
| survey | 0.0111 m | 0.001 m | 0.001 s | 3,240 / 2,925 | 5.42 | +95% | 3,684 / 3,338 |

One resolution at a time (track raw bytes, the other two at the default): coordinates 1e-05 deg (1.11 m): 1,660, 1e-06 deg (0.111 m): 2,187, 1e-07 deg (0.0111 m): 2,725, 1e-08 deg (0.00111 m): 3,071; elevation 0.1 m: 1,660, 0.01 m: 1,938, 1 m: 1,392, 0.001 m: 2,173; time 1 s: 1,660, 0.1 s: 1,662, 0.01 s: 1,663, 0.001 s: 1,664. Each extra coordinate digit costs about 1 B per fix when the noise is larger than the step; time is almost free because a regular interval is sent once.

**Declination.** The sender sets a flag (label bearings magnetic) or adds the diagram op (4-5 B); the receiver evaluates WMM2025 for the map centre and date (`samples/p3/sar.png`, top right). All 100 rows of NOAA's official WMM2025 test file match to 0.01 degree. **Layers.** `MLAYER` names a receiver-side layer (contours 20 m here) in about 5 B and sends no geometry; the contours in `samples/p3/sar.png` come from a 0.3 MB SRTM crop installed at the receiver. A receiver without the layer draws a grid and a notice.

## 10. SCRIBE in QR codes (`scribe qr`, `scribe qr-decode`)

A QR code holds the **file form** (magic included) in byte mode; the encoder picks the smallest version (1-40) for the chosen ECC level (default M). Each PNG below was scanned back with zxing-cpp and compared byte for byte with the original. Data that does not fit version 40 becomes a sequence of codes built from the stream's own chunks (each code is a complete SCRIBE file; any scan order). Images: [`samples/qr/`](samples/qr/), including [`qsl_card_with_rig_qr.png`](samples/qr/qsl_card_with_rig_qr.png) (a QSL card whose QR is the rig schematic).

| Sample | file form | ECC L | ECC M | ECC Q | ECC H | scan round trip |
| --- | --- | --- | --- | --- | --- | --- |
| QSL template | 461 B | v15 | v17 | v20 | v23 | all OK |
| QSL card (full) | 496 B | v15 | v17 | v21 | v24 | all OK |
| QRP TX schematic (netlist) | 313 B | v11 | v13 | v16 | v19 | all OK |
| QRP TX schematic (with wires) | 343 B | v12 | v14 | v17 | v20 | all OK |
| Ham map (AEQD, FN42ab) | 458 B | v14 | v17 | v20 | v23 | all OK |
| 3D tree animation | 772 B | v19 | v22 | v27 | v31 | all OK |
| Tree + Jingle Bells (picture, animation, audio) | 1462 B | v27 | v32 | v38 | 2 codes (v29, v34) | all OK |
| SAR map with 540-fix track | 2386 B | v36 | 2 codes (v15, v38) | does not fit (one record is bigger than a code) | does not fit (one record is bigger than a code) | all OK |

v13 = 69x69 modules, v20 = 97x97, v40 = 177x177. The 8-byte file magic raises the needed version in about 1 of 5 cases. A phone's built-in scanner shows the bytes as garbage; use `scribe qr-decode` or a SCRIBE reader (the magic identifies the data).

## Sources

* [sstv] https://en.wikipedia.org/wiki/Slow-scan_television (mode table; PD timings from G4IJE)
* [wlsim] https://winlink.org/sites/default/files/a_winlink_digital_mode_performance_comparison_based_on_the_ionis_sim_hf_vhf_channel_simulator_-_july_5_2020_0.pdf (N5TW, net bytes/min after FEC+ARQ)
* [vara] https://www.sigidwiki.com/wiki/VARA_HF (speed level table)
* [ardop] https://winlink.org/sites/default/files/downloads/_ardop_specification.pdf
* [wb2osz] https://raw.githubusercontent.com/wb2osz/direwolf/master/doc/Why-is-9600-only-twice-as-fast-as-1200.pdf
* [tarpn] https://tarpn.net/t/nino-tnc/n9600a/n9600a_info.html
* [dsstv] https://sstv-handbook.com/download/sstv_10.pdf (HamDRM rate table 10.2, RDFT table 10.1)
* [easypal] https://groups.google.com/g/aus.radio.amateur.digital/c/qBqkHeF0rpU (EasyPal default B/2.5k/16QAM)
* [kgstv] https://www.sigidwiki.com/images/7/73/KG-STV_Readme.pdf
* [m17] https://spec.m17project.org/files/M17_spec.pdf
* [dstar] https://www.qsl.net/k/kb9mwr/projects/dv/dstar/Slow%20Data.pdf
* [js8] https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html
* [fsq] https://www.qsl.net/zl1bpu/MFSK/FSQweb.htm
* AVIF/WebP/JPEG are from Pillow 11 (libavif/libwebp/libjpeg-turbo); zstd is from python-zstandard (level 19).
