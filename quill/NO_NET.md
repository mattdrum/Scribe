# No-net operation

A QUILL station can listen, discover peers and have a directed conversation
without a controller. Scheduled nets and no-net contacts are peer operating
profiles. A station may remain in either one. All results below are offline.

## Compact listening heartbeat and multi-lane discovery

The compact wire format carries a **16 B** heartbeat including CRC-32. Standard
identities of up to seven canonical characters travel in full on every beat.
The receiver selects the format from the protected PHY length (16 or 28 B).
The first 12 bytes are one unsigned big-endian integer with the following fields,
most significant first. The remaining four bytes are the big-endian IEEE
CRC-32 of those 12 bytes.

| Field | Bits | Encoding |
|---|---:|---|
| Identity form and value | 1 + 37 | 0 for reversible base-38 callsign, 1 for a 32-bit full-callsign CRC in the low bits |
| Locator | 15 | ((first letter × 18 + second letter) × 100) + two decimal digits, A=0; valid values 0–32399 |
| Flags | 3 | From high to low: valid report, SNR capable, QSO wanted |
| Sequence | 8 | Modulo 256 |
| Report subject and SNR | 16 + 8 | Previous subject token and signed whole dB in 2,500 Hz; both zero when absent |
| Band/mode interest | 8 | Same optional nibbles as the full format |

For reversible packing start at zero, multiply by 38 and add each symbol's
one-based position in `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ/`. Reject empty
calls, invalid suffix syntax, zero digits or overlong representations. This
is a QUILL encoding. For 8–12 character calls including suffixes, the proposed cadence sends
the 28 B full identity on the first actual transmission and every second
transmission thereafter. A deferred opportunity keeps the identity due. Intermediate
16 B records use the full callsign's CRC-32. Two successive transmissions
average 22 B before coding. The previous four-opportunity cadence averaged 19 B.
A listener accepts a reference only with one matching recent direct identity (900 s freshness). A missing full beat can
delay first contact. Hashes can alias before both identities are learned;
use the full record to disambiguate before addressing or binding a session.

The short burst is 128 information bits, 400 coded bits, eight 64-symbol blocks
and the same 4.280 s fixed framing: **6.328 s** plus 1 s modeled radio transitions.
For shared HF discovery the approved profile uses nine centers −1200 through
+1200 Hz in 300 Hz steps in the nominal 2.7 kHz passband. Choose a fresh
uniform lane per opportunity. The earlier ten-lane experiment also measured fixed callsign-hash assignments.
Keep randomized start time, rate limit, lane sensing and half-duplex silence
on all receive lanes during one's own transmission. The listening station
needs simultaneous wideband reception. Use fixed gain with headroom, or a receiver
that can restore its measured gain after digitization. [Receiver margin, identity and shared-traffic trials](research/net/SHARED.md). [Single- and ten-lane capacity, decoder and spectrum results](research/net/COMPACT.md)

## Sharing lanes with an active net

