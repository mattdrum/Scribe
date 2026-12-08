# QUILL HF250 receiver and station guide

QUILL is an experimental weak-signal modem for low-power amateur HF. A pair of stations can exchange readable ASCII and binary SCRIBE stream objects. A net can allocate turns and lanes to several pairs. SCRIBE describes the document. QUILL recovers its original bytes. This guide describes the Python HF250 file modem and Package H (draft field station). The implementation and this guide are available under Apache 2.0. No field performance, physical switch timing or radio-chain bandwidth has been qualified here. [License](https://github.com/mattdrum/Scribe/blob/main/LICENSE) · [SCRIBE format reference](Format-Reference)

## Frequency and emission

One HF250 transmission occupies one lane. A wide receiver monitors nine. For lane index `i` from 0 to 8 the USB audio center is `300 + 300i` Hz, or −1,200 through +1,200 Hz about a 1,500 Hz IF. RF center equals USB dial plus audio center. For example lane 4 appears 1,500 Hz above the chosen dial on either band. Tune and verify the entire occupied signal, including the ID and keying edges. The lane centers span the typical 300–2,700 Hz USB audio range. The field station starts the IC-7300 bench with a 2,400 Hz filter. Its actual passband may exclude the outer lanes. The operator chooses the dial. The U.S. Extra trial ranges are 7.000–7.125 MHz (40 m) and 14.000–14.150 MHz (20 m). Coordinate locally and avoid active FT8, FT4, JS8, PSK and Winlink/VARA traffic. [U.S. frequency shortlist and coordination notes](https://github.com/mattdrum/Scribe/blob/main/quill/research/US_FREQUENCY_SHORTLIST.md)

The implemented field waveform is 250-symbol/s binary Gaussian minimum-shift keying (one coded bit per data symbol) with frequency-stepped sync markers. The provisional DATA emission designator is **300HJ2D**, USB suppressed carrier with one digitally modulated audio subcarrier. CW identification uses J2A. The upper limit for these HF data segments is **2.8 kHz at −26 dB**. The table gives the maximum in each column independently over the nine lanes and tested CW placements. The input was generated 8 ksample/s audio. RF measurements through a transmitter remain outstanding.

| Software signal | Central 99% power, Hz | Mean-referenced −26 dB, Hz |
|---|---:|---:|
| HF250 DATA | 210.80 | 296.88 |
| HF250 ACK | 201.30 | 290.04 |
| Full identity | 205.13 | 293.95 |
| CW only | 92.60 | 310.55 |
| Calibration tone | 50.08 | 214.84 |
| Two calibration tones | 160.29 | 258.79 |

The −26 dB width spans the outermost PSD bins at or above the in-band mean minus 26 dB. Central 99% uses the 0.5th and 99.5th cumulative-power percentiles. The table summarizes all 189 generated configurations in `quill/onair/bandwidth.csv`. HF250 DATA occupies about **300 Hz** at −26 dB. Any future wide or OFDM level has a design ceiling of **2.5 kHz occupied at −26 dB**, within the 2.8 kHz operating limit. P2P setup, bonding, faster GMSK and OFDM are proposals. HF250 has no rate negotiation. A receiver ignores unsupported lengths, levels and types.

## From audio to bits

Use an analytic representation of positive-frequency USB audio. Mix the lane center to zero, low-pass and decimate to complex 2,000 samples/s. The draft granted-lane receiver in `quill/modem/lanes.py` uses a 321-tap FIR low-pass filter (670 Hz cutoff, Kaiser window with β = 8, 8 ksample/s input) before 4:1 decimation to retain cold-station offsets. This receiver choice leaves the transmitted waveform unchanged. Files use signed little-endian interleaved I,Q PCM16. Network fields use big-endian integers and bits most significant first. The following rates are **physical time**. In the prototype a 500-baud generator runs at an effective half-speed to produce HF250. Using the generator’s nominal numbers directly doubles the symbol rate.

```text
2.240 s  preamble    | 1.760 s protected header | pilot/data body | 0.280 s postamble
56 × 40 ms tones       10 × 44 GMSK symbols       64 symbols/block   7 × 40 ms tones

DATA body, one block       8 known pilots | up to 56 interleaved coded bits | +1 fill
compact DATA information   8-byte header | actual fragment | CRC32 | zero padding to 124
```

**Sync markers.** Construct 56 tone indices from eight rows. In row r = 0…7 add r modulo 7 to each of [3,1,4,0,6,5,2]. Frequency equals (index − 3) × 25 Hz. The postamble reverses the first seven indices. Hold each tone for 40 ms. Smooth instantaneous frequency with a Gaussian of physical standard deviation 4 ms (nearest endpoint extension, truncate at four standard deviations), integrate positive phase continuously and align phase at joins. Use a 20 ms squared-sine ramp at the beginning and reversed at the end. The reference constructs the markers on a 1 ksample/s physical grid and interpolates 2× with a Kaiser-9 polyphase filter. Sync, GMSK and postamble meet at their endpoint phase.

**GMSK signs and pilots.** Map a bit 0 to +1 and 1 to −1. The pilot signs are [−1,−1,−1,−1,+1,−1,−1,−1]. Concatenate all header and body signs. Differentially precode each sign with the preceding sign, using +1 before the first header symbol. Each product contributes π/2 radians. BT is 0.25. For a sample-identical source use four samples/symbol on the internal 1 ksample/s physical grid. For j = −12…12, t = (j+0.5)/4, k = 2πBT/√ln2, g[j] = Q(k(t−0.5)) − Q(k(t+0.5)), where Q is the Gaussian upper tail. Normalize g to sum to 1. Insert three zeros between precoded signs, convolve with g, retain the centered input-length samples, cumulatively sum and take exp(iπ sum/2). Interpolate the joined burst to 2 ksample/s as above. These constants also define the waveform for a matched-filter or sequence detector.

**Legacy capture header (revision 0, profile 0).** The file modem used for the worked example records a big-endian 16-bit information-block length. Its high byte is zero for all five legacy sizes below. Capture metadata or an explicitly agreed legacy session/grant supplies the frame kind. Require the expected padded length, binding where applicable, and the selected body checks. A length alone leaves the kind unclassified.

**Proposed revision-1 header (#135).** The same 16-bit word carries the revision in bits 15–12, the profile in bits 11–8 and the padded information length in bits 7–0. The length counts octets including the body CRC. After verifying the header CRC, dispatch by revision and profile, then check the declared length and any grant against that profile. An unknown revision/profile, a mismatched kind or length, or a failed CRC yields no admission, ACK, delivery or peer-history update. A receiver never retries those bytes as another kind. Use revision 1 only with a peer known to support it. The five profiles below are the complete allocation in the draft, documented in `docs/adr/hf250-protected-profile.md` with known answers in `conformance/freeze/hf250-header.json`.

**Header coding shared by both formats.** Append the big-endian CRC-16/CCITT-FALSE of the two word bytes (poly 0x1021, init 0xFFFF, no reflection, no final XOR). Encode the 32 bits followed by six zero tail bits with a 64-state rate-1/2 convolutional code. Start at state zero. For each input b take register (state << 1) | b, output the parity of register AND octal 171 followed by parity with octal 133, then keep the low six bits. This yields 76 bits. Repeat indices 0…75 cyclically until there are 360, then permute their **positions** with NumPy PCG64 default_rng(8121).permutation(360). Form ten blocks of eight pilots followed by 36 selected bits. A receiver can sum the 360 soft observations by code-bit index, Viterbi-decode with zero termination and verify the CRC. A scheduled grant supplies an expected length, never permission to release unverified bytes.

**Payload FEC.** For wire length W octets set K = 8W and N = round(K/0.32) with ties to even. The systematic codeword consists of K payload bits followed by N−K accumulator bits. The following self-contained NumPy algorithm generates the parity rows and interleaver. A row is a list of codeword indices whose XOR must equal zero. Keep the check-node degree tie-breaker and RNG draw order for bit compatibility. Each new W resets both generators.

```python
import numpy as np

def tables(W):
    k = 8 * W
    n = round(k / 0.32)
    m = n - k
    rng = np.random.default_rng(0)
    degree = np.full(k, 3)
    degree[:round(0.4 * k)] = 8
    rng.shuffle(degree)
    rows = [set() for _ in range(m)]
    load = np.zeros(m, dtype=int)
    for v in np.argsort(-degree, kind="stable"):
        chosen = []
        for _ in range(degree[v]):
            for c in np.lexsort((rng.random(m), load))[:min(m, 400)]:
                if any(abs(c-x) <= 1 or rows[c] & rows[x] for x in chosen):
                    continue
                break
            chosen.append(int(c))       # final candidate if the shortlist is exhausted
            load[c] += 1
        for c in chosen:
            rows[c].add(int(v))
    checks = [sorted(row) + [k+c] + ([k+c-1] if c else [])
              for c, row in enumerate(rows)]
    return checks, np.random.default_rng(7).permutation(n)
```

To encode, XOR the systematic bits in each row, then cumulatively XOR these row sums to obtain the parity bits. Given `checks, perm` above, transmit `codeword[perm]`. To invert, set `soft[perm] = received_soft`. Send ceil(N/56) body blocks of 8 pilots and 56 symbols. Fill trailing unoccupied symbol positions with +1. The reference receiver uses pilot-assisted channel estimates, soft sequence detection and layered LDPC belief propagation, clipped soft input and a 60-iteration cap. Require zero syndrome, canonical padding, a valid CRC and correct binding. A particular demodulator or iteration count is not required for interoperability.

Each hex entry below is the complete four-byte header input before convolutional coding, in transmission order (16-bit word, then CRC-16). Both formats use the same 440 header symbols and the same body coding for a given W.

| W (octets) | Frame kind | K / N | Body blocks | Full waveform, s | Legacy capture word + CRC | Proposed rev-1 word + CRC |
|---:|---|---:|---:|---:|---|---|
| 15 | Bitmap ACK | 120 / 375 | 7 | 6.072 | `000F ECE0` | `120F 89F1` |
| 16 | Compact discovery heartbeat | 128 / 400 | 8 | 6.328 | `0010 0F3E` | `1410 C089` |
| 28 | Full discovery heartbeat | 224 / 700 | 13 | 7.608 | `001C CEB2` | `151C 3234` |
| 124 | Bound compact DATA | 992 / 3,100 | 56 | 18.616 | `007C A214` | `117C 9256` |
| 134 | Explicit DATA | 1,072 / 3,350 | 60 | 19.640 | `0086 EC41` | `1386 BA61` |

The draft Python recovery receiver in `quill/modem/hf250.py` searches ±400 physical Hz until correctly bound, then ±30/60/120/400 Hz according to misses and elapsed-time uncertainty. Mask guarded coarse onsets through hop 40. Thresholds are 2.25 at ±30 and 2.35 wider. Try up to two distinct wide candidates under a shared three-attempt budget. Marker drift correction and decision-directed recovery reuse the existing burst. Both endpoints retain independent carrier histories. The paired results are recorded in `docs/research/HF250_RECOVERY.md`. The baseline file replay below also decodes the clean worked frame. [File modem source](https://github.com/mattdrum/Scribe/tree/main/quill/modem)

## Octets, checksums and reassembly

CRC32 throughout this section is CRC-32/ISO-HDLC (reflected polynomial EDB88320, init and xorout FFFFFFFF). Append the unsigned result in big-endian order. It gives CBF43926 on ASCII `123456789`. No encryption is applied.

| Packet | Fields in transmission order |
|---|---|
| Compact DATA | hint:u8, object:u8, sequence:u8, final chunk length:u8, whole-object CRC32:u32, chunk:0–112 octets, frame CRC32:u32, PHY-only zero fill |
| Explicit DATA | 0x10, hint:u8, session:u16, source:u16, object:u32, index:u8, count:u8, total length:u16, whole-object CRC32:u32, chunk, frame CRC32, PHY zero fill |
| ACK | 0x11, session:u16, source:u16, object:u32, bitmap:u16, CRC32 of preceding 11 octets |
| Directed application envelope | 0x21 (direct) or 0x22 (reply), source call:12, destination call:12, message number:u32, hops:u8, body, CRC32 over preceding envelope bytes |
| Full identity | 0x20, flags:u8, uppercase call:12, Maidenhead grid:4 ASCII, report subject:u16, SNR:i8, sequence:u8, interest:u8, reserved zero:u8, CRC32 |
| Compact identity | 96 bits in order: hashed:1, call identifier:37, grid:15, flags:3, sequence:8, report subject:16, signed SNR:8, interest:8. Append CRC32 |

Calls are uppercase ASCII padded with trailing NULs. Compact calls up to seven characters are base 38, digits 1…37 in alphabet `0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ/`. For longer calls the identifier is CRC32 of the unpadded call. Resolve it only to a unique recent full identity. Grid is ((first letter−A)×18 + second letter−A)×100 + two-digit square. Flag bits 0/1/2 mean wanted, capable and report present. Subject is the low 16 bits of the CRC32 of the unpadded call. Absent reports use zero subject and SNR. SNR units are dB relative to a 2,500 Hz noise reference.

The compact session and source are agreed out of band. Prepend those two u16s **only when computing the compact frame CRC**, then the header and actual chunk. Ignore no bytes inside the CRC. Any PHY fill after the CRC must be zero. The sequence high nibble is zero-based fragment index. Low nibble is fragment count minus one. Length = 112 × (count−1) + final chunk length. Validate canonical count, index and length before assembly. Store by (session,source,object). Metadata and duplicate fragment bytes must agree. Bitmap bit i confirms fragment i. Deliver once after all fragments arrive and the reassembled object CRC matches. This CRC uses the same polynomial as the frame CRC. It is not independent authentication. Maximum transport object is 1,792 B. The field station splits a larger application stream into successive directed envelopes for a locally agreed transfer. The SCRIBE file-only eight-byte magic is omitted from the stream.

### Worked single-fragment message

**Legacy capture.** W1AW sends `HI` to W1QTH. Binding is session `1234` and source `4567` hexadecimal, object 7. The capture uses the legacy DATA header `007C A214` and ACK header `000F ECE0`. The hex dumps below begin at the transport layer, after the protected PHY header. This is the **entire compact frame before PHY zero fill**, 48 bytes.

```text
00 07 00 24 6d 2a 9e e3
21 57 31 41 57 00 00 00 00 00 00 00 00
57 31 51 54 48 00 00 00 00 00 00 00
00 00 00 07 00 48 49 27 67 89 fd
87 7d 1e 60
```

Hint 0, index 0 of 1, last length 0x24 = 36. Object CRC is 6D2A9EE3. The envelope has kind 21, two padded calls, message 7, zero hops, payload 48 49 and envelope CRC 276789FD. The frame CRC 877D1E60 includes the hidden `12 34 45 67` prefix. Append 76 zero octets for W=124. SHA-256 of the 3,100 interleaved coded bits packed MSB first with four low zero pad bits is `3112bb2f7e84bf7dd6b83ad11c6d4b8d19d3fe972be169d78c5e5eef3d0218f2`. The returning station sends this 15-byte ACK.

```text
11 12 34 45 67 00 00 00 07 00 01 09 5d f2 1d
```

It confirms bit 0 of object 7. Altering the binding or message byte while retaining the original CRC must fail. A clean synthesized frame preceded by 2,000 zero complex samples at 2 ksample/s decoded at input sample 2,000 with the stock first attempt.

### How to receive a recorded burst

Start with the legacy capture above. The following file replay uses the length-only header. For revision-1 header conformance use the protected-word vectors from #135. From the repository root, use a Python environment with `quill/requirements.txt` installed. This example creates a local stereo I/Q WAV recording and its index using the file modem’s simulated radio, then passes only the capture, agreed binding and destination to the receiver. The decimal session and source below are hex `1234` and `4567`.

```sh
run_dir=$(mktemp -d)
printf HI > "$run_dir/message"
python -m quill.modem tx "$run_dir/message" "$run_dir/capture" --wide \
  --session 4660 --source 17767 --object 7 --from-call W1AW --to-call W1QTH
python -m quill.modem rx "$run_dir/capture" "$run_dir/decoded" \
  --session 4660 --source 17767 --to-call W1QTH
cmp "$run_dir/message" "$run_dir/decoded"
```

Expect `delivered`, two bytes (`48 49`), and a silent `cmp`. Compare your receiver’s DATA and ACK bytes with the worked hex before testing fades or offset. To replay an existing recording, use just the `rx` command with its capture directory, binding and a new output file. For the committed single-lane recording run `python -m quill.modem rx quill/modem/fixtures/m1-seed8101 "$run_dir/m1.bin"`. Expect 11 bytes at onset tick 3000. M1 reads 2 ksample/s stereo PCM16 I/Q (I left, Q right) and its timestamp index. The compact exchange above uses indexed 8 ksample/s wideband I/Q windows. [File modem commands and capture layout](https://github.com/mattdrum/Scribe/blob/main/quill/modem/README.md) · [Wideband file replay](https://github.com/mattdrum/Scribe/blob/main/quill/modem/M2.md)

## Link timing, control and station ID

The file reference allows four sends per missing fragment and chooses the least-tried unconfirmed index first. A valid cumulative bitmap suppresses redundant sends. DATA delivery and sender confirmation are separate events. In the paired simulation a slot is 18.616 s DATA + 0.5 s guard + 6.072 s ACK + 0.5 s guard = **25.688 s**. The complete return opportunity is charged on a miss. The bench console captures a 26 s grant and does a separate 2 s busy check. Actual PTT timing and manual reaction remain unmeasured. There is no timer-driven DATA resend in that console.

**Local control.** Importing QUILL, starting the program, running tests or CI, and receiving a frame never open a radio. Nothing transmits by default. The operator’s callsign comes only from private local configuration. Both 40 m and 20 m trials are attended at the local control point. The operator selects the radio, verifies its readback and arms the local session. Tests and CI use files or mock controls.

**Automatic ACK.** Replies under 47 CFR §97.221(c) start disabled and require a separate local authorization for a specific peer and lane. The peer must be a locally controlled interrogating station. Once both operators have agreed the binding and local control, the receiving operator can open a DATA grant. Only newly accepted, addressed DATA in that grant can elicit one ACK. Busy, wrong binding, missing fragment-zero address or an ACK cannot trigger one. Enforce ≤500 Hz mean-referenced −26 dB for the entire automatic emission, selected data-segment edges, watchdog and session caps. DATA always needs local SEND. Each operator sends their own call in CW at communication end and at least every ten minutes during ongoing communication. The normal ID is 18 WPM at −6 dB relative to DATA. Mark the final emission or initiate a closing ID. The ID timer alone never keys the rig. [§97.119](https://www.law.cornell.edu/cfr/text/47/97.119) · [§97.221(c)](https://www.law.cornell.edu/cfr/text/47/97.221)

## Conducted first contact

1. Terminate the two IC-7300 stations in correctly rated dummy loads, or use a suitably isolated, measured coupler/attenuator and load. Verify maximum receiver input and attenuation before connecting anything. Disconnect antennas. Use minimum power. Record RF exposure evaluation, privileges, actual power setting and frequency. A PC-only trial can replay files with all transmit hardware disconnected.
2. Select USB-D, DATA MOD = USB, appropriate USB filter and the three-minute CI-V time-out timer. Each radio uses its own USB virtual COM port and USB codec. Use Hamlib model 3073 and CI-V PTT on loopback. The local, private configuration supplies call, grid, devices, firmware, timeout and limits. Compare mode, filter, frequency, timer and RX-state readback before arming. The versioned library includes 23 initial unqualified profiles. Record timing/capture hashes before enabling measured-only features.
3. Set clean audio from minimum drive. The calibration waveform starts at −18 dBFS peak. Keep ALC at zero and at least 3 dB drive margin below its first indication. On the second receiver measure the complete waveform, CW edges, clipping, occupied width and two-tone IMD. Test Escape, process/USB loss and the independent rig timeout into the load. Software caps at 45 s per burst, 600 cumulative keyed seconds and one hour wall time. A severed CI-V cable cannot deliver a dekey command. The independent rig timeout can take 180 s.
4. Agree clear USB dial, lane, numeric session/source, object sequence, direction and the expected byte count. Both stations start in RX. Select the local peer. The receiver opens `listen LANE data`. At the sending station load the text (`load`) or validated SCRIBE file (`load-scribe`). Locally `arm`, then `send BURST_ID LANE data INDEX` and confirm `SEND`. Listen before every transmission. A local override requires a reason for a manual turn.
5. Inspect the received frame and cumulative bitmap. For manual feedback the operator sends `send BURST_ID LANE ack`. For the optional narrow reply, arm the responder and use `auto-ack CALL LANE` with local-control confirmation before listening. The other end opens an ACK receive grant. Retry only missing indices. Mark the last emission `final` or send a closing `id`. In a net, close before selecting another participant’s binding.
6. For binary trials, use `save-scribe SOURCE FIRST COUNT FILE` to validate the addressed envelopes and write a new file with the SCRIBE magic restored. Compare reconstructed application bytes at both ends and record the far-end result. The local burst CSV records UTC, dial, lane, power, duration, ID, control outcome and observed RX result. Keep private calls and field logs locally. Export the two station logs into the simulation comparison CSV. The Stage 1 spectrum, abort and IMD checks and the physical Pi/Android timing before Stage 2 remain open. The field-station commands and qualification criteria are recorded in `quill/onair/ONAIR.md`.

### Optional announcement in Testing mode

The draft announcement rides on **standalone IDs only**, at the end of a contact or when the ten-minute ID is due during an exchange. Normal mode hides and disables the option. The operator must select Testing mode in each session and then enable the announcement. Settings show the added airtime and complete standalone duration for the local call, text and CW speed. The ordinary call comes first. The full default Morse text is `DE <CALL> QUILL INFO GITHUB.COM/MATTDRUM/SCRIBE` so a CW listener can copy the address. The same text follows in a public ASCII identity record, all in one key-down. DATA, ACK and other bursts keep their ordinary IDs and skip the announcement silently. If a standalone announcement cannot fit, the station sends the ordinary ID byte-for-byte and logs “announcement did not fit.” At 20 WPM the W1AW addition is 39.024 s and the standalone total is 42.290 s. The WA4XAB figures are 39.984 s and 44.316 s. The option never initiates a transmission. The proposed record is described in `docs/adr/proposed-quill-id-announcement.md`. Its experimental 64- and 80-octet lengths have no assigned revision-1 profile in #135.

## U.S. operating basis

QUILL is a publicly documented data technique under 47 CFR §97.309(a)(4) for the 40 m and 20 m RTTY/data trials. Section 97.307(f)(3) references the specified codes listed in §97.309(a) and sets a 2.8 kHz limit here. Bandwidth under §97.3 is measured at −26 dB relative to in-band mean power. As with other HF data modes such as VARA, JS8 and FT8, use a suitable data segment, keep the technique documented and identify. The project carries publicly decodable binary SCRIBE and ASCII. Signatures may attest to content. Do not encrypt traffic or encode it to obscure its meaning. The separate 500 Hz ceiling applies to the automatic replies described above. [§97.3](https://www.law.cornell.edu/cfr/text/47/97.3) · [§97.307](https://www.law.cornell.edu/cfr/text/47/97.307) · [§97.309](https://www.law.cornell.edu/cfr/text/47/97.309) · [§97.113](https://www.law.cornell.edu/cfr/text/47/97.113)

## Versions, vectors and reporting

- **2026-12-06, HF250 reference.** The proposed receiver recovery uses the existing markers and waveform. The field station and its controls are draft. Package I proposes P2P levels and feedback in `docs/adr/proposed-quill-p2p-session.md`. SMPL remains first post-alpha.
- **Decoder checks.** For legacy replay, begin with the worked frame, explicit clean/bad-CRC M1 WAVs and the HF250 cascade IQ16 fixtures. Their manifest lists expected raw hex, input onset, attempt count and stage. Test wrong binding, nonzero padding, corrupt payload, duplicates and an unknown length. The draft cascade vector manifest is `quill/modem/fixtures/hf250-cascade/index.json`. [File modem fixtures](https://github.com/mattdrum/Scribe/tree/main/quill/modem/fixtures) · [Framing reference](https://github.com/mattdrum/Scribe/blob/main/quill/research/drift/framing.py) · [Transport](https://github.com/mattdrum/Scribe/blob/main/quill/research/net/transport.py)
- **Interop reports.** Include source SHA, sample rate, IQ ordering, station binding, expected and recovered payload hex or digest, header length, onset, carrier estimate, FEC/CRC outcome and the smallest reproducible fictional or synthetic capture. Identify the first stage at which the outputs disagree. [Report an interoperability issue](https://github.com/mattdrum/Scribe/issues)

For the wider project context see the [net research](https://github.com/mattdrum/Scribe/blob/main/quill/research/NET_DESIGN.md), [flutter measurements](https://github.com/mattdrum/Scribe/blob/main/quill/research/channel/FLUTTER.md), and [QUILL icon source](https://github.com/mattdrum/Scribe/blob/main/docs/media/readme-v2/branding/quill.sbrd?raw=1).
