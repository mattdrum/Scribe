# Fixed corpus and measurements

The fixed five drawings use a 320 × 200 grid and a two-unit tolerance. All byte counts use the packaged WASM writer and include one standalone V1 stream with drawing ops, raw D chunk and CRC. “Raw” and “simple” are hypothetical encodings of rounded XY positions as path lines. Pressure and time are excluded from these baselines. The editor sends neither baseline.

## Curve comparison

Time is from Node 24.22.3 on Linux x64. Fit time includes candidate generation, recognition and measuring candidate bytes. Encode time is the median of ten warmed batches of 32 calls to encode the selected drawing. Times vary with hardware and runtime load. Physical Android measurements are pending.

| Drawing | Simplifier | Raw pts / B | Simple pts / B | Fit | Fit B | Shape offer / B | Max / upper bound / RMS (grid) | Fit + match ms | Encode ms |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | ---: | ---: |
| K2XYZ fictional signature | RDP | 81 / 184 | 17 / 54 | B-spline | 114 | — | 0.88 / 1.27 / 0.30 | 142.3 | 0.031 |
| K2XYZ fictional signature | VW | 81 / 184 | 62 / 145 | Cubic | 173 | — | 1.52 / 1.91 / 0.49 | 29.3 | 0.032 |
| Arrow | RDP | 53 / 126 | 5 / 32 | B-spline | 38 | — | 1.47 / 1.86 / 0.33 | 19.9 | 0.013 |
| Arrow | VW | 53 / 126 | 17 / 54 | Cubic | 68 | — | 0.75 / 1.14 / 0.30 | 15.3 | 0.025 |
| Circle | RDP | 83 / 107 | 21 / 64 | B-spline | 37 | Circle / 25 | 1.26 / 1.65 / 0.63 | 16.0 | 0.013 |
| Circle | VW | 83 / 107 | 53 / 128 | B-spline | 37 | Circle / 25 | 1.26 / 1.65 / 0.63 | 15.9 | 0.011 |
| Filled freehand blob | RDP | 95 / 119 | 22 / 66 | B-spline | 57 | Ellipse / 27 | 1.51 / 1.89 / 0.57 | 22.0 | 0.014 |
| Filled freehand blob | VW | 95 / 119 | 49 / 120 | B-spline | 57 | Ellipse / 27 | 1.51 / 1.89 / 0.57 | 14.1 | 0.014 |
| Lantern map outline | RDP | 86 / 195 | 21 / 63 | B-spline | 94 | Ellipse / 27 | 1.23 / 1.62 / 0.46 | 23.7 | 0.019 |
| Lantern map outline | VW | 86 / 195 | 67 / 157 | B-spline | 200 | Ellipse / 27 | 1.01 / 1.40 / 0.26 | 22.5 | 0.033 |

RDP retained fewer points on all five drawings. It produced smaller fitted streams for the signature, arrow and outline, and tied VW on the circle and blob. The 37 B circle fit and 25 B parametric circle illustrate the difference between preserving ink and accepting a shape. The 27 B ellipse offers on the blob and map outline change their meaning.

## Shape and symbol recognition

Exact-class accuracy on target drawings was 13/27 (48.1%). There were three wrong offers on target drawings (two circle → ellipse and one rectangle → rounded box) and eleven abstentions. The false-offer rate on out-of-vocabulary drawings was 1/15 (6.7%): a question-mark trace suggested Check. Across all 42 human traces, 13 correct offers plus 14 correct rejections give 27/42 (64.3%). These are offer rates before the operator makes a choice. The eight ideal-geometry controls are excluded from the human rates.

The gesture table uses open, unfilled contours for the line and curve baselines, preserving pen lifts. It measures recognizer time for every sample and encoder time for an offered shape using six warmed batches of 16. A dash marks an abstention or an unavailable fit. The third radio drawing contains a single-point pen lift, so a full curve baseline is unavailable.

