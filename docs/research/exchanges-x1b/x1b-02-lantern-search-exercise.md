# X1b-02 · Lantern search exercise

Exercise Lantern uses a fictional grid drawn on paper. Operations assigns two field teams; base maintains the command log.

40 m · HF250 normal · -5 dB (2500 Hz reference) · drift 0.32 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Base radio) · WA4XAB (Operations lead) · KC2XDE (Creek team leader) · KB7XFG (Ridge team leader) · KD5XHJ (Mapping desk) · KE3XKL (Creek field member) · KF6XMN (Medical desk) · KG8XPQ (Relief logger)

[Channel skim](index.html#x1b-02) · [Machine-readable trace](x1b-02-lantern-search-exercise.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KG8XPQ starts monitoring on step 7.

An admitted member may send DATA only in a current generation’s named row. The controller polls, defers routine traffic, recalls it for a fresh grant, and closes intake. Broad-window hand-raises request admission. A decoded beacon makes the next assigned row count down locally.

Time-sensitive turn **#14** from KE3XKL overtakes the routine draft for **#20**. The held author keeps its text and reference while waiting. The new listener KG8XPQ begins at #7. B2 is the clue and B3 is the subject. Keep both markers and let the field member interrupt routine photo traffic.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 4,004.516 s | 1,731.814 s | 43.2% | 67.114 / 157.234 s | 0 / 0 | 0 / 0 |

The largest photo, #11, is 1,120 SCRIBE B. It occupies 231.16 lane-seconds including IDs on the successful pass. The longest continuous block is 23.116 s. First DATA to final ID spans 833.116 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 652 | KG8XPQ | join | Start receiving with an empty local history. |
| 2,835.006 | KB7XFG | hold | Ridge holding at gate with both members accounted for. (working copy) |
| 2,924.516 | KA0XTT | defer routine | Open the advertised request window; keep routine turns pending. |
| 2,924.616 | WA4XAB | queue secondary draft | Second copy of Ridge copies C2 and will hold at the gate. |
| 2,925.716 | WA4XAB | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 2,993.95 | KA0XTT | decode traffic request | KE3XKL requested chat service. Urgency unknown. |
| 3,001.95 | KA0XTT | decode traffic request | KB7XFG requested chat service. Urgency unknown. |
| 3,060 | KA0XTT | assign open row | KE3XKL selected: chat then FIFO at open floor. |
| 3,104.636 | KA0XTT | recall deferred draft | Keep the decoded request pending for the first open row after the response polls. |
| 3,273.503 | KB7XFG | edit queued draft | Ridge holding at gate with both members accounted for. |
| 3,690 | KA0XTT | assign open row | KB7XFG selected: aged pending request at return to floor. |
| 4,004.516 | KA0XTT | close intake | End local traffic handling after the public close. |

### What the chair heard

Two bound stations use the advertised broad window. Each request carries 8 bytes plus 4 assumed framing bytes. The chair learns urgency only after it receives the selected public text.

| Request decoded (+s) | Bound station | Sequence | Heard intent / demand (16 B units) |
|---:|---|---:|---|
| 2,993.95 | KE3XKL | 14 | chat / 6 |
| 3,001.95 | KB7XFG | 20 | chat / 5 |

Cycle 34 (+3,060 s) grants KE3XKL request 14. Eligible requests in service order: [14, 20]. Rule: chat then FIFO at open floor.

Cycle 41 (+3,690 s) grants KB7XFG request 20. Eligible requests in service order: [20]. Rule: aged pending request at return to floor.

## Traffic in order

### 1. KA0XTT → ALL · CQ

EXERCISE Lantern base open. Short status first, clue photos on grant.

**cq-net (45)** · 53 SCRIBE B · 65 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · —. Compose the stated turn and verify its addressee and cited evidence.

Queued +0.25 s. First attempt after **111.75 s**; successful start after 111.75 s. 2026-06-27T16:01:52.000Z to 2026-06-27T16:02:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +101.448 s: Current decoded grant; next grants unknown. ETA 10.552 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 2. WA4XAB → ALL · chat line

Creek team take square B2. Ridge team take C2. Report at the painted gate.

**directed text** · 86 SCRIBE B · 98 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #1 (69e00db1). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +134.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:03:22.000Z to 2026-06-27T16:03:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +192.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 3. KC2XDE → ALL · roger

Creek leader copies B2. Field pair together.

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · ack #2 (c2801a20). Read back only the fact actually copied. Select #2 (ack), by WA4XAB.

Queued +224.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:05:12.000Z to 2026-06-27T16:05:34.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +282.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Copy acknowledged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–3 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–3 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 1–3 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 4. KB7XFG → ALL · roger

Ridge copies C2 and will hold at the gate.

**directed text** · 66 SCRIBE B · 78 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · ack #2 (c2801a20). Read back only the fact actually copied. Select #2 (ack), by WA4XAB.

Queued +335.006 s. First attempt after **46.994 s**; successful start after 46.994 s. 2026-06-27T16:06:22.000Z to 2026-06-27T16:06:45.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +372.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Copy acknowledged → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–4 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–4 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 1–4 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KD5XHJ → ALL · image

Search board, creek left of gate, ridge right.

**by-value labeled wiring diagram** · 98 SCRIBE B · 110 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · reply #2 (c2801a20). Check labels and viewing direction before releasing the drawing. Select #2 (reply), by WA4XAB.

Queued +405.366 s. First attempt after **66.634 s**; successful start after 66.634 s. 2026-06-27T16:07:52.000Z to 2026-06-27T16:08:14.876Z. Retries 0.

Drawing labels · B2 creek → C2 gate

At submit: own position 1, shared position and ETA unknown. At +462.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–5 | Drawing shared → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–5 | Drawing shared → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–5 | Drawing shared → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–5 | Drawing shared → Hold a reply for a grant | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–5 | Drawing shared → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–5 | Drawing shared → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 1–5 | Drawing shared → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 6. KE3XKL → ALL · chat line

Creek field has a blue cloth tied to a training post in B2.

**directed text** · 74 SCRIBE B · 86 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #3 (8805b3b4). Compose the stated turn and verify its addressee and cited evidence. Select #3 (reply), by KC2XDE.

Queued +495.126 s. First attempt after **86.874 s**; successful start after 86.874 s. 2026-06-27T16:09:42.000Z to 2026-06-27T16:10:04.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +552.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen for the next turn | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 7. KC2XDE → ALL · image

EXERCISE clue one, blue cloth on the post, scale card beside it.

**by-value PNG study image** · 1100 SCRIBE B · 1220 logical link B · HF250 normal 186.16 s / HF250 flutter 506.24 s · ID 41.4 s.

Public comment · none. References · reply #6 (e271e7e6). Choose the pictured detail and review its channel cost. Select #6 (reply), by KE3XKL.

Queued +604.886 s. First attempt after **47.114 s**; successful start after 47.114 s. 2026-06-27T16:10:52.000Z to 2026-06-27T16:24:44.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +642.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–7 | Photo received → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–7 | Photo received → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–7 | Photo sent → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–7 | Photo received → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–7 | Photo received → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–7 | Photo received → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 1–7 | Photo received → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KC2XDE → ALL | Shared session / 7 | Original unavailable → Read standalone or ask for context | No queued turn |

### 8. KG8XPQ → ALL · chat line

Relief log just opened. Can mapping repeat that clue location?

**directed text** · 74 SCRIBE B · 86 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.98 s.

Public comment · none. References · reply #7 (d9087628). Compose the stated turn and verify its addressee and cited evidence. Select #7 (reply), by KC2XDE.

Queued +1,485.006 s. First attempt after **66.994 s**; successful start after 66.994 s. 2026-06-27T16:25:52.000Z to 2026-06-27T16:26:15.596Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,542.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | Out · KG8XPQ → ALL | Shared session / 7–8 | Conversation → Listen for the next turn | No queued turn |

### 9. KD5XHJ → ALL · image

Clue one plotted at B2 on the exercise board.

**by-value exercise grid and marker** · 160 SCRIBE B · 184 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 8.52 s.

Public comment · none. References · quote #7 (d9087628). Check cell and label against the prior report. Select #7 (quote), by KC2XDE.

Queued +1,575.846 s. First attempt after **86.154 s**; successful start after 86.154 s. 2026-06-27T16:27:42.000Z to 2026-06-27T16:29:14.876Z. Retries 0.

Map marker · B2 clue 1

At submit: own position 1, shared position and ETA unknown. At +1,632.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–9 | Marker shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–9 | Marker shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–9 | Marker shared → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–9 | Marker shared → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–9 | Marker shared → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–9 | Marker shared → Inspect the cited item | No queued turn |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 1–9 | Marker shared → Inspect the cited item | No queued turn |
| KG8XPQ | In · KD5XHJ → ALL | Shared session / 7–9 | Marker shared → Inspect the cited item | No queued turn |

### 10. KF6XMN → ALL · chat line

Medical desk standing by at the base table.

**directed text** · 65 SCRIBE B · 77 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #2 (c2801a20). Compose the stated turn and verify its addressee and cited evidence. Select #2 (reply), by WA4XAB.

Queued +1,755.126 s. First attempt after **66.874 s**; successful start after 66.874 s. 2026-06-27T16:30:22.000Z to 2026-06-27T16:30:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,812.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 1–10 | Conversation → Listen for the next turn | No queued turn |
| KG8XPQ | In · KF6XMN → ALL | Shared session / 7–10 | Original unavailable → Read standalone or ask for context | No queued turn |

### 11. KB7XFG → ALL · image

Gate and the empty trail beyond it. Routine comparison photo.

**by-value PNG study image** · 1120 SCRIBE B · 1240 logical link B · HF250 normal 186.16 s / HF250 flutter 506.24 s · ID 45 s.

Public comment · none. References · reply #4 (453ab16a). Choose the pictured detail and review its channel cost. Select #4 (reply), by KB7XFG.

Queued +1,844.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T16:32:12.000Z to 2026-06-27T16:46:05.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,902.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–11 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KB7XFG → ALL | Shared session / 7–11 | Original unavailable → Read standalone or ask for context | No queued turn |

### 12. KC2XDE → ALL · chat line

Creek leader verifies B2. Cloth stays in place for the exercise.

**directed text** · 77 SCRIBE B · 89 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · quote #9 (f3d10ced). Compose the stated turn and verify its addressee and cited evidence. Select #9 (quote), by KD5XHJ.

Queued +2,765.366 s. First attempt after **46.634 s**; successful start after 46.634 s. 2026-06-27T16:46:52.000Z to 2026-06-27T16:47:14.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,802.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KG8XPQ | In · KC2XDE → ALL | Shared session / 7–12 | Conversation → Inspect the cited item | No queued turn |

### 13. KA0XTT → ALL · chat line

Short check for urgent traffic before the next routine map.

**directed text** · 71 SCRIBE B · 83 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #12 (a5b60857). Compose the stated turn and verify its addressee and cited evidence. Select #12 (reply), by KC2XDE.

Queued +2,835.006 s. First attempt after **66.994 s**; successful start after 66.994 s. 2026-06-27T16:48:22.000Z to 2026-06-27T16:48:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,892.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | Local draft 20 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 7–13 | Conversation → Hold a reply for a grant | No queued turn |

### 14. KE3XKL → ALL · chat line

EXERCISE PRIORITY subject found. Training subject awake at B3 footbridge. Request base acknowledgment.

**directed text** · 95 SCRIBE B · 107 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #13 (f42af5c7). State the time-sensitive fact in plain text at the first available turn. Select #13 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +2,924.766 s. First attempt after **157.234 s**; successful start after 157.234 s. 2026-06-27T16:51:22.000Z to 2026-06-27T16:51:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,072.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | Local draft 20 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KG8XPQ | In · KE3XKL → ALL | Shared session / 7–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 15. KA0XTT → ALL · roger

Base copies subject found B3 footbridge, awake. Routine images hold.

**directed text** · 77 SCRIBE B · 89 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · ack #14 (54e92fe8). Read back only the fact actually copied. Select #14 (ack), by KE3XKL.

Queued +3,104.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T16:52:52.000Z to 2026-06-27T16:53:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,162.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | Local draft 20 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 7–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 16. WA4XAB → ALL · chat line

Creek leader remain with subject. Ridge hold at gate. Medical desk contact creek.

**directed text** · 86 SCRIBE B · 98 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #15 (6142bd89). Compose the stated turn and verify its addressee and cited evidence. Select #15 (reply), by KA0XTT.

Queued +3,194.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:54:42.000Z to 2026-06-27T16:55:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,252.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–16 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | Local draft 20 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · WA4XAB → ALL | Shared session / 7–16 | Conversation → Hold a reply for a grant | No queued turn |

### 17. KC2XDE → ALL · roger

Creek team together at footbridge. Subject sheltered, no transport requested.

**directed text** · 85 SCRIBE B · 97 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · ack #16 (491478c2). Read back only the fact actually copied. Select #16 (ack), by WA4XAB.

Queued +3,304.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T16:55:52.000Z to 2026-06-27T16:56:14.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,342.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–17 | Copy acknowledged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | Local draft 20 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KC2XDE → ALL | Shared session / 7–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 18. KF6XMN → ALL · chat line

Medical desk copies sheltered. Advise base when the exercise evaluator arrives.

**directed text** · 87 SCRIBE B · 99 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #17 (e9cdd2fe). Compose the stated turn and verify its addressee and cited evidence. Select #17 (reply), by KC2XDE.

Queued +3,375.006 s. First attempt after **66.994 s**; successful start after 66.994 s. 2026-06-27T16:57:22.000Z to 2026-06-27T16:57:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,432.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | Local draft 20 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 1–18 | Conversation → Listen for the next turn | No queued turn |
| KG8XPQ | In · KF6XMN → ALL | Shared session / 7–18 | Conversation → Hold a reply for a grant | No queued turn |

### 19. KD5XHJ → ALL · image

Found marker at B3, retained clue one at B2.

**by-value exercise grid and marker** · 159 SCRIBE B · 183 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 8.52 s.

Public comment · none. References · quote #14 (54e92fe8). Check cell and label against the prior report. Select #14 (quote), by KE3XKL.

Queued +3,464.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T16:59:12.000Z to 2026-06-27T17:00:44.876Z. Retries 0.

Map marker · B3 found

At submit: own position 1, shared position and ETA unknown. At +3,522.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | Local draft 20 first in own outbox; await grant, ETA unknown |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–19 | Marker shared → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | No queued turn |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | No queued turn |
| KG8XPQ | In · KD5XHJ → ALL | Shared session / 7–19 | Marker shared → Inspect the cited item | No queued turn |

### 20. KB7XFG → ALL · chat line

Ridge holding at gate with both members accounted for.

**directed text** · 70 SCRIBE B · 82 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · quote #4 (453ab16a). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +2,835.006 s. First attempt after **876.994 s**; successful start after 876.994 s. 2026-06-27T17:01:52.000Z to 2026-06-27T17:02:15.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,702.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–20 | Conversation → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KG8XPQ | In · KB7XFG → ALL | Shared session / 7–20 | Original unavailable → Read standalone or ask for context | No queued turn |

### 21. WA4XAB → ALL · chat line

Evaluator at B3. Teams may return to the base table.

**directed text** · 70 SCRIBE B · 82 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #19 (c49e8c4c). Compose the stated turn and verify its addressee and cited evidence. Select #19 (quote), by KD5XHJ.

Queued +3,735.366 s. First attempt after **86.634 s**; successful start after 86.634 s. 2026-06-27T17:03:42.000Z to 2026-06-27T17:04:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,792.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KG8XPQ | In · WA4XAB → ALL | Shared session / 7–21 | Conversation → Inspect the cited item | No queued turn |

### 22. KG8XPQ → ALL · card

Clue one log cross-indexed to found entry.

**classic-l (1)** · 70 SCRIBE B · 82 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.98 s.

Public comment · Times kept separately. References · quote #9 (f3d10ced). Choose the card and its cited item. Select #9 (quote), by KD5XHJ.

Queued +3,844.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T17:04:52.000Z to 2026-06-27T17:05:15.596Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,882.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KG8XPQ → ALL | Shared session / 1–22 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KG8XPQ → ALL | Shared session / 1–22 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KG8XPQ → ALL | Shared session / 1–22 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KG8XPQ → ALL | Shared session / 1–22 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · KG8XPQ → ALL | Shared session / 1–22 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | In · KG8XPQ → ALL | Shared session / 1–22 | Card exchanged → Inspect the cited item | No queued turn |
| KF6XMN | In · KG8XPQ → ALL | Shared session / 1–22 | Card exchanged → Inspect the cited item | No queued turn |
| KG8XPQ | Out · KG8XPQ → ALL | Shared session / 7–22 | Card exchanged → Listen for the next turn | No queued turn |

### 23. KA0XTT → ALL · 73

Both teams checked back in at the base table. EXERCISE closed.

**73-closing (51)** · 57 SCRIBE B · 69 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #21 (ab77814e). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by WA4XAB.

Queued +3,915.846 s. First attempt after **66.154 s**; successful start after 66.154 s. 2026-06-27T17:06:22.000Z to 2026-06-27T17:06:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,972.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–23 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–23 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–23 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–23 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–23 | Closed → Open the local record | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–23 | Closed → Open the local record | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 1–23 | Closed → Open the local record | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 7–23 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 3 | 225.136 | 820.66 | 911.154 | 2,044.566 |
| WA4XAB | 3 | 188.986 | 73.398 | 1,658.416 | 2,080.716 |
| KC2XDE | 4 | 616.576 | 295.828 | 1,435.986 | 1,652.126 |
| KB7XFG | 3 | 1,075.058 | 283.842 | 1,447.972 | 1,194.644 |
| KD5XHJ | 3 | 249.29 | 114.38 | 1,617.434 | 2,020.412 |
| KE3XKL | 2 | 183.132 | 51.242 | 1,680.572 | 2,087.57 |
| KF6XMN | 2 | 99.124 | 45.272 | 1,686.542 | 2,171.578 |
| KG8XPQ | 2 | 79.484 | 47.192 | 1,414.964 | 2,460.876 |

## Local record

- After #2, KA0XTT, WA4XAB records assignment at 2026-06-27T16:03:44.516Z. Open B2 creek and C2 ridge assignments.
- After #7, KA0XTT records observation at 2026-06-27T16:24:44.756Z. EXERCISE clue one, blue cloth on the post, scale card beside it.
- After #7, KC2XDE, KE3XKL records clue at 2026-06-27T16:24:44.756Z. Record clue one with the field photograph.
- After #9, KA0XTT records observation at 2026-06-27T16:29:14.876Z. Clue one plotted at B2 on the exercise board.
- After #14, KA0XTT records observation at 2026-06-27T16:51:44.636Z. EXERCISE PRIORITY subject found. Training subject awake at B3 footbridge. Request base acknowledgment.
- After #14, KA0XTT, WA4XAB, KE3XKL records status at 2026-06-27T16:51:44.636Z. Report and copy the exercise subject-found location at B3.
- After #17, KC2XDE, KF6XMN records status at 2026-06-27T16:56:14.756Z. Record the observed sheltered status and current team location.
- After #19, KA0XTT records observation at 2026-06-27T17:00:44.876Z. Found marker at B3, retained clue one at B2.
- After #21, WA4XAB records assignment at 2026-06-27T17:04:04.516Z. Release the two assignments for return to base.
- After #23, KA0XTT records session at 2026-06-27T17:06:44.516Z. Both teams checked back in at the base table. EXERCISE closed.

Owner-only note after #23 (KA0XTT) · File the exercise map with the blue board, drawer two.

[ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures) · [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf) · [FEMA ICS 213 General Message, including reply and attribution blocks](https://training.fema.gov/emiweb/is/icsresource/assets/ics%20forms/ics%20form%20213%2C%20general%20message%20%28v3%29.pdf) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md) · [FEMA ICS 204 Assignment List, division/group assignments and reporting](https://training.fema.gov/emiweb/is/icsresource/assets/ics%20forms/ics%20form%20204%2C%20assignment%20list%20%28v3.1%29.pdf)
