# X1-12 · A sprint exchange and a handoff

[Contests in the corpus](README.md) · [JSON fixture](x1-12-a-sprint-exchange-and-a-handoff.json) · [Two-screen study](index.html#X1-12)

Use the North American Sprint exchange and QSY practice in a fictional digital drill.

40 m · HF250 normal · -2 dB (2500 Hz) · drift +0.2 Hz/min. Short skip with a quiet noise floor.

Station | Role
--- | ---
KA0XTT | Soliciting sprinter
WA4XAB | Answering sprinter

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Reserve the serial for this contact. Repeating a field must keep its original number.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ sprint

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-contest (44) · 29 B content · 41 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Ready for your number

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 47 B content · 93 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 12002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`0ed4e04b`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Verify pending serial, name and state
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> 017 KIT TN

Public comment · none

16:00:53.032–16:01:15.548 UTC · contest-l (7) · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 12002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`8c0f74b3`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Listen for the other exchange or a fill
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Give your own serial, name and state

### 4. WA4XAB → KA0XTT · report

> R 042 RUE VA

Public comment · none

16:01:19.548–16:01:42.064 UTC · contest-l (7) · 60 B content · 106 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 12004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #3 (`4b5db8c1`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Contest exchange | Copy 042 and release the frequency
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Contest exchange | Listen for the other exchange or a fill

### 5. KA0XTT → WA4XAB · QSL

> TU, frequency yours

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 12004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`bb209111`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Review log and offer 73

### 6. WA4XAB → ALL · CQ

> CQ sprint, looking for the next station

Public comment · none

16:02:12.580–16:02:35.096 UTC · cq-contest (44) · 37 B content · 49 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → ALL | Band invitation 6 · #6 | Invitation | Select the invitation and reply
WA4XAB | Out · WA4XAB → ALL | Band invitation 6 · #6 | Invitation | Listen for a full call

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | contest | Log 017 KIT TN against 042 RUE VA with both calls. The solicitor moves and the answering station may solicit here.

After the trace, KA0XTT adds a private note. “Next serial is 018 after the move.”

## Operating sources

- [NCJ North American Sprint rules, exchange and QSY](https://ncjweb.com/Sprint-Rules.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
