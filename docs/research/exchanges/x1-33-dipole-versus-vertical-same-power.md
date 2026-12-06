# X1-33 · Dipole versus vertical, same power

[Technical in the corpus](README.md) · [JSON fixture](x1-33-dipole-versus-vertical-same-power.json) · [Two-screen study](index.html#X1-33)

The test alternates antennas at constant power and asks the listener to repeat the first measurement.

20 m · HF250 normal · -3 dB (2500 Hz) · drift +0.1 Hz/min. A slow fade can imitate antenna gain.

Station | Role
--- | ---
KA0XTT | Antenna switch operator
WA4XAB | Reporting station

Fresh scenario with no earlier contact in the local session.

**Operator decision.** One SNR change during a fade is weak evidence. Label each report with the antenna actually selected.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> Can you read three passes at ten watts without changing gain?

Public comment · none

16:00:00.000–16:00:22.516 UTC · directed text · 67 B content · 113 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 33001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Reply to this line

### 2. WA4XAB → KA0XTT · reply

> Ready, receiver gain fixed

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 49 B content · 95 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 33001 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`ff6f9436`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · chat line

> Pass one, dipole

Public comment · none

16:00:53.032–16:01:15.548 UTC · directed text · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 33003 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`dcee4c05`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Conversation | Report the first dipole reading

### 4. WA4XAB → KA0XTT · report

> -03 dB on dipole

Public comment · none

16:01:19.548–16:01:42.064 UTC · signal-report (47) · 53 B content · 99 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 33003 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #3 (`d39dd925`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Report | Acknowledge the value and send your report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Report | Listen for the return report

### 5. KA0XTT → WA4XAB · chat line

> Pass two, vertical

Public comment · none

16:01:46.064–16:02:08.580 UTC · directed text · 55 B content · 101 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 33005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`d8499593`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Report the vertical reading with unchanged gain

### 6. WA4XAB → KA0XTT · report

> -06 dB on vertical

Public comment · none

16:02:12.580–16:02:35.096 UTC · signal-report (47) · 53 B content · 99 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 33005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`af9693ea`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Report | Acknowledge the value and send your report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Report | Listen for the return report

### 7. KA0XTT → WA4XAB · chat line

> Pass three, back to dipole

Public comment · none

16:02:39.096–16:03:01.612 UTC · directed text · 58 B content · 104 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 33007 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #6 (`f403ae31`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Conversation | Repeat the dipole reading

### 8. WA4XAB → KA0XTT · report

> -04 dB on repeat dipole

Public comment · none

16:03:05.612–16:03:28.128 UTC · signal-report (47) · 56 B content · 102 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 33007 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #7 (`dbd69483`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Report | Compare all three readings
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Report | Listen for the return report

### 9. KA0XTT → WA4XAB · QSL

> Copied minus three, minus six, minus four. Thanks.

Public comment · none

16:03:32.128–16:03:54.644 UTC · directed text · 74 B content · 120 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 33009 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #8 (`21453ca6`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 | Confirmed | Review log and offer 73

### 10. WA4XAB → KA0XTT · 73

> 73

Public comment · none

16:03:58.644–16:04:21.160 UTC · 73-closing (51) · 39 B content · 85 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 33009 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #9 (`8f30c7fa`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#9 | 16:03:54.644 | KA0XTT, WA4XAB | qso | Save one contact with three ordered test readings and the common power.

After the trace, KA0XTT adds a private note. “Repeat tomorrow before choosing a permanent antenna.”

## Operating sources

- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [QST antenna testing discussion, fading and comparison signals](https://www.arrl.org/files/file/Courses/EC-009/QST_Sep_1997_p43-46.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
