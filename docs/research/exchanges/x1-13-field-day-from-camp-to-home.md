# X1-13 · Field Day from camp to home

[Contests in the corpus](README.md) · [JSON fixture](x1-13-field-day-from-camp-to-home.json) · [Two-screen study](index.html#X1-13)

Two fictional groups rehearse the Field Day class and section exchange. The second operates one transmitter on emergency power from home.

20 m · HF250 normal · -3 dB (2500 Hz) · drift -0.1 Hz/min. Stable path with background generator noise.

Station | Role
--- | ---
KA0XTT | Two-transmitter portable group
WA4XAB | Home emergency-power station

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A signal report cannot fill a missing operating class or section.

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

### 2. WA4XAB → KA0XTT · reply

> Ready for your class

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 47 B content · 93 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 13002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`fad71234`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send class and section
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> 2A TN

Public comment · none

16:00:53.032–16:01:15.548 UTC · contest-l (7) · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 13002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`352198cd`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Listen for the other exchange or a fill
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Copy 2A TN and return own class

### 4. WA4XAB → KA0XTT · report

> R 1E VA

Public comment · none

16:01:19.548–16:01:42.064 UTC · contest-l (7) · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 13004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #3 (`572af5ab`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Contest exchange | Check both event fields before filing
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Contest exchange | Listen for the other exchange or a fill

### 5. KA0XTT → WA4XAB · QSL

> Thanks, copied 1E VA

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 59 B content · 105 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 13004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`e2cbbbb9`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | contest | Save the two classes, sections, band and digital mode. No serial or RST required.

After the trace, WA4XAB adds a private note. “Put section ahead of the free-text greeting in my favorite.”

## Operating sources

- [ARRL Field Day rules, exchange and duplicate scope](https://www.arrl.org/field-day-rules)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
