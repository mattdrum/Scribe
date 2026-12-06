# X1-08 · Listening one lane up

[DX in the corpus](README.md) · [JSON fixture](x1-08-listening-one-lane-up.json) · [Two-screen study](index.html#X1-08)

The expedition advertises relative listening offset in plain language. Its own signal stays on the original lane.

17 m · HF250 normal · -4 dB (2500 Hz) · drift +0.2 Hz/min. Steady carrier offset with little fading.

Station | Role
--- | ---
KA0XTT | Expedition operator
WA4XAB | Split hunter

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A reply composer can accidentally mirror receive instead of the announced transmit lane.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ DX. I send on center, listening 300 Hz up.

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-dx (41) · 49 B content · 61 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL · 0 Hz | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL · 0 Hz | Band invitation 1 · #1 | Invitation | Keep RX on center and set reply lane +300 Hz

### 2. WA4XAB → KA0XTT · reply

> EM17, calling up 300 Hz

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 8002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`75f9454a`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT · 300 Hz | KA0XTT/WA4XAB · #1 #2 | Caller selected | Report back on center
WA4XAB | Out · WA4XAB → KA0XTT · 300 Hz | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> Back on center. -04 dB

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 53 B content · 99 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 8002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`72d01477`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB · 0 Hz | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB · 0 Hz | KA0XTT/WA4XAB · #1 #2 #3 | Report | Return R plus report on the upper lane

### 4. WA4XAB → KA0XTT · roger

> R -03 dB from the up lane

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 64 B content · 110 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 8004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`1606a247`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT · 300 Hz | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT · 300 Hz | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> RR73 on center

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 8004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`b9673b78`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB · 0 Hz | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB · 0 Hz | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 17 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | qso | Record split offset and both reports with the two distinct directions.

After the trace, WA4XAB adds a private note. “Left receive on center throughout.”

## Operating sources

- [DX Code of Conduct, listening and calling discipline](https://dx-code.com/)
- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
