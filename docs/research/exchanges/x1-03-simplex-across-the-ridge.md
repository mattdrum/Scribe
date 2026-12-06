# X1-03 · Simplex across the ridge

[Normal QSOs in the corpus](README.md) · [JSON fixture](x1-03-simplex-across-the-ridge.json) · [Two-screen study](index.html#X1-03)

The hilltop calls from a portable FM station. The valley station wants a readability check before packing up.

2 m · A1 QPSK · +18 dB (demodulated FM audio) · drift +0.3 Hz/min. Short flutter when a vehicle passes.

Station | Role
--- | ---
KA0XTT | Hilltop portable
WA4XAB | Valley base

Fresh scenario with no earlier contact in the local session.

**Operator decision.** An FM audio SNR and a voice readability report describe different things. Keep the unit with each report.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ simplex, Ridge Gate listening

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq (40) · 40 B content · 52 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Valley base here. Copy me on the hill?

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 53 B content · 99 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 3002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`30da259a`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Give an audio-readability check
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> Clear audio, brief flutter on the tail

Public comment · none

16:00:18.188–16:00:23.282 UTC · signal-report (47) · 55 B content · 101 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 3002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`52bdd56d`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Return the valley audio report

### 4. WA4XAB → KA0XTT · roger

> R, solid copy down here

Public comment · none

16:00:27.282–16:00:32.376 UTC · directed text · 58 B content · 104 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 3004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`3ac98fcb`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> QSL valley base

Public comment · none

16:00:36.376–16:00:41.470 UTC · directed text · 53 B content · 99 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 3004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`436f2529`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Review log and offer 73

### 6. WA4XAB → KA0XTT · 73

> 73 from the valley

Public comment · none

16:00:45.470–16:00:50.564 UTC · 73-closing (51) · 46 B content · 92 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 3006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`6cfc46c0`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:00:41.470 | KA0XTT, WA4XAB | qso | Simplex contact, locations and verbatim audio reports.

After the trace, KA0XTT adds a private note. “Best copy two steps north of the gate.”

## Operating sources

- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
