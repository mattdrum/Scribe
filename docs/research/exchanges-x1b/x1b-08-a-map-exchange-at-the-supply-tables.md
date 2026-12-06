# X1b-08 · A map exchange at the supply tables

A supply exercise uses a board with labeled squares. Four copies of a changing pickup plan would occupy the channel while a runner is waiting.

40 m · HF250 normal · -5 dB (2500 Hz reference) · drift 0.68 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Distribution chair) · WA4XAB (North table) · KC2XDE (East table) · KB7XFG (Storekeeper) · KD5XHJ (Shuttle desk) · KE3XKL (Relief table) · KF6XMN (Runner)

[Channel skim](index.html#x1b-08) · [Machine-readable trace](x1b-08-a-map-exchange-at-the-supply-tables.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KF6XMN starts monitoring on step 6.

An admitted member may send DATA only in a current generation’s named row. The controller polls, defers routine traffic, recalls it for a fresh grant, and closes intake. Broad-window hand-raises request admission. A decoded beacon makes the next assigned row count down locally.

Time-sensitive turn **#14** from KF6XMN overtakes the routine draft for **#19**. The held author keeps its text and reference while waiting. The new listener KF6XMN begins at #6. A planned pickup, an acknowledgment and a physical handoff occur at different times.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 3,644.516 s | 1,517.83 s | 41.6% | 67.234 / 317.234 s | 0 / 0 | 0 / 0 |

The largest photo, #19, is 836 SCRIBE B. It occupies 181.088 lane-seconds including IDs on the successful pass. The longest continuous block is 22.636 s. First DATA to final ID spans 632.636 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 652 | KF6XMN | join | Start receiving with an empty local history. |
| 1,845.126 | KE3XKL | hold | Close view of the paired lid labels at the east table. (working copy) |
| 1,954.516 | KA0XTT | defer routine | Open the advertised request window; keep routine turns pending. |
| 1,954.616 | WA4XAB | queue secondary draft | Second copy of Staging board, north pickup at A2. |
| 1,955.716 | WA4XAB | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 2,183.95 | KA0XTT | decode traffic request | KE3XKL requested bulk service. Urgency unknown. |
| 2,191.95 | KA0XTT | decode traffic request | KF6XMN requested chat service. Urgency unknown. |
| 2,250 | KA0XTT | assign open row | KF6XMN selected: chat then FIFO at open floor. |
| 2,293.563 | KE3XKL | edit queued draft | Close view of the paired lid labels at the east table. |
| 2,294.636 | KA0XTT | recall deferred draft | Keep the decoded request pending for the first open row after the response polls. |
| 2,700 | KA0XTT | assign open row | KE3XKL selected: aged pending request at return to floor. |
| 3,644.516 | KA0XTT | close intake | End local traffic handling after the public close. |

### What the chair heard

Two bound stations use the advertised broad window. Each request carries 8 bytes plus 4 assumed framing bytes. The chair learns urgency only after it receives the selected public text.

| Request decoded (+s) | Bound station | Sequence | Heard intent / demand (16 B units) |
|---:|---|---:|---|
| 2,183.95 | KE3XKL | 19 | bulk / 7 |
| 2,191.95 | KF6XMN | 14 | chat / 6 |

Cycle 25 (+2,250 s) grants KF6XMN request 14. Eligible requests in service order: [14, 19]. Rule: chat then FIFO at open floor.

Cycle 30 (+2,700 s) grants KE3XKL request 19. Eligible requests in service order: [19]. Rule: aged pending request at return to floor.

## Traffic in order

### 1. KA0XTT → ALL · CQ

EXERCISE supply net. Name table and quantity ready.

**cq-net (45)** · 44 SCRIBE B · 56 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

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
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 2. WA4XAB → ALL · card

North table has four empty crates.

**classic-l (1)** · 61 SCRIBE B · 73 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · Dry storage. References · reply #1 (9368f09c). Choose the card and its cited item. Select #1 (reply), by KA0XTT.

Queued +134.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:03:22.000Z to 2026-06-27T16:03:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +192.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 3. KC2XDE → ALL · card

East table has two lidded crates.

**classic-l (1)** · 64 SCRIBE B · 76 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · Keep lids paired. References · reply #1 (9368f09c). Choose the card and its cited item. Select #1 (reply), by KA0XTT.

Queued +224.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:05:12.000Z to 2026-06-27T16:05:34.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +282.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 4. KB7XFG → ALL · image

Staging board, north pickup at A2.

**by-value exercise grid and marker** · 161 SCRIBE B · 185 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 9 s.

Public comment · none. References · reply #2 (33fbc29d). Check cell and label against the prior report. Select #2 (reply), by WA4XAB.

Queued +335.006 s. First attempt after **46.994 s**; successful start after 46.994 s. 2026-06-27T16:06:22.000Z to 2026-06-27T16:08:15.116Z. Retries 0.

Map marker · A2 north pickup

At submit: own position 1, shared position and ETA unknown. At +372.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Hold a reply for a grant | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KD5XHJ → ALL · chat line

Is the north marker for the empty crates or their lids?

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · quote #4 (f88f11a7). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +495.366 s. First attempt after **86.634 s**; successful start after 86.634 s. 2026-06-27T16:09:42.000Z to 2026-06-27T16:10:04.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +552.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 6. WA4XAB → ALL · chat line

Four empty crates only; lids travel from east.

**directed text** · 67 SCRIBE B · 79 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #2 (33fbc29d). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +605.126 s. First attempt after **46.874 s**; successful start after 46.874 s. 2026-06-27T16:10:52.000Z to 2026-06-27T16:11:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +642.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–6 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 6 | Original unavailable → Read standalone or ask for context | No queued turn |

### 7. KF6XMN → ALL · chat line

Runner joining now. Which table am I visiting first?

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #6 (4ad560ee). Compose the stated turn and verify its addressee and cited evidence. Select #6 (reply), by WA4XAB.

Queued +674.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:12:22.000Z to 2026-06-27T16:12:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +732.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 6–7 | Conversation → Listen for the next turn | No queued turn |

### 8. KA0XTT → ALL · chat line

Wait for the shuttle desk to identify the first pickup.

**directed text** · 71 SCRIBE B · 83 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #7 (1c23314d). Compose the stated turn and verify its addressee and cited evidence. Select #7 (reply), by KF6XMN.

Queued +764.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T16:14:12.000Z to 2026-06-27T16:14:34.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +822.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–8 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 6–8 | Conversation → Hold a reply for a grant | No queued turn |

### 9. KE3XKL → ALL · image

East lid labels, with the pair marks circled.

**by-value PNG study image** · 783 SCRIBE B · 867 logical link B · HF250 normal 130.312 s / HF250 flutter 354.368 s · ID 28.14 s.

Public comment · none. References · reply #3 (ef956130). Choose the pictured detail and review its channel cost. Select #3 (reply), by KC2XDE.

Queued +874.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T16:15:22.000Z to 2026-06-27T16:24:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +912.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–9 | Photo received → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–9 | Photo received → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–9 | Photo received → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–9 | Photo received → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–9 | Photo received → Hold a reply for a grant | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–9 | Photo sent → Listen for the next turn | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 6–9 | Original unavailable → Read standalone or ask for context | No queued turn |

### 10. KC2XDE → ALL · chat line

Those labels belong with my two crates only.

**directed text** · 66 SCRIBE B · 78 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · quote #9 (2925323d). Compose the stated turn and verify its addressee and cited evidence. Select #9 (quote), by KE3XKL.

Queued +1,484.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T16:25:52.000Z to 2026-06-27T16:26:14.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,542.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–10 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–10 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 6–10 | Conversation → Inspect the cited item | No queued turn |

### 11. KB7XFG → ALL · image

East pickup added at D2.

**by-value exercise grid and marker** · 150 SCRIBE B · 174 logical link B · HF250 normal 37.232 s / HF250 flutter 101.248 s · ID 9 s.

Public comment · none. References · quote #4 (f88f11a7). Check cell and label against the prior report. Select #4 (quote), by KB7XFG.

Queued +1,575.006 s. First attempt after **86.994 s**; successful start after 86.994 s. 2026-06-27T16:27:42.000Z to 2026-06-27T16:29:15.116Z. Retries 0.

Map marker · D2 east pickup

At submit: own position 1, shared position and ETA unknown. At +1,632.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–11 | Marker shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–11 | Marker shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–11 | Marker shared → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–11 | Marker shared → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–11 | Marker shared → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–11 | Marker shared → Inspect the cited item | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 6–11 | Original unavailable → Read standalone or ask for context | No queued turn |

### 12. KD5XHJ → ALL · chat line

Shuttle card can wait; runner needs the next turn.

**directed text** · 71 SCRIBE B · 83 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · quote #11 (d9bc382e). Compose the stated turn and verify its addressee and cited evidence. Select #11 (quote), by KB7XFG.

Queued +1,755.366 s. First attempt after **66.634 s**; successful start after 66.634 s. 2026-06-27T16:30:22.000Z to 2026-06-27T16:30:44.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,812.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 6–12 | Conversation → Inspect the cited item | No queued turn |

### 13. KA0XTT → ALL · chat line

Hold pictures, check for short-time logistics.

**directed text** · 67 SCRIBE B · 79 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #12 (87aa0041). Compose the stated turn and verify its addressee and cited evidence. Select #12 (reply), by KD5XHJ.

Queued +1,845.126 s. First attempt after **86.874 s**; successful start after 86.874 s. 2026-06-27T16:32:12.000Z to 2026-06-27T16:32:34.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,902.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | Local draft 19 first in own outbox; await grant, ETA unknown |
| KF6XMN | In · KA0XTT → ALL | Shared session / 6–13 | Conversation → Hold a reply for a grant | No queued turn |

### 14. KF6XMN → ALL · chat line

EXERCISE priority pickup: runner leaving in two minutes. Which stop first?

**directed text** · 89 SCRIBE B · 101 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #13 (5f7accb5). State the time-sensitive fact in plain text at the first available turn. Select #13 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +1,954.766 s. First attempt after **317.234 s**; successful start after 317.234 s. 2026-06-27T16:37:52.000Z to 2026-06-27T16:38:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,262.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | Local draft 19 first in own outbox; await grant, ETA unknown |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 6–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 15. KD5XHJ → ALL · chat line

East table first for two paired lids. North table second for empties.

**directed text** · 75 SCRIBE B · 87 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · reply #14 (c9458610). Compose the stated turn and verify its addressee and cited evidence. Select #14 (reply), by KF6XMN.

Queued +2,294.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T16:39:22.000Z to 2026-06-27T16:39:44.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,352.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–15 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | Local draft 19 first in own outbox; await grant, ETA unknown |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 6–15 | Conversation → Hold a reply for a grant | No queued turn |

### 16. KF6XMN → ALL · roger

East first, north second. Two lids and four empties.

**directed text** · 70 SCRIBE B · 82 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · ack #15 (c0207be1). Read back only the fact actually copied. Select #15 (ack), by KD5XHJ.

Queued +2,385.126 s. First attempt after **86.874 s**; successful start after 86.874 s. 2026-06-27T16:41:12.000Z to 2026-06-27T16:41:34.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,442.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | Local draft 19 first in own outbox; await grant, ETA unknown |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 6–16 | Copy acknowledged → Listen for the next turn | No queued turn |

### 17. WA4XAB → ALL · card

Four empties handed to the runner at the north table.

**classic-l (1)** · 58 SCRIBE B · 70 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #2 (33fbc29d). Choose the card and its cited item. Select #2 (quote), by WA4XAB.

Queued +2,494.886 s. First attempt after **47.114 s**; successful start after 47.114 s. 2026-06-27T16:42:22.000Z to 2026-06-27T16:42:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,532.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–17 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–17 | Card exchanged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–17 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–17 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–17 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–17 | Card exchanged → Inspect the cited item | Local draft 19 first in own outbox; await grant, ETA unknown |
| KF6XMN | In · WA4XAB → ALL | Shared session / 6–17 | Original unavailable → Read standalone or ask for context | No queued turn |

### 18. KC2XDE → ALL · chat line

East retained the two crates until lids could be paired.

**directed text** · 71 SCRIBE B · 83 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · quote #3 (ef956130). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE.

Queued +2,564.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:43:52.000Z to 2026-06-27T16:44:14.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,622.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–18 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | Local draft 19 first in own outbox; await grant, ETA unknown |
| KF6XMN | In · KC2XDE → ALL | Shared session / 6–18 | Original unavailable → Read standalone or ask for context | No queued turn |

### 19. KE3XKL → ALL · image

Close view of the paired lid labels at the east table.

**by-value PNG study image** · 836 SCRIBE B · 932 logical link B · HF250 normal 148.928 s / HF250 flutter 404.992 s · ID 32.16 s.

Public comment · none. References · quote #9 (2925323d). Choose the pictured detail and review its channel cost. Select #9 (quote), by KE3XKL. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +1,845.126 s. First attempt after **896.874 s**; successful start after 896.874 s. 2026-06-27T16:45:42.000Z to 2026-06-27T16:56:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,712.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–19 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–19 | Photo received → Inspect the cited item | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–19 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–19 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–19 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–19 | Photo sent → Listen for the next turn | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 6–19 | Photo received → Inspect the cited item | No queued turn |

### 20. KB7XFG → ALL · chat line

Board now shows actual pickup order. Planned order kept in the log.

**directed text** · 78 SCRIBE B · 90 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · quote #11 (d9bc382e). Compose the stated turn and verify its addressee and cited evidence. Select #11 (quote), by KB7XFG.

Queued +3,374.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T16:57:22.000Z to 2026-06-27T16:57:45.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,432.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–20 | Conversation → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 6–20 | Conversation → Inspect the cited item | No queued turn |

### 21. KA0XTT → ALL · roger

Log copied. East has two crates and north released four empties.

**directed text** · 74 SCRIBE B · 86 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · ack #20 (0383b9f5). Read back only the fact actually copied. Select #20 (ack), by KB7XFG.

Queued +3,465.366 s. First attempt after **86.634 s**; successful start after 86.634 s. 2026-06-27T16:59:12.000Z to 2026-06-27T16:59:34.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,522.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–21 | Copy acknowledged → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 6–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 22. KA0XTT → ALL · 73

EXERCISE net closed. Runner's receipt remains a local entry.

**73-closing (51)** · 58 SCRIBE B · 70 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #21 (b8d77c87). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by KA0XTT.

Queued +3,574.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T17:00:22.000Z to 2026-06-27T17:00:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,612.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 6–22 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 4 | 315.358 | 772.568 | 745.262 | 1,807.328 |
| WA4XAB | 3 | 109.106 | 73.398 | 1,444.432 | 2,014.58 |
| KC2XDE | 3 | 169.466 | 68.268 | 1,449.562 | 1,954.22 |
| KB7XFG | 3 | 230.01 | 115.58 | 1,402.25 | 1,893.676 |
| KD5XHJ | 3 | 168.266 | 68.628 | 1,449.202 | 1,955.42 |
| KE3XKL | 2 | 1,264.716 | 345.51 | 1,172.32 | 859.97 |
| KF6XMN | 3 | 365.85 | 73.878 | 1,173.814 | 2,027.974 |

## Local record

- After #10, KC2XDE records inventory at 2026-06-27T16:26:14.756Z. Keep the two paired lids with the east entry.
- After #14, KA0XTT records observation at 2026-06-27T16:38:14.636Z. EXERCISE priority pickup: runner leaving in two minutes. Which stop first?
- After #15, KD5XHJ records assignment at 2026-06-27T16:39:44.876Z. File east-first pickup plan.
- After #16, KF6XMN records custody at 2026-06-27T16:41:34.636Z. Acknowledge the assignment, pending actual pickups.
- After #17, WA4XAB records custody at 2026-06-27T16:42:44.516Z. Record four empties handed to the runner.
- After #20, KB7XFG records traffic at 2026-06-27T16:57:45.116Z. Record actual pickup order alongside the plan.
- After #22, KA0XTT records session at 2026-06-27T17:00:44.516Z. EXERCISE net closed. Runner's receipt remains a local entry.

Owner-only note after #22 (KA0XTT) · Count the spare lids after cleanup.

[ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures) · [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
