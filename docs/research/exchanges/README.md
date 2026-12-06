# X1 · Simulated SCRIBE / QUILL exchanges

[Open the two-screen skim page](index.html) · [Read the findings and threading questions](FINDINGS.md)

Each of the 50 station sheets follows one conversation from the operators' seats. The adjacent JSON file carries the same turns, original SCRIBE bytes, expected screens and local filing decisions. The skim page opens directly from a checkout in a browser. Use **Day** or **Night Field**, expand a conversation, or follow a station-sheet link for the other listeners. All content and styling are local to this research folder.

For a short review, start with the six-turn contact, then read the two-source weather report, the missing image fragment and the late 73. Together they exercise a successful bilateral exchange, a many-parent message, asymmetric receipt and a close arriving in the middle of somebody else's contact. [X1-01](x1-01-six-turns-on-twenty.md) · [X1-25](x1-25-two-spotters-and-the-master-report.md) · [X1-43](x1-43-a-photo-is-missing-its-last-fragment.md) · [X1-50](x1-50-a-delayed-close-after-a-fresh-cq.md)

## Reading a fixture

The operator scripts, receptions and SNR values are authored examples. The scenes borrow operating practice from the sources on each sheet. The bytes come from offline calls to the Python reference implementation on main at `210ec69`. Airtimes are engineering estimates. There is no recording, radio, network spot, contest entry, agency transmission or award submission behind any contact. Locations, calls and operators recur as independent characters in each scene. Calls use the unassignable 2×3 X-suffix pattern, including the mistaken call on a card. References such as US-X012 intentionally identify fictional places. Grid locators and ARRL sections retain their ordinary meanings. [ARRL call sign exclusions](https://www.arrl.org/vanity-call-signs)

- `events[]` is the replay order. Each item gives UTC start/end, sender, addressee, operator choice, kind and exact public comment or null. A form's body is its readable summary. Its ordered communications-log rows or named blocks appear in `content.fields`. For template messages, `content.slots` gives the values actually carried. Time, station roles, operator instructions and expected screens live in the fixture.
- `stream_b64` decodes to one complete CRC-framed SCRIBE stream, without file magic. Compute the full `SCRIBE-ID1` digest from those original bytes. `scribe_digest` and its four-byte display prefix `scribe_id` are sender-side expectations. In `refs[]`, `id` and `relation` come from the carried REF entry. `event` points to the corresponding occurrence in this fixture. The hash may recur across distinct occurrences, as in X1-48. Retries point back to the original event. [SCRIBE §28](../../../spec/scribe-1.0.md#28-references-threads-and-store-and-forward)
- Start with `initial_state`. Iterate receptions per station. A silent, off-path or transmitting station gains no decoded message. A bound group monitor may read a group item, while a peer that only hears band activity gains no inbox item. `screens` gives the four expected fields after each step. `thread` lists visible message-event numbers in the open conversation. Local and transport progress appears in the step indicator. All three card bursts in X1-38 share a start time. Apply that batch together and compare its screens at `snapshot_utc`.
- `log[]` is an ordered set of local operator decisions at the named event's end time. Owners and record classes distinguish a QSO, contest exchange, attempt, roster period, traffic custody, delivery or attachment. The preceding events supply the peer calls and exchange values. `private_notes` are entered by the owner after the trace. A reader can import a fixture without access to any external application or data source.

## Bytes and airtime

The Markdown sheets display content bytes, logical link bytes and one-way duration for the chosen profile and its relevant alternative. JSON times are seconds, rounded to the nearest millisecond. The primary mode drives the clock. The four-second pause between ordinary turns is a reading/turnaround allowance. A local wait adds elapsed time with zero airtime. Setup, contention, grants and incidental controls are outside this application-level trace. Emitted bitmap ACKs and repair attempts in the failure studies have their own rows. The modeled sequence begins with known simulated station identities and, where required, bound sessions.

| Item | Accounting |
|---|---|
| Content | For a new document, `bytes` is the decoded length of `stream_b64`, including header, chunks, references, optional signature and chunk CRCs. For a full repeat it is the original document length. A selective repair reports just the original opaque fragment's body. Bitmap ACKs report the 15 B protected control frame. Local events cost zero. |
| Directed peer traffic | Where `envelope` is present, the existing no-net DIRECT or REPLY framing adds 34 B around the untouched SCRIBE stream. A matching response echoes the initiating message number. New independent turns use a fresh number. `hops=0`. A SCRIBE REF can still point to a different editorial parent. The CQ is an application invitation visible to the simulated band. The group/net studies assume a common receive context or an assigned destination. [No-net addressing](../../../quill/NO_NET.md#heard-list-qso-forwarding-and-transition) |
| HF250 normal / flutter | Split the opaque payload into 112 B pieces. Each bound compact DATA frame adds 8 B header and 4 B CRC. Logical link bytes count only the selected fragments plus that overhead. Each DATA frame pads to 124 information bytes for the timed study. Normal costs 18.616 s per fragment, flutter 50.624 s. The normal-profile ACK takes 6.072 s for 15 B, sharing the short-control preamble. No alternate flutter ACK duration is assumed. [Compact measurements](../../../quill/research/net/COMPACT.md) · [Short-control timing](../../../quill/research/net/discovery.py) · [Fragment contract](../../../quill/PAYLOAD.md) |
| H2 robust / fast | The marginal-path study uses the whole-message HF candidate. For L opaque bytes, charge `1 + 8 × (L + 12) / R` s, with R = 7.64 or 11.46 bit/s. The fixed second is ramp time. [QUILL HF candidate calculations](../../../spec/quill.md) |
| VHF A1 QPSK / 8PSK | For the FM audio candidate use `0.62 + ceil(8 × (L + 12) / K) × 1944 / (1800 × 16/17 × b)` seconds. The (K, b) pairs are (972, 2) and (1296, 3). The fixed 0.62 s includes the model's key-up, preamble and tail allowance even on the simulated simplex path. The 8PSK column is a cost comparison. A decode outcome applies only to the primary profile. [A1 calculator](../../../quill/vhf_calc.py) |
| Identification | The model appends a separate 20 WPM International Morse ID with the sender's full fictional call to every nonlocal turn, including a control-only turn. `id_tail_s` counts the keyed characters and standard intra-character and letter spaces at 60 ms per dot. Add it to the primary data/control estimate for the turn duration. No separate interval in these timelines exceeds ten minutes between a participating station's required IDs. This conservative fixture choice gives an end ID even when the final object carries only a bitmap. [47 CFR §97.119](https://www.ecfr.gov/current/title-47/section-97.119) · [Project regulatory research](../../../quill/research/REGULATORY.md) |

For example, X1-01's first reply is a 45 B SCRIBE object. Its DIRECT envelope brings the body to 79 B. The compact header and CRC bring the DATA frame to 91 B before padding. The selected normal burst takes 18.616 s and its separate ID takes 3.900 s. X1-43 charges only the missing final fragment on repair. Object grants, RF measurements, and probability of successful delivery are outside these calculations.

The content is openly decodable. The signed correction in X1-49 appends an Ed25519 signature over the readable stream with an openly carried exercise public key. Signing authenticates that byte prefix to that key. It gives the recipient a separate authorship signal while local review controls the tally. The regulatory rule concerns encoding for the purpose of obscuring meaning. [47 CFR §97.113(a)(4)](https://www.ecfr.gov/current/title-47/section-97.113) · [ARRL discussion of authentication](https://www.arrl.org/files/file/FCC%20Documents/Comments%20RM-11699%20FINAL%20Version%202.pdf) · [SCRIBE correction policy](../../adr/0040-untrusted-corrections.md)

The coded figures assume existing SCRIBE representations. ADR 0013 names semantic schemas such as CQ (40), signal report (47) and net check-in (100). Main's compiled starter art contains 26 legacy aliases. The study uses ordinary encodable slots and label/value interpretation for the catalog schemas. It uses shipped card aliases where appropriate, current ext 68 records for forms, and by-value drawings for free text, wiring and generated photo stand-ins. The referenceable drawings give those lines a measurable SCRIBE identity. A future native text path would need its own size and correlation study. [Starter pack](../../../spec/starter/starter-pack-v1.json) · [ADR 0013](../../adr/0013-template-registry-v1.md) · [Chat architecture draft](../../spec/QUILL_APP_ARCHITECTURE.md)

## Scenario index

### Normal QSOs

- [X1-01 · Six turns on twenty](x1-01-six-turns-on-twenty.md) · [JSON](x1-01-six-turns-on-twenty.json)
- [X1-02 · Names after the reports](x1-02-names-after-the-reports.md) · [JSON](x1-02-names-after-the-reports.json)
- [X1-03 · Simplex across the ridge](x1-03-simplex-across-the-ridge.md) · [JSON](x1-03-simplex-across-the-ridge.json)
- [X1-04 · Grid only before the opening closes](x1-04-grid-only-before-the-opening-closes.md) · [JSON](x1-04-grid-only-before-the-opening-closes.json)
- [X1-05 · A scheduled call without CQ](x1-05-a-scheduled-call-without-cq.md) · [JSON](x1-05-a-scheduled-call-without-cq.json)
- [X1-06 · A card requested after sign-off](x1-06-a-card-requested-after-sign-off.md) · [JSON](x1-06-a-card-requested-after-sign-off.json)

### DX

- [X1-07 · One island operator and two hunters](x1-07-one-island-operator-and-two-hunters.md) · [JSON](x1-07-one-island-operator-and-two-hunters.json)
- [X1-08 · Listening one lane up](x1-08-listening-one-lane-up.md) · [JSON](x1-08-listening-one-lane-up.json)
- [X1-09 · One report through the noise](x1-09-one-report-through-the-noise.md) · [JSON](x1-09-one-report-through-the-noise.json)
- [X1-10 · Twilight at both ends](x1-10-twilight-at-both-ends.md) · [JSON](x1-10-twilight-at-both-ends.json)
- [X1-11 · A directional call in a pile](x1-11-a-directional-call-in-a-pile.md) · [JSON](x1-11-a-directional-call-in-a-pile.json)

### Contests

- [X1-12 · A sprint exchange and a handoff](x1-12-a-sprint-exchange-and-a-handoff.md) · [JSON](x1-12-a-sprint-exchange-and-a-handoff.json)
- [X1-13 · Field Day from camp to home](x1-13-field-day-from-camp-to-home.md) · [JSON](x1-13-field-day-from-camp-to-home.json)
- [X1-14 · A runner holds the lane](x1-14-a-runner-holds-the-lane.md) · [JSON](x1-14-a-runner-holds-the-lane.json)
- [X1-15 · Worked before on this band](x1-15-worked-before-on-this-band.md) · [JSON](x1-15-worked-before-on-this-band.json)
- [X1-16 · One letter off in the run log](x1-16-one-letter-off-in-the-run-log.md) · [JSON](x1-16-one-letter-off-in-the-run-log.json)
- [X1-17 · A fill for the section only](x1-17-a-fill-for-the-section-only.md) · [JSON](x1-17-a-fill-for-the-section-only.json)

### Activations

- [X1-18 · Two hunters at a trailhead](x1-18-two-hunters-at-a-trailhead.md) · [JSON](x1-18-two-hunters-at-a-trailhead.json)
- [X1-19 · Two parks on one card](x1-19-two-parks-on-one-card.md) · [JSON](x1-19-two-parks-on-one-card.json)
- [X1-20 · Last contact on the summit battery](x1-20-last-contact-on-the-summit-battery.md) · [JSON](x1-20-last-contact-on-the-summit-battery.json)
- [X1-21 · A hunter offers a spot](x1-21-a-hunter-offers-a-spot.md) · [JSON](x1-21-a-hunter-offers-a-spot.json)
- [X1-22 · Summit to summit before the clouds](x1-22-summit-to-summit-before-the-clouds.md) · [JSON](x1-22-summit-to-summit-before-the-clouds.json)
- [X1-23 · A visitor asks for the park again](x1-23-a-visitor-asks-for-the-park-again.md) · [JSON](x1-23-a-visitor-asks-for-the-park-again.json)

### Nets

- [X1-24 · A directed net opens the roster](x1-24-a-directed-net-opens-the-roster.md) · [JSON](x1-24-a-directed-net-opens-the-roster.json)
- [X1-25 · Two spotters and the master report](x1-25-two-spotters-and-the-master-report.md) · [JSON](x1-25-two-spotters-and-the-master-report.json)
- [X1-26 · General message across a ridge](x1-26-general-message-across-a-ridge.md) · [JSON](x1-26-general-message-across-a-ridge.json)
- [X1-27 · A radiogram goes to the delivery station](x1-27-a-radiogram-goes-to-the-delivery-station.md) · [JSON](x1-27-a-radiogram-goes-to-the-delivery-station.json)
- [X1-28 · The alternate takes the roster](x1-28-the-alternate-takes-the-roster.md) · [JSON](x1-28-the-alternate-takes-the-roster.json)
- [X1-29 · Checking out and checking back in](x1-29-checking-out-and-checking-back-in.md) · [JSON](x1-29-checking-out-and-checking-back-in.json)

### Ragchews

- [X1-30 · The bench with the blue dial](x1-30-the-bench-with-the-blue-dial.md) · [JSON](x1-30-the-bench-with-the-blue-dial.json)
- [X1-31 · The path around the lake](x1-31-the-path-around-the-lake.md) · [JSON](x1-31-the-path-around-the-lake.json)
- [X1-32 · A family of homemade keys](x1-32-a-family-of-homemade-keys.md) · [JSON](x1-32-a-family-of-homemade-keys.json)

### Technical

- [X1-33 · Dipole versus vertical, same power](x1-33-dipole-versus-vertical-same-power.md) · [JSON](x1-33-dipole-versus-vertical-same-power.json)
- [X1-34 · The missing monitor audio](x1-34-the-missing-monitor-audio.md) · [JSON](x1-34-the-missing-monitor-audio.json)
- [X1-35 · Swapping an SDR receive profile](x1-35-swapping-an-sdr-receive-profile.md) · [JSON](x1-35-swapping-an-sdr-receive-profile.json)
- [X1-36 · A drifting frequency reference](x1-36-a-drifting-frequency-reference.md) · [JSON](x1-36-a-drifting-frequency-reference.json)

### Group

- [X1-37 · Taking turns around the table](x1-37-taking-turns-around-the-table.md) · [JSON](x1-37-taking-turns-around-the-table.json)
- [X1-38 · Three cards arrive together](x1-38-three-cards-arrive-together.md) · [JSON](x1-38-three-cards-arrive-together.json)
- [X1-39 · A late arrival hears the middle](x1-39-a-late-arrival-hears-the-middle.md) · [JSON](x1-39-a-late-arrival-hears-the-middle.json)
- [X1-40 · Two subjects after one invitation](x1-40-two-subjects-after-one-invitation.md) · [JSON](x1-40-two-subjects-after-one-invitation.json)

### Failures

- [X1-41 · A portable station abandons the exchange](x1-41-a-portable-station-abandons-the-exchange.md) · [JSON](x1-41-a-portable-station-abandons-the-exchange.json)
- [X1-42 · The link ACK that never arrives](x1-42-the-link-ack-that-never-arrives.md) · [JSON](x1-42-the-link-ack-that-never-arrives.json)
- [X1-43 · A photo is missing its last fragment](x1-43-a-photo-is-missing-its-last-fragment.md) · [JSON](x1-43-a-photo-is-missing-its-last-fragment.json)
- [X1-44 · QRM takes the report](x1-44-qrm-takes-the-report.md) · [JSON](x1-44-qrm-takes-the-report.json)
- [X1-45 · A proposed callsign correction](x1-45-a-proposed-callsign-correction.md) · [JSON](x1-45-a-proposed-callsign-correction.json)
- [X1-46 · A duplicate reaches the inbox](x1-46-a-duplicate-reaches-the-inbox.md) · [JSON](x1-46-a-duplicate-reaches-the-inbox.json)
- [X1-47 · The CQ caller never answers](x1-47-the-cq-caller-never-answers.md) · [JSON](x1-47-the-cq-caller-never-answers.json)
- [X1-48 · Identical words in a later contact](x1-48-identical-words-in-a-later-contact.md) · [JSON](x1-48-identical-words-in-a-later-contact.json)
- [X1-49 · A signed correction still needs review](x1-49-a-signed-correction-still-needs-review.md) · [JSON](x1-49-a-signed-correction-still-needs-review.json)
- [X1-50 · A delayed close after a fresh CQ](x1-50-a-delayed-close-after-a-fresh-cq.md) · [JSON](x1-50-a-delayed-close-after-a-fresh-cq.json)
