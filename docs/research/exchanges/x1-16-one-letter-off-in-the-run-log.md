# X1-16 · One letter off in the run log

[Contests in the corpus](README.md) · [JSON fixture](x1-16-one-letter-off-in-the-run-log.json) · [Two-screen study](index.html#X1-16)

The decoder copies a valid call field. The runner types a different reserved suffix into the local exchange draft.

40 m · HF250 normal · -4 dB (2500 Hz) · drift -0.4 Hz/min. Fading tails on the searcher's first call.

Station | Role
--- | ---
KA0XTT | Contest runner
WA4XAB | Searching station

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Keep the mistaken entry visible while the operator reviews the other station's correction.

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

> Looking for number

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 45 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 16002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`0ed4e04b`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> 029 KIT TN

**Public comment** · I typed WA4XAC. Correct?

16:00:53.032–16:01:15.548 UTC · contest-l (7) · 75 B content · 121 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 16002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`925c3c11`)

Operator · Read back the copied exchange and check the outgoing event fields. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Listen for the other exchange or a fill
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Contest exchange | Check typed peer call against own ID

### 4. WA4XAB → KA0XTT · chat line

> Negative. My suffix is XAB. Full call WA4XAB.

Public comment · none

16:01:19.548–16:02:00.680 UTC · directed text · 84 B content · 142 B link · HF250 normal 37.232 s · HF250 flutter 101.248 s · ID tail 3.9 s.

QUILL DIRECT 16004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · supersede #3 (`ffef9fb7f8278458`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Correction proposed | Review suffix and repeat the same serial
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Correction proposed | Wait for read-back

### 5. KA0XTT → WA4XAB · report

> 029 KIT TN

**Public comment** · WA4XAB copied.

16:02:04.680–16:02:27.196 UTC · contest-l (7) · 69 B content · 115 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 16004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`c2c8796b`)

Operator · Read back the copied exchange and check the outgoing event fields. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Contest exchange | Listen for the other exchange or a fill
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Contest exchange | Copy fields and send exchange or TU

### 6. WA4XAB → KA0XTT · report

> R 012 RUE VA

Public comment · none

16:02:31.196–16:02:53.712 UTC · contest-l (7) · 60 B content · 106 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 16006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`34cf7eba`)

Operator · Read back the copied exchange and check the outgoing event fields.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Contest exchange | Copy serial 012 and close
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Contest exchange | Listen for the other exchange or a fill

### 7. KA0XTT → WA4XAB · QSL

> TU, moving

Public comment · none

16:02:57.712–16:03:20.228 UTC · directed text · 53 B content · 99 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 16006 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #6 (`28f0ce0e`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:03:20.228 | KA0XTT, WA4XAB | contest | One row under WA4XAB. Retain the correction and original sent serial 029.

After the trace, KA0XTT adds a private note. “Check the decoded call before touching the keyboard.”

## Operating sources

- [NCJ North American Sprint rules, exchange and QSY](https://ncjweb.com/Sprint-Rules.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
