# X1-43 · A photo is missing its last fragment

[Failures in the corpus](README.md) · [JSON fixture](x1-43-a-photo-is-missing-its-last-fragment.json) · [Two-screen study](index.html#X1-43)

The sender has a thumbnail of a field antenna. The receiver keeps verified fragments while waiting for the last one.

40 m · HF250 normal · -3 dB (2500 Hz) · drift +0.4 Hz/min. A short deep fade clips the last DATA burst.

Station | Role
--- | ---
KA0XTT | Image sender
WA4XAB | Album keeper

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A progress preview cannot be a SCRIBE reply target. Keep the missing fragment bitmap separate from the content hash.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> One small field photo for your album?

Public comment · none

16:00:00.000–16:00:22.516 UTC · directed text · 60 B content · 106 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 43001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Reply to this line

### 2. WA4XAB → KA0XTT · reply

> Ready for the thumbnail

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 49 B content · 95 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 43001 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`a9d507d2`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Review image airtime before sending
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · image

> Field antenna against the evening sky.

Public comment · none

16:00:53.032–16:02:30.012 UTC · by-value PNG thumbnail · 469 B content · 563 B link · HF250 normal 93.08 s · HF250 flutter 253.12 s · ID tail 3.9 s.

QUILL DIRECT 43003 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`28418eb5`)

Operator · Choose the attachment, check its caption and airtime, then address it.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Image sent · unconfirmed | Wait for receive bitmap
WA4XAB | KA0XTT · 4/5 fragments | KA0XTT/WA4XAB · #1 #2 | Incomplete transfer | Review bitmap and request the final fragment

### 4. WA4XAB → KA0XTT · link ACK

> Partial bitmap, last fragment missing

Public comment · none

16:02:34.012–16:02:43.984 UTC · QUILL selective bitmap ACK · 15 B control · 15 B link · HF250 normal 6.072 s · ID tail 3.9 s.

Bitmap `0x000f` for the transfer at #3.

Operator · Inspect the receive bitmap in the simulation and return it for this bound transfer.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 | Missing fragment | Offer missing fragment only
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Missing fragment | Await last fragment

### 5. KA0XTT → WA4XAB · fragment repair

> Resend only the missing last fragment.

Public comment · none

16:02:47.984–16:03:10.500 UTC · Missing compact DATA fragment · 55 B fragment body · 67 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 43003 · KA0XTT → WA4XAB · zero relay hops.

Fragment 5 of 5 from #3.

Operator · Resend only the missing last fragment.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Repair sent | Wait for full bitmap
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Image complete | Check whole-object CRC and return full bitmap

### 6. WA4XAB → KA0XTT · link ACK

> Complete bitmap after whole-object CRC

Public comment · none

16:03:14.500–16:03:24.472 UTC · QUILL selective bitmap ACK · 15 B control · 15 B link · HF250 normal 6.072 s · ID tail 3.9 s.

Bitmap `0x001f` for the transfer at #3.

Operator · Inspect the receive bitmap in the simulation and return it for this bound transfer.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 | Link confirmed | File transfer receipt
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 | Receipt returned | Return to listening

### 7. WA4XAB → KA0XTT · roger

> I can see the antenna now.

Public comment · none

16:03:28.472–16:03:50.988 UTC · directed text · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 43003 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`e9aacf3c`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #7 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #7 | Copy acknowledged | Listen for confirmation or the next turn

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:03:10.500 | WA4XAB | attachment | Save one admitted image after the repair and full integrity check.
#6 | 16:03:24.472 | KA0XTT | attachment | Link confirmation for the repaired transfer.

After the trace, WA4XAB adds a private note. “Did not attach the fragment preview to the log.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
