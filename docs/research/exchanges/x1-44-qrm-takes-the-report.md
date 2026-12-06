# X1-44 · QRM takes the report

[Failures in the corpus](README.md) · [JSON fixture](x1-44-qrm-takes-the-report.json) · [Two-screen study](index.html#X1-44)

A burst of interference covers the return report. The caller requests only the missing field.

20 m · HF250 normal · -5 dB (2500 Hz) · drift +0.2 Hz/min. A nearby signal masks one over completely.

Station | Role
--- | ---
KA0XTT | Calling station
WA4XAB | Answering portable

Fresh scenario with no earlier contact in the local session.

**Operator decision.** An undecoded burst does not reveal the callsign or value. Ask for a fill in the last known thread.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ on twenty

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 30 B content · 42 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> EM17 portable

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 50 B content · 96 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 44002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`18eaf388`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -05 dB

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 46 B content · 92 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 44002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`ea6de709`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Send return report

### 4. WA4XAB → KA0XTT · roger

> R -04 dB

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 44004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`43fdb42e`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Energy detected · no valid decode | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · chat line

> QRM here, repeat my report only?

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 66 B content · 112 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 44005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`ea6de709`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #5 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Repeat the report only

### 6. WA4XAB → KA0XTT · report

> -04 dB again

Public comment · none

16:02:12.580–16:02:35.096 UTC · signal-report (47) · 51 B content · 97 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 44005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`1fb9fa58`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #5 #6 | Report | Confirm copied minus four
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Report | Listen for the return report

### 7. KA0XTT → WA4XAB · QSL

> Copied minus four. 73

Public comment · none

16:02:39.096–16:03:01.612 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 44007 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #6 (`743e09dc`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #5 #6 #7 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:03:01.612 | KA0XTT, WA4XAB | qso | Both reports copied after the targeted fill.

After the trace, KA0XTT adds a private note. “Nearby bursts recur about once a minute.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
