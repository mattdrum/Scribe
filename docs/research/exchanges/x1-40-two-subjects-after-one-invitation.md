# X1-40 · Two subjects after one invitation

[Group in the corpus](README.md) · [JSON fixture](x1-40-two-subjects-after-one-invitation.json) · [Two-screen study](index.html#X1-40)

A technical table splits into two topics. The host answers each original question after receiving both.

40 m · HF250 normal · -2 dB (2500 Hz) · drift -0.1 Hz/min. Independent callers arrive a turn apart.

Station | Role
--- | ---
KA0XTT | Open-table host
WA4XAB | Antenna builder
KC2XDE | Logbook keeper

Fresh scenario with no earlier contact in the local session.

**Operator decision.** The newest row is the wrong parent for the antenna answer. Select the older message explicitly.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> Open table, bring one question each

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 34 B content · 46 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply
KC2XDE | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · chat line

> How high was the loop at its lowest point?

Public comment · none

16:00:26.516–16:00:49.032 UTC · directed text · 68 B content · 80 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`cdfe65bb`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Conversation | Choose the antenna branch
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 | Conversation | Listen for the answer
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Conversation | Listen while KA0XTT has the turn

### 3. KC2XDE → KA0XTT · chat line

> Did you keep the UTC seconds in the log?

Public comment · none

16:00:53.032–16:01:15.788 UTC · directed text · 71 B content · 83 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

SCRIBE REF · reply #1 (`cdfe65bb`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 | Conversation | Keep the log question available while replying
WA4XAB | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 | Conversation | Listen while KA0XTT has the turn
KC2XDE | Out · KC2XDE → KA0XTT | Shared session · #1 #2 #3 | Conversation | Listen for the answer

### 4. KA0XTT → WA4XAB · chat line

> Bottom wire was two metres above the ground.

Public comment · none

16:01:19.788–16:01:42.304 UTC · directed text · 74 B content · 86 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #2 (`d86bbe48`) · root #1 (`cdfe65bb`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 | Conversation | Acknowledge loop height
KC2XDE | In · KA0XTT → WA4XAB | Shared session · #1 #2 #3 #4 | Conversation | Listen while WA4XAB has the turn

### 5. KA0XTT → KC2XDE · chat line

> Yes, I kept seconds for the simultaneous card test.

Public comment · none

16:01:46.304–16:02:08.820 UTC · directed text · 82 B content · 94 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #3 (`e5628dca`) · root #1 (`cdfe65bb`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Conversation | Listen while KC2XDE has the turn
KC2XDE | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Conversation | Acknowledge UTC precision

### 6. WA4XAB → KA0XTT · roger

> Height copied, thanks

Public comment · none

16:02:12.820–16:02:35.336 UTC · directed text · 62 B content · 74 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #4 (`dd70b024`) · root #1 (`cdfe65bb`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Listen for confirmation or the next turn
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 | Copy acknowledged | Listen while KA0XTT has the turn

### 7. KC2XDE → KA0XTT · roger

> Seconds copied

Public comment · none

16:02:39.336–16:03:02.092 UTC · directed text · 61 B content · 73 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

SCRIBE REF · reply #5 (`07682253`) · root #1 (`cdfe65bb`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Listen while KA0XTT has the turn
KC2XDE | Out · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Listen for confirmation or the next turn

### 8. KA0XTT → ALL · 73

> 73 from the table

Public comment · none

16:03:06.092–16:03:28.608 UTC · 73-closing (51) · 37 B content · 49 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`cdfe65bb`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Return to band activity
WA4XAB | In · KA0XTT → ALL | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Close this conversation
KC2XDE | In · KA0XTT → ALL | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Close this conversation

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#8 | 16:03:28.608 | KA0XTT, WA4XAB, KC2XDE | session | Preserve both question/answer branches and their receipts.

After the trace, KA0XTT adds a private note. “Pin reply-to-message beside the free-text composer.”

## Operating sources

- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
