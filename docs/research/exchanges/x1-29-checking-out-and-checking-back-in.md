# X1-29 · Checking out and checking back in

[Nets in the corpus](README.md) · [JSON fixture](x1-29-checking-out-and-checking-back-in.json) · [Two-screen study](index.html#X1-29)

The volunteer leaves the net to change location and checks back in once parked.

2 m · A1 QPSK · +19 dB (demodulated FM audio) · drift +0.1 Hz/min. Mobile path changes between sites.

Station | Role
--- | ---
KA0XTT | Exercise net control
WA4XAB | Mobile volunteer

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Two attendance periods belong to one member. Overwriting the first arrival loses the timeline.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> EXERCISE logistics net. Mobile stations please check in.

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq-net (45) · 47 B content · 59 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Parked at the model depot, no traffic

Public comment · none

16:00:09.094–16:00:14.188 UTC · net-checkin (100) · 53 B content · 65 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`c21fc245`)

Operator · Choose the check-in favorite and enter traffic or availability.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Check-in offered | Enter one active roster period
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 | Check-in offered | Wait for net control

### 3. KA0XTT → WA4XAB · roger

> On the roster

Public comment · none

16:00:18.188–16:00:23.282 UTC · directed text · 51 B content · 63 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #2 (`f7057e6f`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Confirm the exchange or continue the topic

### 4. WA4XAB → KA0XTT · chat line

> Leaving the net while I move

Public comment · none

16:00:27.282–16:00:32.376 UTC · directed text · 63 B content · 75 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #3 (`734724cf`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 | Conversation | Close current attendance
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 | Conversation | Listen for the answer

### 5. KA0XTT → WA4XAB · roger

> Logged out of service

Public comment · none

16:00:36.376–16:00:41.470 UTC · directed text · 56 B content · 68 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #4 (`71d04e56`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Confirm the exchange or continue the topic

### 6. WA4XAB → KA0XTT · reply

> Parked at the second depot, back on net

Public comment · none

16:00:45.470–16:00:50.564 UTC · net-checkin (100) · 54 B content · 66 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`c21fc245`)

Operator · Choose the check-in favorite and enter traffic or availability.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 | Check-in offered | Open a new period under this member
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 | Check-in offered | Wait for net control

### 7. KA0XTT → WA4XAB · roger

> Back on roster, second depot

Public comment · none

16:00:54.564–16:00:59.658 UTC · directed text · 63 B content · 75 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #6 (`5a2a9b18`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Confirm the exchange or continue the topic

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#3 | 16:00:23.282 | KA0XTT | roster | Open attendance at first depot.
#5 | 16:00:41.470 | KA0XTT | roster | Close first period.
#7 | 16:00:59.658 | KA0XTT | roster | Reopen the same member at second depot. Preserve the first period.

After the trace, KA0XTT adds a private note. “One volunteer made two check-ins.”

## Operating sources

- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
