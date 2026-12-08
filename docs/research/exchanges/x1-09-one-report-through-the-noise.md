# X1-09 · One report through the noise

[DX in the corpus](README.md) · [JSON fixture](x1-09-one-report-through-the-noise.json) · [Two-screen study](index.html#X1-09)

The contact uses the H2 robust research candidate. The first report lands entirely in a trough.

30 m · H2 1/3 · -17 dB (2500 Hz) · drift -0.1 Hz/min. Deep ten-second troughs between readable peaks.

Station | Role
--- | ---
KA0XTT | Low-band DX station
WA4XAB | Small receiving loop

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A visible carrier without a valid object cannot supply a guessed report or a reply target.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ DX

Public comment · none

16:00:00.000–16:00:44.691 UTC · cq-dx (41) · 26 B content · 38 B link · H2 1/3 40.791 s · H2 1/2 27.527 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> EM17

Public comment · none

16:00:48.691–16:02:28.879 UTC · qso-exchange (46) · 45 B content · 91 B link · H2 1/3 96.288 s · H2 1/2 64.525 s · ID tail 3.9 s.

QUILL DIRECT 9002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`f7799d42`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> -17 dB

Public comment · none

16:02:32.879–16:04:14.114 UTC · signal-report (47) · 46 B content · 92 B link · H2 1/3 97.335 s · H2 1/2 65.223 s · ID tail 3.9 s.

QUILL REPLY 9002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`b0c6e6eb`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | Energy detected · no valid decode | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 4. WA4XAB → KA0XTT · chat line

> Only a trace that time. Report again?

Public comment · none

16:04:18.114–16:06:21.339 UTC · directed text · 67 B content · 113 B link · H2 1/3 119.325 s · H2 1/2 79.883 s · ID tail 3.9 s.

QUILL DIRECT 9004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`f7799d42`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Repeat the report in the same contact
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #4 | Conversation | Listen for the answer

### 5. KA0XTT → WA4XAB · report

> -17 dB, repeat

Public comment · none

16:06:25.339–16:08:11.810 UTC · signal-report (47) · 51 B content · 97 B link · H2 1/3 102.571 s · H2 1/2 68.714 s · ID tail 3.9 s.

QUILL REPLY 9004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`172e205b`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 #5 | Report | Return R plus the copied value

### 6. WA4XAB → KA0XTT · roger

> R -16 dB

Public comment · none

16:08:15.810–16:10:07.516 UTC · directed text · 56 B content · 102 B link · H2 1/3 107.806 s · H2 1/2 72.204 s · ID tail 3.9 s.

QUILL DIRECT 9006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #5 (`3b1be020`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 | Copy acknowledged | Listen for confirmation or the next turn

### 7. KA0XTT → WA4XAB · QSL

> RR73

Public comment · none

16:10:11.516–16:11:57.987 UTC · directed text · 51 B content · 97 B link · H2 1/3 102.571 s · H2 1/2 68.714 s · ID tail 3.9 s.

QUILL REPLY 9006 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #6 (`6a10ea6b`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #4 #5 #6 #7 | Confirmed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 30 m and QUILL (H2 1/3).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:11:57.987 | KA0XTT, WA4XAB | qso | Enter only the reports actually copied after the repeat.

After the trace, WA4XAB adds a private note. “Waited for the peak before answering.”

## Operating sources

- [DX Code of Conduct, listening and calling discipline](https://dx-code.com/)
- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
