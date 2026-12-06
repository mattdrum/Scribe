# X1b-09 · Rain gauges at seven sites

A weather exercise compares manual gauge readings and sight lines. A short-lived observation takes precedence over instrument photos.

80 m · HF250 normal · -4 dB (2500 Hz reference) · drift 0.74 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Weather chair) · WA4XAB (Orchard) · KC2XDE (School garden) · KB7XFG (Mill roof) · KD5XHJ (Ridge shelter) · KE3XKL (Creek gate) · KF6XMN (Club hall) · KG8XPQ (New recorder) · KI1XRS (Alternate chair) · KJ9XUV (South plot)

[Channel skim](index.html#x1b-09) · [Machine-readable trace](x1b-09-rain-gauges-at-seven-sites.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KG8XPQ starts monitoring on step 7.

An admitted member may send DATA only in a current generation’s named row. The controller polls, defers routine traffic, recalls it for a fresh grant, and closes intake. Broad-window hand-raises request admission. A decoded beacon makes the next assigned row count down locally.

Time-sensitive turn **#13** from KD5XHJ overtakes the routine draft for **#16**. The held author keeps its text and reference while waiting. The new listener KG8XPQ begins at #7. Ten desks report at different observation times. Keep hail estimates distinct from measured precipitation.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 4,384.516 s | 1,831.326 s | 41.8% | 67.174 / 381.75 s | 1 / 2 | 2 / 0 |

The largest photo, #4, is 1,310 SCRIBE B. It occupies 277.392 lane-seconds including IDs on the successful pass. The longest continuous block is 23.116 s. First DATA to final ID spans 1,033.116 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 1,932 | KG8XPQ | join | Start receiving with an empty local history. |
| 2,294.766 | KB7XFG | hold | Mill scale crop with the lower curve in focus. (working copy) |
| 2,384.516 | KA0XTT | defer routine | Open the advertised request window; keep routine turns pending. |
| 2,384.616 | WA4XAB | queue secondary draft | Second copy of Mill roof tube beside its vertical scale; read the lower curve. |
| 2,385.716 | WA4XAB | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 2,453.95 | KA0XTT | decode traffic request | KB7XFG requested bulk service. Urgency unknown. |
| 2,461.95 | KA0XTT | decode traffic request | KD5XHJ requested chat service. Urgency unknown. |
| 2,520 | KA0XTT | assign open row | KD5XHJ selected: chat then FIFO at open floor. |
| 2,553.383 | KB7XFG | edit queued draft | Mill scale crop with the lower curve in focus. |
| 2,564.876 | KA0XTT | recall deferred draft | Keep the decoded request pending for the first open row after the response polls. |
| 2,790 | KA0XTT | assign open row | KB7XFG selected: aged pending request at return to floor. |
| 4,384.516 | KA0XTT | close intake | End local traffic handling after the public close. |

### What the chair heard

Two bound stations use the advertised broad window. Each request carries 8 bytes plus 4 assumed framing bytes. The chair learns urgency only after it receives the selected public text.

| Request decoded (+s) | Bound station | Sequence | Heard intent / demand (16 B units) |
|---:|---|---:|---|
| 2,453.95 | KB7XFG | 16 | bulk / 7 |
| 2,461.95 | KD5XHJ | 13 | chat / 6 |

Cycle 28 (+2,520 s) grants KD5XHJ request 13. Eligible requests in service order: [13, 16]. Rule: chat then FIFO at open floor.

Cycle 31 (+2,790 s) grants KB7XFG request 16. Eligible requests in service order: [16]. Rule: aged pending request at return to floor.

## Traffic in order

### 1. KA0XTT → ALL · CQ

EXERCISE weather comparison. Give site, time and measured depth.

**cq-net (45)** · 49 SCRIBE B · 61 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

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
| KF6XMN | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KI1XRS | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |

### 2. WA4XAB → ALL · report

Orchard 1540Z measured 0.30 inch from the tube.

**signal-report (47)** · 53 SCRIBE B · 65 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #1 (f23a9fb0). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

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
| KF6XMN | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KI1XRS | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |

### 3. KC2XDE → ALL · report

School garden 1542Z measured 0.25 inch on the inner scale.

**signal-report (47)** · 57 SCRIBE B · 69 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · reply #1 (f23a9fb0). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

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
| KF6XMN | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KI1XRS | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |

### 4. KB7XFG → ALL · image

Mill roof tube beside its vertical scale; read the lower curve.

**by-value PNG study image** · 1310 SCRIBE B · 1454 logical link B · HF250 normal 223.392 s / HF250 flutter 607.488 s · ID 54 s.

Public comment · none. References · reply #1 (f23a9fb0). Choose the pictured detail and review its channel cost. Select #1 (reply), by KA0XTT.

Queued +605.006 s. First attempt after **46.994 s**; successful start after 46.994 s. 2026-06-27T16:10:52.000Z to 2026-06-27T16:28:05.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +642.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KI1XRS | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |

### 5. KD5XHJ → ALL · report

Ridge shelter 1543Z trace only, no measurable depth.

**signal-report (47)** · 54 SCRIBE B · 66 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · reply #1 (f23a9fb0). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +1,685.366 s. First attempt after **46.634 s**; successful start after 46.634 s. 2026-06-27T16:28:52.000Z to 2026-06-27T16:29:14.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,722.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KI1XRS | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |

### 6. KE3XKL → ALL · report

Creek gate 1544Z measured 0.35 inch. Tube on level board.

**signal-report (47)** · 59 SCRIBE B · 71 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #1 (f23a9fb0). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +1,755.126 s. First attempt after **66.874 s**; successful start after 66.874 s. 2026-06-27T16:30:22.000Z to 2026-06-27T16:30:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,812.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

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
| KI1XRS | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |

### 7. KF6XMN → ALL · report

Club hall 1544Z measured 0.20 inch.

**signal-report (47)** · 49 SCRIBE B · 61 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #1 (f23a9fb0). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +1,844.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T16:32:12.000Z to 2026-06-27T16:32:34.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,902.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 1–7 | Conversation → Listen for the next turn | No queued turn |
| KG8XPQ | In · KF6XMN → ALL | Shared session / 7 | Original unavailable → Read standalone or ask for context | No queued turn |
| KI1XRS | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KF6XMN → ALL | Shared session / 1–7 | Conversation → Hold a reply for a grant | No queued turn |

### 8. KG8XPQ → ALL · chat line

New recorder here. Can I get the reference time for club hall?

**directed text** · 75 SCRIBE B · 87 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.98 s.

Public comment · none. References · reply #7 (6a86777b). Compose the stated turn and verify its addressee and cited evidence. Select #7 (reply), by KF6XMN.

Queued +1,954.886 s. First attempt after **47.114 s**; successful start after 47.114 s. 2026-06-27T16:33:22.000Z to 2026-06-27T16:33:45.596Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,992.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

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
| KI1XRS | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KG8XPQ → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |

### 9. KF6XMN → ALL · chat line

1544Z, measured in inches on a manual gauge.

**directed text** · 67 SCRIBE B · 79 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · quote #7 (6a86777b). Compose the stated turn and verify its addressee and cited evidence. Select #7 (quote), by KF6XMN.

Queued +2,025.846 s. First attempt after **66.154 s**; successful start after 66.154 s. 2026-06-27T16:34:52.000Z to 2026-06-27T16:35:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,082.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KF6XMN → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KF6XMN → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KF6XMN → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KF6XMN → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KF6XMN → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KF6XMN → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | Out · KF6XMN → ALL | Shared session / 1–9 | Conversation → Listen for the next turn | No queued turn |
| KG8XPQ | In · KF6XMN → ALL | Shared session / 7–9 | Conversation → Inspect the cited item | No queued turn |
| KI1XRS | In · KF6XMN → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KJ9XUV | In · KF6XMN → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |

### 10. KI1XRS → ALL · card

Orchard and school entries filed separately.

**classic-l (1)** · 73 SCRIBE B · 85 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · Both sites observed directly. References · quote #2 (2c8b87fe). Choose the card and its cited item. Select #2 (quote), by WA4XAB.

Queued +2,114.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T16:36:42.000Z to 2026-06-27T16:37:04.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,172.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | In · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| KF6XMN | In · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| KG8XPQ | In · KI1XRS → ALL | Shared session / 7–10 | Original unavailable → Read standalone or ask for context | No queued turn |
| KI1XRS | Out · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Listen for the next turn | No queued turn |
| KJ9XUV | In · KI1XRS → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |

### 11. KA0XTT → ALL · chat line

Mill roof, can you resend a closer crop after the short reports?

**directed text** · 72 SCRIBE B · 84 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #4 (02cd4638). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +2,224.886 s. First attempt after **47.114 s**; successful start after 47.114 s. 2026-06-27T16:37:52.000Z to 2026-06-27T16:38:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,262.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 7–11 | Original unavailable → Read standalone or ask for context | No queued turn |
| KI1XRS | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KJ9XUV | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |

### 12. KA0XTT → ALL · chat line

Routine photos hold for the next observation.

**directed text** · 66 SCRIBE B · 78 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #11 (8859227e). Compose the stated turn and verify its addressee and cited evidence. Select #11 (reply), by KA0XTT.

Queued +2,294.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:39:22.000Z to 2026-06-27T16:39:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,352.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | Local draft 16 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 7–12 | Conversation → Hold a reply for a grant | No queued turn |
| KI1XRS | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Hold a reply for a grant | No queued turn |

### 13. KD5XHJ → ALL · chat line

EXERCISE priority: hail reported at ridge shelter, pea size estimated, 1605Z observation.

**directed text** · 94 SCRIBE B · 106 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · reply #12 (3d95f189). State the time-sensitive fact in plain text at the first available turn. Select #12 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +2,384.766 s. First attempt after **157.234 s**; successful start after 157.234 s. 2026-06-27T16:42:22.000Z to 2026-06-27T16:42:44.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,532.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | Local draft 16 first in own outbox; await grant, ETA unknown |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KF6XMN | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KG8XPQ | In · KD5XHJ → ALL | Shared session / 7–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KI1XRS | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KJ9XUV | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 14. KA0XTT → ALL · roger

Ridge shelter, 1605Z, estimated pea size. No ruler measurement.

**directed text** · 77 SCRIBE B · 89 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · ack #13 (a767a8cb). Read back only the fact actually copied. Select #13 (ack), by KD5XHJ.

Queued +2,565.126 s. First attempt after **66.874 s**; successful start after 66.874 s. 2026-06-27T16:43:52.000Z to 2026-06-27T16:44:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,622.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Hold a reply for a grant | Local draft 16 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 7–14 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KI1XRS | In · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KA0XTT → ALL | Shared session / 1–14 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 15. KJ9XUV → ALL · report

South plot at 1545Z, 0.28 inch using the spare gauge.

**signal-report (47)** · 56 SCRIBE B · 68 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.86 s.

Public comment · none. References · reply #1 (f23a9fb0). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +2,654.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:45:42.000Z to 2026-06-27T16:46:05.476Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,712.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | Local draft 16 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KJ9XUV → ALL | Shared session / 7–15 | Original unavailable → Read standalone or ask for context | No queued turn |
| KI1XRS | In · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | Out · KJ9XUV → ALL | Shared session / 1–15 | Conversation → Listen for the next turn | No queued turn |

### 16. KB7XFG → ALL · image

Mill scale crop with the lower curve in focus.

**by-value PNG study image** · 1245 SCRIBE B · 1389 logical link B · HF250 normal 223.392 s / HF250 flutter 607.488 s · ID 54 s.

Public comment · none. References · quote #4 (02cd4638). Choose the pictured detail and review its channel cost. Select #4 (quote), by KB7XFG. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +2,294.766 s. First attempt after **517.234 s**; successful start after 517.234 s. 2026-06-27T16:46:52.000Z to 2026-06-27T17:04:05.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,802.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–16 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KG8XPQ | In · KB7XFG → ALL | Shared session / 7–16 | Original unavailable → Read standalone or ask for context | No queued turn |
| KI1XRS | In · KB7XFG → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KJ9XUV | In · KB7XFG → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |

### 17. KE3XKL → ALL · chat line

Does the scale read tenths or hundredths on that insert?

**directed text** · 72 SCRIBE B · 84 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · quote #16 (9b87b1a2). Compose the stated turn and verify its addressee and cited evidence. Select #16 (quote), by KB7XFG.

Queued +3,845.366 s. First attempt after **46.634 s**; successful start after 46.634 s. 2026-06-27T17:04:52.000Z to 2026-06-27T17:05:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,882.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–17 | Conversation → Listen for the next turn | No queued turn |
| KF6XMN | In · KE3XKL → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KG8XPQ | In · KE3XKL → ALL | Shared session / 7–17 | Conversation → Inspect the cited item | No queued turn |
| KI1XRS | In · KE3XKL → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KJ9XUV | In · KE3XKL → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |

### 18. KB7XFG → ALL · chat line

Hundredths on the inner tube. Outer scale is only for overflow.

**directed text** · 75 SCRIBE B · 87 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · reply #17 (9ffeeb8c). Compose the stated turn and verify its addressee and cited evidence. Select #17 (reply), by KE3XKL.

Queued +3,914.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T17:06:22.000Z to 2026-06-27T17:06:45.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,972.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–18 | Conversation → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KF6XMN | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KG8XPQ | In · KB7XFG → ALL | Shared session / 7–18 | Conversation → Hold a reply for a grant | No queued turn |
| KI1XRS | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |
| KJ9XUV | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Hold a reply for a grant | No queued turn |

### 19. KI1XRS → ALL · chat line

New weather entry recorded apart from ridge rainfall.

**directed text** · 68 SCRIBE B · 80 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · quote #13 (a767a8cb). Compose the stated turn and verify its addressee and cited evidence. Select #13 (quote), by KD5XHJ.

Queued +4,005.366 s. First attempt after **86.634 s**; successful start after 86.634 s. 2026-06-27T17:08:12.000Z to 2026-06-27T17:08:34.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,062.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KI1XRS → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KI1XRS → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KI1XRS → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KI1XRS → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KI1XRS → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KI1XRS → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KI1XRS → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KG8XPQ | In · KI1XRS → ALL | Shared session / 7–19 | Conversation → Inspect the cited item | No queued turn |
| KI1XRS | Out · KI1XRS → ALL | Shared session / 1–19 | Conversation → Listen for the next turn | No queued turn |
| KJ9XUV | In · KI1XRS → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |

### 20. KG8XPQ → ALL · card

Club hall entry recovered from the read-back.

**classic-l (1)** · 67 SCRIBE B · 79 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.98 s.

Public comment · Attribution retained. References · quote #9 (0fbcd9e2). Choose the card and its cited item. Select #9 (quote), by KF6XMN.

Queued +4,114.886 s. First attempt after **47.114 s**; successful start after 47.114 s. 2026-06-27T17:09:22.000Z to 2026-06-27T17:09:45.596Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,152.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KF6XMN | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KG8XPQ | Out · KG8XPQ → ALL | Shared session / 7–20 | Card exchanged → Listen for the next turn | No queued turn |
| KI1XRS | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KJ9XUV | In · KG8XPQ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |

### 21. KJ9XUV → ALL · chat line

Spare gauge checked alongside the south plot tube.

**directed text** · 72 SCRIBE B · 84 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.86 s.

Public comment · none. References · quote #15 (5ca1c2b3). Compose the stated turn and verify its addressee and cited evidence. Select #15 (quote), by KJ9XUV.

Queued +4,185.846 s. First attempt after **66.154 s**; successful start after 66.154 s. 2026-06-27T17:10:52.000Z to 2026-06-27T17:11:15.476Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,242.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KF6XMN | In · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KG8XPQ | In · KJ9XUV → ALL | Shared session / 7–21 | Conversation → Inspect the cited item | No queued turn |
| KI1XRS | In · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KJ9XUV | Out · KJ9XUV → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |

### 22. KA0XTT → ALL · 73

Exercise weather desk closed. Local measurements remain separate.

**73-closing (51)** · 59 SCRIBE B · 71 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #21 (e7778046). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by KJ9XUV.

Queued +4,275.726 s. First attempt after **86.274 s**; successful start after 86.274 s. 2026-06-27T17:12:42.000Z to 2026-06-27T17:13:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,332.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KF6XMN | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KG8XPQ | In · KA0XTT → ALL | Shared session / 7–22 | Closed → Open the local record | No queued turn |
| KI1XRS | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KJ9XUV | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 4 | 490.614 | 901.752 | 929.574 | 2,058.576 |
| WA4XAB | 1 | 49.862 | 34.216 | 1,797.11 | 2,502.328 |
| KC2XDE | 1 | 69.862 | 34.936 | 1,796.39 | 2,482.328 |
| KB7XFG | 3 | 1,547.146 | 584.35 | 1,246.976 | 1,003.044 |
| KD5XHJ | 2 | 142.652 | 51.962 | 1,779.364 | 2,408.538 |
| KE3XKL | 2 | 78.764 | 45.272 | 1,786.054 | 2,472.426 |
| KF6XMN | 2 | 118.524 | 45.272 | 1,786.054 | 2,432.666 |
| KG8XPQ | 2 | 59.484 | 47.192 | 1,025.724 | 3,250.116 |
| KI1XRS | 2 | 139.004 | 45.272 | 1,786.054 | 2,412.186 |
| KJ9XUV | 2 | 118.644 | 46.952 | 1,784.374 | 2,432.546 |

## Local record

- After #7, KA0XTT, KF6XMN records observation at 2026-06-27T16:32:34.636Z. Club hall measured 0.20 inch at 1544Z.
- After #13, KA0XTT records observation at 2026-06-27T16:42:44.876Z. EXERCISE priority: hail reported at ridge shelter, pea size estimated, 1605Z observation.
- After #13, KA0XTT, KD5XHJ records observation at 2026-06-27T16:42:44.876Z. Keep the estimated hail distinct from the earlier ridge trace.
- After #19, KI1XRS records traffic at 2026-06-27T17:08:34.636Z. Cross-reference the new weather entry without replacing the rainfall record.
- After #20, KG8XPQ records observation at 2026-06-27T17:09:45.596Z. File the club hall read-back with its attributed source.
- After #22, KA0XTT records session at 2026-06-27T17:13:04.516Z. Exercise weather desk closed. Local measurements remain separate.

Owner-only note after #22 (KA0XTT) · Compare my gauge against the spare tube.

[ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures) · [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf) · [NWS spotter reporting guidance, observation time, place and measured or estimated values](https://www.weather.gov/gsp/skywarn) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
