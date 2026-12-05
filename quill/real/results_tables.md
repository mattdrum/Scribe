### Real acquisition and tracking (threshold = SNR2500 at 10 % MER, acquisition failures counted as errors)

| Mode | Channel | Symbol-level genie (earlier) | Sample-level genie sync | Real rx, rig impairments | Loss vs genie |
| --- | --- | --- | --- | --- | --- |
| F3 4x80 Bd QPSK | awgn | -10.3 | -10.3 | -10.2 | +0.0 |
| F3 4x80 Bd QPSK | 1Hz | -8.8 | -8.6 | -8.4 | +0.2 |
| F3 4x80 Bd QPSK | 2.5Hz | -8.2 | -7.9 | -7.7 | +0.2 |
| F2 8x40 Bd QPSK | awgn | -9.7 | -9.8 | -9.7 | +0.0 |
| F2 8x40 Bd QPSK | 1Hz | -8.1 | -7.9 | -8.0 | -0.0 |
| F2 8x40 Bd QPSK | 2.5Hz | -7.4 | -7.4 | -7.3 | +0.1 |
| F4 GMSK 500 b/s BT0.25 | awgn | - | -10.3 | -10.2 | +0.1 |
| F4 GMSK 500 b/s BT0.25 | 1Hz | - | -8.3 | -8.1 | +0.3 |
| F4 GMSK 500 b/s BT0.25 | 2.5Hz | - | -7.4 | -7.2 | +0.3 |
| F4' GMSK 500 b/s BT0.2 | awgn | - | -10.2 | -10.1 | +0.1 |
| F4' GMSK 500 b/s BT0.2 | 1Hz | - | -8.0 | -7.8 | +0.1 |
| F4' GMSK 500 b/s BT0.2 | 2.5Hz | - | -7.1 | -7.1 | +0.0 |

Rig impairments: initial offset uniform ±25 Hz, drift 0.1 Hz/s, TCXO-less phase noise (Wiener, -60 dBc/Hz at 10 Hz, plus 0.02 Hz/√s random-walk frequency), 50 ppm sample-clock error.

### Drift sweep (rig impairments, drift varied)

| Mode | Channel | 0.05 Hz/s | 0.1 Hz/s | 0.2 Hz/s | 0.5 Hz/s |
| --- | --- | --- | --- | --- | --- |
| F3 4x80 Bd QPSK | awgn | -10.2 | -10.2 | -10.2 | -10.2 |
| F3 4x80 Bd QPSK | 1Hz | -8.4 | -8.4 | -8.5 | -8.6 |
| F4 GMSK 500 b/s BT0.25 | awgn | -10.3 | -10.2 | -10.1 | -9.9 |
| F4 GMSK 500 b/s BT0.25 | 1Hz | -7.9 | -8.1 | -7.8 | -7.1 |
| F4' GMSK 500 b/s BT0.2 | awgn | -10.0 | -10.1 | -10.0 | -9.4 |
| F4' GMSK 500 b/s BT0.2 | 1Hz | -7.8 | -7.8 | -7.4 | -6.7 |

### Preamble acquisition

Detector threshold 2.15 (normalised Costas metric); 0 of 20000 noise-only 3 s search windows exceeded it, so Pfa < 5e-05 per window (< 1 false alarm per 17 h of monitoring per slot). Pd counts only detections with timing within ±4 ms and frequency within 2 Hz.

| SNR2500 | -19 | -18 | -17 | -16 | -15 | -14 | -13 | -12 | -11 | -10 | -9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Pd AWGN | 0.010 | 0.043 | 0.237 | 0.507 | 0.815 | 0.945 | 0.965 | 0.990 | 0.998 | 1.000 | 1.000 |
| Pd 1 Hz | 0.095 | 0.135 | 0.245 | 0.465 | 0.527 | 0.700 | 0.767 | 0.902 | 0.930 | 0.970 | 0.983 |
| Pd 2.5 Hz | 0.058 | 0.125 | 0.240 | 0.453 | 0.615 | 0.785 | 0.905 | 0.950 | 0.968 | 0.985 | 0.998 |

Pd at each mode's real operating threshold:

| Mode | AWGN | 1 Hz | 2.5 Hz |
| --- | --- | --- | --- |
| F3 4x80 Bd QPSK | 0.999 @ -10.2 dB | 0.983 @ -8.4 dB | 0.998 @ -7.7 dB |
| F2 8x40 Bd QPSK | 1.000 @ -9.7 dB | 0.983 @ -8.0 dB | 0.998 @ -7.3 dB |
| F4 GMSK 500 b/s BT0.25 | 1.000 @ -10.2 dB | 0.983 @ -8.1 dB | 0.998 @ -7.2 dB |
| F4' GMSK 500 b/s BT0.2 | 1.000 @ -10.1 dB | 0.983 @ -7.8 dB | 0.998 @ -7.1 dB |

