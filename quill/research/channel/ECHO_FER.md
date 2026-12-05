# Reservation echo frame error rate

The approved 11 B profile keeps the 440 ms timing allowance. Both normal 250-baud encodings failed throughout the high-latitude 10 Hz and 30 Hz flutter trials. Under those conditions stations should expire unheard reservations normally. The longer scheduled flutter DATA waveform has separate timing and cannot be assumed to protect this control slot. [Wire specification](../NET_DESIGN.md#profile-bound-reservation-echo) · [Flutter DATA results](FLUTTER.md)

Each cell gives **failed frames out of 64, compact 11 B / tagged 12 B**. SNR is unfaded mean signal power relative to noise in 2,500 Hz. Every rejected acquisition, length, FEC, CRC or field and any wrong bytes count as a frame error.

| Channel | Delay / Doppler spread | −8 dB | 0 dB | +12 dB |
|---|---|---:|---:|---:|
| AWGN | Single path | 1 / 0 | 0 / 0 | — |
| Midlatitude quiet | 0.5 ms / 0.1 Hz | 25 / 27 | 3 / 2 | — |
| Midlatitude moderate | 1 ms / 0.5 Hz | 19 / 19 | 0 / 0 | — |
| Midlatitude disturbed | 2 ms / 1 Hz | 16 / 13 | 0 / 0 | — |
| Midlatitude NVIS | 7 ms / 1 Hz | 31 / 26 | 3 / 1 | — |
| High latitude quiet | 1 ms / 0.5 Hz | 22 / 18 | 1 / 1 | — |
| High latitude moderate | 3 ms / 10 Hz | 64 / 64 | 64 / 64 | 64 / 64 |
| High latitude disturbed | 7 ms / 30 Hz | 64 / 64 | 64 / 64 | 64 / 64 |

At −8 dB on NVIS, FER was 48.4% versus 40.6%. Two pairs decoded only at 11 B and seven only at 12 B. With 64 pairs, the data establish neither an FER advantage nor equivalence for the compact encoding. A 95% Wilson interval is 0–5.7% for 0/64 errors and 94.3–100% for 64/64. The midlatitude moderate and high-latitude quiet presets share the same model parameters and were sampled independently.

Across the six high-latitude flutter cells, the protected header failed on 363/384 compact and 366/384 legacy trials. The remaining 21 compact and 18 legacy frames failed body FEC. No wrong echo passed validation anywhere in the sweep.

Each trial used the normal echo PHY, the same net ID, generation, originating cycle and lane map in both encodings, and an independently drawn burst start and ±10 Hz carrier offset. Padding the short waveform with silence equalized capture length. Reusing the random stream then matched both complex paths and both quadratures of noise sample for sample. The blind receiver saw the samples and the expected profile length. Absolute cycle/slot context was supplied only for MAC validation. The experiment measures isolated-burst PHY FER, with no simulated missed grants, collisions, AGC, or rig switching. The historical traffic simulation used a fixed echo reception probability.

From the repository root in the QUILL Python environment:

```sh
cd quill/research/channel
OPENBLAS_NUM_THREADS=1 python echo_fer.py --seed 8201 --frames 64
MPLBACKEND=Agg python plot_echo_fer.py
```

[1,152 paired trials with decoder outcome per format](echo_fer.csv) · [FER with confidence intervals](../plots/echo_fer.png)
