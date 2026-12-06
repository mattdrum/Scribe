# X1b-03 · Two weather reports through the relay desk

EXERCISE Mill Wheel handles supply traffic and weather reports on a single shared lane. The alternate takes the desk at a planned change of shift.

80 m · HF250 normal · -4 dB (2500 Hz reference) · drift 0.38 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Net control) · WA4XAB (Supply origin) · KC2XDE (Ridge relay) · KB7XFG (Logistics desk) · KD5XHJ (Reed Gate spotter) · KE3XKL (Silt Mill spotter) · KF6XMN (Alternate control)

[Channel skim](index.html#x1b-03) · [Machine-readable trace](x1b-03-two-weather-reports-through-the-relay-desk.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KF6XMN starts monitoring on step 6.

An admitted member may send DATA only in a current generation’s named row. The controller polls, defers routine traffic, recalls it for a fresh grant, and closes intake. Broad-window hand-raises request admission. A decoded beacon makes the next assigned row count down locally.

Time-sensitive turn **#14** from KE3XKL overtakes the routine draft for **#16**. The held author keeps its text and reference while waiting. The new listener KF6XMN begins at #6. Two weather observations underlie the master. The later approach update, runner promise and radiogram custody each need their own record.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 4,114.636 s | 1,648.19 s | 40.1% | 67.234 / 381.75 s | 1 / 2 | 2 / 0 |

The largest photo, #23, is 1,044 SCRIBE B. It occupies 226.36 lane-seconds including IDs on the successful pass. The longest continuous block is 22.636 s. First DATA to final ID spans 832.636 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 852 | KF6XMN | join | Start receiving with an empty local history. |
| 1,845.006 | WA4XAB | hold | Supply copies 1740Z as promised, pads not yet delivered. (working copy) |
| 1,954.516 | KA0XTT | defer routine | Open the advertised request window; keep routine turns pending. |
| 1,954.616 | KC2XDE | queue secondary draft | Second copy of Reed Gate hail, one inch by ruler at 1555Z. |
| 1,955.716 | KC2XDE | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 2,158.503 | WA4XAB | edit queued draft | Supply copies 1740Z as promised, pads not yet delivered. |
| 2,183.95 | KA0XTT | decode traffic request | KE3XKL requested chat service. Urgency unknown. |
| 2,191.95 | KA0XTT | decode traffic request | WA4XAB requested chat service. Urgency unknown. |
| 2,250 | KA0XTT | assign open row | KE3XKL selected: chat then FIFO at open floor. |
| 2,294.636 | KA0XTT | recall deferred draft | Keep the decoded request pending for the first open row after the response polls. |
| 2,430 | KA0XTT | assign open row | WA4XAB selected: aged pending request at return to floor. |
| 3,104.636 | KF6XMN | accept chair | Transfer the operator traffic list by the stated handoff. RF controller remains the same. |
| 4,114.636 | KA0XTT | close intake | End local traffic handling after the public close. |

### What the chair heard

Two bound stations use the advertised broad window. Each request carries 8 bytes plus 4 assumed framing bytes. The chair learns urgency only after it receives the selected public text.

| Request decoded (+s) | Bound station | Sequence | Heard intent / demand (16 B units) |
|---:|---|---:|---|
| 2,183.95 | KE3XKL | 14 | chat / 6 |
| 2,191.95 | WA4XAB | 16 | chat / 5 |

Cycle 25 (+2,250 s) grants KE3XKL request 14. Eligible requests in service order: [14, 16]. Rule: chat then FIFO at open floor.

Cycle 27 (+2,430 s) grants WA4XAB request 16. Eligible requests in service order: [16]. Rule: aged pending request at return to floor.

## Traffic in order

### 1. KA0XTT → ALL · CQ

EXERCISE Mill Wheel directed net. Check in with traffic count.

**cq-net (45)** · 47 SCRIBE B · 59 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · —. Compose the stated turn and verify its addressee and cited evidence.

Queued +0.25 s. First attempt after **381.75 s**; successful start after 381.75 s. 2026-06-27T16:06:22.000Z to 2026-06-27T16:06:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +372.216 s: Current decoded grant; next grants unknown. ETA 9.784 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 2. WA4XAB → ALL · reply

Supply has one General Message for Logistics.

**net-checkin (100)** · 50 SCRIBE B · 62 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #1 (5e3c2971). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +404.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:07:52.000Z to 2026-06-27T16:08:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +462.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 3. KC2XDE → ALL · reply

Ridge relay available for both desks.

**net-checkin (100)** · 47 SCRIBE B · 59 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · reply #1 (5e3c2971). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +494.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:09:42.000Z to 2026-06-27T16:10:04.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +552.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 4. KD5XHJ → ALL · form

Reed Gate hail, one inch by ruler at 1555Z.

**ext 68 · SKYWARN** · 103 SCRIBE B · 115 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · reply #1 (5e3c2971195c98bd). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +605.006 s. First attempt after **46.994 s**; successful start after 46.994 s. 2026-06-27T16:10:52.000Z to 2026-06-27T16:11:14.876Z. Retries 0.

Form as carried: {"who": "EXERCISE spotter", "call": "KD5XHJ", "date": "2026-06-27", "event": "Hail", "time": "1555Z", "where": "Reed Gate", "hail_in": "1.00", "remarks": "EXERCISE. Measured with ruler."}

At submit: own position 1, shared position and ETA unknown. At +642.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–4 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–4 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–4 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–4 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–4 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–4 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KE3XKL → ALL · form

Silt Mill gust estimated 60 mph from tree damage at 1558Z.

**ext 68 · SKYWARN** · 111 SCRIBE B · 123 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #1 (5e3c2971195c98bd). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +675.126 s. First attempt after **66.874 s**; successful start after 66.874 s. 2026-06-27T16:12:22.000Z to 2026-06-27T16:12:44.636Z. Retries 0.

Form as carried: {"who": "EXERCISE spotter", "call": "KE3XKL", "date": "2026-06-27", "event": "Wind Damage", "time": "1558Z", "where": "Silt Mill", "gust_mph": "60", "wind_basis": "estimated", "damage": "Tree damage", "remarks": "EXERCISE. Gust estimated from damage."}

At submit: own position 1, shared position and ETA unknown. At +732.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 6. KA0XTT → ALL · form

Two observations in the weather log. Distinguish measured hail from estimated wind.

**ext 68 · ICS 309** · 173 SCRIBE B · 197 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 7.8 s.

Public comment · none. References · quote #4 (126efcfc92a35b2a), quote #5 (8e99d130a214d4f1). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KD5XHJ.

Queued +764.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T16:14:12.000Z to 2026-06-27T16:15:44.516Z. Retries 0.

Form as carried: {"incident_name": "EXERCISE Mill Wheel", "net": "Weather net", "operator_call": "KA0XTT", "log": [{"time": "1555Z", "from_call": "KD5XHJ", "to_call": "KA0XTT", "message": "Reed Gate, hail 1.00 in measured with a ruler."}, {"time": "1558Z", "from_call": "KE3XKL", "to_call": "KA0XTT", "message": "Silt Mill, gust estimated 60 mph from tree damage."}]}

At submit: own position 1, shared position and ETA unknown. At +822.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–6 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 6 | Original unavailable → Read standalone or ask for context | No queued turn |

### 7. KF6XMN → ALL · chat line

Alternate here, missed the first check-ins. I have the weather master.

**directed text** · 74 SCRIBE B · 86 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #6 (d8e0c84b). Compose the stated turn and verify its addressee and cited evidence. Select #6 (reply), by KA0XTT.

Queued +944.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:16:52.000Z to 2026-06-27T16:17:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,002.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 6–7 | Conversation → Listen for the next turn | No queued turn |

### 8. WA4XAB → ALL · form

Supply requests six blank log pads for West Desk by 1800Z.

**ext 68 · ICS 213** · 157 SCRIBE B · 181 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 7.8 s.

Public comment · none. References · reply #2 (185ca419ed87b32f). Compose the stated turn and verify its addressee and cited evidence. Select #2 (reply), by WA4XAB.

Queued +1,034.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T16:18:42.000Z to 2026-06-27T16:20:14.516Z. Retries 0.

Form as carried: {"incident_name": "EXERCISE Cedar Table", "to": "Rowan Pike, Logistics", "from": "Mica Vale, Supply", "subject": "Blank log pads", "date": "2026-06-27", "time": "1600Z", "message": "Please send six blank log pads to West Desk by 1800Z.", "approved_name": "Mica Vale", "approved_signature": "Mica Vale", "approved_position": "Supply"}

At submit: own position 1, shared position and ETA unknown. At +1,092.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–8 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 6–8 | Original unavailable → Read standalone or ask for context | No queued turn |

### 9. KC2XDE → ALL · roger

Relay copied six pads, accepting custody for Logistics.

**directed text** · 74 SCRIBE B · 86 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · ack #8 (ee352edd). Read back only the fact actually copied. Select #8 (ack), by WA4XAB.

Queued +1,214.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:21:22.000Z to 2026-06-27T16:21:44.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,272.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–9 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–9 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–9 | Copy acknowledged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–9 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–9 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–9 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 6–9 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 10. KC2XDE → ALL · form

Logistics, forwarded General Message with original approval block.

**ext 68 · ICS 213** · 157 SCRIBE B · 181 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 8.28 s.

Public comment · none. References · forward #8 (ee352eddb6109d5f). Compose the stated turn and verify its addressee and cited evidence. Select #8 (forward), by WA4XAB.

Queued +1,305.006 s. First attempt after **86.994 s**; successful start after 86.994 s. 2026-06-27T16:23:12.000Z to 2026-06-27T16:24:44.756Z. Retries 0.

Form as carried: {"incident_name": "EXERCISE Cedar Table", "to": "Rowan Pike, Logistics", "from": "Mica Vale, Supply", "subject": "Blank log pads", "date": "2026-06-27", "time": "1600Z", "message": "Please send six blank log pads to West Desk by 1800Z.", "approved_name": "Mica Vale", "approved_signature": "Mica Vale", "approved_position": "Supply"}

At submit: own position 1, shared position and ETA unknown. At +1,362.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–10 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 6–10 | Conversation → Hold a reply for a grant | No queued turn |

### 11. KB7XFG → ALL · form

Logistics reply, six pads set aside; runner at 1740Z.

**ext 68 · ICS 213** · 211 SCRIBE B · 235 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 9 s.

Public comment · none. References · reply #10 (fd28bc1e15f0940a). Compose the stated turn and verify its addressee and cited evidence. Select #10 (reply), by KC2XDE.

Queued +1,485.006 s. First attempt after **66.994 s**; successful start after 66.994 s. 2026-06-27T16:25:52.000Z to 2026-06-27T16:28:05.116Z. Retries 0.

Form as carried: {"incident_name": "EXERCISE Cedar Table", "to": "Rowan Pike, Logistics", "from": "Mica Vale, Supply", "subject": "Blank log pads", "date": "2026-06-27", "time": "1600Z", "message": "Please send six blank log pads to West Desk by 1800Z.", "approved_name": "Mica Vale", "approved_signature": "Mica Vale", "approved_position": "Supply", "reply": "Six pads set aside. Runner at 1740Z.", "replied_name": "Rowan Pike", "replied_position": "Logistics", "replied_signature": "Rowan Pike", "replied_datetime": "2026-06-27 1601Z"}

At submit: own position 1, shared position and ETA unknown. At +1,542.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–11 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–11 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–11 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–11 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–11 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 6–11 | Conversation → Hold a reply for a grant | No queued turn |

### 12. KC2XDE → ALL · form

Supply, Logistics reply as received with the runner time.

**ext 68 · ICS 213** · 211 SCRIBE B · 235 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 8.28 s.

Public comment · none. References · forward #11 (c471953f42b03e23). Compose the stated turn and verify its addressee and cited evidence. Select #11 (forward), by KB7XFG.

Queued +1,685.366 s. First attempt after **46.634 s**; successful start after 46.634 s. 2026-06-27T16:28:52.000Z to 2026-06-27T16:30:44.756Z. Retries 0.

Form as carried: {"incident_name": "EXERCISE Cedar Table", "to": "Rowan Pike, Logistics", "from": "Mica Vale, Supply", "subject": "Blank log pads", "date": "2026-06-27", "time": "1600Z", "message": "Please send six blank log pads to West Desk by 1800Z.", "approved_name": "Mica Vale", "approved_signature": "Mica Vale", "approved_position": "Supply", "reply": "Six pads set aside. Runner at 1740Z.", "replied_name": "Rowan Pike", "replied_position": "Logistics", "replied_signature": "Rowan Pike", "replied_datetime": "2026-06-27 1601Z"}

At submit: own position 1, shared position and ETA unknown. At +1,722.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 6–12 | Conversation → Hold a reply for a grant | No queued turn |

### 13. KA0XTT → ALL · chat line

Priority window before the routine radiogram. Routine sources stand by.

**directed text** · 76 SCRIBE B · 88 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #12 (fd4b47a8). Compose the stated turn and verify its addressee and cited evidence. Select #12 (reply), by KC2XDE.

Queued +1,845.006 s. First attempt after **86.994 s**; successful start after 86.994 s. 2026-06-27T16:32:12.000Z to 2026-06-27T16:32:34.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,902.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | Local draft 16 first in own outbox; await grant, ETA unknown |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 6–13 | Conversation → Hold a reply for a grant | No queued turn |

### 14. KE3XKL → ALL · chat line

EXERCISE PRIORITY: water over the east approach at Silt Mill. Observed just now.

**directed text** · 87 SCRIBE B · 99 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #13 (b5b4ce48). State the time-sensitive fact in plain text at the first available turn. Select #13 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +1,954.766 s. First attempt after **317.234 s**; successful start after 317.234 s. 2026-06-27T16:37:52.000Z to 2026-06-27T16:38:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,262.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | Local draft 16 first in own outbox; await grant, ETA unknown |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 6–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 15. KA0XTT → ALL · roger

Copied east approach at Silt Mill. Weather desk has the time of this update.

**directed text** · 83 SCRIBE B · 95 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · ack #14 (38547671). Read back only the fact actually copied. Select #14 (ack), by KE3XKL.

Queued +2,294.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T16:39:22.000Z to 2026-06-27T16:39:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,352.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | Local draft 16 first in own outbox; await grant, ETA unknown |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 6–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 16. WA4XAB → ALL · roger

Supply copies 1740Z as promised, pads not yet delivered.

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · ack #12 (fd4b47a8). Read back only the fact actually copied. Select #12 (ack), by KC2XDE. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +1,845.006 s. First attempt after **626.994 s**; successful start after 626.994 s. 2026-06-27T16:41:12.000Z to 2026-06-27T16:41:34.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,442.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–16 | Copy acknowledged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 6–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 17. WA4XAB → ALL · form

Radiogram fourteen for Willow Desk, eight groups, test routine.

**ext 68 · RADIOGRAM** · 159 SCRIBE B · 183 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 7.8 s.

Public comment · none. References · reply #16 (a8b116ebef2a2a19). Compose the stated turn and verify its addressee and cited evidence. Select #16 (reply), by WA4XAB.

Queued +2,494.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T16:42:22.000Z to 2026-06-27T16:44:14.516Z. Retries 0.

Form as carried: {"number": "14", "precedence": "TEST ROUTINE", "station": "WA4XAB", "check": "8", "place": "Willow Hollow TN", "time_filed": "1545Z", "date": "JUN 27", "to": "EXERCISE Willow Desk", "address": "West table, model club hall", "city": "Willow Hollow TN", "text": "MEET AT WILLOW DESK AT NINE LOCAL SATURDAY", "signature": "Kit Reed"}

At submit: own position 1, shared position and ETA unknown. At +2,532.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–17 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 6–17 | Conversation → Hold a reply for a grant | No queued turn |

### 18. KC2XDE → ALL · chat line

Confirm group six and the check before I take it.

**directed text** · 68 SCRIBE B · 80 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · reply #17 (f76d4a20). Compose the stated turn and verify its addressee and cited evidence. Select #17 (reply), by WA4XAB.

Queued +2,654.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:45:42.000Z to 2026-06-27T16:46:04.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,712.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–18 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 6–18 | Conversation → Hold a reply for a grant | No queued turn |

### 19. WA4XAB → ALL · chat line

Group six NINE. Check eight.

**directed text** · 56 SCRIBE B · 68 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #18 (84e9a6d6). Compose the stated turn and verify its addressee and cited evidence. Select #18 (reply), by KC2XDE.

Queued +2,765.006 s. First attempt after **46.994 s**; successful start after 46.994 s. 2026-06-27T16:46:52.000Z to 2026-06-27T16:47:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,802.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–19 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 6–19 | Conversation → Hold a reply for a grant | No queued turn |

### 20. KC2XDE → ALL · roger

Check eight agrees. Ridge accepts custody, delivery pending.

**directed text** · 76 SCRIBE B · 88 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · ack #19 (8265caa9). Read back only the fact actually copied. Select #19 (ack), by WA4XAB.

Queued +2,834.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:48:22.000Z to 2026-06-27T16:48:44.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,892.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–20 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–20 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–20 | Copy acknowledged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–20 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–20 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–20 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 6–20 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 21. KA0XTT → ALL · chat line

Alternate take the chair. Three weather entries, one traffic item in custody.

**directed text** · 82 SCRIBE B · 94 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #20 (1fda7f59). Compose the stated turn and verify its addressee and cited evidence. Select #20 (reply), by KC2XDE.

Queued +2,925.006 s. First attempt after **86.994 s**; successful start after 86.994 s. 2026-06-27T16:50:12.000Z to 2026-06-27T16:50:34.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,982.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 6–21 | Conversation → Hold a reply for a grant | No queued turn |

### 22. KF6XMN → ALL · roger

I have the chair and the outstanding custody entry. Original desk clear.

**directed text** · 81 SCRIBE B · 93 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · ack #21 (6949f086). Read back only the fact actually copied. Select #21 (ack), by KA0XTT.

Queued +3,034.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T16:51:22.000Z to 2026-06-27T16:51:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,072.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–22 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–22 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–22 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–22 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–22 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–22 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 6–22 | Copy acknowledged → Listen for the next turn | No queued turn |

### 23. KF6XMN → ALL · image

Desk photograph of the two-row master beside a separate slip for the east approach update.

**by-value PNG study image** · 1044 SCRIBE B · 1164 logical link B · HF250 normal 186.16 s / HF250 flutter 506.24 s · ID 40.2 s.

Public comment · none. References · quote #6 (d8e0c84b). Choose the pictured detail and review its channel cost. Select #6 (quote), by KA0XTT.

Queued +3,104.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T16:52:52.000Z to 2026-06-27T17:06:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,162.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–23 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–23 | Photo received → Inspect the cited item | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–23 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–23 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–23 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–23 | Photo received → Inspect the cited item | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 6–23 | Photo sent → Listen for the next turn | No queued turn |

### 24. KF6XMN → ALL · 73

Logistics is clear. Alternate closing the exercise net.

**73-closing (51)** · 54 SCRIBE B · 66 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #23 (6f644b1b). Compose the stated turn and verify its addressee and cited evidence. Select #23 (reply), by KF6XMN.

Queued +4,004.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T17:08:12.000Z to 2026-06-27T17:08:34.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,062.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–24 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–24 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–24 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–24 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–24 | Closed → Open the local record | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–24 | Closed → Open the local record | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 6–24 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 4 | 582.446 | 870.032 | 778.158 | 1,880 |
| WA4XAB | 5 | 700.894 | 175.162 | 1,473.028 | 1,760.552 |
| KC2XDE | 6 | 420.076 | 194.228 | 1,453.962 | 2,040.37 |
| KB7XFG | 1 | 120.134 | 46.232 | 1,601.958 | 2,345.312 |
| KD5XHJ | 1 | 29.622 | 22.876 | 1,625.314 | 2,435.824 |
| KE3XKL | 2 | 296.108 | 51.242 | 1,596.948 | 2,168.338 |
| KF6XMN | 4 | 658.136 | 294.268 | 1,069.368 | 2,088.864 |

## Local record

- After #4, KA0XTT, KD5XHJ records observation at 2026-06-27T16:11:14.876Z. File Reed Gate hail with ruler basis and observation time.
- After #5, KA0XTT, KE3XKL records observation at 2026-06-27T16:12:44.636Z. File Silt Mill estimated wind with its damage basis.
- After #6, KA0XTT records traffic at 2026-06-27T16:15:44.516Z. Two observations in the weather log. Distinguish measured hail from estimated wind.
- After #9, KA0XTT records custody at 2026-06-27T16:21:44.756Z. Relay copied six pads, accepting custody for Logistics.
- After #11, KB7XFG records traffic at 2026-06-27T16:28:05.116Z. File the authored Logistics reply with original supply request.
- After #12, KC2XDE records traffic at 2026-06-27T16:30:44.756Z. Record the reply forwarded to Supply.
- After #14, KA0XTT records observation at 2026-06-27T16:38:14.636Z. EXERCISE PRIORITY: water over the east approach at Silt Mill. Observed just now.
- After #16, WA4XAB records traffic at 2026-06-27T16:41:34.516Z. Copy promised runner time; receipt of pads remains unknown.
- After #20, KA0XTT records custody at 2026-06-27T16:48:44.756Z. Check eight agrees. Ridge accepts custody, delivery pending.
- After #20, KC2XDE records custody at 2026-06-27T16:48:44.756Z. Accept radiogram 14 after verifying the eight-group check.
- After #22, KF6XMN records traffic at 2026-06-27T16:51:44.636Z. I have the chair and the outstanding custody entry. Original desk clear.
- After #24, KF6XMN records session at 2026-06-27T17:08:34.636Z. Logistics is clear. Alternate closing the exercise net.

Owner-only note after #24 (KA0XTT) · Check the practice pad stock before next drill.

[ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures) · [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf) · [FEMA ICS 213 General Message, including reply and attribution blocks](https://training.fema.gov/emiweb/is/icsresource/assets/ics%20forms/ics%20form%20213%2C%20general%20message%20%28v3%29.pdf) · [ARRL Traffic Handling 101, preamble, check, text, signature and handling record](https://nts2.arrl.org/wp-content/uploads/2024/03/ARRL-TrafficHandling101-Radiograms.pdf) · [NWS spotter reporting guidance, observation time, place and measured or estimated values](https://www.weather.gov/gsp/skywarn) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
