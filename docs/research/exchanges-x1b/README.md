# X1b · Shared-channel logistics and media

[Open the channel timeline](index.html) · [Read the capacity and editor findings](FINDINGS.md) · [Compare X1's two-station views](../exchanges/README.md) · [Editor specification](../../spec/EXCHANGE_EDITOR.md)

Twelve independent simulated sessions contain 267 authored turns, 5–10 fictional stations per session and 1,760 end-of-turn station views. Operators exchange 29 synthetic photographs, 10 labeled diagrams, eight exercise grid maps, 29 cards and eight structured forms. The SCRIBE payload for each can be decoded offline. Public comments are shown on their associated turns. Each station sheet includes its operator decisions, local filing and an owner-only note. None of these exercises used a radio, a wired transmitter, a live incident or real station data.

Open the HTML from a checkout, use the system theme or select Day or Night Field, and expand any turn table or two-station screen replay. All timeline graphics are embedded.

## Session index

| Session | Traffic and scheduling decision |
|---|---|
| [01 · Monitor jack](x1b-01-the-monitor-jack-on-the-repair-net.md) | Six people share an open-membership repair net. A queued diagram correction competes with a short-time battery station. |
| [02 · Lantern search](x1b-02-lantern-search-exercise.md) | Operations assigns two teams. A field member breaks in with a subject-found exercise report while routine status waits. |
| [03 · Relay desk](x1b-03-two-weather-reports-through-the-relay-desk.md) | Spotters, supply and logistics share a relay. Inspect both sources of the master, radiogram custody, and the change of chair. |
| [04 · Restored dials](x1b-04-a-round-table-of-restored-dials.md) | Members find a prior dial crop and compare a photo, a swatch card and a later daylight exposure. |
| [05 · Meter drawing](x1b-05-the-reversed-meter-drawing.md) | A proposed drawing revision changes the viewing side. A meter reader then corrects the measurement. |
| [06 · Bridge album](x1b-06-the-bridge-album-over-two-evenings.md) | An old card opens the next day's session. The guest sees only the second evening. |
| [07 · Simplex callers](x1b-07-three-callers-find-room-on-simplex.md) | A collision on an open channel, local backoff and named handoffs. No operator owns the frequency. |
| [08 · Supply tables](x1b-08-a-map-exchange-at-the-supply-tables.md) | A runner needs a decision before routine images. A planned pickup and a completed handoff have different log entries. |
| [09 · Rain gauges](x1b-09-rain-gauges-at-seven-sites.md) | Ten operators share site reports and gauge photographs. An estimated hail report moves ahead of a scale crop. |
| [10 · Field-day album](x1b-10-a-field-day-album-with-a-closing-window.md) | Six operators compare exhibit cards and photos while one visitor waits to collect a print. |
| [11 · Spectrum sketch](x1b-11-from-spectrum-sketch-to-corrected-settings.md) | A correction to the comparison filter precedes a new receiver reading. Local adoption of a preset is a separate decision. |
| [12 · Exhibit inventory](x1b-12-the-exhibit-inventory-before-closing.md) | A packing deadline interrupts the album queue. A crate leaving the desk provides no evidence of final delivery. |

## Reading and replaying a session

Start at 2026-06-27 16:00:00 UTC. All channel offsets are seconds from that instant; the second bridge session starts at +86,400. Message order, public body, `stream_b64`, validated SCRIBE digest, relation/target, per-mode estimates, CRC-framed bytes, station views, logs and notes follow X1. A study photograph is an embedded generated PNG. Wiring and four-by-four grid markers use existing SCRIBE drawing operations. The forms use ext 68. Group monitors share a known listening context and hear published net content. A human addressed in the text may answer it. No individual DIRECT wrapper is implied by a shared group turn. Every transmitted REF target was available at its author's station. Another listener may lack the target. [X1 fixture conventions](../exchanges/README.md) · [SCRIBE references](../../../spec/scribe-1.0.md#28-references-threads-and-store-and-forward)

Read `channel` as a separate observer's ledger. A replay driver supplies a station only its own draft actions, clock, eligible control observations, reception results and locally heard traffic. Never give another operator the complete queue, future grants, ETA, private drafts or missed history.

| Ledger | Interpretation |
|---|---|
| `queue[]` | One record per public message, from first local submission to its first attempt, first successful start and completion. All times include other people's turns where relevant. Inspect `wait_s` for first attempt, `wait_to_success_s` for collision/backoff, and `service_span_s` for elapsed transfer time. `queue_observations` gives what the sender can display at submission and after a grant or a successful clear-channel check. |
| `bursts[]`, `cycle_ledger[]` | Ordered half-open channel intervals. Station, DATA step, fragment index where applicable, collision, ID and modeled control airtime are explicit. Colliding attempts overlap on the same lane; both fail with no capture. A collision supplies no admitted content to a listener. At each successful object end, apply `reception` and check `screens` separately for each station. |
| `outbox_actions[]` | Timestamped local decisions. The held copy is edited before release without changing its reply target. A different unsent draft is queued and cancelled, with zero airtime and no thread item. In the directed cases defer/recall apply to the station's opportunity; only the author sees its draft text. New listeners start empty and obtain context from subsequent public turns. |
| `station_timelines[call][]` | Each tuple is [start, end, primary state, activity, held public-turn numbers]. Intervals partition the elapsed session. TX and RX take precedence over the local queued/waiting state. Initial queue entry covers up to one second before the listening wait. The outbox overlay persists during RX and while editing. The separately cancelled draft is reconstructed from its two local actions. Offline intervals count as idle with an offline detail. A waiting operator with no current decoded grant sees its local position and “ETA unknown.” |
| `metrics` | Occupancy is the **union** of all keyed intervals (DATA, modeled beacon, hand-raise, collision and ID) divided by active session time. Guard, turn selection and padding between grants are elapsed time. Overnight silence is omitted from this denominator and retained in `elapsed_s`. p95 is the nearest-rank wait over public messages, including first-attempt losses. Image cost separates successful occupied intervals, longest uninterrupted block and service span; the retry ledger prices failed attempts separately. |

## Channel-access assumptions

**Directed HF250 normal.** Use the QUILL research cadence of 90 s, a 22 s control reservation, and a 20 s broad admission window every third cycle. These authored runs schedule one active service lane and the first DATA row per cycle (second 22, or 42 in a broad-window cycle). The chair can deliberately hold later rows for listening and identification. A granted member sends one existing 112 B compact fragment in 18.616 s. Each fragment has an 8 B header and 4 B CRC. The model reserves the time immediately following DATA for that sender's full CW ID. A picture with thirteen fragments uses thirteen grants. No burst crosses a new grant. Read the alternate HF flutter airtime as a price comparison; a flutter send would need its own longer grant. [Compact payload](../../../quill/PAYLOAD.md) · [Research rows and timing](../../../quill/research/net/SHARED.md) · [Normal and flutter grant sizes](../../../quill/research/net/COMPACT.md)

The cycle ledger is an authored desk allocation using the research slot and beacon accounting. For reproducibility the estimated beacon costs 48 base/map bytes, 8 per active grant, 6 per returned admission and 15 for a piggybacked bitmap in subsequent active cycles. Keyed seconds use the study's short-control function, excluding its unkeyed 1 s transition allowance. The hand-raise uses the pilot estimate of 12 B in 1.950 s. Everyone except the modeled cold entrants starts with a known binding. Cold entrants retry two collided raises at distinct instants in the next broad window. A late listener in these traces switches on a previously configured receiver. It still needs a valid grant before sending. A common monitoring context permits a participant to copy net traffic. Transport receipt at the controller cannot prove delivery to every monitor. The alternate chair in 03 inherits the human traffic list after its read-back; the radio controller stays available. The separate takeover experiment covers a failed controller. [Pilot hand-raises](../../../quill/research/net/README.md) · [Beacon size model](../../../quill/research/net/reservation.py) · [Controller failure study](../../../quill/research/net/TRAFFIC.md)

**Open A1 QPSK simplex.** The whole-message FM audio model from X1 prices the actual group stream and 12 B framing. The author listens through an ordinary 4–7 s turn gap (3 s for the short-time turn). Cases 06, 07, 10 and 11 have two simultaneous independent starts after the initial invitation. Both complete original attempts fail; their retry senders separate in time. Capture, automatic RF priority and an authoritative queue position are outside the model. Named handoffs, listening and an operator's choice to yield coordinate the channel. A1 DATA occupies one uninterrupted burst, followed by the ID. The listed A1 8PSK alternative changes only the airtime estimate. [A1 model](../../../quill/vhf_calc.py) · [X1 accounting](../exchanges/README.md#bytes-and-airtime)

**Priority, etiquette and identification.** A field report about a subject found, a short-time station and a closing museum table have different urgency. All break in at an available listening opportunity. Only the exercise traffic is labeled EXERCISE/PRIORITY in its message where appropriate. A short-time favor conveys no legal priority. In real operation stations cooperate in sharing frequencies and give emergency communications priority under §97.101(c). Net control can poll, defer, recall for a fresh grant or close intake. It cannot preempt an already keyed burst, see another desk's unsent text or reserve an open frequency. Here every simulated sender appends its full fictional call in 20 WPM International Morse after each DATA fragment, VHF object and control transmission. Model ID tails even on failed attempts; the successful retry identifies again. Long receive-only and overnight gaps contain no transmissions by the silent station. The fixtures are openly decodable. Typed approval and signature fields identify their stated source. [47 CFR §§97.101, 97.113 and 97.119](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97) · [ARRL net procedures](https://www.arrl.org/chapter-five-nts-standard-net-procedures)

### What the chair can know

Priority occurs at application steps 12–15 across the twelve authored conversations. In every directed session, the chair leaves the floor open until the next advertised broad window. The two bound stations with drafts each send a normal V1 hand-raise and full ID. The 8 B request costs 12 B with the pilot framing. It exposes the request sequence, intent and demand in 16 B units. Each `channel.chair_access.requests` entry records when the request was decoded. The two authored CCA offsets are 8 s apart. A collision grants neither sender a place until a valid retry. No hand-raise authorizes its sender to take a DATA row. [Hand-raise layout and scheduler](../../../quill/research/NET_DESIGN.md#hand-raise-8-bytes)

The chair's authored service rule takes one chat request before bulk at the first open row and serves equals in order of successful reception. Fresh beacons name the selected station. Follow the published response-poll roster, then give the next open row to the aged pending request. A multipart turn uses further granted rows. The ledger records the eligible request sequences, selected sequence, grant cycle and rule. A chair can know the standing poll roster and the bound requests it heard. The simulator's global queue, draft text, local hold state and future urgency are outside that view. In Lantern, two chat requests arrive at +2,993.950 and +3,001.950 s. The field member gets cycle 34 because its request arrived first. The subject-found report supplies the first evidence of its priority. On simplex the participants instead hear a public turn after a clear gap.

**Matthew adopted Choice A on December 6, 2026.** A non-polled station can now express advisory priority in a valid short version-0 chat or recovery hand-raise. The twelve baseline traces model ordinary raises. Their chair learns priority from DATA, and only the priority class in a committed grant evidences honor. [Decision and counterfactual](../../adr/proposed-hand-raise-priority.md)

**Gaps.** The research scheduler supplies cycles, admission, grants and selective ACKs. It does not advertise private queue depth, exact future position, draft changes, human priority class, field-level authorization, guaranteed audience delivery, or a retroactive recall of an already-keyed grant. Use local controls and ordinary public coordination for those needs. These authored listening and service choices permit deterministic replay. Their utilization figures describe these sessions, with full-call IDs and a deliberately conservative row allocation. They do not measure RF coverage or interoperability.

## Which bytes and which order are pinned?

Across e76ca54 and 648aa33, the **multiset of SHA-256 hashes of the original decoded stream bytes matches within each file** for all 267 turns. At 53 step positions in eight sessions a different stream now occupies the slot. The four simplex reorders vary where a short-time caller enters a voluntary conversation and exercise waiting and yielding independently of a chair. They are authored order changes; they provide no evidence for grant scheduling. The public turn count, embedded content and participant roster stayed fixed. The elapsed-time comparison below uses each revision's `channel.metrics.elapsed_s`; the final UTCs independently give the same deltas.

| X1b | Changed step positions | Priority step before → after | Elapsed delta (s) |
|---|---:|---:|---:|
| 01 | 5 | 14 → 13 | +90 |
| 02 | 0 | 14 → 14 | +90 |
| 03 | 0 | 14 → 14 | +270 |
| 04 · simplex | 8 | 14 → 12 | +2 |
| 05 | 7 | 14 → 15 | +270 |
| 06 · simplex | 0 | 14 → 14 | 0 |
| 07 · simplex | 6 | 14 → 13 | +1 |
| 08 | 0 | 14 → 14 | +270 |
| 09 | 5 | 14 → 13 | +110 |
| 10 · simplex | 8 | 14 → 12 | +2 |
| 11 · simplex | 6 | 14 → 13 | +1 |
| 12 | 8 | 14 → 15 | +270 |

Elapsed time changed in **11 of 12** sessions. CI compares raw SHA-256 at every `filename#step` with the reviewed 648aa33 order. These hashes include the actual serialized stream bytes, independently of SCRIBE-ID1 canonicalization. Review any intentional new order as a manifest change. [Pinned stream/order manifest](stream-order.sha256) · [Counterfactual outside the twelve](../exchange-design/priority-counterfactual.json)

**Same order, later grants.** In session 02 the chair needed the hand-raise evidence in open cycle 33 before granting step 14 in cycle 34. One extra 90 s cycle shifts the end. Sessions 03 and 08 wait through cycles 22–24 for the advertised request window before step 14 takes cycle 25. Each finishes three cycles (270 s) later. The ledgers insert waiting before the same selected senders. A silent cycle occupies elapsed time without adding a public step.
