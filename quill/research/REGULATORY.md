# QUILL — US amateur HF research memo

QUILL is a publicly documented data technique under §97.309(a)(4) for the U.S. 40 m and 20 m RTTY/data trial segments. As with other HF data modes such as VARA, JS8 and FT8, operators select the data segment, observe bandwidth limits and identify. The trial carries ASCII text and binary SCRIBE using the public byte mapping, framing and decoder. Data and retries are under local SEND control. A separately armed local responder may send a narrow ACK to a locally controlled interrogating station. [Station controls and segments](../onair/ONAIR.md) · [§97.309](https://www.law.cornell.edu/cfr/text/47/97.309)

For a timed “station listening” heartbeat, document who initiates each emission,
whether its purpose and cadence are necessary for establishing two-way contact,
how the station identifies, and which control rule applies. A timer and a QSO
wanted bit do not identify an interrogating station for §97.221(c). The same
question arises when a relay later forwards a queued message on its own. Trace
both sender and next-hop operator, the triggering request, the actual response
and the transmitting station's bandwidth. Consider §97.221(b) separately for
its listed segments. A frame carrying callsign text or an ID hash does not
alone settle the §97.119 ID-method question.
[§97.111(b)(2)](https://www.ecfr.gov/current/title-47/section-97.111)
· [§97.221](https://www.ecfr.gov/current/title-47/section-97.221)
· [§97.119](https://www.ecfr.gov/current/title-47/section-97.119)

For proposed store-and-forward, §97.219 also addresses the originating
operator, discontinuing known violative communications, and the first
forwarding station's identity authentication or acceptance of accountability.
A CRC or routing token supplies no identity authentication. Relay defaults
off. Matthew must resolve the control and forwarding questions before enabling
a relay in any test. [§97.219](https://www.ecfr.gov/current/title-47/section-97.219)
· [No-net profile](../NO_NET.md)

## Automatic control and bandwidth

Section 97.221(b) identifies specific HF segments and the 6 m or shorter
wavelength bands for automatic RTTY/data operation. For other frequencies
authorized for those emissions, §97.221(c) excludes the §97.303(h) channels
and sets **two conditions**: the automatically controlled station responds to
interrogation by a locally or remotely controlled station, and no transmission
from that automatically controlled station occupies more than 500 Hz.
Paragraph (a) lists excluded station types. Calling a periodic net-control
packet a “beacon” is a protocol convention; the station classification
requires its own review. Determine the operator's actual control mode under
§97.109 for each end of each exchange. [§97.221](https://www.ecfr.gov/current/title-47/section-97.221)
· [§97.109](https://www.ecfr.gov/current/title-47/section-97.109)
· [§97.303](https://www.ecfr.gov/current/title-47/section-97.303)

| QUILL event | Question for the proposed operating profile |
|---|---|
| Periodic controller beacon, backup claim, no-controller recovery | What initiates this transmission, and who exercises control? A timer, a missing beacon or a hash election supplies no evidence of an interrogation. |
| Check-in, granted reply, ACK, ARQ retry | Identify the interrogating station, its control mode, the addressed response and its timing. Record whether a later retry is spontaneous. |
| Parallel HF lanes | Identify the transmitting station for each lane. A controller emitting several lanes at once needs its composite signal assessed. |
| Station ID and key transitions | Specify the full callsign, ID method and timing. Include the actual waveform and transitions when characterizing the emission. A short routing hash does not identify the station on air. [§97.119](https://www.ecfr.gov/current/title-47/section-97.119) |

Section 97.3(a)(8) defines the bandwidth edges by a 26 dB attenuation relative
to mean power within the band. OBW99 is useful for comparing waveforms. The
250 b/s candidate reached 302.7 Hz under our full-burst mean-PSD estimate,
with a worst short-window exterior level of −34.9 dB relative to the mean
inside ±250 Hz. The result covers one ideal complex-baseband lane and one
bulk packet format. For a proposed station profile, document the measurement
reference, resolution bandwidth, averaging, key and ID sequences, carrier
stability, composite emissions if applicable, and the actual radio chain.
Band-edge, necessary-bandwidth and spurious-emission questions also apply.
[Bandwidth experiment](bandwidth/README.md) · [§97.3](https://www.ecfr.gov/current/title-47/section-97.3)
· [§97.307](https://www.ecfr.gov/current/title-47/section-97.307)

## Specified digital code and public technique documentation

Use the proposed band, segment, emission type, license privileges and §97.305(c)
table to identify the applicable §97.307(f) paragraph. Where (f)(3) applies,
the text calls for a specified code listed in §97.309(a). It gives a 2.8 kHz
authorized bandwidth with separate provisions for 2200 m and 630 m. The 2023
HF bandwidth change did not resolve QUILL's code classification or the separate
automatic-response conditions. [§97.305](https://www.ecfr.gov/current/title-47/section-97.305)
· [§97.307(f)(3)](https://www.ecfr.gov/current/title-47/section-97.307)
· [FCC 23-93, paragraphs 13–15 and final rules](https://docs.fcc.gov/public/attachments/FCC-23-93A1.pdf)

Section 97.309(a)(1)–(3) lists ITA2, the specified seven-unit AMTOR code and
International Alphabet No. 5 (ASCII). Paragraph (a)(4) permits a station using
a specified code to use a communications technique whose technical characteristics
have been publicly documented. QUILL publishes the mapping of the directed payload, binary headers, checksums, framing and HF250 modulation. On the trial segments the RF width is limited to 2.8 kHz at −26 dB. Automatic replies under §97.221(c) also meet the 500 Hz limit. The project keeps the following material public for independent reception.

1. **Code and byte mapping.** Document fixtures for an addressed text message, binary SCRIBE stream, transport fields and cumulative ACK. Keep application content openly decodable.
2. **Modem and net description.** Publish a versioned, publicly accessible
   specification of symbol mapping, clock, pulse and ramps, pre/postamble,
   protected header, pilot pattern, FEC matrix construction, interleaver,
   bit order and CRC conventions. Include the check-in, grant, ACK, duplicate,
   takeover and ID formats, control modes and exact enabled profile.
3. **Independent decoding materials.** Publish a reference decoder with
   pinned dependencies, deterministic vectors, sample offline audio or IQ
   with sample rate and sideband convention, and expected decoded octets.
   Include control and ID examples, a fragmented payload and a failed CRC.
   Link the frozen version and record an independent decode of the examples.
4. **Test-specific evidence.** Publish the chosen profile's spectrum report
   with complete waveform inventory, method, plots, uncertainty and known
   omissions. Record which measurements are simulated or conducted, the
   operator/control arrangement, and how station ID and shutdown would work.
   Record the version, control mode and qualified station configuration for each trial. Keep the field procedure and measurements with the public decoder. [Bench and field plan](../onair/ONAIR.md)
