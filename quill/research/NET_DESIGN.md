# QUILL net v0 research design

**Scope:** round-robin, controller-scheduled, half-duplex amateur-radio net.
This is a proposed interoperable framing experiment, not a firmware release or an
authorization to transmit. PHY, MAC and application errors are reported separately.
The inputs and outputs of the QUILL payload service are opaque byte strings.
QUILL carries uncompressed or compressed object fragments identically; it does not
parse SCRIBE, negotiate SCRIBE grammar, or confer authority on anything heard over RF.

## Nine-lane HF reservation draft

This revision uses a nine-lane, 300 Hz grid. The default net reserves **two lanes including the beacon lane**. The controller may select three including the beacon lane. A reservation-capable beacon or recovery beacon carries a two-byte, big-endian lane bitmap within its CRC-protected control payload, following the four-byte traffic extension and before the variable records. Bit zero denotes the lowest-frequency lane. Bits 9–15 must be zero. Set exactly two or three bits, including the transmitting beacon's lane. Lane 1 is the rendezvous in the simulation. The two-lane map uses indices 1 and 7 (0x0082), and the three-lane map uses 1, 4 and 7 (0x0092). Beacon airtime includes the field. Use a distinct negotiated/recognized profile identifier when implementing this extension.

On receipt of a valid, newer beacon for the active net, replace the local reservation. Count cycles against the advertised 90 s boundary. A map from cycle c expires at the start of cycle c+3 if neither of the next two beacons refreshes it. Busy energy, missed beacons and stale duplicates cannot acquire or extend the lease. Previously unheard stations continue normal random selection and channel sensing. Members still need a current grant to send DATA. The expiry rule applies only to no-net avoidance. The research model maintains a single net with continuous cycle numbering across takeover. Simultaneous net claims and cycle rollover remain outside this profile trial.

The baseline beacon has two backup records and the traffic extension. Its simulated size with a reservation is 48 B plus 6 B per admission, 8 B per grant and 15 B per queued selective ACK. The maximum established-net three-lane case has six grants and two ACKs (126 B). The controller transmits on one lane. The 22 s control window is charged before the uplink rows. [Admission and reservation trials](net/RESERVATIONS.md) · [Receiver requirements](../RECEIVER.md)

### Profile-bound reservation echo

The two-lane HF profile defaults to an **11 B single-hop echo**. A three-lane net may enable the same encoding. The recognized compact profile, protected PHY length 11, designated slot (seconds 82–89 of the 90 s cycle) and highest-numbered reserved lane together identify the echo. A receiver must know the profile before interpreting an untagged record. An unknown profile or mismatched length, lane, cycle, generation or CRC is discarded. Use a separately agreed legacy profile for the tagged 12 B record.

| Offset | Bytes | Network-order field |
|---:|---:|---|
| 0 | 2 | Net ID |
| 2 | 1 | Controller generation |
| 3 | 2 | Originating beacon cycle |
| 5 | 2 | Exact lane bitmap from that beacon |
| 7 | 4 | IEEE CRC-32 over transmitted bytes 0–6 |

Only the directly assigned member that decoded the original beacon may echo once. Receiving an echo permits lane avoidance through the original cycle's expiry and confers no grant. With 5,560 ms of modulation, the sum of bounded transitions, uncertainty and dispatch lateness must fit **1,440 ms**. Suppress before PTT when any bound is missing or the sum exceeds the budget. The final silent second is preserved. [Alpha timing gate](../ALPHA_MODEM.md#echo-acceptance-test) · [Channel measurements](channel/ECHO_FER.md)


## Profiles and timing

Time zero is the predicted first preamble sample of a cycle beacon; receive timestamps
refer to that boundary, after group-delay calibration. All wire times below are integer
tenths of a second. UTC disciplines the controller and provides an epoch for fresh
joins; slot timing is recovered from the beacon sample clock. A station that misses
the current grant must not transmit scheduled data. Each transmit grant is an airtime
budget including key-up, coding, tail and guard, not a byte-budget guarantee.
All scheduled packets are independently checked and fragmented/retried as needed.

