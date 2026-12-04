# M3 checkpoint: offline net control and VHF audio

This is a QUILL-only development checkpoint. It runs from files and a virtual
sample clock. Nothing opens a sound device, serial port, CAT connection, or
radio. No rig, over-the-air, or Part 97 qualification is implied.

## Run it

From the repository root with `quill/requirements.txt` installed:

```sh
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
out=$(mktemp -d)
python -m quill.modem.net_m3 --vhf-wave "$out/data.wav"
python -m quill.modem.admission_m3
python -m quill.modem.net_transfer_m3 --backup-misses-first
python -m unittest -v quill.modem.test_m3 quill.modem.test_net_transfer_m3 quill.modem.test_admission_m3
```

The command emits machine-readable results and optionally writes a new 12 kHz
mono 16-bit PCM VHF data capture. Tests include CRC rejection, ambiguous HF
join bindings, wrong VHF request and lane, hidden-terminal collisions, stale
timing, and both HF echo profiles. The test inputs use synthetic calls and data.

## HF replay results

The cold hand raise is an actual seeded 250-baud reference PHY round trip
(8 B, CRC-8/ATM). A hash joins the pending queue, but only a separate full
identity and nonce decoded in the fixture's preassigned membership response
window can promote it to a DATA grant. Beacons and claims also traverse the
reference PHY with protected length and CRC. Grants are scoped to the current
cycle, recognized controller and generation. A missed
beacon clears transmit authority immediately. A station that hears only an
echo learns just the reservation, never a grant or permission to echo again.

| Cycle | Expected result |
|---|---|
| 0 | Cold hand raise and full-ID response both decoded from reference I/Q. |
| 1 | One real admission grant in the fixture; hidden listener misses the beacon but decodes the 11 B reservation echo from IQ. |
| 2–3 | Controller loss; no DATA grants. The hidden listener retains cycle 1's lane map. |
| 4 | Recovery beacon with no grants. The hidden listener's lease expires; its older authority observation cannot validate the backup claim in this fixture. |
| 5 | Connected follower accepts the new generation and its first fresh grant. |

The 7 s window budgets the compact frame's 5,560 ms waveform plus at most
1,440 ms for key-up, carrier clear, recovery, uncertainty and dispatch delay.
The actual rendered waveform drives a `SimRadio` only after this check. Exact
boundaries tested: +440 ms after nominal 1 s transitions sends and +441 ms
suppresses; 1,356 ms transitions + 50 ms uncertainty + 34 ms lateness sends
and 35 ms suppresses. The separate tagged 12 B profile tests +184/+185 ms.
Both fail closed before any simulated PTT event if a bound is missing, stale,
or too large. Early invocation schedules at second 82, never earlier; the
final second stays silent. The high-latitude flutter limitation remains as
measured in [the echo sweep](../research/channel/ECHO_FER.md).

### Explicitly separate experimental HF profile

The codec in [hf_control_m3.py](hf_control_m3.py) uses a local experimental
profile identifier `0xE1`, not a registered production profile. It preserves the
documented network-order 30 B prefix, traffic extension, two ranked backup
hashes, 6 B admission records, 8 B grants and CRC. The experiment adds a
two-byte echo-delegate short ID immediately after the map. The claim body
names the predecessor hash and its last heard cycle. The separate identity
response binds the net, generation, cycle, request sequence, 12 B full call
and nonce. The supplied fixture directory deliberately rejects ambiguous hash
identities. The cycle 1 beacon is 64 B and its reference I/Q replay is exact.

No format or on-air adoption is implied. The probe's 22 s control-window check
uses measured **sample count from the generated waveform** and an explicitly
assumed 1 s combined transition allowance, not measured radio key-up/tail.
It carries up to two existing 15 B M2 transport ACKs as counted trailing
records. The 128 B cap rejects a combination that would require deferral
instead of letting it spill into DATA time. This codec cannot encode
lane 8 in the inherited three-bit grant lane field. Use lanes 1/7 or 1/4/7
for these experiments.

### Dynamic admission

The separate `admission_m3` replay no longer preassigns an identity reply
slot. A heard 8 B hand raise enters a bounded pending queue. On the next
beacon the controller advertises ACK status 0 and a grant with short ID 0,
linked to that exact token and sequence; the grant authorizes only the
full-call/nonce response. It is valid for that cycle and should not be
confused with a normal DATA grant. Unknown callers do not need a directory
entry to see the pending response grant. The controller installs the verified
call's short ID for this fixture only after decoding the scheduled response.
A later status 1 and normal grant authorize the M2 DATA burst.

