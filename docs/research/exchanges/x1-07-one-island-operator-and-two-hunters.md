# X1-07 · One island operator and two hunters

[DX in the corpus](README.md) · [JSON fixture](x1-07-one-island-operator-and-two-hunters.json) · [Two-screen study](index.html#X1-07)

An invented rare entity draws two callers. Both hear the invitation. The expedition works one full call at a time.

20 m · HF250 normal · -3 dB (2500 Hz) · drift +0.3 Hz/min. Hunters alternate above the island noise.

Station | Role
--- | ---
KA0XTT | Fictional Ash Shoal expedition
WA4XAB | First hunter
KC2XDE | Second hunter

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Two replies share a CQ parent. Selecting the stronger one must leave the other available.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ DX Ash Shoal. Full calls please.

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-dx (41) · 44 B content · 56 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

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

QUILL DIRECT 7002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`2b8b3419`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Select EM17 or hold in waiting list
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 3. KC2XDE → KA0XTT · reply

> FN31

Public comment · none

16:00:53.032–16:01:15.788 UTC · qso-exchange (46) · 45 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 7003 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`2b8b3419`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #1 #3 | Caller selected | Keep FN31 waiting or select that caller
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #1 #3 | Caller selected | Listen for the called station

### 4. KA0XTT → WA4XAB · report

> -03 dB, EM17 station only

Public comment · none

16:01:19.788–16:01:42.304 UTC · signal-report (47) · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 7002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`cb702280`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 | Report | Acknowledge the value and send your report
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | KA0XTT/KC2XDE · #1 #3 | Caller selected | Listen for the called station

### 5. WA4XAB → KA0XTT · roger

> R -05 dB

Public comment · none

16:01:46.304–16:02:08.820 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 7005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #4 (`abceefed`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #4 #5 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | KA0XTT/KC2XDE · #1 #3 | Caller selected | Listen for the called station

### 6. KA0XTT → WA4XAB · QSL

> RR73

Public comment · none

16:02:12.820–16:02:35.336 UTC · directed text · 51 B content · 97 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 7005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #5 (`28fe8149`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | File first hunter and listen
KC2XDE | Heard KA0XTT → WA4XAB · addressed elsewhere | KA0XTT/KC2XDE · #1 #3 | Caller selected | Listen for the called station

### 7. KA0XTT → KC2XDE · report

> -02 dB, FN31 next

Public comment · none

16:02:39.336–16:03:01.852 UTC · signal-report (47) · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 7003 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · reply #3 (`8b757c86`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #1 #3 #7 | Report | Listen for the return report
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | File first hunter and listen
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #1 #3 #7 | Report | Acknowledge the value and send your report

### 8. KC2XDE → KA0XTT · roger

> R -04 dB

Public comment · none

16:03:05.852–16:03:28.608 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

QUILL DIRECT 7008 · KC2XDE → KA0XTT · zero relay hops.

SCRIBE REF · ack #7 (`847a709a`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #1 #3 #7 #8 | Copy acknowledged | Confirm the FN31 report
WA4XAB | Heard KC2XDE → KA0XTT · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | File first hunter and listen
KC2XDE | Out · KC2XDE → KA0XTT | KA0XTT/KC2XDE · #1 #3 #7 #8 | Copy acknowledged | Listen for confirmation or the next turn

### 9. KA0XTT → KC2XDE · QSL

> RR73

Public comment · none

16:03:32.608–16:03:55.124 UTC · directed text · 52 B content · 98 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 7008 · KA0XTT → KC2XDE · zero relay hops.

SCRIBE REF · ack #8 (`d3b7493f`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #1 #3 #7 #8 #9 | Confirmed | Return to band activity
WA4XAB | Heard KA0XTT → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Confirmed | File first hunter and listen
KC2XDE | In · KA0XTT → KC2XDE | KA0XTT/KC2XDE · #1 #3 #7 #8 #9 | Confirmed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#6 | 16:02:35.336 | KA0XTT, WA4XAB | qso | First hunter and expedition confirm their branch.
#9 | 16:03:55.124 | KA0XTT, KC2XDE | qso | Second hunter and expedition confirm their branch. Ash Shoal is a fictional entity with no award credit.

After the trace, KA0XTT adds a private note. “Worked the quieter second caller from the waiting list.”

## Operating sources

- [DX Code of Conduct, listening and calling discipline](https://dx-code.com/)
- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
