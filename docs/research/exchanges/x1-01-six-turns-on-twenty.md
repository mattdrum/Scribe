# X1-01 · Six turns on twenty

[Normal QSOs in the corpus](README.md) · [JSON fixture](x1-01-six-turns-on-twenty.json) · [Two-screen study](index.html#X1-01)

A lunchtime opening leaves enough time for both reports and a short closing.

20 m · HF250 normal · -4 dB (2500 Hz) · drift +0.1 Hz/min. Stable through the last over.

Station | Role
--- | ---
KA0XTT | Calling station
WA4XAB | Answering station

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A report alone can look like a completed contact. Wait for evidence that the far end copied it.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ EM17

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 31 B content · 43 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> FN31

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 45 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 1002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`edf5fbc9`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Check FN31 and send the measured report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -04 dB

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 46 B content · 92 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 1002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`19085ea6`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Check the signed dB reading and answer R plus report

### 4. WA4XAB → KA0XTT · roger

> R -06 dB

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 1004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`321b10d8`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm both reports
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> Both reports copied

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 1004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`08fa6597`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Send courtesy 73

### 6. WA4XAB → KA0XTT · 73

> 73

Public comment · none

16:02:12.580–16:02:35.096 UTC · 73-closing (51) · 39 B content · 85 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 1006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`102818e7`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | qso | EM17/FN31 and both signed dB reports. Each operator accepts one row.

After the trace, WA4XAB adds a private note. “First contact on the low dipole.”

## Operating sources

- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
