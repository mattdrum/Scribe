# X1b-04 · A round table of restored dials

The museum table compares two dials under different lighting. Members volunteer turns by name on simplex.

2 m · A1 QPSK · +12 dB (demodulated FM audio reference) · drift 0.44 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Host) · WA4XAB (Clock restorer) · KC2XDE (Dial painter) · KB7XFG (Club photographer) · KD5XHJ (New listener)

[Channel skim](index.html#x1b-04) · [Machine-readable trace](x1b-04-a-round-table-of-restored-dials.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KD5XHJ starts monitoring on step 5.

Each sender listens, waits for a gap and voluntarily passes the turn. A named handoff invites the next caller. Each station can see only its own outbox. Backoff offers an estimate once the channel clears; no station can grant, recall or close the frequency.

Time-sensitive turn **#12** from KB7XFG overtakes the routine draft for **#14**. The held author keeps its text and reference while waiting. The new listener KD5XHJ begins at #5. The edge of the swatch and the center differ. Locate the old card without moving the current photo draft.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 261.393 s | 141.393 s | 54.1% | 5.25 / 6.75 s | 0 / 0 | 0 / 0 |

The largest photo, #10, is 1,508 SCRIBE B. It occupies 12.219 lane-seconds including IDs on the successful pass. The longest continuous block is 12.219 s. First DATA to final ID spans 12.219 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 61.986 | KD5XHJ | join | Start receiving with an empty local history. |
| 128.525 | WA4XAB | hold | The outdoor swatch matches my replacement knob. (working copy) |
| 140.369 | WA4XAB | yield | Leave a clear opportunity before the held routine entry. |
| 140.469 | KC2XDE | queue secondary draft | Second copy of Same dial with a white reference beside it. |
| 141.569 | KC2XDE | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 147.021 | WA4XAB | edit queued draft | The outdoor swatch matches my replacement knob. |
| 149.063 | WA4XAB | resume contention | Return the held entry to consideration; it still needs a new turn. |
| 261.393 | KA0XTT | clear frequency | End local traffic handling after the public close. |

## Traffic in order

### 1. KA0XTT → ALL · CQ

Museum table open. Show a dial before naming the paint.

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

### 2. WA4XAB → ALL · image

Radio dial under the bench lamp; the left numeral looks blue.

**by-value PNG study image** · 1447 SCRIBE B · 1459 logical link B · A1 QPSK 8.079 s / A1 8PSK 4.445 s · ID 3.9 s.

Public comment · none. References · reply #1 (fbefa315). Choose the pictured detail and review its channel cost. Select #1 (reply), by KA0XTT.

Queued +10.344 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:00:16.094Z to 2026-06-27T16:00:28.073Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +16.094 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 3. KC2XDE → ALL · card

My swatch card for the left numeral.

**classic-l (1)** · 65 SCRIBE B · 77 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · Daylight comparison. References · reply #2 (373fefda). Choose the card and its cited item. Select #2 (reply), by WA4XAB.

Queued +28.323 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:00:35.073Z to 2026-06-27T16:00:40.407Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +35.073 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen before answering | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 4. KB7XFG → ALL · image

Same dial with a white reference beside it.

**by-value PNG study image** · 1468 SCRIBE B · 1480 logical link B · A1 QPSK 8.079 s / A1 8PSK 4.445 s · ID 4.5 s.

Public comment · none. References · reply #2 (373fefda). Choose the pictured detail and review its channel cost. Select #2 (reply), by WA4XAB.

Queued +40.657 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:00:44.407Z to 2026-06-27T16:00:56.986Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +44.407 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KA0XTT → ALL · chat line

Can anyone read the chipped seven beside the reference?

**directed text** · 67 SCRIBE B · 79 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #4 (c5002189). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +57.236 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:01:01.986Z to 2026-06-27T16:01:07.080Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +61.986 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5 | Original unavailable → Read standalone or ask for context | No queued turn |

### 6. KD5XHJ → ALL · chat line

Just listening now. Is the seven on the first dial or the swatch?

**directed text** · 72 SCRIBE B · 84 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · reply #5 (6554e88b). Compose the stated turn and verify its addressee and cited evidence. Select #5 (reply), by KA0XTT.

Queued +67.33 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:01:13.080Z to 2026-06-27T16:01:18.534Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +73.08 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 5–6 | Conversation → Listen for the next turn | No queued turn |

### 7. WA4XAB → ALL · chat line

First dial; the chip appears above the scale.

**directed text** · 64 SCRIBE B · 76 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #2 (373fefda). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +78.784 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:01:25.534Z to 2026-06-27T16:01:30.628Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +85.534 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–7 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 5–7 | Original unavailable → Read standalone or ask for context | No queued turn |

### 8. KC2XDE → ALL · chat line

The swatch was painted last winter. Its edge still looks green.

**directed text** · 72 SCRIBE B · 84 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · quote #3 (9f0e8511). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE.

Queued +90.878 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:01:34.628Z to 2026-06-27T16:01:39.962Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +94.628 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–8 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 5–8 | Original unavailable → Read standalone or ask for context | No queued turn |

### 9. WA4XAB → ALL · chat line

Shadow on the card is from the rim of the lamp.

**directed text** · 62 SCRIBE B · 74 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #4 (c5002189). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +100.212 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:01:44.962Z to 2026-06-27T16:01:50.056Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +104.962 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–9 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 5–9 | Original unavailable → Read standalone or ask for context | No queued turn |

### 10. KC2XDE → ALL · image

Second swatch outdoors, on a neutral background.

**by-value PNG study image** · 1508 SCRIBE B · 1520 logical link B · A1 QPSK 8.079 s / A1 8PSK 4.445 s · ID 4.14 s.

Public comment · none. References · reply #8 (706a4b14). Choose the pictured detail and review its channel cost. Select #8 (reply), by KC2XDE.

Queued +110.306 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:01:56.056Z to 2026-06-27T16:02:08.275Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +116.056 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–10 | Photo received → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–10 | Photo received → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–10 | Photo sent → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–10 | Photo received → Listen before answering | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 5–10 | Photo received → Listen before answering | No queued turn |

### 11. KA0XTT → ALL · chat line

Leave a gap for the photographer before the next picture.

**directed text** · 71 SCRIBE B · 83 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #10 (457d0544). Compose the stated turn and verify its addressee and cited evidence. Select #10 (reply), by KC2XDE.

Queued +128.525 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:15.275Z to 2026-06-27T16:02:20.369Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +135.275 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen before answering | Local draft 14 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5–11 | Conversation → Listen before answering | No queued turn |

### 12. KB7XFG → ALL · chat line

Short time: daylight exposure was fixed for both pictures. I must leave now.

**directed text** · 79 SCRIBE B · 91 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · reply #11 (b095a5c1). State the time-sensitive fact in plain text at the first available turn. Select #11 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +140.619 s. First attempt after **2.75 s**; successful start after 2.75 s. 2026-06-27T16:02:23.369Z to 2026-06-27T16:02:29.063Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +143.369 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | Local draft 14 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 5–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 13. KD5XHJ → ALL · roger

Fixed exposure copied. We can compare the white border.

**directed text** · 70 SCRIBE B · 82 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · ack #12 (e42746dc). Read back only the fact actually copied. Select #12 (ack), by KB7XFG.

Queued +149.313 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:02:34.063Z to 2026-06-27T16:02:39.517Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +154.063 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–13 | Copy acknowledged → Listen before answering | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–13 | Copy acknowledged → Listen before answering | Local draft 14 first in own outbox; listen/back off, ETA unknown |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–13 | Copy acknowledged → Listen before answering | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–13 | Copy acknowledged → Listen before answering | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 5–13 | Copy acknowledged → Listen for the next turn | No queued turn |

### 14. WA4XAB → ALL · card

The outdoor swatch matches my replacement knob.

**classic-l (1)** · 59 SCRIBE B · 71 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #10 (457d0544). Choose the card and its cited item. Select #10 (quote), by KC2XDE. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +128.525 s. First attempt after **36.992 s**; successful start after 36.992 s. 2026-06-27T16:02:45.517Z to 2026-06-27T16:02:50.611Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +165.517 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–14 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–14 | Card exchanged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–14 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–14 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 5–14 | Card exchanged → Inspect the cited item | No queued turn |

### 15. KB7XFG → ALL · image

Crop of the seven, with its top edge visible.

**by-value PNG study image** · 1034 SCRIBE B · 1046 logical link B · A1 QPSK 5.784 s / A1 8PSK 3.298 s · ID 4.5 s.

Public comment · none. References · reply #5 (6554e88b). Choose the pictured detail and review its channel cost. Select #5 (reply), by KA0XTT.

Queued +170.861 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:57.611Z to 2026-06-27T16:03:07.895Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +177.611 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–15 | Photo received → Listen before answering | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–15 | Photo received → Listen before answering | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–15 | Photo received → Listen before answering | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–15 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 5–15 | Photo received → Listen before answering | No queued turn |

### 16. KA0XTT → ALL · card

Kept the dial crop for the museum album.

**classic-l (1)** · 56 SCRIBE B · 68 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #15 (0ecac6cd). Choose the card and its cited item. Select #15 (quote), by KB7XFG.

Queued +188.145 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:03:11.895Z to 2026-06-27T16:03:16.989Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +191.895 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–16 | Card exchanged → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–16 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–16 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–16 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5–16 | Card exchanged → Inspect the cited item | No queued turn |

### 17. KC2XDE → ALL · chat line

Does the knob match the edge or the center?

**directed text** · 64 SCRIBE B · 76 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · quote #14 (cea557a6). Compose the stated turn and verify its addressee and cited evidence. Select #14 (quote), by WA4XAB.

Queued +197.239 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:03:21.989Z to 2026-06-27T16:03:27.323Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +201.989 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–17 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 5–17 | Conversation → Inspect the cited item | No queued turn |

### 18. WA4XAB → ALL · chat line

The edge. Center is darker on mine.

**directed text** · 60 SCRIBE B · 72 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #17 (8ee6195d). Compose the stated turn and verify its addressee and cited evidence. Select #17 (reply), by KC2XDE.

Queued +207.573 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:03:33.323Z to 2026-06-27T16:03:38.417Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +213.323 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–18 | Conversation → Listen before answering | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–18 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–18 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–18 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 5–18 | Conversation → Listen before answering | No queued turn |

### 19. KA0XTT → ALL · chat line

Keeping the first swatch and the second picture separately.

**directed text** · 69 SCRIBE B · 81 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #3 (9f0e8511). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE.

Queued +218.667 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:03:45.417Z to 2026-06-27T16:03:50.511Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +225.417 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–19 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–19 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5–19 | Original unavailable → Read standalone or ask for context | No queued turn |

### 20. KD5XHJ → ALL · card

Would like to revisit the seven at the next table.

**classic-l (1)** · 56 SCRIBE B · 68 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · quote #15 (0ecac6cd). Choose the card and its cited item. Select #15 (quote), by KB7XFG.

Queued +230.761 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:03:54.511Z to 2026-06-27T16:03:59.965Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +234.511 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 5–20 | Card exchanged → Listen for the next turn | No queued turn |

### 21. KC2XDE → ALL · 73

I will bring the original dial. Good evening.

**73-closing (51)** · 47 SCRIBE B · 59 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · reply #20 (b1a05282). Compose the stated turn and verify its addressee and cited evidence. Select #20 (reply), by KD5XHJ.

Queued +240.215 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:04:04.965Z to 2026-06-27T16:04:10.299Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +244.965 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 5–21 | Conversation → Listen before answering | No queued turn |

### 22. KA0XTT → ALL · 73

Table clear, album stays with the local keepers.

**73-closing (51)** · 50 SCRIBE B · 62 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #21 (18bbddca). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by KC2XDE.

Queued +250.549 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:04:16.299Z to 2026-06-27T16:04:21.393Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +256.299 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5–22 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 6 | 26.5 | 30.564 | 110.829 | 87.5 |
| WA4XAB | 5 | 38.75 | 32.355 | 109.038 | 76.25 |
| KC2XDE | 5 | 20.75 | 33.555 | 107.838 | 94.25 |
| KB7XFG | 3 | 10.25 | 28.557 | 112.836 | 106.75 |
| KD5XHJ | 3 | 11.25 | 16.362 | 90.045 | 140.736 |

## Local record

- After #3, KC2XDE records attachment at 2026-06-27T16:00:40.407Z. Index the daylight swatch card by the left numeral.
- After #12, KA0XTT records observation at 2026-06-27T16:02:29.063Z. Short time: daylight exposure was fixed for both pictures. I must leave now.
- After #14, WA4XAB records attachment at 2026-06-27T16:02:50.611Z. Keep the edge-color comparison with the swatch.
- After #15, KB7XFG records attachment at 2026-06-27T16:03:07.895Z. Index the crop by the original dial and the chipped seven.
- After #22, KA0XTT records session at 2026-06-27T16:04:21.393Z. Table clear, album stays with the local keepers.

Owner-only note after #22 (KA0XTT) · Ask the curator about the chipped seven.

[JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
