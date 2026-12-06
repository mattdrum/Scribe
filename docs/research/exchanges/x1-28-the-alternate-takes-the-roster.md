# X1-28 · The alternate takes the roster

[Nets in the corpus](README.md) · [JSON fixture](x1-28-the-alternate-takes-the-roster.json) · [Two-screen study](index.html#X1-28)

The first controller can still send a final over. It hands the existing roster to a named alternate.

40 m · HF250 normal · -2 dB (2500 Hz) · drift -0.1 Hz/min. Net control's local noise increases.

Station | Role
--- | ---
KA0XTT | First net control
WA4XAB | Alternate net control
KC2XDE | Waiting member

Fresh scenario with no earlier contact in the local session.

**Operator decision.** The new controller needs an explicit handoff and a copy of the waiting entry. A new CQ would split the roster.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> Mill Wheel net, alternate please check in

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq-net (45) · 40 B content · 52 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply
KC2XDE | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Available as alternate at Slate Gate

Public comment · none

16:00:26.516–16:00:49.032 UTC · net-checkin (100) · 55 B content · 67 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`821e9b53`)

Operator · Choose the check-in favorite and enter traffic or availability.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Check-in offered | Enter the check-in and read it back
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 | Check-in offered | Wait for net control
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Check-in offered | Listen while KA0XTT has the turn

### 3. KC2XDE → KA0XTT · reply

> One item for the bulletin

Public comment · none

16:00:53.032–16:01:15.788 UTC · net-checkin (100) · 49 B content · 61 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

SCRIBE REF · reply #1 (`821e9b53`)

Operator · Choose the check-in favorite and enter traffic or availability.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 | Check-in offered | Queue bulletin under the existing session
WA4XAB | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 | Check-in offered | Listen while KA0XTT has the turn
KC2XDE | Out · KC2XDE → KA0XTT | Shared session · #1 #2 #3 | Check-in offered | Wait for net control

### 4. KA0XTT → WA4XAB · chat line

> Take control. You and the bulletin station are checked in. One bulletin pending.

Public comment · none

16:01:19.788–16:01:42.304 UTC · directed text · 86 B content · 98 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #2 (`7ba8bb8d`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 | Conversation | Read back the roster and assume control
KC2XDE | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 | Conversation | Listen while WA4XAB has the turn

### 5. WA4XAB → KA0XTT · roger

> I have control and the two entries.

Public comment · none

16:01:46.304–16:02:08.820 UTC · directed text · 65 B content · 77 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · ack #4 (`66a18f4f`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Listen for the alternate to take the next turn
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Listen while KA0XTT has the turn

### 6. WA4XAB → KC2XDE · chat line

> Go with your bulletin

Public comment · none

16:02:12.820–16:02:35.336 UTC · directed text · 59 B content · 71 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #3 (`ff8ecd1b`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 | Conversation | Listen while KC2XDE has the turn
WA4XAB | Out · WA4XAB → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 | Conversation | Listen for the answer
KC2XDE | In · WA4XAB → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 | Conversation | Reply to this line

### 7. KC2XDE → WA4XAB · chat line

> EXERCISE. Next practice roll call Saturday at 1600Z.

Public comment · none

16:02:39.336–16:03:02.092 UTC · directed text · 78 B content · 90 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

SCRIBE REF · reply #6 (`054b42a5`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 #7 | Conversation | Listen while WA4XAB has the turn
WA4XAB | In · KC2XDE → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 #7 | Conversation | Acknowledge bulletin and update pending list
KC2XDE | Out · KC2XDE → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 #7 | Conversation | Listen for the answer

### 8. WA4XAB → KC2XDE · roger

> Bulletin copied

Public comment · none

16:03:06.092–16:03:28.608 UTC · directed text · 57 B content · 69 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · ack #7 (`7e2fac33`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Copy acknowledged | Listen while KC2XDE has the turn
WA4XAB | Out · WA4XAB → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | In · WA4XAB → KC2XDE | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Copy acknowledged | Confirm the exchange or continue the topic

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:02:08.820 | KA0XTT, WA4XAB | roster | Save time of explicit handoff. Preserve the two original arrivals.
#8 | 16:03:28.608 | WA4XAB | traffic | Mark the bulletin passed under the same net session.

After the trace, WA4XAB adds a private note. “Read back the pending item before calling the member.”

## Operating sources

- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
