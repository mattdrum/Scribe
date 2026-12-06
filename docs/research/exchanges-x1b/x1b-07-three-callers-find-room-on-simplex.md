# X1b-07 · Three callers find room on simplex

A hill station and a portable share a busy simplex channel. Nobody controls it. Named handoffs and a listening pause settle two competing callers.

2 m · A1 QPSK · +10 dB (demodulated FM audio reference) · drift 0.62 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (First caller) · WA4XAB (Hill listener) · KC2XDE (Club desk) · KB7XFG (Portable photographer) · KD5XHJ (Joining driver) · KE3XKL (Valley listener)

[Channel skim](index.html#x1b-07) · [Machine-readable trace](x1b-07-three-callers-find-room-on-simplex.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KD5XHJ starts monitoring on step 6.

Each sender listens, waits for a gap and voluntarily passes the turn. A named handoff invites the next caller. Each station can see only its own outbox. Backoff offers an estimate once the channel clears; no station can grant, recall or close the frequency.

Time-sensitive turn **#13** from KD5XHJ overtakes the routine draft for **#16**. The held author keeps its text and reference while waiting. The new listener KD5XHJ begins at #6. Two calls overlap on simplex. Neither hears a successful peer receipt during its own failed attempt.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 259.706 s | 135.706 s | 52.3% | 4.75 / 6.75 s | 1 / 2 | 0 / 2 |

The largest photo, #4, is 1,518 SCRIBE B. It occupies 12.579 lane-seconds including IDs on the successful pass. The longest continuous block is 12.579 s. First DATA to final ID spans 12.579 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 76.529 | KD5XHJ | join | Start receiving with an empty local history. |
| 137.757 | WA4XAB | hold | West view of the bend from the hill side. (working copy) |
| 146.601 | WA4XAB | yield | Leave a clear opportunity before the held routine entry. |
| 146.701 | KC2XDE | queue secondary draft | Second copy of Portable view from the low wall, looking toward the hill. |
| 147.801 | KC2XDE | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 155.055 | WA4XAB | resume contention | Return the held entry to consideration; it still needs a new turn. |
| 160.42 | WA4XAB | edit queued draft | West view of the bend from the hill side. |
| 259.706 | KA0XTT | clear frequency | End local traffic handling after the public close. |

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

### 10. KE3XKL → ALL · report

Minus five on the clear syllables, deep flutter otherwise.

**signal-report (47)** · 54 SCRIBE B · 66 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · reply #9 (3799068f). Compose the stated turn and verify its addressee and cited evidence. Select #9 (reply), by KA0XTT.

Queued +114.449 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:02:00.199Z to 2026-06-27T16:02:05.413Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +120.199 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–10 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–10 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–10 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–10 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 6–10 | Conversation → Listen before answering | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 1–10 | Conversation → Listen for the next turn | No queued turn |

### 11. WA4XAB → ALL · chat line

Turnout marker is west of the bend on my map.

**directed text** · 64 SCRIBE B · 76 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #8 (045cf555). Compose the stated turn and verify its addressee and cited evidence. Select #8 (quote), by KC2XDE.

Queued +125.663 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:12.413Z to 2026-06-27T16:02:17.507Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +132.413 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 6–11 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |

### 12. KA0XTT → ALL · chat line

I will pause the picture exchange for any short-time caller.

**directed text** · 70 SCRIBE B · 82 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #11 (49653263). Compose the stated turn and verify its addressee and cited evidence. Select #11 (reply), by WA4XAB.

Queued +137.757 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:02:21.507Z to 2026-06-27T16:02:26.601Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +141.507 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen before answering | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 6–12 | Conversation → Listen before answering | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen before answering | No queued turn |

### 13. KD5XHJ → ALL · chat line

Leaving the turnout shortly. The bend is open to pedestrians today.

**directed text** · 73 SCRIBE B · 85 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · reply #12 (1184ea2b). State the time-sensitive fact in plain text at the first available turn. Select #12 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +146.851 s. First attempt after **2.75 s**; successful start after 2.75 s. 2026-06-27T16:02:29.601Z to 2026-06-27T16:02:35.055Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +149.601 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 6–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 14. KC2XDE → ALL · roger

Turnout note copied as an observation for today only.

**directed text** · 68 SCRIBE B · 80 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · ack #13 (e7746834). Read back only the fact actually copied. Select #13 (ack), by KD5XHJ.

Queued +155.305 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:02:41.055Z to 2026-06-27T16:02:46.389Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +161.055 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–14 | Copy acknowledged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 6–14 | Copy acknowledged → Listen before answering | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | No queued turn |

### 15. KB7XFG → ALL · card

Wall view for the club album.

**classic-l (1)** · 61 SCRIBE B · 73 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · Afternoon light. References · quote #4 (8277bef0). Choose the card and its cited item. Select #4 (quote), by KB7XFG.

Queued +166.639 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:53.389Z to 2026-06-27T16:02:59.083Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +173.389 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–15 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–15 | Card exchanged → Inspect the cited item | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–15 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–15 | Card exchanged → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 6–15 | Original unavailable → Read standalone or ask for context | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 1–15 | Card exchanged → Inspect the cited item | No queued turn |

### 16. WA4XAB → ALL · image

West view of the bend from the hill side.

**by-value PNG study image** · 1508 SCRIBE B · 1520 logical link B · A1 QPSK 8.079 s / A1 8PSK 4.445 s · ID 3.9 s.

Public comment · none. References · quote #8 (045cf555). Choose the pictured detail and review its channel cost. Select #8 (quote), by KC2XDE. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +137.757 s. First attempt after **45.326 s**; successful start after 45.326 s. 2026-06-27T16:03:03.083Z to 2026-06-27T16:03:15.062Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +183.083 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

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

Public comment · none. References · quote #15 (c3e2454a). Compose the stated turn and verify its addressee and cited evidence. Select #15 (quote), by KB7XFG.

Queued +195.312 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:03:20.062Z to 2026-06-27T16:03:25.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +200.062 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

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

Queued +206.006 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:03:31.756Z to 2026-06-27T16:03:36.850Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +211.756 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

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

Queued +217.1 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:03:43.850Z to 2026-06-27T16:03:49.064Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +223.85 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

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

Public comment · none. References · reply #14 (04aa3605). Compose the stated turn and verify its addressee and cited evidence. Select #14 (reply), by KC2XDE.

Queued +229.314 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:03:53.064Z to 2026-06-27T16:03:58.518Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +233.064 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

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

Queued +238.768 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:04:03.518Z to 2026-06-27T16:04:08.612Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +243.518 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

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

Queued +248.862 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:04:14.612Z to 2026-06-27T16:04:19.706Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +254.612 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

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
| KA0XTT | 5 | 19.75 | 25.47 | 110.236 | 99.25 |
| WA4XAB | 5 | 45.75 | 37.449 | 98.257 | 73.25 |
| KC2XDE | 3 | 24.25 | 21.91 | 113.796 | 96.75 |
| KB7XFG | 3 | 12.25 | 23.967 | 111.739 | 108.75 |
| KD5XHJ | 3 | 10.25 | 16.362 | 80.815 | 149.279 |
| KE3XKL | 3 | 15.25 | 15.642 | 120.064 | 105.75 |

## Local record

- After #8, KC2XDE records map at 2026-06-27T16:01:44.105Z. File the local A4 turnout sketch.
- After #10, KE3XKL records measurement at 2026-06-27T16:02:05.413Z. File the valley observation with the noted flutter.
- After #13, KA0XTT records observation at 2026-06-27T16:02:35.055Z. Leaving the turnout shortly. The bend is open to pedestrians today.
- After #14, KC2XDE records observation at 2026-06-27T16:02:46.389Z. Record the pedestrian observation with its date only.
- After #22, KA0XTT records session at 2026-06-27T16:04:19.706Z. Nothing further here. Frequency open.

Owner-only note after #22 (KA0XTT) · Try the valley path again next weekend.

[JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
