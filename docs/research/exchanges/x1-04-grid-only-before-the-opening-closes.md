# X1-04 · Grid only before the opening closes

[Normal QSOs in the corpus](README.md) · [JSON fixture](x1-04-grid-only-before-the-opening-closes.json) · [Two-screen study](index.html#X1-04)

A rover has stopped just inside a new square. Both parties choose a minimal locator exchange.

6 m · A1 QPSK · +16 dB (demodulated FM audio) · drift +0.6 Hz/min. Brief opening with sharp dips.

Station | Role
--- | ---
KA0XTT | Ridge station
WA4XAB | Rover on a grid boundary

Fresh scenario with no earlier contact in the local session.

**Operator decision.** The previous square is still in the rover favorite. Replace it before sending.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ grid EL88

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq (40) · 36 B content · 48 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Verify current rover square

### 2. WA4XAB → KA0XTT · reply

> EM79, just crossed the line

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 54 B content · 100 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 4002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`abe4ecbb`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> EL88, copying you in EM79

Public comment · none

16:00:18.188–16:00:23.282 UTC · signal-report (47) · 54 B content · 100 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 4002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`9a5ec489`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Read back EL88

### 4. WA4XAB → KA0XTT · roger

> R EL88

Public comment · none

16:00:27.282–16:00:32.376 UTC · directed text · 54 B content · 100 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 4004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`bdab7758`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Use combined RR73
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> RR73

Public comment · none

16:00:36.376–16:00:41.470 UTC · directed text · 51 B content · 97 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 4004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`a98d3634`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 6 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:00:41.470 | KA0XTT, WA4XAB | qso | Exchange EL88 and EM79 with the current rover location. Combined close ends the contact.

After the trace, WA4XAB adds a private note. “Old square stayed in the draft until I checked it.”

## Operating sources

- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
