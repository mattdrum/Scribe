# X1-27 · A radiogram goes to the delivery station

[Nets in the corpus](README.md) · [JSON fixture](x1-27-a-radiogram-goes-to-the-delivery-station.json) · [Two-screen study](index.html#X1-27)

A practice radiogram is going to a fictional club desk. The receiving operator reads the check before accepting custody.

80 m · HF250 normal · -2 dB (2500 Hz) · drift +0.1 Hz/min. Stable regional night path.

Station | Role
--- | ---
KA0XTT | Originating operator
WA4XAB | Local delivery operator

Fresh scenario with no earlier contact in the local session.

**Operator decision.** The radiogram number is scoped to its originating station. The check counts text groups and excludes the signature.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> One TEST ROUTINE for the Willow Desk, ready to copy?

Public comment · none

16:00:00.000–16:00:22.516 UTC · directed text · 66 B content · 78 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 | Conversation | Reply to this line

### 2. WA4XAB → KA0XTT · reply

> Ready, go with traffic

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 48 B content · 60 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`3ab9612d`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Caller selected | Prepare preamble, check, address, text and signature
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · form

> NR 14 TEST ROUTINE. Check 8. MEET AT WILLOW DESK AT NINE LOCAL SATURDAY

Public comment · none

16:00:53.032–16:01:34.164 UTC · ext 68 · RADIOGRAM · 155 B content · 179 B link · HF250 normal 37.232 s · HF250 flutter 101.248 s · ID tail 3.9 s.

SCRIBE REF · reply #2 (`1cf5a888`)

Field | Carried value
--- | ---
`number` | 14
`precedence` | TEST ROUTINE
`station` | KA0XTT
`check` | 8
`place` | Willow Hollow TN
`time_filed` | 1545Z
`date` | JUN 27
`to` | EXERCISE Willow Desk
`address` | West table, model club hall
`city` | Willow Hollow TN
`text` | MEET AT WILLOW DESK AT NINE LOCAL SATURDAY
`signature` | Kit Reed

Operator · Fill the listed form fields, check the exercise wording and review the recipient.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Radiogram offered | Listen for fills or acceptance
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Radiogram offered | Check eight groups or request a fill

### 4. WA4XAB → KA0XTT · chat line

> Confirm word after NINE

Public comment · none

16:01:38.164–16:02:00.680 UTC · directed text · 61 B content · 73 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #3 (`33da2d015ce31267`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 | Conversation | Send only the requested group
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 | Conversation | Listen for the answer

### 5. KA0XTT → WA4XAB · chat line

> LOCAL

Public comment · none

16:02:04.680–16:02:27.196 UTC · directed text · 50 B content · 62 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #4 (`44277ec2`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 #5 | Conversation | Reply to this line

### 6. WA4XAB → KA0XTT · roger

> Number 14, check eight, copied for delivery

Public comment · none

16:02:31.196–16:02:53.712 UTC · directed text · 71 B content · 83 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · ack #5 (`938c93f9`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Record custody
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Listen for confirmation or the next turn

### 7. WA4XAB → LOCAL · deliver

> Exercise hand delivery to the named desk completed. Record time and method locally.

Public comment · none

16:02:57.712–16:02:57.712 UTC · Local observation · 0 B content · 0 B link · HF250 normal 0 s · ID tail 0 s.

Operator · Exercise hand delivery to the named desk completed. Record time and method locally.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Record custody
WA4XAB | Local action · no burst | Shared session · #1 #2 #3 #4 #5 #6 | Delivered in exercise | Record the local delivery time

## Log and private notes

All entries below use 2026-06-27 UTC, 80 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#6 | 16:02:53.712 | KA0XTT, WA4XAB | custody | Keep preamble, address, text and signature intact. Delivery station accepts number 14.
#7 | 16:02:57.712 | WA4XAB | delivery | Record simulated hand delivery and time separately from the radio receipt.

After the trace, KA0XTT adds a private note. “Retain the filed copy with the originating station number.”

## Operating sources

- [ARRL Traffic Handling 101, preamble, check, text, signature and handling record](https://nts2.arrl.org/wp-content/uploads/2024/03/ARRL-TrafficHandling101-Radiograms.pdf)
- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
