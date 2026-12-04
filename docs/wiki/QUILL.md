# QUILL

QUILL is a weak-signal data link and net protocol in development. SCRIBE supplies the payload bytes; the link supplies acquisition, framing, error recovery and scheduling. Neither project needs to import the other’s grammar.

- The [main research report](../../quill/REPORT.md) describes the waveform studies.
- [M1/M2 review](https://github.com/mattdrum/Scribe/pull/4) contains the newer offline file-I/Q modem and transfer work. The [M2 fixed snapshot](https://github.com/mattdrum/Scribe/blob/9275dab03f7a77641455fc59c16d013a03c649e3/quill/modem/M2.md) shows a test transfer with selective retry, not a real-time or on-air qualification.
- The [net research draft](https://github.com/mattdrum/Scribe/blob/9275dab03f7a77641455fc59c16d013a03c649e3/quill/research/NET_DESIGN.md) explores HF frequency-and-time lanes, single-channel VHF timing and controller failover. These are not a frozen interoperability contract.
- The measured [echo simulation](https://github.com/mattdrum/Scribe/blob/9275dab03f7a77641455fc59c16d013a03c649e3/quill/research/channel/ECHO_FER.md) shows failure in the tested high-latitude flutter conditions. Do not extrapolate a clean-channel result to those conditions.

The experimental SCRIBE FM bulletin is separate; it does not implement the QUILL VHF net. There is no on-air or wired-transmit procedure in this guide. File size alone never predicts transfer time: profile, setup, grants, padding, retries and channel conditions matter.
