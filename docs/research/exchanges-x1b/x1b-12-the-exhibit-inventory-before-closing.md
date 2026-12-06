# X1b-12 · The exhibit inventory before closing

A museum exercise reconciles descriptive cards to photographs before the packing team closes two cases.

20 m · HF250 normal · -7 dB (2500 Hz reference) · drift 0.92 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Inventory chair) · WA4XAB (North case) · KC2XDE (South case) · KB7XFG (Gray-card desk) · KD5XHJ (Catalog keeper) · KE3XKL (Door desk) · KF6XMN (Relief cataloger) · KG8XPQ (Packing lead)

[Channel skim](index.html#x1b-12) · [Machine-readable trace](x1b-12-the-exhibit-inventory-before-closing.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KF6XMN starts monitoring on step 7.

An admitted member may send DATA only in a current generation’s named row. The controller polls, defers routine traffic, recalls it for a fresh grant, and closes intake. Broad-window hand-raises request admission. A decoded beacon makes the next assigned row count down locally.

Time-sensitive turn **#15** from KG8XPQ overtakes the routine draft for **#16**. The held author keeps its text and reference while waiting. The new listener KF6XMN begins at #7. N12 and S12 differ by one letter. A crate leaving the packing table gives the door desk no evidence of final delivery.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 4,544.516 s | 1,853.19 s | 40.8% | 67.234 / 381.75 s | 1 / 2 | 2 / 0 |

The largest photo, #4, is 1,458 SCRIBE B. It occupies 323.624 lane-seconds including IDs on the successful pass. The longest continuous block is 23.116 s. First DATA to final ID spans 1,193.116 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 2,092 | KF6XMN | join | Start receiving with an empty local history. |
| 3,465.126 | KC2XDE | hold | South S12, steel pointer. Crate seven for the south case. (working copy) |
| 3,574.516 | KA0XTT | defer routine | Open the advertised request window; keep routine turns pending. |
| 3,574.616 | WA4XAB | queue secondary draft | Second copy of Brass pointer from N12 on the gray reference card. |
| 3,575.716 | WA4XAB | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 3,723.563 | KC2XDE | edit queued draft | South S12, steel pointer. Crate seven for the south case. |
| 3,803.95 | KA0XTT | decode traffic request | KG8XPQ requested chat service. Urgency unknown. |
| 3,811.95 | KA0XTT | decode traffic request | KC2XDE requested chat service. Urgency unknown. |
| 3,870 | KA0XTT | assign open row | KG8XPQ selected: chat then FIFO at open floor. |
| 3,915.596 | KA0XTT | recall deferred draft | Keep the decoded request pending for the first open row after the response polls. |
| 3,960 | KA0XTT | assign open row | KC2XDE selected: aged pending request at return to floor. |
| 4,544.516 | KA0XTT | close intake | End local traffic handling after the public close. |

### What the chair heard

Two bound stations use the advertised broad window. Each request carries 8 bytes plus 4 assumed framing bytes. The chair learns urgency only after it receives the selected public text.

| Request decoded (+s) | Bound station | Sequence | Heard intent / demand (16 B units) |
|---:|---|---:|---|
| 3,803.95 | KG8XPQ | 15 | chat / 5 |
| 3,811.95 | KC2XDE | 16 | chat / 5 |

Cycle 43 (+3,870 s) grants KG8XPQ request 15. Eligible requests in service order: [15, 16]. Rule: chat then FIFO at open floor.

Cycle 44 (+3,960 s) grants KC2XDE request 16. Eligible requests in service order: [16]. Rule: aged pending request at return to floor.

## Traffic in order

### 1. KA0XTT → ALL · CQ

Exhibit inventory open. Wait for an item number before sending its full photo.

**cq-net (45)** · 55 SCRIBE B · 67 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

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
| KG8XPQ | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |

### 2. WA4XAB → ALL · card

N12, black dial with the small brass pointer.

**classic-l (1)** · 58 SCRIBE B · 70 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #1 (153a5c9d). Choose the card and its cited item. Select #1 (reply), by KA0XTT.

Queued +404.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:07:52.000Z to 2026-06-27T16:08:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +462.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KG8XPQ | In · WA4XAB → ALL | Shared session / 1–2 | Card exchanged → Hold a reply for a grant | No queued turn |

### 3. KC2XDE → ALL · card

S12, black dial with the long steel pointer.

**classic-l (1)** · 57 SCRIBE B · 69 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · reply #1 (153a5c9d). Choose the card and its cited item. Select #1 (reply), by KA0XTT.

Queued +494.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:09:42.000Z to 2026-06-27T16:10:04.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +552.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KG8XPQ | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Hold a reply for a grant | No queued turn |

### 4. KB7XFG → ALL · image

Brass pointer from N12 on the gray reference card.

**by-value PNG study image** · 1458 SCRIBE B · 1626 logical link B · HF250 normal 260.624 s / HF250 flutter 708.736 s · ID 63 s.

Public comment · none. References · quote #2 (c1faffc0). Choose the pictured detail and review its channel cost. Select #2 (quote), by WA4XAB.

Queued +605.006 s. First attempt after **46.994 s**; successful start after 46.994 s. 2026-06-27T16:10:52.000Z to 2026-06-27T16:30:45.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +642.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Inspect the cited item | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KG8XPQ | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Inspect the cited item | No queued turn |

### 5. KD5XHJ → ALL · chat line

Can south confirm the steel pointer is still on the display?

**directed text** · 70 SCRIBE B · 82 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · quote #3 (e5c0e411). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE.

Queued +1,845.366 s. First attempt after **86.634 s**; successful start after 86.634 s. 2026-06-27T16:32:12.000Z to 2026-06-27T16:32:34.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,902.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KG8XPQ | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |

### 6. KC2XDE → ALL · roger

S12 on display with steel pointer, no packing tag yet.

**directed text** · 73 SCRIBE B · 85 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · ack #5 (df2ee433). Read back only the fact actually copied. Select #5 (ack), by KD5XHJ.

Queued +1,955.126 s. First attempt after **46.874 s**; successful start after 46.874 s. 2026-06-27T16:33:22.000Z to 2026-06-27T16:33:44.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,992.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–6 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–6 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–6 | Copy acknowledged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–6 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–6 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–6 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KG8XPQ | In · KC2XDE → ALL | Shared session / 1–6 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 7. KE3XKL → ALL · chat line

Door desk ready to record the final crate number.

**directed text** · 68 SCRIBE B · 80 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #1 (153a5c9d). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +2,025.006 s. First attempt after **66.994 s**; successful start after 66.994 s. 2026-06-27T16:34:52.000Z to 2026-06-27T16:35:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,082.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–7 | Conversation → Listen for the next turn | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 7 | Original unavailable → Read standalone or ask for context | No queued turn |
| KG8XPQ | In · KE3XKL → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |

### 8. KF6XMN → ALL · chat line

Relief catalog joining. I heard the door desk only.

**directed text** · 70 SCRIBE B · 82 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #7 (1ce098f9). Compose the stated turn and verify its addressee and cited evidence. Select #7 (reply), by KE3XKL.

Queued +2,114.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T16:36:42.000Z to 2026-06-27T16:37:04.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,172.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 7–8 | Conversation → Listen for the next turn | No queued turn |
| KG8XPQ | In · KF6XMN → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |

### 9. KD5XHJ → ALL · chat line

The active pair is north N12 and south S12, one pointer each.

**directed text** · 76 SCRIBE B · 88 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · quote #2 (c1faffc0). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +2,224.886 s. First attempt after **47.114 s**; successful start after 47.114 s. 2026-06-27T16:37:52.000Z to 2026-06-27T16:38:14.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,262.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–9 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 7–9 | Original unavailable → Read standalone or ask for context | No queued turn |
| KG8XPQ | In · KD5XHJ → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |

### 10. KG8XPQ → ALL · card

Empty crate seven set aside for S12.

**classic-l (1)** · 64 SCRIBE B · 76 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.98 s.

Public comment · Packing pending. References · reply #6 (032aed78). Choose the card and its cited item. Select #6 (reply), by KC2XDE.

Queued +2,295.126 s. First attempt after **66.874 s**; successful start after 66.874 s. 2026-06-27T16:39:22.000Z to 2026-06-27T16:39:45.596Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,352.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KG8XPQ → ALL | Shared session / 1–10 | Card exchanged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KG8XPQ → ALL | Shared session / 1–10 | Card exchanged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KG8XPQ → ALL | Shared session / 1–10 | Card exchanged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KG8XPQ → ALL | Shared session / 1–10 | Card exchanged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KG8XPQ → ALL | Shared session / 1–10 | Card exchanged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KG8XPQ → ALL | Shared session / 1–10 | Card exchanged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KG8XPQ → ALL | Shared session / 7–10 | Original unavailable → Read standalone or ask for context | No queued turn |
| KG8XPQ | Out · KG8XPQ → ALL | Shared session / 1–10 | Card exchanged → Listen for the next turn | No queued turn |

### 11. WA4XAB → ALL · image

Close view of N12 brass pointer, screw head at the right.

**by-value PNG study image** · 1063 SCRIBE B · 1183 logical link B · HF250 normal 186.16 s / HF250 flutter 506.24 s · ID 39 s.

Public comment · none. References · quote #2 (c1faffc0). Choose the pictured detail and review its channel cost. Select #2 (quote), by WA4XAB.

Queued +2,385.846 s. First attempt after **86.154 s**; successful start after 86.154 s. 2026-06-27T16:41:12.000Z to 2026-06-27T16:55:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,442.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–11 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–11 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–11 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–11 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–11 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–11 | Photo received → Inspect the cited item | No queued turn |
| KF6XMN | In · WA4XAB → ALL | Shared session / 7–11 | Original unavailable → Read standalone or ask for context | No queued turn |
| KG8XPQ | In · WA4XAB → ALL | Shared session / 1–11 | Photo received → Inspect the cited item | No queued turn |

### 12. KB7XFG → ALL · chat line

The gray card photo also shows the screw at the right.

**directed text** · 68 SCRIBE B · 80 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · quote #4 (ca2225c1). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +3,304.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T16:55:52.000Z to 2026-06-27T16:56:15.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,342.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 7–12 | Original unavailable → Read standalone or ask for context | No queued turn |
| KG8XPQ | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |

### 13. KD5XHJ → ALL · card

North N12 remains on display.

**classic-l (1)** · 70 SCRIBE B · 82 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · Photo retained as inventory evidence. References · quote #11 (0bb127c9). Choose the card and its cited item. Select #11 (quote), by WA4XAB.

Queued +3,375.366 s. First attempt after **66.634 s**; successful start after 66.634 s. 2026-06-27T16:57:22.000Z to 2026-06-27T16:57:44.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,432.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–13 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–13 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–13 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–13 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–13 | Card exchanged → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–13 | Card exchanged → Inspect the cited item | No queued turn |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 7–13 | Card exchanged → Inspect the cited item | No queued turn |
| KG8XPQ | In · KD5XHJ → ALL | Shared session / 1–13 | Card exchanged → Inspect the cited item | No queued turn |

### 14. KA0XTT → ALL · chat line

Hold the next photo until packing gives its deadline.

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #12 (2b90019a). Compose the stated turn and verify its addressee and cited evidence. Select #12 (reply), by KB7XFG.

Queued +3,465.126 s. First attempt after **86.874 s**; successful start after 86.874 s. 2026-06-27T16:59:12.000Z to 2026-06-27T16:59:34.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,522.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–14 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | Local draft 16 first in own outbox; await grant, ETA unknown |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 7–14 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | No queued turn |

### 15. KG8XPQ → ALL · chat line

Crate seven must close now. Need the south number read back.

**directed text** · 72 SCRIBE B · 84 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.98 s.

Public comment · none. References · reply #14 (169865d1). State the time-sensitive fact in plain text at the first available turn. Select #14 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +3,574.766 s. First attempt after **317.234 s**; successful start after 317.234 s. 2026-06-27T17:04:52.000Z to 2026-06-27T17:05:15.596Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,882.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KG8XPQ → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KG8XPQ → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KC2XDE | In · KG8XPQ → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | Local draft 16 first in own outbox; await grant, ETA unknown |
| KB7XFG | In · KG8XPQ → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | In · KG8XPQ → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KE3XKL | In · KG8XPQ → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KF6XMN | In · KG8XPQ → ALL | Shared session / 7–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KG8XPQ | Out · KG8XPQ → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 16. KC2XDE → ALL · chat line

South S12, steel pointer. Crate seven for the south case.

**directed text** · 72 SCRIBE B · 84 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · quote #3 (e5c0e411). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +3,465.126 s. First attempt after **516.874 s**; successful start after 516.874 s. 2026-06-27T17:06:22.000Z to 2026-06-27T17:06:44.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,972.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–16 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KC2XDE → ALL | Shared session / 7–16 | Original unavailable → Read standalone or ask for context | No queued turn |
| KG8XPQ | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Inspect the cited item | No queued turn |

### 17. KG8XPQ → ALL · roger

S12 in crate seven, checked against the south card.

**directed text** · 71 SCRIBE B · 83 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.98 s.

Public comment · none. References · ack #16 (64655eec). Read back only the fact actually copied. Select #16 (ack), by KC2XDE.

Queued +4,005.006 s. First attempt after **86.994 s**; successful start after 86.994 s. 2026-06-27T17:08:12.000Z to 2026-06-27T17:08:35.596Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,062.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KG8XPQ → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KG8XPQ → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KG8XPQ → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KG8XPQ → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KG8XPQ → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KG8XPQ → ALL | Shared session / 1–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KG8XPQ → ALL | Shared session / 7–17 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KG8XPQ | Out · KG8XPQ → ALL | Shared session / 1–17 | Copy acknowledged → Listen for the next turn | No queued turn |

### 18. KE3XKL → ALL · card

Door entry: crate seven left the packing table.

**classic-l (1)** · 58 SCRIBE B · 70 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · quote #17 (fa5174fd). Choose the card and its cited item. Select #17 (quote), by KG8XPQ.

Queued +4,115.846 s. First attempt after **46.154 s**; successful start after 46.154 s. 2026-06-27T17:09:22.000Z to 2026-06-27T17:09:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,152.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–18 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–18 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–18 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–18 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–18 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–18 | Card exchanged → Listen for the next turn | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 7–18 | Card exchanged → Inspect the cited item | No queued turn |
| KG8XPQ | In · KE3XKL → ALL | Shared session / 1–18 | Card exchanged → Inspect the cited item | No queued turn |

### 19. KF6XMN → ALL · chat line

Does the door entry say delivered to the display room?

**directed text** · 68 SCRIBE B · 80 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · quote #18 (7965a009). Compose the stated turn and verify its addressee and cited evidence. Select #18 (quote), by KE3XKL.

Queued +4,184.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T17:10:52.000Z to 2026-06-27T17:11:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,242.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 7–19 | Conversation → Listen for the next turn | No queued turn |
| KG8XPQ | In · KF6XMN → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |

### 20. KE3XKL → ALL · chat line

No. Only observed it leaving the packing table.

**directed text** · 64 SCRIBE B · 76 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #19 (f2faa149). Compose the stated turn and verify its addressee and cited evidence. Select #19 (reply), by KF6XMN.

Queued +4,274.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T17:12:42.000Z to 2026-06-27T17:13:04.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,332.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–20 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–20 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–20 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–20 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–20 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–20 | Conversation → Listen for the next turn | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 7–20 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KE3XKL → ALL | Shared session / 1–20 | Conversation → Hold a reply for a grant | No queued turn |

### 21. KA0XTT → ALL · chat line

South packed, north still on display. Delivery remains open.

**directed text** · 71 SCRIBE B · 83 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #18 (7965a009). Compose the stated turn and verify its addressee and cited evidence. Select #18 (quote), by KE3XKL.

Queued +4,384.886 s. First attempt after **47.114 s**; successful start after 47.114 s. 2026-06-27T17:13:52.000Z to 2026-06-27T17:14:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,422.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 7–21 | Conversation → Inspect the cited item | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |

### 22. KA0XTT → ALL · 73

Inventory net closed. Keep the two case numbers distinct.

**73-closing (51)** · 55 SCRIBE B · 67 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #21 (aa5bed2f). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by KA0XTT.

Queued +4,454.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T17:15:22.000Z to 2026-06-27T17:15:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,512.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 7–22 | Closed → Open the local record | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 3 | 441.712 | 906.86 | 946.33 | 2,246.614 |
| WA4XAB | 2 | 578.652 | 259.376 | 1,593.814 | 2,110.674 |
| KC2XDE | 3 | 465.554 | 86.538 | 1,766.652 | 2,222.772 |
| KB7XFG | 2 | 716.14 | 346.74 | 1,506.45 | 1,973.186 |
| KD5XHJ | 3 | 148.266 | 68.628 | 1,784.562 | 2,540.06 |
| KE3XKL | 3 | 148.146 | 67.908 | 1,785.282 | 2,540.18 |
| KF6XMN | 2 | 119.484 | 45.272 | 970.412 | 3,407.348 |
| KG8XPQ | 3 | 364.53 | 77.718 | 1,775.472 | 2,323.796 |

## Local record

- After #10, KG8XPQ records inventory at 2026-06-27T16:39:45.596Z. Reserve empty crate seven; packing is pending.
- After #13, KD5XHJ records inventory at 2026-06-27T16:57:44.876Z. Keep N12 on display with its brass-pointer photograph.
- After #15, KA0XTT records observation at 2026-06-27T17:05:15.596Z. Crate seven must close now. Need the south number read back.
- After #17, KC2XDE, KG8XPQ records custody at 2026-06-27T17:08:35.596Z. Record S12 packed in crate seven.
- After #18, KE3XKL records traffic at 2026-06-27T17:09:44.636Z. Record only departure from the packing table.
- After #22, KA0XTT records session at 2026-06-27T17:15:44.516Z. Inventory net closed. Keep the two case numbers distinct.

Owner-only note after #22 (KA0XTT) · Check the north pointer when the gallery reopens.

[ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures) · [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
