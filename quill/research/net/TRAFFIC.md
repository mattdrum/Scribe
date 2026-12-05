# First scheduled object-traffic results

The endpoint is an entire opaque object checked and reassembled at the controller.
Each row aggregates 24 paired runs. Each run starts with 12 fully hidden entrants,
four each offering a 48, 400 or 1,000 B object. The 36-minute horizon includes cold
admission, a controller crash and retransmissions. The denominator is all 288
offered objects, including stations that never join. A confirmed object also has
its full receipt bitmap back at the sender.

| Profile | Max sends per fragment | Joined | Objects delivered | Sender confirmed | Object goodput (B/s) |
|---|---:|---:|---:|---:|---:|
| HF, four lanes | 1 | 271 | 114 | 89 | 0.50 |
| HF, four lanes | 4 | 271 | 178 | 149 | 1.19 |
| VHF, open windows | 4 | 284 | 175 | 174 | 1.07 |
| VHF, callsign groups | 1 | 288 | 144 | 128 | 0.75 |
| VHF, callsign groups | 4 | 288 | 234 | 229 | 1.66 |
| VHF, groups, slower 2.4 s hand-raises | 4 | 288 | 226 | 223 | 1.53 |

Two backups and a two-miss trigger apply to these six rows. Goodput counts only
complete, unique application bytes over total elapsed time. The four-send option
cost 197 extra fragment transmissions on HF and 205 on grouped VHF. Being admitted
does not guarantee a complete card before the run ends. Round-robin service can
still spend turns on stations with no outstanding data.

**VHF join.** The means of the per-run conditional p95 join times were 1,496 s
with open windows, 603 s with groups, and 751 s with groups and a 2.4 s hand-raise.
The corresponding fractions of attempted hand-raises with keyed overlap were
97.7%, 64.8% and 46.0%. The longer keyed interval leaves fewer legal launch
times in a 3 s slot. A lower overlap fraction can therefore accompany longer
waits. Keep the guarded groups as a VHF prototype candidate. These long cold-start
delays and unmeasured radio transitions remain open issues.

**Takeover.** The primary's last valid beacon is cycle 7. It disappears before
cycle 8. Eligible backups count missed beacons, use the lower unsigned CRC-32
of the canonical callsign to break simultaneous claims, and break hash ties by
full callsign. The simulator resolves the claim round in that order, assuming all contenders
hear the winner. Both backup rosters elected B0SIM. The winner increments
the authority generation, advertises for one cycle, then issues fresh grants.
Grant gaps below run from the last normal beacon boundary to the first boundary
at which new grants can be issued. Actual assigned turns occur later in that cycle.

| VHF grouped profile, four sends | Claim cycle | First grant cycle | Grant gap | Objects delivered / offered |
|---|---:|---:|---:|---:|
| Two backups eligible after two misses | 9 | 11 | 60 s | 234/288 |
| Three backups eligible after three misses | 10 | 12 | 75 s | 237/288 |
| Three backups unavailable for five cycles, then three misses | 15 | 17 | 150 s | 236/288 |

With 90 s HF cycles the two-miss case gave a **360 s** grant gap. The outage
changes which stations receive subsequent grants, so the small differences in
completion counts do not establish a benefit from a longer outage. The model
assumes a connected backup roster with audible ordered claims, replicated
admission/fragment/ACK state, and a fail-stop primary. It does not exercise
replica transport, partitions, divergent elections, false claims from a single
backup's receive fade, graceful rotation, or a returning stale controller.

After two globally absent beacons, clients may contend only for short addressed
recovery requests in a separate six-second interval. Claims have the first six
seconds reserved. Fallback grants no payload turns. In the prolonged VHF outage,
1,975 of 1,990 fallback requests overlapped and 12 were heard by another listener.
A request does not itself restore authority. [Per-run results](results/traffic.csv)
· [Checkpoint plot](../plots/traffic_checkpoint.png)

## What consumes time and bytes

- **HF.** Four lanes, 90 s cycles. The first 14 s are reserved for the controller.
  Lane zero is available to narrow hand-raises throughout the receive phase,
  including time concurrent with uplinks on the other three lanes. Every third
  cycle starts that phase with a 20 s all-lane check-in window. There are up to
  two 20 s data rows with up to three distinct assigned speakers per row. The
  last second is reserved. Up to two prior admissions are announced per beacon.
