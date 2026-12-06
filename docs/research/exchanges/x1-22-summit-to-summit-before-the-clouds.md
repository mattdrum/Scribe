# X1-22 · Summit to summit before the clouds

[Activations in the corpus](README.md) · [JSON fixture](x1-22-summit-to-summit-before-the-clouds.json) · [Two-screen study](index.html#X1-22)

Two summit stations can hear one another directly. The second operator has only a few minutes before descending.

2 m · A1 QPSK · +17 dB (demodulated FM audio) · drift -0.3 Hz/min. Clear ridge-to-ridge audio with wind noise.

Station | Role
--- | ---
KA0XTT | First summit
WA4XAB | Second summit

Fresh scenario with no earlier contact in the local session.

**Operator decision.** The chaser and activator are both on summits. Copy both references before closing.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ summit W4X/XX-001

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq-sota (43) · 53 B content · 65 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Summit to summit W4X/XX-002

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 58 B content · 104 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 22002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`b551b80e`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Copy second summit and return report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> Strong readable signal, copied XX-002

Public comment · none

16:00:18.188–16:00:23.282 UTC · signal-report (47) · 57 B content · 103 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 22002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`17448c6c`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Acknowledge the value and send your report

### 4. WA4XAB → KA0XTT · roger

> R, clear. Your W4X/XX-001 copied.

Public comment · none

16:00:27.282–16:00:32.376 UTC · directed text · 75 B content · 121 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 22004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`cb20b999`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Prepare a card with both summit references
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · card

> Summit to summit

**Public comment** · Safe descent.

16:00:36.376–16:00:42.044 UTC · sota-l (12) · 94 B content · 140 B link · A1 QPSK 1.768 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 22004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`1f12ff94`)

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | S2S card | Listen for close
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | S2S card | Check both summit references

### 6. WA4XAB → KA0XTT · 73

> Thanks, packing now. 73

Public comment · none

16:00:46.044–16:00:51.138 UTC · 73-closing (51) · 48 B content · 94 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 22006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`9c035bd6`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:00:42.044 | KA0XTT, WA4XAB | activation | Each logs both fictional summit references, direct contact and reports.

After the trace, WA4XAB adds a private note. “Wrote the other summit down before packing the radio.”

## Operating sources

- [SOTA activator guidelines, summit exchange and operation](https://storage.sota.org.uk/docs/SOTA%20Activator%20guidelines.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
