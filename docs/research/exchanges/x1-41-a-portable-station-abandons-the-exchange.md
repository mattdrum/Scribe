# X1-41 · A portable station abandons the exchange

[Failures in the corpus](README.md) · [JSON fixture](x1-41-a-portable-station-abandons-the-exchange.json) · [Two-screen study](index.html#X1-41)

The portable's battery warning arrives before it can copy a report. The caller waits then files an unfinished attempt.

40 m · HF250 normal · -4 dB (2500 Hz) · drift +0.2 Hz/min. The portable fades out after its first reply.

Station | Role
--- | ---
KA0XTT | Calling station
WA4XAB | Portable leaving the site

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Only the portable knows why it stopped. The caller sees a timeout.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ anyone portable?

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 33 B content · 45 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Five watts from the towpath

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 50 B content · 96 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 41002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`3921e0f3`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Offer report and wait for a return
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -04 dB. What are you copying?

Public comment · none

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 41002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`9e98912a`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | No reception | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 4. WA4XAB → LOCAL · abandon

> End the local attempt as the battery switches off.

Public comment · none

16:01:19.548–16:01:19.548 UTC · Local observation · 0 B content · 0 B link · HF250 normal 0 s · ID tail 0 s.

Operator · End the local attempt as the battery switches off.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | Local action · no burst | KA0XTT/WA4XAB · #1 #2 | Abandoned | Leave radio off and keep the attempt

### 5. KA0XTT → LOCAL · timeout

> Two listening windows elapsed. Stop waiting for the report.

Public comment · none

16:01:53.548–16:01:53.548 UTC · Local observation · 0 B content · 0 B link · HF250 normal 0 s · ID tail 0 s.

Operator · Two listening windows elapsed. Stop waiting for the report.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Local action · no burst | KA0XTT/WA4XAB · #1 #2 #3 | Timed out | Archive the incomplete attempt
WA4XAB | Local action · no burst | KA0XTT/WA4XAB · #1 #2 | Abandoned | Leave radio off and keep the attempt

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#4 | 16:01:19.548 | WA4XAB | attempt | Local departure before reports were exchanged.
#5 | 16:01:53.548 | KA0XTT | attempt | Unanswered report. No confirmed contact.

After the trace, KA0XTT adds a private note. “Towpath caller disappeared before the return report.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
