# X1-11 · A directional call in a pile

[DX in the corpus](README.md) · [JSON fixture](x1-11-a-directional-call-in-a-pile.json) · [Two-screen study](index.html#X1-11)

The expedition asks for western callers with low power. An eastern station waits for its invitation.

15 m · HF250 normal · -2 dB (2500 Hz) · drift -0.3 Hz/min. Two strong paths with shallow QSB.

Station | Role
--- | ---
KA0XTT | Expedition operator
WA4XAB | Western hunter
KC2XDE | Eastern hunter

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Waiting after hearing a directional CQ should use no airtime and should leave the receiver listening.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ west only first. Any QRP stations?

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-dx (41) · 43 B content · 55 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply
KC2XDE | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen until all areas are invited

### 2. KC2XDE → LOCAL · wait

> Hold call. Heard west only.

Public comment · none

16:00:56.516–16:00:56.516 UTC · Local observation · 0 B content · 0 B link · HF250 normal 0 s · ID tail 0 s.

Operator · Hold call. Heard west only.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply
KC2XDE | Local action · no burst | Band invitation 1 · #1 | Listening | Keep listening

### 3. WA4XAB → KA0XTT · reply

> West, five watts

Public comment · none

16:01:00.516–16:01:23.032 UTC · qso-exchange (46) · 46 B content · 92 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 11003 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`4d7ec350`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #3 | Caller selected | Report to the western caller
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #3 | Caller selected | Listen for the called station
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band invitation 1 · #1 | Listening | Keep listening

### 4. KA0XTT → WA4XAB · report

> -02 dB up from the noise

Public comment · none

16:01:27.032–16:01:49.548 UTC · signal-report (47) · 54 B content · 100 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 11003 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #3 (`447ff8b1`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #3 #4 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #3 #4 | Report | Acknowledge the value and send your report
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | Band invitation 1 · #1 | Listening | Keep listening

### 5. WA4XAB → KA0XTT · roger

> R -03 dB

Public comment · none

16:01:53.548–16:02:16.064 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 11005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #4 (`6b2ffde1`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #3 #4 #5 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #3 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band invitation 1 · #1 | Listening | Keep listening

### 6. KA0XTT → WA4XAB · QSL

> RR73

Public comment · none

16:02:20.064–16:02:42.580 UTC · directed text · 51 B content · 97 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 11005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #5 (`2ccc5309`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #3 #4 #5 #6 | Confirmed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #3 #4 #5 #6 | Confirmed | Return to band activity
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | Band invitation 1 · #1 | Listening | Keep listening

### 7. KA0XTT → ALL · CQ

> CQ all areas now

Public comment · none

16:02:46.580–16:03:09.096 UTC · cq-dx (41) · 31 B content · 43 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 7 · #7 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 7 · #7 | Invitation | Select the fresh all-areas invitation
KC2XDE | In · KA0XTT → ALL | Band invitation 7 · #7 | Invitation | Select the fresh all-areas invitation

### 8. KC2XDE → KA0XTT · reply

> East station here

Public comment · none

16:03:13.096–16:03:35.852 UTC · qso-exchange (46) · 45 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 11008 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · reply #7 (`d731789d`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #7 #8 | Caller selected | Send the requested exchange or a report
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | Band invitation 7 · #7 | Invitation | Select the fresh all-areas invitation
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #7 #8 | Caller selected | Listen for the called station

### 9. KA0XTT → KC2XDE · report

> -01 dB

Public comment · none

16:03:39.852–16:04:02.368 UTC · signal-report (47) · 46 B content · 92 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 11008 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · reply #8 (`b35016ab`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #7 #8 #9 | Report | Listen for the return report
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | Band invitation 7 · #7 | Invitation | Select the fresh all-areas invitation
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #7 #8 #9 | Report | Acknowledge the value and send your report

### 10. KC2XDE → KA0XTT · roger

> R -02 dB

Public comment · none

16:04:06.368–16:04:29.124 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 11010 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · ack #9 (`9c0bb47b`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #7 #8 #9 #10 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | Band invitation 7 · #7 | Invitation | Select the fresh all-areas invitation
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #7 #8 #9 #10 | Copy acknowledged | Listen for confirmation or the next turn

### 11. KA0XTT → KC2XDE · QSL

> RR73

Public comment · none

16:04:33.124–16:04:55.640 UTC · directed text · 52 B content · 98 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 11010 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · ack #10 (`a9399442`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #7 #8 #9 #10 #11 | Confirmed | Return to band activity
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | Band invitation 7 · #7 | Invitation | Select the fresh all-areas invitation
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #7 #8 #9 #10 #11 | Confirmed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 15 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#6 | 16:02:42.580 | KA0XTT, WA4XAB | qso | Western QRP contact on the first invitation.
#11 | 16:04:55.640 | KA0XTT, KC2XDE | qso | Eastern contact on the new all-areas invitation.

After the trace, KC2XDE adds a private note. “Waited for an all-areas call.”

## Operating sources

- [DX Code of Conduct, listening and calling discipline](https://dx-code.com/)
- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
