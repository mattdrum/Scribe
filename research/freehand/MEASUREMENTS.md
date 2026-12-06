# Fixed corpus and measurements

The fixed five drawings use a 320 × 200 grid and a two-unit tolerance. All byte counts use the packaged WASM writer and include one standalone V1 stream with drawing ops, raw D chunk and CRC. “Raw” and “simple” are hypothetical encodings of rounded XY positions as path lines. Pressure and time are excluded from these baselines. The editor sends neither baseline.

## Curve comparison

Time is from Node 24.22.3 on Linux x64. Fit time includes candidate generation, recognition and measuring candidate bytes. Encode time is the median of ten warmed batches of 32 calls to encode the selected drawing. Times vary with hardware and runtime load. Physical Android measurements are pending.

| Drawing | Simplifier | Raw pts / B | Simple pts / B | Fit | Fit B | Shape offer / B | Max / upper bound / RMS (grid) | Fit + match ms | Encode ms |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | ---: | ---: |
| K2XYZ fictional signature | RDP | 81 / 184 | 17 / 54 | B-spline | 114 | — | 0.88 / 1.27 / 0.30 | 69.0 | 0.028 |
| K2XYZ fictional signature | VW | 81 / 184 | 62 / 145 | Cubic | 173 | — | 1.52 / 1.91 / 0.49 | 28.7 | 0.032 |
| Arrow | RDP | 53 / 126 | 5 / 32 | B-spline | 38 | Arrow / 27 | 1.47 / 1.86 / 0.33 | 7.4 | 0.011 |
| Arrow | VW | 53 / 126 | 17 / 54 | Cubic | 68 | Arrow / 27 | 0.75 / 1.14 / 0.30 | 6.9 | 0.017 |
| Circle | RDP | 83 / 107 | 21 / 64 | B-spline | 37 | Circle / 25 | 1.26 / 1.65 / 0.63 | 16.2 | 0.011 |
| Circle | VW | 83 / 107 | 53 / 128 | B-spline | 37 | Circle / 25 | 1.26 / 1.65 / 0.63 | 15.6 | 0.011 |
| Filled freehand blob | RDP | 95 / 119 | 22 / 66 | B-spline | 57 | Ellipse / 27 | 1.51 / 1.89 / 0.57 | 24.8 | 0.014 |
| Filled freehand blob | VW | 95 / 119 | 49 / 120 | B-spline | 57 | Ellipse / 27 | 1.51 / 1.89 / 0.57 | 14.8 | 0.014 |
| Lantern map outline | RDP | 86 / 195 | 21 / 63 | B-spline | 94 | Ellipse / 27 | 1.23 / 1.62 / 0.46 | 25.0 | 0.018 |
| Lantern map outline | VW | 86 / 195 | 67 / 157 | B-spline | 200 | Ellipse / 27 | 1.01 / 1.40 / 0.26 | 24.5 | 0.032 |

RDP retained fewer points on all five drawings. It produced smaller fitted streams for the signature, arrow and outline, and tied VW on the circle and blob. The 37 B circle fit and 25 B parametric circle illustrate the difference between preserving ink and accepting a shape. The 27 B ellipse offers on the blob and map outline change their meaning.

## Shape and symbol recognition

The revised recognizer gave 17 exact offers on 27 target drawings (63.0%), ten abstentions and zero wrong-class offers. All 15 out-of-vocabulary drawings were declined. That is 32/42 correct offers or rejections (76.2%). This is the fixed review corpus used to identify the changes. The eight ideal-geometry controls are reported separately.

| Cumulative change | Exact / 27 | Neighbour | Abstained on targets | False offers / 15 |
| --- | ---: | ---: | ---: | ---: |
| Original e2e4e43 | 13 | 3 | 11 | 1 |
| Aspect ratio and measured corner radius | 16 | 0 | 11 | 1 |
| Stricter Check acceptance | 16 | 0 | 11 | 0 |
| Two-stroke intersection and one-end arrow flare | 17 | 0 | 10 | 0 |

The last gain was s10’s arrow. All three human X examples are single continuous traces. The new intersection test requires two observed pen strokes. All six radio/tent doodles remained abstentions. As an additional check, the first slow, medium and fast drawings of nine out-of-vocabulary classes (braces, square brackets, caret, delete, pigtail, question mark and V) from UW participants s04, s07 and s08 gave 7/81 false offers, down from 14/81. No previously rejected drawing in that check gained an offer.

The gesture table uses open, unfilled contours for the line and curve baselines, preserving pen lifts. It measures recognizer time for every sample and encoder time for an offered shape using six warmed batches of 16. A dash marks an abstention or an unavailable fit. The third radio drawing contains a single-point pen lift, so a full curve baseline is unavailable.