| Region | Earlier HF v0 timing, 90 s (current shared HF uses the 22 s control window above) | VHF FM simplex 18 s |
|---|---|---|
| Beacon | 0–5 s, control lane, acknowledges prior cycle, carries this cycle's committed grant schedule | 0–1.8 s, same RF channel, current parameters and previous ACK watermark |
| Narrow join | Receive-only intervals on control lane when controller is not transmitting; default 5–89 s except broad window; other lanes may carry data subject to receiver | Use the dedicated check-in window below |
| Optional broad join | Default 20 s (range 5–30 s) on up to all validated lanes every third cycle, no data in that window | 1.8–5.8 s normally, 1.8–9.8 s every third cycle. One or two 4 s slots on one RF channel |
| ACK / schedule | In next beacon; pending joins take effect only when granted | 5.8–7.8 s normally, 9.8–11.8 s on a broad cycle, with same-cycle grants |
| Data | 5–89 s (30–89 on a broad cycle), excluding always-listen lane; grants serve multiple lanes only with validated coordination hardware | 7.8–17.5 s normally, 11.8–17.5 s on a broad cycle, one assigned sender |
| Turnaround / budget | Final 1 s reserved; nominal ≥0.20 s per change of transmitting station within a data region, measure per rig | Final 0.5 s reserved; nominal ≥0.30 s per change including FM squelch/key-up, measure per rig |

For the VHF research profile, the beacon announces the eligible callsign
group and join round. Start with four rotating groups. Each eligible
station hashes its full callsign with the round number to choose one of
the two slots. It makes at most one attempt. A missed beacon, uncertain
timing or busy slot defers the attempt to a later eligible round. On a
missed ACK, the new round number reshuffles slot choices. The controller
assigns subsequent data turns.

