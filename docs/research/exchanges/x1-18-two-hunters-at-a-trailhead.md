# X1-18 · Two hunters at a trailhead

[Activations in the corpus](README.md) · [JSON fixture](x1-18-two-hunters-at-a-trailhead.json) · [Two-screen study](index.html#X1-18)

The activator is inside fictional park US-0000. Hunters send full calls, then listen for their own.

20 m · HF250 normal · -2 dB (2500 Hz) · drift +0.1 Hz/min. Two readable signals at different times.

Station | Role
--- | ---
KA0XTT | Park activator
WA4XAB | First hunter
KC2XDE | Waiting hunter

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A pending hunter's grid must stay with that hunter when the activator taps the next call.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ POTA US-0000

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-pota (42) · 44 B content · 56 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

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

QUILL DIRECT 18002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`2e8acf12`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Select one full hunter call
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 3. KC2XDE → KA0XTT · reply

> FN31

Public comment · none

16:00:53.032–16:01:15.788 UTC · qso-exchange (46) · 45 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 18003 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`2e8acf12`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #1 #3 | Caller selected | Leave second hunter in the waiting list
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #1 #3 | Caller selected | Listen for the called station

### 4. KA0XTT → WA4XAB · report

> -02 dB from US-0000

Public comment · none

16:01:19.788–16:01:42.304 UTC · signal-report (47) · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 18002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`2960a575`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 | Report | Acknowledge the value and send your report
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | KA0XTT/KC2XDE · #1 #3 | Caller selected | Listen for the called station

### 5. WA4XAB → KA0XTT · roger

> R -03 dB. Thanks for the park.

Public comment · none

16:01:46.304–16:02:08.820 UTC · directed text · 70 B content · 116 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 18005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #4 (`d59ab195`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #4 #5 | Copy acknowledged | Save contact and resume the pile
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | KA0XTT/KC2XDE · #1 #3 | Caller selected | Listen for the called station

### 6. KA0XTT → WA4XAB · QSL

> 73, QRZ?

Public comment · none

16:02:12.820–16:02:35.336 UTC · directed text · 52 B content · 98 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 18005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #5 (`241fcf00`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | Review log and offer 73
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | KA0XTT/KC2XDE · #1 #3 | Caller selected | Listen for the called station

### 7. KA0XTT → KC2XDE · report

> FN31 station, -04 dB

Public comment · none

16:02:39.336–16:03:01.852 UTC · signal-report (47) · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 18003 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · reply #3 (`43da2495`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #1 #3 #7 | Report | Listen for the return report
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | Review log and offer 73
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #1 #3 #7 | Report | Acknowledge the value and send your report

### 8. KC2XDE → KA0XTT · roger

> R -02 dB

Public comment · none

16:03:05.852–16:03:28.608 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 18008 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · ack #7 (`fcf6d21f`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #1 #3 #7 #8 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | Review log and offer 73
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #1 #3 #7 #8 | Copy acknowledged | Listen for confirmation or the next turn

### 9. KA0XTT → KC2XDE · QSL

> 73 from US-0000

Public comment · none

16:03:32.608–16:03:55.124 UTC · directed text · 60 B content · 106 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 18008 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · ack #8 (`754c211c`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #1 #3 #7 #8 #9 | Confirmed | Listen for 73 or another caller
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | Review log and offer 73
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #1 #3 #7 #8 #9 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#6 | 16:02:35.336 | KA0XTT, WA4XAB | activation | One hunter contact in the US-0000 activity.
#9 | 16:03:55.124 | KA0XTT, KC2XDE | activation | Add the second hunter to the same activity. Keep both UTCs.

After the trace, KA0XTT adds a private note. “Waited for the second hunter rather than calling CQ again.”

## Operating sources

- [POTA activator guide, calls, logs and spotting](https://docs.pota.app/docs/activator_reference/activator_guide-english.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
