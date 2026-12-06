# X1-37 · Taking turns around the table

[Group in the corpus](README.md) · [JSON fixture](x1-37-taking-turns-around-the-table.json) · [Two-screen study](index.html#X1-37)

The first operator names the order. Each participant passes the turn explicitly so silence is unambiguous.

80 m · HF250 normal · -2 dB (2500 Hz) · drift +0.1 Hz/min. Three regional stations hear one another.

Station | Role
--- | ---
KA0XTT | Round-table opener
WA4XAB | Garden portable
KC2XDE | Workshop station

Fresh scenario with no earlier contact in the local session.

**Operator decision.** An addressed reply can still belong to the shared round table. Show whose turn it is.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> Evening table, garden then workshop, back to me.

Public comment · none

16:00:00.000–16:00:22.516 UTC · cq (40) · 40 B content · 52 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for WA4XAB
WA4XAB | In · KA0XTT → ALL | Shared session · #1 | Invitation | Take the named turn
KC2XDE | In · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for WA4XAB

### 2. WA4XAB → KA0XTT · reply

> Garden in. First peas came up today. Over to workshop.

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 62 B content · 74 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`cbfbca4b`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Caller selected | Listen for KC2XDE
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 | Caller selected | Listen for KC2XDE
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Caller selected | Take the named turn

### 3. KC2XDE → WA4XAB · chat line

> Workshop here. The light timer worked. Back to the opener.

Public comment · none

16:00:53.032–16:01:15.788 UTC · directed text · 75 B content · 87 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

SCRIBE REF · reply #2 (`176b137a`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → WA4XAB | Shared session · #1 #2 #3 | Conversation | Take the named turn
WA4XAB | In · KC2XDE → WA4XAB | Shared session · #1 #2 #3 | Conversation | Listen for KA0XTT
KC2XDE | Out · KC2XDE → WA4XAB | Shared session · #1 #2 #3 | Conversation | Listen for KA0XTT

### 4. KA0XTT → KC2XDE · chat line

> Thanks both. One more round? Garden take it.

Public comment · none

16:01:19.788–16:01:42.304 UTC · directed text · 79 B content · 91 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #3 (`963a413f`) · root #1 (`cbfbca4b`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 | Conversation | Listen for WA4XAB
WA4XAB | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 | Conversation | Take the named turn
KC2XDE | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 | Conversation | Listen for WA4XAB

### 5. WA4XAB → KA0XTT · chat line

> Just planted the second row. Workshop, any more?

Public comment · none

16:01:46.304–16:02:08.820 UTC · directed text · 77 B content · 89 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #4 (`f8182cf6`) · root #1 (`cbfbca4b`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Conversation | Listen for KC2XDE
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Conversation | Listen for KC2XDE
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 | Conversation | Take the named turn

### 6. KC2XDE → WA4XAB · chat line

> Nothing further. Back to opener.

Public comment · none

16:02:12.820–16:02:35.576 UTC · directed text · 70 B content · 82 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 4.14 s.

SCRIBE REF · reply #5 (`53ae5d93`) · root #1 (`cbfbca4b`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 | Conversation | Take the named turn
WA4XAB | In · KC2XDE → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 | Conversation | Listen for KA0XTT
KC2XDE | Out · KC2XDE → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 | Conversation | Listen for KA0XTT

### 7. KA0XTT → ALL · 73

> Closing the table. 73 everyone.

Public comment · none

16:02:39.576–16:03:02.092 UTC · 73-closing (51) · 48 B content · 60 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

SCRIBE REF · reply #6 (`5b8f3f5c`) · root #1 (`cbfbca4b`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 #2 #3 #4 #5 #6 #7 | Closed | Return to band activity
WA4XAB | In · KA0XTT → ALL | Shared session · #1 #2 #3 #4 #5 #6 #7 | Closed | Close this conversation
KC2XDE | In · KA0XTT → ALL | Shared session · #1 #2 #3 #4 #5 #6 #7 | Closed | Close this conversation

## Log and private notes

All entries below use 2026-06-27 UTC, 80 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:03:02.092 | KA0XTT, WA4XAB, KC2XDE | session | Save the round-table roster and turn history. No inferred pairwise QSO rows.

After the trace, KC2XDE adds a private note. “Put the call after the handoff in my round-table favorite.”

## Operating sources

- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
