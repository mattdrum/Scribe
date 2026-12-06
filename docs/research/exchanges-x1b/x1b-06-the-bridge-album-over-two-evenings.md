# X1b-06 · The bridge album over two evenings

Two evening sessions compare pictures of a fictional footbridge. The first day's local occurrence is reopened deliberately after a quiet night.

2 m · A1 QPSK · +9 dB (demodulated FM audio reference) · drift 0.56 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Album host) · WA4XAB (East walker) · KC2XDE (West walker) · KB7XFG (Map keeper) · KD5XHJ (Second evening guest)

[Channel skim](index.html#x1b-06) · [Machine-readable trace](x1b-06-the-bridge-album-over-two-evenings.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KD5XHJ starts monitoring on step 13.

Each sender listens, waits for a gap and voluntarily passes the turn. A named handoff invites the next caller. Each station can see only its own outbox. Backoff offers an estimate once the channel clears; no station can grant, recall or close the frequency.

Time-sensitive turn **#14** from KD5XHJ overtakes the routine draft for **#16**. The held author keeps its text and reference while waiting. The new listener KD5XHJ begins at #13. Yesterday’s card is available at the host. The guest joins on day two without the original.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 270.969 s | 147.969 s | 54.6% | 4.75 / 6.75 s | 1 / 2 | 0 / 2 |

The largest photo, #2, is 1,527 SCRIBE B. It occupies 11.979 lane-seconds including IDs on the successful pass. The longest continuous block is 11.979 s. First DATA to final ID spans 11.979 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 86,400 | KA0XTT | resume | Open yesterday’s saved album and select its west-side card. |
| 86,400.25 | WA4XAB | hold | Close view of the notch at C4 in daylight. (working copy) |
| 86,405 | KD5XHJ | join | Start receiving with an empty local history. |
| 86,410.094 | WA4XAB | yield | Leave a clear opportunity before the held routine entry. |
| 86,410.194 | KC2XDE | queue secondary draft | Second copy of East viewpoint at C3. |
| 86,411.294 | KC2XDE | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 86,417.446 | WA4XAB | edit queued draft | Close view of the notch at C4 in daylight. |
| 86,418.548 | WA4XAB | resume contention | Return the held entry to consideration; it still needs a new turn. |
| 86,512.319 | KA0XTT | clear frequency | End local traffic handling after the public close. |

## Traffic in order

### 1. KA0XTT → ALL · CQ

Bridge album, east-bank pictures first this evening.

**cq (40)** · 44 SCRIBE B · 56 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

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

### 2. WA4XAB → ALL · image

East rail and the worn notch on the near post.

**by-value PNG study image** · 1527 SCRIBE B · 1539 logical link B · A1 QPSK 8.079 s / A1 8PSK 4.445 s · ID 3.9 s.

Public comment · none. References · reply #1 (edb5780a). Choose the pictured detail and review its channel cost. Select #1 (reply), by KA0XTT.

Queued +10.344 s. First attempt after **1.75 s**; successful start after 22.729 s. 2026-06-27T16:00:33.073Z to 2026-06-27T16:00:45.052Z. Retries 1.

At submit: own position 1, shared position and ETA unknown. At +33.073 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | Local draft 3 first in own outbox; listen/back off, ETA unknown |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 3. KC2XDE → ALL · image

West rail with a plank laid above the notch.

**by-value PNG study image** · 1026 SCRIBE B · 1038 logical link B · A1 QPSK 5.784 s / A1 8PSK 3.298 s · ID 4.14 s.

Public comment · none. References · reply #1 (edb5780a). Choose the pictured detail and review its channel cost. Select #1 (reply), by KA0XTT.

Queued +10.344 s. First attempt after **1.75 s**; successful start after 41.708 s. 2026-06-27T16:00:52.052Z to 2026-06-27T16:01:01.976Z. Retries 1.

At submit: own position 1, shared position and ETA unknown. At +52.052 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Photo received → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Photo received → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Photo sent → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Photo received → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 4. KB7XFG → ALL · image

East viewpoint at C3.

**by-value exercise grid and marker** · 146 SCRIBE B · 158 logical link B · A1 QPSK 1.768 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · quote #2 (d708efeb). Check cell and label against the prior report. Select #2 (quote), by WA4XAB.

Queued +62.226 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:01:05.976Z to 2026-06-27T16:01:12.244Z. Retries 0.

Map marker · C3 east rail

At submit: own position 1, shared position and ETA unknown. At +65.976 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Marker shared → Listen for the next turn | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KA0XTT → ALL · card

West-side print reserved for tomorrow.

**classic-l (1)** · 54 SCRIBE B · 66 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #3 (c9b1a426). Choose the card and its cited item. Select #3 (quote), by KC2XDE.

Queued +72.494 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:01:17.244Z to 2026-06-27T16:01:22.338Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +77.244 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–5 | Card exchanged → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–5 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–5 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–5 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 6. WA4XAB → ALL · chat line

I stood one post farther north than the marker.

**directed text** · 63 SCRIBE B · 75 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #4 (2b7a325b). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +82.588 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:01:28.338Z to 2026-06-27T16:01:33.432Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +88.338 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–6 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–6 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 7. KB7XFG → ALL · image

Revised east viewpoint at C4.

**by-value exercise grid and marker** · 154 SCRIBE B · 166 logical link B · A1 QPSK 1.768 s / A1 8PSK 1.385 s · ID 4.5 s.

Public comment · none. References · supersede #4 (2b7a325b201e2b95). Check cell and label against the prior report. Select #4 (supersede), by KB7XFG.

Queued +93.682 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:01:40.432Z to 2026-06-27T16:01:46.700Z. Retries 0.

Map marker · C4 east rail

At submit: own position 1, shared position and ETA unknown. At +100.432 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–7 | Correction proposed → Review the proposed change beside its source | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–7 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–7 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–7 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 8. KC2XDE → ALL · chat line

My plank is in front of that same post.

**directed text** · 61 SCRIBE B · 73 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · quote #2 (d708efeb). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +106.95 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:01:50.700Z to 2026-06-27T16:01:56.034Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +110.7 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–8 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 9. KA0XTT → ALL · chat line

Save the two original angles. We can meet again tomorrow.

**directed text** · 69 SCRIBE B · 81 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #8 (8e70e043). Compose the stated turn and verify its addressee and cited evidence. Select #8 (reply), by KC2XDE.

Queued +116.284 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:02:01.034Z to 2026-06-27T16:02:06.128Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +121.034 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–9 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 10. WA4XAB → ALL · roger

Will bring a crop with the notch centered.

**directed text** · 61 SCRIBE B · 73 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · ack #9 (69134e50). Read back only the fact actually copied. Select #9 (ack), by KA0XTT.

Queued +126.378 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:02:12.128Z to 2026-06-27T16:02:17.222Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +132.128 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–10 | Copy acknowledged → Listen before answering | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–10 | Copy acknowledged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–10 | Copy acknowledged → Listen before answering | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–10 | Copy acknowledged → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 11. KC2XDE → ALL · 73

Good evening from the west bank.

**73-closing (51)** · 42 SCRIBE B · 54 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · reply #9 (69134e50). Compose the stated turn and verify its addressee and cited evidence. Select #9 (reply), by KA0XTT.

Queued +137.472 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:24.222Z to 2026-06-27T16:02:29.556Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +144.222 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 12. KA0XTT → ALL · 73

First evening closed. Keeping the album here.

**73-closing (51)** · 49 SCRIBE B · 61 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #10 (8ff8b3b4). Compose the stated turn and verify its addressee and cited evidence. Select #10 (reply), by WA4XAB.

Queued +149.806 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:02:33.556Z to 2026-06-27T16:02:38.650Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +153.556 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–12 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–12 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–12 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–12 | Closed → Open the local record | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 13. KA0XTT → ALL · chat line

Second evening. Reopening yesterday's west-side print.

**directed text** · 70 SCRIBE B · 82 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #5 (d685d1cc). Compose the stated turn and verify its addressee and cited evidence. Select #5 (quote), by KA0XTT.

Queued +86,400.25 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-28T16:00:05.000Z to 2026-06-28T16:00:10.094Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,405 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 13 | Original unavailable → Read standalone or ask for context | No queued turn |

### 14. KD5XHJ → ALL · chat line

Short time before my ride. Which rail had the notch?

**directed text** · 69 SCRIBE B · 81 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · reply #13 (12ebdc66). State the time-sensitive fact in plain text at the first available turn. Select #13 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +86,410.344 s. First attempt after **2.75 s**; successful start after 2.75 s. 2026-06-28T16:00:13.094Z to 2026-06-28T16:00:18.548Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,413.094 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 13–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 15. WA4XAB → ALL · chat line

East rail. I have the close crop ready.

**directed text** · 61 SCRIBE B · 73 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #2 (d708efeb). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +86,418.798 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-28T16:00:25.548Z to 2026-06-28T16:00:30.642Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,425.548 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–15 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–15 | Conversation → Listen for the next turn | Local draft 16 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–15 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–15 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 13–15 | Original unavailable → Read standalone or ask for context | No queued turn |

### 16. WA4XAB → ALL · image

Close view of the notch at C4 in daylight.

**by-value PNG study image** · 1513 SCRIBE B · 1525 logical link B · A1 QPSK 8.079 s / A1 8PSK 4.445 s · ID 3.9 s.

Public comment · none. References · quote #2 (d708efeb). Choose the pictured detail and review its channel cost. Select #2 (quote), by WA4XAB. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +86,400.25 s. First attempt after **34.392 s**; successful start after 34.392 s. 2026-06-28T16:00:34.642Z to 2026-06-28T16:00:46.621Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,434.642 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–16 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–16 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 13–16 | Original unavailable → Read standalone or ask for context | No queued turn |

### 17. KC2XDE → ALL · card

My original west-side print, still looking toward the east rail.

**classic-l (1)** · 65 SCRIBE B · 77 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · quote #3 (c9b1a426). Choose the card and its cited item. Select #3 (quote), by KC2XDE.

Queued +86,446.871 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-28T16:00:51.621Z to 2026-06-28T16:00:56.955Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,451.621 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–17 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–17 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–17 | Card exchanged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–17 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 13–17 | Original unavailable → Read standalone or ask for context | No queued turn |

### 18. KD5XHJ → ALL · chat line

Copied the new crop. Please keep the old reference on it.

**directed text** · 70 SCRIBE B · 82 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · quote #16 (75fc2dbb). Compose the stated turn and verify its addressee and cited evidence. Select #16 (quote), by WA4XAB.

Queued +86,457.205 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-28T16:01:02.955Z to 2026-06-28T16:01:08.409Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,462.955 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 13–18 | Conversation → Listen for the next turn | No queued turn |

### 19. KB7XFG → ALL · image

Both viewpoints now marked, east C4 and west B4.

**by-value exercise grid and marker** · 165 SCRIBE B · 177 logical link B · A1 QPSK 1.768 s / A1 8PSK 1.385 s · ID 4.5 s.

Public comment · none. References · quote #7 (bde287b4). Check cell and label against the prior report. Select #7 (quote), by KB7XFG.

Queued +86,468.659 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-28T16:01:15.409Z to 2026-06-28T16:01:21.677Z. Retries 0.

Map marker · B4 west rail

At submit: own position 1, shared position and ETA unknown. At +86,475.409 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–19 | Marker shared → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–19 | Marker shared → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 13–19 | Original unavailable → Read standalone or ask for context | No queued turn |

### 20. KA0XTT → ALL · chat line

The later print points back to yesterday's west image.

**directed text** · 67 SCRIBE B · 79 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #17 (4c00eec2). Compose the stated turn and verify its addressee and cited evidence. Select #17 (quote), by KC2XDE.

Queued +86,481.927 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-28T16:01:25.677Z to 2026-06-28T16:01:30.771Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,485.677 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–20 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 13–20 | Conversation → Inspect the cited item | No queued turn |

### 21. KD5XHJ → ALL · roger

That gives me the orientation I missed. Signing clear.

**directed text** · 67 SCRIBE B · 79 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · ack #20 (49b2c071). Read back only the fact actually copied. Select #20 (ack), by KA0XTT.

Queued +86,491.021 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-28T16:01:35.771Z to 2026-06-28T16:01:41.225Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,495.771 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–21 | Copy acknowledged → Listen before answering | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–21 | Copy acknowledged → Listen before answering | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–21 | Copy acknowledged → Listen before answering | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–21 | Copy acknowledged → Listen before answering | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 13–21 | Copy acknowledged → Listen for the next turn | No queued turn |

### 22. KA0XTT → ALL · 73

Album closed for the second evening.

**73-closing (51)** · 44 SCRIBE B · 56 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #21 (db83a12f). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by KD5XHJ.

Queued +86,501.475 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-28T16:01:47.225Z to 2026-06-28T16:01:52.319Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86,507.225 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 13–22 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 7 | 25.25 | 35.658 | 112.311 | 86,332.1 |
| WA4XAB | 4 | 37 | 51.219 | 96.75 | 86,323.35 |
| KC2XDE | 4 | 29 | 35.85 | 112.119 | 86,331.35 |
| KB7XFG | 3 | 14.25 | 18.804 | 129.165 | 86,347.1 |
| KD5XHJ | 3 | 10.25 | 16.362 | 43.957 | 86,438.75 |

## Local record

- After #5, KA0XTT records attachment at 2026-06-27T16:01:22.338Z. Save the west print for next evening.
- After #7, KB7XFG records proposal at 2026-06-27T16:01:46.700Z. Retain the C4 correction alongside the C3 map.
- After #12, KA0XTT records session at 2026-06-27T16:02:38.650Z. First evening closed. Keeping the album here.
- After #14, KA0XTT records observation at 2026-06-28T16:00:18.548Z. Short time before my ride. Which rail had the notch?
- After #16, WA4XAB, KD5XHJ records attachment at 2026-06-28T16:00:46.621Z. File the second-evening crop under its actual arrival.
- After #19, KB7XFG records map at 2026-06-28T16:01:21.677Z. Record east and west viewpoints on the local album index.
- After #22, KA0XTT records session at 2026-06-28T16:01:52.319Z. Album closed for the second evening.

Owner-only note after #22 (KA0XTT) · Print the east crop at home.

[JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
