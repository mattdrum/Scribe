# X1-24 · A directed net opens the roster

[Nets in the corpus](README.md) · [JSON fixture](x1-24-a-directed-net-opens-the-roster.json) · [Two-screen study](index.html#X1-24)

The weekly Mill Wheel net asks for stations with traffic first. One member can stay for only a minute.

2 m · A1 QPSK · +21 dB (demodulated FM audio) · drift +0 Hz/min. Both remote stations are full quieting.

Station | Role
--- | ---
KA0XTT | Net control
WA4XAB | Member with traffic
KC2XDE | Short-time check-in

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A check-in enters the roster. A listed item is still waiting for assignment.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> Mill Wheel practice net. Stations with traffic first.

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq-net (45) · 42 B content · 54 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply
KC2XDE | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> One routine message for the desk

Public comment · none

16:00:09.094–16:00:14.188 UTC · net-checkin (100) · 52 B content · 64 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`5c98b473`)

Operator · Choose the check-in favorite and enter traffic or availability.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Check-in offered | Enter one pending traffic item
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 | Check-in offered | Stand by for traffic assignment
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Check-in offered | Listen while KA0XTT has the turn

### 3. KA0XTT → WA4XAB · roger

> Listed. Stand by for assignment.

Public comment · none

16:00:18.188–16:00:23.282 UTC · directed text · 64 B content · 76 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #2 (`82fe1998`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Stand by for traffic assignment
KC2XDE | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Listen while WA4XAB has the turn

### 4. KA0XTT → ALL · chat line

> Short-time check-ins now please

Public comment · none

16:00:27.282–16:00:32.376 UTC · directed text · 62 B content · 74 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`5c98b473`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 #2 #3 #4 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → ALL | Shared session · #1 #2 #3 #4 | Conversation | Reply to this line
KC2XDE | In · KA0XTT → ALL | Shared session · #1 #2 #3 #4 | Conversation | Reply to this line

### 5. KC2XDE → KA0XTT · reply

> Short time, no traffic

Public comment · none

16:00:36.376–16:00:41.710 UTC · net-checkin (100) · 48 B content · 60 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 4.14 s.

SCRIBE REF · reply #4 (`4c87b4ba`)

Operator · Choose the check-in favorite and enter traffic or availability.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Check-in offered | Mark short time and release
WA4XAB | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Check-in offered | Listen while KA0XTT has the turn
KC2XDE | Out · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Check-in offered | Wait for net control

### 6. KA0XTT → KC2XDE · roger

> Checked in. You may secure.

Public comment · none

16:00:45.710–16:00:50.804 UTC · directed text · 61 B content · 73 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #5 (`03e3e6b4`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Listen while KC2XDE has the turn
KC2XDE | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Confirm the exchange or continue the topic

### 7. KA0XTT → WA4XAB · chat line

> Desk will take your item after the roster.

Public comment · none

16:00:54.804–16:00:59.898 UTC · directed text · 68 B content · 80 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #2 (`82fe1998`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 #7 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 #7 | Conversation | Hold the listed traffic for assignment
KC2XDE | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 #7 | Conversation | Listen while WA4XAB has the turn

### 8. WA4XAB → KA0XTT · roger

> Standing by

Public comment · none

16:01:03.898–16:01:08.992 UTC · directed text · 51 B content · 63 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #7 (`aaafe9f2`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Copy acknowledged | Listen while KA0XTT has the turn

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#3 | 16:00:23.282 | KA0XTT | roster | Record WA4XAB present with one routine item pending.
#6 | 16:00:50.804 | KA0XTT | roster | Mark KC2XDE present, short time, released. Two distinct check-ins.

After the trace, KA0XTT adds a private note. “Assign the desk item after roll call.”

## Operating sources

- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