Each 4 s slot budgets from PTT assertion through receiver recovery,
including key-up, preamble, hand-raise, silent carrier tail and guard.
Count any overlapping keyed carriers as a collision in the offline model.
The 4 s slot and 18 s cycle are adopted scheduling intervals. Keyed durations of 1.4, 2.4 and 3.2 s, including any empty carrier and recovery allowance, are simulation assumptions pending rig measurements. [Alpha modem’s conducted bench mode](../ALPHA_MODEM.md#conducted-bench-mode-after-alpha)

HF's narrow lane is “always open” to receive when physically possible, not on air
during the controller beacon/ID or recovery. A single wide-IQ receiver must separate
the lanes for parallel uplinks; one station must never be scheduled TX and RX at once.
Use uplink slots with controller receive, and separate downlink/controller transmit
slots that block the controller RX lanes. Participants may overhear and display
CRC-valid chat without a relay; receipt at the controller is the MAC ACK, not proof
all peers heard it. Forward missed chat in explicitly granted slots. Do not infer
repeater performance from simplex timing.

**RF packing:** five 427 Hz 99%-occupied emissions at 500 Hz centers span
`4 × 500 + 427 = 2427 Hz` before edge clearance. This fits a measured 2.7 kHz
passband, but not a nominal 300–2700 Hz audio window with that spacing. Four occupy
1927 Hz; prefer four for a validated stock SSB station and one for first field trials.
Do not treat 99% bandwidth as a spectral mask: 73 Hz nominal gap at 500 Hz spacing
must accommodate carrier offsets, phase noise, rig filter/group delay and leakage.
An SDR controller receiving five independent transmitters does not increase their
individual PEP. A controller simultaneously synthesizing five equal-amplitude
carriers can have a worst-case 7 dB composite crest factor relative to total mean,
and 7 dB less per-lane mean versus single-lane at fixed total mean before extra peak
backoff; do not schedule controller multicarrier TX initially. Channel center, offsets,
passband, permitted operating segments and mode are preconfigured; a beacon cannot
authorize operation at a frequency.

**Airtime arithmetic:** fixed baseline F4 uses 25,300 coded bits, 56 data bits in
each 64-symbol block. `ceil(25300/56) × 64/500 + 1.12 + 0.88 = 59.856 s`
before radio transitions. It carries 1000 useful bytes, or 16.71 B/s. The data-only
asymptote is `500 × 56/64 × .32/8 = 17.5 B/s`. Pacing is a priority target, not
the behavior of this codeword: a 3 s slot with 2 s fixed sync/header and 0.2 s guard
has six complete blocks and only floor(6 × 56 × .32 / 8) = 13 information bytes
before metadata. A 2 s slot cannot fit this preamble/header plus guard. An unpadded
400 B card with 12 B overhead would ideally take about 25.7 s including fixed
overhead, but the current full-length code cannot do that. A 1000 B card in 35 s
needs faster mode, smaller image, caching or progressive layers. Recommended PHY
work: first validate a short protected control mode and 24–48 B chat codewords;
test shorter preamble in beacon-aided slots instead of declaring the pacing met.
VHF target timings require a measured simplex PHY; HF thresholds do not transfer.

**Guard sizing:** budget pairwise clock drift, acquisition error, differential
propagation and hardware delay, not just a nominal UTC offset. Two 50 ppm clocks
can spread 9 ms over 90 s; 3,000 km differential free-space path is 10 ms before
skywave excess; radio key/release delays can dominate. Start conservatively,
measure P99.9 on the actual radios, and suppress TX when uncertainty exceeds guard.
HF initial cap 60 s per data grant. Reserve separate time for station ID.

## Wire formats (proposal; outer PHY header is a separate layer)

Network frames use big-endian multibyte integers and reject wrong length, version,
CRC, type, ranges or schedule overlap. Canonical callsign is upper-case ASCII
assigned base callsign (no padding); operating suffixes kept in the explicit
callsign record, not the hash. The link token is IEEE CRC-32 of that base string
(e.g. the standard input '123456789' gives 0xCBF43926 for the CRC algorithm).
It is a routing hint, neither identity nor authentication. Epochs, sequence
numbers, hashes and lengths are cleartext. CRCs check corruption, not forgery.
The first data-capable admission exchange provides full callsign and nonce;
conflicting hashes are held until a short unambiguous assigned ID is allocated.
Full station ID on RF is separately required.

### Hand raise, 8 bytes

| Offset | Bits | Meaning |
|---|---|---|
| 0–3 | 32 | Callsign routing hash |
| 4 | 8 | Request sequence; unchanged on retry |
| 5 | 2+2+4 | Version, intent (join/chat/bulk/recovery), b3:1 reserved (send zero, ignore on receive), b0 advisory priority under [Choice A](../../docs/adr/proposed-hand-raise-priority.md) |
| 6 | 8 | `ceil(target_payload_bytes/16)`, 255 means >= 4065; zero permitted for join |
| 7 | 8 | CRC-8/ATM, polynomial 0x07, init 0, no XOR-out |

Each controller listens only in advertised join intervals. Request length is
fragment demand, not total object size. Persist just one outstanding request
per station until ACK or retry budget expires. For a `membership pending` grant,
full callsign + nonce follows in a normal response slot before any bulk admission.

### Beacon / schedule

Common fixed beacon prefix, 30 bytes; add backup records, ACKs, grants and a trailing
4-byte IEEE CRC-32 over every preceding byte. `version_type` high nibble is
version, low nibble 0=BEACON, 1=SCHEDULE, 2=CLAIM, 3=HANDOFF; nonzero flags or
unused fields must be zero for v0 except specified flag bits. A VHF SCHEDULE is a
separate frame of the same container with the corresponding cycle/epoch and its
committed grants; PHY must budget its bytes and airtime rather than assume it fits.
Zero or three backups can be parsed; operational default is two, explicitly ranked.

| Offset | Bytes | Meaning |
|---|---:|---|
| 0 | 1 | version_type (v0), public |
| 1 | 1 | Profile: 0 HF-S1, 1 HF-4, 2 HF-5, 3 VHF-FM |
| 2 | 1 | Flags: bit 0 wide-now, bit 1 current grants committed, bit 2 holdover/recovery |
| 3 | 1 | Queue backlog (number of pending requests after listed grants, saturated at 255) |
| 4 | 2 | Net ID |
| 6 | 4 | Authority generation (persisted; compare only in defined committed sequence) |
| 10 | 2 | Cycle sequence (modulo 65536, half-range comparison) |
| 12 | 4 | UTC integer seconds at beacon boundary; subsecond reference from preamble |
| 16 | 2 | Cycle duration in deciseconds |
| 18 | 2 | Broad start offset in deciseconds |
| 20 | 2 | Broad duration in deciseconds when it runs |
| 22 | 1 | Cycles until broad window, 0 means this cycle; 255 none scheduled |
| 23 | 4 | Controller full callsign hash |
| 27 | 1 | Backup count (0–3) |
| 28 | 1 | ACK count |
| 29 | 1 | Grant count |
| 30+ | variable | 4-byte backup hashes in rank order; then 6-byte ACK records; then 8-byte grants; then CRC-32 |

ACK = hash:uint32, request sequence:uint8, status:uint8 (0 seen/pending,
1 admitted, 2 retry-later, 3 hash collision/full-ID needed). ACK status 0 is not
authorization to transmit. Grant = station_short_id:uint16 (0 is unbound join
response ONLY and must reference an ACK), ack_index:uint8 (255 none), control:uint8
(direction bit 7, priority bits 6:5, PHY codepoint bits 4:3, lane bits 2:0),
start:uint16, duration:uint16. Downlink grants name receiver (0 group).
A non-ACK grant needs a previously bound short ID. The packet source header
also carries session ID, object/fragment number, byte length and integrity check;
fragment numbering, selective ACK bitmap and object caps are implementation gates.
Reject grants past the cycle boundary, concurrent grants for one station on two
lanes, and any grants that overlap unavailable intervals or violate half-duplex
controller constraints. Discard all TX grants on bad framing or uncertain clock.

**Overhead stress test:** total beacon bytes = `34 + 4B + 6A + 8G`.
With two backups, four ACKs and five grants it is 106 B. Even a hypothetical
unpadded F4 at 17.5 B/s takes at least 6.1 s for those bytes before preamble/guard;
the example 5 s HF control region cannot carry that beacon. At a 5 s slot,
2 s sync/header, 0.2 s guard and F4-equivalent data rate, the raw budget is only
49 information bytes, before rounding/coding overhead. Initial implementation
must use a longer control region (start at 10–12 s), fewer grants, a separately
validated control PHY or cached schedule templates with a compact delta.
**Never spill a beacon into data time.** Queue uses ACK status and grants plus a saturated backlog count on the
wire; overflow stays in an aged controller FIFO, not an unbounded beacon.
The simulator may use a fixed airtime envelope as an explicit assumption rather
than claim this encoding fits that envelope.

## Scheduling, hand-raises and failover

- The controller schedules weighted deficit round robin in **airtime**, not bytes.
  Start with priority service for 1 pending chat per station per round, then rotate
  aged bulk deficits and cap any one station's early allocation. Reserve at least
  one bulk opportunity every few chat rounds to avoid starvation. In measured
  strong paths adapt at grant boundaries based on ACK history and conservative
  hysteresis; never infer decode availability from RSSI alone.
- Recipients may choose a base fragment and optional refinement fragments. Send
  coarse/independent layers first when supplied by the application. Reorder by
  remaining airtime and deadlines without interpreting SCRIBE. Net feedback and
  local credits prevent large objects monopolizing the next cycle.
- Before hand-raise, sense the lane; on busy draw a random integer number of
  100–300 ms slots with exponentially growing window, capped at a few seconds;
  freeze or redraw while busy and never start if the full burst will overrun.
  On idle transmit with p=0.25 initially, rechecking at each opportunity. The discrete-event study used p=0.375, the midpoint of the 0.25–0.50 range; start nearer 0.25 or 1/k on a single congested lane.
  If an ACK is missing at the next advertised ACK opportunity, retry the same
  sequence (next beacon on HF; same-cycle SCHEDULE or next beacon on VHF).
  Maintain a pending age and expire stale requests. Listen-before-talk applies
  to hand-raises and unscheduled fallback, not as a substitute for slot ownership.
  Independent of MAC LBT, an operator must protect other users from interference.
- **FOLLOW:** Follow the last validated current-generation beacon. On missing a
  beacon, immediately expire data grants. Continue to listen; do not extend old slots.
- **SUSPECT / CLAIM:** At 2 missed beacon opportunities, top eligible backup listens
  until its reserved claim offset; secondary backup waits 3 misses or a strictly
  later claim offset. Any valid old-controller beacon or handoff cancels a pending
  claim. Claims carry generation+1, last cycle and predecessor; repeat with randomized
  offset within a recovery interval if loss is suspected. Candidate issues no data
  grants until one complete listen/advertise cycle has elapsed. This means the first fresh grants are roughly 270–360 s after the last beacon for a 90 s cycle, not immediate failover. No automatic TX if
  that station is not operating where its automatic control is authorized.
- **ACTIVE / CONFLICT:** Bound every grant to net, current cycle, authority
  generation and recognized controller. If two eligible same-election controllers
  are heard, the lower callsign hash wins (full canonical callsign breaks hash ties).
  On hearing a conflict, clients send no scheduled data until one
  consistent schedule is heard; losing controller drops grants and becomes a
  listener. A controller that reboots rejoins as a listener until authority is
  resolved. Advance epoch only on explicit handoff or eligible recovery, not on
  arbitrary larger integers. Persist accepted predecessor/generation state.
- **HANDOFF:** Current controller publishes successor and effective cycle in a
  HANDOFF, repeats it and stops granting past it. Successor ACKs under an assigned
  slot. If transfer is not confirmed, retain old authority or fall silent and run
  backup election. Do not leave two leases active.
- **FALLBACK:** No joined traffic under uncertain authority. If enabled and legal,
  use attended, LBT-only addressed recovery/check-ins with randomized backoff; never
  auto-upgrade fallback to arbitrary chat/file floods. An RF partition can elect
  two controllers; a hash rule converges only once they or a relay hear both.
  It cannot guarantee single authority across a partition. Require an explicit
  confirmable lease/quorum if that guarantee becomes mandatory, at the cost of
  availability. Test partition/rejoin before automatic deployment.

## Collision and hidden-terminal analysis

For k contenders aligned on one idle sense opportunity, independent p-persistence
gives `P(idle)=(1-p)^k`, `P(one)=kp(1-p)^(k-1)`; the remainder collides if
the receiver captures none. For k=10, p=.25 gives P(one)≈.188 and P(collision)≈.756;
p=.5 gives P(one)≈.0098 and P(collision)≈.989. A default persistence of .25–.50 is
sensible only after spreading attempts in time/frequency or estimating k; for a
single congested lane use roughly 1/k or increase backoff. For m ideal independent
lane/time choices, per-attempt collision probability for n simultaneous stations
is `1-(1-1/m)^(n-1)`. Choosing a 200 ms minislot does **not** create one independent
packet opportunity every 200 ms when RF bursts last >1 s. Count interval overlap,
carrier sense, capture sensitivity, and listener turnaround separately.

In hidden groups A and B that both reach the controller but cannot sense each
other, nearly simultaneous and partially overlapping traffic can collide even if
every station obeys CSMA. With independent Poisson hidden starts at aggregate rate
lambda and equal burst length T, unslotted no-overlap probability is approximately
`exp(-2 lambda T)`; beacon-aligned bursts violate the Poisson assumption, increasing
burstiness. Measure with hidden groups and full hidden graph, correlated fades,
optional capture, all nodes offered demand (including non-joiners), ACK loss and
join p95 with censored counts. Limit ingress by widening promised windows,
assigning frequency lanes on HF, and deriving salted per-cycle randomized start
opportunities; useful even if carrier sensing misses hidden stations. Long data
uses explicit grants; failed/missing ACK retries fragment IDs, not duplicate deliveries.

For simulation fairness report Jain's `(sum x)^2/(n sum x^2)` across all offered
stations and separately admitted stations, plus tails. State offered vs saturated
traffic. Throughput counts CRC-valid unique payload bytes per wall-clock second,
including beacon/control and retry intervals. Stratify by channel/topology and
publish seeds and sampled duration. No MAC simulation substitutes for measured
short-control PER curves.

## Part 97 release gates (US; checked December 2026)

This is engineering guidance for Matthew's control-operator review, not a
determination that the proposed QUILL emission qualifies.

| Gate | Consequence for the design |
|---|---|
| [§97.109 control](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.109), [§97.221 automatic data](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-C/section-97.221) | Local or remote control with an attentive operator is the first RF profile. Under (b), automatic stations may operate on 6 m and shorter wavelengths and enumerated HF subbands, subject to other operating rules. Outside (b), an eligible (c) station may only respond to interrogation by a locally or remotely controlled station and occupy no more than 500 Hz, with the rule's excluded channels. Autonomous net beacons, failover initiation and unsolicited hand-raises are not excused by 427 Hz. Evaluate each transmitting station and emission; a composite automatic response may exceed 500 Hz. |
| [§97.305 emission segments](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.305), [§97.307 emission standards](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.307), [FCC 23-93](https://docs.fcc.gov/public/attachments/FCC-23-93A1.pdf) | HF typical data segments are now capped at 2.8 kHz rather than the old symbol-rate cap; band exceptions and privileges still matter. 2 m data is permitted in 144.1–148 MHz, subject to the complete standards, including the comm-quality phone bandwidth limit for the same modulation type, 20 kHz and the specified-code 19.6 kBd provision where applicable. Measure the FM **RF** spectrum and deviation; an audio-band number is not the RF emission width. |
| [§97.3(a)(8) bandwidth](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-A/section-97.3) | Part 97 bandwidth uses a −26 dB criterion relative to mean power within the band; log separately from OBW99. Verify actual keyed RF (preamble, header, payload, tail, ID, drift, rig filter and PA) and spurious levels. A frequency allocation, RF filter width and occupied bandwidth are different. |
| [§97.307(f)(3)](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.307), [§97.309 digital codes](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-D/section-97.309), [FCC practice for publicly documented techniques](https://docs.fcc.gov/public/attachments/DA-23-784A1.pdf#page=1) | The allowed digital code and a publicly documented technique used to facilitate communication are distinct. Do not treat custom binary as automatically authorized on HF, or assume source publication or ASCII armoring by itself settles classification. Publish complete PHY/FEC/net framing, byte mappings, reference decoder and vectors; verify the intended coding path before radiating. The legacy QUILL report is not the compliance decision. |
| [§97.119 ID](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.119) | Identify with full assigned call sign on the transmitting channel at communication end and at least every 10 minutes. Use a permitted method, such as CW or English phone where authorized, or specified-code RTTY under the rule's conditions. An 8-byte join hash never counts. Treat isolated hand-raises conservatively as their own communications and budget ID. Avoid out-of-slot transmissions by reserving ID airtime. |
| [§97.111](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.111), [§97.113 prohibited transmissions](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-B/section-97.113), [§97.203](https://www.ecfr.gov/current/title-47/chapter-I/subchapter-D/part-97/subpart-C/section-97.203) | Use short link-establishment and schedule messages that support lawful two-way amateur contacts, not programming intended for the general public. The protocol's “beacon” is not automatically a Part 97 propagation beacon or an exception to the broadcasting rule. No encoding intended to obscure meaning. |

The listed HF automatic segments under §97.221(b) are 3.585–3.600, 7.100–7.105,
10.140–10.150, 14.0950–14.0995, 14.1005–14.112, 18.105–18.110, 21.090–21.100,
24.925–24.930 and 28.120–28.189 MHz. This is **not a channel plan**: check class
privileges, dial offset and entire emission plus drift at both edges, sharing,
band plans, applicable location and restrictions. Do not program these as default
frequencies or use repeater operation until authorized and characterized.

## Decisions for Matthew

1. **Which gate first?** Recommended: conducted tests, attended VHF simplex
   on two radios, then one attended HF lane once code/ID compliance is resolved.
2. **Where does latency matter?** Make 2–3 s an on-air goal for admitted short
   chat; use reserved fast slots or accept a cycle wait. Test 2 s sync/header versus
   beacon-aided acquisition and smaller codewords before promising faster pacing.
3. **Control budget versus cadence.** Start with 90 s HF, 20 s broad joins every
   third cycle, longer beacon budget or compact delta, and the adopted 18 s VHF cycle. Evaluate the two-slot callsign-group profile against measured rig timing. For a congested five-lane HF deployment, compare every-other-cycle wide windows against the default every-third-cycle schedule.
4. **Failover policy.** Keep two explicitly ranked backups and supervised recovery
   initially. Decide if temporary partition split-brain is acceptable in a lab;
   if not, choose explicit lease/quorum and accept outage on partition.
5. **Short and long PHY cutover.** Keep full F4 for bulk as the baseline. Choose a
   short control/chat candidate and divide large files into CRC-checked progressive
   fragments; choose a 5G code only if coded-burst gains survive real sync/airtime.
