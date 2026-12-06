# X1-06 · A card requested after sign-off

[Normal QSOs in the corpus](README.md) · [JSON fixture](x1-06-a-card-requested-after-sign-off.json) · [Two-screen study](index.html#X1-06)

A visitor asks for a souvenir only after the contact has been logged.

2 m · A1 QPSK · +22 dB (demodulated FM audio) · drift +0 Hz/min. Strong indoor-to-outdoor path.

Station | Role
--- | ---
KA0XTT | Club demo table
WA4XAB | Visitor with a handheld

Visitor and table have no log row for this contact at the start.

**Operator decision.** Opening an old contact to send a card could create a second log row.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ demonstration table

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq (40) · 33 B content · 45 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Listening outside the hall

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 49 B content · 95 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 6002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`81bd37cf`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> Clear at the table

Public comment · none

16:00:18.188–16:00:23.282 UTC · signal-report (47) · 46 B content · 92 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 6002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`159e681d`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Acknowledge the value and send your report

### 4. WA4XAB → KA0XTT · roger

> R, full copy outside

Public comment · none

16:00:27.282–16:00:32.376 UTC · directed text · 58 B content · 104 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 6004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`ced91f39`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> QSL and 73

Public comment · none

16:00:36.376–16:00:41.470 UTC · directed text · 50 B content · 96 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 6004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`e8fc3ecc`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Review log and offer 73

### 6. WA4XAB → KA0XTT · 73

> 73

Public comment · none

16:00:45.470–16:00:50.564 UTC · 73-closing (51) · 39 B content · 85 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 6006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`39c3ac62`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Closed | Return to band activity

### 7. WA4XAB → KA0XTT · chat line

> May I have the demo card for my album?

Public comment · none

16:00:54.564–16:00:59.658 UTC · directed text · 70 B content · 116 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 6007 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`39c3ac62`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Conversation | Reopen the saved demo contact and choose the card
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Conversation | Listen for the answer

### 8. KA0XTT → WA4XAB · card

> First contact at the demo table

**Public comment** · Good to meet you outside the hall.

16:01:03.658–16:01:09.326 UTC · classic-l (1) · 76 B content · 122 B link · A1 QPSK 1.768 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 6007 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #7 (`726b9f99`)

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Card exchanged | Wait for the card receipt
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Card exchanged | Inspect and acknowledge the souvenir

### 9. WA4XAB → KA0XTT · roger

> Card received, thank you

Public comment · none

16:01:13.326–16:01:18.420 UTC · directed text · 57 B content · 103 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 6009 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #8 (`d306bd02`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 | Copy acknowledged | Listen for confirmation or the next turn

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:00:41.470 | KA0XTT, WA4XAB | qso | Local demonstration contact confirmed.
#9 | 16:01:18.420 | KA0XTT, WA4XAB | attachment | Attach the card receipt to the existing demo contact.

After the trace, WA4XAB adds a private note. “Printed the landscape card for my notebook.”

## Operating sources

- [WSJT-X User Guide, standard messages and DXpedition operation](https://wsjt.sourceforge.io/wsjtx-doc/wsjtx-main-2.7.0.html)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