| Human trace | Expected | Offered | Raw B | Fitted B | Offered B | Match ms | Encode offer ms |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| s03/arrow01 | Arrow | Arrow | 164 | 82 | 27 | 1.97 | 0.009 |
| s03/check01 | Check | Check | 80 | 49 | 25 | 0.83 | 0.009 |
| s03/circle01 | Circle | Ellipse | 95 | 64 | 27 | 2.29 | 0.009 |
| s03/rectangle01 | Rectangle | Rectangle | 274 | 62 | 29 | 3.16 | 0.009 |
| s03/triangle01 | Triangle | Triangle | 134 | 201 | 27 | 3.00 | 0.008 |
| s03/star01 | Star | Star | 304 | 88 | 32 | 2.83 | 0.009 |
| s03/x01 | X | — | 180 | 54 | — | 1.00 | — |
| s03/pigtail01 | Other | — | 174 | 76 | — | 0.93 | — |
| s03/caret01 | Other | — | 178 | 47 | — | 1.24 | — |
| s03/question_mark01 | Other | Check | 88 | 47 | 26 | 0.93 | 0.009 |
| s03/v01 | Other | — | 96 | 51 | — | 1.58 | — |
| s03/delete_mark01 | Other | — | 181 | 65 | — | 0.87 | — |
| s06/arrow01 | Arrow | Arrow | 91 | 54 | 28 | 1.16 | 0.009 |
| s06/check01 | Check | Check | 105 | 45 | 26 | 0.80 | 0.008 |
| s06/circle01 | Circle | Ellipse | 93 | 64 | 27 | 2.55 | 0.009 |
| s06/rectangle01 | Rectangle | Rounded box | 219 | 55 | 28 | 2.95 | 0.011 |
| s06/triangle01 | Triangle | Triangle | 175 | 74 | 26 | 2.76 | 0.008 |
| s06/star01 | Star | Star | 273 | 101 | 32 | 2.25 | 0.009 |
| s06/x01 | X | — | 150 | 46 | — | 1.02 | — |
| s06/pigtail01 | Other | — | 178 | 90 | — | 1.03 | — |
| s06/caret01 | Other | — | 83 | 60 | — | 1.23 | — |
| s06/question_mark01 | Other | — | 129 | 45 | — | 1.06 | — |
| s06/v01 | Other | — | 79 | 39 | — | 1.38 | — |
| s06/delete_mark01 | Other | — | 185 | 71 | — | 1.02 | — |
| s10/arrow01 | Arrow | — | 147 | 64 | — | 1.37 | — |
| s10/check01 | Check | Check | 99 | 59 | 26 | 0.85 | 0.011 |
| s10/circle01 | Circle | Circle | 136 | 83 | 26 | 2.52 | 0.009 |
| s10/rectangle01 | Rectangle | — | 155 | 71 | — | 2.89 | — |
| s10/triangle01 | Triangle | Triangle | 136 | 57 | 26 | 2.81 | 0.008 |
| s10/star01 | Star | Star | 248 | 184 | 34 | 2.12 | 0.012 |
| s10/x01 | X | — | 125 | 53 | — | 1.33 | — |
| s10/pigtail01 | Other | — | 115 | 54 | — | 1.01 | — |
| s10/caret01 | Other | — | 99 | 50 | — | 1.14 | — |
| s10/question_mark01 | Other | — | 117 | 50 | — | 1.09 | — |
| s10/v01 | Other | — | 104 | 47 | — | 1.21 | — |
| s10/delete_mark01 | Other | — | 129 | 59 | — | 1.32 | — |
| quickdraw/tent-1 | Tent | — | 54 | 72 | — | 1.15 | — |
| quickdraw/tent-2 | Tent | — | 96 | 144 | — | 1.77 | — |
| quickdraw/tent-3 | Tent | — | 60 | 86 | — | 4.42 | — |
| quickdraw/radio-1 | Radio | — | 60 | 88 | — | 6.87 | — |
| quickdraw/radio-2 | Radio | — | 141 | 198 | — | 1.10 | — |
| quickdraw/radio-3 | Radio | — | 301 | — | — | 0.89 | — |

### Generated geometry controls

These exact outlines check representability and placement. Human accuracy for these individual geometry styles remains unmeasured where a human class is absent.

| Control | Expected | Offered | Raw B | Fitted B | Offered B | Match ms | Encode offer ms |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| geometry/Line | Line | Line | 25 | 28 | 22 | 1.67 | 0.008 |
| geometry/Double arrow | Double arrow | Double arrow | 38 | 50 | 27 | 1.52 | 0.013 |
| geometry/Rounded box | Rounded box | Rounded box | 70 | 76 | 27 | 4.85 | 0.010 |
| geometry/Tent | Tent | Tent | 42 | 54 | 27 | 1.48 | 0.010 |
| geometry/Radio | Radio | Radio | 209 | 108 | 27 | 1.08 | 0.009 |
| geometry/Flag | Flag | Flag | 37 | 48 | 27 | 1.53 | 0.009 |
| geometry/First aid | First aid | First aid | 46 | 68 | 27 | 4.27 | 0.011 |
| geometry/Radio beacon | Radio beacon | Radio beacon | 48 | 61 | 27 | 1.20 | 0.009 |

## Sources and reproducibility

The shape benchmark uses published, anonymous XY strokes. The 36 UW samples are the first medium-speed trace of twelve named classes from participants s03, s06 and s10 of the $1 gesture study. Early threshold work used other participants. Geometric templates are hand-specified. The six Google Quick, Draw! samples are the first three drawings in each of the simplified tent and radio files. The study extracts stroke coordinates and discards dates and other source metadata. The five compact-fit fixtures are generated fictional geometry. K2XYZ is a synthetic pen flourish and Lantern is a fictional map outline. [UW gesture archive](https://depts.washington.edu/acelab/proj/dollar/xml.zip) · [Gesture study and references](https://depts.washington.edu/acelab/proj/dollar/index.html) · [Google Quick, Draw! data, Google, Inc., CC BY 4.0](https://github.com/googlecreativelab/quickdraw-dataset#license) · [CC BY 4.0 terms](https://creativecommons.org/licenses/by/4.0/)

The checked-in XY corpus has SHA-256 `967859ca6b61e032886f5811216d4002e98dc8e47ff51fa033f6d1214cfc4852`. The preparation script accepts the UW ZIP and the first 8 KiB of each simplified NDJSON file in tent, radio order. It verifies the UW archive digest. After extracting, run the offline Node benchmark or use the APK benchmark to reproduce the counts. [Extraction script](prepare_corpus.py) · [Fixed five drawings](../../app/web/freehand/corpus.mjs) · [Timing implementation](../../app/web/freehand/bench.mjs)