On the nine-lane HF grid, the default reservation is two lanes including the beacon lane. The controller may select three lanes including the beacon lane. After decoding a current beacon, choose heartbeat and directed-request lanes uniformly from the remaining seven or six. Check the chosen lane for a carrier. Reply on the actual received request lane. If that lane is now reserved at the replying station, defer the reply and let the caller retry. On lease expiry, reopen all nine lanes. [Beacon field and expiry](research/NET_DESIGN.md#nine-lane-hf-reservation-draft) · [Receiver requirements](RECEIVER.md)

## Original listening heartbeat

One heartbeat is **28 B**. Send it as one short normal 250-baud HF burst,
with a protected PHY length word of 28. Rate-0.32 IRA maps its 224 information
bits into 700 coded bits. Thirteen 64-symbol pilot/data blocks take 3.328 s;
the common sync, protected header and postamble take 4.280 s.

Total keyed-baseband duration is **7.608 s**; the timing model reserves **8.608 s**
with 0.5 s each for PTT and tail. Retain the 250-baud profile for any future
unattended HF heartbeat. Local, operator-initiated operation is the proposed
first-test scope. [Regulatory direction](research/REGULATORY.md)

| Offset | Bytes | Field |
|---|---:|---|
| 0 | 1 | Version/type 0x20, station listening |
| 1 | 1 | Flags: bit 0 QSO wanted, bit 1 can report SNR, bit 2 valid report; other bits zero |
| 2 | 12 | Actual uppercase callsign including applicable suffix, ASCII, right NUL padding; reject unrepresentable IDs |
| 14 | 4 | Four-character Maidenhead locator, uppercase |
| 18 | 2 | Subject of optional SNR report, low 16 bits of CRC-32 of unpadded canonical callsign |
| 20 | 1 | Signed whole dB in 2,500 Hz measured at the reporting station, range −128…127 |
| 21 | 1 | Rolling sequence modulo 256 |
| 22 | 1 | Optional interest, high nibble band, low nibble mode |
| 23 | 1 | Reserved zero |
| 24 | 4 | Big-endian IEEE CRC-32 over bytes 0–23 |

All multibyte integers are big-endian. Clear the report fields when the report
is absent. A report requires the capability flag. A receiver can still measure
a heartbeat that contains no report. Interest nibbles are advisory: 0 means
unspecified in either half; experimental band codes 1/2/3/4 mean 80/40/20/2 m,
mode codes 1/2/3 mean normal HF, flutter DATA, VHF simplex. Unknown interests
are display-only. Do not use a 16-bit token for station identification; when
local callsigns collide on the token, display the report subject as ambiguous.

In the simulated profile each station has a random slot phase. The 30 s slots
assume a common time reference. A station gets one opportunity every five or
nine slots (120 or 240 s **minimum** interval respectively). Pick a fresh
uniform start inside that slot, leaving room for the entire keyed interval.
Listen first; a busy channel skips the opportunity. There is no immediate
retry, ACK storm, or automatic answer to a heartbeat. Suspend periodic attempts
during a QSO or while following/controlling a net. Real clocks, carrier detection
and radio transitions require separate validation.

## Heard list, QSO, forwarding and transition

- **Heard list.** Store full call, locator, QSO/interest flags, last-received
  time and local receive SNR from each valid heartbeat. Show direct observations
  younger than 15 minutes. Optionally send the eight most recent in a directed
  message: type 0x23 + count (2 B total), then 4 B per entry (16-bit subject,
  signed SNR, age in 10 s units), then CRC-32 (4 B). Total 6–38 B before
  addressing. Keep shared reports under (reporter, subject token); preserve
  their age and never add them to the directly heard list. The simulation
  supplies link SNR; a calibrated real receiver estimator remains open.
- **Answer and reply.** The operator selects a recently heard full callsign.
  An addressed answer opens a local QSO; receipt opens it at the other end.
  Use DIRECT 0x21 or REPLY 0x22, 12 B each for original sender and final
  destination, 4 B message number and 1 B remaining relay hops. Add body and
  4 B CRC-32 (34 B envelope overhead). A reply echoes the message number.
  Within the 1,792 B transport profile this leaves 1,758 B for message body.
  Carry the envelope as opaque QUILL DATA fragments. Bind the first-hop
  session/source to the heard callsign before using its selective ACKs. An
  ambiguous short ID requires explicit binding. No-net answers use a clear
  channel, random deferral and an addressed response opportunity; once peers
  agree on a turn, only its owner sends. End the contact or cancel an unanswered
  attempt to return to listening. Negotiated turn timing and binding under
  loss are proposals; the simulation below measures discovery only.
- **Optional relay.** Default off, zero hops. When opted in, a relay can hold
  up to eight addressed messages for up to 15 minutes. A receiver can release
  one for the next hop, decrementing its hop budget (maximum initial budget
  two). Preserve original sender, destination and message number. Suppress
  duplicates by source, destination, type and number. First-hop receipt means
  custody only; a REPLY from the final destination is evidence of end receipt.
  Suppress repeat delivery of completed keys through the retry horizon and
  avoid number reuse in that interval. Persistent queues and confirmation
  across restarts remain open. An actual transmitting relay would need its
  own station identification. The prototype's release operation is explicit.
- **Form a net.** A station can volunteer as controller from a listening
  state or active QSO. It announces a fresh net ID, generation, next cycle
  boundary and backup roster using the existing net beacon. A participant
  switches only after validating the controller and schedule, suppresses
  its heartbeat and enters the existing join/grant procedure. Finish or
  requeue outstanding peer fragments with the same object IDs. Competing
  unrecognized founders prompt a hold until authority is resolved. On
  explicit release, clear old grants and resume randomized listening slots.
  The state tests exercise answer, reply, volunteering and following; RF
  convergence during simultaneous formation remains open.

[Reference framing and state](research/net/no_net.py) · [DATA fragmentation and ACKs](PAYLOAD.md)

The offline initial HF-4 formation beacon uses the 30 B v0 prefix, two or
three backup hashes, and CRC-32. With two backups it is 42 B. The listener
checks profile, expected controller hash, unique roster, first-cycle time and
CRC before following. The initial beacon contains no data grants.

## Offline discovery experiment

The net simulator offers independent `--mode no-net` and `--mode net` entry
points. Each discovery run spans 36 minutes with 12, 24 or 48 listening
stations. The same 24 placements and slot phases per load are used for both
aligned and randomized starts. An aligned control keeps the same phase each
round and keys exactly at the slot boundary. The effect measures the cost
of persistent collisions with that particular timing policy.

Positions are uniform on a unit torus. Pair SNR is 10 minus 32 times toroidal
distance in dB. An isolated heartbeat is considered reachable at ≥−8 dB.
A peer senses a ≥−4 dB carrier after 250 ms. Any overlapping ≥−10 dB carrier
at a receiver, or its own keyed transmission, destroys reception. Key-up and
empty-carrier tail count as occupied time. Links are fixed over each run.
There is no capture, independent fading, periodic clock slip or external
traffic. Reachable directed pairs form the coverage denominator. Collision
fraction counts blocked reception opportunities after CCA, not whole packets
lost everywhere. Latency summaries condition on a peer actually being heard.

| Stations | Minimum interval | Reachable pairs heard, aligned → random | Blocked receptions, random | First peer, random (s) | Pair p95, random (s) |
|---:|---:|---:|---:|---:|---:|
| 12 | 120 s | 9.5% → 95.6% | 45.5% | 24 | 1128 |
| 12 | 240 s | 27.3% → 97.1% | 29.6% | 37 | 1194 |
| 24 | 120 s | 0.5% → 82.5% | 65.4% | 29 | 1624 |
| 24 | 240 s | 8.4% → 84.5% | 46.6% | 26 | 1673 |
| 48 | 120 s | 0.0% → 45.1% | 87.7% | 77 | 1961 |
| 48 | 240 s | 0.1% → 64.5% | 68.9% | 38 | 1887 |

First-peer time is the average of the runs' station medians. Pair p95 is
the average of run p95s for discovered directed pairs. Both are measured
from cold start. At high load a station can hear someone quickly while
many particular pairs still have no contact. Use randomized starts and the
240 s minimum as the initial dense-channel research setting. Sparse traffic,
mobility and concurrent QSOs could change the choice. This sweep includes
only heartbeats. Directed/relay traffic, overlapping net formation and
schedule performance with independent heartbeats are still unmeasured.

A separate sample-level decoder searched short offline buffers for the
protected header, then checked LDPC and heartbeat CRC. At −8 dB it recovered
24/24 isolated AWGN heartbeats and 19/24 under the mid-disturbed 2 ms / 1 Hz
model. It accepted 0/24 noise-only buffers. Frequency offsets were ±10 Hz
and start times 0.8–1.2 s. These small trials use a noise-only prefix; the
discovery model's deterministic −8 dB threshold is optimistic for faded
links. Continuous scanning and real-radio sensitivity remain open.

Reproduce from the repository root in the pinned environment:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
cd quill/research/channel
python heartbeat_rx.py
python flutter_spectrum.py
cd ../net
python -B -m unittest -v
python -B traffic.py --mode no-net --seed 4100 --runs 24
python plot_profiles.py
```

Seeds 4100–4123 are paired across timing arms. The isolated-burst decoder
uses seed 7302; the spectrum fixtures use identities 0–26.
[Discovery CSV](research/net/results/discovery.csv) ·
[Decoder results](research/channel/heartbeat_rx.csv) ·
[Checkpoint plot](research/plots/flutter_discovery.png)
