# X1-20 · Last contact on the summit battery

[Activations in the corpus](README.md) · [JSON fixture](x1-20-last-contact-on-the-summit-battery.json) · [Two-screen study](index.html#X1-20)

A human-portable station inside the activation zone has one short exchange left in its battery. The summit reference is fictional.

2 m · A1 QPSK · +15 dB (demodulated FM audio) · drift -0.5 Hz/min. Handheld audio drops slightly on long overs.

Station | Role
--- | ---
KA0XTT | Summit activator
WA4XAB | Valley chaser

Fresh scenario with no earlier contact in the local session.

**Operator decision.** A suggested photo would use the activator's last turn. Offer a short closing.

## Transcript

Times are simulated UTC. Each screen lists the event numbers in its open thread. Link bytes precede PHY padding. The separate CW ID tail is included in the end time. [Timing and fixture conventions](README.md#bytes-and-airtime)

### 1. KA0XTT → ALL · CQ

> CQ SOTA W4X/XX-001. One more before QRT.

Public comment · none

16:00:00.000–16:00:05.094 UTC · cq-sota (43) · 62 B content · 74 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

Operator · Select the CQ favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Listen for a full call
WA4XAB | In · KA0XTT → ALL | Band invitation 1 · #1 | Invitation | Send a short chaser call

### 2. WA4XAB → KA0XTT · reply

> Chaser in the valley

Public comment · none

16:00:09.094–16:00:14.188 UTC · qso-exchange (46) · 47 B content · 93 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 20002 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · reply #1 (`5fe56191`)

Operator · Select the reply favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Send the requested exchange or a report
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 | Caller selected | Listen for the called station

### 3. KA0XTT → WA4XAB · report

> Readable with flutter, summit W4X/XX-001

Public comment · none

16:00:18.188–16:00:23.282 UTC · signal-report (47) · 63 B content · 109 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 20002 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · reply #2 (`1ce64cf9`)

Operator · Check the local reading and enter the displayed report with its units.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Listen for the return report
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 | Report | Give the summit its return report

### 4. WA4XAB → KA0XTT · roger

> R, solid copy from the summit

Public comment · none

16:00:27.282–16:00:32.376 UTC · directed text · 65 B content · 111 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL DIRECT 20004 · WA4XAB → KA0XTT · zero relay hops.

SCRIBE REF · ack #3 (`cf3fc06b`)

Operator · Select the roger favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | In · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Offer short QSL and QRT
WA4XAB | Out · WA4XAB → KA0XTT | KA0XTT/WA4XAB · #1 #2 #3 #4 | Copy acknowledged | Listen for confirmation or the next turn

### 5. KA0XTT → WA4XAB · QSL

> QSL 73, QRT now

Public comment · none

16:00:36.376–16:00:41.470 UTC · directed text · 54 B content · 100 B link · A1 QPSK 1.194 s · A1 8PSK 1.002 s · ID tail 3.9 s.

QUILL REPLY 20004 · KA0XTT → WA4XAB · zero relay hops.

SCRIBE REF · ack #4 (`5a59bd86`)

Operator · Select the QSL favorite and check the displayed wording and addressee.

Station | Band activity | Open thread | Step indicator | Next suggestion
--- | --- | --- | --- | ---
KA0XTT | Out · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Return to band activity
WA4XAB | In · KA0XTT → WA4XAB | KA0XTT/WA4XAB · #1 #2 #3 #4 #5 | Confirmed | Return to band activity

## Log and private notes

All entries below use 2026-06-27 UTC, 2 m and QUILL (A1 QPSK).

After | UTC | Local owner(s) | Record | Entry
--- | --- | --- | --- | ---
#5 | 16:00:41.470 | KA0XTT, WA4XAB | activation | One summit/chaser contact with the reference and both reports. No claim about points or total QSOs.

After the trace, KA0XTT adds a private note. “Swap the pack before the next ascent.”

## Operating sources

- [SOTA activator guidelines, summit exchange and operation](https://storage.sota.org.uk/docs/SOTA%20Activator%20guidelines.pdf)
- [47 CFR Part 97, §§97.113(a)(4), 97.119(a)–(b), 97.309](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97)
