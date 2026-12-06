# X1-14 · A runner holds the lane

[Contests in the corpus](README.md) · [JSON fixture](x1-14-a-runner-holds-the-lane.json) · [Two-screen study](index.html#X1-14)

Two search-and-pounce operators stop on the same runner. The second listens through the first contact.

15 m · HF250 normal · -1 dB (2500 Hz) · drift +0 Hz/min. Even signals from both search stations.

Station | Role
--- | ---
KA0XTT | Run station
WA4XAB | First searcher
KC2XDE | Second searcher

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Reusing the run favorite must clear the previous caller while retaining the runner's class.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ Field Day

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-contest (44) · 32 B content · 44 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply
KC2XDE | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> First caller

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 44 B content · 90 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 14002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`fad71234`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 3. KA0XTT → WA4XAB · report

> 3A EMA

Public comment · none

16:00:53.032–16:01:15.548 UTC · contest-l (7) · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 14002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`e801dccf`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Listen for the other exchange or a fill
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Copy fields and send exchange or TU
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 4. WA4XAB → KA0XTT · report

> R 1D CT

Public comment · none

16:01:19.548–16:01:42.064 UTC · contest-l (7) · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 14004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #3 (`e51e314d`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Contest exchange | Copy fields and send exchange or TU
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Contest exchange | Listen for the other exchange or a fill
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 5. KA0XTT → ALL · QSL

> TU, QRZ?

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 49 B content · 61 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · ack #4 (`3b0e3340`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → ALL | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for the next runner or reply to QRZ
KC2XDE | In · KA0XTT → ALL | KA0XTT/WA4XAB · #5 | Confirmed · original unavailable | Listen for the next runner or reply to QRZ

### 6. KC2XDE → KA0XTT · reply

> Second caller here

Public comment · none

16:02:12.580–16:02:35.336 UTC · qso-exchange (46) · 46 B content · 92 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 14006 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`855862ab`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #5 #6 | Caller selected | Clear old caller and send runner exchange
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for the next runner or reply to QRZ
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #5 #6 | Caller selected | Listen for the called station

### 7. KA0XTT → KC2XDE · report

> 3A EMA

Public comment · none

16:02:39.336–16:03:01.852 UTC · contest-l (7) · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 14006 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · reply #6 (`669dc495`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #5 #6 #7 | Contest exchange | Listen for the other exchange or a fill
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for the next runner or reply to QRZ
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #5 #6 #7 | Contest exchange | Copy fields and send exchange or TU

### 8. KC2XDE → KA0XTT · report

> R 1B NH

Public comment · none

16:03:05.852–16:03:28.608 UTC · contest-l (7) · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 14008 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · reply #7 (`66e76025`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #5 #6 #7 #8 | Contest exchange | Copy fields and send exchange or TU
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for the next runner or reply to QRZ
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #5 #6 #7 #8 | Contest exchange | Listen for the other exchange or a fill

### 9. KA0XTT → KC2XDE · QSL

> TU

Public comment · none

16:03:32.608–16:03:55.124 UTC · directed text · 50 B content · 96 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 14008 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · ack #8 (`8a760497`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #5 #6 #7 #8 #9 | Confirmed | Listen for 73 or another caller
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for the next runner or reply to QRZ
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #5 #6 #7 #8 #9 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 15 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | contest | First row has 3A EMA and 1D CT.
#9 | 16:03:55.124 | KA0XTT, KC2XDE | contest | Second row has 3A EMA and 1B NH. The searchers keep moving.

After the trace, KA0XTT adds a private note. “Runner stayed put for both calls.”

## Operating sources

- [ARRL Field Day rules, exchange and duplicate scope](https://www.arrl.org/field-day-rules)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
