# X1-19 · Two parks on one card

[Activations in the corpus](README.md) · [JSON fixture](x1-19-two-parks-on-one-card.json) · [Two-screen study](index.html#X1-19)

Two portable stations compare fictional park references US-X012 and US-X021. These deliberately non-award examples differ only in the last two characters.

40 m · HF250 normal · -3 dB (2500 Hz) · drift +0 Hz/min. Steady short-skip path.

Station | Role
--- | ---
KA0XTT | Park activator
WA4XAB | Visiting park activator

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A single Park field loses one end of a park-to-park contact.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ POTA US-X012

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-pota (42) · 36 B content · 48 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Park to park from US-X021

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 53 B content · 99 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 19002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`37e12b56`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Copy the visiting park separately from own park
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -03 dB at US-X012. Your last two are two-one?

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 69 B content · 115 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 19002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`c3e45523`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Read back the final digits

### 4. WA4XAB → KA0XTT · roger

> R -02 dB. Yes, US-X021 here.

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 75 B content · 121 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 19004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`59cb4620`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · card

> P2P contact

**Public comment** · Both park references copied.

16:01:46.064–16:02:27.196 UTC · pota-l (9) · 92 B content · 150 B link · HF250 normal 37.232 s · HF250 flutter 101.248 s · ID tail 3.9 s.

QUILL REPLY 19004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`203aa3d8`)

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | P2P card | Listen for close
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | P2P card | Review both references before filing

### 6. WA4XAB → KA0XTT · 73

> Thanks for the P2P, 73

Public comment · none

16:02:31.196–16:02:53.712 UTC · 73-closing (51) · 50 B content · 96 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 19006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`bfb2eebf`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:27.196 | KA0XTT, WA4XAB | activation | Each log has its own park and the other park, plus UTC, band, mode and peer call.

After the trace, WA4XAB adds a private note. “Verify the two park columns in the local export preview.”

## Operating sources

- [POTA activator guide, calls, logs and spotting](https://docs.pota.app/docs/activator_reference/activator_guide-english.html)
- [POTA park-to-park log guidance](https://docs.pota.app/docs/activator_reference/park_2_park.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
