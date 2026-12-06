# X1-34 · The missing monitor audio

[Technical in the corpus](README.md) · [JSON fixture](x1-34-the-missing-monitor-audio.json) · [Two-screen study](index.html#X1-34)

A receiver works on its speaker but its receive-only monitor jack is silent. A diagram shows where two patch cables actually go.

2 m · A1 QPSK · +21 dB (demodulated FM audio) · drift +0 Hz/min. Quiet simplex with plenty of headroom.

Station | Role
--- | ---
KA0XTT | Receiver owner
WA4XAB | Club bench helper

Fresh scenario with no earlier contact in the local session.

**Operator decision.** Reply to the wiring diagram itself so that swapping left and right later does not lose the diagnosis.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> Speaker plays. The recorder input is flat. Can I show the patch leads?

Public comment · none

16:00:00.000–16:00:05.094 UTC · directed text · 71 B content · 117 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 34001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Reply to this line

### 2. WA4XAB → KA0XTT · reply

> Yes, send the receive chain with the two sockets marked.

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 59 B content · 105 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 34001 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`7d8b2e7c`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Choose the receive-chain sketch
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · image

> Receiver LINE OUT patched to recorder MIC. Speaker jack to dummy plug.

Public comment · none

16:00:18.188–16:00:23.856 UTC · by-value wiring diagram · 148 B content · 194 B link · A1 QPSK 1.768 s · A1 8PSK 1.385 s · ID tail 3.9 s.

QUILL DIRECT 34003 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`c60064bb`)

Operator · Choose the attachment, check its caption and airtime, then address it.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Diagram shared | Listen for the diagnosis
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Diagram shared | Inspect the two recorder socket labels

### 4. WA4XAB → KA0XTT · chat line

> Is the recorder on LINE IN? The sketch labels its socket MIC.

Public comment · none

16:00:27.856–16:00:33.524 UTC · directed text · 80 B content · 126 B link · A1 QPSK 1.768 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 34003 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · quote #3 (`d10d859e`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Check the local cable before changing it
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Listen for the answer

### 5. KA0XTT → WA4XAB · chat line

> You're right. The other socket is the line input. I'll move the patch cord.

Public comment · none

16:00:37.524–16:00:43.192 UTC · directed text · 84 B content · 130 B link · A1 QPSK 1.768 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 34005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #4 (`81e21927`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Reply to this line

### 6. KA0XTT → WA4XAB · chat line

> Playback now has clean audio with the same receiver settings.

Public comment · none

16:00:47.192–16:00:52.860 UTC · directed text · 76 B content · 122 B link · A1 QPSK 1.768 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 34006 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #5 (`a98e5e28`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Conversation | Acknowledge the observed result

### 7. WA4XAB → KA0XTT · roger

> Good copy. The wiring was the change.

Public comment · none

16:00:56.860–16:01:01.954 UTC · directed text · 66 B content · 112 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 34006 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #6 (`6ececca8`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Confirm the exchange or continue the topic
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Copy acknowledged | Listen for confirmation or the next turn

### 8. KA0XTT → WA4XAB · 73

> Thanks for reading the sketch, 73

Public comment · none

16:01:05.954–16:01:11.048 UTC · 73-closing (51) · 50 B content · 96 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 34008 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #7 (`c8e621a9`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Close this conversation

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:01:01.954 | KA0XTT, WA4XAB | qso | Save one troubleshooting contact and the referenced diagram.

After the trace, KA0XTT adds a private note. “Label recorder LINE IN with a white dot.”

## Operating sources

- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [SCRIBE QUILL receiver assumptions, gain, passband, drift and reference units](../../../quill/RECEIVER.md)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
