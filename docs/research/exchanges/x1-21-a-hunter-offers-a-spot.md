# X1-21 · A hunter offers a spot

[Activations in the corpus](README.md) · [JSON fixture](x1-21-a-hunter-offers-a-spot.json) · [Two-screen study](index.html#X1-21)

An activator's phone has no data. A hunter offers to describe the operating location on the spotting service.

20 m · HF250 normal · -3 dB (2500 Hz) · drift +0.1 Hz/min. Light fading on the forest path.

Station | Role
--- | ---
KA0XTT | Unspotted activator
WA4XAB | Hunter with service

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A spot is a discovery aid. Marking the mock spot locally cannot confirm another QSO.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ park US-0000, are we getting out?

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-pota (42) · 50 B content · 62 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> You are. Want a spot?

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 49 B content · 95 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 21002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`f98fb453`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Confirm the actual park and grant the spot request
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -03 dB. Yes please, US-0000. Simulated dial 14.104 MHz USB, QUILL.

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 78 B content · 124 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 21002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`1d6bb1c9`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Read back the park and mode

### 4. WA4XAB → KA0XTT · roger

> R -04 dB. I copied the details.

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 71 B content · 117 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 21004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`cf19a1d9`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Prepare the agreed offline spot

### 5. WA4XAB → LOCAL · spot

> Draft the offline spot for KA0XTT, US-0000, 14.104 MHz USB dial, QUILL, 1601Z.

Public comment · none

16:01:46.064–16:01:46.064 UTC · Local observation · 0 B content · 0 B link · HF250 normal 0 s · ID tail 0 s.

Operator · Draft the offline spot for KA0XTT, US-0000, 14.104 MHz USB dial, QUILL, 1601Z.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Local action · no burst | KA0XTT/WA4XAB · #1 #2 #3 #4 | Spot drafted | Save the mock spot in the activity

### 6. KA0XTT → WA4XAB · QSL

> Thanks for the help, 73

Public comment · none

16:01:50.064–16:02:12.580 UTC · directed text · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 21004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`22c3f712`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #6 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #6 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:01:46.064 | WA4XAB | spot | Local spot draft for KA0XTT, US-0000, 14.104 MHz USB dial, QUILL, 1601Z.
#6 | 16:02:12.580 | KA0XTT, WA4XAB | activation | One hunter QSO for the acknowledged exchange.

After the trace, KA0XTT adds a private note. “Ask a hunter when the phone has no data.”

## Operating sources

- [POTA activator guide, calls, logs and spotting](https://docs.pota.app/docs/activator_reference/activator_guide-english.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
