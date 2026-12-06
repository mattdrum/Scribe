# X1-23 · A visitor asks for the park again

[Activations in the corpus](README.md) · [JSON fixture](x1-23-a-visitor-asks-for-the-park-again.json) · [Two-screen study](index.html#X1-23)

The hunter tuned in too late for the initial announcement. Only the next invitation and its answers appear here.

17 m · HF250 normal · -4 dB (2500 Hz) · drift +0.2 Hz/min. Shallow fades at the ends of turns.

Station | Role
--- | ---
KA0XTT | Picnic-shelter activator
WA4XAB | Late hunter

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A park reference inferred from an old spot needs confirmation from the activator.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> QRZ? Any more hunters?

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-pota (42) · 32 B content · 44 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> What park today? The spot I saw was yesterday.

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 58 B content · 104 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 23002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`5178df7e`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Give current park and report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -04 dB. Today is US-0000, Pine Ledger Reserve.

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 70 B content · 116 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 23002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`1f7652ec`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Acknowledge the value and send your report

### 4. WA4XAB → KA0XTT · roger

> R -03 dB. Today's reference copied.

Public comment · none

16:01:19.548–16:01:42.064 UTC · directed text · 74 B content · 120 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 23004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`49a53f0e`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | File directly confirmed reference
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> 73 from the reserve

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 54 B content · 100 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 23004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`ed194dd6`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Review log and offer 73

## Log and private notes

All entries below use 2026-06-27 UTC, 17 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.580 | KA0XTT, WA4XAB | activation | Record today's reference as copied directly. The old spot supplies no log field.

After the trace, WA4XAB adds a private note. “Filter the spots by age next time.”

## Operating sources

- [POTA activator guide, calls, logs and spotting](https://docs.pota.app/docs/activator_reference/activator_guide-english.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
