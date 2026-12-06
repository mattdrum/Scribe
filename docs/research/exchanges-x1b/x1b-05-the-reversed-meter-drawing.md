# X1b-05 · The reversed meter drawing

A homebrew group circulates revisions to a meter harness. A drawn connection is challenged against a photograph before anyone adopts the revision.

20 m · HF250 normal · -2 dB (2500 Hz reference) · drift 0.5 Hz/min. Slow shallow fade between turns; collision losses explicitly scripted.

KA0XTT (Workshop chair) · WA4XAB (Diagram author) · KC2XDE (Meter reader) · KB7XFG (Cable builder) · KD5XHJ (Later reviewer)

[Channel skim](index.html#x1b-05) · [Machine-readable trace](x1b-05-the-reversed-meter-drawing.json) · [Timing and visibility rules](README.md)

## Operating the channel

Known fictional identities, common group receive context. KD5XHJ starts monitoring on step 5.

An admitted member may send DATA only in a current generation’s named row. The controller polls, defers routine traffic, recalls it for a fresh grant, and closes intake. Broad-window hand-raises request admission. A decoded beacon makes the next assigned row count down locally.

Time-sensitive turn **#15** from KC2XDE overtakes the routine draft for **#18**. The held author keeps its text and reference while waiting. The new listener KD5XHJ begins at #5. Wire side and mating side reverse the view. Hold the revision until the lead orientation is checked.

| Active time | Channel occupied | Utilization | Median / p95 to first attempt | Collision episodes / failed attempts | Retried joins / documents |
|---:|---:|---:|---:|---:|---:|
| 4,274.516 s | 1,798.086 s | 42.1% | 67.234 / 317.234 s | 0 / 0 | 0 / 0 |

The largest photo, #4, is 1,298 SCRIBE B. It occupies 277.392 lane-seconds including IDs on the successful pass. The longest continuous block is 23.116 s. First DATA to final ID spans 1,033.116 s. Failed attempts, if present, are itemized in the channel ledger.

## Outbox and control decisions

Times in these tables are seconds from 2026-06-27 16:00:00Z. The JSON includes exact UTC for message boundaries. Each eligible interval is half open. An ETA of “unknown” is what a waiting operator sees until there is an actual grant or clear-channel opportunity.

| Time (s) | Station | Action | Draft or observation |
|---:|---|---|---|
| 1,462 | KD5XHJ | join | Start receiving with an empty local history. |
| 3,195.126 | KB7XFG | hold | Add the viewing arrow to the cable drawing as well. (working copy) |
| 3,304.516 | KA0XTT | defer routine | Open the advertised request window; keep routine turns pending. |
| 3,304.616 | WA4XAB | queue secondary draft | Second copy of Harness face from the mating side. Pin one marked with a dot. |
| 3,305.716 | WA4XAB | cancel secondary draft | Remove duplicate from local outbox; retain the first copy. |
| 3,533.95 | KA0XTT | decode traffic request | KB7XFG requested bulk service. Urgency unknown. |
| 3,541.95 | KA0XTT | decode traffic request | KC2XDE requested chat service. Urgency unknown. |
| 3,543.563 | KB7XFG | edit queued draft | Add the viewing arrow to the cable drawing as well. |
| 3,600 | KA0XTT | assign open row | KC2XDE selected: chat then FIFO at open floor. |
| 3,644.756 | KA0XTT | recall deferred draft | Keep the decoded request pending for the first open row after the response polls. |
| 3,870 | KA0XTT | assign open row | KB7XFG selected: aged pending request at return to floor. |
| 4,274.516 | KA0XTT | close intake | End local traffic handling after the public close. |

### What the chair heard

Two bound stations use the advertised broad window. Each request carries 8 bytes plus 4 assumed framing bytes. The chair learns urgency only after it receives the selected public text.

| Request decoded (+s) | Bound station | Sequence | Heard intent / demand (16 B units) |
|---:|---|---:|---|
| 3,533.95 | KB7XFG | 18 | bulk / 6 |
| 3,541.95 | KC2XDE | 15 | chat / 6 |

Cycle 40 (+3,600 s) grants KC2XDE request 15. Eligible requests in service order: [15, 18]. Rule: chat then FIFO at open floor.

Cycle 43 (+3,870 s) grants KB7XFG request 18. Eligible requests in service order: [18]. Rule: aged pending request at return to floor.

## Traffic in order

### 1. KA0XTT → ALL · CQ

Meter workshop open. Trace the harness with the power disconnected.

**cq-net (45)** · 47 SCRIBE B · 59 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · —. Compose the stated turn and verify its addressee and cited evidence.

Queued +0.25 s. First attempt after **111.75 s**; successful start after 111.75 s. 2026-06-27T16:01:52.000Z to 2026-06-27T16:02:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +101.448 s: Current decoded grant; next grants unknown. ETA 10.552 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 2. WA4XAB → ALL · image

Revision one, movement positive to red socket.

**by-value labeled wiring diagram** · 90 SCRIBE B · 102 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #1 (c9da41a2). Check labels and viewing direction before releasing the drawing. Select #1 (reply), by KA0XTT.

Queued +134.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:03:22.000Z to 2026-06-27T16:03:44.516Z. Retries 0.

Drawing labels · Meter positive → Red socket

At submit: own position 1, shared position and ETA unknown. At +192.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–2 | Drawing shared → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–2 | Drawing shared → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–2 | Drawing shared → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–2 | Drawing shared → Hold a reply for a grant | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 3. KC2XDE → ALL · report

On our unpowered sample red lands at the return pad.

**signal-report (47)** · 51 SCRIBE B · 63 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · reply #2 (487ee1bf). Compose the stated turn and verify its addressee and cited evidence. Select #2 (reply), by WA4XAB.

Queued +224.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T16:05:12.000Z to 2026-06-27T16:05:34.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +282.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–3 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–3 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 4. KB7XFG → ALL · image

Harness face from the mating side. Pin one marked with a dot.

**by-value PNG study image** · 1298 SCRIBE B · 1442 logical link B · HF250 normal 223.392 s / HF250 flutter 607.488 s · ID 54 s.

Public comment · none. References · reply #2 (487ee1bf). Choose the pictured detail and review its channel cost. Select #2 (reply), by WA4XAB.

Queued +335.006 s. First attempt after **46.994 s**; successful start after 46.994 s. 2026-06-27T16:06:22.000Z to 2026-06-27T16:23:35.116Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +372.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–4 | Photo received → Hold a reply for a grant | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–4 | Photo sent → Listen for the next turn | No queued turn |
| KD5XHJ | No reception | Offline / — | Offline → Start listening when present | No queued turn |

### 5. KA0XTT → ALL · chat line

Mating side copied. Did revision one show the wire side?

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #4 (f1a5cbc6). Compose the stated turn and verify its addressee and cited evidence. Select #4 (quote), by KB7XFG.

Queued +1,415.366 s. First attempt after **46.634 s**; successful start after 46.634 s. 2026-06-27T16:24:22.000Z to 2026-06-27T16:24:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,452.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–5 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–5 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5 | Original unavailable → Read standalone or ask for context | No queued turn |

### 6. KD5XHJ → ALL · chat line

Joining at the orientation question. Which connector is disputed?

**directed text** · 71 SCRIBE B · 83 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · reply #5 (6dfc6b4f). Compose the stated turn and verify its addressee and cited evidence. Select #5 (reply), by KA0XTT.

Queued +1,484.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:25:52.000Z to 2026-06-27T16:26:14.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,542.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–6 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 5–6 | Conversation → Listen for the next turn | No queued turn |

### 7. WA4XAB → ALL · chat line

Meter harness on the left. I drew it from the wire side.

**directed text** · 67 SCRIBE B · 79 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #2 (487ee1bf). Compose the stated turn and verify its addressee and cited evidence. Select #2 (quote), by WA4XAB.

Queued +1,575.126 s. First attempt after **86.874 s**; successful start after 86.874 s. 2026-06-27T16:27:42.000Z to 2026-06-27T16:28:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,632.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–7 | Conversation → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–7 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 5–7 | Original unavailable → Read standalone or ask for context | No queued turn |

### 8. KB7XFG → ALL · image

Mating face, dot next to pin one, return on pin two.

**by-value labeled wiring diagram** · 96 SCRIBE B · 108 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · quote #4 (f1a5cbc6). Check labels and viewing direction before releasing the drawing. Select #4 (quote), by KB7XFG.

Queued +1,684.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T16:28:52.000Z to 2026-06-27T16:29:15.116Z. Retries 0.

Drawing labels · Pin 2 → Return

At submit: own position 1, shared position and ETA unknown. At +1,722.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–8 | Drawing shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–8 | Drawing shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–8 | Drawing shared → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–8 | Drawing shared → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 5–8 | Original unavailable → Read standalone or ask for context | No queued turn |

### 9. KC2XDE → ALL · chat line

That matches continuity from pin two to the return pad.

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · quote #8 (c1041568). Compose the stated turn and verify its addressee and cited evidence. Select #8 (quote), by KB7XFG.

Queued +1,755.366 s. First attempt after **66.634 s**; successful start after 66.634 s. 2026-06-27T16:30:22.000Z to 2026-06-27T16:30:44.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,812.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–9 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–9 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 5–9 | Conversation → Inspect the cited item | No queued turn |

### 10. WA4XAB → ALL · image

Proposed revision two, arrow marks viewing side.

**by-value labeled wiring diagram** · 100 SCRIBE B · 112 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · supersede #2 (487ee1bf234f6692). Check labels and viewing direction before releasing the drawing. Select #2 (supersede), by WA4XAB.

Queued +1,845.006 s. First attempt after **86.994 s**; successful start after 86.994 s. 2026-06-27T16:32:12.000Z to 2026-06-27T16:32:34.516Z. Retries 0.

Drawing labels · Pin 2 return → Return pad

At submit: own position 1, shared position and ETA unknown. At +1,902.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–10 | Correction proposed → Review the proposed change beside its source | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–10 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–10 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–10 | Correction proposed → Review the proposed change beside its source | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 5–10 | Original unavailable → Read standalone or ask for context | No queued turn |

### 11. KA0XTT → ALL · chat line

Hold both drawings until the bench checks the other pin.

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #10 (38ab9eda). Compose the stated turn and verify its addressee and cited evidence. Select #10 (reply), by WA4XAB.

Queued +1,954.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T16:33:22.000Z to 2026-06-27T16:33:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +1,992.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–11 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–11 | Conversation → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5–11 | Conversation → Hold a reply for a grant | No queued turn |

### 12. KD5XHJ → ALL · image

Our spare harness showing the pin-one mark.

**by-value PNG study image** · 1289 SCRIBE B · 1433 logical link B · HF250 normal 223.392 s / HF250 flutter 607.488 s · ID 51.12 s.

Public comment · none. References · quote #8 (c1041568). Choose the pictured detail and review its channel cost. Select #8 (quote), by KB7XFG.

Queued +2,024.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T16:34:52.000Z to 2026-06-27T16:51:44.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +2,082.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–12 | Photo received → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–12 | Photo received → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–12 | Photo received → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–12 | Photo received → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 5–12 | Photo sent → Listen for the next turn | No queued turn |

### 13. KD5XHJ → ALL · chat line

I can open the revision; the first drawing is still missing here.

**directed text** · 71 SCRIBE B · 83 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.26 s.

Public comment · none. References · quote #10 (38ab9eda). Compose the stated turn and verify its addressee and cited evidence. Select #10 (quote), by WA4XAB.

Queued +3,105.126 s. First attempt after **66.874 s**; successful start after 66.874 s. 2026-06-27T16:52:52.000Z to 2026-06-27T16:53:14.876Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,162.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| WA4XAB | In · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KD5XHJ → ALL | Shared session / 1–13 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | Out · KD5XHJ → ALL | Shared session / 5–13 | Conversation → Listen for the next turn | No queued turn |

### 14. KA0XTT → ALL · chat line

Break before the long annotated scan. Any time-sensitive correction?

**directed text** · 74 SCRIBE B · 86 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #12 (4cc4d5b0). Compose the stated turn and verify its addressee and cited evidence. Select #12 (reply), by KD5XHJ.

Queued +3,195.126 s. First attempt after **86.874 s**; successful start after 86.874 s. 2026-06-27T16:54:42.000Z to 2026-06-27T16:55:04.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,252.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–14 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–14 | Conversation → Hold a reply for a grant | Local draft 18 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5–14 | Conversation → Hold a reply for a grant | No queued turn |

### 15. KC2XDE → ALL · chat line

Stop the comparison for a moment. My leads were swapped on the first reading.

**directed text** · 83 SCRIBE B · 95 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · reply #14 (e11636d7). State the time-sensitive fact in plain text at the first available turn. Select #14 (reply), by KA0XTT. Leave time for the named desk to read it back.

Queued +3,304.766 s. First attempt after **317.234 s**; successful start after 317.234 s. 2026-06-27T17:00:22.000Z to 2026-06-27T17:00:44.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,612.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–15 | Priority traffic → Hold routine traffic for a read-back | Local draft 18 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 5–15 | Priority traffic → Hold routine traffic for a read-back | No queued turn |

### 16. KA0XTT → ALL · roger

Both readings flagged for review. Repeat with the lead colors recorded.

**directed text** · 74 SCRIBE B · 86 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · ack #15 (cbc699a5). Read back only the fact actually copied. Select #15 (ack), by KC2XDE.

Queued +3,645.006 s. First attempt after **66.994 s**; successful start after 66.994 s. 2026-06-27T17:01:52.000Z to 2026-06-27T17:02:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,702.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–16 | Copy acknowledged → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–16 | Copy acknowledged → Hold a reply for a grant | Local draft 18 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5–16 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 17. KC2XDE → ALL · report

Black on return, red on pin two. Continuity verified with power off.

**signal-report (47)** · 58 SCRIBE B · 70 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.14 s.

Public comment · none. References · reply #15 (cbc699a5). Compose the stated turn and verify its addressee and cited evidence. Select #15 (reply), by KC2XDE.

Queued +3,734.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T17:03:42.000Z to 2026-06-27T17:04:04.756Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,792.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KC2XDE → ALL | Shared session / 1–17 | Conversation → Hold a reply for a grant | No queued turn |
| WA4XAB | In · KC2XDE → ALL | Shared session / 1–17 | Conversation → Hold a reply for a grant | No queued turn |
| KC2XDE | Out · KC2XDE → ALL | Shared session / 1–17 | Conversation → Listen for the next turn | No queued turn |
| KB7XFG | In · KC2XDE → ALL | Shared session / 1–17 | Conversation → Hold a reply for a grant | Local draft 18 first in own outbox; await grant, ETA unknown |
| KD5XHJ | In · KC2XDE → ALL | Shared session / 5–17 | Conversation → Hold a reply for a grant | No queued turn |

### 18. KB7XFG → ALL · image

Add the viewing arrow to the cable drawing as well.

**by-value labeled wiring diagram** · 96 SCRIBE B · 108 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 4.5 s.

Public comment · none. References · quote #10 (38ab9eda). Check labels and viewing direction before releasing the drawing. Select #10 (quote), by WA4XAB. Keep this draft queued while the short-time turn goes first; release the edited copy.

Queued +3,195.126 s. First attempt after **696.874 s**; successful start after 696.874 s. 2026-06-27T17:04:52.000Z to 2026-06-27T17:05:15.116Z. Retries 0.

Drawing labels · Mating face → Pin 2 return

At submit: own position 1, shared position and ETA unknown. At +3,882.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · KB7XFG → ALL | Shared session / 1–18 | Drawing shared → Inspect the cited item | No queued turn |
| WA4XAB | In · KB7XFG → ALL | Shared session / 1–18 | Drawing shared → Inspect the cited item | No queued turn |
| KC2XDE | In · KB7XFG → ALL | Shared session / 1–18 | Drawing shared → Inspect the cited item | No queued turn |
| KB7XFG | Out · KB7XFG → ALL | Shared session / 1–18 | Drawing shared → Listen for the next turn | No queued turn |
| KD5XHJ | In · KB7XFG → ALL | Shared session / 5–18 | Drawing shared → Inspect the cited item | No queued turn |

### 19. WA4XAB → ALL · card

Meter lead check saved with revision two.

**classic-l (1)** · 56 SCRIBE B · 68 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #17 (dbd9c82c). Choose the card and its cited item. Select #17 (quote), by KC2XDE.

Queued +3,915.366 s. First attempt after **66.634 s**; successful start after 66.634 s. 2026-06-27T17:06:22.000Z to 2026-06-27T17:06:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +3,972.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–19 | Card exchanged → Inspect the cited item | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 5–19 | Card exchanged → Inspect the cited item | No queued turn |

### 20. KA0XTT → ALL · chat line

Local workshop copy now uses the checked viewing arrow.

**directed text** · 69 SCRIBE B · 81 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · quote #18 (ab3f7ddc). Compose the stated turn and verify its addressee and cited evidence. Select #18 (quote), by KB7XFG.

Queued +4,004.766 s. First attempt after **87.234 s**; successful start after 87.234 s. 2026-06-27T17:08:12.000Z to 2026-06-27T17:08:34.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,062.472 s: Current decoded grant; next grants unknown. ETA 29.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | Out · KA0XTT → ALL | Shared session / 1–20 | Conversation → Listen for the next turn | No queued turn |
| WA4XAB | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KC2XDE | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KB7XFG | In · KA0XTT → ALL | Shared session / 1–20 | Conversation → Inspect the cited item | No queued turn |
| KD5XHJ | In · KA0XTT → ALL | Shared session / 5–20 | Conversation → Inspect the cited item | No queued turn |

### 21. WA4XAB → ALL · roger

Agreed; retain the original beside the correction.

**directed text** · 64 SCRIBE B · 76 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · ack #20 (b752fae9). Read back only the fact actually copied. Select #20 (ack), by KA0XTT.

Queued +4,114.766 s. First attempt after **47.234 s**; successful start after 47.234 s. 2026-06-27T17:09:22.000Z to 2026-06-27T17:09:44.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,152.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

| Station | Band activity | Focus / visible steps | Indicator → suggested action | Outbox |
|---|---|---|---|---|
| KA0XTT | In · WA4XAB → ALL | Shared session / 1–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| WA4XAB | Out · WA4XAB → ALL | Shared session / 1–21 | Copy acknowledged → Listen for the next turn | No queued turn |
| KC2XDE | In · WA4XAB → ALL | Shared session / 1–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KB7XFG | In · WA4XAB → ALL | Shared session / 1–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |
| KD5XHJ | In · WA4XAB → ALL | Shared session / 5–21 | Copy acknowledged → Hold a reply for a grant | No queued turn |

### 22. KA0XTT → ALL · 73

Workshop closed, harness remains disconnected.

**73-closing (51)** · 51 SCRIBE B · 63 logical link B · HF250 normal 18.616 s / HF250 flutter 50.624 s · ID 3.9 s.

Public comment · none. References · reply #21 (e3b2d3d6). Compose the stated turn and verify its addressee and cited evidence. Select #21 (reply), by WA4XAB.

Queued +4,184.766 s. First attempt after **67.234 s**; successful start after 67.234 s. 2026-06-27T17:10:52.000Z to 2026-06-27T17:11:14.516Z. Retries 0.

At submit: own position 1, shared position and ETA unknown. At +4,242.472 s: Current decoded grant; next grants unknown. ETA 9.528 s.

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
| KA0XTT | 6 | 374.962 | 932.204 | 865.882 | 2,095.468 |
| WA4XAB | 5 | 268.11 | 118.43 | 1,679.656 | 2,203.32 |
| KC2XDE | 4 | 434.872 | 97.114 | 1,700.972 | 2,037.558 |
| KB7XFG | 3 | 1,104.61 | 330.074 | 1,468.012 | 1,368.82 |
| KD5XHJ | 3 | 707.498 | 320.264 | 852.052 | 2,391.702 |

## Local record

- After #10, WA4XAB records proposal at 2026-06-27T16:32:34.516Z. Record revision two alongside the original drawing.
- After #15, KA0XTT records observation at 2026-06-27T17:00:44.756Z. Stop the comparison for a moment. My leads were swapped on the first reading.
- After #15, KC2XDE records measurement at 2026-06-27T17:00:44.756Z. Flag the swapped-lead reading for review.
- After #17, KC2XDE, KB7XFG records measurement at 2026-06-27T17:04:04.756Z. File the checked continuity reading with lead orientation.
- After #20, KA0XTT records amendment at 2026-06-27T17:08:34.516Z. Adopt the checked viewing arrow in the workshop copy.
- After #22, KA0XTT records session at 2026-06-27T17:11:14.516Z. Workshop closed, harness remains disconnected.

Owner-only note after #22 (KA0XTT) · Mark my own test leads before next Thursday.

[ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures) · [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf) · [SCRIBE QUILL receiver assumptions, gain, passband, drift and reference units](../../../quill/RECEIVER.md) · [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [QUILL hand-raise and scheduling research](../../../quill/research/net/README.md) · [Compact DATA research](../../../quill/research/net/COMPACT.md)
