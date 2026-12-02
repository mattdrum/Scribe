| Design | Occupied BW | Slot | Sub-channels per 2.7 kHz SSB | Symbol rate | Net rate | Eb/N0 @10% MER (AWGN) | SNR2500 @10% MER AWGN | 2-path Rayleigh 1 Hz/2 ms | 48 B | 200 B | 500 B | 1000 B |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 8-GFSK 6.25 Bd r1/2 (JS8-width) | 50 Hz | 62.5 Hz | 40 | 6.25 Bd | 8.59 b/s (1.07 B/s) | 4.9 dB | -19.8 dB (sim) | -16.9 dB (sim) | 57 s | 3.3 min | 8.0 min | 15.7 min |
| H2 16-GFSK 6.25 Bd r1/3 (recommended, robust) | 100 Hz | 156.25 Hz | 16 | 6.25 Bd | 7.64 b/s (0.95 B/s) | 4.9 dB | -20.2 dB (sim) | -18.6 dB (sim) | 1.1 min | 3.7 min | 9.0 min | 17.7 min |
| H2 16-GFSK 6.25 Bd r1/2 (recommended, fast) | 100 Hz | 156.25 Hz | 16 | 6.25 Bd | 11.46 b/s (1.43 B/s) | 4.5 dB | -18.9 dB (sim) | -16.4 dB (model) | 43 s | 2.5 min | 6.0 min | 11.8 min |
| H3 32-GFSK 7.8125 Bd r1/2 | 250 Hz | 312.5 Hz | 8 | 7.8125 Bd | 17.90 b/s (2.24 B/s) | 4.1 dB | -17.4 dB (sim) | -14.4 dB (sim) | 28 s | 1.6 min | 3.8 min | 7.6 min |
| H4 64-FSK 9.375 Bd GF(64) LDPC r1/2 | 600 Hz | 625 Hz | 4 | 9.375 Bd | 25.78 b/s (3.22 B/s) | 2.4 dB | -17.5 dB (model) | -14.9 dB (model) | 20 s | 1.1 min | 2.7 min | 5.3 min |
| H5 coherent BPSK 31.25 Bd r1/4, 20 % pilots | 40 Hz | 62.5 Hz | 40 | 31.25 Bd | 6.25 b/s (0.78 B/s) | 2.5 dB | -23.5 dB (sim) | -20.8 dB (sim) | 1.3 min | 4.5 min | 10.9 min | 21.6 min |

Sensitivity is for a K = 2048-bit block (256 B tier) with genie sync; add ~0.5 dB for real sync/tracking. Airtime = 1 s ramp + (payload + 12 B) x 8 / net rate (LDPC shortening, so no tier padding).

| Reference mode | BW | Threshold (2500 Hz) | Implied Eb/N0 (wall-clock rate) | Net binary rate (est.) | 48 B | 200 B | 500 B | 1000 B | source |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| FT8 | 50 Hz | -21 dB | 6.2 dB | 0.60 B/s | 1.5 min | 5.8 min | 14.0 min | 28.0 min | https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html (Table 7) |
| JS8 Normal (claimed -24) | 50 Hz | -24 dB | 1.9 dB | 0.80 B/s | 1.0 min | 4.2 min | 10.5 min | 21.0 min | https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html |
| JS8 Fast | 80 Hz | -20 dB | 4.2 dB | 1.20 B/s | 40 s | 2.8 min | 7.0 min | 14.0 min | JS8Call guide |
| JS8 40 (Turbo) | 160 Hz | -18 dB | 3.9 dB | 2.00 B/s | 24 s | 1.7 min | 4.2 min | 8.4 min | JS8Call guide |
| Q65-60A | 108 Hz | -27.6 dB | 5.6 dB | 0.15 B/s | 6.0 min | 23.0 min | 56.0 min | 1.9 h | WSJT-X Table 7 |
| Q65-30A | 217 Hz | -24.8 dB | 5.4 dB | 0.30 B/s | 3.0 min | 11.5 min | 28.0 min | 56.0 min | WSJT-X Table 7 |
| Olivia 8/250 | 250 Hz | -14 dB | 10.5 dB | 1.10 B/s | 44 s | 3.0 min | 7.6 min | 15.2 min | https://www.w1hkj.org/modes/olivia.htm (base64 payload, 1.46 char/s) |
| Olivia 32/1000 | 1000 Hz | -12 dB | 9.4 dB | 2.29 B/s | 21 s | 1.5 min | 3.6 min | 7.3 min | w1hkj Olivia table (24 wpm, base64) |
| VARA HF 500 (ARQ; N5TW chart: ~1.0-1.4 KB/min still at -5 dB, chart ends there) | 500 Hz | -5 dB | <= 3.4 dB (chart floor, ARQ) | 20.00 B/s | 2 s | 10 s | 25 s | 50 s | [wlsim] p.12 chart; sigidwiki VARA_HF; +12 s connect |
