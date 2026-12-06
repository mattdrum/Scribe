# X1-50 · A delayed close after a fresh CQ

[Failures in the corpus](README.md) · [JSON fixture](x1-50-a-delayed-close-after-a-fresh-cq.json) · [Two-screen study](index.html#X1-50)

The first hunter delays its courtesy 73. The runner has begun a second contact when that closing line arrives.

15 m · HF250 normal · -3 dB (2500 Hz) · drift +0.2 Hz/min. Two strong stations, one late returning station.

Station | Role
--- | ---
KA0XTT | Running station
WA4XAB | First hunter
KC2XDE | New hunter

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Closing the highlighted conversation would dismiss the new hunter. Bind the late closing to the earlier RR73.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ short contacts

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 32 B content · 44 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply
KC2XDE | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> EM17

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 45 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 50002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`3b61b2cb`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 3. KA0XTT → WA4XAB · report

> -03 dB

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 46 B content · 92 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 50002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`5cb8d181`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Acknowledge the value and send your report
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 4. WA4XAB → KA0XTT · roger

> R -04 dB

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 50004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`b4147b8e`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 5. KA0XTT → WA4XAB · QSL

> RR73

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 51 B content · 97 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 50004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`bbaa5c3f`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Send a courtesy close when ready
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 6. KA0XTT → ALL · CQ

> CQ short contacts again

Public comment · none

16:02:12.580–16:02:35.096 UTC · cq (40) · 34 B content · 46 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 6 · #6 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 6 · #6 | Invitation | Select the invitation and reply
KC2XDE | In · KA0XTT → ALL | Band invitation 6 · #6 | Invitation | Select the invitation and reply

### 7. KC2XDE → KA0XTT · reply

> FN31

Public comment · none

16:02:39.096–16:03:01.852 UTC · qso-exchange (46) · 45 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 50007 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · reply #6 (`292b5e39`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #6 #7 | Caller selected | Keep the new caller selected
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | Band invitation 6 · #6 | Invitation | Select the invitation and reply
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #6 #7 | Caller selected | Listen for the called station

### 8. WA4XAB → KA0XTT · 73

> 73 and thanks

Public comment · none

16:03:05.852–16:03:28.368 UTC · 73-closing (51) · 44 B content · 90 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 50008 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`4a28b4e6`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT · late close in first contact | KA0XTT/KC2XDE · #6 #7 | Caller selected | Keep the new caller selected
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #8 | Closed | Return to band activity
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | KA0XTT/KC2XDE · #6 #7 | Caller selected | Listen for the called station

### 9. KA0XTT → KC2XDE · report

> -02 dB

Public comment · none

16:03:32.368–16:03:54.884 UTC · signal-report (47) · 46 B content · 92 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 50007 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · reply #7 (`f6442119`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #6 #7 #9 | Report | Listen for the return report
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #8 | Closed | Return to band activity
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #6 #7 #9 | Report | Acknowledge the value and send your report

### 10. KC2XDE → KA0XTT · roger

> R -01 dB

Public comment · none

16:03:58.884–16:04:21.640 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 50010 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · ack #9 (`3566e0e2`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #6 #7 #9 #10 | Copy acknowledged | Confirm second contact
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #8 | Closed | Return to band activity
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #6 #7 #9 #10 | Copy acknowledged | Listen for confirmation or the next turn

### 11. KA0XTT → KC2XDE · QSL

> RR73

Public comment · none

16:04:25.640–16:04:48.156 UTC · directed text · 52 B content · 98 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 50010 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · ack #10 (`1d443551`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #6 #7 #9 #10 #11 | Confirmed | Return to band activity
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #8 | Closed | Return to band activity
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #6 #7 #9 #10 #11 | Confirmed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 15 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | qso | Confirm the first contact and retain its closing target.
#11 | 16:04:48.156 | KA0XTT, KC2XDE | qso | Confirm the second independently. The delayed 73 belongs only to the first row.

After the trace, KA0XTT adds a private note. “First hunter's closing arrived between the next caller and its report.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
