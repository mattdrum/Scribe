Assumes Rattlegram waveform, 5-byte SCRIBE framing header inside each payload, 2-symbol (0.36 s) lead-in, 7 symbols (1.26 s) per frame incl. 1 gap symbol.
| payload | bytes | mode | frames | airtime s | net bit/s | +1 RS parity frame airtime s |
| station_card | 546 | RG mode 14 (170 B, r~0.68) | 4 | 5.40 | 809 | 6.66 |
| station_card | 546 | RG mode 15 (128 B, r1/2) | 5 | 6.66 | 656 | 7.92 |
| station_card | 546 | RG mode 16 (85 B, r~1/3) | 7 | 9.18 | 476 | 10.44 |
| ics213 | 709 | RG mode 14 (170 B, r~0.68) | 5 | 6.66 | 852 | 7.92 |
| ics213 | 709 | RG mode 15 (128 B, r1/2) | 6 | 7.92 | 716 | 9.18 |
| ics213 | 709 | RG mode 16 (85 B, r~1/3) | 9 | 11.70 | 485 | 12.96 |
| qsl_classic_l_ref | 296 | RG mode 14 (170 B, r~0.68) | 2 | 2.88 | 822 | 4.14 |
| qsl_classic_l_ref | 296 | RG mode 15 (128 B, r1/2) | 3 | 4.14 | 572 | 5.40 |
| qsl_classic_l_ref | 296 | RG mode 16 (85 B, r~1/3) | 4 | 5.40 | 439 | 6.66 |
| random_2048B | 2048 | RG mode 14 (170 B, r~0.68) | 13 | 16.74 | 979 | 18.00 |
| random_2048B | 2048 | RG mode 15 (128 B, r1/2) | 17 | 21.78 | 752 | 23.04 |
| random_2048B | 2048 | RG mode 16 (85 B, r~1/3) | 26 | 33.12 | 495 | 34.38 |
