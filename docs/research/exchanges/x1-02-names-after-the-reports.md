# X1-02 · Names after the reports

[Normal QSOs in the corpus](README.md) · [JSON fixture](x1-02-names-after-the-reports.json) · [Two-screen study](index.html#X1-02)

One operator wants a quick contact. The other has time to ask about the portable station.

40 m · HF250 normal · -2 dB (2500 Hz) · drift -0.2 Hz/min. A slow dip on the return path.

Station | Role
--- | ---
KA0XTT | Evening caller
WA4XAB | Kitchen-table portable

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A name belongs to the station that gave it. Leave the peer name empty until then.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ anyone for a short chat?

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 35 B content · 47 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> This is Rue in Tin Hollow.

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 52 B content · 98 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 2002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`bba7f955`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -02 dB

**Public comment** · Name here is Kit.

16:00:53.032–16:01:15.548 UTC · signal-report (47) · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 2002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`f692ae8a`)

Operator · Check the local reading and enter the displayed report with its units. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Copy Kit and reply with the portable report

### 4. WA4XAB → KA0XTT · roger

> R -05 dB

**Public comment** · Running five watts from the kitchen table.

16:01:19.548–16:01:42.064 UTC · directed text · 78 B content · 124 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 2004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`25a930be`)

Operator · Select the roger favorite and check the displayed wording and addressee. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · chat line

> Are you on the little end-fed again?

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 67 B content · 113 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 2004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`e838bacf`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Reply to this line

### 6. WA4XAB → KA0XTT · chat line

> Dipole today. Took it down a foot to clear a branch.

Public comment · none

16:02:12.580–16:02:35.096 UTC · directed text · 75 B content · 121 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 2006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`e1dea9b2`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Conversation | Confirm dipole and close when ready
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Conversation | Listen for the answer

### 7. KA0XTT → WA4XAB · QSL

> Copied the dipole and report. TNX Rue.

Public comment · none

16:02:39.096–16:03:01.612 UTC · directed text · 69 B content · 115 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 2006 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #6 (`1da0f6cb`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Review log and offer 73

### 8. WA4XAB → KA0XTT · 73

> 73 Kit

Public comment · none

16:03:05.612–16:03:28.128 UTC · 73-closing (51) · 43 B content · 89 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 2008 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #7 (`b5e8a9dc`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:03:01.612 | KA0XTT, WA4XAB | qso | Both reports and operator names copied. Accept contact before closing.

After the trace, KA0XTT adds a private note. “Try five watts with Rue next evening.”

## Operating sources

- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
