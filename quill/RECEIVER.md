# QUILL receiver requirements — normative HF shared-lane profile

The requirements in this document are normative for the research profile. They apply to the 250-baud HF discovery and net profiles. A station transmits on one lane at a time. A receiver supporting the shared profile must monitor all nine lanes concurrently while listening, including the controller beacon and any directed reply.

## IF bandwidth and channelization

The receiver **must provide a 2.7 kHz usable IF passband centered on the lane bank**. The nine centers in hertz relative to that midpoint are −1200, −900, −600, −300, 0, +300, +600, +900 and +1200. Allow 150 Hz between each outer center and its respective passband edge. Center the audio/IF chain on the midpoint and verify both outer lanes using an offline composite recording. A radio's nominal filter-width setting alone does not establish its usable edge response.

The reference implementation captures 8,000 complex samples/s, then filters and decimates each lane with a 125 Hz low-pass cutoff about its center. Alternative sample rates and filters must retain edge-lane acquisition and adjacent rejection. In the paired Watterson tests, the worst measured integrated adjacent rejection on the 300 Hz grid was 40.93 dB. A +30 dB neighbor therefore left 10.93 dB of nominal rejection margin. With fixed gain and all lanes occupied, outer-lane packets decoded in 46/48 trials. [Channelizer and passband dimensions](research/channel/lane_bank.py) · [Spacing evidence](research/net/SHARED.md)

## Gain, headroom and clipping

- **The receiver must use fixed gain with headroom or slow AGC initialized with headroom.** Fixed gain with AGC off is the reference setting. Set RF, IF and ADC gain for the strongest simultaneous carriers expected across the full passband. The analog stages must remain linear and the digitizer must have peak headroom. Check overload indications and rail hits on the unfiltered composite, then check weak-packet decoding. Reducing digital gain after clipping cannot recover lost samples.
- **Use slow AGC only with headroom already established.** Keep the gain stable across the noise prefix, preamble, header and body. Verify the actual receiver setting against fixed gain on the same recorded near/far bursts. A slow release setting can still have a fast attack. Gain readback is a diagnostic comparison in the evidence below.
- **Reference operating point.** In the fixed-gain trial each signed 10-bit I/Q rail was 128 times the unfaded wanted RMS, about 12 dB above the +30 dB neighbor's mean RMS. No rail clipping was observed at the recorded precision. This is a reproducible starting point for offline qualification. The required gain setting depends on waveform peaks, converter range and analog stages.

**Clipping warning.** A compressed RF/IF stage or saturated ADC can destroy the weak lane while the strong lane still decodes. Treat any evidence of compression or clipping as an invalid headroom trial. Reduce analog gain or input level and repeat the identical capture. [Alpha modem’s conducted bench mode](ALPHA_MODEM.md#conducted-bench-mode-after-alpha)

| Receiver condition on 300 Hz centers | Exact weak heartbeat |
|---|---:|
| Fixed gain with headroom, all nine lanes active | 90/96 |
| Uncompensated AGC with 5 ms attack and 250 ms release, +30 dB neighbor | 0/96 |
| Same fast AGC, gain readback and all lanes active | 90/96 |
| All lanes active, hard limiting ahead of AGC, with gain readback | 30/96 |
| Uncompensated slow AGC, 2 s attack / 10 s release, high initial gain | 0/96 |
| Same slow AGC, initial gain set to the fixed-gain headroom reference | 86/96 |

The fully loaded hard-limiter arm clipped about 52% of wideband samples. The slow high-gain arm began with a quiet-channel power estimate and averaged 0.765% ADC rail samples. The slow arm with headroom recorded zero rail hits and still missed four more packets than fixed gain. These results apply to the simulated detector and 9 s records. A hardware “slow” preset needs its own offline check. [Slow-AGC trials](research/channel/slow_agc.csv) · [Fixed, fast-AGC and overload trials](research/channel/spacing.csv)
