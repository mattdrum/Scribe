# X1b-11 · From spectrum sketch to corrected settings

A receive-only workshop compares two recordings made under different filter widths. Members swap configuration cards and trace which comparison is valid.

2 m · A1 QPSK · +9 dB (demodulated FM audio reference) · drift 0.86 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Session host) · WA4XAB (Waterfall owner) · KC2XDE (SDR operator) · KB7XFG (Filter builder) · KD5XHJ (Archive desk) · KE3XKL (Late comparer)

[Channel skim](index.html#x1b-11) · [Machine-readable trace](x1b-11-from-spectrum-sketch-to-corrected-settings.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KE3XKL starts monitoring on step 5.

Each sender listens, waits for a gap and voluntarily passes the turn. A named handoff invites the next caller. Each station can see only its own outbox. Backoff offers an estimate once the channel clears; no station can grant, recall or close the frequency.

Time-sensitive turn **#13** from KB7XFG overtakes the routine draft for **#20**. The held author keeps its text and reference while waiting. The new listener KE3XKL begins at #5. The original crop used a disputed width. Keep both drawings and distinguish file receipt from adopting settings.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 263.053 s | 139.053 s | 52.9% | 4.75 / 6.75 s | 1 / 2 | 0 / 2 |

The largest photo, #2, is 1,316 SCRIBE B. It occupies 10.831 lane-seconds including IDs on the successful pass. The longest continuous block is 10.831 s. First DATA to final ID spans 10.831 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 69.784 | KE3XKL | join | Start receiving with an empty local history. |
| 147.989 | KD5XHJ | hold | Scale comparison card saved beside the original wide-pass crop. (working copy) |
| 156.833 | KD5XHJ | yield | Leave a clear opportunity before the held routine entry. |
| 156.933 | WA4XAB | queue secondary draft | Second copy of Filter sketch for the reference recording. |
| 158.033 | WA4XAB | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 165.527 | KD5XHJ | resume contention | Return the held entry to consideration; it still needs a new turn. |
| 192.2 | KD5XHJ | edit queued draft | Scale comparison card saved beside the original wide-pass crop. |
| 263.053 | KA0XTT | clear frequency | End local traffic handling after the public close. |

## Traffic in order

### 1. KA0XTT → ALL · CQ

Receiver workshop. Use the recorded tone for both passes.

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
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1 | Conversation → Listen before answering | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 2. WA4XAB → ALL · image

Waterfall crop from the narrow-filter pass.

**by-value PNG study image** · 1316 SCRIBE B · 1328 logical link B · A1 QPSK 6.931 s / A1 8PSK 4.062 s · ID 3.9 s.

Public comment · none. References · reply #1 (3894d058). Choose the pictured detail and review its channel cost. Select #1 (reply), by KA0XTT.

Queued +10.344 s. First attempt after **1.75 s**; successful start after 21.581 s. 2026-06-27T16:00:31.925Z to 2026-06-27T16:00:42.756Z. Retries 1.

At submit: own position 1, shared position and ETA unknown. At +31.925 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | Local draft 3 first in own outbox; listen/back off, ETA unknown |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–2 | Photo received → Listen before answering | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 3. KC2XDE → ALL · card

Receive preset: 1500 Hz center, AGC off, width 500 Hz.

**classic-l (1)** · 73 SCRIBE B · 85 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · reply #1 (3894d058). Choose the card and its cited item. Select #1 (reply), by KA0XTT.

Queued +10.344 s. First attempt after **1.75 s**; successful start after 39.412 s. 2026-06-27T16:00:49.756Z to 2026-06-27T16:00:55.090Z. Retries 1.

At submit: own position 1, shared position and ETA unknown. At +49.756 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen before answering | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–3 | Card exchanged → Listen before answering | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 4. KB7XFG → ALL · image

Filter sketch for the reference recording.

**by-value labeled wiring diagram** · 97 SCRIBE B · 109 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · quote #3 (d019ed63). Check labels and viewing direction before releasing the drawing. Select #3 (quote), by KC2XDE.

Queued +55.34 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:00:59.090Z to 2026-06-27T16:01:04.784Z. Retries 0.

Drawing labels · Input → 500 Hz filter

At submit: own position 1, shared position and ETA unknown. At +59.09 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Drawing shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Drawing shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Drawing shared → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Drawing shared → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–4 | Drawing shared → Inspect the cited item | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KD5XHJ → ALL · chat line

Do both scales show hertz per division?

**directed text** · 66 SCRIBE B · 78 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · quote #2 (6057668a). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +65.034 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:01:09.784Z to 2026-06-27T16:01:15.238Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +69.784 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 5 | Original unavailable → Read standalone or ask for context | No queued turn |

### 6. KE3XKL → ALL · chat line

Just joined. Can someone name the reference preset?

**directed text** · 68 SCRIBE B · 80 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · reply #5 (8a594f7f). Compose the stated turn and verify its addressee and cited evidence. Select #5 (reply), by KD5XHJ.

Queued +75.488 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:01:21.238Z to 2026-06-27T16:01:26.452Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +81.238 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 5–6 | Conversation → Listen for the next turn | No queued turn |

### 7. KC2XDE → ALL · chat line

Center 1500, width 500, AGC off. No settings applied remotely.

**directed text** · 79 SCRIBE B · 91 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · quote #3 (d019ed63). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE.

Queued +86.702 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:01:33.452Z to 2026-06-27T16:01:38.786Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +93.452 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–7 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 5–7 | Original unavailable → Read standalone or ask for context | No queued turn |

### 8. WA4XAB → ALL · report

Narrow pass measured minus eleven dB on the recorded tone.

**signal-report (47)** · 56 SCRIBE B · 68 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #2 (6057668a). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +99.036 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:01:42.786Z to 2026-06-27T16:01:47.880Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +102.786 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–8 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–8 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 5–8 | Original unavailable → Read standalone or ask for context | No queued turn |

### 9. KB7XFG → ALL · image

Wide comparison, same input and center.

**by-value labeled wiring diagram** · 98 SCRIBE B · 110 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · quote #4 (b80c0232). Check labels and viewing direction before releasing the drawing. Select #4 (quote), by KB7XFG.

Queued +108.13 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:01:52.880Z to 2026-06-27T16:01:58.574Z. Retries 0.

Drawing labels · Input → 900 Hz filter

At submit: own position 1, shared position and ETA unknown. At +112.88 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–9 | Drawing shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–9 | Drawing shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–9 | Drawing shared → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–9 | Drawing shared → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–9 | Drawing shared → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 5–9 | Original unavailable → Read standalone or ask for context | No queued turn |

### 10. WA4XAB → ALL · image

Wide-pass crop with both scale labels in view.

**by-value PNG study image** · 1295 SCRIBE B · 1307 logical link B · A1 QPSK 6.931 s / A1 8PSK 4.062 s · ID 3.9 s.

Public comment · none. References · quote #8 (4c8d807b). Choose the pictured detail and review its channel cost. Select #8 (quote), by WA4XAB.

Queued +118.824 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:02:04.574Z to 2026-06-27T16:02:15.405Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +124.574 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–10 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–10 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–10 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–10 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–10 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 5–10 | Photo received → Inspect the cited item | No queued turn |

### 11. KC2XDE → ALL · chat line

Width in my saved comparison was 800, not 900.

**directed text** · 69 SCRIBE B · 81 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · quote #9 (b38d1617). Compose the stated turn and verify its addressee and cited evidence. Select #9 (quote), by KB7XFG.

Queued +135.655 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:22.405Z to 2026-06-27T16:02:27.739Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +142.405 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–11 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 5–11 | Conversation → Inspect the cited item | No queued turn |

### 12. KA0XTT → ALL · chat line

Pause the next capture until the width is settled.

**directed text** · 67 SCRIBE B · 79 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #11 (8c01d49d). Compose the stated turn and verify its addressee and cited evidence. Select #11 (reply), by KC2XDE.

Queued +147.989 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:02:31.739Z to 2026-06-27T16:02:36.833Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +151.739 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–12 | Conversation → Listen before answering | Local draft 20 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | In · KA0XTT → ALL | Shared session / 5–12 | Conversation → Listen before answering | No queued turn |

### 13. KB7XFG → ALL · chat line

Correction before capture: filter drawing used the wrong width.

**directed text** · 73 SCRIBE B · 85 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · reply #12 (3cd81de7). State the time-sensitive fact in plain text at the first available turn. Select #12 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +157.083 s. First attempt after **2.75 s**; successful start after 2.75 s. 2026-06-27T16:02:39.833Z to 2026-06-27T16:02:45.527Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +159.833 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–13 | Priority traffic → Hold routine traffic for a read-back | Local draft 20 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | In · KB7XFG → ALL | Shared session / 5–13 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 14. KB7XFG → ALL · image

Revised wide comparison, width 800 Hz.

**by-value labeled wiring diagram** · 104 SCRIBE B · 116 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · supersede #9 (b38d161764257413). Check labels and viewing direction before releasing the drawing. Select #9 (supersede), by KB7XFG.

Queued +165.777 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:02:51.527Z to 2026-06-27T16:02:57.221Z. Retries 0.

Drawing labels · Input → 800 Hz filter

At submit: own position 1, shared position and ETA unknown. At +171.527 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–14 | Correction proposed → Review the proposed change beside its source | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–14 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–14 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–14 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–14 | Correction proposed → Review the proposed change beside its source | Local draft 20 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | In · KB7XFG → ALL | Shared session / 5–14 | Correction proposed → Review the proposed change beside its source | No queued turn |

### 15. KC2XDE → ALL · roger

My preset matches the revised drawing.

**directed text** · 63 SCRIBE B · 75 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · ack #14 (6715dffa). Read back only the fact actually copied. Select #14 (ack), by KB7XFG.

Queued +177.471 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:03:04.221Z to 2026-06-27T16:03:09.555Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +184.221 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen before answering | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–15 | Copy acknowledged → Listen before answering | Local draft 20 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | In · KC2XDE → ALL | Shared session / 5–15 | Copy acknowledged → Listen before answering | No queued turn |

### 16. KD5XHJ → ALL · card

Two scale labels saved for manual comparison.

**classic-l (1)** · 57 SCRIBE B · 69 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · quote #10 (f38f2622). Choose the card and its cited item. Select #10 (quote), by WA4XAB.

Queued +189.805 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:03:13.555Z to 2026-06-27T16:03:19.009Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +193.555 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–16 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–16 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–16 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–16 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–16 | Card exchanged → Listen for the next turn | Local draft 20 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 5–16 | Card exchanged → Inspect the cited item | No queued turn |

### 17. WA4XAB → ALL · report

Wide pass repeated at 800 Hz. Recorded tone minus nine dB.

**signal-report (47)** · 61 SCRIBE B · 73 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #10 (f38f2622). Compose the stated turn and verify its addressee and cited evidence. Select #10 (quote), by WA4XAB.

Queued +199.259 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:03:24.009Z to 2026-06-27T16:03:29.103Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +204.009 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–17 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–17 | Conversation → Inspect the cited item | Local draft 20 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | In · WA4XAB → ALL | Shared session / 5–17 | Conversation → Inspect the cited item | No queued turn |

### 18. KE3XKL → ALL · chat line

Is AGC still off in that run?

**directed text** · 58 SCRIBE B · 70 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · quote #7 (858a34ba). Compose the stated turn and verify its addressee and cited evidence. Select #7 (quote), by KC2XDE.

Queued +209.353 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:03:35.103Z to 2026-06-27T16:03:40.317Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +215.103 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | Local draft 20 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 5–18 | Conversation → Listen for the next turn | No queued turn |

### 19. WA4XAB → ALL · chat line

Yes, AGC remained off. No retune between passes.

**directed text** · 69 SCRIBE B · 81 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #18 (f76f38b1). Compose the stated turn and verify its addressee and cited evidence. Select #18 (reply), by KE3XKL.

Queued +220.567 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:03:47.317Z to 2026-06-27T16:03:52.411Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +227.317 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Listen before answering | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–19 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Listen before answering | Local draft 20 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | In · WA4XAB → ALL | Shared session / 5–19 | Conversation → Listen before answering | No queued turn |

### 20. KD5XHJ → ALL · card

Scale comparison card saved beside the original wide-pass crop.

**classic-l (1)** · 65 SCRIBE B · 77 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · quote #10 (f38f2622). Choose the card and its cited item. Select #10 (quote), by WA4XAB. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +147.989 s. First attempt after **88.422 s**; successful start after 88.422 s. 2026-06-27T16:03:56.411Z to 2026-06-27T16:04:01.865Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +236.411 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–20 | Card exchanged → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 5–20 | Card exchanged → Inspect the cited item | No queued turn |

### 21. KA0XTT → ALL · chat line

Keep the first crop for scale, use the later run for the comparison.

**directed text** · 71 SCRIBE B · 83 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #2 (6057668a). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +242.115 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:04:06.865Z to 2026-06-27T16:04:11.959Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +246.865 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 5–21 | Original unavailable → Read standalone or ask for context | No queued turn |

### 22. KA0XTT → ALL · 73

Receiver workshop clear, no configuration was pushed to another station.

**73-closing (51)** · 58 SCRIBE B · 70 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #21 (0f543620). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by KA0XTT.

Queued +252.209 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:04:17.959Z to 2026-06-27T16:04:23.053Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +257.959 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 5–22 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 4 | 15 | 20.376 | 118.677 | 105 |
| WA4XAB | 5 | 26.75 | 47.775 | 91.278 | 92.25 |
| KC2XDE | 4 | 34 | 26.67 | 112.383 | 86 |
| KB7XFG | 4 | 13 | 22.776 | 116.277 | 107 |
| KD5XHJ | 2 | 48.5 | 16.362 | 122.691 | 73.5 |
| KE3XKL | 2 | 9.5 | 10.428 | 90.841 | 150.284 |

## Local record

- After #3, KC2XDE records settings at 2026-06-27T16:00:55.090Z. File the public 500 Hz receive-only preset.
- After #13, KA0XTT records observation at 2026-06-27T16:02:45.527Z. Correction before capture: filter drawing used the wrong width.
- After #14, KB7XFG records proposal at 2026-06-27T16:02:57.221Z. Record the 800 Hz drawing beside its predecessor.
- After #17, WA4XAB records measurement at 2026-06-27T16:03:29.103Z. File the repeated minus-nine reading against the corrected width.
- After #22, KA0XTT records session at 2026-06-27T16:04:23.053Z. Receiver workshop clear, no configuration was pushed to another station.

Owner-only note after #22 (KA0XTT) · Repeat the narrow pass on my second receiver.

[JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html) · [SCRIBE QUILL receiver assumptions, gain, passband, drift and reference units](../../../quill/RECEIVER.md) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
