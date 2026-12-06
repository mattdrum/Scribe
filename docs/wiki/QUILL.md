# QUILL

**Weak-signal modem and net control.** QUILL takes application bytes, turns them into a waveform, and manages link behavior such as framing, error recovery, and transmission turns. It does not need to interpret a SCRIBE drawing or form.

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/main/docs/media/readme-v2/branding/quill.png" alt="QUILL" width="48"> · [Download icon source (.sbrd)](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/branding/quill.sbrd?raw=1)

| Work | Current evidence |
|---|---|
| HF point-to-point and net behavior | [Discovery design](https://github.com/mattdrum/Scribe/blob/main/quill/NO_NET.md) and [scheduled net research](https://github.com/mattdrum/Scribe/blob/main/quill/research/NET_DESIGN.md). |
| HF receiver and framing | [M1 baseline in the alpha roadmap](https://github.com/mattdrum/Scribe/blob/main/quill/ALPHA_MODEM.md) and [file modem M2](https://github.com/mattdrum/Scribe/blob/main/quill/modem/M2.md): offline I/Q WAV replay, multiple lanes, bound fragmentation and selective acknowledgments. |
| Difficult HF channels | [Flutter measurements](https://github.com/mattdrum/Scribe/blob/main/quill/research/channel/FLUTTER.md). The tested high-latitude conditions remain a limit; don't extrapolate clean-channel results. |
| VHF and future profiles | [Research history](https://github.com/mattdrum/Scribe/blob/main/quill/REPORT.md) and [unqualified structural spec draft](https://github.com/mattdrum/Scribe/pull/64). |

A viewer can open a completed .sbrd without QUILL. Off-air playback, WAV replay, and simulation are not evidence of real-time radio performance. FM/Rattlegram in SCRIBE is a separate path, not QUILL-VHF. This guide does not provide or authorize an on-air procedure.

[QUILL project entry point](https://github.com/mattdrum/Scribe/blob/main/quill/README.md) · [Alpha modem plan](https://github.com/mattdrum/Scribe/blob/main/quill/ALPHA_MODEM.md) · [Format reference](Format-Reference)
