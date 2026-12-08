# X1-36 · A drifting frequency reference

[Technical in the corpus](README.md) · [JSON fixture](x1-36-a-drifting-frequency-reference.json) · [Two-screen study](index.html#X1-36)

The observer records the direction of drift during warm-up, then repeats the reading after it slows.

17 m · HF250 normal · -3 dB (2500 Hz) · drift +1.2 Hz/min. Continuous drift with little amplitude change.

Station | Role
--- | ---
KA0XTT | Warm-up test station
WA4XAB | Observer with stable reference

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A frequency offset in hertz and a drift rate in hertz per minute need different labels.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> Watching my carrier while the box warms up?

Public comment · none

16:00:00.000–16:00:22.516 UTC · directed text · 59 B content · 105 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 36001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Reply to this line

### 2. WA4XAB → KA0XTT · report

> Offset plus 12 Hz now, drift about plus 1.2 Hz per minute

Public comment · none

16:00:26.516–16:00:49.032 UTC · signal-report (47) · 74 B content · 120 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 36001 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`42a5c121`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Report | Keep offset and drift in separate fields
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Report | Listen for the return report

### 3. KA0XTT → WA4XAB · chat line

> Give it another minute. I'll leave the dial alone.

Public comment · none

16:00:53.032–16:01:15.548 UTC · directed text · 70 B content · 116 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 36003 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`9726e66f`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Conversation | Measure after another minute

### 4. WA4XAB → KA0XTT · report

> Offset plus 13 Hz now, rate under half a hertz per minute

Public comment · none

16:02:19.548–16:02:42.064 UTC · signal-report (47) · 69 B content · 115 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 36003 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #3 (`b2a7ca1e`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Report | Read back both units
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Report | Listen for the return report

### 5. KA0XTT → WA4XAB · roger

> Copied both readings. I'll log the room temperature locally.

Public comment · none

16:02:46.064–16:03:08.580 UTC · directed text · 73 B content · 119 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 36005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`1322a0d0`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Copy acknowledged | Confirm the exchange or continue the topic

### 6. WA4XAB → KA0XTT · 73

> 73

Public comment · none

16:03:12.580–16:03:35.096 UTC · 73-closing (51) · 39 B content · 85 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 36005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`d65f81ea`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 17 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:03:08.580 | KA0XTT, WA4XAB | qso | Store both offset/rate pairs in order with their UTCs.

After the trace, KA0XTT adds a private note. “Room was cool at startup. Allow a longer warm-up next time.”

## Operating sources

- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [SCRIBE QUILL receiver assumptions, gain, passband, drift and reference units](../../../quill/RECEIVER.md)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
