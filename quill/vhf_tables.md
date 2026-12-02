| Design | Occupied BW | Channels per allotment | Net rate (bulk) | Sensitivity (target) | 48 B | 200 B | 500 B | 1000 B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A1 FM audio, QPSK r1/2 (via repeater) | 2.25 kHz audio in 12.5/25 kHz FM ch. | 1 per FM channel (8 or 4 per 100 kHz) | 212 B/s (1.7 kb/s) | audio SNR >= 8 dB; ~ -119 dBm (~12 dB SINAD) | 1.2 s | 1.8 s | 3.5 s | 5.8 s |
| A1 FM audio, 8PSK r2/3 (via repeater) | 2.25 kHz audio in 12.5/25 kHz FM ch. | 1 per FM channel (8 or 4 per 100 kHz) | 424 B/s (3.4 kb/s) | audio SNR >= 15 dB; ~ -116 dBm (~20 dB SINAD) | 1.0 s | 1.4 s | 2.1 s | 3.3 s |
| A1 FM audio, 16QAM r3/4 (via repeater) | 2.25 kHz audio in 12.5/25 kHz FM ch. | 1 per FM channel (8 or 4 per 100 kHz) | 635 B/s (5.1 kb/s) | audio SNR >= 22 dB; ~ -110 dBm (near full quieting) | 0.91 s | 1.2 s | 1.5 s | 2.3 s |
| A2 FM 9600-port, 2-FSK 9600 Bd r2/3 (simplex) | ~16 kHz (needs 25 kHz ch.) | 4 per 100 kHz | 800 B/s (6.4 kb/s) | -119 dBm (Eb/N0 8 dB + 3 dB radio loss, NF 6 dB) | 0.29 s | 0.50 s | 0.90 s | 1.5 s |
| B1 SSB scatter/tropo, OQPSK 2000 Bd fountain | 2.4 kHz | 1 per 2.5 kHz SSB; 40 per 100 kHz | 139 B/s (1.1 kb/s) | +2 dB in 2500 Hz per frame (Eb/N0 5.5 dB) | 0.72 s | 1.9 s | 4.0 s | 7.6 s |
| B2 SSB weak-signal 64-FSK, tropo 31.25 Bd | 2.0 kHz | 1 per 2.5 kHz; 40 per 100 kHz | 10.4 B/s (83 b/s) | -10.3 dB in 2500 Hz (Eb/N0 4.5 dB) | 7.8 s | 22 s | 51 s | 101 s |
| B2 SSB weak-signal 64-FSK, EME-A 3.33 Bd (6 m/2 m) | 213 Hz | ~10 per 2.5 kHz | 1.1 B/s (9 b/s) | -20.0 dB in 2500 Hz (Eb/N0 4.5 dB) | 72 s | 3.5 min | 8.0 min | 15.8 min |
| B2 SSB weak-signal 64-FSK, EME-C 3.33 Bd x4 spacing (23 cm) | 853 Hz | ~2 per 2.5 kHz | 1.1 B/s (9 b/s) | -19.0 dB in 2500 Hz (Eb/N0 5.5 dB) | 72 s | 3.5 min | 8.0 min | 15.8 min |
| C1 4FSK 4800 Bd r2/3 (M17 PHY, 12.5 kHz) | ~9 kHz | 8 per 100 kHz | 787 B/s (6.3 kb/s) | -123 dBm (Eb/N0 8 dB, NF 5 dB) | 0.29 s | 0.49 s | 0.90 s | 1.5 s |
| C2 4FSK 9600 Bd r3/4 (25 kHz) | ~14-16 kHz (Carson 18.7) | 4 per 100 kHz | 1771 B/s (14.2 kb/s) | -117 dBm (Eb/N0 10 dB, NF 5 dB) | 0.16 s | 0.27 s | 0.37 s | 0.68 s |
| C3 4GFSK 38.4 kBd r3/4 (100 kHz; 1.25 m/70 cm only) | ~75 kHz | 1 per 100 kHz | 7083 B/s (56.7 kb/s) | -112 dBm (Eb/N0 9 dB, NF 5 dB) | <0.1 s | 0.10 s | 0.13 s | 0.20 s |

| Reference mode | BW | Net rate | Threshold (2500 Hz) | 48 B | 200 B | 500 B | 1000 B | basis |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FT8 (77-bit msg; ~9 B binary per msg) | 50 Hz | 0.7 B/s | -21 dB | 76 s | 4.8 min | 11.8 min | 23.6 min | WSJT-X Table 7; TX time only, x2 wall time with T/R |
| Q65-30A | 217 Hz | 0.4 B/s | -24.8 dB | 2.5 min | 9.8 min | 23.8 min | 47.6 min | WSJT-X Table 7 |
| Q65-60A (2 m EME) | 108 Hz | 0.2 B/s | -27.6 dB | 5.1 min | 19.6 min | 47.6 min | 95.2 min | WSJT-X Table 7 |
| MSK144 (per 72 ms frame) | 2.4 kHz | 125.0 B/s | n/a (ping-limited) | 0.43 s | 1.7 s | 4.0 s | 8.1 s | WSJT-X Fast modes table; open-path time, each msg must be caught |
| AX.25 1200 AFSK (connected, typical) | FM ch. | 57.0 B/s | ~12 dB SINAD | 3.8 s | 6.5 s | 12 s | 21 s | results.md 5 |
| AX.25 9600 G3RUH (typical) | 25 kHz ch. | 125.0 B/s | — | 1.9 s | 3.1 s | 5.5 s | 9.5 s | results.md 5 |
| M17 packet (4FSK 9600) | 9 kHz | 562.0 B/s | — | 0.59 s | 0.86 s | 1.4 s | 2.3 s | results.md 5, M17 spec |