- **VHF simplex.** One RF channel, 15 s cycles. A 1.8 s beacon reservation
  precedes one 3 s check-in slot, or two every third cycle. A 2 s schedule
  reservation follows, then one assigned data turn, ending 0.5 s before the next
  cycle. Each group opens on cycle modulo four, using CRC-32(canonical callsign)
  modulo four for membership. A four-byte BLAKE2s digest, interpreted big-endian, over the round as uint16 big-endian followed by the ASCII
  callsign selects a slot modulo the slot count. The modeled round is the cycle
  number. Open comparison stations may try anywhere in the same total window.
  Missing the beacon suppresses VHF joins; missing either current control frame
  suppresses the data turn.
- **Contention.** The common interval-overlap model uses 200 ms sensing steps,
  idle-channel persistence 0.25, exponential randomized busy deferral and
  expanding retry delays. It applies only to hand-raises and recovery. A full
  keyed interval must fit before the boundary; simultaneous starts or overlapping
  carriers fail even without modulated audio. HF hand-raises occupy 1.95 s. VHF
  reserves 3 s and tests **assumed** occupancy of 1.4 or 2.4 s, including PTT,
  message and tail. These are sensitivity inputs. All clients are hidden from
  one another in this sweep, so most double transmissions cannot be sensed.
- **Scheduled data.** The controller assigns round-robin turns to admitted
  members. Each grant expires that cycle. One turn carries at most one fragment
  or one retry. DATA has an 18 B header and a 4 B frame CRC; a selective bitmap
  ACK is 15 B. A 1,000 B object occupies 1,198 DATA bytes in nine fragments
  before ACKs or losses. Both arms transmit cumulative ACKs. At most two
  queued bitmaps fit in each cycle beacon, including after takeover; duplicates
  refresh a bitmap. A lost final ACK can leave an object delivered but unconfirmed.
  [Opaque payload framing and ARQ](../../PAYLOAD.md)
- **Control budget.** The experiment extends the design note's control container
  with four bytes before variable records (bitmap count, group count, 16-bit
  round). Size in bytes is 38 + 4 per backup + 6 per admission + 8 per grant
  + 15 per object ACK. Piggybacked ACKs include their individual CRC. A full HF
  beacon with two backups, two admissions, six grants and two bitmaps uses
  136 B. VHF sends grants and admissions in its same-cycle SCHEDULE. Sizes are
  charged to their own windows. The script checks each scheduled transmission
  fits. Assumed control rates are 17 B/s (HF) and
  80 B/s (FM), with 450/350 ms fixed burst time and 200/300 ms guard. Scheduled
  DATA budgets 2.2/1.4 s fixed including transitions plus encoded-body time
  at those assumed useful rates. This presumes an unvalidated variable-length
  PHY; the current 60 s fixed F4 waveform cannot fill these short grants.
- **Link and load assumptions.** Each station has a unique prebound short ID and
  one offered object at time zero. Clients receive each beacon or VHF schedule
  with probability 0.96. A bitmap has an additional 0.90 reception probability.
  A nonoverlapping hand-raise decodes with probability 0.95; each transmitted
  fragment decodes with probability 0.85. Data erasures are paired by station,
  fragment and attempt across profiles. The first result bypasses callsign/ID
  registration and models no partial packet corruption, capture, hardware timing
  distribution, real-time clock uncertainty, correlated fades or other-user
  interference. These packet probabilities are scenario inputs independent of
  the three-path waveform results.

## Reproduce

From the repository root in the pinned research Python environment:

```sh
cd quill/research/net
python -B -m unittest -v
python -B traffic.py --legacy-vhf --seed 4100 --runs 24 --output results/traffic.csv
MPLBACKEND=Agg python plot_traffic.py results/traffic.csv ../channel/three_path_diagnostic.csv ../plots/traffic_checkpoint.png
```

Seeds 4100–4123 are reused across all eight scenarios. Each scenario has 24 HF
cycles or 144 VHF cycles. The original admission-only sweep remains available
in [the net study](README.md).

The next checkpoint substitutes actual 250-baud DATA burst times into the HF
schedule. It also exercises independent no-net heartbeat traffic at 12–48
stations. [HF slot cost](../channel/FLUTTER.md) · [No-net protocol and results](../../NO_NET.md)
