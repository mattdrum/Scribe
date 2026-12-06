# X1b-01 · The monitor jack on the repair net

An open-membership troubleshooting net takes questions in named turns. A receiver sounds normal on its speaker but the club recorder captures hum.

40 m · HF250 normal · -6 dB (2500 Hz reference) · drift 0.26 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Net control) · WA4XAB (Receiver owner) · KC2XDE (Audio volunteer) · KB7XFG (Archivist) · KD5XHJ (Bench builder) · KE3XKL (Late second operator)

[Channel skim](index.html#x1b-01) · [Machine-readable trace](x1b-01-the-monitor-jack-on-the-repair-net.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KE3XKL starts monitoring on step 7.

An admitted member may send DATA only in a current generation’s named row. The controller polls, defers routine traffic, recalls it for a fresh grant, and closes intake. Broad-window hand-raises request admission. A decoded beacon makes the next assigned row count down locally.

Time-sensitive turn **#14** from KB7XFG overtakes the routine draft for **#16**. The held author keeps its text and reference while waiting. The new listener KE3XKL begins at #7. Separating sleeve continuity from the battery noise baseline while the battery station has little time.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 3,914.516 s | 1,634.902 s | 41.8% | 67.234 / 316.634 s | 1 / 2 | 2 / 0 |

The largest photo, #6, is 1,334 SCRIBE B. It occupies 270.192 lane-seconds including IDs on the successful pass. The longest continuous block is 22.516 s. First DATA to final ID spans 992.516 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 1,932 | KE3XKL | join | Start receiving with an empty local history. |
| 3,035.366 | WA4XAB | hold | New lead in, hum drops below the recorder meter. (working copy) |
| 3,104.516 | KA0XTT | defer routine | Leave a clear opportunity before the held routine entry. |
| 3,104.616 | KC2XDE | queue secondary draft | Second copy of Saved your earlier test at the same gain. |
| 3,105.716 | KC2XDE | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 3,193.683 | WA4XAB | edit queued draft | New lead in, hum drops below the recorder meter. |
| 3,195.116 | KA0XTT | recall deferred draft | Return the held entry to consideration; it still needs a new turn. |
| 3,914.516 | KA0XTT | close intake | End local traffic handling after the public close. |

## Traffic in order

### 1. KA0XTT → ALL · CQ

Repair net taking bench questions. Say what works before sending a drawing.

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
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 2. WA4XAB → ALL · chat line

Speaker is clean. Hum starts only when I plug the recorder in.

**directed text** · 72 SCRIBE B · 84 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #1 (a8a00bb8). Compose the stated turn and verify its addressee and cited evidence. Select #1 (reply), by KA0XTT.

Queued +404.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:07:52.000Z to 2026-06-27T16:08:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +462.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–2 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 3. KC2XDE → ALL · image

Could you label sleeve and tip on this sketch?

**by-value labeled wiring diagram** · 96 SCRIBE B · 108 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · reply #2 (8a704c40). Check labels and viewing direction before releasing the drawing. Select #2 (reply), by WA4XAB.

Queued +494.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:09:42.000Z to 2026-06-27T16:10:04.756Z. Retries 0.

Drawing labels · Jack tip → Recorder input

At submit: own position 1, shared position and ETA unknown. At +552.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Drawing shared → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Drawing shared → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Drawing shared → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Drawing shared → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–3 | Drawing shared → Hold a reply for a grant | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 4. KB7XFG → ALL · card

Saved your earlier test at the same gain.

**classic-l (1)** · 67 SCRIBE B · 79 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · Battery-powered recorder. References · reply #2 (8a704c40). Choose the card and its cited item. Select #2 (reply), by WA4XAB.

Queued +605.006 s. First attempt after **46.994 s**; successful start after 46.994 s. 2026-06-27T16:10:52.000Z to 2026-06-27T16:11:15.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +642.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Card exchanged → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Card exchanged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Card exchanged → Hold a reply for a grant | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Card exchanged → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–4 | Card exchanged → Hold a reply for a grant | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KA0XTT → ALL · chat line

Audio first, bench builder after the socket picture.

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #3 (3c8e3406). Compose the stated turn and verify its addressee and cited evidence. Select #3 (reply), by KC2XDE.

Queued +675.366 s. First attempt after **66.634 s**; successful start after 66.634 s. 2026-06-27T16:12:22.000Z to 2026-06-27T16:12:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +732.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 6. WA4XAB → ALL · image

Rear panel with the two adjacent jacks. The white ring marks LINE.

**by-value PNG study image** · 1334 SCRIBE B · 1478 logical link B · HF250 normal 223.392 s / HF250 flutter 607.488 s · ID 46.8 s.

Public comment · none. References · reply #3 (3c8e3406). Choose the pictured detail and review its channel cost. Select #3 (reply), by KC2XDE.

Queued +764.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:14:12.000Z to 2026-06-27T16:30:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +822.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–6 | Photo received → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–6 | Photo sent → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–6 | Photo received → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–6 | Photo received → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–6 | Photo received → Hold a reply for a grant | No queued turn |
| KE3XKL | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 7. KD5XHJ → ALL · chat line

That diagram puts the sleeve on the case. Was continuity measured?

**directed text** · 74 SCRIBE B · 86 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · quote #3 (3c8e3406). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE.

Queued +1,844.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:32:12.000Z to 2026-06-27T16:32:34.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,902.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–7 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 7 | Original unavailable → Read standalone or ask for context | No queued turn |

### 8. KE3XKL → ALL · chat line

Joined at the sleeve question. Which end makes the noise?

**directed text** · 68 SCRIBE B · 80 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · reply #7 (61b274dd). Compose the stated turn and verify its addressee and cited evidence. Select #7 (reply), by KD5XHJ.

Queued +1,955.126 s. First attempt after **46.874 s**; successful start after 46.874 s. 2026-06-27T16:33:22.000Z to 2026-06-27T16:33:44.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,992.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–8 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 7–8 | Conversation → Listen for the next turn | No queued turn |

### 9. KC2XDE → ALL · chat line

Recorder end. The sleeve test point is the bottom label on my drawing.

**directed text** · 77 SCRIBE B · 89 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · quote #3 (3c8e3406). Compose the stated turn and verify its addressee and cited evidence. Select #3 (quote), by KC2XDE.

Queued +2,024.886 s. First attempt after **67.114 s**; successful start after 67.114 s. 2026-06-27T16:34:52.000Z to 2026-06-27T16:35:14.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,082.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–9 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 7–9 | Original unavailable → Read standalone or ask for context | No queued turn |

### 10. WA4XAB → ALL · chat line

Open between recorder case and the sleeve with the lead removed.

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #7 (61b274dd). Compose the stated turn and verify its addressee and cited evidence. Select #7 (reply), by KD5XHJ.

Queued +2,115.006 s. First attempt after **86.994 s**; successful start after 86.994 s. 2026-06-27T16:36:42.000Z to 2026-06-27T16:37:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,172.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–10 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–10 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 7–10 | Conversation → Hold a reply for a grant | No queued turn |

### 11. KD5XHJ → ALL · image

Substitute lead with the shield landed at the plug, shown before fitting.

**by-value PNG study image** · 886 SCRIBE B · 982 logical link B · HF250 normal 148.928 s / HF250 flutter 404.992 s · ID 34.08 s.

Public comment · none. References · reply #5 (70b7a321). Choose the pictured detail and review its channel cost. Select #5 (reply), by KA0XTT.

Queued +2,224.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T16:37:52.000Z to 2026-06-27T16:48:44.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,262.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–11 | Photo received → Hold a reply for a grant | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–11 | Photo sent → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 7–11 | Original unavailable → Read standalone or ask for context | No queued turn |

### 12. KB7XFG → ALL · chat line

The saved run used batteries; repeat it with the same supply.

**directed text** · 70 SCRIBE B · 82 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · quote #4 (08f0cedc). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +2,925.126 s. First attempt after **86.874 s**; successful start after 86.874 s. 2026-06-27T16:50:12.000Z to 2026-06-27T16:50:35.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,982.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–12 | Conversation → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–12 | Conversation → Inspect the cited item | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 7–12 | Original unavailable → Read standalone or ask for context | No queued turn |

### 13. KA0XTT → ALL · chat line

Short time for the battery station. Hold the album pictures for one turn.

**directed text** · 73 SCRIBE B · 85 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #12 (3a12b3a2). Compose the stated turn and verify its addressee and cited evidence. Select #12 (reply), by KB7XFG.

Queued +3,035.366 s. First attempt after **46.634 s**; successful start after 46.634 s. 2026-06-27T16:51:22.000Z to 2026-06-27T16:51:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,072.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–13 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | Local draft 16 first in own outbox; await grant, ETA unknown |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–13 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 7–13 | Conversation → Hold a reply for a grant | No queued turn |

### 14. KB7XFG → ALL · chat line

Battery nearly flat. My baseline was minus 48 dB with no cable.

**directed text** · 78 SCRIBE B · 90 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · reply #13 (76d7ec34). State the time-sensitive fact in plain text at the first available turn. Select #13 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +3,104.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:52:52.000Z to 2026-06-27T16:53:15.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,162.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | Local draft 16 first in own outbox; await grant, ETA unknown |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 1–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KE3XKL | In · KB7XFG → ALL | Shared session / 7–14 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 15. KA0XTT → ALL · roger

Copied minus 48. Bench can take its turn.

**directed text** · 65 SCRIBE B · 77 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · ack #14 (808ead13). Read back only the fact actually copied. Select #14 (ack), by KB7XFG.

Queued +3,195.366 s. First attempt after **86.634 s**; successful start after 86.634 s. 2026-06-27T16:54:42.000Z to 2026-06-27T16:55:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,252.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | Local draft 16 first in own outbox; await grant, ETA unknown |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 7–15 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 16. WA4XAB → ALL · report

New lead in, hum drops below the recorder meter.

**signal-report (47)** · 49 SCRIBE B · 61 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #10 (2013a743). Compose the stated turn and verify its addressee and cited evidence. Select #10 (reply), by WA4XAB. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +3,035.366 s. First attempt after **316.634 s**; successful start after 316.634 s. 2026-06-27T16:55:52.000Z to 2026-06-27T16:56:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,342.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–16 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–16 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 7–16 | Conversation → Hold a reply for a grant | No queued turn |

### 17. KC2XDE → ALL · image

Revised drawing shows an isolated case and a separate sleeve.

**by-value labeled wiring diagram** · 99 SCRIBE B · 111 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · quote #3 (3c8e3406). Check labels and viewing direction before releasing the drawing. Select #3 (quote), by KC2XDE.

Queued +3,374.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:57:22.000Z to 2026-06-27T16:57:44.756Z. Retries 0.

Drawing labels · Sleeve → Cable return

At submit: own position 1, shared position and ETA unknown. At +3,432.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–17 | Drawing shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–17 | Drawing shared → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–17 | Drawing shared → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–17 | Drawing shared → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 1–17 | Drawing shared → Inspect the cited item | No queued turn |
| KE3XKL | In · KC2XDE → ALL | Shared session / 7–17 | Original unavailable → Read standalone or ask for context | No queued turn |

### 18. KD5XHJ → ALL · chat line

Mine matches the revised drawing. Want a close-up of the plug?

**directed text** · 75 SCRIBE B · 87 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · quote #11 (b10fd5ff). Compose the stated turn and verify its addressee and cited evidence. Select #11 (quote), by KD5XHJ.

Queued +3,465.006 s. First attempt after **86.994 s**; successful start after 86.994 s. 2026-06-27T16:59:12.000Z to 2026-06-27T16:59:34.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,522.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 1–18 | Conversation → Listen for the next turn | No queued turn |
| KE3XKL | In · KD5XHJ → ALL | Shared session / 7–18 | Conversation → Inspect the cited item | No queued turn |

### 19. WA4XAB → ALL · chat line

The first photo is enough. I can read the ring now.

**directed text** · 65 SCRIBE B · 77 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #18 (f6f16606). Compose the stated turn and verify its addressee and cited evidence. Select #18 (reply), by KD5XHJ.

Queued +3,575.126 s. First attempt after **46.874 s**; successful start after 46.874 s. 2026-06-27T17:00:22.000Z to 2026-06-27T17:00:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,612.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–19 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–19 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 7–19 | Conversation → Hold a reply for a grant | No queued turn |

### 20. KE3XKL → ALL · card

Filed the revised sleeve sketch with its measurement.

**classic-l (1)** · 60 SCRIBE B · 72 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.02 s.

Public comment · none. References · quote #17 (4772b582). Choose the card and its cited item. Select #17 (quote), by KC2XDE.

Queued +3,644.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T17:01:52.000Z to 2026-06-27T17:02:14.636Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,702.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KE3XKL → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | In · KE3XKL → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KC2XDE | In · KE3XKL → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · KE3XKL → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · KE3XKL → ALL | Shared session / 1–20 | Card exchanged → Inspect the cited item | No queued turn |
| KE3XKL | Out · KE3XKL → ALL | Shared session / 7–20 | Card exchanged → Listen for the next turn | No queued turn |

### 21. KA0XTT → ALL · chat line

Read back: battery test first, shield termination second, hum gone.

**directed text** · 75 SCRIBE B · 87 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #16 (caad0b58). Compose the stated turn and verify its addressee and cited evidence. Select #16 (reply), by WA4XAB.

Queued +3,734.886 s. First attempt after **87.114 s**; successful start after 87.114 s. 2026-06-27T17:03:42.000Z to 2026-06-27T17:04:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,792.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–21 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 1–21 | Conversation → Hold a reply for a grant | No queued turn |
| KE3XKL | In · KA0XTT → ALL | Shared session / 7–21 | Conversation → Hold a reply for a grant | No queued turn |

### 22. WA4XAB → ALL · 73

Correct. Thanks for keeping the two tests apart.

**73-closing (51)** · 50 SCRIBE B · 62 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #21 (2d812bda). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by KA0XTT.

Queued +3,844.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T17:04:52.000Z to 2026-06-27T17:05:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,882.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 1–22 | Closed → Open the local record | No queued turn |
| KE3XKL | In · WA4XAB → ALL | Shared session / 7–22 | Closed → Open the local record | No queued turn |

## Station timelines

Exact ordered intervals and local outbox overlays are in the JSON under `channel.station_timelines`. The channel skim draws those intervals on a common axis. Totals below are seconds at this desk; receiving may overlap time with an item in the outbox. Offline time is included under idle.

| Station | Queued | Waiting | Transmitting | Receiving | Idle |
|---|---:|---:|---:|---:|---:|
| KA0XTT | 4 | 510.134 | 822.452 | 812.45 | 1,765.48 |
| WA4XAB | 6 | 972.94 | 394.472 | 1,240.43 | 1,300.674 |
| KC2XDE | 3 | 169.466 | 80.448 | 1,554.454 | 2,107.148 |
| KB7XFG | 3 | 148.986 | 69.348 | 1,565.554 | 2,127.628 |
| KD5XHJ | 3 | 524.61 | 228.76 | 1,406.142 | 1,752.004 |
| KE3XKL | 2 | 79.364 | 45.272 | 838.3 | 2,949.58 |

## Local record

- After #6, WA4XAB records attachment at 2026-06-27T16:30:44.516Z. Keep the original rear-panel view with this repair.
- After #14, KA0XTT records observation at 2026-06-27T16:53:15.116Z. Battery nearly flat. My baseline was minus 48 dB with no cable.
- After #14, KB7XFG records measurement at 2026-06-27T16:53:15.116Z. File the battery baseline as minus 48 dB with no lead.
- After #17, KD5XHJ, KC2XDE records drawing at 2026-06-27T16:57:44.756Z. Link the isolated-case drawing to revision one.
- After #22, KA0XTT records session at 2026-06-27T17:05:14.516Z. Correct. Thanks for keeping the two tests apart.

Owner-only note after #22 (KA0XTT) · Bring the isolated lead to my next bench session.

[ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures) · [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf) · [SCRIBE QUILL receiver assumptions, gain, passband, drift and reference units](../../../quill/RECEIVER.md) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
