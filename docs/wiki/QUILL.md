# QUILL

**Weak-signal modem and net control.** QUILL takes application bytes, turns them into a waveform, and manages link behavior such as framing, error recovery, and transmission turns. It does not need to interpret a SCRIBE drawing or form.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/branding/quill.png" alt="QUILL" width="48"> · [Download icon source (.sbrd)](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/branding/quill.sbrd?raw=1)

## Offline modem evidence

<!-- wiki-legacy-generated:start -->
<a name="0-summary"></a>
<a name="1-conventions-shared-by-hf-and-vhfuhf"></a>
<a name="2-link-budget"></a>
<a name="3-fec-for-single-blocks-of-50-1000-b"></a>
<a name="4-hf-candidate-designs"></a>
<a name="5-simulation-simpy-200-messages-per-point-the-k--8192-run-used-66"></a>
<a name="6-practical-design"></a>
<a name="7-recommendation-and-alternates"></a>
<a name="8-quill-hf-fast-level-1-kb-per-minute-inside-500-hz"></a>
<a name="caveats"></a>
<a name="open-questions"></a>
<a name="quill-v-vhfuhf-variants-merged-same-12-b-overhead-and-airtime-conventions"></a>
<a name="scribe-radio-modes-quill-hf-robust-and-fast-levels-and-quill-v"></a>
<a name="v3-variant-b-ssb-weak-signal-tropo-meteoraircraft-scatter-eme"></a>
<a name="v4-variant-c-native-digital-wide-channel-local-high-rate"></a>
<a name="v5-per-design-table"></a>
<!-- wiki-legacy-generated:end -->

| Work | Current evidence |
|---|---|
| HF point-to-point and net behavior | [Discovery design](https://github.com/mattdrum/Scribe/blob/main/quill/NO_NET.md) and [scheduled net research](https://github.com/mattdrum/Scribe/blob/main/quill/research/NET_DESIGN.md). |
| HF receiver and framing | [M1 baseline in the alpha roadmap](https://github.com/mattdrum/Scribe/blob/main/quill/ALPHA_MODEM.md) and [file modem M2](https://github.com/mattdrum/Scribe/blob/main/quill/modem/M2.md): offline I/Q WAV replay, multiple lanes, bound fragmentation and selective acknowledgments. |
| Difficult HF channels | [Flutter measurements](https://github.com/mattdrum/Scribe/blob/main/quill/research/channel/FLUTTER.md). The tested high-latitude conditions remain a limit; don't extrapolate clean-channel results. |
| VHF and future profiles | [Research history](https://github.com/mattdrum/Scribe/blob/main/quill/REPORT.md) and [unqualified structural spec draft](https://github.com/mattdrum/Scribe/pull/64). |

## Operating limits and separate FM tools

<!-- wiki-legacy-generated:start -->
<a name="airtime"></a>
<a name="identification"></a>
<a name="still-for-a-real-radio"></a>
<a name="the-five-bytes-at-the-front-of-each-payload"></a>
<a name="v2-variant-a-fm-compatible-stock-fm-transceiver-or-repeater"></a>
<a name="what-goes-on-the-air"></a>
<!-- wiki-legacy-generated:end -->

A viewer can open a completed .sbrd without QUILL. Off-air playback, WAV replay, and simulation are not evidence of real-time radio performance. FM/Rattlegram in SCRIBE is a separate path, not QUILL-VHF. This guide does not provide or authorize an on-air procedure.

[QUILL project entry point](https://github.com/mattdrum/Scribe/blob/main/quill/README.md) · [Alpha modem plan](https://github.com/mattdrum/Scribe/blob/main/quill/ALPHA_MODEM.md) · [Format reference](Format-Reference)
