# X1-46 · A duplicate reaches the inbox

[Failures in the corpus](README.md) · [JSON fixture](x1-46-a-duplicate-reaches-the-inbox.json) · [Two-screen study](index.html#X1-46)

The same bound DATA arrives again before its completion record expires. The receiver already filed a copy.

40 m · HF250 normal · -2 dB (2500 Hz) · drift +0 Hz/min. Clean path with a delayed repeat in the simulation.

Station | Role
--- | ---
KA0XTT | Bulletin author
WA4XAB | Bulletin recipient

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Text equality alone is insufficient for deduplication. Preserve a second decode in diagnostics.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> Practice meeting moved to the small room

Public comment · none

16:00:00.000–16:00:22.516 UTC · directed text · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 46001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | File one bulletin or acknowledge this copy

### 2. KA0XTT → WA4XAB · repeat

> Repeat the same DATA under its original transfer binding.

Public comment · none

16:00:26.516–16:00:49.032 UTC · Original compact DATA · 57 B content · 103 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 46001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Repeat the same DATA under its original transfer binding.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Repeat sent | Wait for receipt
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Duplicate reception | Keep one copy and return current bitmap

### 3. WA4XAB → KA0XTT · roger

> Copied the room change once

Public comment · none

16:00:53.032–16:01:15.548 UTC · directed text · 59 B content · 105 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 46001 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #1 (`81c047bc`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #3 | Copy acknowledged | Close once the room change is copied
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #3 | Copy acknowledged | Listen for confirmation or the next turn

### 4. KA0XTT → WA4XAB · 73

> Thanks for confirming, 73

Public comment · none

16:01:19.548–16:01:42.064 UTC · 73-closing (51) · 47 B content · 93 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 46004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #3 (`cba95b4e`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #3 #4 | Closed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #3 #4 | Closed | Close this conversation

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#1 | 16:00:22.516 | WA4XAB | traffic | File one bulletin.
#2 | 16:00:49.032 | WA4XAB | diagnostic | Second receipt of the completed transfer. Increment receive count only.

After the trace, WA4XAB adds a private note. “One item on the noticeboard despite two decodes.”

## Operating sources

- [SCRIBE QUILL M2 file replay, incomplete transfers and lost ACKs](../../../quill/modem/M2.md)
- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
