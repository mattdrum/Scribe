# X1-31 · The path around the lake

[Ragchews in the corpus](README.md) · [JSON fixture](x1-31-the-path-around-the-lake.json) · [Two-screen study](index.html#X1-31)

The camper describes a walk around a fictional lake. A ridge operator trades a photo and then asks a follow-up about the route.

2 m · A1 QPSK · +22 dB (demodulated FM audio) · drift +0.2 Hz/min. Strong simplex across water.

Station | Role
--- | ---
KA0XTT | Shore-side camper
WA4XAB | Home station on the ridge

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A reply about an older photo should open that photo while preserving newer chat lines.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ from Folded Lake, anyone on the ridge?

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq (40) · 41 B content · 53 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Select the invitation and reply

### 2. WA4XAB → KA0XTT · reply

> Yes. I can just see the tent roof from up here.

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 57 B content · 103 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 31002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`e075d74a`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> Good clear audio. Did you take the old dam path?

Public comment · none

16:00:18.188–16:00:23.282 UTC · signal-report (47) · 60 B content · 106 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 31002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`570aca1a`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Acknowledge the value and send your report

### 4. WA4XAB → KA0XTT · roger

> R, clear here too. East shore, the dam path was muddy.

Public comment · none

16:00:27.282–16:00:32.950 UTC · directed text · 76 B content · 122 B link · A1 QPSK 1.768 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 31004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`9fa3854c`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · image

> The far bench at the end of the boardwalk, with the reeds behind it.

Public comment · none

16:00:36.950–16:00:44.339 UTC · by-value PNG thumbnail · 446 B content · 492 B link · A1 QPSK 3.489 s · A1 8PSK 2.15 s · ID tail 3.9 s.

QUILL REPLY 31004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`f0ac3d4d`)

Operator · Choose the attachment, check its caption and airtime, then address it.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Image exchanged | Listen for a receipt
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Image exchanged | Inspect the bench and reply

### 6. WA4XAB → KA0XTT · chat line

> I thought the bench washed out last spring.

Public comment · none

16:00:48.339–16:00:53.433 UTC · directed text · 67 B content · 113 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 31006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #5 (`96c64379`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Conversation | Reply to this line
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Conversation | Listen for the answer

### 7. KA0XTT → WA4XAB · chat line

> They moved it uphill. The old concrete feet are still by the water.

Public comment · none

16:00:57.433–16:01:03.101 UTC · directed text · 76 B content · 122 B link · A1 QPSK 1.768 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 31006 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #6 (`d259a29d`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Conversation | Reply to this line

### 8. WA4XAB → KA0XTT · image

> Here's how the bend looks from the ridge.

Public comment · none

16:01:07.101–16:01:13.916 UTC · by-value PNG thumbnail · 435 B content · 481 B link · A1 QPSK 2.915 s · A1 8PSK 1.768 s · ID tail 3.9 s.

QUILL DIRECT 31008 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #7 (`347f456e`)

Operator · Choose the attachment, check its caption and airtime, then address it.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Image exchanged | Compare the ridge view
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Image exchanged | Listen for a receipt

### 9. KA0XTT → WA4XAB · card

> Evening on Folded Lake

**Public comment** · Thanks for the ridge view.

16:01:17.916–16:01:23.010 UTC · classic-l (1) · 70 B content · 116 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 31008 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #8 (`ecb3d163`)

Operator · Choose the card and verify both station fields before sending. Add the public comment as written.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 | Card exchanged | Wait for the card receipt
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 | Card exchanged | File card and keep talking

### 10. WA4XAB → KA0XTT · chat line

> Is that the new rail past the bench in your photo?

Public comment · none

16:01:27.010–16:01:32.104 UTC · directed text · 72 B content · 118 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 31010 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · quote #5 (`96c64379`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 | Conversation | Answer about the rail on the earlier photo
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 | Conversation | Listen for the answer

### 11. KA0XTT → WA4XAB · chat line

> Yes, it stops short of the steps. We turned there with the carts.

Public comment · none

16:01:36.104–16:01:41.198 UTC · directed text · 73 B content · 119 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 31010 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #10 (`e0691fdc`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11 | Conversation | Reply to this line

### 12. WA4XAB → KA0XTT · chat line

> That answers it. I'll take the upper path with my cart.

Public comment · none

16:01:45.198–16:01:50.292 UTC · directed text · 72 B content · 118 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 31012 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #11 (`0787ca42`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11 #12 | Conversation | Reply to this line
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11 #12 | Conversation | Listen for the answer

### 13. KA0XTT → WA4XAB · QSL

> Good talking. I'll leave your ridge photo with the card.

Public comment · none

16:01:54.292–16:01:59.386 UTC · directed text · 72 B content · 118 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 31012 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #12 (`c40216e9`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11 #12 #13 | Confirmed | Listen for 73 or another caller
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11 #12 #13 | Confirmed | Review log and offer 73

### 14. WA4XAB → KA0XTT · 73

> 73, enjoy the camp

Public comment · none

16:02:03.386–16:02:08.480 UTC · 73-closing (51) · 47 B content · 93 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 31014 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #13 (`692d65fe`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11 #12 #13 #14 | Closed | Close this conversation
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 #9 #10 #11 #12 #13 #14 | Closed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#13 | 16:01:59.386 | KA0XTT, WA4XAB | qso | Save the shore/ridge contact with the two photo receipts and souvenir card.

After the trace, WA4XAB adds a private note. “Upper path for a cart. Check the boardwalk next visit.”

## Operating sources

- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
