# X1-45 · A proposed callsign correction

[Failures in the corpus](README.md) · [JSON fixture](x1-45-a-proposed-callsign-correction.json) · [Two-screen study](index.html#X1-45)

The caller types a similar reserved call into a card draft and sends it. The intended peer sees the mistake in the card.

2 m · A1 QPSK · +18 dB (demodulated FM audio) · drift +0.1 Hz/min. Readable audio with a clipped first syllable.

Station | Role
--- | ---
KA0XTT | Calling operator
WA4XAB | Correcting operator

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A received correction cannot replace the original. Review it before editing the local peer field.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ from Slate Gate

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq (40) · 33 B content · 45 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Ridge station, WA4XAB

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 52 B content · 98 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 45002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`2d5c4b62`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · card

> First ridge contact

Public comment · none

16:00:18.188–16:00:23.282 UTC · classic-l (1) · 55 B content · 101 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 45002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`e66f925e`)

Card addressee · WA4XAC

Operator · Choose the card and verify both station fields before sending.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Card exchanged | Wait for the card receipt
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Card exchanged | Compare envelope and card addressees

### 4. WA4XAB → KA0XTT · chat line

> My call is WA4XAB. The card shows WA4XAC.

Public comment · none

16:00:27.282–16:00:32.950 UTC · directed text · 81 B content · 127 B link · A1 QPSK 1.768 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 45004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · supersede #3 (`d77404a0c1c62c62`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Correction proposed | Review correction against the sent card
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Correction proposed | Wait for read-back

### 5. KA0XTT → LOCAL · review

> Accept the typed-call correction for the local draft. Keep both received objects.

Public comment · none

16:00:36.950–16:00:36.950 UTC · Local observation · 0 B content · 0 B link · A1 QPSK 0 s · ID tail 0 s.

Operator · Accept the typed-call correction for the local draft. Keep both received objects.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Local action · no burst | KA0XTT/WA4XAB · #1 #2 #3 #4 | Reviewed locally | Save the reviewed local entry
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Correction proposed | Wait for read-back

### 6. KA0XTT → WA4XAB · card

> First ridge contact

**Public comment** · Corrected suffix XAB.

16:00:40.950–16:00:46.044 UTC · classic-l (1) · 70 B content · 116 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 45004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`901fed2b`)

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #6 | Card exchanged | Wait for the card receipt
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #6 | Card exchanged | Check corrected suffix and acknowledge

### 7. WA4XAB → KA0XTT · roger

> Copied the corrected card

Public comment · none

16:00:50.044–16:00:55.138 UTC · directed text · 57 B content · 103 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 45007 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #6 (`aa3c2d6f`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #6 #7 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #6 #7 | Copy acknowledged | Listen for confirmation or the next turn

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:00:36.950 | KA0XTT | amendment | Review the peer field locally. Keep the outgoing mistaken card and the proposal.
#7 | 16:00:55.138 | KA0XTT, WA4XAB | qso | Save one ridge contact under WA4XAB and attach the second card.

After the trace, KA0XTT adds a private note. “Mixed up my handwritten B and C.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