The cold fixture decoded the join in cycle 0, received the identity on lane 7
in cycle 1 (22,500–30,608 ms within the 22–42 s grant), and recovered 96 exact
application bytes on lane 7 in cycle 2. Tests also covered a missed beacon,
an out-of-window response, a hash/sequence mismatch, collision handling at
binding, a fully established net, and non-renewing duplicate requests. This
is a scheduled offline exchange, not authentication: a CRC or routing hash
does not prove station identity.

## Granted HF DATA

The M3 grant now controls the actual M2 wideband PCM path. The bridge renders
one M2 compact frame on the granted lane, gives the original grant deadline
to the existing simulated radio and rechecks the lane and timestamps before
delivery. The fixture recovers 96 exact bytes on lane 7. A missing or stale
grant prevents dispatch; replay under the wrong M2 binding produces no DATA;
the same slot cannot be keyed twice by the same simulated radio.

### Multi-grant recovery

The separate `net_transfer_m3` replay sends M2 compact DATA only under a live
grant. At protected beacon decode the sender applies only transport ACKs
for its own bound transfer. On a verified change of controller it drops the
old controller's bitmap, then takes the backup's own acknowledged state.
That prevents old ACKs from masking a fragment the backup never heard. The
two controllers maintain independent M2 receivers; the clean backup hears the
same valid frames as the active station, while loss can be injected independently.
No shared completed inbox or implicit state transfer is assumed.

| Scenario | Expected exact recovery |
|---|---|
| 337 B, 4 fragments | Both controllers miss fragment 1 the first time. Retry only fragment 1: 5 DATA bursts. |
| 1,000 B, 9 fragments | Both miss fragment 1; backup independently misses fragment 0. Retry only fragments 0 and 1: 11 DATA bursts. |
| Controller loss | No DATA at cycles 3, 4 or 5. Backup first grants DATA at cycle 6; its snapshot replaces the old ACKs. |

The fixture starts with an admitted connection and applies faults before
completion. Transfer state that survives process restart, completion-ledger
replication across a controller failure *after* delivery, and dynamic
admission are separate cases. A clean recovery depends on available
retries and a reachable agreed backup.

## VHF candidate

The 1,200-symbol/s binary audio candidate selects 1,200 Hz or 2,400 Hz at
12,000 samples/s (10 samples/symbol). It uses eight sync/preamble bytes,
one length byte, payload, and a CRC-32. It is not AX.25, a released waveform,
or a measured FM-radio channel. The receiver searches sample phase,
demodulates using two quadratures for each tone, and rejects bad CRCs.
The synthetic fixture uses seeded additive audio noise. The decoded beacon
enables joins only on single RF channel timing. A decoded schedule must
bind to the actual join token and sequence before it can schedule DATA.

| Event | Start–clear (ms in broad cycle 3) |
|---|---:|
| Beacon | 0–914 |
| 8 B hand raise, slot 2 | 5,800–6,540 |
| Schedule and admission ACK | 9,800–10,807 |
| 64 exact application bytes | 11,800–12,920 |

Each keyed estimate includes 300 ms lead and 300 ms tail assumptions.
A 4 s join slot fits the modeled 140 ms waveform plus up to 3,860 ms
of transitions; a one-millisecond overrun is rejected. In a separate test,
two hidden transmitters on the same slot both fail, while the attempt in the
other slot decodes. One 18 s cycle includes a 500 ms final guard.

## Not complete

This checkpoint is not an interoperable M3 release. The HF control bytes
are an explicit experiment; the actual profile ID, designation, and new
identity fields need protocol review. Admission schedules and protects the
identity response on the wire; the test fixture still provisions the
receivers' short-ID directory after bind. Multi-grant selective repeat is
implemented for the stated offline election fixture, but persistent session
bindings and delivery ledgers are not. This models one connected election rather than convergence across arbitrary
partitions; gives no live transmit permission; and does not implement
persistent generation state, explicit handoff, or cycle/generation rollover. The VHF candidate is not yet validated
through FM rig audio filters, squelch, sample-rate offsets, or measured
switching delays. Hardware/PTT backends, diagnostics and conducted qualification
are later milestones, not prerequisites for running these offline checks.
