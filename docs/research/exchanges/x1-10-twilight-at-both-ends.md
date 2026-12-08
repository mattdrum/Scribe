# X1-10 · Twilight at both ends

[DX in the corpus](README.md) · [JSON fixture](x1-10-twilight-at-both-ends.json) · [Two-screen study](index.html#X1-10)

The operators suspect grey-line enhancement. They can compare local light but cannot determine the propagation path from the exchange.

40 m · HF250 normal · -6 dB (2500 Hz) · drift +0.4 Hz/min. Signals rise at dusk and fall within a few minutes.

Station | Role
--- | ---
KA0XTT | Dusk station
WA4XAB | Dawn station

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Keep the path hypothesis out of the measured signal field.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ facing the sunset

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-dx (41) · 33 B content · 45 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Sunrise here at Reed Inlet

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 54 B content · 100 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 10002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`9cc042c1`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the measured reading and optional light observation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -06 dB

**Public comment** · You rose two divisions in the last minute.

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 65 B content · 111 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 10002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`313bb448`)

Operator · Check the local reading and enter the displayed report with its units. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Acknowledge the value and send your report

### 4. WA4XAB → KA0XTT · roger

> R -04 dB. Light just over the ridge.

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 72 B content · 118 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 10004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`0997d88d`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Record reports and confirm
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> QSL, grey line perhaps

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 10004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`66afb73e`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Review log and offer 73

### 6. WA4XAB → KA0XTT · 73

> 73 before the path goes

Public comment · none

16:02:12.580–16:02:35.096 UTC · 73-closing (51) · 48 B content · 94 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 10006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`3032a89f`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | qso | Report pair and local observations. Path interpretation stays tentative.

After the trace, KA0XTT adds a private note. “Compare this time with tomorrow's terminator.”

## Operating sources

- [DX Code of Conduct, listening and calling discipline](https://dx-code.com/)
- [RSGB Understanding LF and HF propagation, sunrise and sunset enhancements](https://rsgb.org/main/files/2012/10/Understanding_LF_and_HF_propagation.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
