# X1-26 · General message across a ridge

[Nets in the corpus](README.md) · [JSON fixture](x1-26-general-message-across-a-ridge.json) · [Two-screen study](index.html#X1-26)

The supply and logistics desks cannot hear one another. The relay copies an ICS 213 request and carries the reply in the other direction.

2 m · A1 QPSK · +16 dB (demodulated FM audio) · drift -0.2 Hz/min. Two clear hops, ridge blocks the endpoints.

Station | Role
--- | ---
KA0XTT | Exercise supply desk
WA4XAB | Ridge relay
KC2XDE | Exercise logistics desk

Two independent exercise relay hops. The endpoints have no direct path.

**Operator decision.** A relay's copy receipt, an agency reply and the originator's final receipt are three different events.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> EXERCISE. Can you relay one General Message to Logistics?

Public comment · none

16:00:00.000–16:00:05.094 UTC · directed text · 69 B content · 81 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Reply to this line
KC2XDE | No reception | Band activity · — | Listening | Listen for an invitation

### 2. WA4XAB → KA0XTT · reply

> Ready to copy and relay

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 48 B content · 60 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`c3afb022`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Prepare ICS 213 blocks 1–8
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band activity · — | Listening | Listen for an invitation

### 3. KA0XTT → WA4XAB · form

> EXERCISE Cedar Table. Please send six blank log pads to West Desk by 1800Z.

Public comment · none

16:00:18.188–16:00:23.856 UTC · ext 68 · ICS 213 · 153 B content · 165 B link · A1 QPSK 1.768 s · A1 8PSK 1.385 s · ID tail 3.9 s.

SCRIBE REF · reply #2 (`4e56e909`)

Field | Carried value
--- | ---
`incident_name` | EXERCISE Cedar Table
`to` | Rowan Pike, Logistics
`from` | Mica Vale, Supply
`subject` | Blank log pads
`date` | 2026-06-27
`time` | 1600Z
`message` | Please send six blank log pads to West Desk by 1800Z.
`approved_name` | Mica Vale
`approved_signature` | Mica Vale
`approved_position` | Supply

Operator · Fill the listed form fields, check the exercise wording and review the recipient.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Message offered | Wait for relay copy
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Message offered | Check six pads and deadline, then receipt
KC2XDE | No reception | Band activity · — | Listening | Listen for an invitation

### 4. WA4XAB → KA0XTT · roger

> Copied six blank log pads. Taking it over the ridge.

Public comment · none

16:00:27.856–16:00:32.950 UTC · directed text · 78 B content · 90 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #3 (`2c26e9c0be9b71b2`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | Band activity · — | Listening | Listen for an invitation

### 5. WA4XAB → KC2XDE · form

> EXERCISE Cedar Table. Please send six blank log pads to West Desk by 1800Z.

Public comment · none

16:00:36.950–16:00:42.618 UTC · ext 68 · ICS 213 · 157 B content · 169 B link · A1 QPSK 1.768 s · A1 8PSK 1.385 s · ID tail 3.9 s.

SCRIBE REF · forward #3 (`2c26e9c0be9b71b2`)

Field | Carried value
--- | ---
`incident_name` | EXERCISE Cedar Table
`to` | Rowan Pike, Logistics
`from` | Mica Vale, Supply
`subject` | Blank log pads
`date` | 2026-06-27
`time` | 1600Z
`message` | Please send six blank log pads to West Desk by 1800Z.
`approved_name` | Mica Vale
`approved_signature` | Mica Vale
`approved_position` | Supply

Operator · Select the received form, preserve its fields and choose the next hop.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Heard WA4XAB → KC2XDE · addressed elsewhere | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KC2XDE | KC2XDE/WA4XAB · #3 #5 | Forwarded form | Wait for logistics reply
KC2XDE | In · WA4XAB → KC2XDE | KC2XDE/WA4XAB · #5 | Forwarded form · original unavailable | Review carried form and prepare agency reply

### 6. KC2XDE → WA4XAB · form

> EXERCISE reply. Six pads set aside. Runner at 1740Z.

Public comment · none

16:01:00.000–16:01:05.908 UTC · ext 68 · ICS 213 · 211 B content · 223 B link · A1 QPSK 1.768 s · A1 8PSK 1.385 s · ID tail 4.14 s.

SCRIBE REF · reply #5 (`9631a4c54d9c8bbe`)

Field | Carried value
--- | ---
`incident_name` | EXERCISE Cedar Table
`to` | Rowan Pike, Logistics
`from` | Mica Vale, Supply
`subject` | Blank log pads
`date` | 2026-06-27
`time` | 1600Z
`message` | Please send six blank log pads to West Desk by 1800Z.
`approved_name` | Mica Vale
`approved_signature` | Mica Vale
`approved_position` | Supply
`reply` | Six pads set aside. Runner at 1740Z.
`replied_name` | Rowan Pike
`replied_position` | Logistics
`replied_signature` | Rowan Pike
`replied_datetime` | 2026-06-27 1601Z

Operator · Fill the listed form fields, check the exercise wording and review the recipient.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | No reception | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | In · KC2XDE → WA4XAB | KC2XDE/WA4XAB · #3 #5 #6 | Agency reply | Forward carried reply to origin
KC2XDE | Out · KC2XDE → WA4XAB | KC2XDE/WA4XAB · #5 #6 | Agency reply | Wait for relay receipt

### 7. WA4XAB → KA0XTT · form

> EXERCISE reply. Six pads set aside. Runner at 1740Z.

Public comment · none

16:01:09.908–16:01:15.576 UTC · ext 68 · ICS 213 · 211 B content · 223 B link · A1 QPSK 1.768 s · A1 8PSK 1.385 s · ID tail 3.9 s.

SCRIBE REF · forward #6 (`20f53fdd6feac619`)

Field | Carried value
--- | ---
`incident_name` | EXERCISE Cedar Table
`to` | Rowan Pike, Logistics
`from` | Mica Vale, Supply
`subject` | Blank log pads
`date` | 2026-06-27
`time` | 1600Z
`message` | Please send six blank log pads to West Desk by 1800Z.
`approved_name` | Mica Vale
`approved_signature` | Mica Vale
`approved_position` | Supply
`reply` | Six pads set aside. Runner at 1740Z.
`replied_name` | Rowan Pike
`replied_position` | Logistics
`replied_signature` | Rowan Pike
`replied_datetime` | 2026-06-27 1601Z

Operator · Select the received form, preserve its fields and choose the next hop.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #7 | Reply relayed · original unavailable | Read back the runner time
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #6 #7 | Reply relayed | Wait for origin read-back
KC2XDE | Heard WA4XAB → KA0XTT · addressed elsewhere | KC2XDE/WA4XAB · #5 #6 | Agency reply | Wait for relay receipt

### 8. KA0XTT → WA4XAB · roger

> Copied Logistics reply, runner at 1740Z.

Public comment · none

16:01:19.576–16:01:24.670 UTC · directed text · 75 B content · 87 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · ack #7 (`bcf9fc13d15cdce2`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #7 #8 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #6 #7 #8 | Copy acknowledged | Confirm the exchange or continue the topic
KC2XDE | No reception | KC2XDE/WA4XAB · #5 #6 | Agency reply | Wait for relay receipt

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#4 | 16:00:32.950 | WA4XAB | custody | Received the original for relay. Preserve the originating role and form approval block.
#6 | 16:01:05.908 | KC2XDE | traffic | Record the logistics reply under the received form.
#8 | 16:01:24.670 | KA0XTT, WA4XAB | traffic | Close the relay record once origin has copied the returned reply. This records a promised runner.

After the trace, WA4XAB adds a private note. “Check pad arrival in the exercise debrief.”

## Operating sources

- [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf)
- [FEMA ICS 213 General Message, including reply and attribution blocks](https://training.fema.gov/emiweb/is/icsresource/assets/ics%20forms/ics%20form%20213%2C%20general%20message%20%28v3%29.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
