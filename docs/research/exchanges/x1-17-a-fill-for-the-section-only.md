# X1-17 · A fill for the section only

[Contests in the corpus](README.md) · [JSON fixture](x1-17-a-fill-for-the-section-only.json) · [Two-screen study](index.html#X1-17)

Operators rehearse the ordering of a Sweepstakes exchange. The searcher misses the section while copying the check.

80 m · HF250 normal · -4 dB (2500 Hz) · drift +0.2 Hz/min. Noise masks one operator's attention.

Station | Role
--- | ---
KA0XTT | Sweepstakes practice caller
WA4XAB | Searching trainee

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A fill request should preserve four copied fields and keep the serial fixed.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ Sweepstakes practice

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-contest (44) · 35 B content · 47 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Ready to copy

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 44 B content · 90 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 17002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`7c59d6b1`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> 055 A KA0XTT 91 TN

Public comment · none

16:00:53.032–16:01:15.548 UTC · contest-l (7) · 68 B content · 114 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 17002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`ff84a4c6`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Listen for the other exchange or a fill
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Review copied fields and request a fill if needed

### 4. WA4XAB → KA0XTT · chat line

> Section only please

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 54 B content · 100 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 17004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #3 (`3af4e791`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Repeat the section only
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Listen for the answer

### 5. KA0XTT → WA4XAB · chat line

> TN, Tennessee

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 17004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`a2fc024f`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Reply to this line

### 6. WA4XAB → KA0XTT · report

> R 008 Q WA4XAB 08 VA

Public comment · none

16:02:12.580–16:02:35.096 UTC · contest-l (7) · 70 B content · 116 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 17006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`f84acbfd`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Contest exchange | Verify check and section before TU
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Contest exchange | Listen for the other exchange or a fill

### 7. KA0XTT → WA4XAB · QSL

> TU, copied 008 Q WA4XAB 08 VA

Public comment · none

16:02:39.096–16:03:01.612 UTC · directed text · 74 B content · 120 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 17006 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #6 (`3aa0f005`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 80 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:03:01.612 | KA0XTT, WA4XAB | contest | Store serial, precedence, callsign, check and section for both copies. Practice record only.

After the trace, WA4XAB adds a private note. “Missed the last field while tabbing to section.”

## Operating sources

- [ARRL Sweepstakes, exchange fields and order](https://www.arrl.org/sweepstakes)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
