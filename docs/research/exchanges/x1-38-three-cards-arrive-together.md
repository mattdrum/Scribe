# X1-38 · Three cards arrive together

[Group in the corpus](README.md) · [JSON fixture](x1-38-three-cards-arrive-together.json) · [Two-screen study](index.html#X1-38)

An album keeper asks for three fictional display cards. Three peers start on distinct lanes at the same model time and cannot hear one another while sending.

20 m · HF250 normal · +2 dB (2500 Hz) · drift +0 Hz/min. Three separated lanes fit a simulated wideband receive window.

Station | Role
--- | ---
KA0XTT | Club album keeper
WA4XAB | Map-card sender
KC2XDE | Bench-card sender
KB7XFG | Trail-card sender

Album keeper monitors three agreed lanes. The three other stations each have a copy of the album request before their card burst.

**Operator decision.** Arrival order is no clue to parentage. Each card answers the same album request and keeps its own sender.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> Album check. Please send your cards on your agreed lanes.

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 46 B content · 58 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Shared session · #1 | Invitation | Prepare own card on agreed lane
KC2XDE | In · KA0XTT → ALL | Shared session · #1 | Invitation | Prepare own card on agreed lane
KB7XFG | In · KA0XTT → ALL | Shared session · #1 | Invitation | Prepare own card on agreed lane

### 2. WA4XAB → KA0XTT · card

> Reed Gate map

**Public comment** · River bend at the footbridge.

16:00:26.516–16:00:49.032 UTC · classic-l (1) · 69 B content · 81 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`343df6d1`)

Simultaneous album window · offset -900 Hz · all screens sampled at 16:00:49.632 UTC.

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KB7XFG → KA0XTT · 900 Hz | Shared session · #1 #2 #3 #4 | Card exchanged | Open card or acknowledge it
WA4XAB | Own simultaneous card · -900 Hz · receiver muted | Shared session · #1 #2 | Card exchanged | Wait for own card receipt
KC2XDE | Own simultaneous card · 0 Hz · receiver muted | Shared session · #1 #3 | Card exchanged | Wait for own card receipt
KB7XFG | Own simultaneous card · 900 Hz · receiver muted | Shared session · #1 #4 | Card exchanged | Wait for own card receipt

### 3. KC2XDE → KA0XTT · card

> Bench night

**Public comment** · New tuning dial.

16:00:26.516–16:00:49.272 UTC · classic-l (1) · 61 B content · 73 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

SCRIBE REF · reply #1 (`343df6d1`)

Simultaneous album window · offset +0 Hz · all screens sampled at 16:00:49.632 UTC.

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KB7XFG → KA0XTT · 900 Hz | Shared session · #1 #2 #3 #4 | Card exchanged | Open card or acknowledge it
WA4XAB | Own simultaneous card · -900 Hz · receiver muted | Shared session · #1 #2 | Card exchanged | Wait for own card receipt
KC2XDE | Own simultaneous card · 0 Hz · receiver muted | Shared session · #1 #3 | Card exchanged | Wait for own card receipt
KB7XFG | Own simultaneous card · 900 Hz · receiver muted | Shared session · #1 #4 | Card exchanged | Wait for own card receipt

### 4. KB7XFG → KA0XTT · card

> Trail day

**Public comment** · Last marker on the ridge.

16:00:26.516–16:00:49.632 UTC · classic-l (1) · 64 B content · 76 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.5 s.

SCRIBE REF · reply #1 (`343df6d1`)

Simultaneous album window · offset +900 Hz · all screens sampled at 16:00:49.632 UTC.

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KB7XFG → KA0XTT · 900 Hz | Shared session · #1 #2 #3 #4 | Card exchanged | Open card or acknowledge it
WA4XAB | Own simultaneous card · -900 Hz · receiver muted | Shared session · #1 #2 | Card exchanged | Wait for own card receipt
KC2XDE | Own simultaneous card · 0 Hz · receiver muted | Shared session · #1 #3 | Card exchanged | Wait for own card receipt
KB7XFG | Own simultaneous card · 900 Hz · receiver muted | Shared session · #1 #4 | Card exchanged | Wait for own card receipt

### 5. KA0XTT → WA4XAB · roger

> Map card copied

Public comment · none

16:00:53.632–16:01:16.148 UTC · directed text · 55 B content · 67 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · ack #2 (`af545b5b`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #5 | Copy acknowledged | File map-card receipt
KC2XDE | In · KA0XTT → WA4XAB | Shared session · #1 #3 #5 | Copy acknowledged · original unavailable | Read standalone and ask for context
KB7XFG | In · KA0XTT → WA4XAB | Shared session · #1 #4 #5 | Copy acknowledged · original unavailable | Read standalone and ask for context

### 6. KA0XTT → KC2XDE · roger

> Bench card copied

Public comment · none

16:01:20.148–16:01:42.664 UTC · directed text · 58 B content · 70 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · ack #3 (`44b7385f`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → KC2XDE | Shared session · #1 #2 #5 #6 | Copy acknowledged · original unavailable | Read standalone and ask for context
KC2XDE | In · KA0XTT → KC2XDE | Shared session · #1 #3 #5 #6 | Copy acknowledged | File bench-card receipt
KB7XFG | In · KA0XTT → KC2XDE | Shared session · #1 #4 #5 #6 | Copy acknowledged · original unavailable | Read standalone and ask for context

### 7. KA0XTT → KB7XFG · roger

> Trail card copied

Public comment · none

16:01:46.664–16:02:09.180 UTC · directed text · 59 B content · 71 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · ack #4 (`8265ac51`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KB7XFG | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → KB7XFG | Shared session · #1 #2 #5 #6 #7 | Copy acknowledged · original unavailable | Read standalone and ask for context
KC2XDE | In · KA0XTT → KB7XFG | Shared session · #1 #3 #5 #6 #7 | Copy acknowledged · original unavailable | Read standalone and ask for context
KB7XFG | In · KA0XTT → KB7XFG | Shared session · #1 #4 #5 #6 #7 | Copy acknowledged | File trail-card receipt

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:02:09.180 | KA0XTT | attachment | File three independent cards against one album request and keep the three receipt times.

After the trace, KA0XTT adds a private note. “Pick the trail card for the club noticeboard.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
