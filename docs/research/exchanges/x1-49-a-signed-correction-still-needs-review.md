# X1-49 · A signed correction still needs review

[Failures in the corpus](README.md) · [JSON fixture](x1-49-a-signed-correction-still-needs-review.json) · [Two-screen study](index.html#X1-49)

The tally desk spots a transposition after sending its exercise count. The corrected number carries a test signature over readable content.

2 m · A1 QPSK · +21 dB (demodulated FM audio) · drift +0 Hz/min. Clear short path between desks.

Station | Role
--- | ---
KA0XTT | Exercise tally desk
WA4XAB | Exercise net control

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Verifying a key does not give a sender authority to rewrite the receiver's roster. Keep the original visible.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> EXERCISE. Sixteen blank badges at Willow Desk.

Public comment · none

16:00:00.000–16:00:05.094 UTC · directed text · 67 B content · 113 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 49001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Read back the initial tally

### 2. WA4XAB → KA0XTT · roger

> Copied sixteen

Public comment · none

16:00:09.094–16:00:14.188 UTC · directed text · 54 B content · 100 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 49001 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #1 (`52f4f1b3`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Copy acknowledged | Listen for confirmation or the next turn

### 3. KA0XTT → WA4XAB · chat line

> EXERCISE correction. Sixty-one blank badges, counted twice.

Public comment · none

16:00:18.188–16:00:23.856 UTC · directed text · 195 B content · 241 B link · A1 QPSK 1.768 s · A1 8PSK 1.385 s · ID tail 3.9 s.

QUILL DIRECT 49003 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · supersede #1 (`52f4f1b323346be0`)

Operator · Type the displayed line and select its intended audience. Select the exercise signing key.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Correction proposed | Wait for read-back
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Signed proposal · test signature verified | Review the signed proposal against sixteen

### 4. WA4XAB → KA0XTT · chat line

> Read back sixty-one. Is that your final count?

Public comment · none

16:00:27.856–16:00:32.950 UTC · directed text · 72 B content · 118 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 49003 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #3 (`026f50a3`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Confirm the final figure
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Listen for the answer

### 5. KA0XTT → WA4XAB · roger

> Yes, sixty-one blank badges at the desk.

Public comment · none

16:00:36.950–16:00:42.044 UTC · directed text · 70 B content · 116 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 49005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`3295a82e`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Copy acknowledged | Decide whether to amend local tally

### 6. WA4XAB → LOCAL · review

> Accept sixty-one in my local tally and link both versions.

Public comment · none

16:00:46.044–16:00:46.044 UTC · Local observation · 0 B content · 0 B link · A1 QPSK 0 s · ID tail 0 s.

Operator · Accept sixty-one in my local tally and link both versions.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Copy acknowledged | Listen for confirmation or the next turn
WA4XAB | Local action · no burst | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Reviewed locally | Save the reviewed local entry

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#2 | 16:00:14.188 | WA4XAB | traffic | Original sixteen recorded as received.
#6 | 16:00:46.044 | WA4XAB | amendment | Save the reviewed local count, original text, signed proposal and read-back. Preserve both source messages.

After the trace, WA4XAB adds a private note. “Next drill, ask for figures digit by digit.”

## Operating sources

- [ARRL ARES Field Resources Manual, control, traffic logs and messages](https://arrl.org/files/file/Public%20Service/ARES/ARESFieldResourcesManual_rev10-2019.pdf)
- [ARRL NTS standard net procedures, directed traffic](https://www.arrl.org/chapter-five-nts-standard-net-procedures)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
