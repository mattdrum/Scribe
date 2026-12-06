# X1-47 · The CQ caller never answers

[Failures in the corpus](README.md) · [JSON fixture](x1-47-the-cq-caller-never-answers.json) · [Two-screen study](index.html#X1-47)

A searcher answers twice. The listening record ends with no sign that the original caller copied either reply.

17 m · HF250 normal · -6 dB (2500 Hz) · drift -0.2 Hz/min. Caller audible once, return path unknown.

Station | Role
--- | ---
KA0XTT | CQ caller
WA4XAB | Hopeful searcher

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A timeout cannot distinguish a closed station from a blocked return path.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ any station

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 29 B content · 41 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the CQ and call once

### 2. WA4XAB → KA0XTT · reply

> FN31

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 45 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 47002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`b16dcbe8`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Energy detected · no valid decode | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. WA4XAB → LOCAL · wait

> One quiet listening window. Choose a single manual repeat.

Public comment · none

16:01:23.032–16:01:23.032 UTC · Local observation · 0 B content · 0 B link · HF250 normal 0 s · ID tail 0 s.

Operator · One quiet listening window. Choose a single manual repeat.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Energy detected · no valid decode | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | Local action · no burst | KA0XTT/WA4XAB · #1 #2 | Listening | Choose one manual repeat or stop

### 4. WA4XAB → KA0XTT · reply

> FN31, still listening

Public comment · none

16:01:27.032–16:01:49.548 UTC · qso-exchange (46) · 54 B content · 100 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 47004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`b16dcbe8`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Energy detected · no valid decode | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #4 | Caller selected | Listen for the called station

### 5. WA4XAB → LOCAL · timeout

> End attempt after the second quiet window.

Public comment · none

16:02:23.548–16:02:23.548 UTC · Local observation · 0 B content · 0 B link · HF250 normal 0 s · ID tail 0 s.

Operator · End attempt after the second quiet window.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Energy detected · no valid decode | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | Local action · no burst | KA0XTT/WA4XAB · #1 #2 #4 | Timed out | Archive the incomplete attempt

## Log and private notes

All entries below use 2026-06-27 UTC, 17 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:23.548 | WA4XAB | attempt | Keep CQ and both calls with UTC. No report, contact credit or QSL.

After the trace, WA4XAB adds a private note. “Try another opening tomorrow.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
