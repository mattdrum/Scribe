# X1-05 · A scheduled call without CQ

[Normal QSOs in the corpus](README.md) · [JSON fixture](x1-05-a-scheduled-call-without-cq.json) · [Two-screen study](index.html#X1-05)

Two operators arranged a receiver test yesterday. The first line is addressed to the expected partner.

80 m · HF250 normal · -1 dB (2500 Hz) · drift +0 Hz/min. Steady local evening path.

Station | Role
--- | ---
KA0XTT | Sked initiator
WA4XAB | Expected sked partner

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Opening from a favorite must allow a directed first line with no CQ parent.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> Are you there for the filter sked?

Public comment · none

16:00:00.000–16:00:22.516 UTC · directed text · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 5001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Confirm the scheduled filter configuration

### 2. WA4XAB → KA0XTT · reply

> Ready. Narrow filter in.

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 50 B content · 96 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 5001 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`21469048`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Report narrow-filter copy
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -01 dB. Copy every word.

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 5003 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`4261ba19`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Acknowledge the value and send your report

### 4. WA4XAB → KA0XTT · roger

> R -03 dB with the narrow filter.

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 71 B content · 117 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 5003 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`e06717de`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> Got both readings.

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 5005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`d82ef483`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Review log and offer 73

### 6. WA4XAB → KA0XTT · 73

> 73 until the next test

Public comment · none

16:02:12.580–16:02:35.096 UTC · 73-closing (51) · 48 B content · 94 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 5005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`b56cb282`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 80 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | qso | Directed opening with both filter readings, new contact today.

After the trace, WA4XAB adds a private note. “Mark the filter switch before the next sked.”

## Operating sources

- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
