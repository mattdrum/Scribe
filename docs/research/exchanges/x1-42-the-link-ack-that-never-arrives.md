# X1-42 · The link ACK that never arrives

[Failures in the corpus](README.md) · [JSON fixture](x1-42-the-link-ack-that-never-arrives.json) · [Two-screen study](index.html#X1-42)

A completed contact is already in both logs. A card fits one compact DATA fragment. A lost transport ACK prompts a byte-identical retry.

20 m · HF250 normal · -3 dB (2500 Hz) · drift +0.2 Hz/min. The reverse control burst falls in a deep notch.

Station | Role
--- | ---
KA0XTT | Card sender
WA4XAB | Receiving station

An earlier completed QSO is in both logs. The card starts a fresh bound transfer.

**Operator decision.** The sender cannot see a private receive event. The receiver can have the card while the sender still sees unconfirmed.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · card

> Blue hour

**Public comment** · Good contact.

16:00:00.000–16:00:22.516 UTC · classic-l (1) · 51 B content · 97 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 42001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Card sent · unconfirmed | Wait for link ACK
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Card received | Return bitmap for this transfer

### 2. WA4XAB → KA0XTT · link ACK

> Complete bitmap

Public comment · none

16:00:26.516–16:00:36.488 UTC · QUILL selective bitmap ACK · 15 B control · 15 B link · HF250 normal 6.072 s · ID tail 3.9 s.

Bitmap `0x0001` for the transfer at #1.

Operator · Inspect the receive bitmap in the simulation and return it for this bound transfer.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Energy detected · no valid decode | KA0XTT/WA4XAB · #1 | Card sent · unconfirmed | Wait for link ACK
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 | Receipt returned | Return to listening

### 3. KA0XTT → LOCAL · timeout

> No ACK in the return window. Keep transfer binding and offer retry.

Public comment · none

16:01:10.488–16:01:10.488 UTC · Local observation · 0 B content · 0 B link · HF250 normal 0 s · ID tail 0 s.

Operator · No ACK in the return window. Keep transfer binding and offer retry.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Local action · no burst | KA0XTT/WA4XAB · #1 | Link unconfirmed | Decide whether to retry the same transfer
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 | Receipt returned | Return to listening

### 4. KA0XTT → WA4XAB · repeat

> Repeat original card bytes and transfer ID.

Public comment · none

16:01:14.488–16:01:37.004 UTC · Original compact DATA · 51 B content · 97 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 42001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Repeat original card bytes and transfer ID.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Repeat sent | Wait for receipt
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Duplicate reception | Keep one copy and return current bitmap

### 5. WA4XAB → KA0XTT · link ACK

> Complete bitmap after duplicate

Public comment · none

16:01:41.004–16:01:50.976 UTC · QUILL selective bitmap ACK · 15 B control · 15 B link · HF250 normal 6.072 s · ID tail 3.9 s.

Bitmap `0x0001` for the transfer at #1.

Operator · Inspect the receive bitmap in the simulation and return it for this bound transfer.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 | Link confirmed | File transfer receipt
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 | Receipt returned | Return to listening

## Log and private notes

All entries below use 2026-06-27 UTC, 20 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#1 | 16:00:22.516 | WA4XAB | attachment | Deliver card once against the earlier contact.
#5 | 16:01:50.976 | KA0XTT | attachment | Mark transfer link-confirmed. No second QSO and no claim that B read the card.

After the trace, KA0XTT adds a private note. “The second receipt was a link bitmap.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
