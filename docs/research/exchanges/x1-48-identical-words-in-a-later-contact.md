# X1-48 · Identical words in a later contact

[Failures in the corpus](README.md) · [JSON fixture](x1-48-identical-words-in-a-later-contact.json) · [Two-screen study](index.html#X1-48)

A second invitation genuinely uses the same words and identical application bytes, after the first session has closed.

2 m · A1 QPSK · +23 dB (demodulated FM audio) · drift +0 Hz/min. Two clear sessions minutes apart.

Station | Role
--- | ---
KA0XTT | Twice-heard caller
WA4XAB | Station on listening watch

Both shifts use the same station identities and wording. Closing the first check ends its local session.

**Operator decision.** Content identity can repeat across sessions. Two independently timed receptions can represent two distinct operator intents.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ from the practice desk

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq (40) · 34 B content · 46 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Answer for the first shift

### 2. WA4XAB → KA0XTT · reply

> First shift checking the audio

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 53 B content · 99 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 48002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`8f8a89eb`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · QSL

> Good copy, ending shift one

Public comment · none

16:00:18.188–16:00:23.282 UTC · directed text · 59 B content · 105 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 48002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #2 (`0f1ccb6d`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Confirmed | Review log and offer 73

### 4. KA0XTT → ALL · CQ

> CQ from the practice desk

Public comment · none

16:02:32.282–16:02:37.376 UTC · cq (40) · 34 B content · 46 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 4 · #4 | Invitation | Listen for a fresh second-shift reply
WA4XAB | In · KA0XTT → ALL | Band invitation 4 · #4 | Invitation | Open a fresh local occurrence

### 5. WA4XAB → KA0XTT · reply

> Second shift, checking after changing the lead

Public comment · none

16:02:41.376–16:02:46.470 UTC · qso-exchange (46) · 57 B content · 103 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 48005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #4 (`8f8a89eb`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · second shift · #4 #5 | Caller selected | Confirm the check on the replacement lead
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · second shift · #4 #5 | Caller selected | Listen for the called station

### 6. KA0XTT → WA4XAB · QSL

> Good copy, ending shift two

Public comment · none

16:02:50.470–16:02:55.564 UTC · directed text · 59 B content · 105 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 48005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #5 (`bd46b867`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · second shift · #4 #5 #6 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · second shift · #4 #5 #6 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#3 | 16:00:23.282 | KA0XTT, WA4XAB | qso | One short two-way check, first session.
#6 | 16:02:55.564 | KA0XTT, WA4XAB | qso | Second check, fresh transfer context and time. Same root bytes need a separate local occurrence.

After the trace, WA4XAB adds a private note. “Second shift used the replacement lead.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
