# X1b-10 · A field-day album with a closing window

An informal post-event round table shares setup photographs. A visitor can retrieve an old sign card before the hall closes.

6 m · A1 QPSK · +8 dB (demodulated FM audio reference) · drift 0.8 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Album caller) · WA4XAB (Tent photographer) · KC2XDE (Logging desk) · KB7XFG (Power desk) · KD5XHJ (Sign maker) · KE3XKL (Visiting operator)

[Channel skim](index.html#x1b-10) · [Machine-readable trace](x1b-10-a-field-day-album-with-a-closing-window.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KE3XKL starts monitoring on step 5.

Each sender listens, waits for a gap and voluntarily passes the turn. A named handoff invites the next caller. Each station can see only its own outbox. Backoff offers an estimate once the channel clears; no station can grant, recall or close the frequency.

Time-sensitive turn **#12** from KE3XKL overtakes the routine draft for **#13**. The held author keeps its text and reference while waiting. The new listener KE3XKL begins at #5. A public photo, a reserved print and an actual pickup have different filing gates.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 278.609 s | 153.609 s | 55.1% | 4.75 / 6.75 s | 1 / 2 | 0 / 2 |

The largest photo, #2, is 1,303 SCRIBE B. It occupies 10.831 lane-seconds including IDs on the successful pass. The longest continuous block is 10.831 s. First DATA to final ID spans 10.831 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 75.521 | KE3XKL | join | Start receiving with an empty local history. |
| 147.249 | KD5XHJ | hold | Blue-letter print is ready at the information table. (working copy) |
| 159.093 | KD5XHJ | yield | Leave a clear opportunity before the held routine entry. |
| 159.193 | WA4XAB | queue secondary draft | Second copy of Power desk with the labeled battery boxes on the ground. |
| 159.778 | KD5XHJ | edit queued draft | Blue-letter print is ready at the information table. |
| 160.293 | WA4XAB | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 167.307 | KD5XHJ | resume contention | Return the held entry to consideration; it still needs a new turn. |
| 278.609 | KA0XTT | clear frequency | End local traffic handling after the public close. |

## Traffic in order

### 1. KA0XTT → ALL · CQ

Album round, one setup picture each before we ask for seconds.

**cq (40)** · 49 SCRIBE B · 61 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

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

Canvas tent with the operating table facing the door.

**by-value PNG study image** · 1303 SCRIBE B · 1315 logical link B · A1 QPSK 6.931 s / A1 8PSK 4.062 s · ID 3.9 s.

Public comment · none. References · reply #1 (0c86bdd8). Choose the pictured detail and review its channel cost. Select #1 (reply), by KA0XTT.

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

Paper log cover from the information table.

**classic-l (1)** · 54 SCRIBE B · 66 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · reply #1 (0c86bdd8). Choose the card and its cited item. Select #1 (reply), by KA0XTT.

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

Power desk with the labeled battery boxes on the ground.

**by-value PNG study image** · 1246 SCRIBE B · 1258 logical link B · A1 QPSK 6.931 s / A1 8PSK 3.68 s · ID 4.5 s.

Public comment · none. References · reply #1 (0c86bdd8). Choose the pictured detail and review its channel cost. Select #1 (reply), by KA0XTT.

Queued +55.34 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:00:59.090Z to 2026-06-27T16:01:10.521Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +59.09 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Listen before answering | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KD5XHJ → ALL · card

Sign lettering from the public entrance.

**classic-l (1)** · 61 SCRIBE B · 73 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · Blue letters. References · reply #1 (0c86bdd8). Choose the card and its cited item. Select #1 (reply), by KA0XTT.

Queued +70.771 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:01:15.521Z to 2026-06-27T16:01:20.975Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +75.521 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–5 | Card exchanged → Listen before answering | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–5 | Card exchanged → Listen before answering | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–5 | Card exchanged → Listen before answering | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–5 | Card exchanged → Listen before answering | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–5 | Card exchanged → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 5 | Original unavailable → Read standalone or ask for context | No queued turn |

### 6. KE3XKL → ALL · chat line

Joined at the entrance card. Was that the sign by the canvas tent?

**directed text** · 70 SCRIBE B · 82 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · reply #5 (6eeea3ea). Compose the stated turn and verify its addressee and cited evidence. Select #5 (reply), by KD5XHJ.

Queued +81.225 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:01:26.975Z to 2026-06-27T16:01:32.189Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +86.975 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–6 | Conversation → Listen before answering | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 5–6 | Conversation → Listen for the next turn | No queued turn |

### 7. WA4XAB → ALL · chat line

Tent door faced the other way. Entrance sign was behind us.

**directed text** · 68 SCRIBE B · 80 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #2 (0f61bbf9). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +92.439 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:01:39.189Z to 2026-06-27T16:01:44.283Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +99.189 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–7 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 5–7 | Original unavailable → Read standalone or ask for context | No queued turn |

### 8. KD5XHJ → ALL · image

Close-up of the blue entrance lettering.

**by-value PNG study image** · 1252 SCRIBE B · 1264 logical link B · A1 QPSK 6.931 s / A1 8PSK 3.68 s · ID 4.26 s.

Public comment · none. References · quote #5 (6eeea3ea). Choose the pictured detail and review its channel cost. Select #5 (quote), by KD5XHJ.

Queued +104.533 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:01:48.283Z to 2026-06-27T16:01:59.474Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +108.283 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–8 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–8 | Photo received → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–8 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–8 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–8 | Photo sent → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 5–8 | Photo received → Inspect the cited item | No queued turn |

### 9. KB7XFG → ALL · card

Battery box label set with the original photo.

**classic-l (1)** · 59 SCRIBE B · 71 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · quote #4 (bd0577fe). Choose the card and its cited item. Select #4 (quote), by KB7XFG.

Queued +119.724 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:02:04.474Z to 2026-06-27T16:02:10.168Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +124.474 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–9 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–9 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–9 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–9 | Card exchanged → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–9 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 5–9 | Original unavailable → Read standalone or ask for context | No queued turn |

### 10. WA4XAB → ALL · image

Second angle looking out through the tent door.

**by-value PNG study image** · 1296 SCRIBE B · 1308 logical link B · A1 QPSK 6.931 s / A1 8PSK 4.062 s · ID 3.9 s.

Public comment · none. References · quote #2 (0f61bbf9). Choose the pictured detail and review its channel cost. Select #2 (quote), by WA4XAB.

Queued +130.418 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:02:16.168Z to 2026-06-27T16:02:26.999Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +136.168 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–10 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–10 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–10 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–10 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–10 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 5–10 | Original unavailable → Read standalone or ask for context | No queued turn |

### 11. KA0XTT → ALL · chat line

Pause for anyone who must leave the hall now.

**directed text** · 63 SCRIBE B · 75 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #10 (600ab111). Compose the stated turn and verify its addressee and cited evidence. Select #10 (reply), by WA4XAB.

Queued +147.249 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:02:33.999Z to 2026-06-27T16:02:39.093Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +153.999 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen before answering | Local draft 13 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | In · KA0XTT → ALL | Shared session / 5–11 | Conversation → Listen before answering | No queued turn |

### 12. KE3XKL → ALL · chat line

Hall closing. I can collect one sign print before the door is locked.

**directed text** · 73 SCRIBE B · 85 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · reply #11 (d226cd4d). State the time-sensitive fact in plain text at the first available turn. Select #11 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +159.343 s. First attempt after **2.75 s**; successful start after 2.75 s. 2026-06-27T16:02:42.093Z to 2026-06-27T16:02:47.307Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +162.093 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–12 | Priority traffic → Hold routine traffic for a read-back | Local draft 13 first in own outbox; listen/back off, ETA unknown |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 5–12 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 13. KD5XHJ → ALL · chat line

Blue-letter print is ready at the information table.

**directed text** · 68 SCRIBE B · 80 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · quote #5 (6eeea3ea). Compose the stated turn and verify its addressee and cited evidence. Select #5 (quote), by KD5XHJ. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +147.249 s. First attempt after **25.058 s**; successful start after 25.058 s. 2026-06-27T16:02:52.307Z to 2026-06-27T16:02:57.761Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +172.307 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 5–13 | Conversation → Inspect the cited item | No queued turn |

### 14. KE3XKL → ALL · roger

Collected the blue-letter print. Thank you.

**directed text** · 65 SCRIBE B · 77 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.02 s.

Public comment · none. References · ack #13 (285a3046). Read back only the fact actually copied. Select #13 (ack), by KD5XHJ.

Queued +178.011 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:03:03.761Z to 2026-06-27T16:03:08.975Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +183.761 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–14 | Copy acknowledged → Listen before answering | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 5–14 | Copy acknowledged → Listen for the next turn | No queued turn |

### 15. KA0XTT → ALL · chat line

Who drew the square on the log cover?

**directed text** · 61 SCRIBE B · 73 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #3 (7f26edd4). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE.

Queued +189.225 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:03:15.975Z to 2026-06-27T16:03:21.069Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +195.975 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–15 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–15 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–15 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–15 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–15 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 5–15 | Original unavailable → Read standalone or ask for context | No queued turn |

### 16. KC2XDE → ALL · chat line

The square was for the site stamp. We used it after teardown.

**directed text** · 71 SCRIBE B · 83 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.14 s.

Public comment · none. References · reply #15 (922f1d69). Compose the stated turn and verify its addressee and cited evidence. Select #15 (reply), by KA0XTT.

Queued +201.319 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:03:25.069Z to 2026-06-27T16:03:30.403Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +205.069 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Listen before answering | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–16 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–16 | Conversation → Listen before answering | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 5–16 | Conversation → Listen before answering | No queued turn |

### 17. KC2XDE → ALL · image

Log cover after the site stamp was added.

**by-value PNG study image** · 816 SCRIBE B · 828 logical link B · A1 QPSK 4.636 s / A1 8PSK 2.915 s · ID 4.14 s.

Public comment · none. References · quote #3 (7f26edd4). Choose the pictured detail and review its channel cost. Select #3 (quote), by KC2XDE.

Queued +210.653 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:03:35.403Z to 2026-06-27T16:03:44.179Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +215.403 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–17 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–17 | Photo received → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–17 | Photo sent → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–17 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–17 | Photo received → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 5–17 | Original unavailable → Read standalone or ask for context | No queued turn |

### 18. KB7XFG → ALL · chat line

One box label is handwritten; keep it visible on the card.

**directed text** · 75 SCRIBE B · 87 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.5 s.

Public comment · none. References · quote #9 (712bc7d6). Compose the stated turn and verify its addressee and cited evidence. Select #9 (quote), by KB7XFG.

Queued +224.429 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:03:50.179Z to 2026-06-27T16:03:55.873Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +230.179 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–18 | Conversation → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 5–18 | Conversation → Inspect the cited item | No queued turn |

### 19. WA4XAB → ALL · card

Tent door angle entered in the album.

**classic-l (1)** · 65 SCRIBE B · 77 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · Taken before teardown. References · quote #10 (600ab111). Choose the card and its cited item. Select #10 (quote), by WA4XAB.

Queued +236.123 s. First attempt after **6.75 s**; successful start after 6.75 s. 2026-06-27T16:04:02.873Z to 2026-06-27T16:04:07.967Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +242.873 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 5–19 | Card exchanged → Inspect the cited item | No queued turn |

### 20. KA0XTT → ALL · chat line

Retaining the lettering close-up beside the sign card.

**directed text** · 68 SCRIBE B · 80 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · quote #8 (cd370b59). Compose the stated turn and verify its addressee and cited evidence. Select #8 (quote), by KD5XHJ.

Queued +248.217 s. First attempt after **3.75 s**; successful start after 3.75 s. 2026-06-27T16:04:11.967Z to 2026-06-27T16:04:17.061Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +251.967 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–20 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 5–20 | Conversation → Inspect the cited item | No queued turn |

### 21. KD5XHJ → ALL · 73

Sign table clear, prints accounted for.

**73-closing (51)** · 45 SCRIBE B · 57 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 4.26 s.

Public comment · none. References · reply #20 (6262ce01). Compose the stated turn and verify its addressee and cited evidence. Select #20 (reply), by KA0XTT.

Queued +257.311 s. First attempt after **4.75 s**; successful start after 4.75 s. 2026-06-27T16:04:22.061Z to 2026-06-27T16:04:27.515Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +262.061 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–21 | Conversation → Listen before answering | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 5–21 | Conversation → Listen before answering | No queued turn |

### 22. KA0XTT → ALL · 73

Thanks all. The album round is closed.

**73-closing (51)** · 46 SCRIBE B · 58 logical link B · A1 QPSK 1.194 s / A1 8PSK 1.002 s · ID 3.9 s.

Public comment · none. References · reply #21 (71f97f72). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by KD5XHJ.

Queued +267.765 s. First attempt after **5.75 s**; successful start after 5.75 s. 2026-06-27T16:04:33.515Z to 2026-06-27T16:04:38.609Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +273.515 s: Idle check and voluntary backoff completed; no reserved turn. ETA 0 s.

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
| KA0XTT | 5 | 22.75 | 25.47 | 128.139 | 97.25 |
| WA4XAB | 4 | 26 | 42.681 | 110.928 | 95 |
| KC2XDE | 3 | 23.25 | 24.778 | 128.831 | 98.75 |
| KB7XFG | 3 | 11.25 | 22.819 | 130.79 | 110.75 |
| KD5XHJ | 4 | 24 | 27.553 | 126.056 | 97 |
| KE3XKL | 3 | 11.25 | 15.642 | 94.446 | 154.271 |

## Local record

- After #5, KD5XHJ records attachment at 2026-06-27T16:01:20.975Z. Keep the entrance sign lettering card.
- After #12, KA0XTT records observation at 2026-06-27T16:02:47.307Z. Hall closing. I can collect one sign print before the door is locked.
- After #14, KD5XHJ, KE3XKL records custody at 2026-06-27T16:03:08.975Z. Record collection of the blue-letter print.
- After #17, KC2XDE records attachment at 2026-06-27T16:03:44.179Z. File the stamped cover beside the original photograph.
- After #22, KA0XTT records session at 2026-06-27T16:04:38.609Z. Thanks all. The album round is closed.

Owner-only note after #22 (KA0XTT) · Keep the tent-door print for the hallway.

[JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
