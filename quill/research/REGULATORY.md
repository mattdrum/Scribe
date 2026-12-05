# QUILL — US amateur HF research memo

**Decision owner: Matthew.** The present evidence supports an offline
single-lane bandwidth candidate. Two questions remain for any proposed HF
test: which specified digital code the complete transmission uses, and what
control mode and band segment apply to each transmitting station. This memo
records the rule text, the engineering evidence and the documentation still
needed. No on-air test or publication is part of this checkpoint.

## Matthew’s proposed operating direction

Treat QUILL as a technique to be publicly documented under §97.309(a)(4).
Before any on-air test, Matthew proposes a public specification, open decoder,
decodable examples and a measurement record for the actual profile. That is a
proposed route for review. Which underlying specified code the complete HF
transmission uses under §97.307(f)(3) remains open.

The proposed first tests would use **local control with operator initiation** at
each transmitting station, including replies and any relay hop. Periodic
unattended heartbeats and autonomous forwarding are later proposals. For HF,
Matthew would consider automatic operation only on the 250-baud profile, after
separate review of operation, segment and actual emissions. No test has been
authorized by this proposal.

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
have been publicly documented. The current QUILL frames carry arbitrary octets,
including binary header fields and CRCs. The open question is which specified
code, if any, the complete proposed HF profile uses and how its framing, FEC,
interleaving and modulation relate to that code. A public decoder helps
others recover traffic; by itself it does not establish that mapping.
Section 97.309(b) addresses unspecified codes only where authorized by the
other cited rules. [§97.309(a)–(b)](https://www.ecfr.gov/current/title-47/section-97.309)
· [Cornell rule text](https://www.law.cornell.edu/cfr/text/47/97.309)

## Public package proposed before any on-air test

The explicit public-documentation provision is §97.309(a)(4) for the technique
described there. The following is QUILL's proposed project package for review.
Matthew decides what to publish and whether a particular test may proceed.

1. **Code and byte mapping.** Name the code claimed for the intended profile
   and show a complete reversible example for every data and control field,
   including arbitrary octets. If an outer character representation is
   proposed, document its alphabet, expansion and framing, then reassess
   airtime and the classification question. Keep SCRIBE bytes opaque.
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
   Keep the code-classification question explicit until Matthew has a basis
   to resolve it. The current research branch contains several ingredients;
   a frozen publication and those profile-specific decisions remain pending.

Matthew selected 250 b/s for continued offline HF development. A particular
code mapping, station configuration and any eventual on-air test remain for
his decision.