| Human trace | Expected | Offered | Raw B | Fitted B | Offered B | Match ms | Encode offer ms |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| s03/arrow01 | Arrow | Arrow | 164 | 82 | 27 | 1.09 | 0.009 |
| s03/check01 | Check | Check | 80 | 49 | 25 | 0.89 | 0.009 |
| s03/circle01 | Circle | Circle | 95 | 64 | 26 | 2.83 | 0.009 |
| s03/rectangle01 | Rectangle | Rectangle | 274 | 62 | 29 | 3.23 | 0.009 |
| s03/triangle01 | Triangle | Triangle | 134 | 201 | 27 | 2.62 | 0.009 |
| s03/star01 | Star | Star | 304 | 88 | 32 | 2.37 | 0.009 |
| s03/x01 | X | — | 180 | 54 | — | 1.08 | — |
| s03/pigtail01 | Other | — | 174 | 76 | — | 1.26 | — |
| s03/caret01 | Other | — | 178 | 47 | — | 1.24 | — |
| s03/question_mark01 | Other | — | 88 | 47 | — | 1.15 | — |
| s03/v01 | Other | — | 96 | 51 | — | 1.21 | — |
| s03/delete_mark01 | Other | — | 181 | 65 | — | 0.87 | — |
| s06/arrow01 | Arrow | Arrow | 91 | 54 | 28 | 1.04 | 0.010 |
| s06/check01 | Check | Check | 105 | 45 | 26 | 0.83 | 0.008 |
| s06/circle01 | Circle | Circle | 93 | 64 | 26 | 2.49 | 0.009 |
| s06/rectangle01 | Rectangle | Rectangle | 219 | 55 | 27 | 2.92 | 0.009 |
| s06/triangle01 | Triangle | Triangle | 175 | 74 | 26 | 2.80 | 0.011 |
| s06/star01 | Star | Star | 273 | 101 | 32 | 2.53 | 0.008 |
| s06/x01 | X | — | 150 | 46 | — | 1.20 | — |
| s06/pigtail01 | Other | — | 178 | 90 | — | 1.04 | — |
| s06/caret01 | Other | — | 83 | 60 | — | 1.23 | — |
| s06/question_mark01 | Other | — | 129 | 45 | — | 1.09 | — |
| s06/v01 | Other | — | 79 | 39 | — | 1.29 | — |
| s06/delete_mark01 | Other | — | 185 | 71 | — | 1.05 | — |
| s10/arrow01 | Arrow | Arrow | 147 | 64 | 26 | 1.16 | 0.008 |
| s10/check01 | Check | Check | 99 | 59 | 26 | 0.91 | 0.010 |
| s10/circle01 | Circle | Circle | 136 | 83 | 26 | 4.70 | 0.010 |
| s10/rectangle01 | Rectangle | — | 155 | 71 | — | 3.42 | — |
| s10/triangle01 | Triangle | Triangle | 136 | 57 | 26 | 3.82 | 0.008 |
| s10/star01 | Star | Star | 248 | 184 | 34 | 2.26 | 0.009 |
| s10/x01 | X | — | 125 | 53 | — | 1.29 | — |
| s10/pigtail01 | Other | — | 115 | 54 | — | 1.11 | — |
| s10/caret01 | Other | — | 99 | 50 | — | 1.21 | — |
| s10/question_mark01 | Other | — | 117 | 50 | — | 1.36 | — |
| s10/v01 | Other | — | 104 | 47 | — | 1.02 | — |
| s10/delete_mark01 | Other | — | 129 | 59 | — | 0.92 | — |
| quickdraw/tent-1 | Tent | — | 54 | 72 | — | 1.28 | — |
| quickdraw/tent-2 | Tent | — | 96 | 144 | — | 1.02 | — |
| quickdraw/tent-3 | Tent | — | 60 | 86 | — | 2.45 | — |
| quickdraw/radio-1 | Radio | — | 60 | 88 | — | 5.05 | — |
| quickdraw/radio-2 | Radio | — | 141 | 198 | — | 7.06 | — |
| quickdraw/radio-3 | Radio | — | 301 | — | — | 0.46 | — |

### Generated geometry controls

These exact outlines check representability and placement. Human accuracy for these individual geometry styles remains unmeasured where a human class is absent.

| Control | Expected | Offered | Raw B | Fitted B | Offered B | Match ms | Encode offer ms |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| geometry/Line | Line | Line | 25 | 28 | 22 | 1.65 | 0.008 |
| geometry/Double arrow | Double arrow | Double arrow | 38 | 50 | 27 | 1.99 | 0.008 |
| geometry/Rounded box | Rounded box | Rounded box | 70 | 76 | 27 | 4.73 | 0.009 |
| geometry/Tent | Tent | Tent | 42 | 54 | 27 | 1.85 | 0.009 |
| geometry/Radio | Radio | Radio | 209 | 108 | 27 | 1.11 | 0.009 |
| geometry/Flag | Flag | Flag | 37 | 48 | 27 | 1.57 | 0.009 |
| geometry/First aid | First aid | First aid | 46 | 68 | 27 | 4.35 | 0.010 |
| geometry/Radio beacon | Radio beacon | Radio beacon | 48 | 61 | 27 | 1.43 | 0.009 |

## Sources and reproducibility

The shape benchmark uses published, anonymous XY strokes. The 36 UW samples are the first medium-speed trace of twelve named classes from participants s03, s06 and s10 of the $1 gesture study. Early threshold work used other participants. Geometric templates are hand-specified. The six Google Quick, Draw! samples are the first three drawings in each of the simplified tent and radio files. The study extracts stroke coordinates and discards dates and other source metadata. The five compact-fit fixtures are generated fictional geometry. K2XYZ is a synthetic pen flourish and Lantern is a fictional map outline. [UW gesture archive](https://depts.washington.edu/acelab/proj/dollar/xml.zip) · [Gesture study and references](https://depts.washington.edu/acelab/proj/dollar/index.html) · [Google Quick, Draw! data, Google, Inc., CC BY 4.0](https://github.com/googlecreativelab/quickdraw-dataset#license) · [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/)

The checked-in XY corpus has SHA-256 `967859ca6b61e032886f5811216d4002e98dc8e47ff51fa033f6d1214cfc4852`. The preparation script accepts the UW ZIP and the first 8 KiB of each simplified NDJSON file in tent, radio order. It verifies the UW archive digest. After extracting, run the offline Node benchmark or use the APK benchmark to reproduce the counts. [Extraction script](prepare_corpus.py) · [Fixed five drawings](../../app/web/freehand/corpus.mjs) · [Timing implementation](../../app/web/freehand/bench.mjs)
