# QUILL

<img src="https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/quill-icon/icon-192.png" alt="QUILL amber Q threaded by a fountain pen" width="72" height="72">

[Download the QUILL logo source](https://raw.githubusercontent.com/mattdrum/Scribe/79c83d6a1b92f841a87c3afa11e39a86718ee803/docs/media/night-field/identity/quill-icon/quill-icon.sbrd).

**Weak-signal modem and net control.** QUILL takes application bytes, turns them into a waveform, and manages link behavior such as framing, error recovery, and transmission turns. It does not need to interpret a SCRIBE drawing or form.

| Work | Current evidence |
|---|---|
| HF point-to-point and net behavior | [Discovery design](../../quill/NO_NET.md) and [scheduled net research](../../quill/research/NET_DESIGN.md). |
| HF receiver and framing | [File modem M2](../../quill/modem/M2.md): offline I/Q WAV replay, multiple lanes, bound fragmentation and selective acknowledgments. |
| Difficult HF channels | [Flutter measurements](../../quill/research/channel/FLUTTER.md). The tested high-latitude conditions remain a limit; don't extrapolate clean-channel results. |
| VHF and future profiles | [Research history](../../quill/REPORT.md) and [unqualified structural spec draft](https://github.com/mattdrum/Scribe/pull/64). |

A viewer can open a completed .sbrd without QUILL. Off-air playback, WAV replay, and simulation are not evidence of real-time radio performance. FM/Rattlegram in SCRIBE is a separate path, not QUILL-VHF. This guide does not provide or authorize an on-air procedure.

[QUILL project entry point](../../quill/README.md) · [Alpha modem plan](../../quill/ALPHA_MODEM.md) · [Format reference](Format-Reference.md)
