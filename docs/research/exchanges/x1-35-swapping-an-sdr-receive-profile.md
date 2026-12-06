# X1-35 · Swapping an SDR receive profile

[Technical in the corpus](README.md) · [JSON fixture](x1-35-swapping-an-sdr-receive-profile.json) · [Two-screen study](index.html#X1-35)

The two compare a small human-readable receive preset. The receiver owner changes one value at a time.

40 m · HF250 normal · -2 dB (2500 Hz) · drift +0.3 Hz/min. Stable carrier with a narrow interfering tone.

Station | Role
--- | ---
KA0XTT | SDR listener
WA4XAB | Club receiver owner

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A profile card is reference material. The receiving operator decides which local settings to copy.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → WA4XAB · chat line

> My audio peaks keep moving. Which AGC setting did you settle on?

Public comment · none

16:00:00.000–16:00:22.516 UTC · directed text · 73 B content · 119 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 35001 · KA0XTT → WA4XAB · zero relay hops.

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 | Conversation | Reply to this line

### 2. WA4XAB → KA0XTT · reply

> Off for this comparison. I use fixed gain at the receiver.

Public comment · none

16:00:26.516–16:00:49.032 UTC · qso-exchange (46) · 59 B content · 105 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 35001 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`64c76ede`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Share the human-readable preset
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. WA4XAB → KA0XTT · card

> Receive preset: 48 kHz, USB, 2.7 kHz filter, AGC off, fixed gain 18 dB.

Public comment · none

16:00:53.032–16:01:34.164 UTC · receive settings in plain text · 101 B content · 159 B link · HF250 normal 37.232 s · HF250 flutter 101.248 s · ID tail 3.9 s.

QUILL DIRECT 35003 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #2 (`58d46ae0`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 | Receive settings shared | Review filter and rate individually
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 | Receive settings shared | Listen for a comparison

### 4. KA0XTT → WA4XAB · chat line

> Copied filter and rate. My gain scale is different, leaving it alone.

Public comment · none

16:01:38.164–16:02:19.296 UTC · directed text · 79 B content · 137 B link · HF250 normal 37.232 s · HF250 flutter 101.248 s · ID tail 3.9 s.

QUILL REPLY 35003 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · quote #3 (`2f764678`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Listen for the answer
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 | Conversation | Reply to this line

### 5. WA4XAB → KA0XTT · chat line

> Good. Record a quiet section before comparing peaks.

Public comment · none

16:02:23.296–16:02:45.812 UTC · directed text · 72 B content · 118 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 35005 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #4 (`db14ee01`)

Operator · Type the displayed line and select its intended audience.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Compare the noise floor
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Conversation | Listen for the answer

### 6. KA0XTT → WA4XAB · report

> Tone now stays put, noise floor moves about 1 dB.

Public comment · none

16:02:49.812–16:03:12.328 UTC · signal-report (47) · 62 B content · 108 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 35005 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #5 (`58e427d9`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 | Report | Acknowledge the value and send your report

### 7. WA4XAB → KA0XTT · QSL

> Copied the result. Save your own preset name.

Public comment · none

16:03:16.328–16:03:38.844 UTC · directed text · 70 B content · 116 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL DIRECT 35007 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #6 (`d42eff0b`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Review log and offer 73
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 | Confirmed | Listen for 73 or another caller

### 8. KA0XTT → WA4XAB · 73

> 73

Public comment · none

16:03:42.844–16:04:05.360 UTC · 73-closing (51) · 39 B content · 85 B link · HF250 normal 18.616 s · HF250 flutter 50.624 s · ID tail 3.9 s.

QUILL REPLY 35007 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #7 (`0370273b`)

Operator · Select the 73 favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 #6 #7 #8 | Closed | Close this conversation

## Log and private notes

All entries below use 2026-06-27 UTC, 40 m and QUILL (HF250 normal).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#7 | 16:03:38.844 | KA0XTT, WA4XAB | qso | Attach the source configuration and the reported result to the contact.

After the trace, KA0XTT adds a private note. “Named my local copy Quiet Bench. Kept my gain setting.”

## Operating sources

- [JS8Call User Guide, directed messages, free text, acknowledgments and logging](https://js8call.com/JS8Call-improved/d6/d14/md_docs_2user__guide_2JS8Call__User__Guide.html)
- [SDRplay AN009, receiver gain and AGC settings](https://www.youtube.com/watch?v=bGHwY8JWaGE)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
