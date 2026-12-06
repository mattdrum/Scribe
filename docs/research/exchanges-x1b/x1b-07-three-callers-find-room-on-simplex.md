# X1b-07 · Three callers find room on simplex

A hill station and a portable share a busy simplex channel. Nobody controls it. Named handoffs and a listening pause settle two competing callers.

2 m · A1 QPSK · +10 dB (demodulated FM audio reference) · drift 0.62 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (First caller) · WA4XAB (Hill listener) · KC2XDE (Club desk) · KB7XFG (Portable photographer) · KD5XHJ (Joining driver) · KE3XKL (Valley listener)

[Channel skim](index.html#x1b-07) · [Machine-readable trace](x1b-07-three-callers-find-room-on-simplex.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KD5XHJ starts monitoring on step 6.

Each sender listens, waits for a gap and voluntarily passes the turn. A named handoff invites the next caller. Each station can see only its own outbox. Backoff offers an estimate once the channel clears; no station can grant, recall or close the frequency.

Time-sensitive turn **#14** from KD5XHJ overtakes the routine draft for **#16**. The held author keeps its text and reference while waiting. The new listener KD5XHJ begins at #6. Two calls overlap on simplex. Neither hears a successful peer receipt during its own failed attempt.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 258.706 s | 135.706 s | 52.5% | 4.75 / 6.75 s | 1 / 2 | 0 / 2 |

The largest photo, #4, is 1,518 SCRIBE B. It occupies 12.579 lane-seconds including IDs on the successful pass. The longest continuous block is 12.579 s. First DATA to final ID spans 12.579 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 76.529 | KD5XHJ | join | Start receiving with an empty local history. |
| 147.451 | WA4XAB | hold | West view of the bend from the hill side. (working copy) |
| 157.295 | WA4XAB | yield | Leave a clear opportunity before the held routine entry. |
| 157.395 | KC2XDE | queue secondary draft | Second copy of Portable view from the low wall, looking toward the hill. |
| 158.495 | KC2XDE | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 164.767 | WA4XAB | edit queued draft | West view of the bend from the hill side. |
| 165.749 | WA4XAB | resume contention | Return the held entry to consideration; it still needs a new turn. |
| 258.706 | KA0XTT | clear frequency | End local traffic handling after the public close. |

## Traffic in order

### 1. KA0XTT → ALL · CQ

Anyone nearby copying the hill path this afternoon?

**cq (40)** · 42 SCRIBE B · 54 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · —. Compose the stated turn and verify its addressee and cited evidence.

Queued +0.25 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:00:05.000Z to 2026-06-27T16:00:10.094Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +5 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1 | Conversation → Listen before answering | No queued turn |

### 2. WA4XAB → ALL · report

Readable at the hill turnout. Anyone in the valley?

**signal-report (47)** · 51 SCRIBE B · 63 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #1 (f98047b2). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +10.344 s. First attempt after **1.75 s**; successful start after 16.084 s. 2026-06-27T16:00:26.428Z to 2026-06-27T16:00:31.522Z. Retries 1.

At submit: own position 1, shared position and ETA unknown. At +26.428 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Listen before answering | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Listen before answering | Local draft 3 first in own outbox; listen/back off, ETA unknown |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Listen before answering | No queued turn |

### 3. KC2XDE → ALL · chat line

Club desk has a route sketch if there is a gap.

**directed text** · 69 SCRIBE B · 81 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · reply #1 (f98047b2). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +10.344 s. First attempt after **1.75 s**; successful start after 28.178 s. 2026-06-27T16:00:38.522Z to 2026-06-27T16:00:43.856Z. Retries 1.

At submit: own position 1, shared position and ETA unknown. At +38.522 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Listen before answering | No queued turn |

### 4. KB7XFG → ALL · image

Portable view from the low wall, looking toward the hill.

**by-value PNG study image** · 1518 SCRIBE B · 1530 logical link B · A1 QPSK 8.079 s / A1 8PSK 4.445 s · ID 4.5 s.

Public comment · none. References · reply #2 (8f0c5526). Choose the pictured detail and review its channel cost. Select #2 (reply), by WA4XAB.

Queued +44.106 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:00:47.856Z to 2026-06-27T16:01:00.435Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +47.856 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |

### 5. WA4XAB → ALL · chat line

Low wall copied; it blocks the lower half of the sign.

**directed text** · 66 SCRIBE B · 78 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #4 (8277bef0). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +60.685 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:01:05.435Z to 2026-06-27T16:01:10.529Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +65.435 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |

### 6. KE3XKL → ALL · chat line

Valley listener here. I lost the first part of the hill report.

**directed text** · 69 SCRIBE B · 81 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · reply #2 (8f0c5526). Compose the stated turn and verify its addressee and cited evidence. Select #2 (reply), by WA4XAB.

Queued +70.779 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:01:16.529Z to 2026-06-27T16:01:21.743Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +76.529 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 6 | Original unavailable → Read standalone or ask for context | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen for the next turn | No queued turn |

### 7. KD5XHJ → ALL · chat line

Just parked and joined. Which station has the route sketch?

**directed text** · 70 SCRIBE B · 82 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · reply #6 (3469ff67). Compose the stated turn and verify its addressee and cited evidence. Select #6 (reply), by KE3XKL.

Queued +81.993 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:01:28.743Z to 2026-06-27T16:01:34.197Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +88.743 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 6–7 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Listen before answering | No queued turn |

### 8. KC2XDE → ALL · image

Sketch marks the turnout at A4.

**by-value exercise grid and marker** · 154 SCRIBE B · 166 logical link B · A1 QPSK 1.768 s / A1 8PSK 1.385 s · ID 4.14 s.

Public comment · none. References · reply #7 (bb8bea27). Check cell and label against the prior report. Select #7 (reply), by KD5XHJ.

Queued +94.447 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:01:38.197Z to 2026-06-27T16:01:44.105Z. Retries 0.

Map marker · A4 turnout

At submit: own position 1, shared position and ETA unknown. At +98.197 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–8 | Marker shared → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–8 | Marker shared → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–8 | Marker shared → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–8 | Marker shared → Listen before answering | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 6–8 | Marker shared → Listen before answering | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–8 | Marker shared → Listen before answering | No queued turn |

### 9. KA0XTT → ALL · chat line

Route received. Valley, your turn after the portable.

**directed text** · 67 SCRIBE B · 79 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #8 (045cf555). Compose the stated turn and verify its addressee and cited evidence. Select #8 (reply), by KC2XDE.

Queued +104.355 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:01:49.105Z to 2026-06-27T16:01:54.199Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +109.105 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 6–9 | Conversation → Listen before answering | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen before answering | No queued turn |

### 10. KB7XFG → ALL · card

Wall view for the club album.

**classic-l (1)** · 61 SCRIBE B · 73 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · Afternoon light. References · quote #4 (8277bef0). Choose the card and its cited item. Select #4 (quote), by KB7XFG.

Queued +114.449 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:02:00.199Z to 2026-06-27T16:02:05.893Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +120.199 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–10 | Card exchanged → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 6–10 | Original unavailable → Read standalone or ask for context | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–10 | Card exchanged → Inspect the cited item | No queued turn |

### 11. KE3XKL → ALL · report

Minus five on the clear syllables, deep flutter otherwise.

**signal-report (47)** · 54 SCRIBE B · 66 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · reply #9 (3799068f). Compose the stated turn and verify its addressee and cited evidence. Select #9 (reply), by KA0XTT.

Queued +126.143 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:12.893Z to 2026-06-27T16:02:18.107Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +132.893 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 6–11 | Conversation → Listen before answering | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |

### 12. WA4XAB → ALL · chat line

Turnout marker is west of the bend on my map.

**directed text** · 64 SCRIBE B · 76 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #8 (045cf555). Compose the stated turn and verify its addressee and cited evidence. Select #8 (quote), by KC2XDE.

Queued +138.357 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:02:22.107Z to 2026-06-27T16:02:27.201Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +142.107 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 6–12 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |

### 13. KA0XTT → ALL · chat line

I will pause the picture exchange for any short-time caller.

**directed text** · 70 SCRIBE B · 82 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #12 (49653263). Compose the stated turn and verify its addressee and cited evidence. Select #12 (reply), by WA4XAB.

Queued +147.451 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:02:32.201Z to 2026-06-27T16:02:37.295Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +152.201 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen before answering | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 6–13 | Conversation → Listen before answering | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen before answering | No queued turn |

### 14. KD5XHJ → ALL · chat line

Leaving the turnout shortly. The bend is open to pedestrians today.

**directed text** · 73 SCRIBE B · 85 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · reply #13 (1184ea2b). State the time-sensitive fact in plain text at the first available turn. Select #13 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +157.545 s. First attempt after **2.75 s**; successful start after 2.75 s. 2026-06-27T16:02:40.295Z to 2026-06-27T16:02:45.749Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +160.295 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 6–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 15. KC2XDE → ALL · roger

Turnout note copied as an observation for today only.

**directed text** · 68 SCRIBE B · 80 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · ack #14 (e7746834). Read back only the fact actually copied. Select #14 (ack), by KD5XHJ.

Queued +165.999 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:52.749Z to 2026-06-27T16:02:58.083Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +172.749 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen before answering | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen before answering | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 6–15 | Copy acknowledged → Listen before answering | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen before answering | No queued turn |

### 16. WA4XAB → ALL · image

West view of the bend from the hill side.

**by-value PNG study image** · 1508 SCRIBE B · 1520 logical link B · A1 QPSK 8.079 s / A1 8PSK 4.445 s · ID 3.9 s.

Public comment · none. References · quote #8 (045cf555). Choose the pictured detail and review its channel cost. Select #8 (quote), by KC2XDE. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +147.451 s. First attempt after **34.632 s**; successful start after 34.632 s. 2026-06-27T16:03:02.083Z to 2026-06-27T16:03:14.062Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +182.083 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–16 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 6–16 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |

### 17. KB7XFG → ALL · chat line

Which way is north on the wall picture?

**directed text** · 63 SCRIBE B · 75 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · quote #10 (c3e2454a). Compose the stated turn and verify its addressee and cited evidence. Select #10 (quote), by KB7XFG.

Queued +194.312 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:03:19.062Z to 2026-06-27T16:03:24.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +199.062 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–17 | Conversation → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 6–17 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |

### 18. KA0XTT → ALL · chat line

North is up on the sketch, left on the wall view.

**directed text** · 65 SCRIBE B · 77 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #8 (045cf555). Compose the stated turn and verify its addressee and cited evidence. Select #8 (quote), by KC2XDE.

Queued +205.006 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:03:30.756Z to 2026-06-27T16:03:35.850Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +210.756 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–18 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 6–18 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |

### 19. KE3XKL → ALL · card

Filed hill and valley readings under separate headings.

**classic-l (1)** · 59 SCRIBE B · 71 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · quote #16 (ae9263cc). Choose the card and its cited item. Select #16 (quote), by WA4XAB.

Queued +216.1 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:03:42.850Z to 2026-06-27T16:03:48.064Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +222.85 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 6–19 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–19 | Card exchanged → Listen for the next turn | No queued turn |

### 20. KD5XHJ → ALL · 73

Thanks for the gap. Clear of the channel.

**73-closing (51)** · 46 SCRIBE B · 58 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · reply #15 (04aa3605). Compose the stated turn and verify its addressee and cited evidence. Select #15 (reply), by KC2XDE.

Queued +228.314 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:03:52.064Z to 2026-06-27T16:03:57.518Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +232.064 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–20 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–20 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–20 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–20 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 6–20 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–20 | Conversation → Listen before answering | No queued turn |

### 21. WA4XAB → ALL · chat line

Anyone else before we clear the hill group?

**directed text** · 64 SCRIBE B · 76 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #19 (52e10177). Compose the stated turn and verify its addressee and cited evidence. Select #19 (reply), by KE3XKL.

Queued +237.768 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:04:02.518Z to 2026-06-27T16:04:07.612Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +242.518 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 6–21 | Conversation → Listen before answering | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |

### 22. KA0XTT → ALL · 73

Nothing further here. Frequency open.

**73-closing (51)** · 44 SCRIBE B · 56 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #21 (1aa1d540). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by WA4XAB.

Queued +247.862 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:04:13.612Z to 2026-06-27T16:04:18.706Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +253.612 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 6–22 | Closed → Open the local record | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 5 | 20.75 | 25.47 | 110.236 | 97.25 |
| WA4XAB | 5 | 37.75 | 37.449 | 98.257 | 80.25 |
| KC2XDE | 3 | 25.25 | 21.91 | 113.796 | 94.75 |
| KB7XFG | 3 | 11.25 | 23.967 | 111.739 | 108.75 |
| KD5XHJ | 3 | 10.25 | 16.362 | 80.815 | 148.279 |
| KE3XKL | 3 | 16.25 | 15.642 | 120.064 | 103.75 |

## Local record

- After #8, KC2XDE records map at 2026-06-27T16:01:44.105Z. File the local A4 turnout sketch.
- After #11, KE3XKL records measurement at 2026-06-27T16:02:18.107Z. File the valley observation with the noted flutter.
- After #14, KA0XTT records observation at 2026-06-27T16:02:45.749Z. Leaving the turnout shortly. The bend is open to pedestrians today.
- After #15, KC2XDE records observation at 2026-06-27T16:02:58.083Z. Record the pedestrian observation with its date only.
- After #22, KA0XTT records session at 2026-06-27T16:04:18.706Z. Nothing further here. Frequency open.

Owner-only note after #22 (KA0XTT) · Try the valley path again next weekend.

[JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
