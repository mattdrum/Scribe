# X1-39 · A late arrival hears the middle

[Group in the corpus](README.md) · [JSON fixture](x1-39-a-late-arrival-hears-the-middle.json) · [Two-screen study](index.html#X1-39)

The late station has the group receive context but missed the first two messages. A reply references a parent the newcomer does not hold.

2 m · A1 QPSK · +18 dB (demodulated FM audio) · drift +0.2 Hz/min. Late station begins listening after the opening.

Station | Role
--- | ---
KA0XTT | Topic opener
WA4XAB | Early participant
KC2XDE | Late participant

The third receiver starts at event 3 with the group context and an empty receipt store.

**Operator decision.** An unresolved parent should leave the new message readable. Never reconstruct a missing conversation from a callsign.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> Anyone comparing field notebooks?

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq (40) · 36 B content · 48 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Shared session · #1 | Invitation | Select the invitation and reply
KC2XDE | No reception | Band activity · — | Listening | Listen for an invitation

### 2. WA4XAB → KA0XTT · reply

> I mark each contact with a pencil tick.

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 55 B content · 67 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`83251d21`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 | Caller selected | Listen for the called station
KC2XDE | No reception | Band activity · — | Listening | Listen for an invitation

### 3. KA0XTT → ALL · chat line

> That explains the ticks. Any other systems?

Public comment · none

16:00:18.188–16:00:23.282 UTC · directed text · 65 B content · 77 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #2 (`6e97f197`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 #2 #3 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → ALL | Shared session · #1 #2 #3 | Conversation | Reply to this line
KC2XDE | In · KA0XTT → ALL | Shared session · earlier parent missing · #3 | Conversation · original unavailable | Read standalone and ask for context

### 4. KC2XDE → KA0XTT · reply

> Just joined. What are the ticks for?

Public comment · none

16:00:27.282–16:00:32.616 UTC · qso-exchange (46) · 52 B content · 64 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 4.14 s.

SCRIBE REF · reply #3 (`0bfb8685`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 | Caller selected | Summarize the missed topic for the late station
WA4XAB | In · KC2XDE → KA0XTT | Shared session · #1 #2 #3 #4 | Caller selected | Listen while KA0XTT has the turn
KC2XDE | Out · KC2XDE → KA0XTT | Shared session · #3 #4 | Caller selected | Listen for the called station

### 5. KA0XTT → KC2XDE · chat line

> We were talking about marking a contact copied in a paper log.

Public comment · none

16:00:36.616–16:00:41.710 UTC · directed text · 78 B content · 90 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #4 (`5b6a6635`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → KC2XDE | Shared session · #1 #2 #3 #4 #5 | Conversation | Listen while KC2XDE has the turn
KC2XDE | In · KA0XTT → KC2XDE | Shared session · #3 #4 #5 | Conversation | Continue from the context just copied

### 6. KC2XDE → WA4XAB · chat line

> I use a small circle instead.

Public comment · none

16:00:45.710–16:00:51.044 UTC · directed text · 66 B content · 78 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 4.14 s.

SCRIBE REF · reply #3 (`0bfb8685`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · KC2XDE → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 | Conversation | Listen while WA4XAB has the turn
WA4XAB | In · KC2XDE → WA4XAB | Shared session · #1 #2 #3 #4 #5 #6 | Conversation | Reply to this line
KC2XDE | Out · KC2XDE → WA4XAB | Shared session · #3 #4 #5 #6 | Conversation | Listen for the answer

### 7. WA4XAB → KA0XTT · chat line

> Circle makes sense if the pencil is blunt.

Public comment · none

16:00:55.044–16:01:00.138 UTC · directed text · 70 B content · 82 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #6 (`60f4f4fd`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Conversation | Reply to this line
WA4XAB | Out · WA4XAB → KA0XTT | Shared session · #1 #2 #3 #4 #5 #6 #7 | Conversation | Listen for the answer
KC2XDE | In · WA4XAB → KA0XTT | Shared session · #3 #4 #5 #6 #7 | Conversation | Listen while KA0XTT has the turn

### 8. KA0XTT → ALL · 73

> Thanks for the notebook ideas. 73

Public comment · none

16:01:04.138–16:01:09.232 UTC · 73-closing (51) · 44 B content · 56 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

SCRIBE REF · reply #1 (`83251d21`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Return to band activity
WA4XAB | In · KA0XTT → ALL | Shared session · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Close this conversation
KC2XDE | In · KA0XTT → ALL | Shared session · #3 #4 #5 #6 #7 #8 | Closed · original unavailable | Read standalone and ask for context

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#8 | 16:01:09.232 | KA0XTT, WA4XAB, KC2XDE | session | Keep the group transcript. The late station starts at the third line with unresolved earlier history.

After the trace, KC2XDE adds a private note. “Ask for context before assuming an old check-in.”

## Operating sources

- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