### PA nonlinearity (threshold in SNR referred to PA saturation power Psat = PEP; AWGN/1 Hz with real rx and rig impairments)

| Signal | PA | IBO | Pavg/Psat | OBW99 | ACPR (adj. 500 Hz) | Mask excess | Thr AWGN (SNR_Psat) | Shift vs linear (avg-power terms) | Thr 1 Hz (SNR_Psat) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| F3 | rapp | 1 dB | -3.1 dB | 487 Hz | -23.2 dBc | +11.2 dB | -6.8 | +0.4 dB | - |
| F3 | rapp | 2 dB | -3.6 dB | 394 Hz | -24.8 dBc | +9.5 dB | -6.3 | +0.4 dB | -4.7 |
| F3 | rapp | 3 dB | -4.2 dB | 386 Hz | -26.6 dBc | +7.7 dB | -5.8 | +0.3 dB | - |
| F3 | rapp | 4 dB | -4.9 dB | 384 Hz | -28.6 dBc | +5.8 dB | -5.1 | +0.2 dB | -3.6 |
| F3 | rapp | 6 dB | -6.5 dB | 382 Hz | -33.6 dBc | +1.4 dB | -3.8 | +0.0 dB | - |
| F3 | clip | 1 dB | -2.3 dB | 532 Hz | -22.4 dBc | +12.3 dB | -7.3 | +0.6 dB | - |
| F3 | clip | 2 dB | -2.9 dB | 410 Hz | -24.4 dBc | +11.2 dB | -6.9 | +0.4 dB | - |
| F3 | clip | 3 dB | -3.5 dB | 386 Hz | -27.0 dBc | +9.6 dB | -6.4 | +0.3 dB | - |
| F3 | clip | 4 dB | -4.3 dB | 382 Hz | -30.4 dBc | +6.9 dB | -5.8 | +0.2 dB | - |
| F3 | clip | 6 dB | -6.0 dB | 380 Hz | -43.4 dBc | +0.0 dB | -4.2 | -0.0 dB | - |
| F3 | linear (no clip) | - | -8.2 dB (peak) | 380 Hz | -63.0 dBc | 0 | -2.1 | 0 | -0.2 |
| F2 | rapp | 1 dB | -3.1 dB | 472 Hz | -23.5 dBc | +12.6 dB | -5.3 | +1.3 dB | - |
| F2 | rapp | 2 dB | -3.7 dB | 396 Hz | -25.0 dBc | +11.2 dB | -4.9 | +1.1 dB | -3.3 |
| F2 | rapp | 3 dB | -4.3 dB | 392 Hz | -26.6 dBc | +9.5 dB | -4.4 | +1.0 dB | - |
| F2 | rapp | 4 dB | -5.0 dB | 390 Hz | -28.5 dBc | +7.6 dB | -3.8 | +0.9 dB | -2.1 |
| F2 | rapp | 6 dB | -6.5 dB | 388 Hz | -33.0 dBc | +3.1 dB | -2.8 | +0.4 dB | - |
| F2 | clip | 1 dB | -2.4 dB | 519 Hz | -22.7 dBc | +13.5 dB | -5.8 | +1.5 dB | - |
| F2 | clip | 2 dB | -2.9 dB | 414 Hz | -24.5 dBc | +11.9 dB | -5.7 | +1.1 dB | - |
| F2 | clip | 3 dB | -3.6 dB | 392 Hz | -26.7 dBc | +9.9 dB | -5.3 | +0.9 dB | - |
| F2 | clip | 4 dB | -4.3 dB | 390 Hz | -29.4 dBc | +7.3 dB | -4.8 | +0.6 dB | - |
| F2 | clip | 6 dB | -6.1 dB | 388 Hz | -37.5 dBc | +0.0 dB | -3.3 | +0.4 dB | - |
| F2 | linear (no clip) | - | -9.4 dB (peak) | 388 Hz | -66.2 dBc | 0 | -0.3 | 0 | 1.4 |
| GM25 | saturated (CE) | ≤0 | 0.0 dB | 427 Hz | -29.6 dBc | +0.0 dB | -10.2 | 0 | -8.1 |
| GM20 | saturated (CE) | ≤0 | 0.0 dB | 394 Hz | -33.8 dBc | +0.0 dB | -10.1 | 0 | -7.8 |
