# X1-25 · Two spotters and the master report

[Nets in the corpus](README.md) · [JSON fixture](x1-25-two-spotters-and-the-master-report.json) · [Two-screen study](index.html#X1-25)

All observations are fictional SKYWARN drill traffic. A desk operator needs both observation sites and times even though the net sends one summary.

2 m · A1 QPSK · +20 dB (demodulated FM audio) · drift +0.2 Hz/min. Exposed hilltop clear, sheltered station fades briefly.

Station | Role
--- | ---
KA0XTT | Weather net control
WA4XAB | Hail observer
KC2XDE | Wind observer
KB7XFG | Exercise desk

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Averages would lose the observation times and the distinction between measured and estimated wind.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> EXERCISE weather net. Give time, site and how observed.

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq-net (45) · 46 B content · 58 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply
KC2XDE | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply
KB7XFG | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · form

> EXERCISE. Reed Gate at 1555Z, hail measured 1.00 inch with a ruler.

Public comment · none

16:00:09.094–16:00:14.188 UTC · ext 68 · SKYWARN · 99 B content · 111 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`e631436d`)

Field | Carried value
--- | ---
`who` | EXERCISE spotter
`call` | WA4XAB
`date` | 2026-06-27
`event` | Hail
`time` | 1555Z
`where` | Reed Gate
`hail_in` | 1.00
`remarks` | EXERCISE. Measured with ruler.

Operator · Fill the listed form fields, check the exercise wording and review the recipient.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Observation | Keep ruler size, site and observation time together
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 | Observation | Wait for net control
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Observation | Listen while KA0XTT has the turn
KB7XFG | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Observation | Listen while KA0XTT has the turn

### 3. KA0XTT → WA4XAB · roger

> Logged Reed Gate, 1555Z.

Public comment · none

16:00:18.188–16:00:23.282 UTC · directed text · 65 B content · 77 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #2 (`f83b4de6e8a0038b`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Confirm the exchange or continue the topic
KC2XDE | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Listen while WA4XAB has the turn
KB7XFG | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 | Copy acknowledged | Listen while WA4XAB has the turn

### 4. KC2XDE → KA0XTT · form

> EXERCISE. Silt Mill at 1558Z, gust estimated 60 mph from tree damage.

Public comment · none

16:00:27.282–16:00:32.616 UTC · ext 68 · SKYWARN · 107 B content · 119 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 4.14 s.

SCRIBE REF · reply #1 (`e631436d`)

Field | Carried value
--- | ---
`who` | EXERCISE spotter
`call` | KC2XDE
`date` | 2026-06-27
`event` | Wind Damage
`time` | 1558Z
`where` | Silt Mill
`gust_mph` | 60
`wind_basis` | estimated
`damage` | Tree damage
`remarks` | EXERCISE. Gust estimated from damage.

Operator · Fill the listed form fields, check the exercise wording and review the recipient.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 | Observation | Keep estimate label with the wind value
WA4XAB | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 | Observation | Listen while KA0XTT has the turn
KC2XDE | Out · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 | Observation | Wait for net control
KB7XFG | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 | Observation | Listen while KA0XTT has the turn

### 5. KA0XTT → KC2XDE · roger

> Logged Silt Mill, estimated gust, 1558Z.

Public comment · none

16:00:36.616–16:00:41.710 UTC · directed text · 80 B content · 92 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #4 (`b4c9eb080cf670b2`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Listen while KC2XDE has the turn
KC2XDE | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Confirm the exchange or continue the topic
KB7XFG | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Copy acknowledged | Listen while KC2XDE has the turn

### 6. KA0XTT → KB7XFG · form

> EXERCISE master. Reed Gate 1555Z measured hail 1.00 in. Silt Mill 1558Z estimated gust 60 mph. Two observers.

Public comment · none

16:00:45.710–16:00:51.378 UTC · ext 68 · ICS 309 · 173 B content · 185 B link · A1 QPSK 1.768 s · A1 8PSK 1.385 s · ID tail 3.9 s.

SCRIBE REF · quote #2 (`f83b4de6e8a0038b`) · quote #4 (`b4c9eb080cf670b2`)

Field | Carried value
--- | ---
`incident_name` | EXERCISE Mill Wheel
`net` | Weather net
`operator_call` | KA0XTT
`log` | time 1555Z, from_call WA4XAB, to_call KA0XTT, message Reed Gate, hail 1.00 in measured with a ruler. / time 1558Z, from_call KC2XDE, to_call KA0XTT, message Silt Mill, gust estimated 60 mph from tree damage.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KB7XFG | Shared session · #1 #2 #3 #4 #5 #6 | Master report | Wait for desk receipt
WA4XAB | In · KA0XTT → KB7XFG | Shared session · #1 #2 #3 #4 #5 #6 | Master report | Listen while KB7XFG has the turn
KC2XDE | In · KA0XTT → KB7XFG | Shared session · #1 #2 #3 #4 #5 #6 | Master report | Listen while KB7XFG has the turn
KB7XFG | In · KA0XTT → KB7XFG | Shared session · #1 #2 #3 #4 #5 #6 | Master report | Inspect the two observation rows before acknowledging

### 7. KB7XFG → KA0XTT · roger

> Both entries copied by exercise desk.

Public comment · none

16:00:55.378–16:01:01.072 UTC · directed text · 77 B content · 89 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 4.5 s.

SCRIBE REF · ack #6 (`d85dee8e2907988d`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KB7XFG → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | In · KB7XFG → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Listen while KA0XTT has the turn
KC2XDE | In · KB7XFG → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Listen while KA0XTT has the turn
KB7XFG | Out · KB7XFG → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Listen for confirmation or the next turn

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#2 | 16:00:14.188 | KA0XTT | observation | Save the hail report with its source, site, method and observation time.
#4 | 16:00:32.616 | KA0XTT | observation | Save the wind report with the estimate label and separate source.
#7 | 16:01:01.072 | KA0XTT, KB7XFG | traffic | Save the master and receipt with links to both observations. Simulated desk only.

After the trace, KA0XTT adds a private note. “Desk asked that the original observations stay accessible.”

## Operating sources

- [NWS spotter reporting guidance, observation time, place and measured or estimated values](https://www.weather.gov/gsp/skywarn)
- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
